"""Read-only QA for the Stage 2 celestial-atlas refinement candidates.

Run once per refinement .blend:

    blender --background \
        assets/source/architecture/meridian_nexus/meridian_nexus_stage2_refinement.blend \
        --python assets/source/architecture/meridian_nexus/check_stage2_refinement.py \
        --python-exit-code 1

The script never saves the .blend. It verifies that the approved Stage 2
geometry and lower assembly are preserved, that all three candidate materials
are complete and share one refined surface, that every candidate keeps static
emission at zero, and that the pivot, UVs, intersections and review lighting
are unchanged. One JSON report is written per target file.
"""

from __future__ import annotations

import bmesh
import bpy
import hashlib
import json
import math
import os

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SOURCE_DIR = os.path.dirname(bpy.data.filepath)
REVIEW = os.path.join(SOURCE_DIR, "review", "stage2_refinement")
QA_DIR = os.path.join(REVIEW, "qa")
SUMMARY_PATH = os.path.join(REVIEW, "refinement_texture_summary.json")
FINGERPRINT_PATH = os.path.join(SOURCE_DIR, "review", "stage2", "stage1_2_fingerprint.json")
INSPECTION_PATH = os.path.join(SOURCE_DIR, "review", "stage2", "stage1_2_inspection.json")
STAGE2_QA_PATH = os.path.join(SOURCE_DIR, "review", "stage2", "qa_meridian_nexus_stage2.json")
STAGE2_CONSTELLATIONS_PATH = os.path.join(SOURCE_DIR, "review", "stage2", "constellations.json")

STAGE2_SOURCE = "meridian_nexus_stage2.blend"
EXPECTED_STAGE2_SHA256 = "d61f12b5379e0b91aebec4a4933c6026c46125bd566f9f009edebdf29023a17d"
EXPECTED_STAGE1_2_SHA256 = "5ddc181126341e2ccca27f46f2773cc40a8be8f3b0c7a6c088bbf4da6df315bd"

REVIEW_SCENE = "Meridian Nexus | Review"
GLOBE_COLLECTION = "03a | Celestial globe (Stage 2)"
GLOBE_BODY = "Globe | Celestial atlas body"

CANDIDATES = [
    {
        "id": "candidate_01_smooth",
        "label": "Candidate 1 - Smooth Surface",
        "material": "MAT | Globe | Meridian Celestial Atlas | C1 Smooth",
        "blend": "meridian_nexus_stage2_refinement_c1_smooth.blend",
        "groups": 8,
        "stars": 56,
        "connections": 59,
        "isolated": 42,
        "annotations": 0,
        "front": None,
    },
    {
        "id": "candidate_02_balanced",
        "label": "Candidate 2 - Balanced Celestial Atlas",
        "material": "MAT | Globe | Meridian Celestial Atlas | C2 Balanced",
        "blend": "meridian_nexus_stage2_refinement_c2_balanced.blend",
        "groups": 9,
        "stars": 62,
        "connections": 57,
        "isolated": 48,
        "annotations": 7,
        "front": 5,
    },
    {
        "id": "candidate_03_rich",
        "label": "Candidate 3 - Rich Celestial Atlas",
        "material": "MAT | Globe | Meridian Celestial Atlas | C3 Rich",
        "blend": "meridian_nexus_stage2_refinement_c3_rich.blend",
        "groups": 13,
        "stars": 79,
        "connections": 70,
        "isolated": 60,
        "annotations": 11,
        "front": 5,
    },
]

MASTER_BLEND = "meridian_nexus_stage2_refinement.blend"
NODE_IMAGES = {
    "Atlas Base colour": ("globe_basecolor.png", (4096, 2048), "sRGB"),
    "Atlas Roughness": ("globe_roughness.png", (2048, 1024), "Non-Color"),
    "Atlas Metallic": ("globe_metallic.png", (2048, 1024), "Non-Color"),
    "Atlas Normal": ("globe_normal.png", (2048, 1024), "Non-Color"),
    "Atlas Emission mask": ("globe_emission_mask.png", (4096, 2048), "sRGB"),
}
EXPECTED_PALETTE = {
    "deep_meridian": "#122737",
    "meridian_blue": "#224056",
    "muted_azure": "#446478",
    "antique_brass": "#B69A5D",
    "pale_gold": "#D6BE88",
    "starlight_ivory": "#E9E1CC",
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


def load_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def get_object(name):
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise RuntimeError("Missing object: %s" % name)
    return obj


def get_collection(name):
    collection = bpy.data.collections.get(name)
    if collection is None:
        raise RuntimeError("Missing collection: %s" % name)
    return collection


def mesh_sha(mesh_object):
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


def mesh_stats(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    return {
        "vertices": len(mesh.vertices),
        "edges": len(mesh.edges),
        "polygons": len(mesh.polygons),
        "triangles": len(mesh.loop_triangles),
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
        if current["triangles"] != row["tris"]:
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


def group_centre(group):
    x = y = z = 0.0
    for star in group["stars"]:
        lon = math.radians(star["lon"])
        lat = math.radians(star["lat"])
        x += math.cos(lat) * math.sin(lon)
        y += -math.cos(lat) * math.cos(lon)
        z += math.sin(lat)
    length = math.sqrt(x * x + y * y + z * z)
    if length < 1e-9:
        star = group["stars"][0]
        return (star["lon"], star["lat"])
    return (
        math.degrees(math.atan2(x / length, -y / length)),
        math.degrees(math.asin(max(-1.0, min(1.0, z / length)))),
    )


def target_candidate_id(filepath):
    name = os.path.basename(filepath)
    if name == MASTER_BLEND:
        return "candidate_01_smooth"
    for spec in CANDIDATES:
        if name == spec["blend"]:
            return spec["id"]
    return None


def main():
    scene = bpy.data.scenes.get(REVIEW_SCENE)
    if scene is None:
        raise RuntimeError("Missing review scene")
    if bpy.context.window_manager.windows:
        bpy.context.window_manager.windows[0].scene = scene
    bpy.context.view_layer.update()

    target_path = bpy.data.filepath
    target_name = os.path.basename(target_path)
    assigned_id = target_candidate_id(target_path)
    if assigned_id is None:
        raise RuntimeError("Run against a refinement master or candidate .blend")
    spec_by_id = {spec["id"]: spec for spec in CANDIDATES}

    summary = load_json(SUMMARY_PATH)
    fingerprint = load_json(FINGERPRINT_PATH)
    inspection = load_json(INSPECTION_PATH)
    stage2_qa = load_json(STAGE2_QA_PATH)
    stage2_constellations = load_json(STAGE2_CONSTELLATIONS_PATH)
    accounting_by_id = {
        row["candidate_id"]: row for row in summary.get("candidates", [])
    }

    # 1. Identity and approved-source preservation.
    record(
        "QA runs against a refinement master or candidate file",
        assigned_id is not None,
        {"file": target_name, "expected_body_candidate": assigned_id},
    )
    stage2_path = os.path.join(SOURCE_DIR, STAGE2_SOURCE)
    stage2_hash = sha256_file(stage2_path) if os.path.isfile(stage2_path) else "<missing>"
    stage1_2_path = os.path.join(SOURCE_DIR, "meridian_nexus_stage1_2.blend")
    stage1_2_hash = sha256_file(stage1_2_path) if os.path.isfile(stage1_2_path) else "<missing>"
    record(
        "approved Stage 2 source is byte-for-byte unchanged",
        stage2_hash == EXPECTED_STAGE2_SHA256,
        stage2_hash,
    )
    record(
        "approved Stage 1.2 source is byte-for-byte unchanged",
        stage1_2_hash == EXPECTED_STAGE1_2_SHA256,
        stage1_2_hash,
    )
    record(
        "Stage 2 QA baseline records the same approved source hash",
        stage2_qa.get("target_sha256") == EXPECTED_STAGE2_SHA256
        and bool(stage2_qa.get("passed")),
        "Stage 2 checks %d; passed=%s"
        % (len(stage2_qa.get("checks", [])), stage2_qa.get("passed")),
    )

    # 2. Scene, globe structure and lower assembly.
    type_counts = {}
    for obj in bpy.data.objects:
        type_counts[obj.type] = type_counts.get(obj.type, 0) + 1
    record(
        "review scene keeps the Stage 2 object inventory",
        len(bpy.data.objects) == 109
        and type_counts.get("MESH") == 79
        and type_counts.get("FONT") == 10
        and type_counts.get("CAMERA") == 8
        and type_counts.get("EMPTY") == 7
        and type_counts.get("LIGHT") == 5,
        "%d objects; types %s" % (len(bpy.data.objects), type_counts),
    )

    globe_collection = get_collection(GLOBE_COLLECTION)
    globe_objects = list(globe_collection.objects)
    globe_meshes = [obj for obj in globe_objects if obj.type == "MESH"]
    pivot = get_object("GlobePivot")
    body = get_object(GLOBE_BODY)
    band = get_object("Globe | Equatorial band")
    north = get_object("Globe | North polar fitting")
    south = get_object("Globe | South polar fitting")
    record(
        "globe keeps one pivot and four independent meshes",
        len(globe_objects) == 5
        and len(globe_meshes) == 4
        and {obj.name for obj in globe_objects if obj.type == "EMPTY"} == {"GlobePivot"}
        and len({obj.data.name for obj in globe_meshes}) == 4
        and all(obj.data.users == 1 for obj in globe_meshes),
        {
            "objects": sorted(obj.name for obj in globe_objects),
            "mesh_users": {obj.name: obj.data.users for obj in globe_meshes},
        },
    )

    asset_scene = bpy.data.scenes.get("Meridian Nexus | Asset")
    asset_objects = [obj for obj in asset_scene.objects if obj.type == "MESH"] if asset_scene else []
    asset_triangles = sum(mesh_stats(obj)["triangles"] for obj in asset_objects)
    asset_vertices = sum(len(obj.data.vertices) for obj in asset_objects)
    record(
        "asset scene keeps the approved 37-mesh lower assembly",
        asset_scene is not None
        and len(asset_scene.objects) == 39
        and len(asset_objects) == 37
        and asset_triangles == 59104
        and asset_vertices == 30368,
        {
            "objects": len(asset_scene.objects) if asset_scene else -1,
            "meshes": len(asset_objects),
            "triangles": asset_triangles,
            "vertices": asset_vertices,
        },
    )

    # 3. Geometry identity against the approved Stage 2 QA baseline.
    geometry_errors = {}
    for key, obj in (
        ("body", body),
        ("band", band),
        ("north_cap", north),
        ("south_cap", south),
    ):
        current = mesh_stats(obj)
        expected = stage2_qa["globe"][key]
        errors = []
        for field in ("vertices", "edges", "polygons", "triangles", "mesh_hash"):
            if current[field] != expected[field]:
                errors.append(field)
        if errors:
            geometry_errors[key] = errors
    record(
        "globe meshes and UVs match the approved Stage 2 geometry hashes",
        not geometry_errors,
        geometry_errors if geometry_errors else "all four mesh hashes match",
    )

    body_bbox = world_bbox([body])
    band_bbox = world_bbox([band])
    north_bbox = world_bbox([north])
    south_bbox = world_bbox([south])
    pivot_world = pivot.matrix_world.translation.copy()
    record(
        "globe body keeps the 1.880 m diameter at the 4.080 m centre",
        all(near(body_bbox["size"][axis], 1.88, 0.002) for axis in range(3))
        and all(
            near(body_bbox["center"][axis], (0.0, 0.0, 4.08)[axis], 0.002)
            for axis in range(3)
        ),
        "bbox %s; centre %s" % (body_bbox["size"], body_bbox["center"]),
    )
    maximum_radius_error = max(
        abs(vertex.co.length - 0.94) for vertex in body.data.vertices
    )
    record(
        "globe vertices still lie on the 0.940 m sphere",
        maximum_radius_error <= 1e-5,
        "maximum radius error %.9f m" % maximum_radius_error,
    )
    record(
        "equatorial band and polar fitting envelopes are unchanged",
        near(band_bbox["size"][2], 0.050, 0.002)
        and near(band_bbox["center"][2], 4.08, 0.002)
        and near(max(band_bbox["size"][0], band_bbox["size"][1]), 1.920, 0.002)
        and all(
            near(north_bbox["size"][axis], (0.17, 0.17, 0.04)[axis], 0.002)
            for axis in range(3)
        )
        and all(
            near(south_bbox["size"][axis], (0.17, 0.17, 0.04)[axis], 0.002)
            for axis in range(3)
        )
        and near(north_bbox["center"][2], 5.02, 0.002)
        and near(south_bbox["center"][2], 3.14, 0.002),
        {
            "band": [band_bbox["size"], band_bbox["center"]],
            "north": [north_bbox["size"], north_bbox["center"]],
            "south": [south_bbox["size"], south_bbox["center"]],
        },
    )
    record(
        "GlobePivot remains at the sphere centre with a clean rest transform",
        near(pivot_world.x, 0.0, 1e-6)
        and near(pivot_world.y, 0.0, 1e-6)
        and near(pivot_world.z, 4.08, 1e-6)
        and pivot.rotation_mode == "XYZ"
        and all(near(value, 0.0, 1e-8) for value in pivot.rotation_euler)
        and all(near(value, 1.0, 1e-8) for value in pivot.scale)
        and pivot.parent is get_object("Armillary | origin"),
        {
            "world": [round(value, 8) for value in pivot_world],
            "rotation": list(pivot.rotation_euler),
            "parent": pivot.parent.name if pivot.parent else None,
        },
    )
    record(
        "globe, band and caps remain independent children of GlobePivot",
        all(obj.parent is pivot for obj in (body, band, north, south))
        and all(
            near(value, 1.0, 1e-8)
            for obj in (body, band, north, south)
            for value in obj.scale
        ),
        {
            obj.name: obj.parent.name if obj.parent else None
            for obj in (body, band, north, south)
        },
    )

    # 4. Topology, normals and UV continuity.
    topology_errors = {}
    for label, obj in (
        ("globe body", body),
        ("equatorial band", band),
        ("north polar fitting", north),
        ("south polar fitting", south),
    ):
        topology = edge_topology(obj)
        volume = signed_volume_world(obj)
        if (
            topology["boundary_edges"] != 0
            or topology["nonmanifold_edges"] != 0
            or topology["loose_edges"] != 0
            or topology["degenerate_faces"] != 0
            or volume <= 0.0
        ):
            topology_errors[label] = {"volume": volume, "topology": topology}
    record(
        "globe assembly remains watertight, outward-facing and non-degenerate",
        not topology_errors,
        topology_errors if topology_errors else "four closed outward meshes",
    )

    uv_layer = body.data.uv_layers.get("UVMap")
    u_values = [data.uv.x for data in uv_layer.data] if uv_layer else []
    v_values = [data.uv.y for data in uv_layer.data] if uv_layer else []
    large_u_faces = []
    seam_vertices = []
    if uv_layer is not None:
        for polygon in body.data.polygons:
            face_u = [
                uv_layer.data[loop_index].uv.x for loop_index in polygon.loop_indices
            ]
            if max(face_u) - min(face_u) > 0.5 + 1e-6:
                large_u_faces.append(polygon.index)
            for corner, loop_index in enumerate(polygon.loop_indices):
                uv = uv_layer.data[loop_index].uv
                if uv.x < 1e-6 or uv.x > 1.0 - 1e-6:
                    seam_vertices.append(body.data.vertices[polygon.vertices[corner]].co.copy())
    seam_at_positive_y = (
        len(seam_vertices) > 0
        and all(vertex.y >= -1e-6 and abs(vertex.x) < 1e-5 for vertex in seam_vertices)
    )
    record(
        "globe UVs keep full 0..1 coverage, no half-atlas faces and a +Y seam",
        uv_layer is not None
        and min(u_values) <= 1e-6
        and max(u_values) >= 1.0 - 1e-6
        and min(v_values) <= 1e-6
        and max(v_values) >= 1.0 - 1e-6
        and not large_u_faces
        and seam_at_positive_y,
        {
            "u": [round(min(u_values), 8), round(max(u_values), 8)] if u_values else None,
            "v": [round(min(v_values), 8), round(max(v_values), 8)] if v_values else None,
            "large_u_faces": large_u_faces,
            "seam_loops": len(seam_vertices),
        },
    )

    # 5. Candidate materials and texture sets.
    candidate_materials = {
        material.get("refinement_candidate_id"): material
        for material in bpy.data.materials
        if material.get("refinement_candidate_id")
    }
    record(
        "all three candidate materials are present with stable ids and fake users",
        set(candidate_materials) == set(spec_by_id)
        and all(
            material.use_fake_user
            and material.get("refinement_candidate_label") == spec_by_id[key]["label"]
            for key, material in candidate_materials.items()
        ),
        {
            key: {
                "name": material.name,
                "fake_user": material.use_fake_user,
                "label": material.get("refinement_candidate_label"),
            }
            for key, material in sorted(candidate_materials.items())
        },
    )
    assigned_material = body.material_slots[0].material if body.material_slots else None
    assigned_candidate = (
        assigned_material.get("refinement_candidate_id") if assigned_material else None
    )
    record(
        "the body is assigned to the candidate declared by this file name",
        assigned_candidate == assigned_id
        and assigned_material is not None
        and assigned_material.name == spec_by_id[assigned_id]["material"],
        {
            "expected": assigned_id,
            "assigned": assigned_candidate,
            "material": assigned_material.name if assigned_material else None,
        },
    )

    material_errors = {}
    image_rows = {}
    for candidate_id, spec in spec_by_id.items():
        material = candidate_materials.get(candidate_id)
        if material is None:
            material_errors[candidate_id] = ["missing material"]
            continue
        principled = next(
            (
                node
                for node in material.node_tree.nodes
                if node.type == "BSDF_PRINCIPLED"
            ),
            None,
        )
        errors = []
        if principled is None:
            material_errors[candidate_id] = ["missing principled node"]
            continue
        emission_strength = float(principled.inputs["Emission Strength"].default_value)
        specular_level = float(principled.inputs["Specular IOR Level"].default_value)
        coat_weight = float(principled.inputs["Coat Weight"].default_value)
        if abs(emission_strength) > 1e-8:
            errors.append("emission %.9f" % emission_strength)
        if not near(specular_level, 0.13, 1e-8):
            errors.append("specular %.6f" % specular_level)
        if abs(coat_weight) > 1e-8:
            errors.append("coat %.6f" % coat_weight)
        for socket_name in ("Base Color", "Roughness", "Metallic", "Normal", "Emission Color"):
            if not principled.inputs[socket_name].is_linked:
                errors.append("%s not linked" % socket_name)

        texture_nodes = [
            node for node in material.node_tree.nodes if node.type == "TEX_IMAGE"
        ]
        nodes_by_name = {node.name: node for node in texture_nodes}
        if set(nodes_by_name) != set(NODE_IMAGES):
            errors.append("texture node set %s" % sorted(nodes_by_name))
        candidate_images = {}
        for node_name, (filename, expected_size, expected_space) in NODE_IMAGES.items():
            node = nodes_by_name.get(node_name)
            if node is None:
                continue
            image = node.image
            if image is None:
                errors.append("%s no image" % node_name)
                continue
            expected_path = "//textures/stage2_refinement/%s/%s" % (
                candidate_id,
                filename,
            )
            if image.filepath != expected_path:
                errors.append("%s path %s" % (node_name, image.filepath))
            if tuple(image.size) != expected_size:
                errors.append("%s size %s" % (node_name, tuple(image.size)))
            if image.colorspace_settings.name != expected_space:
                errors.append(
                    "%s colorspace %s" % (node_name, image.colorspace_settings.name)
                )
            if node.interpolation != "Linear" or node.extension != "REPEAT":
                errors.append(
                    "%s sampling %s/%s"
                    % (node_name, node.interpolation, node.extension)
                )
            absolute = bpy.path.abspath(image.filepath)
            if not os.path.isfile(absolute):
                errors.append("%s missing file" % node_name)
                continue
            candidate_images[node_name] = {
                "image": image.name,
                "filepath": image.filepath,
                "size": list(image.size),
                "colorspace": image.colorspace_settings.name,
                "sha256": sha256_file(absolute),
            }
        if len(candidate_images) == 5:
            image_rows[candidate_id] = candidate_images
        if len({row["image"] for row in candidate_images.values()}) != len(candidate_images):
            errors.append("shared image datablock inside candidate")
        if errors:
            material_errors[candidate_id] = errors
    record(
        "each candidate material has a complete five-map texture set",
        not material_errors,
        material_errors if material_errors else {
            candidate_id: sorted(rows)
            for candidate_id, rows in image_rows.items()
        },
    )
    record(
        "static Emission Strength stays at 0.0 on every candidate",
        all(
            abs(
                float(
                    next(
                        node
                        for node in material.node_tree.nodes
                        if node.type == "BSDF_PRINCIPLED"
                    ).inputs["Emission Strength"].default_value
                )
            )
            <= 1e-8
            for material in candidate_materials.values()
        )
        and all(
            material.get("emission_static_strength") == 0.0
            for material in candidate_materials.values()
        ),
        {
            candidate_id: float(
                next(
                    node
                    for node in material.node_tree.nodes
                    if node.type == "BSDF_PRINCIPLED"
                ).inputs["Emission Strength"].default_value
            )
            for candidate_id, material in sorted(candidate_materials.items())
        },
    )
    record(
        "the refined material is assigned only to the globe body",
        assigned_material is not None
        and assigned_material.name in {material.name for material in candidate_materials.values()}
        and object_materials(body) == [assigned_material.name]
        and all(
            assigned_material.name not in (object_materials(obj) or [])
            for obj in bpy.data.objects
            if obj != body
        ),
        {
            "body": object_materials(body),
            "users": assigned_material.users if assigned_material else None,
        },
    )

    # 6. Texture accounting, seam, coverage and palette.
    accounting_errors = {}
    for candidate_id, spec in spec_by_id.items():
        row = accounting_by_id.get(candidate_id)
        if row is None:
            accounting_errors[candidate_id] = ["missing summary row"]
            continue
        errors = []
        source_path = os.path.join(SOURCE_DIR, row["source"])
        if not os.path.isfile(source_path):
            errors.append("missing constellation source")
        elif sha256_file(source_path) != row.get("source_sha256"):
            errors.append("constellation source hash")
        for texture in row.get("textures", []):
            texture_path = os.path.join(SOURCE_DIR, texture["path"])
            if not os.path.isfile(texture_path):
                errors.append("missing %s" % texture["path"])
            elif sha256_file(texture_path) != texture.get("sha256"):
                errors.append("hash %s" % texture["path"])
        if len(row.get("textures", [])) != 5:
            errors.append("texture rows %d" % len(row.get("textures", [])))
        if row.get("palette_srgb_hex") != EXPECTED_PALETTE:
            errors.append("palette")
        surface = row.get("surface", {})
        mean = surface.get("base_color_mean_srgb", [255, 255, 255])
        if not (mean[0] < mean[1] < mean[2] and mean[0] <= 40 and mean[1] <= 75 and mean[2] <= 95):
            errors.append("base mean %s" % mean)
        if not (0.52 <= surface.get("body_roughness_mean", 0) <= 0.55):
            errors.append("roughness mean %s" % surface.get("body_roughness_mean"))
        if not (
            0.520 <= surface.get("body_roughness_min", 0)
            and surface.get("body_roughness_max", 1) <= 0.568
        ):
            errors.append("roughness range")
        if errors:
            accounting_errors[candidate_id] = errors
    record(
        "texture accounting matches the authored files, palette and satin ranges",
        not accounting_errors,
        accounting_errors if accounting_errors else {
            candidate_id: {
                "base_mean": row["surface"]["base_color_mean_srgb"],
                "roughness": [
                    row["surface"]["body_roughness_min"],
                    row["surface"]["body_roughness_mean"],
                    row["surface"]["body_roughness_max"],
                ],
                "png_bytes": sum(texture.get("png_bytes", 0) for texture in row["textures"]),
            }
            for candidate_id, row in sorted(accounting_by_id.items())
        },
    )
    seam_errors = {}
    for candidate_id, row in accounting_by_id.items():
        seam = row.get("seam_rms_255", {})
        if not (
            seam.get("base_color", 999) < 3.0
            and seam.get("emission", 999) < 0.5
            and seam.get("roughness", 999) < 4.0
            and seam.get("metallic", 999) < 0.5
            and seam.get("normal", 999) < 15.0
        ):
            seam_errors[candidate_id] = seam
    record(
        "all candidate atlas seams stay within the authored thresholds",
        not seam_errors,
        seam_errors if seam_errors else {
            candidate_id: row.get("seam_rms_255")
            for candidate_id, row in sorted(accounting_by_id.items())
        },
    )
    coverage_errors = {}
    for candidate_id, row in accounting_by_id.items():
        coverage = row.get("coverage", {})
        if not (
            0.01 <= coverage.get("coordinate_mask_fraction", 0) <= 0.03
            and 0.002 <= coverage.get("constellation_line_fraction", 0) <= 0.012
            and 0.0005 <= coverage.get("constellation_star_fraction", 0) <= 0.004
            and coverage.get("emission_fraction", 0) <= 0.02
        ):
            coverage_errors[candidate_id] = coverage
    record(
        "atlas coverage remains subordinate and leaves generous negative space",
        not coverage_errors,
        coverage_errors if coverage_errors else {
            candidate_id: row.get("coverage")
            for candidate_id, row in sorted(accounting_by_id.items())
        },
    )

    # 7. Constellation sources and C1 preservation.
    constellation_reports = {}
    constellation_errors = {}
    for candidate_id, spec in spec_by_id.items():
        row = accounting_by_id.get(candidate_id)
        if row is None:
            constellation_errors[candidate_id] = ["missing source"]
            continue
        data = load_json(os.path.join(SOURCE_DIR, row["source"]))
        errors = []
        if data.get("group_count") != spec["groups"]:
            errors.append("groups %s" % data.get("group_count"))
        if data.get("constellation_star_count") != spec["stars"]:
            errors.append("stars %s" % data.get("constellation_star_count"))
        if data.get("connection_count") != spec["connections"]:
            errors.append("connections %s" % data.get("connection_count"))
        if data.get("isolated_star_count") != spec["isolated"]:
            errors.append("isolated %s" % data.get("isolated_star_count"))
        if len(data.get("groups", [])) != spec["groups"]:
            errors.append("group list")
        if len(data.get("isolated_stars", [])) != spec["isolated"]:
            errors.append("isolated list")
        if len(data.get("annotations", [])) != spec["annotations"]:
            errors.append("annotations %s" % len(data.get("annotations", [])))
        if spec["front"] is not None and data.get("front_group_count") != spec["front"]:
            errors.append("front count %s" % data.get("front_group_count"))
        annotation_types = {item.get("type") for item in data.get("annotations", [])}
        if not annotation_types.issubset({"halo", "dotted_arc", "graduated_arc"}):
            errors.append("annotation types %s" % sorted(annotation_types))
        groups = data.get("groups", [])
        positions = set()
        for group in groups:
            stars = group.get("stars", [])
            for star in stars:
                positions.add((round(star["lon"], 4), round(star["lat"], 4)))
            for connection in group.get("connections", []):
                if (
                    len(connection) != 2
                    or connection[0] == connection[1]
                    or not all(0 <= index < len(stars) for index in connection)
                ):
                    errors.append("%s bad connection" % group.get("id"))
        if len(positions) != spec["stars"]:
            errors.append("duplicate star positions")
        centres = [group_centre(group) for group in groups]
        minimum_separation = (
            min(
                spherical_distance_deg(centres[i], centres[j])
                for i in range(len(centres))
                for j in range(i + 1, len(centres))
            )
            if len(centres) > 1
            else 0.0
        )
        if minimum_separation < 25.0:
            errors.append("separation %.3f" % minimum_separation)
        front = [
            centre
            for centre in centres
            if spherical_distance_deg(centre, (0.0, 0.0)) <= 70.0
        ]
        if spec["front"] is not None and len(front) != spec["front"]:
            errors.append("computed front count %d" % len(front))
        if candidate_id == "candidate_01_smooth":
            if data.get("groups") != stage2_constellations.get("groups"):
                errors.append("C1 groups differ from approved Stage 2")
            if data.get("isolated_stars") != stage2_constellations.get("isolated_stars"):
                errors.append("C1 isolated stars differ from approved Stage 2")
        constellation_reports[candidate_id] = {
            "groups": len(groups),
            "stars": data.get("constellation_star_count"),
            "connections": data.get("connection_count"),
            "isolated": data.get("isolated_star_count"),
            "annotations": len(data.get("annotations", [])),
            "front_groups": len(front),
            "minimum_group_separation_deg": round(minimum_separation, 3),
            "legacy_artwork": data.get("legacy_artwork"),
        }
        if errors:
            constellation_errors[candidate_id] = errors
    record(
        "candidate atlas sources meet the composition limits and C1 preserves Stage 2",
        not constellation_errors,
        constellation_errors if constellation_errors else constellation_reports,
    )

    # 8. Intersections and pivot function.
    spindle = get_object("Armillary | Spindle")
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
        "band and caps still avoid the preserved armillary mechanism",
        not unintended,
        unintended if unintended else "no overlaps",
    )
    intentional = []
    for stationary_obj in stationary:
        count = bvh_overlap(body, stationary_obj)
        if count:
            intentional.append((stationary_obj.name, count))
    record(
        "globe body intersects only the historic spindle by design",
        len(intentional) == 1 and intentional[0][0] == "Armillary | Spindle",
        intentional,
    )
    cap_intersections = []
    for cap_name, cap in (("north", north), ("south", south)):
        count = bvh_overlap(body, cap)
        if count:
            cap_intersections.append((cap_name, count))
    record(
        "polar fitting-to-globe contact remains intentional pole cover",
        len(cap_intersections) == 2,
        cap_intersections,
    )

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
                "surface_radius_from_center_m": round(
                    (surface_point - pivot_center).length, 8
                ),
                "surface_z_m": round(surface_point.z, 8),
                "assembly_bbox_center": bbox["center"],
            }
        )
    pivot.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    record(
        "temporary 360 degree pivot study keeps centre, radius and equator stationary",
        all(
            near((center - pivot_center).length, 0.0, 1e-5)
            for center in assembly_centers
        )
        and all(
            near(row["surface_radius_from_center_m"], 0.94, 1e-5)
            and near(row["surface_z_m"], 4.08, 1e-5)
            for row in pivot_rows
        )
        and all(near(value, 0.0, 1e-8) for value in pivot.rotation_euler),
        {
            "angles": [row["angle_deg"] for row in pivot_rows],
            "restored_rotation": list(pivot.rotation_euler),
        },
    )

    # 9. Preserved Stage 1.2 objects, materials, review setup and render settings.
    preserved_errors = {}
    preserved_count = 0
    placeholders = {
        "Armillary | Celestial globe (temporary)",
        "Armillary | Globe equator",
        "Armillary | Pole cap",
        "Armillary | Pole cap.001",
    }
    for name, row in fingerprint.get("objects", {}).items():
        if name in placeholders:
            continue
        preserved_count += 1
        errors = compare_preserved(bpy.data.objects.get(name), row)
        if errors:
            preserved_errors[name] = errors
    record(
        "all preserved Stage 1.2 objects match the captured fingerprint",
        preserved_count == 104 and not preserved_errors,
        "preserved %d; errors %s"
        % (preserved_count, preserved_errors if preserved_errors else "none"),
    )
    material_errors = {}
    for name, row in fingerprint.get("materials", {}).items():
        material = bpy.data.materials.get(name)
        if material is None:
            material_errors[name] = ["missing"]
            continue
        digest = hashlib.sha256()
        nodes = sorted((n.name, n.type, n.label) for n in material.node_tree.nodes)
        digest.update(json.dumps(nodes, separators=(",", ":")).encode())
        links = sorted(
            (
                link.from_node.name,
                link.from_socket.name,
                link.to_node.name,
                link.to_socket.name,
            )
            for link in material.node_tree.links
        )
        digest.update(json.dumps(links, separators=(",", ":")).encode())
        if digest.hexdigest() != row.get("node_tree_hash"):
            material_errors[name] = ["node tree hash"]
    record(
        "all 17 approved Stage 1.2 material definitions remain unchanged",
        len(fingerprint.get("materials", {})) == 17 and not material_errors,
        material_errors if material_errors else "17 node-tree hashes match",
    )

    review_errors = []
    review_setup = [
        obj for obj in scene.objects if obj.name.startswith(("CAM |", "Review |"))
    ]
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
            if any(
                not near(value, expected.get("color", [0, 0, 0])[index], 1e-6)
                for index, value in enumerate(obj.data.color)
            ):
                review_errors.append("%s color" % obj.name)
            if not near(obj.data.size, expected.get("size", -1), 1e-6):
                review_errors.append("%s size" % obj.name)
    record(
        "review cameras and lights match the preserved Stage 1.2 setup",
        not review_errors,
        "%d review objects; errors %s"
        % (len(review_setup), review_errors if review_errors else "none"),
    )
    actual_render = {
        "engine": scene.render.engine,
        "resolution": [
            scene.render.resolution_x,
            scene.render.resolution_y,
            scene.render.resolution_percentage,
        ],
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
        "review lighting and render settings are unchanged",
        actual_render == EXPECTED_RENDER,
        actual_render,
    )

    # 10. Embedded refinement manifest and candidate blend files.
    manifest_text = bpy.data.texts.get("STAGE2_REFINEMENT_MANIFEST")
    try:
        manifest = json.loads(manifest_text.as_string()) if manifest_text else None
    except json.JSONDecodeError:
        manifest = None
    record(
        "embedded refinement manifest lists all three candidates and zero emission",
        manifest is not None
        and manifest.get("schema") == "meridian_nexus_stage2_refinement_manifest_v1"
        and manifest.get("approved_source_sha256") == EXPECTED_STAGE2_SHA256
        and manifest.get("static_emission_strength") == 0.0
        and len(manifest.get("candidates", [])) == 3
        and manifest.get("master_default_material")
        == spec_by_id["candidate_01_smooth"]["material"],
        "manifest %s" % ("ok" if manifest else "invalid"),
    )
    blend_errors = []
    for candidate_id, spec in spec_by_id.items():
        path = os.path.join(SOURCE_DIR, spec["blend"])
        if not os.path.isfile(path):
            blend_errors.append("missing %s" % spec["blend"])
        elif os.path.getsize(path) < 100_000:
            blend_errors.append("suspicious size %s" % spec["blend"])
    record(
        "three standalone candidate blends exist beside the master",
        not blend_errors
        and os.path.isfile(os.path.join(SOURCE_DIR, MASTER_BLEND)),
        blend_errors
        if blend_errors
        else {
            spec["blend"]: os.path.getsize(os.path.join(SOURCE_DIR, spec["blend"]))
            for spec in CANDIDATES
        },
    )

    passed = all(row["pass"] for row in checks)
    failures = [row for row in checks if not row["pass"]]
    flat_globe_triangles = sum(mesh_stats(obj)["triangles"] for obj in globe_meshes)
    report = {
        "schema": "meridian_nexus_stage2_refinement_qa_v1",
        "source": os.path.relpath(target_path, os.path.dirname(SOURCE_DIR)),
        "blender_version": bpy.app.version_string,
        "target_sha256": sha256_file(target_path),
        "target_size_bytes": os.path.getsize(target_path),
        "assigned_candidate": assigned_id,
        "approved_source_sha256": stage2_hash,
        "counts": {
            "objects": len(bpy.data.objects),
            "types": type_counts,
            "meshes": len(bpy.data.meshes),
            "materials": len(bpy.data.materials),
            "candidate_materials": len(candidate_materials),
            "images": len(bpy.data.images),
            "texts": len(bpy.data.texts),
            "asset_meshes": len(asset_objects),
            "asset_triangles": asset_triangles,
            "asset_vertices": asset_vertices,
            "globe_meshes": len(globe_meshes),
            "globe_triangles": flat_globe_triangles,
        },
        "globe": {
            "body": mesh_stats(body),
            "band": mesh_stats(band),
            "north_cap": mesh_stats(north),
            "south_cap": mesh_stats(south),
            "body_bbox": body_bbox,
            "band_bbox": band_bbox,
            "north_bbox": north_bbox,
            "south_bbox": south_bbox,
        },
        "candidates": constellation_reports,
        "texture_sets": image_rows,
        "seam_rms_255": {
            candidate_id: row.get("seam_rms_255")
            for candidate_id, row in sorted(accounting_by_id.items())
        },
        "coverage": {
            candidate_id: row.get("coverage")
            for candidate_id, row in sorted(accounting_by_id.items())
        },
        "pivot_study": pivot_rows,
        "checks": checks,
        "passed": passed,
        "failures": failures,
    }
    os.makedirs(QA_DIR, exist_ok=True)
    report_path = os.path.join(
        QA_DIR, os.path.splitext(target_name)[0] + "_qa.json"
    )
    with open(report_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, sort_keys=False)
    print("QA_REPORT", report_path, flush=True)
    print("QA_PASS", passed, flush=True)
    if failures:
        print("QA_FAILURES", json.dumps(failures, indent=1), flush=True)
        raise SystemExit(1)


main()
