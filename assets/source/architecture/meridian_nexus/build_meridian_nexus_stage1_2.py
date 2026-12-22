"""Build the Stage 1.2 Meridian Nexus foundation refinement.

Stage 1.2 removes the applied foundation ornament set (compass reliefs and
backings, bronze plaques, brass panel borders, raised tablets and recessed
panels) and closes the eight shallow panel recesses in the octagonal plinth with
flush limestone caps. The structural plinth, brass bands, bronze keys and the
entire Stage 1.1 pedestal remain untouched.

Run against the untouched Stage 1.1 source:

    blender --background \
        assets/source/architecture/meridian_nexus/meridian_nexus_stage1_1.blend \
        --python assets/source/architecture/meridian_nexus/build_meridian_nexus_stage1_2.py \
        --python-exit-code 1

The script refuses to run if the source hash does not match the approved Stage
1.1 file. It saves review/stage1_2/stage1_2_build.json and writes
meridian_nexus_stage1_2.blend next to the source. It never overwrites Stage 1 or
Stage 1.1.
"""

import bmesh
import bpy
import collections
import hashlib
import json
import math
import os
import struct

from mathutils import Vector
from mathutils.bvhtree import BVHTree

SOURCE_SHA256 = "50a8c46a0314b2e2dcb9356db511ae3f553f9ca66dbac058dbef72fee71da0b6"
SOURCE_NAME = "meridian_nexus_stage1_1.blend"
TARGET_NAME = "meridian_nexus_stage1_2.blend"

SOURCE_DIR = os.path.dirname(bpy.data.filepath)
REVIEW_DIR = os.path.join(SOURCE_DIR, "review", "stage1_2")
REPORT_PATH = os.path.join(REVIEW_DIR, "stage1_2_build.json")
BASELINE_PATH = os.path.join(REVIEW_DIR, "stage1_1_baseline_geometry.json")
TARGET_PATH = os.path.join(SOURCE_DIR, TARGET_NAME)

FACE_ANGLES = [22.5 + 45.0 * k for k in range(8)]
SMALL_CAVITY_FACES = {22.5, 157.5, 202.5, 337.5}
PLINTH_NAME = "Foundation | Octagonal plinth"
FACE_PLAN_DOT = 1.515162
FILL_Z_MIN = 0.24
FILL_Z_MAX = 0.55

REMOVED_OBJECTS = sorted(
    [
        "Foundation | Compass relief",
        "Foundation | Compass relief.001",
        "Foundation | Compass relief.002",
        "Foundation | Compass relief.003",
        "Foundation | Compass recess backings",
        "Foundation | Bronze plaques",
        "Foundation | Brass panel borders",
        "Foundation | Raised panel tablets",
        "Foundation | Recessed panels",
    ]
)
STRUCTURAL_FOUNDATION_OBJECTS = sorted(
    [
        "Foundation | Octagonal plinth",
        "Foundation | Brass cornice band",
        "Foundation | Brass lower band",
        "Foundation | Top bronze keys",
    ]
)

checks = []


def record(name, ok, detail):
    checks.append({"check": name, "pass": bool(ok), "detail": detail})
    if not ok:
        raise RuntimeError("Stage 1.2 build check failed: %s (%s)" % (name, detail))


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def mesh_sha(mesh_object):
    digest = hashlib.sha256()
    mesh = mesh_object.data
    for vertex in mesh.vertices:
        digest.update(struct.pack("<3f", vertex.co.x, vertex.co.y, vertex.co.z))
    for polygon in mesh.polygons:
        digest.update(struct.pack("<I", len(polygon.vertices)))
        for index in polygon.vertices:
            digest.update(struct.pack("<I", int(index)))
        digest.update(struct.pack("<I", int(polygon.material_index)))
    for uv_layer in mesh.uv_layers:
        for data in uv_layer.data:
            digest.update(struct.pack("<2f", data.uv.x, data.uv.y))
    for slot in mesh_object.material_slots:
        digest.update((slot.material.name if slot.material else "<none>").encode("utf-8"))
    return digest.hexdigest()


def world_sha(mesh_object):
    digest = hashlib.sha256()
    digest.update(bytes.fromhex(mesh_sha(mesh_object)))
    for row in mesh_object.matrix_world:
        for value in row:
            digest.update(struct.pack("<f", value))
    return digest.hexdigest()


def jsonable(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            return None
        return value
    try:
        if len(value) in {2, 3, 4} and all(
            isinstance(item, (int, float)) for item in value
        ):
            return [round(float(item), 8) for item in value]
    except TypeError:
        pass
    return None


def material_signature(material):
    row = {
        "name": material.name,
        "use_nodes": material.use_nodes,
        "diffuse_color": jsonable(material.diffuse_color),
        "metallic": round(float(getattr(material, "metallic", 0.0)), 8),
        "roughness": round(float(getattr(material, "roughness", 0.0)), 8),
        "users": material.users,
        "nodes": [],
        "links": [],
    }
    if not material.use_nodes or material.node_tree is None:
        return row
    for node in material.node_tree.nodes:
        inputs = []
        for socket in node.inputs:
            if hasattr(socket, "default_value"):
                serial = jsonable(socket.default_value)
                if serial is not None:
                    inputs.append(
                        {
                            "name": socket.name,
                            "type": socket.type,
                            "default_value": serial,
                        }
                    )
        row["nodes"].append(
            {
                "name": node.name,
                "type": node.type,
                "label": node.label,
                "location": [round(value, 4) for value in node.location],
                "inputs": inputs,
            }
        )
    for link in material.node_tree.links:
        row["links"].append(
            {
                "from_node": link.from_node.name,
                "from_socket": link.from_socket.name,
                "to_node": link.to_node.name,
                "to_socket": link.to_socket.name,
            }
        )
    return row


def mesh_stats(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    return {
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": len(mesh.loop_triangles),
        "mesh_sha": mesh_sha(obj),
        "world_sha": world_sha(obj),
    }


def ensure_triangles(objects):
    for obj in objects:
        obj.data.calc_loop_triangles()


def world_bbox(objects):
    points = []
    for obj in objects:
        points.extend(obj.matrix_world @ Vector(corner) for corner in obj.bound_box)
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return {
        "min": [round(value, 6) for value in lo],
        "max": [round(value, 6) for value in hi],
        "size": [round(hi[i] - lo[i], 6) for i in range(3)],
    }


def collection_meshes(name):
    collection = bpy.data.collections.get(name)
    if collection is None:
        raise RuntimeError("Missing collection: %s" % name)
    return [obj for obj in collection.objects if obj.type == "MESH"]


def bounds_for_face(face_angle):
    if face_angle in SMALL_CAVITY_FACES:
        return 0.37, 0.275, 0.505
    return 0.21, 0.225, 0.555


def cavity_selection(bm, face_angle):
    theta = math.radians(face_angle)
    normal = Vector((math.cos(theta), math.sin(theta), 0.0))
    tangent = Vector((-math.sin(theta), math.cos(theta), 0.0))
    half_width, z_min, z_max = bounds_for_face(face_angle)

    def in_local(face):
        return all(
            abs(vertex.co.dot(tangent)) <= half_width
            and z_min - 1e-9 <= vertex.co.z <= z_max + 1e-9
            for vertex in face.verts
        )

    def in_sector(face):
        centre = face.calc_center_median()
        delta = math.degrees(math.atan2(centre.dot(tangent), centre.dot(normal)))
        return abs(delta) <= 16.0 and 0.20 <= centre.z <= 0.58

    starts = [
        face
        for face in bm.faces
        if in_sector(face)
        and in_local(face)
        and face.calc_center_median().dot(normal) < FACE_PLAN_DOT - 0.004
    ]
    selected = set(starts)
    stack = list(starts)
    while stack:
        face = stack.pop()
        for edge in face.edges:
            for linked in edge.link_faces:
                if linked in selected:
                    continue
                if not in_sector(linked) or not in_local(linked):
                    continue
                if linked.calc_center_median().dot(normal) >= FACE_PLAN_DOT + 0.001:
                    continue
                selected.add(linked)
                stack.append(linked)
    return selected


def boundary_loops(bm):
    boundary = [edge for edge in bm.edges if len(edge.link_faces) == 1]
    remaining = set(boundary)
    loops = []
    while remaining:
        edge = remaining.pop()
        component = [edge]
        stack = [edge]
        while stack:
            current = stack.pop()
            for vertex in current.verts:
                for linked in vertex.link_edges:
                    if linked in remaining:
                        remaining.remove(linked)
                        component.append(linked)
                        stack.append(linked)
        loops.append(component)
    return loops


def ordered_loop_vertices(loop):
    adjacency = collections.defaultdict(list)
    for edge in loop:
        a, b = edge.verts
        adjacency[a].append(edge)
        adjacency[b].append(edge)
    start = loop[0]
    first = start.verts[0]
    second = start.verts[1]
    ordered = [first, second]
    previous = start
    current = second
    while len(ordered) <= len(loop) + 2:
        candidates = [edge for edge in adjacency[current] if edge is not previous]
        if not candidates:
            raise RuntimeError("Open boundary loop while filling the foundation")
        edge = candidates[0]
        other = edge.other_vert(current)
        if other is first:
            break
        ordered.append(other)
        previous = edge
        current = other
    if len(ordered) != len(loop):
        raise RuntimeError("Boundary loop did not close cleanly")
    return ordered


def affine_uv_fit(bm, face_angle):
    theta = math.radians(face_angle)
    normal = Vector((math.cos(theta), math.sin(theta), 0.0))
    tangent = Vector((-math.sin(theta), math.cos(theta), 0.0))
    uv_layer = bm.loops.layers.uv.active
    rows = []
    for face in bm.faces:
        centre = face.calc_center_median()
        delta = math.degrees(math.atan2(centre.dot(tangent), centre.dot(normal)))
        if abs(delta) > 16.0 or not (0.20 <= centre.z <= 0.58):
            continue
        if abs(centre.dot(normal) - FACE_PLAN_DOT) > 1e-4:
            continue
        if face.calc_area() < 1e-4:
            continue
        for loop in face.loops:
            coordinate = loop.vert.co
            rows.append(
                (
                    coordinate.dot(tangent),
                    coordinate.z,
                    loop[uv_layer].uv.x,
                    loop[uv_layer].uv.y,
                )
            )
    if len(rows) < 8:
        raise RuntimeError("Not enough coplanar face UV data for %.1f degrees" % face_angle)

    matrix = [[row[0], row[1], 1.0] for row in rows]
    coefficients = []
    max_residual = 0.0
    for axis in (2, 3):
        values = [row[axis] for row in rows]
        # Normal equations for a 3-parameter least-squares affine fit.
        ata = [[0.0] * 3 for _ in range(3)]
        atb = [0.0] * 3
        for row, value in zip(matrix, values):
            for i in range(3):
                atb[i] += row[i] * value
                for j in range(3):
                    ata[i][j] += row[i] * row[j]
        # Gaussian elimination with partial pivoting.
        augmented = [ata[i] + [atb[i]] for i in range(3)]
        for column in range(3):
            pivot = max(range(column, 3), key=lambda r: abs(augmented[r][column]))
            if abs(augmented[pivot][column]) < 1e-15:
                raise RuntimeError("Singular UV fit")
            augmented[column], augmented[pivot] = augmented[pivot], augmented[column]
            scale = augmented[column][column]
            augmented[column] = [value / scale for value in augmented[column]]
            for row in range(3):
                if row == column:
                    continue
                factor = augmented[row][column]
                augmented[row] = [
                    augmented[row][i] - factor * augmented[column][i] for i in range(4)
                ]
        solution = [augmented[i][3] for i in range(3)]
        coefficients.append(solution)
        for row, value in zip(matrix, values):
            prediction = sum(row[i] * solution[i] for i in range(3))
            max_residual = max(max_residual, abs(prediction - value))
    if max_residual > 1e-4:
        raise RuntimeError(
            "Face UV fit residual too large at %.1f degrees: %.8f"
            % (face_angle, max_residual)
        )
    return tangent, coefficients, max_residual


def patch_plinth(plinth):
    mesh = plinth.data
    before = mesh_stats(plinth)
    before_bbox = world_bbox([plinth])
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    selection = set()
    per_face = {}
    for face_angle in FACE_ANGLES:
        selected = cavity_selection(bm, face_angle)
        per_face[face_angle] = len(selected)
        selection |= selected
    if not selection:
        bm.free()
        raise RuntimeError("No foundation cavity faces were found")
    bmesh.ops.delete(bm, geom=list(selection), context="FACES")
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.edges.ensure_lookup_table()

    loops = boundary_loops(bm)
    if len(loops) != 8:
        bm.free()
        raise RuntimeError("Expected eight recess openings, found %d" % len(loops))

    uv_layer = bm.loops.layers.uv.active
    new_faces = []
    loop_report = []
    for loop in loops:
        vertices = list(dict.fromkeys(vertex for edge in loop for vertex in edge.verts))
        centre = sum((vertex.co for vertex in vertices), Vector()) / len(vertices)
        angle = math.degrees(math.atan2(centre.y, centre.x)) % 360.0
        face_angle = min(
            FACE_ANGLES, key=lambda candidate: abs(((angle - candidate + 180.0) % 360.0) - 180.0)
        )
        theta = math.radians(face_angle)
        normal = Vector((math.cos(theta), math.sin(theta), 0.0))
        tangent, coefficients, residual = affine_uv_fit(bm, face_angle)
        original_coordinates = {vertex: vertex.co.copy() for vertex in vertices}
        deviation = max(vertex.co.dot(normal) - FACE_PLAN_DOT for vertex in vertices)
        for vertex in vertices:
            vertex.co += normal * (FACE_PLAN_DOT - vertex.co.dot(normal))
        ordered = ordered_loop_vertices(loop)
        centre_vertex = bm.verts.new(
            sum((vertex.co for vertex in ordered), Vector()) / len(ordered)
        )
        for index in range(len(ordered)):
            first = ordered[index]
            second = ordered[(index + 1) % len(ordered)]
            face = bm.faces.new((centre_vertex, first, second))
            face.material_index = 0
            face.smooth = True
            for loop_entry in face.loops:
                coordinate = original_coordinates.get(loop_entry.vert, loop_entry.vert.co)
                loop_entry[uv_layer].uv = (
                    coefficients[0][0] * coordinate.dot(tangent)
                    + coefficients[0][1] * coordinate.z
                    + coefficients[0][2],
                    coefficients[1][0] * coordinate.dot(tangent)
                    + coefficients[1][1] * coordinate.z
                    + coefficients[1][2],
                )
            new_faces.append(face)
        for edge in loop:
            edge.smooth = True
        loop_report.append(
            {
                "face_angle_deg": face_angle,
                "boundary_vertices": len(vertices),
                "cap_triangles": len(ordered),
                "max_outward_deviation_before_projection_m": round(deviation, 8),
                "uv_fit_max_residual": round(residual, 10),
            }
        )

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.calc_loop_triangles()
    if mesh.validate(verbose=False):
        raise RuntimeError("Mesh validation changed the patched plinth")

    after = mesh_stats(plinth)
    after_bbox = world_bbox([plinth])
    return {
        "before": before,
        "after": after,
        "before_bbox": before_bbox,
        "after_bbox": after_bbox,
        "cavity_faces_by_face": {str(key): value for key, value in per_face.items()},
        "cavity_faces_removed": len(selection),
        "cap_faces_added": len(new_faces),
        "loops": sorted(loop_report, key=lambda row: row["face_angle_deg"]),
        "triangle_delta": after["triangles"] - before["triangles"],
        "vertex_delta": after["vertices"] - before["vertices"],
    }


def plinth_ray_checks(plinth):
    mesh = plinth.data
    mesh.calc_loop_triangles()
    vertices = [plinth.matrix_world @ vertex.co for vertex in mesh.vertices]
    polygons = [tuple(triangle.vertices) for triangle in mesh.loop_triangles]
    bvh = BVHTree.FromPolygons(vertices, polygons, all_triangles=True, epsilon=0.0)
    rows = []
    for face_angle in FACE_ANGLES:
        theta = math.radians(face_angle)
        normal = Vector((math.cos(theta), math.sin(theta), 0.0))
        tangent = Vector((-math.sin(theta), math.cos(theta), 0.0))
        samples = []
        for z in (0.25, 0.28, 0.31, 0.35, 0.39, 0.43, 0.47, 0.51, 0.53):
            for offset in (-0.50, -0.25, 0.0, 0.25, 0.50):
                origin = normal * 3.0 + tangent * offset + Vector((0.0, 0.0, z))
                location, hit_normal, _index, _distance = bvh.ray_cast(origin, -normal, 3.0)
                radial = location.dot(normal) if location is not None else None
                alignment = hit_normal.dot(normal) if hit_normal is not None else None
                samples.append((z, offset, radial, alignment))
        rows.append(
            {
                "face_angle_deg": face_angle,
                "samples": len(samples),
                "max_radial_error_m": round(
                    max(abs(sample[2] - FACE_PLAN_DOT) for sample in samples), 8
                )
                if all(sample[2] is not None for sample in samples)
                else None,
                "min_normal_alignment": round(min(sample[3] for sample in samples), 8)
                if all(sample[3] is not None for sample in samples)
                else None,
                "all_hit": all(sample[2] is not None for sample in samples),
            }
        )
    return rows


def residual_cavity_faces(plinth):
    mesh = plinth.data
    rows = []
    for face_angle in FACE_ANGLES:
        theta = math.radians(face_angle)
        normal = Vector((math.cos(theta), math.sin(theta), 0.0))
        tangent = Vector((-math.sin(theta), math.cos(theta), 0.0))
        count = 0
        for polygon in mesh.polygons:
            centre = plinth.matrix_world @ polygon.center
            delta = math.degrees(math.atan2(centre.dot(tangent), centre.dot(normal)))
            if abs(delta) > 16.0 or not (FILL_Z_MIN <= centre.z <= FILL_Z_MAX):
                continue
            dot = centre.dot(normal)
            if 1.0 < dot < FACE_PLAN_DOT - 0.001:
                count += 1
        rows.append({"face_angle_deg": face_angle, "residual_cavity_faces": count})
    return rows


def sharp_mouth_edges(plinth):
    mesh = plinth.data
    count = 0
    for edge in mesh.edges:
        if not edge.use_edge_sharp:
            continue
        first = plinth.matrix_world @ mesh.vertices[edge.vertices[0]].co
        second = plinth.matrix_world @ mesh.vertices[edge.vertices[1]].co
        for face_angle in FACE_ANGLES:
            theta = math.radians(face_angle)
            normal = Vector((math.cos(theta), math.sin(theta), 0.0))
            tangent = Vector((-math.sin(theta), math.cos(theta), 0.0))
            if (
                abs(first.dot(normal) - FACE_PLAN_DOT) < 1e-4
                and abs(second.dot(normal) - FACE_PLAN_DOT) < 1e-4
                and abs(first.dot(tangent)) <= 0.55
                and abs(second.dot(tangent)) <= 0.55
                and FILL_Z_MIN <= first.z <= FILL_Z_MAX
                and FILL_Z_MIN <= second.z <= FILL_Z_MAX
            ):
                count += 1
                break
    return count


def main():
    if os.path.basename(bpy.data.filepath) != SOURCE_NAME:
        raise RuntimeError(
            "Run this script against %s, not %s"
            % (SOURCE_NAME, os.path.basename(bpy.data.filepath))
        )
    source_hash = sha256_file(bpy.data.filepath)
    if source_hash != SOURCE_SHA256:
        raise RuntimeError(
            "Stage 1.1 source hash mismatch: %s != %s" % (source_hash, SOURCE_SHA256)
        )
    if not os.path.isfile(BASELINE_PATH):
        raise RuntimeError("Missing baseline fingerprint: %s" % BASELINE_PATH)
    with open(BASELINE_PATH, "r", encoding="utf-8") as handle:
        baseline = json.load(handle)
    if baseline.get("source_file_sha256") != SOURCE_SHA256:
        raise RuntimeError("Baseline fingerprint was captured from a different Stage 1.1 file")

    os.makedirs(REVIEW_DIR, exist_ok=True)
    source_path = bpy.data.filepath
    foundation_before = collection_meshes("01 | Foundation")
    pedestal_before = collection_meshes("02 | Pedestal")
    ensure_triangles(foundation_before + pedestal_before)
    counts_before = {
        "total_objects": len(bpy.data.objects),
        "asset_mesh_objects": len(foundation_before) + len(pedestal_before),
        "foundation_mesh_objects": len(foundation_before),
        "pedestal_mesh_objects": len(pedestal_before),
        "asset_vertices": sum(len(obj.data.vertices) for obj in foundation_before + pedestal_before),
        "asset_triangles": sum(
            len(obj.data.loop_triangles)
            for obj in foundation_before + pedestal_before
        ),
        "foundation_triangles": sum(
            len(obj.data.loop_triangles) for obj in foundation_before
        ),
    }

    removed_report = []
    for name in REMOVED_OBJECTS:
        obj = bpy.data.objects.get(name)
        if obj is None or obj.type != "MESH":
            raise RuntimeError("Missing expected foundation ornament: %s" % name)
        obj.data.calc_loop_triangles()
        removed_report.append(
            {
                "name": name,
                "type": obj.type,
                "materials": [
                    slot.material.name if slot.material else None for slot in obj.material_slots
                ],
                "vertices": len(obj.data.vertices),
                "polygons": len(obj.data.polygons),
                "triangles": len(obj.data.loop_triangles),
                "mesh_sha": mesh_sha(obj),
                "world_sha": world_sha(obj),
            }
        )
        mesh_data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh_data.users == 0:
            bpy.data.meshes.remove(mesh_data)

    remaining_foundation = sorted(obj.name for obj in collection_meshes("01 | Foundation"))
    record(
        "all nine applied foundation ornaments removed",
        remaining_foundation == STRUCTURAL_FOUNDATION_OBJECTS,
        "remaining foundation meshes: %s" % remaining_foundation,
    )

    plinth = bpy.data.objects.get(PLINTH_NAME)
    if plinth is None or plinth.type != "MESH":
        raise RuntimeError("Missing foundation plinth")
    plinth_report = patch_plinth(plinth)

    mesh = plinth.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    boundary = sum(1 for edge in bm.edges if len(edge.link_faces) == 1)
    nonmanifold = sum(1 for edge in bm.edges if len(edge.link_faces) > 2)
    degenerate = sum(1 for face in bm.faces if face.calc_area() < 1e-9)
    duplicate = len(bm.faces) - len({tuple(sorted(v.index for v in face.verts)) for face in bm.faces})
    visited = set()
    components = 0
    inward = 0
    for face in bm.faces:
        if face.index in visited:
            continue
        components += 1
        stack = [face]
        visited.add(face.index)
        island = []
        while stack:
            current = stack.pop()
            island.append(current)
            for edge in current.edges:
                for linked in edge.link_faces:
                    if linked.index not in visited:
                        visited.add(linked.index)
                        stack.append(linked)
        volume = 0.0
        for island_face in island:
            verts = [vertex.co for vertex in island_face.verts]
            for index in range(1, len(verts) - 1):
                volume += verts[0].dot(verts[index].cross(verts[index + 1])) / 6.0
        if volume < -1e-9:
            inward += 1
    uv = mesh.uv_layers.active
    zero_uv = 0
    uv_area = 0.0
    for polygon in mesh.polygons:
        points = [uv.data[loop].uv for loop in polygon.loop_indices]
        area = 0.0
        for index in range(1, len(points) - 1):
            area += (points[index] - points[0]).cross(points[index + 1] - points[0]) * 0.5
        uv_area += abs(area)
        if abs(area) < 1e-12:
            zero_uv += 1
    bm.free()
    record(
        "foundation plinth topology is closed, unique, non-degenerate and outward",
        boundary == 0 and nonmanifold == 0 and degenerate == 0 and duplicate == 0
        and components == 1 and inward == 0,
        "boundary=%d non-manifold=%d degenerate=%d duplicate=%d islands=%d inward=%d"
        % (boundary, nonmanifold, degenerate, duplicate, components, inward),
    )
    record(
        "foundation plinth UVs remain usable",
        zero_uv == 0 and uv_area > 1e-6,
        "UV area %.6f, zero-area faces %d" % (uv_area, zero_uv),
    )

    rays = plinth_ray_checks(plinth)
    record(
        "all eight foundation faces are continuous flush limestone",
        all(
            row["all_hit"]
            and row["max_radial_error_m"] is not None
            and row["max_radial_error_m"] <= 0.001
            and row["min_normal_alignment"] is not None
            and row["min_normal_alignment"] >= 0.999
            for row in rays
        ),
        "per-face ray checks: %s" % rays,
    )
    residual = residual_cavity_faces(plinth)
    record(
        "no unfinished recess or cavity face remains",
        all(row["residual_cavity_faces"] == 0 for row in residual),
        "residual cavity faces by face: %s" % residual,
    )
    record(
        "no sharp seam remains around the filled panel perimeters",
        sharp_mouth_edges(plinth) == 0,
        "sharp panel-perimeter edges: %d" % sharp_mouth_edges(plinth),
    )
    bbox_unchanged = all(
        abs(plinth_report["before_bbox"][field][axis] - plinth_report["after_bbox"][field][axis])
        <= 1e-6
        for field in ("min", "max", "size")
        for axis in range(3)
    )
    after_size = plinth_report["after_bbox"]["size"]
    record(
        "foundation plinth dimensions and seating envelope are unchanged",
        bbox_unchanged
        and abs(after_size[0] - 3.500031) <= 1e-5
        and abs(after_size[1] - 3.500031) <= 1e-5
        and abs(after_size[2] - 0.72) <= 1e-6,
        "before %s; after %s"
        % (plinth_report["before_bbox"], plinth_report["after_bbox"]),
    )

    foundation_after = collection_meshes("01 | Foundation")
    pedestal_after = collection_meshes("02 | Pedestal")
    ensure_triangles(foundation_after + pedestal_after)
    counts_after = {
        "total_objects": len(bpy.data.objects),
        "asset_mesh_objects": len(foundation_after) + len(pedestal_after),
        "foundation_mesh_objects": len(foundation_after),
        "pedestal_mesh_objects": len(pedestal_after),
        "asset_vertices": sum(len(obj.data.vertices) for obj in foundation_after + pedestal_after),
        "asset_triangles": sum(
            len(obj.data.loop_triangles) for obj in foundation_after + pedestal_after
        ),
        "foundation_triangles": sum(
            len(obj.data.loop_triangles) for obj in foundation_after
        ),
        "plinth_vertices": len(plinth.data.vertices),
        "plinth_polygons": len(plinth.data.polygons),
        "plinth_triangles": len(plinth.data.loop_triangles),
    }
    record(
        "asset accounting matches the expected structural result",
        counts_after["total_objects"] == 108
        and counts_after["asset_mesh_objects"] == 37
        and counts_after["foundation_mesh_objects"] == 4
        and counts_after["pedestal_mesh_objects"] == 33
        and counts_after["asset_triangles"] == 59104
        and counts_after["asset_vertices"] == 30368,
        "counts after: %s" % counts_after,
    )

    # Pedestal, context, cameras, lights and all other objects must match the
    # untouched Stage 1.1 baseline exactly.
    changed_other = []
    missing_other = []
    for name, row in baseline["objects"].items():
        if name in REMOVED_OBJECTS or name == PLINTH_NAME:
            continue
        obj = bpy.data.objects.get(name)
        if obj is None:
            missing_other.append(name)
            continue
        matrix = [[round(value, 8) for value in line] for line in obj.matrix_world]
        if matrix != row["matrix_world"]:
            changed_other.append((name, "world transform"))
            continue
        if obj.type == "MESH":
            if mesh_sha(obj) != row["mesh_sha"] or world_sha(obj) != row["world_sha"]:
                changed_other.append((name, "mesh/world fingerprint"))
        elif obj.type == "CAMERA":
            data = obj.data
            signature = {
                "type": data.type,
                "lens": data.lens,
                "sensor_width": data.sensor_width,
                "sensor_height": data.sensor_height,
                "sensor_fit": data.sensor_fit,
                "ortho_scale": data.ortho_scale,
                "clip_start": data.clip_start,
                "clip_end": data.clip_end,
                "shift_x": data.shift_x,
                "shift_y": data.shift_y,
            }
            for key, value in signature.items():
                expected = row["camera"].get(key)
                if expected is None:
                    continue
                if isinstance(expected, str):
                    if str(value) != expected:
                        changed_other.append((name, "camera %s" % key))
                        break
                elif abs(float(value) - float(expected)) > 1e-6:
                    changed_other.append((name, "camera %s" % key))
                    break
        elif obj.type == "LIGHT":
            if obj.data.name != row["data_name"]:
                changed_other.append((name, "light data"))
    record(
        "pedestal, context, cameras, lights and empties are unchanged from Stage 1.1",
        not changed_other and not missing_other,
        "changed: %s; missing: %s"
        % (changed_other[:10] if changed_other else "none", missing_other[:10] if missing_other else "none"),
    )

    material_rows = []
    for name, row in baseline["materials"].items():
        material = bpy.data.materials.get(name)
        if material is None:
            raise RuntimeError("Missing palette material: %s" % name)
        expected = json.loads(json.dumps(row["signature"]))
        expected["users"] = None
        current = material_signature(material)
        current["users"] = None
        expected_payload = json.dumps(expected, sort_keys=True, separators=(",", ":"))
        current_payload = json.dumps(current, sort_keys=True, separators=(",", ":"))
        material_rows.append(
            {
                "name": name,
                "users_before": row["users"],
                "users_after": material.users,
                "signature_sha_before": row["signature_sha"],
                "property_signature_sha_after": hashlib.sha256(
                    current_payload.encode("utf-8")
                ).hexdigest(),
                "unchanged": current_payload == expected_payload,
            }
        )
    record(
        "all six palette materials are preserved without shader changes",
        all(row["unchanged"] for row in material_rows),
        "%s" % [{row["name"]: row["users_after"]} for row in material_rows],
    )

    limestone_recess = bpy.data.materials.get("MN | Limestone recess")
    if limestone_recess is not None and limestone_recess.users == 0:
        limestone_recess.use_fake_user = True
    record(
        "limestone-recess palette material remains present and available",
        limestone_recess is not None and limestone_recess.users >= 1,
        "users: %d" % (limestone_recess.users if limestone_recess is not None else 0),
    )

    # Collection-level preservation, excluding the changed foundation object list.
    collection_changes = []
    for name, row in baseline["collections"].items():
        collection = bpy.data.collections.get(name)
        if collection is None:
            collection_changes.append((name, "missing"))
            continue
        if bool(collection.hide_render) != row["hide_render"] or bool(collection.hide_viewport) != row["hide_viewport"]:
            collection_changes.append((name, "visibility"))
            continue
        if name == "01 | Foundation":
            continue
        if sorted(obj.name for obj in collection.objects) != row["objects"]:
            collection_changes.append((name, "object list"))
        if sorted(child.name for child in collection.children) != row["children"]:
            collection_changes.append((name, "child collections"))
    record(
        "collections other than the foundation object list are unchanged",
        not collection_changes,
        "changes: %s" % (collection_changes[:10] if collection_changes else "none"),
    )

    # Scenes, render settings and review camera/light state are untouched.
    scene_changes = []
    for name, row in baseline["scenes"].items():
        scene = bpy.data.scenes.get(name)
        if scene is None:
            scene_changes.append((name, "missing"))
            continue
        values = {
            "camera": scene.camera.name if scene.camera else None,
            "engine": scene.render.engine,
            "resolution_x": scene.render.resolution_x,
            "resolution_y": scene.render.resolution_y,
            "resolution_percentage": scene.render.resolution_percentage,
            "samples": scene.cycles.samples if hasattr(scene, "cycles") else None,
            "use_denoising": scene.cycles.use_denoising if hasattr(scene, "cycles") else None,
            "view_transform": scene.view_settings.view_transform,
            "look": scene.view_settings.look,
            "exposure": scene.view_settings.exposure,
            "film_transparent": scene.render.film_transparent,
        }
        for key, expected in row.items():
            if values.get(key) != expected:
                scene_changes.append((name, key, values.get(key), expected))
    record(
        "review scenes and render settings are unchanged",
        not scene_changes,
        "changes: %s" % (scene_changes[:10] if scene_changes else "none"),
    )

    target_exists = os.path.isfile(TARGET_PATH)
    if target_exists:
        raise RuntimeError(
            "Target already exists; move the previous Stage 1.2 build aside before rebuilding: %s"
            % TARGET_PATH
        )
    bpy.ops.wm.save_as_mainfile(filepath=TARGET_PATH, check_existing=False)
    target_hash = sha256_file(TARGET_PATH)

    report = {
        "schema": "meridian_nexus_stage1_2_build_v1",
        "source": {
            "path": source_path,
            "name": SOURCE_NAME,
            "sha256": source_hash,
        },
        "target": {
            "path": TARGET_PATH,
            "name": TARGET_NAME,
            "sha256": target_hash,
            "size_bytes": os.path.getsize(TARGET_PATH),
        },
        "blender_version": bpy.app.version_string,
        "removed_objects": removed_report,
        "remaining_foundation_meshes": remaining_foundation,
        "plinth": plinth_report,
        "plinth_ray_checks": rays,
        "residual_cavity_faces": residual,
        "sharp_panel_perimeter_edges": sharp_mouth_edges(plinth),
        "counts_before": counts_before,
        "counts_after": counts_after,
        "triangle_reduction": {
            "removed_ornaments": sum(row["triangles"] for row in removed_report),
            "plinth_cavity_and_caps": -plinth_report["triangle_delta"],
            "asset_total": counts_before["asset_triangles"] - counts_after["asset_triangles"],
            "foundation_total": counts_before["foundation_triangles"]
            - counts_after["foundation_triangles"],
        },
        "materials": material_rows,
        "checks": checks,
        "passed": all(check["pass"] for check in checks),
    }
    with open(REPORT_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    print("BUILD_REPORT", REPORT_PATH)
    print("BUILD_TARGET", TARGET_PATH)
    print("BUILD_TARGET_SHA256", target_hash)
    print("BUILD_COUNTS_BEFORE", json.dumps(counts_before, sort_keys=True))
    print("BUILD_COUNTS_AFTER", json.dumps(counts_after, sort_keys=True))
    print("BUILD_TRIANGLE_REDUCTION", json.dumps(report["triangle_reduction"], sort_keys=True))
    print("BUILD_PASS", report["passed"])
    for check in checks:
        print(("PASS" if check["pass"] else "FAIL"), "-", check["check"], "-", check["detail"])


if __name__ == "__main__":
    main()
