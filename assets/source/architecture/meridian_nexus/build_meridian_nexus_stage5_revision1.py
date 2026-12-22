"""Replace the four Stage 5 mineral bodies with contained elemental orbs.

Run against the approved Stage 5 review file:

    blender -b \
      assets/source/architecture/meridian_nexus/meridian_nexus_stage5.blend \
      --python \
      assets/source/architecture/meridian_nexus/build_meridian_nexus_stage5_revision1.py

The approved Stage 5 armillary, support stack, guide system, mounts and
monument context are preserved. Only the four ``mineral body`` meshes, their
four PBR mineral materials and their now-unused maps are removed. Each body is
replaced by one thin-walled glass containment shell and one internal elemental
core at the same measured centre and nominal 0.38 m diameter.

The internal energy meshes use static emission. They are hidden from diffuse
and shadow rays so the glow is visible to the camera and through the glass but
does not add coloured light to the review scene. No bloom, particles, animated
emission, lighting changes or armillary changes are made.

The result is saved beside the source as
``meridian_nexus_stage5_revision1.blend``. The source file is opened read-only
and is never saved or overwritten.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import random
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils import noise as mnoise
from mathutils.bvhtree import BVHTree

START = time.time()
SOURCE_PATH = bpy.data.filepath
SOURCE_DIR = os.path.dirname(SOURCE_PATH)
REPO_ROOT = os.path.abspath(os.path.join(SOURCE_DIR, "..", "..", "..", ".."))
REVIEW_DIR = os.path.join(REPO_ROOT, "review", "stage5_revision1")
QA_DIR = os.path.join(REVIEW_DIR, "qa")
OUT_BLEND = os.path.join(SOURCE_DIR, "meridian_nexus_stage5_revision1.blend")

EXPECTED_SOURCE_SHA256 = (
    "a293c5c20f2bc5438a7a2096727df5d11f0a4bb39921609c4e1f28f335b49c98"
)
REVIEW_SCENE = "Meridian Nexus | Review"
COLLECTION = "03 | Armillary mechanism (Stage 5)"
GLOBE_COLLECTION = "03a | Celestial globe (Stage 2)"
GLOBE_CENTER = Vector((0.0, 0.0, 4.080))
GLOBE_RADIUS = 0.940
ELEMENT_ORDER = ("Fire", "Frost", "Nature", "Arcane")
ELEMENT_CENTERS = {
    "Fire": Vector((-1.202458, -0.260365, 4.683022)),
    "Frost": Vector((1.202458, 0.260365, 3.476977)),
    "Nature": Vector((-0.651755, 0.629050, 3.051971)),
    "Arcane": Vector((0.651755, -0.629050, 5.108029)),
}
ELEMENT_DIAMETER = 0.380
ORB_RADIUS = 0.190
CORE_LIMIT = 0.160

OLD_MINERAL_MATERIALS = {
    "Fire": "MN5 | Fire carnelian",
    "Frost": "MN5 | Frost quartz",
    "Nature": "MN5 | Nature jade",
    "Arcane": "MN5 | Arcane fluorite",
}
GLASS = "MN5R | Containment glass"
ENERGY = {
    "Fire": {
        "heart": "MN5R | Fire molten heart",
        "flame": "MN5R | Fire flame",
        "flame_hot": "MN5R | Fire flame hot",
        "ember": "MN5R | Fire ember",
        "ember_dark": "MN5R | Fire ember dark",
    },
    "Frost": {
        "heart": "MN5R | Frost star heart",
        "crystal": "MN5R | Frost crystal",
        "shard": "MN5R | Frost shard",
        "dust": "MN5R | Frost dust",
        "mist": "MN5R | Frost mist",
    },
    "Nature": {
        "seed": "MN5R | Nature seed",
        "heart": "MN5R | Nature heart",
        "vine": "MN5R | Nature vine",
        "leaf": "MN5R | Nature leaf",
        "spore": "MN5R | Nature spore",
    },
    "Arcane": {
        "core": "MN5R | Arcane core",
        "filament": "MN5R | Arcane filament",
        "accent": "MN5R | Arcane accent",
        "node": "MN5R | Arcane node",
    },
}
ALL_ENERGY_MATERIALS = {
    name for element in ENERGY.values() for name in element.values()
}

checks = []
warnings = []


def record(name, ok, detail):
    checks.append({"check": name, "pass": bool(ok), "detail": str(detail)})
    print(("PASS" if ok else "FAIL") + " - " + name + " - " + str(detail), flush=True)
    if not ok:
        raise RuntimeError("Stage 5 revision 1 build check failed: %s (%s)" % (name, detail))


def warn(message):
    warnings.append(message)
    print("WARN - " + message, flush=True)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def jsonable(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            return None
        return value
    try:
        if len(value) in (2, 3, 4) and all(
            isinstance(item, (int, float)) for item in value
        ):
            return [round(float(item), 8) for item in value]
    except TypeError:
        pass
    return None


def mesh_sha(obj):
    mesh = obj.data
    coordinates = np.empty(len(mesh.vertices) * 3, dtype=np.float64)
    mesh.vertices.foreach_get("co", coordinates)
    coordinates = np.round(coordinates, 6)
    digest = hashlib.sha256()
    digest.update(coordinates.tobytes())
    polygons = []
    for polygon in mesh.polygons:
        polygons.append(
            (
                tuple(int(index) for index in polygon.vertices),
                int(polygon.material_index),
                bool(polygon.use_smooth),
            )
        )
    digest.update(json.dumps(polygons, separators=(",", ":")).encode())
    for uv_layer in mesh.uv_layers:
        uvs = np.empty(len(uv_layer.data) * 2, dtype=np.float64)
        uv_layer.data.foreach_get("uv", uvs)
        digest.update(np.round(uvs, 6).tobytes())
    return digest.hexdigest()


def mesh_stats(obj):
    obj.data.calc_loop_triangles()
    return {
        "vertices": len(obj.data.vertices),
        "polygons": len(obj.data.polygons),
        "triangles": len(obj.data.loop_triangles),
        "mesh_hash": mesh_sha(obj),
    }


def object_materials(obj):
    if obj.type != "MESH":
        return None
    return [slot.material.name if slot.material else None for slot in obj.material_slots]


def material_definition(material):
    row = {
        "name": material.name,
        "use_nodes": bool(material.use_nodes),
        "diffuse_color": jsonable(tuple(material.diffuse_color)),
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
                    inputs.append([socket.name, serial])
        row["nodes"].append(
            {
                "name": node.name,
                "type": node.type,
                "label": node.label,
                "inputs": inputs,
            }
        )
    for link in material.node_tree.links:
        row["links"].append(
            [
                link.from_node.name,
                link.from_socket.name,
                link.to_node.name,
                link.to_socket.name,
            ]
        )
    return row


def world_bbox(objects):
    points = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        matrix = obj.matrix_world
        points.extend(matrix @ vertex.co for vertex in obj.data.vertices)
    if not points:
        return None
    minimum = Vector(
        (
            min(point.x for point in points),
            min(point.y for point in points),
            min(point.z for point in points),
        )
    )
    maximum = Vector(
        (
            max(point.x for point in points),
            max(point.y for point in points),
            max(point.z for point in points),
        )
    )
    return {
        "min": [round(value, 8) for value in minimum],
        "max": [round(value, 8) for value in maximum],
        "size": [round(value, 8) for value in (maximum - minimum)],
        "center": [round(value, 8) for value in ((minimum + maximum) * 0.5)],
    }


def signed_volume_world(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    matrix = obj.matrix_world
    volume = 0.0
    for triangle in mesh.loop_triangles:
        a, b, c = (matrix @ mesh.vertices[index].co for index in triangle.vertices)
        volume += a.dot(b.cross(c)) / 6.0
    return volume


def topology(obj):
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    boundary = sum(1 for edge in bm.edges if len(edge.link_faces) == 1)
    nonmanifold = sum(1 for edge in bm.edges if not edge.is_manifold)
    loose = sum(1 for vert in bm.verts if not vert.link_edges)
    degenerate = sum(1 for face in bm.faces if face.calc_area() <= 1e-12)
    bm.free()
    return {
        "boundary_edges": boundary,
        "nonmanifold_edges": nonmanifold,
        "loose_vertices": loose,
        "degenerate_faces": degenerate,
    }


def evaluate_mesh(obj):
    scene = bpy.data.scenes[REVIEW_SCENE]
    depsgraph = scene.view_layers[0].depsgraph
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    mesh.calc_loop_triangles()
    vertices = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    triangles = [tuple(triangle.vertices) for triangle in mesh.loop_triangles]
    evaluated.to_mesh_clear()
    return vertices, triangles


def bvh_overlap(a, b):
    va, ta = evaluate_mesh(a)
    vb, tb = evaluate_mesh(b)
    if not ta or not tb:
        return 0
    return len(
        BVHTree.FromPolygons(va, ta, all_triangles=True).overlap(
            BVHTree.FromPolygons(vb, tb, all_triangles=True)
        )
    )


def min_distance(a, b):
    va, ta = evaluate_mesh(a)
    vb, tb = evaluate_mesh(b)
    if not va or not vb:
        return 999.0
    tree = BVHTree.FromPolygons(vb, tb, all_triangles=True)
    best = 999.0
    for point in va:
        hit = tree.find_nearest(point)
        if hit[0] is not None:
            best = min(best, hit[3])
    return best


def set_smooth(obj, smooth):
    for polygon in obj.data.polygons:
        polygon.use_smooth = bool(smooth)


def recalc_normals(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def ensure_outward(obj):
    recalc_normals(obj)
    if signed_volume_world(obj) < 0:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()


def set_parent_keep_world(obj, parent):
    bpy.context.view_layer.update()
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_parent_inverse = parent.matrix_world.inverted()
    obj.matrix_world = world
    bpy.context.view_layer.update()


def add_custom(obj, **values):
    for key, value in values.items():
        if isinstance(value, Vector):
            value = [round(float(v), 8) for v in value]
        obj[key] = value


def make_box_uv(obj):
    mesh = obj.data
    uv_layer = mesh.uv_layers.get("UVMap")
    if uv_layer is None:
        uv_layer = mesh.uv_layers.new(name="UVMap")
    minimum = Vector(
        (
            min(v.co.x for v in mesh.vertices),
            min(v.co.y for v in mesh.vertices),
            min(v.co.z for v in mesh.vertices),
        )
    )
    maximum = Vector(
        (
            max(v.co.x for v in mesh.vertices),
            max(v.co.y for v in mesh.vertices),
            max(v.co.z for v in mesh.vertices),
        )
    )
    size = maximum - minimum
    size = Vector((max(size.x, 1e-6), max(size.y, 1e-6), max(size.z, 1e-6)))
    for polygon in mesh.polygons:
        normal = polygon.normal
        axis = max(range(3), key=lambda i: abs(normal[i]))
        for loop_index in polygon.loop_indices:
            co = mesh.vertices[mesh.loops[loop_index].vertex_index].co
            if axis == 0:
                u, v = co.y, co.z
                su, sv = size.y, size.z
                mu, mv = minimum.y, minimum.z
            elif axis == 1:
                u, v = co.x, co.z
                su, sv = size.x, size.z
                mu, mv = minimum.x, minimum.z
            else:
                u, v = co.x, co.y
                su, sv = size.x, size.y
                mu, mv = minimum.x, minimum.y
            uv_layer.data[loop_index].uv = ((u - mu) / su, (v - mv) / sv)


def make_spherical_uv(obj):
    mesh = obj.data
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for polygon in mesh.polygons:
        for loop_index in polygon.loop_indices:
            co = mesh.vertices[mesh.loops[loop_index].vertex_index].co
            direction = co.normalized() if co.length > 1e-9 else Vector((0.0, 0.0, 1.0))
            u = 0.5 + math.atan2(direction.y, direction.x) / (2.0 * math.pi)
            v = 0.5 + math.asin(max(-1.0, min(1.0, direction.z))) / math.pi
            uv_layer.data[loop_index].uv = (u, v)


def create_mesh_object(
    name,
    vertices,
    faces,
    collection,
    materials,
    material_indices=None,
    smooth_faces=None,
    uv_mode="box",
    location=None,
    parent=None,
    visible_camera=True,
    visible_diffuse=True,
    visible_glossy=True,
    visible_transmission=True,
    visible_shadow=True,
    **custom,
):
    mesh = bpy.data.meshes.new(name + " | Mesh")
    mesh.from_pydata([tuple(v) for v in vertices], [], [tuple(f) for f in faces])
    mesh.update()
    mesh.validate(verbose=False)
    for material in materials:
        mesh.materials.append(material)
    if material_indices is not None:
        for polygon, index in zip(mesh.polygons, material_indices):
            polygon.material_index = int(index)
    if smooth_faces is not None:
        for polygon, smooth in zip(mesh.polygons, smooth_faces):
            polygon.use_smooth = bool(smooth)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    ensure_outward(obj)
    if uv_mode == "sphere":
        make_spherical_uv(obj)
    elif uv_mode == "box":
        make_box_uv(obj)
    if location is not None:
        obj.location = Vector(location)
    if parent is not None:
        set_parent_keep_world(obj, parent)
    obj.visible_camera = bool(visible_camera)
    obj.visible_diffuse = bool(visible_diffuse)
    obj.visible_glossy = bool(visible_glossy)
    obj.visible_transmission = bool(visible_transmission)
    obj.visible_shadow = bool(visible_shadow)
    add_custom(obj, stage=5, revision=1, **custom)
    return obj


# ---------------------------------------------------------------------------
# Geometry primitives


def basis_from_z(z_axis, x_hint=Vector((1.0, 0.0, 0.0))):
    z = Vector(z_axis).normalized()
    x = Vector(x_hint) - z * Vector(x_hint).dot(z)
    if x.length < 1e-6:
        x = Vector((0.0, 1.0, 0.0)) - z * z.y
    x.normalize()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed()


def uv_sphere_data(radius, u_segments=64, v_segments=32):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(
        bm, u_segments=u_segments, v_segments=v_segments, radius=radius
    )
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    bm.faces.ensure_lookup_table()
    vertices = [vertex.co.copy() for vertex in bm.verts]
    faces = [tuple(vertex.index for vertex in face.verts) for face in bm.faces]
    bm.free()
    return vertices, faces


def icosphere_data(radius, subdivisions=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius)
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    bm.faces.ensure_lookup_table()
    vertices = [vertex.co.copy() for vertex in bm.verts]
    faces = [tuple(vertex.index for vertex in face.verts) for face in bm.faces]
    bm.free()
    return vertices, faces


def torus_data(major_radius, minor_radius, major_segments=48, minor_segments=8):
    vertices = []
    faces = []
    for index in range(major_segments):
        theta = 2.0 * math.pi * index / major_segments
        for minor_index in range(minor_segments):
            phi = 2.0 * math.pi * minor_index / minor_segments
            radius = major_radius + minor_radius * math.cos(phi)
            vertices.append(
                Vector(
                    (
                        radius * math.cos(theta),
                        radius * math.sin(theta),
                        minor_radius * math.sin(phi),
                    )
                )
            )
    for index in range(major_segments):
        next_index = (index + 1) % major_segments
        for minor_index in range(minor_segments):
            next_minor = (minor_index + 1) % minor_segments
            faces.append(
                (
                    index * minor_segments + minor_index,
                    next_index * minor_segments + minor_index,
                    next_index * minor_segments + next_minor,
                    index * minor_segments + next_minor,
                )
            )
    return vertices, faces



def cone_data(base, tip, base_radius, segments=8):
    base = Vector(base)
    tip = Vector(tip)
    axis = tip - base
    if axis.length < 1e-9:
        return [], []
    basis = basis_from_z(axis)
    vertices = []
    for index in range(segments):
        angle = 2.0 * math.pi * index / segments
        vertices.append(
            base + basis @ Vector((math.cos(angle) * base_radius, math.sin(angle) * base_radius, 0.0))
        )
    tip_index = len(vertices)
    vertices.append(tip)
    faces = []
    for index in range(segments):
        next_index = (index + 1) % segments
        faces.append((index, next_index, tip_index))
    faces.append(tuple(range(segments - 1, -1, -1)))
    return vertices, faces


def octahedron_data(center, direction, length, width, depth=None):
    center = Vector(center)
    if depth is None:
        depth = width
    basis = basis_from_z(direction)
    half_length = length * 0.5
    half_width = width * 0.5
    half_depth = depth * 0.5
    local = [
        Vector((half_length, 0.0, 0.0)),
        Vector((-half_length, 0.0, 0.0)),
        Vector((0.0, half_width, 0.0)),
        Vector((0.0, -half_width, 0.0)),
        Vector((0.0, 0.0, half_depth)),
        Vector((0.0, 0.0, -half_depth)),
    ]
    vertices = [center + basis @ point for point in local]
    faces = [
        (0, 2, 4), (0, 4, 3), (0, 3, 5), (0, 5, 2),
        (1, 4, 2), (1, 3, 4), (1, 5, 3), (1, 2, 5),
    ]
    return vertices, faces


def tube_data(points, radii, segments=8):
    points = [Vector(point) for point in points]
    if len(points) < 2:
        return [], []
    radii = [float(radius) for radius in radii]
    if len(radii) != len(points):
        radii = [radii[0]] * len(points)
    vertices = []
    frames = []
    previous_normal = None
    for index, point in enumerate(points):
        if index == 0:
            tangent = points[1] - points[0]
        elif index == len(points) - 1:
            tangent = points[-1] - points[-2]
        else:
            tangent = points[index + 1] - points[index - 1]
        tangent.normalize()
        if previous_normal is None:
            reference = Vector((0.0, 0.0, 1.0))
            if abs(tangent.dot(reference)) > 0.92:
                reference = Vector((1.0, 0.0, 0.0))
            normal = tangent.cross(reference)
            if normal.length < 1e-6:
                normal = tangent.cross(Vector((0.0, 1.0, 0.0)))
            normal.normalize()
        else:
            normal = previous_normal - tangent * previous_normal.dot(tangent)
            if normal.length < 1e-6:
                reference = Vector((0.0, 0.0, 1.0))
                if abs(tangent.dot(reference)) > 0.92:
                    reference = Vector((1.0, 0.0, 0.0))
                normal = tangent.cross(reference)
            normal.normalize()
        binormal = tangent.cross(normal).normalized()
        previous_normal = normal
        frames.append((normal, binormal))
        for segment in range(segments):
            angle = 2.0 * math.pi * segment / segments
            offset = (
                normal * math.cos(angle) * radii[index]
                + binormal * math.sin(angle) * radii[index]
            )
            vertices.append(point + offset)
    faces = []
    for index in range(len(points) - 1):
        for segment in range(segments):
            next_segment = (segment + 1) % segments
            a = index * segments + segment
            b = index * segments + next_segment
            c = (index + 1) * segments + next_segment
            d = (index + 1) * segments + segment
            faces.append((a, b, c, d))
    start_center = len(vertices)
    vertices.append(points[0])
    for segment in range(segments):
        next_segment = (segment + 1) % segments
        faces.append((start_center, next_segment, segment))
    end_center = len(vertices)
    vertices.append(points[-1])
    base = (len(points) - 1) * segments
    for segment in range(segments):
        next_segment = (segment + 1) % segments
        faces.append((end_center, base + segment, base + next_segment))
    return vertices, faces


def ribbon_data(points, widths, thickness, side_hint=None):
    points = [Vector(point) for point in points]
    if len(points) < 2:
        return [], []
    widths = [max(float(width), 0.0008) for width in widths]
    if len(widths) != len(points):
        widths = [widths[0]] * len(points)
    vertices = []
    for index, point in enumerate(points):
        if index == 0:
            tangent = points[1] - points[0]
        elif index == len(points) - 1:
            tangent = points[-1] - points[-2]
        else:
            tangent = points[index + 1] - points[index - 1]
        tangent.normalize()
        if callable(side_hint):
            hint = Vector(side_hint(index, point))
        elif side_hint is not None:
            hint = Vector(side_hint)
        else:
            hint = Vector((point.x, point.y, 0.0))
        side = tangent.cross(hint)
        if side.length < 1e-6:
            side = tangent.cross(Vector((0.0, 0.0, 1.0)))
        if side.length < 1e-6:
            side = tangent.cross(Vector((0.0, 1.0, 0.0)))
        side.normalize()
        normal = side.cross(tangent).normalized()
        half_width = widths[index] * 0.5
        half_thickness = thickness * 0.5
        vertices.extend(
            [
                point - side * half_width - normal * half_thickness,
                point + side * half_width - normal * half_thickness,
                point + side * half_width + normal * half_thickness,
                point - side * half_width + normal * half_thickness,
            ]
        )
    faces = []
    for index in range(len(points) - 1):
        a = index * 4
        b = (index + 1) * 4
        faces.append((a, a + 1, b + 1, b))
        faces.append((a + 1, a + 2, b + 2, b + 1))
        faces.append((a + 2, a + 3, b + 3, b + 2))
        faces.append((a + 3, a, b, b + 3))
    faces.append((0, 3, 2, 1))
    end = (len(points) - 1) * 4
    faces.append((end, end + 1, end + 2, end + 3))
    return vertices, faces


def leaf_data(length, width, thickness, subdivisions=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=0.5)
    bm.verts.ensure_lookup_table()
    for vertex in bm.verts:
        x, y, z = vertex.co
        taper = 1.0 - max(0.0, min(1.0, (x + 0.5))) * 0.72
        vertex.co.x = x * length
        vertex.co.y = y * width * taper
        vertex.co.z = z * thickness * taper
    bm.verts.index_update()
    bm.faces.ensure_lookup_table()
    vertices = [vertex.co.copy() for vertex in bm.verts]
    faces = [tuple(vertex.index for vertex in face.verts) for face in bm.faces]
    bm.free()
    return vertices, faces


def transform_vertices(vertices, basis, origin):
    return [Vector(origin) + basis @ Vector(vertex) for vertex in vertices]


# ---------------------------------------------------------------------------
# Materials


def principled(material):
    return next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")


def new_principled_material(name):
    material = bpy.data.materials.get(name)
    if material is not None:
        bpy.data.materials.remove(material)
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.node_tree.nodes.clear()
    output = material.node_tree.nodes.new("ShaderNodeOutputMaterial")
    shader = material.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    material.node_tree.links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    return material, shader


def make_glass_material():
    material, shader = new_principled_material(GLASS)
    shader.inputs["Base Color"].default_value = (0.86, 0.93, 1.0, 1.0)
    shader.inputs["Metallic"].default_value = 0.0
    shader.inputs["Roughness"].default_value = 0.06
    shader.inputs["IOR"].default_value = 1.08
    shader.inputs["Specular IOR Level"].default_value = 0.30
    shader.inputs["Transmission Weight"].default_value = 1.0
    shader.inputs["Thin Wall"].default_value = True
    shader.inputs["Coat Weight"].default_value = 0.0
    shader.inputs["Coat Roughness"].default_value = 0.02
    shader.inputs["Alpha"].default_value = 1.0
    shader.inputs["Emission Strength"].default_value = 0.0
    material["stage"] = 5
    material["revision"] = 1
    material["material_family"] = "containment_glass"
    material["transmission_weight"] = 1.0
    material["thin_wall"] = True
    material["emission_strength"] = 0.0
    return material


def make_energy_material(name, base_color, emission_color, strength, roughness=0.50, coat=0.0):
    material, shader = new_principled_material(name)
    # A lit base tinted by the emission colour lets the existing review
    # lights give the forms shading, so they read as volumes rather than
    # flat luminous cutouts. The emission layer remains dominant.
    lit_base = tuple(min(1.0, channel * 0.34) for channel in emission_color)
    shader.inputs["Base Color"].default_value = (*lit_base, 1.0)
    shader.inputs["Metallic"].default_value = 0.0
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["IOR"].default_value = 1.45
    shader.inputs["Specular IOR Level"].default_value = 0.30
    shader.inputs["Coat Weight"].default_value = coat
    shader.inputs["Coat Roughness"].default_value = 0.08
    shader.inputs["Alpha"].default_value = 1.0
    shader.inputs["Emission Color"].default_value = (*emission_color, 1.0)
    shader.inputs["Emission Strength"].default_value = float(strength)

    # Static procedural variation and a grazing-angle boost keep the
    # emissive forms from reading as flat cutouts. No animation or noise
    # driver is used; both textures are fixed procedural shader nodes.
    tree = material.node_tree
    coordinates = tree.nodes.new("ShaderNodeTexCoord")
    noise = tree.nodes.new("ShaderNodeTexNoise")
    color_ramp = tree.nodes.new("ShaderNodeValToRGB")
    layer = tree.nodes.new("ShaderNodeLayerWeight")
    falloff = tree.nodes.new("ShaderNodeMapRange")
    strength_multiply = tree.nodes.new("ShaderNodeMath")
    noise.inputs["Scale"].default_value = 42.0
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.62
    noise.inputs["Distortion"].default_value = 0.25
    color_ramp.color_ramp.elements[0].position = 0.28
    color_ramp.color_ramp.elements[0].color = (
        min(1.0, emission_color[0] * 0.55),
        min(1.0, emission_color[1] * 0.55),
        min(1.0, emission_color[2] * 0.55),
        1.0,
    )
    color_ramp.color_ramp.elements[1].position = 0.74
    color_ramp.color_ramp.elements[1].color = (
        min(1.0, emission_color[0] * 1.18),
        min(1.0, emission_color[1] * 1.18),
        min(1.0, emission_color[2] * 1.18),
        1.0,
    )
    layer.inputs["Blend"].default_value = 0.5
    falloff.inputs["From Min"].default_value = 0.0
    falloff.inputs["From Max"].default_value = 1.0
    falloff.inputs["To Min"].default_value = 0.78
    falloff.inputs["To Max"].default_value = 1.08
    strength_multiply.operation = "MULTIPLY"
    strength_multiply.inputs[1].default_value = float(strength)
    tree.links.new(coordinates.outputs["Object"], noise.inputs["Vector"])
    tree.links.new(noise.outputs["Fac"], color_ramp.inputs["Fac"])
    tree.links.new(color_ramp.outputs["Color"], shader.inputs["Emission Color"])
    tree.links.new(layer.outputs["Facing"], falloff.inputs["Value"])
    tree.links.new(falloff.outputs["Result"], strength_multiply.inputs[0])
    tree.links.new(strength_multiply.outputs["Value"], shader.inputs["Emission Strength"])
    material["stage"] = 5
    material["revision"] = 1
    material["material_family"] = "contained_elemental_energy"
    material["active_emission"] = True
    material["static_emission"] = True
    material["emission_policy"] = "camera_transmission_glossy_only"
    material["emission_strength"] = round(float(strength), 6)
    material["emission_color"] = jsonable(emission_color)
    material.diffuse_color = (*emission_color, 1.0)
    return material


def build_materials():
    materials = {GLASS: make_glass_material()}
    specs = {
        ENERGY["Fire"]["heart"]: ((0.30, 0.040, 0.0), (1.0, 0.48, 0.015), 2.4),
        ENERGY["Fire"]["flame"]: ((0.12, 0.006, 0.0), (0.95, 0.06, 0.0), 0.9),
        ENERGY["Fire"]["flame_hot"]: ((0.20, 0.020, 0.0), (1.0, 0.45, 0.010), 1.6),
        ENERGY["Fire"]["ember"]: ((0.24, 0.040, 0.0), (1.0, 0.62, 0.045), 2.0),
        ENERGY["Fire"]["ember_dark"]: ((0.06, 0.0, 0.0), (0.60, 0.02, 0.0), 0.6),
        ENERGY["Frost"]["heart"]: ((0.10, 0.22, 0.40), (0.55, 0.92, 1.0), 2.0),
        ENERGY["Frost"]["crystal"]: ((0.05, 0.16, 0.32), (0.15, 0.55, 1.0), 1.5),
        ENERGY["Frost"]["shard"]: ((0.03, 0.10, 0.24), (0.08, 0.30, 0.90), 0.9),
        ENERGY["Frost"]["dust"]: ((0.20, 0.30, 0.42), (0.70, 0.90, 1.0), 1.8),
        ENERGY["Frost"]["mist"]: ((0.05, 0.10, 0.20), (0.20, 0.45, 0.90), 0.4),
        ENERGY["Nature"]["seed"]: ((0.02, 0.04, 0.01), (0.06, 0.20, 0.01), 0.35),
        ENERGY["Nature"]["heart"]: ((0.10, 0.32, 0.03), (0.25, 1.0, 0.08), 1.6),
        ENERGY["Nature"]["vine"]: ((0.03, 0.08, 0.01), (0.06, 0.40, 0.02), 0.7),
        ENERGY["Nature"]["leaf"]: ((0.05, 0.20, 0.02), (0.20, 0.90, 0.04), 1.3),
        ENERGY["Nature"]["spore"]: ((0.20, 0.30, 0.03), (0.70, 1.0, 0.10), 1.6),
        ENERGY["Arcane"]["core"]: ((0.04, 0.003, 0.22), (0.12, 0.010, 0.70), 0.8),
        ENERGY["Arcane"]["filament"]: ((0.03, 0.003, 0.22), (0.10, 0.010, 0.60), 0.7),
        ENERGY["Arcane"]["accent"]: ((0.18, 0.030, 0.65), (0.45, 0.12, 1.0), 1.6),
        ENERGY["Arcane"]["node"]: ((0.16, 0.020, 0.60), (0.45, 0.10, 1.0), 1.5),
    }
    for material_name, (base, emission, strength) in specs.items():
        materials[material_name] = make_energy_material(
            material_name, base, emission, strength
        )
    return materials


# ---------------------------------------------------------------------------
# Elemental cores


class CoreBuilder:
    def __init__(self, material_names, materials):
        self.material_names = list(material_names)
        self.materials = materials
        self.vertices = []
        self.faces = []
        self.material_indices = []
        self.smooth_faces = []

    def add(self, vertices, faces, material_name, smooth=True):
        if not faces:
            return
        material_index = self.material_names.index(material_name)
        offset = len(self.vertices)
        self.vertices.extend(Vector(vertex) for vertex in vertices)
        for face in faces:
            self.faces.append(tuple(offset + index for index in face))
            self.material_indices.append(material_index)
            self.smooth_faces.append(bool(smooth))

    def add_tube(self, points, radii, material_name, segments=8, smooth=True):
        vertices, faces = tube_data(points, radii, segments=segments)
        self.add(vertices, faces, material_name, smooth=smooth)

    def add_gradient_tube(self, points, radii, material_names, segments=8, smooth=True):
        count = len(material_names)
        if count == 1:
            self.add_tube(points, radii, material_names[0], segments=segments, smooth=smooth)
            return
        length = len(points) - 1
        for part, material_name in enumerate(material_names):
            start = int(round(length * part / count))
            end = int(round(length * (part + 1) / count))
            self.add_tube(
                points[start : end + 1],
                radii[start : end + 1],
                material_name,
                segments=segments,
                smooth=smooth,
            )

    def add_ribbon(self, points, widths, thickness, material_name, side_hint=None):
        vertices, faces = ribbon_data(points, widths, thickness, side_hint=side_hint)
        self.add(vertices, faces, material_name, smooth=True)

    def add_gradient_ribbon(self, points, widths, thickness, material_names, side_hint=None):
        count = len(material_names)
        if count == 1:
            self.add_ribbon(points, widths, thickness, material_names[0], side_hint=side_hint)
            return
        length = len(points) - 1
        for part, material_name in enumerate(material_names):
            start = int(round(length * part / count))
            end = int(round(length * (part + 1) / count))
            self.add_ribbon(
                points[start : end + 1],
                widths[start : end + 1],
                thickness,
                material_name,
                side_hint=side_hint,
            )

    def add_blob(
        self,
        center,
        radius,
        material_name,
        subdivisions=3,
        scale=(1.0, 1.0, 1.0),
        seed=0.0,
        amplitude=0.16,
        frequency=7.0,
        smooth=True,
    ):
        vertices, faces = icosphere_data(radius, subdivisions=subdivisions)
        center = Vector(center)
        offset = Vector((seed * 1.7, seed * 2.3, seed * 3.1))
        shaped = []
        for vertex in vertices:
            point = Vector(
                (
                    vertex.x * scale[0],
                    vertex.y * scale[1],
                    vertex.z * scale[2],
                )
            )
            direction = point.normalized() if point.length > 1e-9 else Vector((0.0, 0.0, 1.0))
            wobble = mnoise.noise_vector(point * frequency + offset)
            point = point + direction * (radius * amplitude * wobble.dot(direction))
            shaped.append(center + point)
        self.add(shaped, faces, material_name, smooth=smooth)

    def add_petal(self, base, tip, width, thickness, bend, material_names, twist=0.0):
        base = Vector(base)
        tip = Vector(tip)
        bend = Vector(bend)
        steps = 20
        sides = 7
        rings = []
        for step in range(steps):
            t = step / (steps - 1)
            spine = base.lerp(tip, t) + bend * (math.sin(math.pi * t) * 0.030)
            tangent = (tip - base) + bend * (math.pi * math.cos(math.pi * t) * 0.030)
            tangent.normalize()
            travel = tangent.cross(Vector((0.0, 0.0, 1.0)))
            if travel.length < 1e-4:
                travel = tangent.cross(Vector((1.0, 0.0, 0.0)))
            travel.normalize()
            normal = travel.cross(tangent).normalized()
            angle_twist = twist * t
            side_dir = travel * math.cos(angle_twist) + normal * math.sin(angle_twist)
            norm_dir = normal * math.cos(angle_twist) - travel * math.sin(angle_twist)
            profile = (0.06 + 0.94 * math.sin(math.pi * min(1.0, t)) ** 0.70) * (
                1.0 - 0.93 * t ** 0.90
            )
            wobble = mnoise.noise_vector(spine * 42.0 + Vector((3.1, 1.7, 5.3)))
            ring = []
            for side_index in range(sides):
                angle = 2.0 * math.pi * side_index / sides
                offset = side_dir * (math.cos(angle) * width * profile) + norm_dir * (
                    math.sin(angle) * thickness * profile
                )
                offset += (side_dir * wobble.x + norm_dir * wobble.z) * (0.0070 * profile)
                ring.append(spine + offset)
            rings.append(ring)
        offset = len(self.vertices)
        for ring in rings:
            self.vertices.extend(ring)
        third = steps // 3
        for step in range(steps - 1):
            material_name = material_names[0 if step < third else (1 if step < 2 * third else 2)]
            material_index = self.material_names.index(material_name)
            start = offset + step * sides
            following = start + sides
            for side_index in range(sides):
                self.faces.append(
                    (
                        start + side_index,
                        start + (side_index + 1) % sides,
                        following + (side_index + 1) % sides,
                        following + side_index,
                    )
                )
                self.material_indices.append(material_index)
                self.smooth_faces.append(True)
        for cap, material_name in (
            (tuple(offset + index for index in range(sides)), material_names[0]),
            (
                tuple(
                    reversed(
                        [offset + (steps - 1) * sides + index for index in range(sides)]
                    )
                ),
                material_names[2],
            ),
        ):
            material_index = self.material_names.index(material_name)
            self.faces.append(cap)
            self.material_indices.append(material_index)
            self.smooth_faces.append(True)

    def add_stretched_blob(self, center, direction, length, width, material_name):
        vertices, faces = icosphere_data(1.0, subdivisions=1)
        basis = basis_from_z(direction)
        shaped = [
            Vector(center) + basis @ Vector((vertex.x * width, vertex.y * width, vertex.z * length * 0.5))
            for vertex in vertices
        ]
        self.add(shaped, faces, material_name, smooth=True)

    def add_cone(self, base, tip, radius, material_name, segments=8, smooth=True):
        vertices, faces = cone_data(base, tip, radius, segments=segments)
        self.add(vertices, faces, material_name, smooth=smooth)

    def add_icosphere(self, center, radius, material_name, subdivisions=2, scale=None, smooth=True):
        vertices, faces = icosphere_data(radius, subdivisions=subdivisions)
        center = Vector(center)
        if scale is not None:
            vertices = [
                center + Vector((vertex.x * scale[0], vertex.y * scale[1], vertex.z * scale[2]))
                for vertex in vertices
            ]
        else:
            vertices = [center + vertex for vertex in vertices]
        self.add(vertices, faces, material_name, smooth=smooth)

    def add_leaf(self, origin, direction, normal_hint, length, width, thickness, material_name):
        vertices, faces = leaf_data(length, width, thickness)
        x_axis = Vector(direction).normalized()
        z_axis = Vector(normal_hint) - x_axis * Vector(normal_hint).dot(x_axis)
        if z_axis.length < 1e-6:
            z_axis = x_axis.cross(Vector((0.0, 0.0, 1.0)))
        z_axis.normalize()
        y_axis = z_axis.cross(x_axis).normalized()
        basis = Matrix((x_axis, y_axis, z_axis)).transposed()
        self.add(transform_vertices(vertices, basis, origin), faces, material_name, smooth=True)


def random_unit(rng):
    while True:
        value = Vector(
            (
                rng.uniform(-1.0, 1.0),
                rng.uniform(-1.0, 1.0),
                rng.uniform(-1.0, 1.0),
            )
        )
        if 0.05 < value.length <= 1.0:
            return value.normalized()


def random_orthogonal(direction, rng):
    direction = Vector(direction).normalized()
    candidate = random_unit(rng)
    orthogonal = candidate - direction * candidate.dot(direction)
    if orthogonal.length < 1e-5:
        candidate = Vector((0.0, 0.0, 1.0)) if abs(direction.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        orthogonal = candidate - direction * candidate.dot(direction)
    return orthogonal.normalized()


def build_fire(builder):
    rng = random.Random(5001)
    heart = ENERGY["Fire"]["heart"]
    hot = ENERGY["Fire"]["flame_hot"]
    flame = ENERGY["Fire"]["flame"]
    ember = ENERGY["Fire"]["ember"]
    ember_dark = ENERGY["Fire"]["ember_dark"]

    # A dim molten mass anchors the bloom and fills the gaps between tongues.
    builder.add_blob(
        Vector((0.0, 0.0, -0.034)),
        0.050,
        ember_dark,
        subdivisions=3,
        scale=(1.04, 1.04, 0.90),
        seed=1.4,
        amplitude=0.22,
        frequency=48.0,
    )

    # A hot heart that stays visible between the inner flame tongues.
    builder.add_blob(
        Vector((0.0, 0.0, 0.026)),
        0.038,
        heart,
        subdivisions=4,
        scale=(1.0, 1.0, 1.10),
        seed=2.0,
        amplitude=0.20,
        frequency=55.0,
    )
    builder.add_blob(
        Vector((0.008, -0.005, 0.036)),
        0.024,
        hot,
        subdivisions=3,
        scale=(1.0, 1.0, 1.16),
        seed=4.0,
        amplitude=0.16,
        frequency=60.0,
    )
    builder.add_blob(
        Vector((0.002, -0.001, 0.046)),
        0.014,
        ember,
        subdivisions=3,
        scale=(1.0, 1.0, 1.12),
        seed=5.2,
        amplitude=0.12,
        frequency=64.0,
    )

    def plume(
        count,
        base_radius,
        base_z,
        width_lo,
        width_hi,
        tip_z_lo,
        tip_z_hi,
        radial_lo,
        radial_hi,
        bend_up,
        phase_offset,
        palette,
    ):
        for index in range(count):
            phase = (
                index * (2.0 * math.pi / count)
                + phase_offset
                + rng.uniform(-0.22, 0.22)
            )
            spoke = base_radius + rng.uniform(-0.007, 0.007)
            base = Vector(
                (
                    spoke * math.cos(phase),
                    spoke * math.sin(phase),
                    base_z + rng.uniform(-0.008, 0.008),
                )
            )
            radial = rng.uniform(radial_lo, radial_hi)
            tip = Vector(
                (
                    radial * math.cos(phase + rng.uniform(-0.42, 0.42)),
                    radial * math.sin(phase + rng.uniform(-0.42, 0.42)),
                    rng.uniform(tip_z_lo, tip_z_hi),
                )
            )
            if tip.length > 0.150:
                tip = tip * (0.150 / tip.length)
            tangent = Vector((-math.sin(phase), math.cos(phase), 0.0))
            builder.add_petal(
                base,
                tip,
                rng.uniform(width_lo, width_hi),
                0.0052,
                tangent * rng.uniform(0.30, 0.85) + Vector((0.0, 0.0, bend_up)),
                palette,
                twist=rng.uniform(-1.25, 1.25),
            )

    # Broad outer licks, a dense middle crown and a tall central plume.
    plume(
        13,
        0.040,
        -0.060,
        0.016,
        0.024,
        0.040,
        0.092,
        0.070,
        0.108,
        0.10,
        0.20,
        (ember_dark, flame, hot),
    )
    plume(
        15,
        0.028,
        -0.050,
        0.014,
        0.021,
        0.078,
        0.126,
        0.020,
        0.070,
        0.12,
        0.77,
        (ember_dark, flame, hot),
    )
    plume(
        5,
        0.014,
        0.045,
        0.012,
        0.018,
        0.136,
        0.155,
        0.002,
        0.020,
        0.08,
        0.42,
        (flame, hot, ember),
    )
    # A short, hot inner crown leaves the luminous heart exposed.
    plume(
        7,
        0.026,
        -0.014,
        0.008,
        0.013,
        0.050,
        0.092,
        0.020,
        0.040,
        0.16,
        1.31,
        (flame, hot, ember),
    )

    # Low tongues curl around the base of the bloom.
    for index in range(5):
        phase = index * (2.0 * math.pi / 5.0) + 0.65
        base = Vector((0.026 * math.cos(phase), 0.026 * math.sin(phase), -0.048))
        radial = rng.uniform(0.046, 0.072)
        tip = Vector(
            (
                radial * math.cos(phase + rng.uniform(-0.28, 0.28)),
                radial * math.sin(phase + rng.uniform(-0.28, 0.28)),
                rng.uniform(-0.124, -0.086),
            )
        )
        tangent = Vector((-math.sin(phase), math.cos(phase), 0.0))
        builder.add_petal(
            base,
            tip,
            rng.uniform(0.011, 0.016),
            0.0050,
            tangent * 0.30 + Vector((0.0, 0.0, -0.20)),
            (ember_dark, flame, hot),
            twist=rng.uniform(-0.7, 0.7),
        )

    # Embers suspended in the containment volume.
    for index in range(45):
        direction = random_unit(rng)
        center = direction * rng.uniform(0.080, 0.148)
        size = rng.uniform(0.0014, 0.0038)
        builder.add_icosphere(
            center,
            size,
            ember if index % 3 == 0 else hot,
            subdivisions=1,
            smooth=True,
        )


def build_frost(builder):
    rng = random.Random(7003)
    heart = ENERGY["Frost"]["heart"]
    crystal = ENERGY["Frost"]["crystal"]
    shard = ENERGY["Frost"]["shard"]
    dust = ENERGY["Frost"]["dust"]

    # A faceted, glowing star heart with a white-hot centre.
    builder.add_blob(
        Vector((0.0, 0.0, 0.0)),
        0.032,
        heart,
        subdivisions=4,
        scale=(1.0, 1.0, 1.08),
        seed=2.3,
        amplitude=0.18,
        frequency=55.0,
    )
    builder.add_blob(
        Vector((0.0, 0.0, 0.004)),
        0.018,
        dust,
        subdivisions=3,
        scale=(1.0, 1.0, 1.10),
        seed=3.8,
        amplitude=0.12,
        frequency=60.0,
    )

    def snowflake_arm(direction, reach, base_radius, branch_scale, material):
        direction = Vector(direction).normalized()
        side = random_orthogonal(direction, rng)
        builder.add_cone(
            direction * 0.016,
            direction * reach,
            base_radius,
            material,
            segments=8,
            smooth=False,
        )
        for distance in (0.36, 0.58, 0.76):
            base = direction * (reach * distance)
            for sign in (-1.0, 1.0):
                branch = (direction * 0.52 + side * (0.86 * sign)).normalized()
                builder.add_cone(
                    base,
                    base + branch * (reach * 0.26 * branch_scale),
                    base_radius * 0.46,
                    material,
                    segments=6,
                    smooth=False,
                )

    # Primary six-armed snowflake in the XY plane.
    for index in range(6):
        angle = index * math.pi / 3.0
        snowflake_arm(
            (math.cos(angle), math.sin(angle), 0.0),
            0.150,
            0.0152,
            1.0,
            crystal,
        )
    # A second tilted, shorter six-armed star gives the core real depth.
    tilt = math.radians(58.0)
    for index in range(6):
        angle = index * math.pi / 3.0 + math.pi / 6.0
        direction = Vector(
            (
                math.cos(angle),
                math.sin(angle) * math.cos(tilt),
                math.sin(angle) * math.sin(tilt),
            )
        )
        snowflake_arm(direction, 0.120, 0.0122, 0.82, shard)
    # Axial spikes complete the three-dimensional star.
    for direction in (Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, -1.0))):
        builder.add_cone(
            direction * 0.016,
            direction * 0.138,
            0.0120,
            crystal,
            segments=8,
            smooth=False,
        )

    # Suspended ice shards.
    for index in range(16):
        direction = random_unit(rng)
        center = direction * rng.uniform(0.092, 0.142)
        shard_direction = random_orthogonal(direction, rng)
        length = rng.uniform(0.018, 0.036)
        width = rng.uniform(0.006, 0.012)
        vertices, faces = octahedron_data(center, shard_direction, length, width, width)
        builder.add(vertices, faces, shard if index % 3 else crystal, smooth=False)

    # Ice dust suspended through the volume.
    for index in range(48):
        direction = random_unit(rng)
        center = direction * rng.uniform(0.050, 0.148)
        size = rng.uniform(0.0012, 0.0034)
        builder.add_icosphere(center, size, dust, subdivisions=1, smooth=True)


def build_nature(builder):
    rng = random.Random(9007)
    seed = ENERGY["Nature"]["seed"]
    heart = ENERGY["Nature"]["heart"]
    vine = ENERGY["Nature"]["vine"]
    leaf = ENERGY["Nature"]["leaf"]
    spore = ENERGY["Nature"]["spore"]

    # A small dark seed pod below an exposed, glowing living heart.
    builder.add_blob(
        Vector((0.0, 0.0, -0.052)),
        0.030,
        seed,
        subdivisions=4,
        scale=(0.95, 0.95, 1.0),
        seed=4.4,
        amplitude=0.20,
        frequency=40.0,
    )
    builder.add_blob(
        Vector((0.0, 0.0, 0.000)),
        0.029,
        heart,
        subdivisions=4,
        scale=(1.0, 1.0, 1.08),
        seed=6.1,
        amplitude=0.20,
        frequency=55.0,
    )
    builder.add_blob(
        Vector((0.010, -0.006, 0.010)),
        0.012,
        spore,
        subdivisions=3,
        scale=(1.0, 1.0, 1.10),
        seed=7.2,
        amplitude=0.14,
        frequency=60.0,
    )

    leaf_count = 0

    def add_leaf_at(position, outward, up_bias=0.45, size=1.0, material=leaf):
        nonlocal leaf_count
        tangent = Vector((-outward.y, outward.x, 0.0))
        if tangent.length < 1e-6:
            tangent = Vector((1.0, 0.0, 0.0))
        direction = (
            tangent * rng.uniform(-0.85, 0.85)
            + Vector((0.0, 0.0, up_bias))
            + outward * 0.22
        ).normalized()
        builder.add_leaf(
            position,
            direction,
            outward,
            rng.uniform(0.046, 0.060) * size,
            rng.uniform(0.027, 0.036) * size,
            0.0042,
            material,
        )
        leaf_count += 1

    # Five curved main branches, each opening into twigs and leaves.
    for branch_index in range(5):
        phase = branch_index * (2.0 * math.pi / 5.0) + 0.35
        start = Vector((0.010 * math.cos(phase), 0.010 * math.sin(phase), -0.034))
        reach = rng.uniform(0.100, 0.128)
        end = Vector(
            (
                reach * math.cos(phase + rng.uniform(-0.35, 0.35)),
                reach * math.sin(phase + rng.uniform(-0.35, 0.35)),
                rng.uniform(0.020, 0.085),
            )
        )
        if end.length > 0.138:
            end = end * (0.138 / end.length)
        control = start.lerp(end, 0.5) + Vector(
            (
                0.030 * math.cos(phase + 0.6),
                0.030 * math.sin(phase + 0.6),
                0.035,
            )
        )
        points = []
        for step in range(18):
            t = step / 17.0
            point = (
                start * ((1.0 - t) ** 2)
                + control * (2.0 * (1.0 - t) * t)
                + end * (t * t)
            )
            points.append(point)
        builder.add_gradient_tube(
            points,
            [0.0082 * (1.0 - 0.72 * (step / 17.0)) + 0.0011 for step in range(18)],
            (vine, vine, leaf),
            segments=7,
            smooth=True,
        )

        outward = Vector((end.x, end.y, 0.0))
        if outward.length < 1e-6:
            outward = Vector((1.0, 0.0, 0.0))
        outward.normalize()

        # Two side twigs, each ending in a leaf.
        for twig_index, twig_t in enumerate((0.52, 0.76)):
            anchor = points[min(17, int(round(twig_t * 17)))]
            twig_direction = (
                outward * 0.62
                + Vector((-outward.y, outward.x, 0.0)) * (0.55 if twig_index % 2 else -0.55)
                + Vector((0.0, 0.0, 0.62))
            ).normalized()
            twig_points = [
                anchor + twig_direction * (0.045 * (step / 6.0))
                + Vector((0.0, 0.0, -0.006 * math.sin(math.pi * step / 6.0)))
                for step in range(7)
            ]
            builder.add_tube(
                twig_points,
                [0.0035 * (1.0 - 0.75 * (step / 6.0)) + 0.0007 for step in range(7)],
                vine,
                segments=5,
                smooth=True,
            )
            twig_out = Vector((twig_points[-1].x, twig_points[-1].y, 0.0))
            if twig_out.length < 1e-6:
                twig_out = outward
            twig_out.normalize()
            add_leaf_at(
                twig_points[-1],
                twig_out,
                up_bias=0.55,
                size=0.88,
                material=spore if twig_index == 0 and branch_index % 2 else leaf,
            )

        # A fork at the tip carries two larger leaves.
        fork_base = points[-2]
        for side in (-1.0, 1.0):
            fork_direction = (
                outward
                + Vector((0.0, 0.0, 0.85))
                + Vector((-outward.y, outward.x, 0.0)) * (0.35 * side)
            ).normalized()
            fork_points = [
                fork_base + fork_direction * (0.040 * (step / 5.0))
                for step in range(6)
            ]
            builder.add_tube(
                fork_points,
                [0.0026 * (1.0 - 0.7 * (step / 5.0)) + 0.0006 for step in range(6)],
                vine,
                segments=5,
                smooth=True,
            )
            fork_out = Vector((fork_points[-1].x, fork_points[-1].y, 0.0))
            if fork_out.length < 1e-6:
                fork_out = outward
            fork_out.normalize()
            add_leaf_at(fork_points[-1], fork_out, up_bias=0.75, size=1.08)

    # Roots curling down from the seed.
    for root_index in range(5):
        angle = root_index * (2.0 * math.pi / 5.0) + 0.5
        points = []
        for step in range(14):
            t = step / 13.0
            radial = 0.016 + 0.082 * t
            points.append(
                Vector(
                    (
                        radial * math.cos(angle + 0.75 * t),
                        radial * math.sin(angle + 0.75 * t),
                        -0.095 - 0.052 * t + 0.010 * math.sin(math.pi * t),
                    )
                )
            )
        builder.add_gradient_tube(
            points,
            [0.0052 * (1.0 - 0.78 * (step / 13.0)) + 0.0008 for step in range(14)],
            (vine, vine, seed),
            segments=5,
            smooth=True,
        )

    # A small crown of leaves above the heart.
    for crown_index in range(5):
        angle = crown_index * (2.0 * math.pi / 5.0) + 1.1
        radial = rng.uniform(0.020, 0.042)
        position = Vector(
            (
                radial * math.cos(angle),
                radial * math.sin(angle),
                rng.uniform(0.072, 0.100),
            )
        )
        outward = Vector((math.cos(angle), math.sin(angle), 0.35)).normalized()
        add_leaf_at(
            position,
            outward,
            up_bias=0.95,
            size=0.92,
            material=spore if crown_index % 2 else leaf,
        )

    # Floating spores fill the air around the living form.
    for index in range(38):
        direction = random_unit(rng)
        center = direction * rng.uniform(0.050, 0.148)
        size = rng.uniform(0.0012, 0.0034)
        builder.add_icosphere(center, size, spore, subdivisions=1, smooth=True)
    return leaf_count


def build_arcane(builder):
    rng = random.Random(11003)
    core = ENERGY["Arcane"]["core"]
    filament = ENERGY["Arcane"]["filament"]
    accent = ENERGY["Arcane"]["accent"]
    node = ENERGY["Arcane"]["node"]

    # A dark violet plasma heart with a small white-violet centre.
    builder.add_blob(
        Vector((0.0, 0.0, 0.0)),
        0.027,
        core,
        subdivisions=4,
        scale=(1.0, 1.0, 1.0),
        seed=6.1,
        amplitude=0.22,
        frequency=50.0,
    )
    # Bright plasma nuclei emerge from the dark heart.
    for index, direction in enumerate(
        (
            Vector((1.0, 0.0, 0.1)),
            Vector((-0.6, 0.7, 0.3)),
            Vector((0.2, -0.9, 0.4)),
            Vector((-0.4, -0.4, -0.8)),
            Vector((0.5, 0.3, -0.8)),
            Vector((-0.8, 0.1, -0.5)),
        )
    ):
        direction.normalize()
        builder.add_icosphere(
            direction * 0.021,
            0.0055 + 0.0012 * (index % 3),
            accent,
            subdivisions=2,
            smooth=True,
        )

    # Three thin tilted rune rings frame the plasma.
    for index, (major, tilt, roll, minor) in enumerate(
        (
            (0.054, 0.34, 0.20, 0.0019),
            (0.082, -0.56, 0.95, 0.0016),
            (0.110, 0.74, 1.72, 0.0014),
        )
    ):
        vertices, faces = torus_data(major, minor, major_segments=64, minor_segments=7)
        axis = Vector((math.sin(tilt), 0.3 * math.cos(tilt), math.cos(tilt)))
        basis = basis_from_z(axis)
        rotated = transform_vertices(vertices, basis, Vector((0.0, 0.0, 0.0)))
        if roll:
            # A small in-plane roll breaks the mechanical gyroscope read.
            rotated = [
                Vector(
                    (
                        point.x * math.cos(roll) - point.y * math.sin(roll),
                        point.x * math.sin(roll) + point.y * math.cos(roll),
                        point.z,
                    )
                )
                for point in rotated
            ]
        builder.add(rotated, faces, filament, smooth=True)

    def add_bolt(direction, reach, base_radius, steps=9):
        direction = Vector(direction).normalized()
        perp1 = random_orthogonal(direction, rng)
        perp2 = direction.cross(perp1).normalized()
        points = []
        for step in range(steps):
            t = step / (steps - 1)
            radial = 0.024 + (reach - 0.024) * t
            sign = -1.0 if step % 2 else 1.0
            lateral = rng.uniform(0.008, 0.020) * sign * (0.6 + 0.4 * t)
            drift = rng.uniform(-0.006, 0.006)
            points.append(direction * radial + perp1 * lateral + perp2 * drift)
        builder.add_gradient_tube(
            points,
            [base_radius * (1.0 - 0.92 * (step / (steps - 1))) + 0.0011 for step in range(steps)],
            (filament, accent, node),
            segments=4,
            smooth=False,
        )
        return points

    # Eight thick, hard-kinked lightning bolts; half of them fork.
    for index in range(8):
        direction = random_unit(rng)
        reach = rng.uniform(0.128, 0.150)
        points = add_bolt(
            direction,
            reach,
            rng.uniform(0.0100, 0.0130),
        )
        if index % 2 == 0:
            anchor = points[4]
            branch_direction = (
                direction * 0.30
                + random_orthogonal(direction, rng) * 0.95
                + Vector((0.0, 0.0, 0.25))
            ).normalized()
            branch_points = [anchor]
            for step in range(1, 5):
                t = step / 4.0
                branch_points.append(
                    anchor
                    + branch_direction * (0.050 * t)
                    + random_orthogonal(branch_direction, rng)
                    * (0.007 * math.sin(math.pi * t))
                )
            builder.add_gradient_tube(
                branch_points,
                [0.0042 * (1.0 - 0.78 * (step / 4.0)) + 0.0007 for step in range(5)],
                (filament, accent, node),
                segments=4,
                smooth=False,
            )
            builder.add_icosphere(
                branch_points[-1],
                0.0058,
                node,
                subdivisions=1,
                smooth=True,
            )
        builder.add_icosphere(
            points[-1],
            rng.uniform(0.0045, 0.0065),
            node,
            subdivisions=1,
            smooth=True,
        )

    # Floating rune shards and spark nodes in the outer volume.
    for index in range(8):
        direction = random_unit(rng)
        center = direction * rng.uniform(0.094, 0.142)
        vertices, faces = octahedron_data(
            center,
            random_orthogonal(direction, rng),
            rng.uniform(0.015, 0.026),
            rng.uniform(0.007, 0.012),
            0.0032,
        )
        builder.add(vertices, faces, accent, smooth=False)
    for index in range(10):
        direction = random_unit(rng)
        builder.add_icosphere(
            direction * rng.uniform(0.045, 0.142),
            rng.uniform(0.0018, 0.0036),
            node,
            subdivisions=1,
            smooth=True,
        )


def build_core(name, center, collection, pivot, materials):
    specs = {
        "Fire": (ENERGY["Fire"]["heart"], build_fire),
        "Frost": (ENERGY["Frost"]["heart"], build_frost),
        "Nature": (ENERGY["Nature"]["leaf"], build_nature),
        "Arcane": (ENERGY["Arcane"]["core"], build_arcane),
    }
    material_names, builder_function = specs[name]
    ordered_names = [material_names]
    for material_name in ENERGY[name].values():
        if material_name not in ordered_names:
            ordered_names.append(material_name)
    builder = CoreBuilder(ordered_names, materials)
    extra = builder_function(builder)
    max_radius = max((vertex.length for vertex in builder.vertices), default=0.0)
    core_scale = 1.0
    if max_radius > CORE_LIMIT:
        core_scale = CORE_LIMIT / max_radius
        builder.vertices = [vertex * core_scale for vertex in builder.vertices]
        max_radius = max((vertex.length for vertex in builder.vertices), default=0.0)
    obj = create_mesh_object(
        "MN5R | Element | %s elemental core" % name,
        builder.vertices,
        builder.faces,
        collection,
        [materials[material_name] for material_name in ordered_names],
        material_indices=builder.material_indices,
        smooth_faces=builder.smooth_faces,
        uv_mode="box",
        location=center,
        parent=pivot,
        visible_camera=True,
        visible_diffuse=False,
        visible_glossy=True,
        visible_transmission=True,
        visible_shadow=False,
        part="elemental_core",
        role="contained_elemental_power",
        element=name,
        center_world_m=[round(float(v), 8) for v in center],
        max_radius_m=round(max_radius, 6),
        material_family="contained_elemental_energy",
        emission_policy="camera_transmission_glossy_only",
        static_emission=True,
        particle_system=False,
        animated_emission=False,
        structure_family=name.lower(),
        extra_geometry=extra,
        core_scale=round(core_scale, 6),
    )
    return obj, max_radius


def build_shell(name, center, collection, pivot, glass):
    vertices, faces = uv_sphere_data(ORB_RADIUS, u_segments=64, v_segments=32)
    obj = create_mesh_object(
        "MN5R | Element | %s containment shell" % name,
        vertices,
        faces,
        collection,
        [glass],
        smooth_faces=[True] * len(faces),
        uv_mode="sphere",
        location=center,
        parent=pivot,
        visible_camera=True,
        visible_diffuse=True,
        visible_glossy=True,
        visible_transmission=True,
        visible_shadow=True,
        part="containment_shell",
        role="elemental_containment",
        element=name,
        center_world_m=[round(float(v), 8) for v in center],
        diameter_m=round(ORB_RADIUS * 2.0, 6),
        material_family="containment_glass",
        thin_wall=True,
        emission_strength=0.0,
    )
    return obj




# ---------------------------------------------------------------------------
# Preservation baseline


def capture_objects():
    rows = {}
    for obj in bpy.data.objects:
        row = {
            "type": obj.type,
            "parent": obj.parent.name if obj.parent else None,
            "matrix_world": [
                [round(float(value), 8) for value in row] for row in obj.matrix_world
            ],
            "collections": sorted(collection.name for collection in obj.users_collection),
        }
        if obj.type == "MESH":
            row.update(mesh_stats(obj))
            row["materials"] = object_materials(obj)
        rows[obj.name] = row
    return rows


def capture_materials():
    return {
        material.name: material_definition(material)
        for material in bpy.data.materials
    }


def capture_images():
    return {
        image.name: {
            "filepath": image.filepath,
            "source": image.source,
            "size": list(image.size),
            "colorspace": image.colorspace_settings.name,
            "packed": bool(image.packed_file),
        }
        for image in bpy.data.images
    }


def capture_scene_state(scene):
    return {
        "use_nodes": bool(scene.use_nodes),
        "compositing_node_group": (
            scene.compositing_node_group.name
            if getattr(scene, "compositing_node_group", None) is not None
            else None
        ),
        "world": scene.world.name if scene.world else None,
        "render_engine": scene.render.engine,
        "cycles": {
            "samples": scene.cycles.samples,
            "max_bounces": scene.cycles.max_bounces,
            "transmission_bounces": scene.cycles.transmission_bounces,
            "glossy_bounces": scene.cycles.glossy_bounces,
            "diffuse_bounces": scene.cycles.diffuse_bounces,
        },
        "view": {
            "transform": scene.view_settings.view_transform,
            "look": scene.view_settings.look,
            "exposure": scene.view_settings.exposure,
            "gamma": scene.view_settings.gamma,
        },
        "lights": {
            obj.name: {
                "type": obj.data.type,
                "location": [round(float(value), 8) for value in obj.matrix_world.translation],
                "energy": round(float(obj.data.energy), 8),
            }
            for obj in scene.objects
            if obj.type == "LIGHT"
        },
    }


def compare_preserved(baseline):
    object_errors = []
    object_pass = []
    removed_objects = set(baseline["removed_object_names"])
    for name, expected in baseline["objects"].items():
        if name in removed_objects:
            continue
        obj = bpy.data.objects.get(name)
        if obj is None:
            object_errors.append({"object": name, "error": "missing"})
            continue
        if obj.type != expected["type"]:
            object_errors.append({"object": name, "error": "type"})
            continue
        current = {
            "type": obj.type,
            "parent": obj.parent.name if obj.parent else None,
            "matrix_world": [
                [round(float(value), 8) for value in row] for row in obj.matrix_world
            ],
            "collections": sorted(collection.name for collection in obj.users_collection),
        }
        if obj.type == "MESH":
            current.update(mesh_stats(obj))
            current["materials"] = object_materials(obj)
        for key, value in current.items():
            if expected.get(key) != value:
                object_errors.append({"object": name, "field": key})
                break
        else:
            object_pass.append(name)
    removed_materials = set(baseline["removed_material_names"])
    material_errors = []
    for name, expected in baseline["materials"].items():
        if name in removed_materials:
            continue
        material = bpy.data.materials.get(name)
        if material is None:
            material_errors.append({"material": name, "error": "missing"})
            continue
        if material_definition(material) != expected:
            material_errors.append({"material": name, "error": "definition"})
    removed_images = set(baseline["removed_image_names"])
    image_errors = []
    for name, expected in baseline["images"].items():
        if name in removed_images:
            continue
        image = bpy.data.images.get(name)
        if image is None:
            image_errors.append({"image": name, "error": "missing"})
            continue
        current = {
            "filepath": image.filepath,
            "source": image.source,
            "size": list(image.size),
            "colorspace": image.colorspace_settings.name,
            "packed": bool(image.packed_file),
        }
        if current != expected:
            image_errors.append({"image": name, "error": "metadata"})
    return {
        "objects_compared": len(baseline["objects"]) - len(removed_objects),
        "objects_passed": len(object_pass),
        "object_errors": object_errors,
        "material_errors": material_errors,
        "image_errors": image_errors,
        "pass": not object_errors and not material_errors and not image_errors,
    }


# ---------------------------------------------------------------------------
# Replacement and validation


def remove_old_bodies():
    removed_objects = []
    removed_materials = []
    removed_images = []
    for name in ELEMENT_ORDER:
        body_name = "MN5 | Element | %s mineral body" % name
        body = bpy.data.objects.get(body_name)
        if body is None:
            raise RuntimeError("Missing Stage 5 mineral body: %s" % body_name)
        mesh = body.data if body.type == "MESH" else None
        bpy.data.objects.remove(body, do_unlink=True)
        if mesh is not None and mesh.users == 0:
            bpy.data.meshes.remove(mesh)
        removed_objects.append(body_name)
    for name in ELEMENT_ORDER:
        material_name = OLD_MINERAL_MATERIALS[name]
        material = bpy.data.materials.get(material_name)
        if material is None:
            continue
        images = []
        if material.use_nodes and material.node_tree is not None:
            for node in material.node_tree.nodes:
                if node.type == "TEX_IMAGE" and node.image is not None:
                    images.append(node.image)
        if material.users == 0:
            bpy.data.materials.remove(material)
            removed_materials.append(material_name)
        for image in images:
            if image.users == 0 and image.name not in removed_images:
                image_name = image.name
                bpy.data.images.remove(image)
                removed_images.append(image_name)
    print("REMOVED", len(removed_objects), "mineral bodies", flush=True)
    print("REMOVED", len(removed_materials), "mineral materials", flush=True)
    print("REMOVED", len(removed_images), "unused mineral maps", flush=True)
    return removed_objects, removed_materials, removed_images


def validate_new_meshes(shells, cores, materials):
    new_meshes = list(shells.values()) + list(cores.values())
    errors = []
    for obj in new_meshes:
        topo = topology(obj)
        if any(topo.values()):
            errors.append({"object": obj.name, **topo})
        if signed_volume_world(obj) <= 0.0:
            errors.append({"object": obj.name, "error": "volume"})
        if not obj.data.uv_layers:
            errors.append({"object": obj.name, "error": "uv"})
        else:
            values = [component for loop in obj.data.uv_layers.active.data for component in loop.uv]
            if not values or min(values) < -1e-6 or max(values) > 1.0 + 1e-6:
                errors.append({"object": obj.name, "error": "uv range"})
    record("mesh.topology_normals_uvs", not errors, errors or {"meshes": len(new_meshes)})

    element_errors = []
    clearance_rows = {}
    for name in ELEMENT_ORDER:
        center = ELEMENT_CENTERS[name]
        shell = shells[name]
        core = cores[name]
        pivot = bpy.data.objects["MN5 | Element | %s | Fixed pivot" % name]
        if shell.parent != pivot or core.parent != pivot:
            element_errors.append({"element": name, "error": "parent"})
        if (shell.matrix_world.translation - center).length > 1e-5:
            element_errors.append({"element": name, "error": "shell center"})
        if (core.matrix_world.translation - center).length > 1e-5:
            element_errors.append({"element": name, "error": "core center"})
        for axis in range(3):
            if abs(float(shell.dimensions[axis]) - ELEMENT_DIAMETER) > 0.001:
                element_errors.append({"element": name, "error": "shell diameter", "axis": axis, "value": shell.dimensions[axis]})
        if object_materials(shell) != [GLASS]:
            element_errors.append({"element": name, "error": "shell material", "materials": object_materials(shell)})
        if not set(object_materials(core) or []).issubset(ALL_ENERGY_MATERIALS):
            element_errors.append({"element": name, "error": "core material", "materials": object_materials(core)})
        max_radius = max(
            ((core.matrix_world @ vertex.co) - center).length for vertex in core.data.vertices
        )
        if max_radius > CORE_LIMIT + 1e-5:
            element_errors.append({"element": name, "error": "core envelope", "max_radius_m": max_radius})
        core_shell_gap = min_distance(core, shell)
        if core_shell_gap < 0.020:
            element_errors.append({"element": name, "error": "core shell gap", "gap_m": core_shell_gap})
        claw = bpy.data.objects["MN5 | Element | %s claw setting" % name]
        arm = bpy.data.objects["MN5 | Element | %s mount arm" % name]
        shoe = bpy.data.objects["MN5 | Element | %s mount shoe" % name]
        shell_claw_gap = min_distance(shell, claw)
        shell_arm_gap = min_distance(shell, arm)
        band_clearance = {}
        for band_name in ("Prime", "Oblique", "Ecliptic"):
            band = bpy.data.objects["MN5 | Ring | %s band" % band_name]
            value = min_distance(shell, band)
            band_clearance[band_name] = round(value, 6)
            if value < 0.020:
                element_errors.append({"element": name, "error": "band clearance", "band": band_name, "value": value})
        overlaps = []
        mount_overlaps = []
        mount_names = {claw.name, arm.name, shoe.name}
        for other in bpy.data.collections[COLLECTION].objects:
            if other.type != "MESH" or other in (shell, core):
                continue
            count = bvh_overlap(shell, other)
            if count:
                if other.name in mount_names:
                    mount_overlaps.append({"object": other.name, "triangles": count})
                else:
                    overlaps.append({"object": other.name, "triangles": count})
            count = bvh_overlap(core, other)
            if count:
                overlaps.append({"object": other.name, "triangles": count})
        if overlaps:
            element_errors.append({"element": name, "error": "overlap", "objects": overlaps})
        if not mount_overlaps:
            element_errors.append({"element": name, "error": "shell not seated in mount"})
        clearance_rows[name] = {
            "center_error_m": round((shell.matrix_world.translation - center).length, 9),
            "shell_diameter_m": [round(float(value), 6) for value in shell.dimensions],
            "shell_claw_surface_gap_m": round(shell_claw_gap, 6),
            "shell_arm_surface_gap_m": round(shell_arm_gap, 6),
            "core_max_radius_m": round(max_radius, 6),
            "core_shell_gap_m": round(core_shell_gap, 6),
            "shell_to_band_m": band_clearance,
            "mount_engagement_overlaps": mount_overlaps,
            "forbidden_overlaps": overlaps,
        }
    record("elements.identity_geometry_clearance", not element_errors, element_errors or clearance_rows)

    omega_errors = []
    for name in ELEMENT_ORDER:
        for obj in (shells[name], cores[name]):
            if obj.animation_data is not None:
                omega_errors.append({"object": obj.name, "error": "animation data"})
            if obj.particle_systems:
                omega_errors.append({"object": obj.name, "error": "particle system"})
            if obj.visible_camera is not True:
                omega_errors.append({"object": obj.name, "error": "camera visibility"})
            if obj.visible_transmission is not True:
                omega_errors.append({"object": obj.name, "error": "transmission visibility"})
            expected_diffuse = obj is shells[name]
            expected_shadow = obj is shells[name]
            if bool(obj.visible_diffuse) != expected_diffuse:
                omega_errors.append({"object": obj.name, "error": "diffuse visibility"})
            if bool(obj.visible_shadow) != expected_shadow:
                omega_errors.append({"object": obj.name, "error": "shadow visibility"})
    record("orbs.static_emission_policy", not omega_errors, omega_errors or {"cores": 4, "shells": 4})

    glass = materials[GLASS]
    shader = principled(glass)
    glass_errors = []
    if float(shader.inputs["Transmission Weight"].default_value) < 0.95:
        glass_errors.append({"error": "transmission"})
    if float(shader.inputs["Roughness"].default_value) > 0.07:
        glass_errors.append({"error": "roughness"})
    if float(shader.inputs["IOR"].default_value) > 1.12:
        glass_errors.append({"error": "ior"})
    if float(shader.inputs["Alpha"].default_value) != 1.0:
        glass_errors.append({"error": "alpha"})
    if not bool(shader.inputs["Thin Wall"].default_value):
        glass_errors.append({"error": "thin wall"})
    if float(shader.inputs["Emission Strength"].default_value) != 0.0:
        glass_errors.append({"error": "glass emission"})
    record("materials.glass", not glass_errors, glass_errors or {"material": GLASS})

    energy_errors = []
    for name in sorted(ALL_ENERGY_MATERIALS):
        material = materials[name]
        shader = principled(material)
        strength = float(shader.inputs["Emission Strength"].default_value)
        if strength <= 0.0:
            energy_errors.append({"material": name, "error": "zero emission"})
        if material.get("static_emission") is not True:
            energy_errors.append({"material": name, "error": "not marked static"})
        if material.get("emission_policy") != "camera_transmission_glossy_only":
            energy_errors.append({"material": name, "error": "policy"})
    record("materials.energy", not energy_errors, energy_errors or {"materials": len(ALL_ENERGY_MATERIALS)})

    # Dominant-channel check keeps the four identities distinct.
    channel_rows = {}
    for name, key in (("Fire", "heart"), ("Frost", "crystal"), ("Nature", "leaf"), ("Arcane", "filament")):
        emission = materials[ENERGY[name][key]].get("emission_color")
        channel_rows[name] = emission
    fire = channel_rows["Fire"]
    frost = channel_rows["Frost"]
    nature = channel_rows["Nature"]
    arcane = channel_rows["Arcane"]
    identity_ok = (
        fire[0] > fire[1] > fire[2]
        and frost[2] >= frost[1] >= frost[0]
        and nature[1] > nature[0]
        and nature[1] > nature[2]
        and arcane[2] > arcane[1]
        and arcane[0] >= arcane[1]
    )
    record("materials.identity_palette", identity_ok, channel_rows)
    return clearance_rows


def reference_scale_fingerprint(scene):
    state = capture_scene_state(scene)
    return state


def main():
    if bpy.app.background is False:
        raise RuntimeError("Run this script with blender -b")
    source_hash = sha256_file(SOURCE_PATH)
    if source_hash != EXPECTED_SOURCE_SHA256:
        raise RuntimeError(
            "Approved Stage 5 source hash changed: %s" % source_hash
        )
    scene = bpy.data.scenes.get(REVIEW_SCENE)
    if scene is None:
        raise RuntimeError("Missing review scene")
    if bpy.context.window_manager.windows:
        bpy.context.window_manager.windows[0].scene = scene
    else:
        bpy.context.scene = scene
    collection = bpy.data.collections.get(COLLECTION)
    if collection is None:
        raise RuntimeError("Missing Stage 5 armillary collection")
    os.makedirs(QA_DIR, exist_ok=True)

    scene_before = capture_scene_state(scene)
    objects_before = capture_objects()
    materials_before = capture_materials()
    images_before = capture_images()

    removed_objects, removed_materials, removed_images = remove_old_bodies()
    baseline = {
        "source_path": SOURCE_PATH,
        "source_sha256": source_hash,
        "blender": bpy.app.version_string,
        "objects": objects_before,
        "materials": materials_before,
        "images": images_before,
        "removed_object_names": removed_objects,
        "removed_material_names": removed_materials,
        "removed_image_names": removed_images,
        "scene": scene_before,
    }
    baseline_path = os.path.join(QA_DIR, "preservation_baseline_revision1.json")
    with open(baseline_path, "w", encoding="utf-8") as handle:
        json.dump(baseline, handle, indent=1)
    print("BASELINE", baseline_path, len(objects_before), "objects", flush=True)

    materials = build_materials()
    shells = {}
    cores = {}
    core_radii = {}
    for name in ELEMENT_ORDER:
        pivot = bpy.data.objects["MN5 | Element | %s | Fixed pivot" % name]
        shells[name] = build_shell(name, ELEMENT_CENTERS[name], collection, pivot, materials[GLASS])
        cores[name], core_radii[name] = build_core(
            name, ELEMENT_CENTERS[name], collection, pivot, materials
        )

    bpy.context.view_layer.update()

    preservation = compare_preserved(baseline)
    record("preservation.fingerprints", preservation["pass"], preservation)
    record(
        "old_bodies.removed",
        all(bpy.data.objects.get(name) is None for name in removed_objects)
        and all(bpy.data.materials.get(name) is None for name in removed_materials),
        {"objects": removed_objects, "materials": removed_materials, "images": removed_images},
    )
    clearance_rows = validate_new_meshes(shells, cores, materials)

    scene_after = capture_scene_state(scene)
    scene_errors = []
    for key in ("use_nodes", "compositing_node_group", "world", "render_engine", "cycles", "view", "lights"):
        if scene_before.get(key) != scene_after.get(key):
            scene_errors.append({"key": key, "before": scene_before.get(key), "after": scene_after.get(key)})
    record("scene.lighting_unchanged", not scene_errors, scene_errors or {"lights": len(scene_before["lights"])})

    counts = {
        "collection_objects": len(collection.objects),
        "collection_meshes": sum(1 for obj in collection.objects if obj.type == "MESH"),
        "collection_empties": sum(1 for obj in collection.objects if obj.type == "EMPTY"),
        "new_shells": len(shells),
        "new_cores": len(cores),
        "new_meshes": len(shells) + len(cores),
        "preserved_objects": preservation["objects_passed"],
    }
    summary = {
        "stage": 5,
        "revision": 1,
        "blender": bpy.app.version_string,
        "source_path": os.path.relpath(SOURCE_PATH, REPO_ROOT),
        "source_sha256": source_hash,
        "output_path": os.path.relpath(OUT_BLEND, REPO_ROOT),
        "collection": COLLECTION,
        "counts": counts,
        "preservation": preservation,
        "elements": clearance_rows,
        "core_max_radius_m": core_radii,
        "materials": {
            "glass": GLASS,
            "energy": sorted(ALL_ENERGY_MATERIALS),
        },
        "checks": checks,
        "warnings": warnings,
        "limits": [
            "The glass shell is a single thin-walled surface, not a modelled wall thickness.",
            "Emission is static and hidden from diffuse/shadow rays; it is a presentation choice, not exported game lighting.",
            "Headless geometry checks do not establish visual quality or human acceptance.",
        ],
    }
    summary_path = os.path.join(QA_DIR, "build_summary_revision1.json")
    with open(summary_path, "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=1)
    print("BUILD_SUMMARY", summary_path, flush=True)

    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("SAVED", OUT_BLEND, flush=True)
    print("REVISION1_BUILD_COMPLETE %.1fs" % (time.time() - START), flush=True)


if __name__ == "__main__":
    main()
