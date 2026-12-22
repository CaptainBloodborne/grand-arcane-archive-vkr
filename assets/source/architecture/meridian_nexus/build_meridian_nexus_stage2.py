"""Build the Stage 2 Meridian Nexus celestial globe.

Stage 1.2 is the accepted lower-assembly baseline. This script preserves the
foundation, pedestal, spindle, collars, orbital armillary rings, ecliptic,
elemental bodies and mosaic. It replaces only the four in-scope context
placeholders:

    Armillary | Celestial globe (temporary)
    Armillary | Globe equator
    Armillary | Pole cap
    Armillary | Pole cap.001

The replacement is a textured Arcane Celestial Atlas globe with a dedicated
`GlobePivot` at the sphere centre, a horizontal refined equatorial band and two
globe-side polar fittings. The globe body, band and caps are independent
objects parented to the pivot. The spindle and armillary rings stay stationary.

Run against the untouched Stage 1.2 source:

    blender --background \
        assets/source/architecture/meridian_nexus/meridian_nexus_stage1_2.blend \
        --python assets/source/architecture/meridian_nexus/build_meridian_nexus_stage2.py \
        --python-exit-code 1

The script refuses to run if the source hash does not match the accepted Stage
1.2 file or if the target already exists. It saves
review/stage2/stage2_build.json and writes meridian_nexus_stage2.blend next to
the source. It never overwrites Stage 1, Stage 1.1 or Stage 1.2.
"""

import bmesh
import bpy
import hashlib
import json
import math
import os
import struct
import time

import numpy as np

from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

SOURCE_SHA256 = "5ddc181126341e2ccca27f46f2773cc40a8be8f3b0c7a6c088bbf4da6df315bd"
SOURCE_NAME = "meridian_nexus_stage1_2.blend"
TARGET_NAME = "meridian_nexus_stage2.blend"

SOURCE_DIR = os.path.dirname(bpy.data.filepath)
REVIEW_DIR = os.path.join(SOURCE_DIR, "review", "stage2")
TEXTURE_DIR = os.path.join(SOURCE_DIR, "textures", "stage2")
FINGERPRINT_PATH = os.path.join(REVIEW_DIR, "stage1_2_fingerprint.json")
CONSTELLATIONS_PATH = os.path.join(REVIEW_DIR, "constellations.json")
TEXTURE_ACCOUNTING_PATH = os.path.join(REVIEW_DIR, "texture_accounting.json")
REPORT_PATH = os.path.join(REVIEW_DIR, "stage2_build.json")
TARGET_PATH = os.path.join(SOURCE_DIR, TARGET_NAME)

REPLACED_OBJECTS = [
    "Armillary | Celestial globe (temporary)",
    "Armillary | Globe equator",
    "Armillary | Pole cap",
    "Armillary | Pole cap.001",
]
GLOBE_COLLECTION = "03a | Celestial globe (Stage 2)"
MASTER_COLLECTION = "MERIDIAN NEXUS | Stage 1"
ARMILLARY_COLLECTION = "03 | Context | Armillary (temporary)"
ARM_ORIGIN = "Armillary | origin"
GLOBE_CENTER = Vector((0.0, 0.0, 4.080))
GLOBE_RADIUS = 0.940
GLOBE_SEGMENTS = 160
GLOBE_RINGS = 80
BAND_OUTER = 0.960
BAND_INNER = 0.930
BAND_HALF_HEIGHT = 0.025
CAP_INNER = 0.0602
CAP_OUTER = 0.085
CAP_BOTTOM = -0.0200
CAP_TOP = 0.0196
CAP_TICK_TOP = 0.0200
CAP_SEGMENTS = 128
BAND_SEGMENTS = 160
GLOBE_MATERIAL = "MAT | Globe | Meridian Celestial Atlas"

START_TIME = time.time()
checks = []


def record(name, ok, detail):
    checks.append({"check": name, "pass": bool(ok), "detail": detail})
    if not ok:
        raise RuntimeError("Stage 2 build check failed: %s (%s)" % (name, detail))


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def mesh_sha(mesh_object):
    """Match the Stage 1.2 fingerprint mesh hash exactly.

    The Stage 1.2 fingerprint was generated with float64 vertex and UV arrays
    rounded to six decimals, plus a compact JSON description of every polygon
    (vertex indices, material index and smooth flag). Material names are not
    part of this hash; they are compared separately.
    """
    mesh = mesh_object.data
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
        count = len(uv_layer.data)
        uvs = np.empty(count * 2, dtype=np.float64)
        uv_layer.data.foreach_get("uv", uvs)
        digest.update(np.round(uvs, 6).tobytes())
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


def material_definition(material):
    """Definition-only material fingerprint (user counts are deliberately excluded)."""
    row = {
        "name": material.name,
        "use_nodes": bool(material.use_nodes),
        "diffuse_color": jsonable(tuple(material.diffuse_color)),
        "metallic": round(float(getattr(material, "metallic", 0.0)), 8),
        "roughness": round(float(getattr(material, "roughness", 0.0)), 8),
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


def material_hash(material):
    return sha256_text(json.dumps(material_definition(material), sort_keys=True))


def render_settings(scene):
    return {
        "engine": scene.render.engine,
        "resolution": [
            scene.render.resolution_x,
            scene.render.resolution_y,
            scene.render.resolution_percentage,
        ],
        "fps": scene.render.fps,
        "frames": [scene.frame_start, scene.frame_end],
        "film_transparent": scene.render.film_transparent,
        "color_management": {
            "view_transform": scene.view_settings.view_transform,
            "look": scene.view_settings.look,
            "exposure": scene.view_settings.exposure,
            "gamma": scene.view_settings.gamma,
        },
        "cycles": {
            "samples": scene.cycles.samples,
            "denoising": scene.cycles.use_denoising,
            "device": scene.cycles.device,
            "max_bounces": scene.cycles.max_bounces,
        },
        "eevee": {"taa_render_samples": scene.eevee.taa_render_samples},
    }


def mesh_stats(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    return {
        "vertices": len(mesh.vertices),
        "edges": len(mesh.edges),
        "polygons": len(mesh.polygons),
        "triangles": len(mesh.loop_triangles),
        "fingerprint_triangles": sum(
            len(polygon.vertices) - 2 for polygon in mesh.polygons
        ),
        "mesh_hash": mesh_sha(obj),
        "world_hash": world_sha(obj),
    }


def world_bbox(objects):
    points = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        matrix = obj.matrix_world
        points.extend(matrix @ vertex.co for vertex in obj.data.vertices)
    if not points:
        raise RuntimeError("Cannot calculate bbox of empty object list")
    mins = Vector((min(point.x for point in points),
                   min(point.y for point in points),
                   min(point.z for point in points)))
    maxs = Vector((max(point.x for point in points),
                   max(point.y for point in points),
                   max(point.z for point in points)))
    return {
        "min": [round(value, 8) for value in mins],
        "max": [round(value, 8) for value in maxs],
        "size": [round(value, 8) for value in (maxs - mins)],
        "center": [round(value, 8) for value in ((mins + maxs) * 0.5)],
    }


def rounded(value, digits=8):
    return round(float(value), digits)


def signed_volume(vertices, faces):
    volume = 0.0
    for face in faces:
        if len(face) < 3:
            continue
        a = vertices[face[0]]
        for index in range(1, len(face) - 1):
            b = vertices[face[index]]
            c = vertices[face[index + 1]]
            volume += (
                a[0] * (b[1] * c[2] - b[2] * c[1])
                + a[1] * (b[2] * c[0] - b[0] * c[2])
                + a[2] * (b[0] * c[1] - b[1] * c[0])
            ) / 6.0
    return volume


def mesh_volume(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    volume = 0.0
    for triangle in mesh.loop_triangles:
        a, b, c = (
            obj.matrix_world @ mesh.vertices[index].co
            for index in triangle.vertices
        )
        volume += a.dot(b.cross(c)) / 6.0
    return volume


def mesh_edge_topology(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    boundary = 0
    nonmanifold = 0
    loose = 0
    for edge in bm.edges:
        count = len(edge.link_faces)
        if count == 1:
            boundary += 1
        elif count > 2:
            nonmanifold += 1
        elif count == 0:
            loose += 1
    bm.free()
    return {"boundary_edges": boundary, "nonmanifold_edges": nonmanifold, "loose_edges": loose}


def collection_meshes(name):
    collection = bpy.data.collections.get(name)
    if collection is None:
        raise RuntimeError("Missing collection: %s" % name)
    return [obj for obj in collection.objects if obj.type == "MESH"]


def update_review():
    scene = bpy.data.scenes.get("Meridian Nexus | Review")
    if scene is not None:
        scene.view_layers[0].update()


def evaluate_mesh(obj):
    scene = bpy.data.scenes["Meridian Nexus | Review"]
    depsgraph = scene.view_layers[0].depsgraph
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    mesh.calc_loop_triangles()
    vertices = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    triangles = [tuple(triangle.vertices) for triangle in mesh.loop_triangles]
    evaluated.to_mesh_clear()
    return vertices, triangles


def bvh_overlap(obj_a, obj_b):
    verts_a, tris_a = evaluate_mesh(obj_a)
    verts_b, tris_b = evaluate_mesh(obj_b)
    if not tris_a or not tris_b:
        return 0
    tree_a = BVHTree.FromPolygons(verts_a, tris_a, all_triangles=True)
    tree_b = BVHTree.FromPolygons(verts_b, tris_b, all_triangles=True)
    return len(tree_a.overlap(tree_b))


def object_materials(obj):
    if obj.type != "MESH":
        return None
    return [slot.material.name if slot.material else None for slot in obj.material_slots]


def compare_preserved_object(obj, row):
    errors = []
    if obj is None:
        return ["missing"]
    if obj.type != row["type"]:
        errors.append("type %s != %s" % (obj.type, row["type"]))
    if row["type"] == "MESH":
        current = mesh_stats(obj)
        if current["mesh_hash"] != row["mesh_hash"]:
            errors.append("mesh hash")
        if current["vertices"] != row["verts"]:
            errors.append("verts")
        if current["polygons"] != row["polys"]:
            errors.append("polys")
        if current["triangles"] != row["tris"]:
            # The Stage 1.2 fingerprint counted triangles as the sum of
            # (polygon vertices - 2), which is identical for the preserved
            # triangle/quad meshes but is the authoritative comparison value.
            if current["fingerprint_triangles"] != row["tris"]:
                errors.append("tris")
        if object_materials(obj) != row["materials"]:
            errors.append("materials")
    current_parent = obj.parent.name if obj.parent else None
    if current_parent != row["parent"]:
        errors.append("parent %s != %s" % (current_parent, row["parent"]))
    current_collections = sorted(collection.name for collection in obj.users_collection)
    if current_collections != sorted(row["collections"]):
        errors.append("collections %s != %s" % (current_collections, row["collections"]))
    maximum = 0.0
    for i in range(4):
        for j in range(4):
            maximum = max(
                maximum,
                abs(float(obj.matrix_world[i][j]) - float(row["matrix_world"][i][j])),
            )
    if maximum > 1e-6:
        errors.append("matrix_world delta %.9f" % maximum)
    return errors


def create_mesh_object(name, mesh, collection, materials):
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    mesh.name = name
    existing = {
        slot.material.name for slot in mesh.materials if slot.material is not None
    }
    for material in materials:
        if material.name not in existing:
            mesh.materials.append(material)
            existing.add(material.name)
    return obj


def build_globe_mesh():
    vertices = []
    faces = []
    face_uvs = []
    # North pole vertex, then 79 latitude rings, then the south pole.
    vertices.append((0.0, 0.0, GLOBE_RADIUS))
    ring_start = []
    ring_latitudes = []
    for ring in range(1, GLOBE_RINGS):
        latitude_deg = 90.0 - 180.0 * ring / GLOBE_RINGS
        latitude = math.radians(latitude_deg)
        ring_latitudes.append(latitude_deg)
        radius = GLOBE_RADIUS * math.cos(latitude)
        z = GLOBE_RADIUS * math.sin(latitude)
        ring_start.append(len(vertices))
        for segment in range(GLOBE_SEGMENTS):
            longitude = math.radians(-180.0 + 360.0 * segment / GLOBE_SEGMENTS)
            vertices.append(
                (
                    radius * math.sin(longitude),
                    -radius * math.cos(longitude),
                    z,
                )
            )
    south_pole = len(vertices)
    vertices.append((0.0, 0.0, -GLOBE_RADIUS))

    def u_for(segment, wrap_to_one=False):
        # Segment 0 is longitude -180 (the +Y seam). When the next segment
        # wraps back to 0, use u = 1.0 instead of 0.0 so the seam quad spans
        # only 1/160 of the atlas rather than the entire width.
        if wrap_to_one and segment == 0:
            return 1.0
        return segment / GLOBE_SEGMENTS

    def v_for(latitude_deg):
        return 0.5 + latitude_deg / 180.0

    # Top fan. A single pole vertex carries a different UV per loop.
    first_v = v_for(ring_latitudes[0])
    for segment in range(GLOBE_SEGMENTS):
        next_segment = (segment + 1) % GLOBE_SEGMENTS
        u0 = u_for(segment)
        u1 = u_for(next_segment, wrap_to_one=True)
        faces.append((0, ring_start[0] + segment, ring_start[0] + next_segment))
        face_uvs.append(
            (
                ((u0 + u1) * 0.5, 1.0),
                (u0, first_v),
                (u1, first_v),
            )
        )

    # Latitude bands.
    for ring_index in range(1, GLOBE_RINGS - 1):
        north_start = ring_start[ring_index - 1]
        south_start = ring_start[ring_index]
        north_v = v_for(ring_latitudes[ring_index - 1])
        south_v = v_for(ring_latitudes[ring_index])
        for segment in range(GLOBE_SEGMENTS):
            next_segment = (segment + 1) % GLOBE_SEGMENTS
            u0 = u_for(segment)
            u1 = u_for(next_segment, wrap_to_one=True)
            faces.append(
                (
                    north_start + segment,
                    south_start + segment,
                    south_start + next_segment,
                    north_start + next_segment,
                )
            )
            face_uvs.append(
                (
                    (u0, north_v),
                    (u0, south_v),
                    (u1, south_v),
                    (u1, north_v),
                )
            )

    # Bottom fan.
    last_start = ring_start[-1]
    last_v = v_for(ring_latitudes[-1])
    for segment in range(GLOBE_SEGMENTS):
        next_segment = (segment + 1) % GLOBE_SEGMENTS
        u0 = u_for(segment)
        u1 = u_for(next_segment, wrap_to_one=True)
        faces.append(
            (
                last_start + segment,
                south_pole,
                last_start + next_segment,
            )
        )
        face_uvs.append(
            (
                (u0, last_v),
                ((u0 + u1) * 0.5, 0.0),
                (u1, last_v),
            )
        )

    volume = signed_volume(vertices, faces)
    if volume < 0.0:
        faces = [tuple(reversed(face)) for face in faces]
        face_uvs = [tuple(reversed(uvs)) for uvs in face_uvs]
        volume = -volume

    mesh = bpy.data.meshes.new("Globe | Celestial atlas body")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    if mesh.validate(verbose=False):
        raise RuntimeError("Globe mesh validation changed geometry")
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for polygon, uvs in zip(mesh.polygons, face_uvs):
        for loop_index, uv in zip(polygon.loop_indices, uvs):
            uv_layer.data[loop_index].uv = uv
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    mesh.update()
    mesh.calc_loop_triangles()
    return mesh, {
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": len(mesh.loop_triangles),
        "signed_volume_m3": rounded(volume, 10),
        "uv_layer": uv_layer.name,
    }


def revolve_profile(profile, segments, smooth_flags):
    vertices = []
    faces = []
    face_uvs = []
    face_smooth = []
    count = len(profile)
    for segment in range(segments):
        angle = math.tau * segment / segments
        cosine = math.cos(angle)
        sine = math.sin(angle)
        for radius, z in profile:
            vertices.append((radius * cosine, radius * sine, z))
    for segment in range(segments):
        next_segment = (segment + 1) % segments
        u0 = segment / segments
        u1 = 1.0 if segment == segments - 1 else next_segment / segments
        for index in range(count):
            next_index = (index + 1) % count
            v0 = index / count
            v1 = 1.0 if index == count - 1 else next_index / count
            a = segment * count + index
            b = next_segment * count + index
            c = next_segment * count + next_index
            d = segment * count + next_index
            faces.append((a, b, c, d))
            face_uvs.append(((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
            face_smooth.append(bool(smooth_flags[index]))
    return vertices, faces, face_uvs, face_smooth


def add_box(vertices, faces, face_uvs, face_smooth, face_materials,
            p000, p100, p110, p010, p001, p101, p111, p011, material_index):
    """Add a closed box from eight corners with outward-facing quads."""
    offset = len(vertices)
    vertices.extend((p000, p100, p110, p010, p001, p101, p111, p011))
    # bottom (-Z), top (+Z), four sides; each quad faces outward.
    quads = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    for quad in quads:
        faces.append(tuple(offset + index for index in quad))
        face_uvs.append(tuple((0.5, 0.5) for _ in quad))
        face_smooth.append(False)
        face_materials.append(material_index)


def build_band_mesh(brass, bronze):
    # The machined brass face sits at 0.958 m; the raised dark graduations
    # reach the 0.960 m outer envelope. This keeps the overall band radius at
    # the accepted 0.960 m while giving the ticks real relief.
    profile = [
        (BAND_INNER, -BAND_HALF_HEIGHT),
        (BAND_INNER, BAND_HALF_HEIGHT),
        (0.954, BAND_HALF_HEIGHT),
        (0.958, 0.020),
        (0.958, -0.020),
        (0.954, -BAND_HALF_HEIGHT),
    ]
    smooth = [False, False, False, True, False, False]
    vertices, faces, face_uvs, face_smooth = revolve_profile(
        profile, BAND_SEGMENTS, smooth
    )
    face_materials = [0] * len(faces)
    # 72 raised dark-bronze graduations on the outer face, 12 longer at 30 deg.
    ticks = 72
    for tick in range(ticks):
        angle = math.tau * tick / ticks
        long_tick = (tick % 6 == 0)
        half_height = 0.012 if long_tick else 0.007
        half_width = 0.0010
        half_angle = half_width / 0.958
        r_in = 0.9572
        r_out = BAND_OUTER
        angles = (angle - half_angle, angle + half_angle)
        low, high = -half_height, half_height
        corners_low = []
        corners_high = []
        for current in angles:
            cosine = math.cos(current)
            sine = math.sin(current)
            corners_low.append((r_in * cosine, r_in * sine, low))
            corners_low.append((r_out * cosine, r_out * sine, low))
            corners_high.append((r_in * cosine, r_in * sine, high))
            corners_high.append((r_out * cosine, r_out * sine, high))
        # Build a box with the four low corners and four high corners.
        p000, p100, p110, p010 = (
            corners_low[0], corners_low[1], corners_low[3], corners_low[2]
        )
        p001, p101, p111, p011 = (
            corners_high[0], corners_high[1], corners_high[3], corners_high[2]
        )
        add_box(
            vertices, faces, face_uvs, face_smooth, face_materials,
            p000, p100, p110, p010, p001, p101, p111, p011, 1,
        )
    volume = signed_volume(vertices, faces)
    mesh = bpy.data.meshes.new("Globe | Equatorial band")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.validate(verbose=False)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for polygon, uvs, is_smooth, material_index in zip(
        mesh.polygons, face_uvs, face_smooth, face_materials
    ):
        for loop_index, uv in zip(polygon.loop_indices, uvs):
            uv_layer.data[loop_index].uv = uv
        polygon.use_smooth = is_smooth
        polygon.material_index = material_index
    mesh.update()
    uv_name = uv_layer.name

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    if mesh.validate(verbose=False):
        raise RuntimeError("Band mesh validation changed geometry")
    mesh.calc_loop_triangles()
    return mesh, {
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": len(mesh.loop_triangles),
        "signed_volume_before_recalc_m3": rounded(volume, 10),
        "tick_count": ticks,
        "long_tick_count": 12,
        "uv_layer": uv_name,
    }


def build_cap_mesh():
    profile = [
        (CAP_INNER, CAP_BOTTOM),
        (0.080, CAP_BOTTOM),
        (CAP_OUTER, -0.014),
        (CAP_OUTER, 0.0136),
        (0.080, CAP_TOP),
        (CAP_INNER, CAP_TOP),
    ]
    smooth = [False, False, True, False, False, True]
    vertices, faces, face_uvs, face_smooth = revolve_profile(
        profile, CAP_SEGMENTS, smooth
    )
    face_materials = [0] * len(faces)
    # 24 shallow inlaid ticks on the top annulus, contained inside the 0.040 m
    # cap envelope. The cap body top is 0.0196; the ticks reach 0.0200.
    ticks = 24
    for tick in range(ticks):
        angle = math.tau * tick / ticks
        half_width = 0.0007
        half_angle = half_width / 0.066
        r_in = 0.0625
        r_out = 0.0685
        low = 0.0192
        high = CAP_TICK_TOP
        angles = (angle - half_angle, angle + half_angle)
        corners_low = []
        corners_high = []
        for current in angles:
            cosine = math.cos(current)
            sine = math.sin(current)
            corners_low.append((r_in * cosine, r_in * sine, low))
            corners_low.append((r_out * cosine, r_out * sine, low))
            corners_high.append((r_in * cosine, r_in * sine, high))
            corners_high.append((r_out * cosine, r_out * sine, high))
        p000, p100, p110, p010 = (
            corners_low[0], corners_low[1], corners_low[3], corners_low[2]
        )
        p001, p101, p111, p011 = (
            corners_high[0], corners_high[1], corners_high[3], corners_high[2]
        )
        add_box(
            vertices, faces, face_uvs, face_smooth, face_materials,
            p000, p100, p110, p010, p001, p101, p111, p011, 1,
        )
    volume = signed_volume(vertices, faces)
    mesh = bpy.data.meshes.new("Globe | Polar fitting")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.validate(verbose=False)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for polygon, uvs, is_smooth, material_index in zip(
        mesh.polygons, face_uvs, face_smooth, face_materials
    ):
        for loop_index, uv in zip(polygon.loop_indices, uvs):
            uv_layer.data[loop_index].uv = uv
        polygon.use_smooth = is_smooth
        polygon.material_index = material_index
    mesh.update()
    uv_name = uv_layer.name

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    if mesh.validate(verbose=False):
        raise RuntimeError("Polar fitting mesh validation changed geometry")
    mesh.calc_loop_triangles()
    return mesh, {
        "vertices": len(mesh.vertices),
        "polygons": len(mesh.polygons),
        "triangles": len(mesh.loop_triangles),
        "signed_volume_before_recalc_m3": rounded(volume, 10),
        "tick_count": ticks,
        "uv_layer": uv_name,
    }


def preview_socket(node, names):
    for name in names:
        socket = node.inputs.get(name)
        if socket is not None:
            return socket
    raise RuntimeError("Missing Principled input %s on %s" % (names, node.name))


def build_globe_material(texture_rows):
    material = bpy.data.materials.new(GLOBE_MATERIAL)
    material.use_nodes = True
    material.diffuse_color = (54.0 / 255.0, 91.0 / 255.0, 112.0 / 255.0, 1.0)
    material.metallic = 0.0
    material.roughness = 0.555
    material["stage"] = "Stage 2"
    material["palette"] = "Meridian blue #365B70 / deep slate #233E50 / muted azure #648594"
    material["atlas_resolution"] = "4096 x 2048 base colour and emission; 2048 x 1024 supporting maps"
    material["emission_static_strength"] = 0.0
    material["emission_mask"] = "globe_emission_mask.png"
    material["constellation_source"] = "STAGE2_CONSTELLATIONS"
    material["notes"] = (
        "Static material. Emission mask is connected for future runtime control "
        "but Emission Strength is fixed at 0.0. No studio lighting is baked."
    )

    nodes = material.node_tree.nodes
    links = material.node_tree.links
    for node in list(nodes):
        nodes.remove(node)

    output = nodes.new("ShaderNodeOutputMaterial")
    output.name = "Material Output"
    output.location = (720, 40)
    principled = nodes.new("ShaderNodeBsdfPrincipled")
    principled.name = "Principled BSDF"
    principled.location = (380, 40)
    links.new(principled.outputs["BSDF"], output.inputs["Surface"])

    image_specs = [
        ("Base colour", "globe_basecolor", (-640, 280), "sRGB"),
        ("Roughness", "globe_roughness", (-640, 40), "Non-Color"),
        ("Metallic", "globe_metallic", (-640, -200), "Non-Color"),
        ("Normal", "globe_normal", (-640, -440), "Non-Color"),
        ("Emission mask", "globe_emission_mask", (-640, -680), "sRGB"),
    ]
    image_nodes = {}
    for label, filename, location, colorspace in image_specs:
        path = os.path.join(TEXTURE_DIR, filename + ".png")
        if not os.path.isfile(path):
            raise RuntimeError("Missing atlas texture: %s" % path)
        image = bpy.data.images.load(path, check_existing=True)
        image.name = "Globe | Atlas | " + label
        image.filepath = "//textures/stage2/" + filename + ".png"
        image.colorspace_settings.name = colorspace
        image["stage"] = "Stage 2"
        image["role"] = label
        image["source_path"] = "textures/stage2/" + filename + ".png"
        node = nodes.new("ShaderNodeTexImage")
        node.name = "Atlas " + label
        node.label = label
        node.location = location
        node.image = image
        node.extension = "REPEAT"
        node.interpolation = "Linear"
        image_nodes[label] = node

    links.new(image_nodes["Base colour"].outputs["Color"],
              preview_socket(principled, ["Base Color"]))
    links.new(image_nodes["Roughness"].outputs["Color"],
              preview_socket(principled, ["Roughness"]))
    links.new(image_nodes["Metallic"].outputs["Color"],
              preview_socket(principled, ["Metallic"]))
    normal_map = nodes.new("ShaderNodeNormalMap")
    normal_map.name = "Atlas Normal Map"
    normal_map.location = (-120, -440)
    normal_map.space = "TANGENT"
    normal_map.inputs["Strength"].default_value = 1.0
    links.new(image_nodes["Normal"].outputs["Color"], normal_map.inputs["Color"])
    links.new(normal_map.outputs["Normal"],
              preview_socket(principled, ["Normal"]))
    links.new(image_nodes["Emission mask"].outputs["Color"],
              preview_socket(principled, ["Emission Color", "Emission"]))
    preview_socket(principled, ["Emission Strength"]).default_value = 0.0
    # Satin dielectric, not a glossy orb. The preserved review key is broad and
    # bright; at the Principled default specular level its reflection washed the
    # Meridian blue out to a pale pastel. A low specular level keeps the sheen
    # restrained while the atlas albedo renders close to #365B70.
    preview_socket(principled, ["Specular IOR Level"]).default_value = 0.2
    material["specular_ior_level"] = 0.2

    material["texture_rows"] = json.dumps(texture_rows, sort_keys=True)
    return material


def load_and_verify_textures():
    if not os.path.isfile(TEXTURE_ACCOUNTING_PATH):
        raise RuntimeError("Missing texture accounting: %s" % TEXTURE_ACCOUNTING_PATH)
    with open(TEXTURE_ACCOUNTING_PATH, "r", encoding="utf-8") as handle:
        accounting = json.load(handle)
    if accounting.get("schema") != "meridian_nexus_stage2_texture_accounting_v1":
        raise RuntimeError("Unexpected texture accounting schema")
    rows = accounting["textures"]
    if len(rows) != 5:
        raise RuntimeError("Expected five Stage 2 textures, got %d" % len(rows))
    for row in rows:
        path = os.path.join(SOURCE_DIR, row["path"])
        if not os.path.isfile(path):
            raise RuntimeError("Missing texture: %s" % path)
        if sha256_file(path) != row["sha256"]:
            raise RuntimeError("Texture hash mismatch: %s" % path)
    if not os.path.isfile(CONSTELLATIONS_PATH):
        raise RuntimeError("Missing constellation source: %s" % CONSTELLATIONS_PATH)
    if sha256_file(CONSTELLATIONS_PATH) != accounting["source_sha256"]:
        raise RuntimeError("Constellation source hash does not match texture accounting")
    with open(CONSTELLATIONS_PATH, "r", encoding="utf-8") as handle:
        constellation_text = handle.read()
    constellations = json.loads(constellation_text)
    return accounting, constellations, constellation_text


def main():
    if os.path.basename(bpy.data.filepath) != SOURCE_NAME:
        raise RuntimeError(
            "Run this script against %s, not %s"
            % (SOURCE_NAME, os.path.basename(bpy.data.filepath))
        )
    source_path = bpy.data.filepath
    source_hash = sha256_file(source_path)
    if source_hash != SOURCE_SHA256:
        raise RuntimeError(
            "Stage 1.2 source hash mismatch: %s != %s" % (source_hash, SOURCE_SHA256)
        )
    if bpy.data.is_dirty:
        # The BlenderMCP add-on registers at startup in this environment and
        # marks the freshly opened file dirty before this script runs. The
        # source hash and the full object fingerprint below are the real
        # integrity guard, so this flag is reported but not treated as a
        # modification by itself.
        print("NOTE: fresh session reports is_dirty=True; relying on source hash and fingerprint")
    if os.path.isfile(TARGET_PATH):
        raise RuntimeError(
            "Target already exists; move the previous Stage 2 build aside before rebuilding: %s"
            % TARGET_PATH
        )
    os.makedirs(REVIEW_DIR, exist_ok=True)
    os.makedirs(TEXTURE_DIR, exist_ok=True)

    with open(FINGERPRINT_PATH, "r", encoding="utf-8") as handle:
        fingerprint = json.load(handle)
    if fingerprint.get("stage1_2_blend_sha256") != SOURCE_SHA256:
        raise RuntimeError("Fingerprint was captured from a different Stage 1.2 file")
    if fingerprint.get("blender_version") != bpy.app.version_string:
        raise RuntimeError(
            "Fingerprint Blender version %s does not match %s"
            % (fingerprint.get("blender_version"), bpy.app.version_string)
        )

    accounting, constellations, constellation_text = load_and_verify_textures()
    record(
        "texture set is the authored 4096 x 2048 atlas",
        accounting["textures"][0]["width"] == 4096
        and accounting["textures"][0]["height"] == 2048
        and accounting["textures"][4]["width"] == 4096
        and accounting["textures"][4]["height"] == 2048,
        "base/emission 4096 x 2048; supporting maps 2048 x 1024",
    )
    record(
        "constellation source is complete",
        constellations["group_count"] == 8
        and constellations["constellation_star_count"] == 56
        and constellations["connection_count"] == 59
        and constellations["isolated_star_count"] == 42,
        "8 groups, 56 stars, 59 connections, 42 isolated stars",
    )
    record(
        "constellation groups are spatially separated and span both hemispheres",
        constellations["minimum_group_centre_separation_deg"] >= 25.0
        and len({group["hemisphere"] for group in constellations["groups"]}) >= 2,
        "minimum centre separation %.3f deg; hemispheres %s"
        % (
            constellations["minimum_group_centre_separation_deg"],
            sorted({group["hemisphere"] for group in constellations["groups"]}),
        ),
    )

    # Capture the preservation baseline and verify the source before changing it.
    preserved_names = sorted(set(fingerprint["objects"]) - set(REPLACED_OBJECTS))
    preserved_errors = {}
    for name in preserved_names:
        errors = compare_preserved_object(
            bpy.data.objects.get(name), fingerprint["objects"][name]
        )
        if errors:
            preserved_errors[name] = errors
    record(
        "all preserved Stage 1.2 objects match the captured fingerprint",
        not preserved_errors,
        "preserved %d objects; errors: %s"
        % (len(preserved_names), preserved_errors if preserved_errors else "none"),
    )
    material_definitions_before = {
        material.name: material_definition(material)
        for material in bpy.data.materials
    }
    material_hashes_before = {
        name: sha256_text(json.dumps(definition, sort_keys=True))
        for name, definition in material_definitions_before.items()
    }
    record(
        "all Stage 1.2 material definitions are available before the build",
        len(material_hashes_before) == 17,
        "%d materials captured" % len(material_hashes_before),
    )

    review_scene = bpy.data.scenes["Meridian Nexus | Review"]
    asset_scene = bpy.data.scenes["Meridian Nexus | Asset"]
    render_before_build = render_settings(review_scene)
    master = bpy.data.collections[MASTER_COLLECTION]
    armillary_collection = bpy.data.collections[ARMILLARY_COLLECTION]
    arm_origin = bpy.data.objects[ARM_ORIGIN]
    if arm_origin.type != "EMPTY":
        raise RuntimeError("Armillary origin is not an empty: %s" % arm_origin.type)

    for obj in armillary_collection.objects:
        if obj.type == "MESH":
            obj.data.calc_loop_triangles()
    counts_before = {
        "objects": len(bpy.data.objects),
        "meshes": len(bpy.data.meshes),
        "materials": len(bpy.data.materials),
        "images": len(bpy.data.images),
        "texts": len(bpy.data.texts),
        "review_objects": len(review_scene.objects),
        "asset_objects": len(asset_scene.objects),
        "armillary_objects": len(armillary_collection.objects),
        "armillary_meshes": len(
            [obj for obj in armillary_collection.objects if obj.type == "MESH"]
        ),
        "armillary_triangles": sum(
            len(obj.data.loop_triangles)
            for obj in armillary_collection.objects
            if obj.type == "MESH"
        ),
    }

    removed_report = []
    for name in REPLACED_OBJECTS:
        obj = bpy.data.objects.get(name)
        if obj is None or obj.type != "MESH":
            raise RuntimeError("Missing expected in-scope placeholder: %s" % name)
        stats = mesh_stats(obj)
        report = {
            "name": name,
            "type": obj.type,
            "parent": obj.parent.name if obj.parent else None,
            "materials": object_materials(obj),
            "bbox": world_bbox([obj]),
            "vertices": stats["vertices"],
            "polygons": stats["polygons"],
            "triangles": stats["triangles"],
            "mesh_hash": stats["mesh_hash"],
            "world_hash": stats["world_hash"],
        }
        removed_report.append(report)
        mesh_data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh_data.users == 0:
            bpy.data.meshes.remove(mesh_data)

    lapis = bpy.data.materials.get("CTX | Lapis")
    if lapis is not None and lapis.users == 0:
        lapis.use_fake_user = True
    record(
        "the four in-scope placeholders are removed and the context material is retained",
        all(bpy.data.objects.get(name) is None for name in REPLACED_OBJECTS)
        and lapis is not None
        and (lapis.users >= 1 or lapis.use_fake_user),
        "removed %d placeholder meshes; CTX | Lapis users %d, fake user %s"
        % (
            len(removed_report),
            lapis.users if lapis is not None else 0,
            lapis.use_fake_user if lapis is not None else None,
        ),
    )
    expected_armillary = sorted(
        name
        for name in preserved_names
        if ARMILLARY_COLLECTION in fingerprint["objects"][name]["collections"]
    )
    record(
        "the preserved armillary object count is reduced only by the replaced placeholders",
        len(armillary_collection.objects) == 16
        and sorted(obj.name for obj in armillary_collection.objects) == expected_armillary,
        "armillary objects now %d; expected preserved list %s"
        % (len(armillary_collection.objects), expected_armillary),
    )

    existing_collection = bpy.data.collections.get(GLOBE_COLLECTION)
    if existing_collection is not None:
        raise RuntimeError("Globe collection already exists: %s" % GLOBE_COLLECTION)
    globe_collection = bpy.data.collections.new(GLOBE_COLLECTION)
    master.children.link(globe_collection)
    globe_collection.hide_render = False
    globe_collection.hide_viewport = False

    pivot = bpy.data.objects.new("GlobePivot", None)
    globe_collection.objects.link(pivot)
    pivot.empty_display_type = "SPHERE"
    pivot.empty_display_size = 0.12
    pivot.parent = arm_origin
    pivot.matrix_parent_inverse = Matrix.Identity(4)
    pivot.location = (0.0, 0.0, GLOBE_CENTER.z - arm_origin.matrix_world.translation.z)
    pivot.rotation_mode = "XYZ"
    pivot.rotation_euler = (0.0, 0.0, 0.0)
    pivot.scale = (1.0, 1.0, 1.0)
    pivot["role"] = "globe_rotation_pivot"
    pivot["rotation_axis"] = "LOCAL_Z"
    pivot["static_angle_deg"] = 0.0
    pivot["world_center_m"] = [0.0, 0.0, 4.080]
    pivot["rotating_children"] = [
        "Globe | Celestial atlas body",
        "Globe | Equatorial band",
        "Globe | North polar fitting",
        "Globe | South polar fitting",
    ]
    pivot["stationary_components"] = [
        "Armillary | Spindle",
        "Armillary | Spindle lower collar",
        "Armillary | Spindle upper collar",
        "Armillary | Prime meridian",
        "Armillary | Oblique meridian",
        "Armillary | Ecliptic",
    ]

    brass = bpy.data.materials.get("MN | Antique brass")
    bronze = bpy.data.materials.get("MN | Aged bronze")
    if brass is None or bronze is None:
        raise RuntimeError("Missing shared brass/bronze materials")
    globe_material = build_globe_material(accounting["textures"])

    globe_mesh, globe_mesh_report = build_globe_mesh()
    globe_body = create_mesh_object(
        "Globe | Celestial atlas body", globe_mesh, globe_collection, [globe_material]
    )
    globe_body.parent = pivot
    globe_body.matrix_parent_inverse = Matrix.Identity(4)
    globe_body.location = (0.0, 0.0, 0.0)
    globe_body.rotation_euler = (0.0, 0.0, 0.0)
    globe_body.scale = (1.0, 1.0, 1.0)
    globe_body["part"] = "globe_body"
    globe_body["rotates_with_globe"] = True
    globe_body["radius_m"] = GLOBE_RADIUS
    globe_body["world_center_m"] = [0.0, 0.0, 4.080]
    globe_body["uv_convention"] = "u = 0.5 + longitude/360; v = 0.5 + latitude/180; seam at +Y"
    globe_body["atlas_resolution"] = "4096 x 2048"
    globe_body["constellation_source"] = "STAGE2_CONSTELLATIONS"

    band_mesh, band_mesh_report = build_band_mesh(brass, bronze)
    band = create_mesh_object(
        "Globe | Equatorial band", band_mesh, globe_collection, [brass, bronze]
    )
    band.parent = pivot
    band.matrix_parent_inverse = Matrix.Identity(4)
    band.location = (0.0, 0.0, 0.0)
    band.rotation_euler = (0.0, 0.0, 0.0)
    band.scale = (1.0, 1.0, 1.0)
    band["part"] = "equatorial_band"
    band["rotates_with_globe"] = True
    band["outer_radius_m"] = BAND_OUTER
    band["height_m"] = BAND_HALF_HEIGHT * 2.0
    band["graduations"] = 72
    band["note"] = (
        "Horizontal band aligned to the GlobePivot polar axis. This deliberately "
        "replaces the Stage 1.2 tilted 10.3 degree context torus; the owner review "
        "decision is still pending."
    )

    cap_mesh, cap_mesh_report = build_cap_mesh()
    north = create_mesh_object(
        "Globe | North polar fitting", cap_mesh, globe_collection, [brass, bronze]
    )
    north.parent = pivot
    north.matrix_parent_inverse = Matrix.Identity(4)
    north.location = (0.0, 0.0, GLOBE_RADIUS)
    north.rotation_euler = (0.0, 0.0, 0.0)
    north.scale = (1.0, 1.0, 1.0)
    north["part"] = "north_polar_fitting"
    north["rotates_with_globe"] = True
    north["spindle_clearance_m"] = CAP_INNER
    north["envelope_m"] = [0.170, 0.170, 0.040]

    south_mesh = cap_mesh.copy()
    south_mesh.name = "Globe | South polar fitting"
    south_mesh.materials.clear()
    south = create_mesh_object(
        "Globe | South polar fitting", south_mesh, globe_collection, [brass, bronze]
    )
    south.parent = pivot
    south.matrix_parent_inverse = Matrix.Identity(4)
    south.location = (0.0, 0.0, -GLOBE_RADIUS)
    south.rotation_euler = (math.pi, 0.0, 0.0)
    south.scale = (1.0, 1.0, 1.0)
    south["part"] = "south_polar_fitting"
    south["rotates_with_globe"] = True
    south["spindle_clearance_m"] = CAP_INNER
    south["envelope_m"] = [0.170, 0.170, 0.040]

    # Constellation source is embedded in the file, in addition to the external
    # editable JSON. No names or lore are baked into the texture.
    existing_text = bpy.data.texts.get("STAGE2_CONSTELLATIONS")
    if existing_text is not None:
        bpy.data.texts.remove(existing_text)
    text = bpy.data.texts.new("STAGE2_CONSTELLATIONS")
    text.write(constellation_text)
    text.use_fake_user = True
    manifest = {
        "schema": "meridian_nexus_stage2_atlas_manifest_v1",
        "constellation_source": "review/stage2/constellations.json",
        "constellation_sha256": accounting["source_sha256"],
        "textures": accounting["textures"],
        "texel_density": accounting["texel_density"],
        "palette": accounting["palette_srgb_hex"],
        "static_emission_strength": 0.0,
        "notes": accounting["notes"],
    }
    existing_manifest = bpy.data.texts.get("STAGE2_ATLAS_MANIFEST")
    if existing_manifest is not None:
        bpy.data.texts.remove(existing_manifest)
    manifest_text = bpy.data.texts.new("STAGE2_ATLAS_MANIFEST")
    manifest_text.write(json.dumps(manifest, indent=2) + "\n")
    manifest_text.use_fake_user = True

    review_scene.camera = bpy.data.objects.get("CAM | Full monument preview")
    if bpy.context.window is not None:
        bpy.context.window.scene = review_scene
    update_review()

    # Transform, envelope and hierarchy checks.
    globe_bbox = world_bbox([globe_body])
    band_bbox = world_bbox([band])
    north_bbox = world_bbox([north])
    south_bbox = world_bbox([south])
    pivot_world = pivot.matrix_world.translation.copy()
    record(
        "GlobePivot is at the sphere centre",
        (pivot_world - GLOBE_CENTER).length <= 1e-7,
        "world %s" % [rounded(value) for value in pivot_world],
    )
    record(
        "globe body preserves the 1.880 m diameter and centre",
        max(abs(globe_bbox["size"][axis] - 1.880) for axis in range(3)) <= 0.002
        and max(abs(globe_bbox["center"][axis] - GLOBE_CENTER[axis]) for axis in range(3)) <= 0.002,
        "bbox %s center %s" % (globe_bbox["size"], globe_bbox["center"]),
    )
    record(
        "equatorial band preserves the 0.960 m outer radius and 0.050 m height",
        max(abs(band_bbox["size"][axis] - (2.0 * BAND_OUTER if axis < 2 else BAND_HALF_HEIGHT * 2.0)) for axis in range(3)) <= 0.002
        and abs(band_bbox["center"][2] - GLOBE_CENTER.z) <= 0.002,
        "bbox %s center %s" % (band_bbox["size"], band_bbox["center"]),
    )
    record(
        "north polar fitting preserves the 0.170 x 0.170 x 0.040 m envelope",
        max(abs(north_bbox["size"][axis] - (0.170 if axis < 2 else 0.040)) for axis in range(3)) <= 0.002
        and abs(north_bbox["center"][2] - 5.020) <= 0.002,
        "bbox %s center %s" % (north_bbox["size"], north_bbox["center"]),
    )
    record(
        "south polar fitting preserves the 0.170 x 0.170 x 0.040 m envelope",
        max(abs(south_bbox["size"][axis] - (0.170 if axis < 2 else 0.040)) for axis in range(3)) <= 0.002
        and abs(south_bbox["center"][2] - 3.140) <= 0.002,
        "bbox %s center %s" % (south_bbox["size"], south_bbox["center"]),
    )
    record(
        "globe, band and caps are independent children of GlobePivot",
        all(
            obj.parent == pivot
            for obj in (globe_body, band, north, south)
        )
        and len({obj.data.name for obj in (globe_body, band, north, south)}) == 4,
        "parents: %s; mesh datablocks: %s"
        % (
            [obj.parent.name if obj.parent else None for obj in (globe_body, band, north, south)],
            [obj.data.name for obj in (globe_body, band, north, south)],
        ),
    )
    record(
        "globe body is a watertight, outward-facing sphere",
        globe_mesh_report["signed_volume_m3"] > 0.0
        and mesh_edge_topology(globe_body)["boundary_edges"] == 0
        and mesh_edge_topology(globe_body)["nonmanifold_edges"] == 0
        and mesh_volume(globe_body) > 0.0,
        "volume %.8f m3; topology %s" % (mesh_volume(globe_body), mesh_edge_topology(globe_body)),
    )
    record(
        "fitting meshes are watertight and outward-facing",
        all(
            mesh_volume(obj) > 0.0
            and mesh_edge_topology(obj)["boundary_edges"] == 0
            and mesh_edge_topology(obj)["nonmanifold_edges"] == 0
            for obj in (band, north, south)
        ),
        "volumes: %s"
        % [rounded(mesh_volume(obj), 10) for obj in (band, north, south)],
    )
    record(
        "all new meshes are independently editable",
        all(obj.data.users == 1 for obj in (globe_body, band, north, south)),
        "mesh users: %s" % [obj.data.users for obj in (globe_body, band, north, south)],
    )

    # Pole-cap spindle clearance: the minimum radial distance of the hole wall
    # must remain at least the 0.060 m spindle radius.
    north_hole_radii = [
        math.hypot(vertex.co.x, vertex.co.y)
        for vertex in north.data.vertices
        if math.hypot(vertex.co.x, vertex.co.y) < 0.061
        and abs(vertex.co.z) <= 0.0201
    ]
    south_hole_radii = [
        math.hypot(vertex.co.x, vertex.co.y)
        for vertex in south.data.vertices
        if math.hypot(vertex.co.x, vertex.co.y) < 0.061
        and abs(vertex.co.z) <= 0.0201
    ]
    hole_radii = north_hole_radii + south_hole_radii
    record(
        "polar fittings preserve the 0.060 m spindle clearance",
        hole_radii and min(hole_radii) >= 0.0600,
        "minimum hole radius %.6f m on %d sampled vertices"
        % (min(hole_radii) if hole_radii else -1.0, len(hole_radii)),
    )

    # UV and sphere checks.
    mesh = globe_body.data
    uv_layer = mesh.uv_layers.get("UVMap")
    uv_values = [data.uv for data in uv_layer.data] if uv_layer else []
    uv_min_u = min((uv.x for uv in uv_values), default=999.0)
    uv_min_v = min((uv.y for uv in uv_values), default=999.0)
    uv_max_u = max((uv.x for uv in uv_values), default=-999.0)
    uv_max_v = max((uv.y for uv in uv_values), default=-999.0)
    radius_errors = [
        abs(math.sqrt(vertex.co.x ** 2 + vertex.co.y ** 2 + vertex.co.z ** 2) - GLOBE_RADIUS)
        for vertex in mesh.vertices
    ]
    degenerate_faces = sum(1 for polygon in mesh.polygons if polygon.area <= 1e-12)
    record(
        "globe UVs cover the full equirectangular range with a seam at +Y",
        uv_layer is not None
        and len(uv_values) == len(mesh.loops)
        and uv_min_u >= -1e-7
        and uv_max_u <= 1.0 + 1e-7
        and uv_min_v >= -1e-7
        and uv_max_v <= 1.0 + 1e-7
        and degenerate_faces == 0,
        "UV u %.6f..%.6f, v %.6f..%.6f, %d loops, %d degenerate faces"
        % (uv_min_u, uv_max_u, uv_min_v, uv_max_v, len(uv_values), degenerate_faces),
    )
    record(
        "globe vertices lie on the 0.940 m sphere",
        max(radius_errors) <= 1e-6,
        "maximum radius error %.9f m" % max(radius_errors),
    )
    seam_faces = []
    for polygon in mesh.polygons:
        us = [uv_layer.data[index].uv.x for index in polygon.loop_indices]
        if max(us) - min(us) > 0.5:
            seam_faces.append(polygon.index)
    record(
        "no triangle spans more than half the atlas in u",
        not seam_faces,
        "large-u faces: %s" % seam_faces[:10],
    )
    # Texture, image and material checks.
    images = sorted(
        [image for image in bpy.data.images if image.name.startswith("Globe | Atlas | ")],
        key=lambda image: image.name,
    )
    image_rows = []
    for image in images:
        image_rows.append(
            {
                "name": image.name,
                "filepath": image.filepath,
                "size": list(image.size),
                "colorspace": image.colorspace_settings.name,
                "packed": bool(image.packed_file),
                "file_exists": os.path.isfile(bpy.path.abspath(image.filepath)),
            }
        )
    record(
        "exactly five unique globe atlas images are loaded from relative paths",
        len(images) == 5
        and len({image.filepath for image in images}) == 5
        and all(os.path.isfile(bpy.path.abspath(image.filepath)) for image in images),
        "%d images: %s" % (len(images), image_rows),
    )
    record(
        "atlas image colour spaces are correct",
        {image.name: image.colorspace_settings.name for image in images}
        == {
            "Globe | Atlas | Base colour": "sRGB",
            "Globe | Atlas | Emission mask": "sRGB",
            "Globe | Atlas | Metallic": "Non-Color",
            "Globe | Atlas | Normal": "Non-Color",
            "Globe | Atlas | Roughness": "Non-Color",
        },
        "%s" % {image.name: image.colorspace_settings.name for image in images},
    )
    record(
        "atlas image sizes match the authored resolution",
        {image.name: tuple(image.size) for image in images}
        == {
            "Globe | Atlas | Base colour": (4096, 2048),
            "Globe | Atlas | Emission mask": (4096, 2048),
            "Globe | Atlas | Metallic": (2048, 1024),
            "Globe | Atlas | Normal": (2048, 1024),
            "Globe | Atlas | Roughness": (2048, 1024),
        },
        "%s" % {image.name: tuple(image.size) for image in images},
    )
    principled = next(
        node for node in globe_material.node_tree.nodes
        if node.type == "BSDF_PRINCIPLED"
    )
    emission_strength = preview_socket(principled, ["Emission Strength"]).default_value
    emission_link = preview_socket(principled, ["Emission Color", "Emission"]).is_linked
    normal_link = preview_socket(principled, ["Normal"]).is_linked
    base_link = preview_socket(principled, ["Base Color"]).is_linked
    roughness_link = preview_socket(principled, ["Roughness"]).is_linked
    metallic_link = preview_socket(principled, ["Metallic"]).is_linked
    specular_level = float(
        preview_socket(principled, ["Specular IOR Level"]).default_value
    )
    record(
        "static globe material has the editable emission mask but zero emission strength",
        abs(float(emission_strength)) <= 1e-8
        and abs(specular_level - 0.2) <= 1e-6
        and emission_link
        and normal_link
        and base_link
        and roughness_link
        and metallic_link,
        "emission strength %.8f; specular %.4f; links base=%s rough=%s metal=%s normal=%s emission=%s"
        % (
            emission_strength,
            specular_level,
            base_link,
            roughness_link,
            metallic_link,
            normal_link,
            emission_link,
        ),
    )
    record(
        "globe material is assigned only to the new globe body",
        globe_material.users == 1
        and all(
            globe_material.name not in (object_materials(obj) or [])
            for obj in bpy.data.objects
            if obj != globe_body
        ),
        "material users %d" % globe_material.users,
    )
    record(
        "shared brass and bronze definitions remain unchanged",
        material_hash(brass) == material_hashes_before["MN | Antique brass"]
        and material_hash(bronze) == material_hashes_before["MN | Aged bronze"],
        "brass users %d; bronze users %d" % (brass.users, bronze.users),
    )

    # Intersection checks against stationary, out-of-scope mechanism parts.
    stationary_names = [
        "Armillary | Spindle",
        "Armillary | Spindle lower collar",
        "Armillary | Spindle upper collar",
        "Armillary | Prime meridian",
        "Armillary | Oblique meridian",
        "Armillary | Ecliptic",
        "Armillary | Fire (temporary)",
        "Armillary | Frost (temporary)",
        "Armillary | Nature (temporary)",
        "Armillary | Arcane (temporary)",
        "Armillary | Fire socket",
        "Armillary | Frost socket",
        "Armillary | Nature socket",
        "Armillary | Arcane socket",
    ]
    stationary = [bpy.data.objects.get(name) for name in stationary_names]
    if any(obj is None for obj in stationary):
        raise RuntimeError("Missing stationary armillary object for intersection checks")
    intersection_rows = []
    for new_name, new_obj in (
        ("band", band),
        ("north cap", north),
        ("south cap", south),
    ):
        for stationary_obj in stationary:
            count = bvh_overlap(new_obj, stationary_obj)
            intersection_rows.append(
                {"new": new_name, "against": stationary_obj.name, "triangles": count}
            )
    unintended = [row for row in intersection_rows if row["triangles"] > 0]
    record(
        "new band and caps do not intersect the preserved armillary mechanism",
        not unintended,
        "overlaps: %s" % (unintended if unintended else "none"),
    )
    intentional = []
    for stationary_obj in stationary:
        count = bvh_overlap(globe_body, stationary_obj)
        if count > 0:
            intentional.append(
                {"against": stationary_obj.name, "triangles": count}
            )
    # The historic spindle passes through the globe body by design; any other
    # preserved mechanism overlap is unexpected.
    unexpected_globe = [
        row for row in intentional
        if row["against"] not in {"Armillary | Spindle"}
    ]
    record(
        "the globe body intersects only the historic spindle by design",
        not unexpected_globe,
        "intentional overlaps: %s; unexpected: %s"
        % (intentional, unexpected_globe if unexpected_globe else "none"),
    )

    # Pivot study: a surface point and the object origins must stay stationary
    # around the pivot axis; the saved orientation is restored to zero.
    equator_vertex = None
    for vertex in mesh.vertices:
        if (
            abs(vertex.co.z) <= 1e-6
            and abs(vertex.co.x) <= 1e-6
            and vertex.co.y < 0.0
        ):
            equator_vertex = vertex
            break
    if equator_vertex is None:
        raise RuntimeError("Could not find the front equator vertex for the pivot study")
    pivot_study = []
    for angle in range(0, 360, 45):
        pivot.rotation_euler[2] = math.radians(angle)
        update_review()
        world_point = globe_body.matrix_world @ equator_vertex.co
        origin = globe_body.matrix_world.translation.copy()
        pivot_study.append(
            {
                "angle_deg": angle,
                "origin_world": [rounded(value, 8) for value in origin],
                "surface_point_world": [rounded(value, 8) for value in world_point],
                "surface_radius_from_center_m": rounded(
                    (world_point - GLOBE_CENTER).length, 8
                ),
                "surface_z_m": rounded(world_point.z, 8),
            }
        )
    pivot.rotation_euler[2] = 0.0
    update_review()
    record(
        "temporary 360 degree pivot study keeps the centre stationary",
        all(
            (Vector(row["origin_world"]) - GLOBE_CENTER).length <= 1e-7
            and abs(row["surface_radius_from_center_m"] - GLOBE_RADIUS) <= 1e-6
            and abs(row["surface_z_m"] - GLOBE_CENTER.z) <= 1e-6
            for row in pivot_study
        )
        and pivot.rotation_euler.z == 0.0,
        "angles %s; restored static angle 0" % [row["angle_deg"] for row in pivot_study],
    )

    # Preserved object and material verification after the build.
    preserved_after = {}
    for name in preserved_names:
        errors = compare_preserved_object(
            bpy.data.objects.get(name), fingerprint["objects"][name]
        )
        if errors:
            preserved_after[name] = errors
    record(
        "all preserved Stage 1.2 objects still match the fingerprint after the build",
        not preserved_after,
        "preserved %d objects; errors: %s"
        % (len(preserved_names), preserved_after if preserved_after else "none"),
    )
    changed_materials = []
    for name, definition in material_definitions_before.items():
        material = bpy.data.materials.get(name)
        if material is None:
            changed_materials.append((name, "missing"))
            continue
        if material_hash(material) != sha256_text(json.dumps(definition, sort_keys=True)):
            changed_materials.append((name, "definition changed"))
    record(
        "all pre-existing material definitions are unchanged",
        not changed_materials,
        "changed: %s" % (changed_materials if changed_materials else "none"),
    )
    expected_asset_scene = sorted(
        name
        for name, row in fingerprint["objects"].items()
        if set(row["collections"]) & {"01 | Foundation", "02 | Pedestal"}
    )
    record(
        "Stage 1.2 asset scene objects are unchanged",
        sorted(obj.name for obj in asset_scene.objects) == expected_asset_scene
        and len(asset_scene.objects) == 39,
        "%d asset scene objects" % len(asset_scene.objects),
    )

    # Review setup checks against the captured Stage 1.2 inspection.
    inspection_path = os.path.join(REVIEW_DIR, "stage1_2_inspection.json")
    with open(inspection_path, "r", encoding="utf-8") as handle:
        inspection = json.load(handle)
    camera_errors = []
    for row in inspection["cameras"]:
        obj = bpy.data.objects.get(row["name"])
        if obj is None or obj.type != "CAMERA":
            camera_errors.append((row["name"], "missing"))
            continue
        current_loc = [float(value) for value in obj.location]
        current_rot = [math.degrees(value) for value in obj.rotation_euler]
        expected_loc = [float(value) for value in row["loc"]]
        expected_rot = [float(value) for value in row["rot"]]
        if (
            max(abs(current_loc[i] - expected_loc[i]) for i in range(3)) > 1e-3
            or max(abs(current_rot[i] - expected_rot[i]) for i in range(3)) > 1e-3
        ):
            camera_errors.append((row["name"], current_loc, current_rot, expected_loc, expected_rot))
    record(
        "review cameras are unchanged",
        not camera_errors,
        "errors: %s" % (camera_errors if camera_errors else "none"),
    )
    light_errors = []
    for row in inspection["lights"]:
        obj = bpy.data.objects.get(row["name"])
        if obj is None or obj.type != "LIGHT":
            light_errors.append((row["name"], "missing"))
            continue
        current_color = [float(value) for value in obj.data.color]
        expected_color = [float(value) for value in row["light"]["color"]]
        current_size = float(obj.data.size) if hasattr(obj.data, "size") else None
        expected_size = row["light"]["size"]
        if (
            obj.data.type != row["light"]["type"]
            or abs(float(obj.data.energy) - float(row["light"]["energy"])) > 1e-4
            or max(abs(current_color[i] - expected_color[i]) for i in range(3)) > 1e-5
            or (
                current_size is not None
                and expected_size is not None
                and abs(current_size - float(expected_size)) > 1e-5
            )
        ):
            light_errors.append(
                (
                    row["name"],
                    {
                        "type": obj.data.type,
                        "energy": float(obj.data.energy),
                        "color": current_color,
                        "size": current_size,
                    },
                    row["light"],
                )
            )
    record(
        "review lights are unchanged",
        not light_errors,
        "errors: %s" % (light_errors if light_errors else "none"),
    )
    render_before = render_before_build
    current_render = render_settings(review_scene)
    record(
        "review render settings are unchanged by the build",
        current_render == render_before,
        "current %s" % current_render,
    )

    # Counts and accounting after the build.
    review_scene.view_layers[0].update()
    asset_meshes = [
        obj for obj in review_scene.objects
        if obj.type == "MESH"
        and (
            "01 | Foundation" in [c.name for c in obj.users_collection]
            or "02 | Pedestal" in [c.name for c in obj.users_collection]
            or "03 | Context | Armillary (temporary)" in [c.name for c in obj.users_collection]
            or GLOBE_COLLECTION in [c.name for c in obj.users_collection]
        )
    ]
    for obj in asset_meshes:
        obj.data.calc_loop_triangles()
    counts_after = {
        "objects": len(bpy.data.objects),
        "meshes": len(bpy.data.meshes),
        "materials": len(bpy.data.materials),
        "images": len(bpy.data.images),
        "texts": len(bpy.data.texts),
        "review_objects": len(review_scene.objects),
        "asset_objects": len(asset_scene.objects),
        "armillary_objects": len(armillary_collection.objects),
        "armillary_meshes": len(
            [obj for obj in armillary_collection.objects if obj.type == "MESH"]
        ),
        "globe_objects": len(globe_collection.objects),
        "globe_meshes": len([obj for obj in globe_collection.objects if obj.type == "MESH"]),
        "globe_triangles": sum(
            len(obj.data.loop_triangles)
            for obj in globe_collection.objects
            if obj.type == "MESH"
        ),
        "asset_meshes": len(asset_meshes),
        "asset_triangles": sum(len(obj.data.loop_triangles) for obj in asset_meshes),
        "asset_vertices": sum(len(obj.data.vertices) for obj in asset_meshes),
    }
    new_object_stats = {}
    for obj in (globe_body, band, north, south):
        stats = mesh_stats(obj)
        stats["bbox"] = world_bbox([obj])
        stats["volume_m3"] = rounded(mesh_volume(obj), 10)
        stats["topology"] = mesh_edge_topology(obj)
        stats["materials"] = object_materials(obj)
        new_object_stats[obj.name] = stats

    # Confirm the fixed monument envelope from the preserved structural assets.
    foundation_objects = collection_meshes("01 | Foundation")
    pedestal_objects = collection_meshes("02 | Pedestal")
    foundation_bbox = world_bbox(foundation_objects)
    pedestal_bbox = world_bbox(pedestal_objects)
    mosaic_objects = collection_meshes("04 | Context | Compass mosaic (temporary)")
    mosaic_bbox = world_bbox(mosaic_objects)
    spindle = bpy.data.objects["Armillary | Spindle"]
    spindle_bbox = world_bbox([spindle])
    record(
        "foundation and monument envelopes are preserved",
        abs(foundation_bbox["size"][0] - 3.500) <= 0.002
        and abs(foundation_bbox["size"][1] - 3.500) <= 0.002
        and abs(foundation_bbox["size"][2] - 0.720) <= 0.002
        and abs(pedestal_bbox["max"][2] - 2.710) <= 0.002
        and pedestal_bbox["max"][2] < 3.140
        and abs(spindle_bbox["max"][2] - 5.500) <= 0.002
        and abs(spindle_bbox["size"][0] - 0.120) <= 0.002
        and abs(spindle_bbox["size"][1] - 0.120) <= 0.002
        and abs(mosaic_bbox["size"][0] - 7.000) <= 0.002
        and abs(mosaic_bbox["size"][1] - 7.000) <= 0.002,
        "foundation %s; pedestal top %.4f; spindle %s; mosaic %s"
        % (
            foundation_bbox["size"],
            pedestal_bbox["max"][2],
            spindle_bbox["size"],
            mosaic_bbox["size"],
        ),
    )

    # Save the Stage 2 source.
    review_scene.camera = bpy.data.objects["CAM | Full monument preview"]
    pivot.rotation_euler[2] = 0.0
    update_review()
    bpy.ops.wm.save_as_mainfile(filepath=TARGET_PATH, check_existing=False)
    target_hash = sha256_file(TARGET_PATH)
    revision_hashes = {}
    for name in ("meridian_nexus_stage1.blend",
                 "meridian_nexus_stage1_1.blend",
                 "meridian_nexus_stage1_2.blend"):
        path = os.path.join(SOURCE_DIR, name)
        revision_hashes[name] = sha256_file(path)
    record(
        "earlier Stage 1, 1.1 and 1.2 revisions are unchanged",
        revision_hashes["meridian_nexus_stage1.blend"]
        == "bfd78b30134c61b81e06ecd1bc452e99f08b48bf993d82602e749625937fa8fb"
        and revision_hashes["meridian_nexus_stage1_1.blend"]
        == "50a8c46a0314b2e2dcb9356db511ae3f553f9ca66dbac058dbef72fee71da0b6"
        and revision_hashes["meridian_nexus_stage1_2.blend"] == SOURCE_SHA256,
        revision_hashes,
    )

    report = {
        "schema": "meridian_nexus_stage2_build_v1",
        "source": {"path": source_path, "name": SOURCE_NAME, "sha256": source_hash},
        "target": {
            "path": TARGET_PATH,
            "name": TARGET_NAME,
            "sha256": target_hash,
            "size_bytes": os.path.getsize(TARGET_PATH),
        },
        "blender_version": bpy.app.version_string,
        "elapsed_seconds": round(time.time() - START_TIME, 3),
        "removed_objects": removed_report,
        "new_objects": new_object_stats,
        "globe_mesh": globe_mesh_report,
        "band_mesh": band_mesh_report,
        "cap_mesh": cap_mesh_report,
        "pivot_study": pivot_study,
        "intersections": intersection_rows,
        "intentional_globe_intersections": intentional,
        "counts_before": counts_before,
        "counts_after": counts_after,
        "materials_before": material_definitions_before,
        "material_hashes_before": material_hashes_before,
        "material_hashes_after": {
            name: material_hash(material)
            for name, material in bpy.data.materials.items()
        },
        "images": image_rows,
        "texture_accounting": accounting,
        "constellation_summary": {
            "schema": constellations["schema"],
            "group_count": constellations["group_count"],
            "constellation_star_count": constellations["constellation_star_count"],
            "connection_count": constellations["connection_count"],
            "isolated_star_count": constellations["isolated_star_count"],
            "minimum_group_centre_separation_deg": constellations[
                "minimum_group_centre_separation_deg"
            ],
            "source_sha256": accounting["source_sha256"],
            "embedded_text_sha256": sha256_text(text.as_string()),
        },
        "revision_hashes": revision_hashes,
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
    print("BUILD_PASS", report["passed"])
    for check in checks:
        print(("PASS" if check["pass"] else "FAIL"), "-", check["check"], "-", check["detail"])


if __name__ == "__main__":
    main()
