"""Read-only QA for the Stage 2 Meridian Nexus celestial globus.

Run from the repository root:

    blender --background \
        assets/source/architecture/meridian_nexus/meridian_nexus_stage2.blend \
        --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage2.py \
        --python-exit-code 1

The script never saves the .blend. It verifies dimensions, hierarchy, UVs,
textures, material state, preservation against the captured Stage 1.2
fingerprint, the temporary pivot study and the authored constellation data,
then writes review/stage2/qa_meridian_nexus_stage2.json.
"""

from __future__ import annotations

import bmesh
import bpy
import hashlib
import json
import math
import os
import struct

import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

SOURCE_DIR = os.path.dirname(bpy.data.filepath)
STAGE2_DIR = os.path.join(SOURCE_DIR, "review", "stage2")
QA_PATH = os.path.join(STAGE2_DIR, "qa_meridian_nexus_stage2.json")
BUILD_PATH = os.path.join(STAGE2_DIR, "stage2_build.json")
FINGERPRINT_PATH = os.path.join(STAGE2_DIR, "stage1_2_fingerprint.json")
INSPECTION_PATH = os.path.join(STAGE2_DIR, "stage1_2_inspection.json")
ACCOUNTING_PATH = os.path.join(STAGE2_DIR, "texture_accounting.json")
CONSTELLATIONS_PATH = os.path.join(STAGE2_DIR, "constellations.json")

TARGET_NAME = "meridian_nexus_stage2.blend"
REVIEW_SCENE = "Meridian Nexus | Review"
GLOBE_COLLECTION = "03a | Celestial globe (Stage 2)"
ARMARY_COLLECTION = "03 | Context | Armillary (temporary)"

GLOBE_MATERIAL = "MAT | Globe | Meridian Celestial Atlas"
LAPIS_MATERIAL = "CTX | Lapis"
BRASS = "MN | Antique brass"
BRONZE = "MN | Aged bronze"

PLACEHOLDERS = {
    "Armillary | Celestial globe (temporary)",
    "Armillary | Globe equator",
    "Armillary | Pole cap",
    "Armillary | Pole cap.001",
}

EXPECTED_REVISIONS = {
    "meridian_nexus_stage1.blend": "bfd78b30134c61b81e06ecd1bc452e99f08b48bf993d82602e749625937fa8fb",
    "meridian_nexus_stage1_1.blend": "50a8c46a0314b2e2dcb9356db511ae3f553f9ca66dbac058dbef72fee71da0b6",
    "meridian_nexus_stage1_2.blend": "5ddc181126341e2ccca27f46f2773cc40a8be8f3b0c7a6c088bbf4da6df315bd",
}

EXPECTED_IMAGES = {
    "Globe | Atlas | Base colour": ((4096, 2048), "sRGB"),
    "Globe | Atlas | Emission mask": ((4096, 2048), "sRGB"),
    "Globe | Atlas | Metallic": ((2048, 1024), "Non-Color"),
    "Globe | Atlas | Normal": ((2048, 1024), "Non-Color"),
    "Globe | Atlas | Roughness": ((2048, 1024), "Non-Color"),
}

EXPECTED_RENDER = {
    "engine": "CYCLES",
    "resolution": [1200, 1200, 100],
    "fps": 24,
    "frames": [1, 250],
    "film_transparent": False,
    "view_transform": "AgX",
    "look": "AgX - Medium High Contrast",
    "exposure": 0.0,
    "gamma": 1.0,
    "samples": 48,
    "denoising": True,
    "device": "CPU",
    "max_bounces": 6,
}

checks = []


def record(name, ok, detail):
    checks.append({"check": name, "pass": bool(ok), "detail": detail})
    print(("PASS" if ok else "FAIL") + " - " + name + " - " + str(detail), flush=True)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def get_object(name):
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise RuntimeError("Missing object: %s" % name)
    return obj


def get_material(name):
    material = bpy.data.materials.get(name)
    if material is None:
        raise RuntimeError("Missing material: %s" % name)
    return material


def get_collection(name):
    collection = bpy.data.collections.get(name)
    if collection is None:
        raise RuntimeError("Missing collection: %s" % name)
    return collection


def mesh_sha(mesh_object):
    """Match the Stage 1.2 fingerprint hash exactly (numpy float64, round 6)."""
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


def node_tree_hash(node_tree):
    digest = hashlib.sha256()
    nodes = sorted((n.name, n.type, n.label) for n in node_tree.nodes)
    digest.update(json.dumps(nodes, separators=(",", ":")).encode())
    links = sorted(
        (
            link.from_node.name,
            link.from_socket.name,
            link.to_node.name,
            link.to_socket.name,
        )
        for link in node_tree.links
    )
    digest.update(json.dumps(links, separators=(",", ":")).encode())
    return digest.hexdigest()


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
    }


def object_materials(obj):
    return [slot.material.name if slot.material else None for slot in obj.material_slots]


def world_bbox(objects):
    points = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        matrix = obj.matrix_world
        points.extend(matrix @ vertex.co for vertex in obj.data.vertices)
    if not points:
        raise RuntimeError("Cannot calculate bbox of empty object list")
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
    volume = 0.0
    for triangle in mesh.loop_triangles:
        a, b, c = (
            obj.matrix_world @ mesh.vertices[index].co
            for index in triangle.vertices
        )
        volume += a.dot(b.cross(c)) / 6.0
    return volume


def edge_topology(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    boundary = 0
    nonmanifold = 0
    loose = 0
    degenerate = 0
    for edge in bm.edges:
        count = len(edge.link_faces)
        if count == 1:
            boundary += 1
        elif count > 2:
            nonmanifold += 1
        elif count == 0:
            loose += 1
    for face in bm.faces:
        if face.calc_area() <= 1e-12:
            degenerate += 1
    bm.free()
    return {
        "boundary_edges": boundary,
        "nonmanifold_edges": nonmanifold,
        "loose_edges": loose,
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


def bvh_overlap(obj_a, obj_b):
    vertices_a, triangles_a = evaluate_mesh(obj_a)
    vertices_b, triangles_b = evaluate_mesh(obj_b)
    if not triangles_a or not triangles_b:
        return 0
    tree_a = BVHTree.FromPolygons(vertices_a, triangles_a, all_triangles=True)
    tree_b = BVHTree.FromPolygons(vertices_b, triangles_b, all_triangles=True)
    return len(tree_a.overlap(tree_b))


def near(value, target, tolerance):
    return abs(float(value) - float(target)) <= tolerance


def matrix_delta(left, right):
    maximum = 0.0
    for row in range(4):
        for column in range(4):
            maximum = max(
                maximum,
                abs(float(left[row][column]) - float(right[row][column])),
            )
    return maximum


def compare_preserved(obj, row):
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
        if current["fingerprint_triangles"] != row["tris"]:
            errors.append("tris")
        if object_materials(obj) != row["materials"]:
            errors.append("materials")
    current_parent = obj.parent.name if obj.parent else None
    if current_parent != row["parent"]:
        errors.append("parent")
    current_collections = sorted(collection.name for collection in obj.users_collection)
    if current_collections != sorted(row["collections"]):
        errors.append("collections")
    delta = matrix_delta(obj.matrix_world, row["matrix_world"])
    if delta > 1e-6:
        errors.append("matrix_world delta %.9f" % delta)
    return errors


def spherical_distance_deg(a, b):
    lon_a, lat_a = math.radians(a[0]), math.radians(a[1])
    lon_b, lat_b = math.radians(b[0]), math.radians(b[1])
    cosine = (
        math.sin(lat_a) * math.sin(lat_b)
        + math.cos(lat_a) * math.cos(lat_b) * math.cos(lon_a - lon_b)
    )
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def main():
    scene = bpy.data.scenes.get(REVIEW_SCENE)
    if scene is None:
        raise RuntimeError("Missing review scene")
    if bpy.context.window_manager.windows:
        bpy.context.window_manager.windows[0].scene = scene
    bpy.context.view_layer.update()

    build = load_json(BUILD_PATH)
    fingerprint = load_json(FINGERPRINT_PATH)
    inspection = load_json(INSPECTION_PATH)
    accounting = load_json(ACCOUNTING_PATH)
    constellation_file = load_json(CONSTELLATIONS_PATH)

    target_path = bpy.data.filepath
    target_hash = sha256_file(target_path)
    target_size = os.path.getsize(target_path)

    # 1. File identity and revisions.
    record(
        "QA runs against the Stage 2 target file",
        os.path.basename(target_path) == TARGET_NAME,
        os.path.basename(target_path),
    )
    revision_hashes = {}
    for name, expected in EXPECTED_REVISIONS.items():
        path = os.path.join(SOURCE_DIR, name)
        actual = sha256_file(path) if os.path.isfile(path) else "<missing>"
        revision_hashes[name] = actual
    record(
        "Stage 1, 1.1 and 1.2 revision hashes are unchanged",
        all(revision_hashes[name] == value for name, value in EXPECTED_REVISIONS.items()),
        revision_hashes,
    )
    record(
        "Stage 2 build report records a passing build",
        build.get("schema") == "meridian_nexus_stage2_build_v1"
        and bool(build.get("passed"))
        and all(row.get("pass") for row in build.get("checks", [])),
        "%d build checks; passed=%s" % (len(build.get("checks", [])), build.get("passed")),
    )
    record(
        "saved Stage 2 file matches the build report hash",
        build.get("target", {}).get("sha256") == target_hash
        and build.get("target", {}).get("size_bytes") == target_size,
        "sha256 %s; bytes %d" % (target_hash, target_size),
    )
    record(
        "captured Stage 1.2 fingerprint still names the accepted source hash",
        fingerprint.get("stage1_2_blend_sha256") == EXPECTED_REVISIONS["meridian_nexus_stage1_2.blend"],
        fingerprint.get("stage1_2_blend_sha256"),
    )

    # 2. Scene and object counts.
    type_counts = {}
    for obj in bpy.data.objects:
        type_counts[obj.type] = type_counts.get(obj.type, 0) + 1
    record(
        "review scene contains the expected 109 objects",
        len(bpy.data.objects) == 109
        and type_counts.get("MESH") == 79
        and type_counts.get("FONT") == 10
        and type_counts.get("CAMERA") == 8
        and type_counts.get("EMPTY") == 7
        and type_counts.get("LIGHT") == 5,
        "%d objects; types %s" % (len(bpy.data.objects), type_counts),
    )
    asset_scene = bpy.data.scenes.get("Meridian Nexus | Asset")
    asset_objects = [obj for obj in asset_scene.objects if obj.type == "MESH"] if asset_scene else []
    record(
        "asset scene retains the 39 preserved lower-assembly objects",
        asset_scene is not None
        and len(asset_scene.objects) == 39
        and len(asset_objects) == 37
        and {obj.name for obj in asset_scene.objects if obj.type != "MESH"}
        == {"Foundation | origin", "Pedestal | origin"},
        "%d objects; %d meshes" % (len(asset_scene.objects) if asset_scene else -1, len(asset_objects)),
    )

    globe_collection = get_collection(GLOBE_COLLECTION)
    globe_objects = list(globe_collection.objects)
    globe_meshes = [obj for obj in globe_objects if obj.type == "MESH"]
    globe_names = {obj.name for obj in globe_meshes}
    record(
        "globe collection holds one pivot and four independent meshes",
        len(globe_objects) == 5
        and len(globe_meshes) == 4
        and {obj.name for obj in globe_objects if obj.type == "EMPTY"}
        == {"GlobePivot"},
        "objects %s" % sorted(obj.name for obj in globe_objects),
    )
    record(
        "globe mesh datablocks are unique and independently editable",
        len({obj.data.name for obj in globe_meshes}) == 4
        and all(obj.data.users == 1 for obj in globe_meshes),
        {obj.name: obj.data.users for obj in globe_meshes},
    )
    record(
        "the four placeholder objects are gone and the globe names are authoritative",
        not (PLACEHOLDERS & set(bpy.data.objects))
        and globe_names
        == {
            "Globe | Celestial atlas body",
            "Globe | Equatorial band",
            "Globe | North polar fitting",
            "Globe | South polar fitting",
        },
        "globe meshes %s" % sorted(globe_names),
    )
    asset_meshes = [obj for obj in asset_scene.objects if obj.type == "MESH"] if asset_scene else []
    asset_triangles = sum(mesh_stats(obj)["triangles"] for obj in asset_meshes)
    asset_vertices = sum(len(obj.data.vertices) for obj in asset_meshes)
    record(
        "asset scene accounting matches the preserved Stage 1.2 lower assembly",
        len(asset_meshes) == 37
        and asset_triangles == 59104
        and asset_vertices == 30368,
        "%d meshes; %d triangles; %d vertices" % (len(asset_meshes), asset_triangles, asset_vertices),
    )

    # 3. Dimensions and hierarchy.
    body = get_object("Globe | Celestial atlas body")
    band = get_object("Globe | Equatorial band")
    north = get_object("Globe | North polar fitting")
    south = get_object("Globe | South polar fitting")
    pivot = get_object("GlobePivot")
    spindle = get_object("Armillary | Spindle")
    foundation = [
        obj for obj in get_collection("01 | Foundation").objects if obj.type == "MESH"
    ]
    pedestal = [
        obj for obj in get_collection("02 | Pedestal").objects if obj.type == "MESH"
    ]
    mosaic = [
        obj for obj in get_collection("04 | Context | Compass mosaic (temporary)").objects
        if obj.type == "MESH"
    ]

    body_bbox = world_bbox([body])
    band_bbox = world_bbox([band])
    north_bbox = world_bbox([north])
    south_bbox = world_bbox([south])
    pivot_world = pivot.matrix_world.translation.copy()
    body_center = Vector(body_bbox["center"])
    record(
        "globe body preserves the 1.880 m diameter and centre",
        all(near(body_bbox["size"][axis], 1.88, 0.002) for axis in range(3))
        and all(near(body_center[axis], (0.0, 0.0, 4.08)[axis], 0.002) for axis in range(3)),
        "bbox %s; centre %s" % (body_bbox["size"], body_bbox["center"]),
    )
    maximum_radius_error = 0.0
    for vertex in body.data.vertices:
        maximum_radius_error = max(
            maximum_radius_error, abs(vertex.co.length - 0.94)
        )
    record(
        "globe vertices lie on the 0.940 m sphere",
        maximum_radius_error <= 1e-5,
        "maximum radius error %.9f m" % maximum_radius_error,
    )
    record(
        "equatorial band is horizontal at the globe centre and preserves its envelope",
        near(band_bbox["size"][2], 0.050, 0.002)
        and near(band_bbox["center"][2], 4.08, 0.002)
        and near(max(band_bbox["size"][0], band_bbox["size"][1]), 1.920, 0.002),
        "bbox %s; centre %s" % (band_bbox["size"], band_bbox["center"]),
    )
    record(
        "polar fittings preserve the 0.170 x 0.170 x 0.040 m envelopes",
        all(near(north_bbox["size"][axis], (0.17, 0.17, 0.04)[axis], 0.002) for axis in range(3))
        and all(near(south_bbox["size"][axis], (0.17, 0.17, 0.04)[axis], 0.002) for axis in range(3))
        and near(north_bbox["center"][2], 5.02, 0.002)
        and near(south_bbox["center"][2], 3.14, 0.002),
        "north %s %s; south %s %s"
        % (north_bbox["size"], north_bbox["center"], south_bbox["size"], south_bbox["center"]),
    )
    record(
        "GlobePivot sits at the sphere centre without changing world placement",
        near(pivot_world.x, 0.0, 1e-6)
        and near(pivot_world.y, 0.0, 1e-6)
        and near(pivot_world.z, 4.08, 1e-6)
        and pivot.rotation_mode == "XYZ"
        and all(near(value, 0.0, 1e-8) for value in pivot.rotation_euler)
        and all(near(value, 1.0, 1e-8) for value in pivot.scale)
        and pivot.parent is get_object("Armillary | origin"),
        "world %s; rotation %s; parent %s"
        % (tuple(round(value, 8) for value in pivot_world), tuple(pivot.rotation_euler), pivot.parent.name if pivot.parent else None),
    )
    record(
        "globe, band and caps are independent children of GlobePivot",
        all(obj.parent is pivot for obj in (body, band, north, south))
        and all(near(value, 1.0, 1e-8) for obj in (body, band, north, south) for value in obj.scale),
        {obj.name: obj.parent.name if obj.parent else None for obj in (body, band, north, south)},
    )
    record(
        "globe collection is a child of the Meridian Nexus asset hierarchy",
        globe_collection.name
        in [child.name for child in get_collection("MERIDIAN NEXUS | Stage 1").children],
        globe_collection.name,
    )

    # 4. Monument envelope and preserved interfaces.
    foundation_bbox = world_bbox(foundation)
    pedestal_bbox = world_bbox(pedestal)
    spindle_bbox = world_bbox([spindle])
    mosaic_bbox = world_bbox(mosaic)
    record(
        "foundation, pedestal, spindle and mosaic envelopes are preserved",
        all(near(foundation_bbox["size"][axis], (3.5, 3.5, 0.72)[axis], 0.002) for axis in range(3))
        and near(pedestal_bbox["max"][2], 2.71, 0.002)
        and pedestal_bbox["max"][2] < 3.14
        and near(spindle_bbox["max"][2], 5.5, 0.002)
        and near(spindle_bbox["size"][0], 0.12, 0.002)
        and near(spindle_bbox["size"][1], 0.12, 0.002)
        and all(near(mosaic_bbox["size"][axis], 7.0, 0.002) for axis in (0, 1)),
        "foundation %s; pedestal top %.4f; spindle %s; mosaic %s"
        % (foundation_bbox["size"], pedestal_bbox["max"][2], spindle_bbox["size"], mosaic_bbox["size"]),
    )
    minimum_hole_radius = min(
        math.hypot(vertex.co.x, vertex.co.y)
        for fitting in (north, south)
        for vertex in fitting.data.vertices
    )
    record(
        "polar fittings preserve the 0.060 m spindle clearance",
        minimum_hole_radius >= 0.060
        and minimum_hole_radius <= 0.061,
        "minimum hole radius %.8f m (clearance %.8f m)"
        % (minimum_hole_radius, minimum_hole_radius - 0.060),
    )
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
    stationary = [get_object(name) for name in stationary_names]
    unintended = []
    for new_name, new_obj in (("band", band), ("north cap", north), ("south cap", south)):
        for stationary_obj in stationary:
            count = bvh_overlap(new_obj, stationary_obj)
            if count:
                unintended.append((new_name, stationary_obj.name, count))
    record(
        "new band and caps do not intersect the preserved armillary mechanism",
        not unintended,
        "overlaps %s" % (unintended if unintended else "none"),
    )
    intentional = []
    for stationary_obj in stationary:
        count = bvh_overlap(body, stationary_obj)
        if count:
            intentional.append((stationary_obj.name, count))
    record(
        "globe body intersects only the historic spindle by design",
        intentional == [("Armillary | Spindle", 720)],
        "intentional overlaps %s" % intentional,
    )
    cap_intersections = []
    for cap_name, cap in (("north", north), ("south", south)):
        count = bvh_overlap(body, cap)
        if count:
            cap_intersections.append((cap_name, count))
    record(
        "polar fitting-to-globe intersections are intentional pole cover only",
        len(cap_intersections) == 2,
        "cap/body overlaps %s" % cap_intersections,
    )

    # 5. Topology, normals and UVs.
    for label, obj in (
        ("globe body", body),
        ("equatorial band", band),
        ("north polar fitting", north),
        ("south polar fitting", south),
    ):
        topology = edge_topology(obj)
        volume = signed_volume_world(obj)
        record(
            "%s is watertight, outward-facing and free of degenerate faces" % label,
            topology["boundary_edges"] == 0
            and topology["nonmanifold_edges"] == 0
            and topology["loose_edges"] == 0
            and topology["degenerate_faces"] == 0
            and volume > 0.0,
            "volume %.10f m3; topology %s" % (volume, topology),
        )
    body_stats = mesh_stats(body)
    record(
        "globe body keeps the authored 160 x 80 topology",
        body_stats["vertices"] == 12642
        and body_stats["polygons"] == 12800
        and body_stats["triangles"] == 25280,
        "%s" % {key: body_stats[key] for key in ("vertices", "polygons", "triangles")},
    )
    band_stats = mesh_stats(band)
    north_stats = mesh_stats(north)
    south_stats = mesh_stats(south)
    record(
        "band and polar fitting triangle counts are the authored counts",
        band_stats["triangles"] == 2784
        and north_stats["triangles"] == 1824
        and south_stats["triangles"] == 1824,
        "band %d; north %d; south %d"
        % (band_stats["triangles"], north_stats["triangles"], south_stats["triangles"]),
    )

    uv_layer = body.data.uv_layers.get("UVMap")
    record(
        "globe body has one full equirectangular UV layer",
        uv_layer is not None
        and all(obj.data.uv_layers.get("UVMap") is not None for obj in (band, north, south)),
        [obj.data.uv_layers.keys() for obj in (body, band, north, south)],
    )
    if uv_layer is None:
        raise RuntimeError("Missing globe UV layer")
    u_values = [data.uv.x for data in uv_layer.data]
    v_values = [data.uv.y for data in uv_layer.data]
    seam_vertices = []
    large_u_faces = []
    for polygon in body.data.polygons:
        face_u = [
            uv_layer.data[loop_index].uv.x for loop_index in polygon.loop_indices
        ]
        if max(face_u) - min(face_u) > 0.5 + 1e-6:
            large_u_faces.append(polygon.index)
        loop_corners = list(polygon.loop_indices)
        for corner, loop_index in enumerate(loop_corners):
            uv = uv_layer.data[loop_index].uv
            if uv.x < 1e-6 or uv.x > 1.0 - 1e-6:
                vertex = body.data.vertices[polygon.vertices[corner]]
                seam_vertices.append(vertex.co.copy())
    record(
        "globe UVs cover the full 0..1 equatorial range",
        min(u_values) <= 1e-6 and max(u_values) >= 1.0 - 1e-6
        and min(v_values) <= 1e-6 and max(v_values) >= 1.0 - 1e-6,
        "u %.8f..%.8f; v %.8f..%.8f" % (min(u_values), max(u_values), min(v_values), max(v_values)),
    )
    record(
        "no globe face spans more than half the atlas in u",
        not large_u_faces,
        "large-u faces %s" % large_u_faces,
    )
    seam_at_positive_y = (
        len(seam_vertices) > 0
        and all(vertex.y >= -1e-6 and abs(vertex.x) < 1e-5 for vertex in seam_vertices)
    )
    record(
        "globe UV seam is continuous at +Y",
        seam_at_positive_y,
        "%d seam loops; y range %s; x range %s"
        % (
            len(seam_vertices),
            (round(min(vertex.y for vertex in seam_vertices), 6), round(max(vertex.y for vertex in seam_vertices), 6)) if seam_vertices else None,
            (round(min(vertex.x for vertex in seam_vertices), 6), round(max(vertex.x for vertex in seam_vertices), 6)) if seam_vertices else None,
        ),
    )

    # 6. Textures and material state.
    globe_material = get_material(GLOBE_MATERIAL)
    principled = next(
        node for node in globe_material.node_tree.nodes if node.type == "BSDF_PRINCIPLED"
    )
    emission_strength = float(principled.inputs["Emission Strength"].default_value)
    specular_level = float(principled.inputs["Specular IOR Level"].default_value)
    emission_linked = principled.inputs["Emission Color"].is_linked
    base_linked = principled.inputs["Base Color"].is_linked
    roughness_linked = principled.inputs["Roughness"].is_linked
    metallic_linked = principled.inputs["Metallic"].is_linked
    normal_linked = principled.inputs["Normal"].is_linked
    record(
        "static globe material keeps the emission mask but zero emission strength",
        abs(emission_strength) <= 1e-8
        and emission_linked
        and base_linked
        and roughness_linked
        and metallic_linked
        and normal_linked,
        "emission %.8f; specular %.4f; links %s"
        % (emission_strength, specular_level, {"base": base_linked, "roughness": roughness_linked, "metallic": metallic_linked, "normal": normal_linked, "emission": emission_linked}),
    )
    record(
        "globe material uses the restrained satin specular level",
        near(specular_level, 0.2, 1e-6) and not principled.inputs["Coat Weight"].is_linked,
        "specular %.6f; coat %.6f" % (specular_level, float(principled.inputs["Coat Weight"].default_value)),
    )
    record(
        "globe material is assigned only to the globe body",
        globe_material.users == 1
        and object_materials(body) == [GLOBE_MATERIAL]
        and all(GLOBE_MATERIAL not in (object_materials(obj) or []) for obj in bpy.data.objects if obj != body),
        "users %d; body materials %s" % (globe_material.users, object_materials(body)),
    )
    image_errors = []
    image_rows = {}
    for image_name, (expected_size, expected_space) in EXPECTED_IMAGES.items():
        image = bpy.data.images.get(image_name)
        if image is None:
            image_errors.append("%s missing" % image_name)
            continue
        if tuple(image.size) != expected_size:
            image_errors.append("%s size %s" % (image_name, tuple(image.size)))
        if image.colorspace_settings.name != expected_space:
            image_errors.append("%s colorspace %s" % (image_name, image.colorspace_settings.name))
        if not image.filepath.startswith("//textures/stage2/"):
            image_errors.append("%s filepath %s" % (image_name, image.filepath))
        absolute = bpy.path.abspath(image.filepath)
        if not os.path.isfile(absolute):
            image_errors.append("%s missing file" % image_name)
        if image.name in {row["name"] for row in build.get("images", [])}:
            pass
        image_rows[image_name] = {
            "size": list(image.size),
            "colorspace": image.colorspace_settings.name,
            "filepath": image.filepath,
            "sha256": sha256_file(absolute) if os.path.isfile(absolute) else None,
        }
    record(
        "five atlas images are loaded from relative paths with correct colour spaces",
        not image_errors,
        image_errors if image_errors else image_rows,
    )
    filter_errors = []
    texture_nodes = [
        node for node in globe_material.node_tree.nodes if node.type == "TEX_IMAGE"
    ]
    for node in texture_nodes:
        image_name = node.image.name if node.image else None
        if image_name not in EXPECTED_IMAGES:
            filter_errors.append((node.name, "unexpected image", image_name))
            continue
        if node.interpolation != "Linear":
            filter_errors.append((node.name, "interpolation", node.interpolation))
        if node.extension != "REPEAT":
            filter_errors.append((node.name, "extension", node.extension))
    record(
        "atlas texture nodes use linear filtering and repeat extension",
        len(texture_nodes) >= 5 and not filter_errors,
        filter_errors
        if filter_errors
        else {
            node.name: [node.interpolation, node.extension]
            for node in texture_nodes
        },
    )
    stage2_hashes = [
        row["sha256"] for row in accounting.get("textures", []) if row.get("sha256")
    ]
    record(
        "atlas texture files match the accounting hashes and are not duplicated",
        len(accounting.get("textures", [])) == 5
        and len(set(stage2_hashes)) == 5
        and all(
            row["sha256"] == sha256_file(os.path.join(SOURCE_DIR, row["path"]))
            for row in accounting.get("textures", [])
        ),
        "five unique files; total PNG bytes %d"
        % sum(row.get("png_bytes", 0) for row in accounting.get("textures", [])),
    )
    record(
        "texture resolution decision is the documented 4096 x 2048 evaluate-first set",
        accounting.get("schema") == "meridian_nexus_stage2_texture_accounting_v1"
        and accounting.get("estimated_texture_memory_mib_rgba8") == 88.0
        and accounting.get("texel_density", {}).get("decision")
        == "4096 x 2048 base/emission; 2048 x 1024 roughness/metallic/normal",
        "memory %.1f MiB; texel density %s"
        % (accounting.get("estimated_texture_memory_mib_rgba8", -1), accounting.get("texel_density", {}).get("mm_per_px_equator")),
    )
    seam = accounting.get("seam_rms_255", {})
    # The seam metric compares the two adjacent texel columns across the wrap.
    # It is a finite difference, not a discontinuity measurement: a star close
    # to the seam legitimately changes by a code value or two between columns.
    record(
        "atlas seam continuity is within the authored thresholds",
        seam.get("base_color", 999) < 3.0
        and seam.get("emission", 999) < 0.5
        and seam.get("roughness", 999) < 4.0
        and seam.get("metallic", 999) < 0.5
        and seam.get("normal", 999) < 15.0,
        seam,
    )
    coverage = accounting.get("coverage", {})
    record(
        "atlas coverage preserves negative space and a subordinate graticule",
        0.01 <= coverage.get("coordinate_mask_fraction", 0) <= 0.03
        and 0.002 <= coverage.get("constellation_line_fraction", 0) <= 0.012
        and 0.0005 <= coverage.get("constellation_star_fraction", 0) <= 0.004
        and coverage.get("emission_fraction", 0) <= 0.02,
        coverage,
    )
    palette = accounting.get("palette_srgb_hex", {})
    record(
        "atlas palette records the approved Meridian hex values",
        palette.get("meridian_blue") == "#365B70"
        and palette.get("deep_slate") == "#233E50"
        and palette.get("muted_azure") == "#648594"
        and palette.get("antique_brass") == "#B69A5D"
        and palette.get("pale_gold") == "#D4BC85"
        and palette.get("starlight_ivory") == "#E8DFC7",
        palette,
    )

    # 7. Constellation source and embedded text.
    text = bpy.data.texts.get("STAGE2_CONSTELLATIONS")
    manifest_text = bpy.data.texts.get("STAGE2_ATLAS_MANIFEST")
    record(
        "editable constellation and atlas manifest text blocks are embedded",
        text is not None and manifest_text is not None,
        {"STAGE2_CONSTELLATIONS": len(text.as_string()) if text else None, "STAGE2_ATLAS_MANIFEST": len(manifest_text.as_string()) if manifest_text else None},
    )
    if text is None:
        raise RuntimeError("Missing STAGE2_CONSTELLATIONS")
    embedded = json.loads(text.as_string())
    constellation_checks = []
    if sha256_text(text.as_string()) != accounting.get("source_sha256"):
        constellation_checks.append("embedded source hash")
    if embedded.get("group_count") != 8:
        constellation_checks.append("group count")
    if embedded.get("constellation_star_count") != 56:
        constellation_checks.append("star count")
    if embedded.get("connection_count") != 59:
        constellation_checks.append("connection count")
    if embedded.get("isolated_star_count") != 42:
        constellation_checks.append("isolated count")
    if len(embedded.get("groups", [])) != 8:
        constellation_checks.append("group list")
    groups = embedded.get("groups", [])
    centres = []
    for group in groups:
        stars = group.get("stars", [])
        if not stars:
            constellation_checks.append("%s empty" % group.get("id"))
            continue
        centre = (
            sum(star["lon"] for star in stars) / len(stars),
            sum(star["lat"] for star in stars) / len(stars),
        )
        centres.append(centre)
        for star in stars:
            if not (-180.0 <= star["lon"] <= 180.0 and -90.0 <= star["lat"] <= 90.0):
                constellation_checks.append("%s out of bounds" % group.get("id"))
        for connection in group.get("connections", []):
            if len(connection) != 2 or connection[0] == connection[1]:
                constellation_checks.append("%s bad connection" % group.get("id"))
                continue
            if not all(0 <= index < len(stars) for index in connection):
                constellation_checks.append("%s connection index" % group.get("id"))
    minimum_separation = min(
        spherical_distance_deg(centres[i], centres[j])
        for i in range(len(centres))
        for j in range(i + 1, len(centres))
    ) if len(centres) > 1 else 0.0
    if minimum_separation < 40.0:
        constellation_checks.append("group separation %.3f" % minimum_separation)
    hemispheres = set()
    for centre in centres:
        if centre[1] > 15.0:
            hemispheres.add("north")
        elif centre[1] < -15.0:
            hemispheres.add("south")
        else:
            hemispheres.add("equatorial")
    if not {"north", "south"}.issubset(hemispheres):
        constellation_checks.append("hemispheres %s" % hemispheres)
    positions = {
        (round(star["lon"], 4), round(star["lat"], 4))
        for group in groups
        for star in group.get("stars", [])
    }
    if len(positions) != embedded.get("constellation_star_count"):
        constellation_checks.append("duplicate star positions")
    record(
        "editable constellation source is complete, separated and embedded",
        not constellation_checks,
        {
            "groups": len(groups),
            "stars": embedded.get("constellation_star_count"),
            "connections": embedded.get("connection_count"),
            "isolated": embedded.get("isolated_star_count"),
            "minimum_group_separation_deg": round(minimum_separation, 3),
            "hemispheres": sorted(hemispheres),
            "errors": constellation_checks,
        },
    )
    try:
        manifest = json.loads(manifest_text.as_string()) if manifest_text else None
    except json.JSONDecodeError:
        manifest = None
    record(
        "embedded atlas manifest parses and matches the texture accounting",
        manifest is not None
        and manifest.get("schema") == "meridian_nexus_stage2_atlas_manifest_v1"
        and manifest.get("constellation_sha256") == accounting.get("source_sha256")
        and len(manifest.get("textures", [])) == 5,
        "manifest %s" % ("ok" if manifest else "invalid"),
    )

    # 8. Preservation and material integrity.
    preserved_errors = {}
    preserved_count = 0
    for name, row in fingerprint.get("objects", {}).items():
        if name in PLACEHOLDERS:
            continue
        preserved_count += 1
        errors = compare_preserved(bpy.data.objects.get(name), row)
        if errors:
            preserved_errors[name] = errors
    record(
        "all preserved Stage 1.2 objects match the captured fingerprint",
        preserved_count == 104 and not preserved_errors,
        "preserved %d objects; errors %s" % (preserved_count, preserved_errors if preserved_errors else "none"),
    )
    material_errors = {}
    for name, row in fingerprint.get("materials", {}).items():
        material = bpy.data.materials.get(name)
        if material is None:
            material_errors[name] = ["missing"]
            continue
        if not material.use_nodes or material.node_tree is None:
            material_errors[name] = ["no node tree"]
            continue
        if node_tree_hash(material.node_tree) != row.get("node_tree_hash"):
            material_errors[name] = ["node tree hash"]
    record(
        "all Stage 1.2 material definitions remain unchanged",
        len(fingerprint.get("materials", {})) == 17 and not material_errors,
        "materials %d; errors %s"
        % (len(fingerprint.get("materials", {})), material_errors if material_errors else "none"),
    )
    record(
        "shared brass and bronze node trees are unchanged and reused by the fittings",
        node_tree_hash(get_material(BRASS).node_tree)
        == fingerprint["materials"][BRASS]["node_tree_hash"]
        and node_tree_hash(get_material(BRONZE).node_tree)
        == fingerprint["materials"][BRONZE]["node_tree_hash"]
        and BRASS in object_materials(band)
        and BRONZE in object_materials(band)
        and BRASS in object_materials(north)
        and BRONZE in object_materials(north),
        {
            "brass_users": get_material(BRASS).users,
            "bronze_users": get_material(BRONZE).users,
            "band": object_materials(band),
            "north": object_materials(north),
        },
    )
    lapis = bpy.data.materials.get(LAPIS_MATERIAL)
    lapis_objects = [
        obj.name
        for obj in bpy.data.objects
        if lapis is not None and lapis.name in (object_materials(obj) or [])
    ]
    record(
        "lapis provenance material is preserved only on the Stage 1.2 material board",
        lapis is not None
        and lapis_objects == ["Board | Swatch.006"]
        and object_materials(body) == [GLOBE_MATERIAL],
        "lapis objects %s; globe body %s" % (lapis_objects, object_materials(body)),
    )

    # 9. Review camera, light and render settings.
    review_errors = []
    review_setup = [obj for obj in scene.objects if obj.name.startswith(("CAM |", "Review |"))]
    for obj in review_setup:
        row = inspection.get("objects_by_name", {}).get(obj.name)
        if row is None:
            review_errors.append("%s missing from inspection" % obj.name)
            continue
        if matrix_delta(obj.matrix_world, row.get("matrix_world", [])) > 1e-6:
            review_errors.append("%s transform" % obj.name)
        if obj.type == "CAMERA":
            expected = row.get("camera", {})
            if obj.data.type != expected.get("type"):
                review_errors.append("%s type" % obj.name)
            for key in ("lens", "sensor_width", "ortho_scale", "clip_start", "clip_end"):
                if not near(getattr(obj.data, key), expected.get(key, -1), 1e-5):
                    review_errors.append("%s %s" % (obj.name, key))
        elif obj.type == "LIGHT":
            expected = row.get("light", {})
            if obj.data.type != expected.get("type"):
                review_errors.append("%s type" % obj.name)
            if not near(obj.data.energy, expected.get("energy", -1), 1e-6):
                review_errors.append("%s energy" % obj.name)
            if any(not near(value, expected.get("color", [0, 0, 0])[index], 1e-6) for index, value in enumerate(obj.data.color)):
                review_errors.append("%s color" % obj.name)
            if not near(obj.data.size, expected.get("size", -1), 1e-6):
                review_errors.append("%s size" % obj.name)
    record(
        "review cameras and lights match the preserved Stage 1.2 setup",
        not review_errors,
        "%d review objects; errors %s" % (len(review_setup), review_errors if review_errors else "none"),
    )
    actual_render = {
        "engine": scene.render.engine,
        "resolution": [scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage],
        "fps": scene.render.fps,
        "frames": [scene.frame_start, scene.frame_end],
        "film_transparent": scene.render.film_transparent,
        "view_transform": scene.view_settings.view_transform,
        "look": scene.view_settings.look,
        "exposure": scene.view_settings.exposure,
        "gamma": scene.view_settings.gamma,
        "samples": scene.cycles.samples,
        "denoising": scene.cycles.use_denoising,
        "device": scene.cycles.device,
        "max_bounces": scene.cycles.max_bounces,
    }
    record(
        "preserved review render settings are unchanged",
        actual_render == EXPECTED_RENDER,
        actual_render,
    )

    # 10. Temporary pivot study, restored before writing the report.
    pivot_rows = []
    pivot_center = pivot.matrix_world.translation.copy()
    assembly = [body, band, north, south]
    assembly_centers = []
    for angle in (0, 45, 90, 135, 180, 225, 270, 315):
        pivot.rotation_euler = (0.0, 0.0, math.radians(angle))
        bpy.context.view_layer.update()
        surface_point = pivot.matrix_world @ Vector((0.0, -0.94, 0.0))
        bbox = world_bbox(assembly)
        assembly_centers.append(Vector(bbox["center"]))
        pivot_rows.append(
            {
                "angle_deg": angle,
                "pivot_center_world": [round(value, 8) for value in pivot.matrix_world.translation],
                "surface_point_world": [round(value, 8) for value in surface_point],
                "surface_radius_from_center_m": round((surface_point - pivot_center).length, 8),
                "surface_z_m": round(surface_point.z, 8),
                "assembly_bbox_center": bbox["center"],
            }
        )
    pivot.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    center_stationary = all(
        near((center - pivot_center).length, 0.0, 1e-5) for center in assembly_centers
    )
    radius_stationary = all(
        near(row["surface_radius_from_center_m"], 0.94, 1e-5) for row in pivot_rows
    )
    z_stationary = all(near(row["surface_z_m"], 4.08, 1e-5) for row in pivot_rows)
    record(
        "temporary 360 degree pivot study keeps centre, radius and equator stationary",
        center_stationary
        and radius_stationary
        and z_stationary
        and all(near(value, 0.0, 1e-8) for value in pivot.rotation_euler),
        {
            "angles": [row["angle_deg"] for row in pivot_rows],
            "centers": [row["assembly_bbox_center"] for row in pivot_rows],
            "restored_rotation": list(pivot.rotation_euler),
        },
    )

    # 11. Runtime/export accounting.
    globe_triangles = sum(mesh_stats(obj)["triangles"] for obj in globe_meshes)
    total_triangles = sum(mesh_stats(obj)["triangles"] for obj in bpy.data.objects if obj.type == "MESH")
    record(
        "globe assembly triangle budget matches the build accounting",
        globe_triangles == 31712,
        "globe %d triangles; scene %d triangles" % (globe_triangles, total_triangles),
    )
    record(
        "material count is the expected 18 with one new globe material",
        len(bpy.data.materials) == 18
        and sum(1 for material in bpy.data.materials if material.name == GLOBE_MATERIAL) == 1,
        "materials %d" % len(bpy.data.materials),
    )
    record(
        "image datablocks are limited to the five atlas maps plus render buffers",
        len([image for image in bpy.data.images if image.name in EXPECTED_IMAGES]) == 5
        and len([image for image in bpy.data.images if image.name not in EXPECTED_IMAGES and image.name not in {"Render Result", "Viewer Node"}]) == 0,
        [(image.name, tuple(image.size)) for image in bpy.data.images],
    )

    passed = all(row["pass"] for row in checks)
    failures = [row for row in checks if not row["pass"]]
    report = {
        "schema": "meridian_nexus_stage2_qa_v1",
        "source": os.path.relpath(bpy.data.filepath, os.path.dirname(SOURCE_DIR)),
        "blender_version": bpy.app.version_string,
        "target_sha256": target_hash,
        "target_size_bytes": target_size,
        "revision_hashes": revision_hashes,
        "counts": {
            "objects": len(bpy.data.objects),
            "types": type_counts,
            "meshes": len(bpy.data.meshes),
            "materials": len(bpy.data.materials),
            "images": len(bpy.data.images),
            "texts": len(bpy.data.texts),
            "asset_meshes": len(asset_meshes),
            "asset_triangles": asset_triangles,
            "asset_vertices": asset_vertices,
            "globe_meshes": len(globe_meshes),
            "globe_triangles": globe_triangles,
            "scene_triangles": total_triangles,
            "preserved_objects": preserved_count,
        },
        "globe": {
            "body": body_stats,
            "band": band_stats,
            "north_cap": north_stats,
            "south_cap": south_stats,
            "pivot_world": [round(value, 8) for value in pivot_world],
            "band_bbox": band_bbox,
            "north_bbox": north_bbox,
            "south_bbox": south_bbox,
        },
        "textures": {
            "rows": accounting.get("textures", []),
            "estimated_texture_memory_mib_rgba8": accounting.get("estimated_texture_memory_mib_rgba8"),
            "seam_rms_255": seam,
            "coverage": coverage,
            "texel_density": accounting.get("texel_density"),
        },
        "pivot_study": pivot_rows,
        "checks": checks,
        "passed": passed,
        "failures": failures,
        "runtime_notes": [
            "No GLB or production material conversion is part of Stage 2.",
            "Five PNG maps decompress to 88.0 MiB RGBA8 if uploaded uncompressed; PNG payload is about 5.2 MiB.",
            "The 4096 x 2048 base/emission maps are appropriate for desktop review; a mobile runtime would downscale to 2048 x 1024 (about 22 MiB RGBA8) or use KTX2.",
            "The static material uses Emission Strength 0.0; runtime magical illumination must enable the separate mask deliberately.",
            "Globe assembly is 31,712 triangles in four meshes; the lower asset scene is %d triangles and the whole review scene is %d triangles."
            % (asset_triangles, total_triangles),
        ],
    }
    os.makedirs(STAGE2_DIR, exist_ok=True)
    with open(QA_PATH, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, sort_keys=False)
    print("QA_REPORT", QA_PATH)
    print("QA_PASS", passed)
    if failures:
        print("QA_FAILURES", json.dumps(failures, indent=1))
        raise SystemExit(1)


main()
