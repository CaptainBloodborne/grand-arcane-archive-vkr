"""Independently verify the Stage 5 armillary review package.

Run from the repository root:

    blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5.blend \
        --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage5.py

Add `-- --geometry-only` to regenerate the measured manifests before the final
render and documentation set exists.

The script does not modify or save the .blend. It writes:

    docs/reviews/environment/stage5/qa/check_summary.json
    docs/reviews/environment/stage5/measurements.json
    docs/reviews/environment/stage5/component_manifest.json
"""

from __future__ import annotations

import hashlib
import itertools
import json
import math
import os
import sys
from datetime import datetime, timezone

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
REVIEW = os.path.join(ROOT, "review", "stage5")
QA = os.path.join(REVIEW, "qa")
RENDERS = os.path.join(REVIEW, "renders")
SHEETS = os.path.join(REVIEW, "contact_sheets")
TEXTURES = os.path.join(HERE, "textures", "stage5")
SOURCE = os.path.join(HERE, "meridian_nexus_stage2_refinement_pass2_c_maximum.blend")
SOURCE_SHA256 = "f417ca09cf7a9154f1da3585d34e1ec748f268f544e226232d51de4f812cc343"
BLEND = os.path.join(HERE, "meridian_nexus_stage5.blend")

GEOMETRY_ONLY = "--geometry-only" in (sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])

COLLECTION = "03 | Armillary mechanism (Stage 5)"
OLD_COLLECTION = "03 | Context | Armillary (temporary)"
GLOBE_COLLECTION = "03a | Celestial globe (Stage 2)"
GLOBE_CENTER = Vector((0.0, 0.0, 4.080))
GLOBE_RADIUS = 0.940
MEASURED_RADIUS = 1.558735
MEASURED_Z = (2.665973, 5.500000)
N_PRIME = Vector((0.0, -1.0, 0.0))
N_OBLIQUE = Vector((-0.419857, -0.874620, -0.242405)).normalized()
N_ECLIPTIC = Vector((-0.103889, 0.496880, -0.861578)).normalized()
PRIME = (1.325, 1.415, 0.0428)
OBLIQUE = (1.086, 1.154, 0.0310)
ECLIPTIC = (1.206, 1.284, 0.0350)
ELEMENT_CENTERS = {
    "Fire": Vector((-1.202458, -0.260365, 4.683022)),
    "Frost": Vector((1.202458, 0.260365, 3.476977)),
    "Nature": Vector((-0.651755, 0.629050, 3.051971)),
    "Arcane": Vector((0.651755, -0.629050, 5.108029)),
}
ELEMENT_MATERIALS = {
    "Fire": "MN5 | Fire carnelian",
    "Frost": "MN5 | Frost quartz",
    "Nature": "MN5 | Nature jade",
    "Arcane": "MN5 | Arcane fluorite",
}
BRASS = "MN | Antique brass"
BRONZE = "MN | Aged bronze"
ALLOWED_MATERIALS = {BRASS, BRONZE, *ELEMENT_MATERIALS.values()}
GLOBE_MAPS = {
    "Base colour": ("globe_basecolor.png", [4096, 2048], "sRGB", "d9504b223641c43e31ac2db8464fa9b982a02e591a56246483ce7edafe4e1dcc"),
    "Roughness": ("globe_roughness.png", [2048, 1024], "Non-Color", "df13560ea54ad184c048e85d218352ff368dc319a68b28caee00c4b7ef9cc7c4"),
    "Metallic": ("globe_metallic.png", [2048, 1024], "Non-Color", "b7fa57487e06a7a1c7f6d9cfd5f5788baea8d5d0c657d7c42b05ca6bec425b64"),
    "Normal": ("globe_normal.png", [2048, 1024], "Non-Color", "dcf5411f800f47cd5683f09c797b57142c04f1fcb63d5ba2c4d0f933e30921d5"),
    "Emission mask": ("globe_emission_mask.png", [4096, 2048], "sRGB", "56ac10ae8c36c70a55cea708fe8800871fb44975db06e7cd1e9a6c3a6999522f"),
}
TEXTURE_MANIFEST = os.path.join(TEXTURES, "manifest.json")
BASELINE = os.path.join(QA, "preservation_baseline.json")

checks = []


def record(name, ok, detail):
    checks.append({"check": name, "pass": bool(ok), "detail": jsonable(detail)})
    print(("PASS" if ok else "FAIL") + " - " + name + " - " + str(detail), flush=True)


def jsonable(value):
    if isinstance(value, (str, int, bool)) or value is None:
        return value
    if isinstance(value, float):
        return None if math.isnan(value) or math.isinf(value) else value
    if isinstance(value, dict):
        return {str(key): jsonable(item) for key, item in value.items()}
    if hasattr(value, "to_dict"):
        try:
            return jsonable(value.to_dict())
        except Exception:
            pass
    if not isinstance(value, (str, bytes)):
        try:
            items = list(value)
        except TypeError:
            items = None
        if items is not None and all(isinstance(item, (int, float)) for item in items):
            return [round(float(item), 8) for item in items]
    if hasattr(value, "to_list"):
        return jsonable(value.to_list())
    return str(value)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def mesh_sha(obj):
    mesh = obj.data
    import numpy as np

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
        points.extend(obj.matrix_world @ vertex.co for vertex in obj.data.vertices)
    if not points:
        return None
    minimum = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    maximum = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return {
        "min": [round(v, 8) for v in minimum],
        "max": [round(v, 8) for v in maximum],
        "size": [round(v, 8) for v in (maximum - minimum)],
        "center": [round(v, 8) for v in ((minimum + maximum) * 0.5)],
    }


def evaluated_geometry(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    mesh.calc_loop_triangles()
    matrix = evaluated.matrix_world
    vertices = [matrix @ vertex.co for vertex in mesh.vertices]
    triangles = [tuple(triangle.vertices) for triangle in mesh.loop_triangles]
    evaluated.to_mesh_clear()
    return vertices, triangles


def bvh(obj):
    vertices, triangles = evaluated_geometry(obj)
    if not triangles:
        return None, vertices
    return BVHTree.FromPolygons(vertices, triangles, all_triangles=True), vertices


def overlap_count(a, b):
    tree_a, _ = bvh(a)
    tree_b, _ = bvh(b)
    if tree_a is None or tree_b is None:
        return 0
    return len(tree_a.overlap(tree_b))


def min_distance(a, b):
    tree_a, verts_a = bvh(a)
    tree_b, verts_b = bvh(b)
    if tree_a is None or tree_b is None:
        return 999.0
    best = 999.0
    for point in verts_a:
        hit = tree_b.find_nearest(point)
        if hit[0] is not None:
            best = min(best, hit[3])
    for point in verts_b:
        hit = tree_a.find_nearest(point)
        if hit[0] is not None:
            best = min(best, hit[3])
    return best


def topology(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    result = {
        "boundary_edges": sum(1 for edge in bm.edges if len(edge.link_faces) == 1),
        "nonmanifold_edges": sum(1 for edge in bm.edges if not edge.is_manifold),
        "loose_vertices": sum(1 for vert in bm.verts if not vert.link_edges),
        "degenerate_faces": sum(1 for face in bm.faces if face.calc_area() <= 1e-12),
    }
    bm.free()
    return result


def signed_volume(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    matrix = obj.matrix_world
    volume = 0.0
    for triangle in mesh.loop_triangles:
        a, b, c = (matrix @ mesh.vertices[index].co for index in triangle.vertices)
        volume += a.dot(b.cross(c)) / 6.0
    return volume


def object_row(obj):
    row = {
        "name": obj.name,
        "type": obj.type,
        "parent": obj.parent.name if obj.parent else None,
        "world_origin": [round(float(v), 8) for v in obj.matrix_world.translation],
        "custom_properties": {
            key: jsonable(obj[key]) for key in obj.keys() if key != "_RNA_UI"
        },
    }
    if obj.type == "MESH":
        bbox = world_bbox([obj])
        row.update(
            {
                "materials": object_materials(obj),
                "bbox": bbox,
                "dimensions_m": bbox["size"],
                **mesh_stats(obj),
            }
        )
    return row


def capture_objects(exclude_collection):
    rows = {}
    for obj in bpy.data.objects:
        if any(collection == exclude_collection for collection in obj.users_collection):
            if obj.name != "Armillary | origin":
                continue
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


def material_matches(expected, current):
    """Compare authored material data while tolerating Blender socket migration.

    Blender adds and removes Principled BSDF sockets between file versions. The
    comparison keeps every node, link, header value and every socket value that
    exists in both versions; removed/added sockets are reported separately.
    """
    ignored = []
    if (
        expected.get("name") != current.get("name")
        or expected.get("use_nodes") != current.get("use_nodes")
        or expected.get("diffuse_color") != current.get("diffuse_color")
    ):
        return False, ignored
    expected_nodes = expected.get("nodes", [])
    current_nodes = current.get("nodes", [])
    if len(expected_nodes) != len(current_nodes):
        return False, ignored
    for expected_node, current_node in zip(expected_nodes, current_nodes):
        for key in ("name", "type", "label"):
            if expected_node.get(key) != current_node.get(key):
                return False, ignored
        expected_inputs = dict(expected_node.get("inputs", []))
        current_inputs = dict(current_node.get("inputs", []))
        for name, value in expected_inputs.items():
            if name in current_inputs:
                if current_inputs[name] != value:
                    return False, ignored
            else:
                ignored.append("%s/%s" % (expected_node.get("name"), name))
        for name in current_inputs:
            if name not in expected_inputs:
                ignored.append("%s/%s" % (expected_node.get("name"), name))
    if expected.get("links") != current.get("links"):
        return False, ignored
    return True, ignored


def compare_preserved(baseline, removed_materials):
    object_errors = []
    object_pass = []
    for name, expected in baseline["objects"].items():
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
            if name == "Armillary | origin" and key == "collections":
                continue
            if expected.get(key) != value:
                object_errors.append({"object": name, "field": key})
                break
        else:
            object_pass.append(name)
    material_errors = []
    migrated_sockets = []
    for name, expected in baseline["materials"].items():
        if name in removed_materials:
            continue
        material = bpy.data.materials.get(name)
        if material is None:
            material_errors.append({"material": name, "error": "missing"})
            continue
        matches, ignored = material_matches(expected, material_definition(material))
        if not matches:
            material_errors.append({"material": name, "error": "definition"})
        migrated_sockets.extend(ignored)
    referenced_images = set()
    for material in bpy.data.materials:
        if not material.use_nodes or material.node_tree is None:
            continue
        for node in material.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image is not None:
                referenced_images.add(node.image.name)
    image_errors = []
    missing_unused = []
    for name, expected in baseline["images"].items():
        image = bpy.data.images.get(name)
        if image is None:
            if name in referenced_images:
                image_errors.append({"image": name, "error": "missing but referenced"})
            else:
                missing_unused.append(name)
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
        "objects_compared": len(baseline["objects"]),
        "objects_passed": len(object_pass),
        "object_errors": object_errors,
        "material_errors": material_errors,
        "image_errors": image_errors,
        "unused_images_not_saved": missing_unused,
        "migrated_socket_values": sorted(set(migrated_sockets)),
        "pass": not object_errors and not material_errors and not image_errors,
    }


def image_info(path):
    if not os.path.exists(path):
        return None
    with Image.open(path) as image:
        return {"size": list(image.size), "mode": image.mode, "format": image.format, "bytes": os.path.getsize(path)}


def texture_records():
    with open(TEXTURE_MANIFEST, "r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    records = []
    for item in manifest["records"]:
        path = os.path.join(TEXTURES, item["file"])
        records.append(
            {
                **item,
                "exists": os.path.exists(path),
                "actual_sha256": sha256_file(path) if os.path.exists(path) else None,
                "actual_bytes": os.path.getsize(path) if os.path.exists(path) else None,
                "image": image_info(path),
            }
        )
    return manifest, records


def build_measurements(collection, baseline, preservation):
    meshes = [obj for obj in collection.objects if obj.type == "MESH"]
    bbox = world_bbox(meshes)
    rings = {}
    for label, name, radii in (
        ("prime", "Prime", PRIME),
        ("oblique", "Oblique", OBLIQUE),
        ("ecliptic", "Ecliptic", ECLIPTIC),
    ):
        band = bpy.data.objects["MN5 | Ring | %s band" % name]
        rings[label] = {
            "band_object": band.name,
            "inner_radius_m": radii[0],
            "outer_radius_m": radii[1],
            "axial_half_thickness_m": radii[2],
            "axial_thickness_m": round(radii[2] * 2.0, 6),
            "band_bbox": world_bbox([band]),
            "pivot": band.parent.name,
            "world_center_m": [round(float(v), 8) for v in band.parent.matrix_world.translation],
            "plane_normal_world": [
                round(float(v), 8)
                for v in (band.parent.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
            ],
            "allowed_rotation_deg": band.parent.get("allowed_rotation_deg", None),
            "fixed": band.parent.get("fixed", None),
        }

    elements = {}
    for name, center in ELEMENT_CENTERS.items():
        gem = bpy.data.objects["MN5 | Element | %s mineral body" % name]
        pivot = bpy.data.objects["MN5 | Element | %s | Fixed pivot" % name]
        elements[name] = {
            "center_expected_m": [round(float(v), 8) for v in center],
            "center_measured_m": [round(float(v), 8) for v in gem.matrix_world.translation],
            "center_error_m": round((gem.matrix_world.translation - center).length, 9),
            "radius_from_globe_center_m": round((center - GLOBE_CENTER).length, 8),
            "diameter_bbox_m": [
                round(float(v), 6) for v in gem.dimensions
            ],
            "material": object_materials(gem)[0] if object_materials(gem) else None,
            "setting_object": bpy.data.objects["MN5 | Element | %s claw setting" % name].name,
            "shoe_object": bpy.data.objects["MN5 | Element | %s mount shoe" % name].name,
            "arm_object": bpy.data.objects["MN5 | Element | %s mount arm" % name].name,
            "arm_length_m": pivot.get("arm_length_m", bpy.data.objects["MN5 | Element | %s mount arm" % name].get("arm_length_m", None)),
            "mount_angle_deg": pivot.get("mount_angle_deg", None),
            "mount_axis_world": [0.0, 1.0 if center.y < 0 else -1.0, 0.0],
        }
        arm = bpy.data.objects["MN5 | Element | %s mount arm" % name]
        elements[name]["arm_length_m"] = arm.get("arm_length_m", None)
        elements[name]["arm_root_world_m"] = jsonable(arm.get("root_world_m", None))
        elements[name]["arm_end_world_m"] = jsonable(arm.get("end_world_m", None))

    supports = {}
    for name in (
        "MN5 | Support | Pedestal bearing adapter",
        "MN5 | Support | Central tapered column",
        "MN5 | Support | Bearing yoke",
        "MN5 | Support | Lower polar bearing",
        "MN5 | Support | South polar seat",
        "MN5 | Spindle | South trunnion",
        "MN5 | Spindle | North trunnion",
        "MN5 | Support | North polar seat",
        "MN5 | Support | Upper bearing bridge",
    ):
        obj = bpy.data.objects[name]
        supports[name] = {"bbox": world_bbox([obj]), "custom_properties": {k: jsonable(obj[k]) for k in obj.keys() if k != "_RNA_UI"}}

    guides = {}
    for side in ("Oblique", "Ecliptic"):
        bracket = bpy.data.objects["MN5 | Guide | %s roller brackets" % side]
        wheel_a = bpy.data.objects["MN5 | Guide | %s roller wheel A" % side]
        wheel_b = bpy.data.objects["MN5 | Guide | %s roller wheel B" % side]
        guides[side.lower()] = {
            "bracket_object": bracket.name,
            "bracket_bbox": world_bbox([bracket]),
            "wheel_objects": [wheel_a.name, wheel_b.name],
            "wheel_radius_m": wheel_a.get("radius_m"),
            "wheel_width_m": wheel_a.get("width_m"),
            "wheel_radial_center_m": {
                "A": round(float((wheel_a.matrix_world.translation - GLOBE_CENTER).length), 8),
                "B": round(float((wheel_b.matrix_world.translation - GLOBE_CENTER).length), 8),
            },
            "wheel_to_band_clearance_m": round(min_distance(wheel_a, bpy.data.objects["MN5 | Ring | %s band" % side]), 6),
            "fork_to_band_clearance_m": round(min_distance(bracket, bpy.data.objects["MN5 | Ring | %s band" % side]), 6),
            "bracket_to_prime_m": round(min_distance(bracket, bpy.data.objects["MN5 | Ring | Prime band"]), 6),
        }

    clearance_pairs = {}
    band_objects = {k: bpy.data.objects["MN5 | Ring | %s band" % k] for k in ("Prime", "Oblique", "Ecliptic")}
    for a, b in itertools.combinations(band_objects, 2):
        clearance_pairs["%s_to_%s" % (a.lower(), b.lower())] = round(min_distance(band_objects[a], band_objects[b]), 6)
    gem_to_band = {}
    for element, center in ELEMENT_CENTERS.items():
        gem = bpy.data.objects["MN5 | Element | %s mineral body" % element]
        gem_to_band[element] = {
            "prime_m": round(min_distance(gem, band_objects["Prime"]), 6),
            "oblique_m": round(min_distance(gem, band_objects["Oblique"]), 6),
            "ecliptic_m": round(min_distance(gem, band_objects["Ecliptic"]), 6),
        }
    mount_to_moving = {}
    for element in ELEMENT_CENTERS:
        mount_to_moving[element] = {}
        for part in ("claw setting", "mount arm", "mount shoe"):
            obj = bpy.data.objects["MN5 | Element | %s %s" % (element, part)]
            mount_to_moving[element][part] = {
                "oblique_m": round(min_distance(obj, band_objects["Oblique"]), 6),
                "ecliptic_m": round(min_distance(obj, band_objects["Ecliptic"]), 6),
            }

    globe_objects = [obj for obj in bpy.data.collections[GLOBE_COLLECTION].objects if obj.type == "MESH"]
    globe_overlap = {}
    for name in (
        "MN5 | Support | Pedestal bearing adapter",
        "MN5 | Support | Central tapered column",
        "MN5 | Support | Bearing yoke",
        "MN5 | Support | Lower polar bearing",
        "MN5 | Support | South polar seat",
        "MN5 | Spindle | South trunnion",
        "MN5 | Spindle | North trunnion",
        "MN5 | Support | North polar seat",
        "MN5 | Support | Upper bearing bridge",
    ):
        obj = bpy.data.objects[name]
        globe_overlap[name] = {
            globe.name: overlap_count(obj, globe) for globe in globe_objects
        }
    trunnion_distances = {}
    for name, fitting in (
        ("MN5 | Spindle | South trunnion", "Globe | South polar fitting"),
        ("MN5 | Spindle | North trunnion", "Globe | North polar fitting"),
    ):
        trunnion_distances[name] = {
            "fitting": round(min_distance(bpy.data.objects[name], bpy.data.objects[fitting]), 6),
            "atlas_body": round(min_distance(bpy.data.objects[name], bpy.data.objects["Globe | Celestial atlas body"]), 6),
            "atlas_overlap": overlap_count(bpy.data.objects[name], bpy.data.objects["Globe | Celestial atlas body"]),
        }

    preserved = {}
    for label, collection_name in (
        ("foundation", "01 | Foundation"),
        ("pedestal", "02 | Pedestal"),
        ("globe", GLOBE_COLLECTION),
        ("mosaic", "04 | Context | Compass mosaic (temporary)"),
    ):
        source = bpy.data.collections[collection_name]
        meshes_in = [obj for obj in source.objects if obj.type == "MESH"]
        preserved[label] = {
            "collection": collection_name,
            "mesh_count": len(meshes_in),
            "bbox": world_bbox(meshes_in),
        }
    preserved["globe"]["body_diameter_m"] = round(float(bpy.data.objects["Globe | Celestial atlas body"].dimensions.x), 6)
    preserved["globe"]["centre_m"] = [0.0, 0.0, 4.08]
    preserved["globe"]["equatorial_band_z_m"] = [4.055, 4.105]
    preserved["globe"]["south_fitting_z_m"] = [3.12, 3.16]
    preserved["globe"]["north_fitting_z_m"] = [5.00, 5.04]
    preserved["globe"]["fitting_bore_radius_m"] = 0.0602
    preserved["globe"]["body_z_m"] = [3.14, 5.02]

    return {
        "stage": 5,
        "generated": datetime.now(timezone.utc).isoformat(),
        "units": "metre",
        "coordinate_system": {
            "blender": "Z up, Y into the room, origin at foundation centre on the floor",
            "godot": "Y up, -Z forward; Blender (x, y, z) maps to Godot (x, z, -y)",
            "globe_center_m": [0.0, 0.0, 4.08],
        },
        "source": {
            "path": relative(SOURCE),
            "sha256": baseline["source_sha256"],
            "expected_sha256": SOURCE_SHA256,
            "preserved": preservation,
        },
        "output": {"path": relative(BLEND), "sha256": sha256_file(BLEND), "bytes": os.path.getsize(BLEND)},
        "armillary": {
            "collection": collection.name,
            "mesh_count": len(meshes),
            "object_count": len(collection.objects),
            "envelope_bbox": bbox,
            "envelope_radius_m": round(max(abs(v) for v in bbox["min"][:1] + bbox["max"][:1] + bbox["min"][1:2] + bbox["max"][1:2]), 8),
            "authority_radius_m": MEASURED_RADIUS,
            "authority_z_m": list(MEASURED_Z),
            "rings": rings,
            "supports": supports,
            "guides": guides,
            "clearances": {
                "rings": clearance_pairs,
                "gems_to_bands": gem_to_band,
                "mounts_to_moving_bands": mount_to_moving,
                "globe_overlap_triangle_counts": globe_overlap,
                "trunnions": trunnion_distances,
            },
        },
        "elements": elements,
        "preserved": preserved,
        "motion": {
            "globe": {
                "pivot": "GlobePivot",
                "axis": "LOCAL_Z",
                "allowed_rotation_deg": bpy.data.objects["GlobePivot"].get("stage5_allowed_rotation_deg"),
                "documented_clearance_m": bpy.data.objects["GlobePivot"].get("stage5_clearance_m"),
            },
            "prime_ring": {"fixed": True, "allowed_rotation_deg": 0.0},
            "oblique_ring": {"allowed_rotation_deg": 360.0, "axis": "LOCAL_Z"},
            "ecliptic_ring": {"allowed_rotation_deg": 360.0, "axis": "LOCAL_Z"},
            "guide_wheels": {"allowed_rotation_deg": 360.0, "axis": "LOCAL_Z", "axle_clearance_m": 0.0005},
        },
        "pbr": {
            "maps": texture_records()[1],
            "strategy": {
                "base_color": "sRGB PNG, UV-mapped",
                "roughness": "Non-Color PNG, UV-mapped",
                "normal": "OpenGL +Y tangent-space PNG, UV-mapped, strength 1.0",
                "metallic": "constant 0.0",
                "emission": "none",
                "shader": "Principled BSDF only; no custom shader",
            },
        },
    }


def relative(path):
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def build_component_manifest(collection, measurements):
    components = [object_row(obj) for obj in sorted(collection.objects, key=lambda item: item.name)]
    pivots = []
    for name in (
        "MN5 | Pivot | Prime ring (fixed)",
        "MN5 | Pivot | Oblique ring",
        "MN5 | Pivot | Ecliptic ring",
    ):
        obj = bpy.data.objects[name]
        pivots.append(
            {
                "name": name,
                "world_origin": [round(float(v), 8) for v in obj.matrix_world.translation],
                "local_z_axis_world": [
                    round(float(v), 8)
                    for v in (obj.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
                ],
                "parent": obj.parent.name if obj.parent else None,
                "fixed": bool(obj.get("fixed")),
                "allowed_rotation_deg": float(obj.get("allowed_rotation_deg")),
                "children": sorted(child.name for child in obj.children),
            }
        )
    summary = {
        "mesh_count": sum(1 for item in components if item["type"] == "MESH"),
        "empty_count": sum(1 for item in components if item["type"] == "EMPTY"),
        "object_count": len(components),
        "ring_band_count": sum(1 for item in components if item["custom_properties"].get("part") == "ring_band"),
        "mineral_body_count": sum(1 for item in components if item["custom_properties"].get("part") == "mineral_body"),
        "mount_parts_per_element": 3,
        "material_names": sorted({material for item in components for material in item.get("materials", []) or []}),
    }
    return {
        "stage": 5,
        "generated": datetime.now(timezone.utc).isoformat(),
        "blend": {"path": relative(BLEND), "sha256": sha256_file(BLEND), "bytes": os.path.getsize(BLEND)},
        "source": {
            "path": relative(SOURCE),
            "sha256": measurements["source"]["sha256"],
            "expected_sha256": SOURCE_SHA256,
        },
        "coordinate_system": measurements["coordinate_system"],
        "collection": collection.name,
        "summary": summary,
        "pivots": pivots,
        "components": components,
        "reusable_families": [
            {
                "name": "shoe_tapered_arm_claw_setting",
                "applies_to": ["Fire", "Frost", "Nature", "Arcane"],
                "parts": ["mount shoe", "mount arm", "claw setting", "mineral body"],
                "mounting_interface": "fixed prime ring band, near face",
            }
        ],
        "interfaces": [
            {
                "name": "pedestal_to_support",
                "fixed_part": "Pedestal | Bearing hub cap",
                "new_part": "MN5 | Support | Pedestal bearing adapter",
                "interface_z_m": 2.710,
                "type": "flat seat",
            },
            {
                "name": "south_polar_bearing",
                "fixed_part": "Globe | South polar fitting",
                "new_part": "MN5 | Spindle | South trunnion",
                "interface_z_m": [3.12, 3.136],
                "type": "bore fit, radial clearance 0.0052 m",
            },
            {
                "name": "north_polar_bearing",
                "fixed_part": "Globe | North polar fitting",
                "new_part": "MN5 | Spindle | North trunnion",
                "interface_z_m": [5.024, 5.04],
                "type": "bore fit, radial clearance 0.0052 m",
            },
            {
                "name": "prime_ring_bottom",
                "fixed_part": "MN5 | Support | Bearing yoke",
                "new_part": "MN5 | Ring | Prime band",
                "interface_z_m": 2.780,
                "type": "trimmed ring end in shoe cup",
            },
            {
                "name": "prime_ring_top",
                "fixed_part": "MN5 | Support | Upper bearing bridge",
                "new_part": "MN5 | Ring | Prime band",
                "interface_z_m": [5.431, 5.489],
                "type": "saddle clamp over band crown",
            },
        ],
        "measurements_file": "docs/reviews/environment/stage5/measurements.json",
    }


def write_json(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=1)


def check_geometry(collection, baseline, measurements, manifest):
    meshes = sorted((obj for obj in collection.objects if obj.type == "MESH"), key=lambda item: item.name)
    empties = [obj for obj in collection.objects if obj.type == "EMPTY"]
    counts = {"objects": len(collection.objects), "meshes": len(meshes), "empties": len(empties)}
    record(
        "collection.counts",
        counts == {"objects": 49, "meshes": 41, "empties": 8},
        counts,
    )
    record(
        "collection.only_meshes_and_pivots",
        len(collection.objects) == len(meshes) + len(empties),
        [obj.type for obj in collection.objects if obj.type not in ("MESH", "EMPTY")],
    )
    record(
        "temporary.removed",
        bpy.data.collections.get(OLD_COLLECTION) is None
        and all(bpy.data.objects.get(name) is None for name in baseline["temporary_objects"] if name != "Armillary | origin")
        and all(bpy.data.materials.get(name) is None for name in ("CTX | Fire (temporary)", "CTX | Frost (temporary)", "CTX | Nature (temporary)", "CTX | Arcane (temporary)")),
        {
            "old_collection_present": bpy.data.collections.get(OLD_COLLECTION) is not None,
            "remaining_temp_objects": [name for name in baseline["temporary_objects"] if name != "Armillary | origin" and bpy.data.objects.get(name) is not None],
        },
    )
    record("preservation.fingerprints", measurements["source"]["preserved"]["pass"], measurements["source"]["preserved"])

    bands = {
        "Prime": bpy.data.objects["MN5 | Ring | Prime band"],
        "Oblique": bpy.data.objects["MN5 | Ring | Oblique band"],
        "Ecliptic": bpy.data.objects["MN5 | Ring | Ecliptic band"],
    }
    band_errors = []
    for label, obj, expected in (
        ("Prime", bands["Prime"], PRIME),
        ("Oblique", bands["Oblique"], OBLIQUE),
        ("Ecliptic", bands["Ecliptic"], ECLIPTIC),
    ):
        if obj.get("part") != "ring_band":
            band_errors.append({"band": obj.name, "error": "missing part tag"})
        for field, value in (
            ("inner_radius_m", expected[0]),
            ("outer_radius_m", expected[1]),
            ("axial_half_thickness_m", expected[2]),
        ):
            if abs(float(obj.get(field, -1.0)) - value) > 1e-7:
                band_errors.append({"band": obj.name, "field": field, "value": obj.get(field)})
    record("rings.bands", not band_errors, band_errors or {"count": 3, "radii": {"prime": PRIME, "oblique": OBLIQUE, "ecliptic": ECLIPTIC}})

    pivot_errors = []
    for label, obj, normal in (
        ("Prime", bpy.data.objects["MN5 | Pivot | Prime ring (fixed)"], N_PRIME),
        ("Oblique", bpy.data.objects["MN5 | Pivot | Oblique ring"], N_OBLIQUE),
        ("Ecliptic", bpy.data.objects["MN5 | Pivot | Ecliptic ring"], N_ECLIPTIC),
    ):
        if (obj.matrix_world.translation - GLOBE_CENTER).length > 1e-7:
            pivot_errors.append({"pivot": label, "error": "origin"})
        axis = (obj.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
        if (axis - normal).length > 1e-6:
            pivot_errors.append({"pivot": label, "error": "axis", "delta": (axis - normal).length})
        if obj.get("rotation_axis") != "LOCAL_Z":
            pivot_errors.append({"pivot": label, "error": "rotation axis tag"})
    record("rings.pivots", not pivot_errors, pivot_errors or {"count": 3, "centers": [0.0, 0.0, 4.08]})

    clearances = measurements["armillary"]["clearances"]
    ring_clearance_ok = (
        clearances["rings"]["prime_to_oblique"] >= 0.03
        and clearances["rings"]["prime_to_ecliptic"] >= 0.03
        and clearances["rings"]["oblique_to_ecliptic"] >= 0.03
    )
    record("rings.clearance", ring_clearance_ok, clearances["rings"])

    element_errors = []
    for name, center in ELEMENT_CENTERS.items():
        gem = bpy.data.objects["MN5 | Element | %s mineral body" % name]
        if (gem.matrix_world.translation - center).length > 1e-6:
            element_errors.append({"element": name, "error": "center"})
        if min(abs(gem.dimensions.x - 0.38), abs(gem.dimensions.y - 0.38), abs(gem.dimensions.z - 0.38)) > 0.02:
            element_errors.append({"element": name, "error": "diameter", "dimensions": list(gem.dimensions)})
        if object_materials(gem) != [ELEMENT_MATERIALS[name]]:
            element_errors.append({"element": name, "error": "material", "materials": object_materials(gem)})
        for part in ("claw setting", "mount shoe", "mount arm"):
            obj = bpy.data.objects["MN5 | Element | %s %s" % (name, part)]
            if obj.get("part") not in ("claw_setting", "mount_shoe", "mount_arm"):
                element_errors.append({"element": name, "part": part, "error": "tag"})
    record("elements.identity_and_mounts", not element_errors, element_errors or {"count": 4, "centres": {k: list(v) for k, v in ELEMENT_CENTERS.items()}})

    element_clearance_ok = True
    for name, values in clearances["gems_to_bands"].items():
        if min(values.values()) < 0.03:
            element_clearance_ok = False
    for name, parts in clearances["mounts_to_moving_bands"].items():
        for part, values in parts.items():
            if min(values.values()) < 0.01:
                element_clearance_ok = False
    record("elements.motion_clearance", element_clearance_ok, {"gems": clearances["gems_to_bands"], "mounts": clearances["mounts_to_moving_bands"]})

    guide_errors = []
    for side, values in measurements["armillary"]["guides"].items():
        if not (0.0010 <= values["wheel_to_band_clearance_m"] <= 0.0025):
            guide_errors.append({"guide": side, "field": "wheel_to_band", "value": values["wheel_to_band_clearance_m"]})
        if values["fork_to_band_clearance_m"] < 0.0015:
            guide_errors.append({"guide": side, "field": "fork_to_band", "value": values["fork_to_band_clearance_m"]})
        if values["bracket_to_prime_m"] > 0.001:
            guide_errors.append({"guide": side, "field": "bracket_to_prime", "value": values["bracket_to_prime_m"]})
    record("guides.clearance", not guide_errors, guide_errors or measurements["armillary"]["guides"])

    overlap_errors = []
    for name, per_globe in clearances["globe_overlap_triangle_counts"].items():
        for globe_name, count in per_globe.items():
            if count:
                overlap_errors.append({"part": name, "globe": globe_name, "triangles": count})
    for name, values in clearances["trunnions"].items():
        if values["atlas_overlap"]:
            overlap_errors.append({"part": name, "globe": "atlas body", "triangles": values["atlas_overlap"]})
    record("support.no_globe_intersection", not overlap_errors, overlap_errors or {"pairs_checked": 9 * 4 + 2})

    stack_errors = []
    supports = measurements["armillary"]["supports"]

    def bbox(name):
        return supports[name]["bbox"]

    adapter = bbox("MN5 | Support | Pedestal bearing adapter")
    column = bbox("MN5 | Support | Central tapered column")
    yoke = bbox("MN5 | Support | Bearing yoke")
    lower = bbox("MN5 | Support | Lower polar bearing")
    south_seat = bbox("MN5 | Support | South polar seat")
    north_seat = bbox("MN5 | Support | North polar seat")
    bridge = bbox("MN5 | Support | Upper bearing bridge")
    if abs(adapter["min"][2] - 2.710) > 0.001:
        stack_errors.append({"part": "adapter", "error": "seat z", "value": adapter["min"][2]})
    if abs(column["min"][2] - 2.728) > 0.002 or abs(column["max"][2] - 3.000) > 0.002:
        stack_errors.append({"part": "column", "error": "z range", "value": [column["min"][2], column["max"][2]]})
    if abs(lower["min"][2] - 2.960) > 0.002 or abs(lower["max"][2] - 3.042) > 0.002:
        stack_errors.append({"part": "lower bearing", "error": "z range", "value": [lower["min"][2], lower["max"][2]]})
    if abs(south_seat["min"][2] - 3.060) > 0.002 or abs(south_seat["max"][2] - 3.118) > 0.002:
        stack_errors.append({"part": "south seat", "error": "z range", "value": [south_seat["min"][2], south_seat["max"][2]]})
    if abs(north_seat["min"][2] - 5.042) > 0.002 or abs(north_seat["max"][2] - 5.100) > 0.002:
        stack_errors.append({"part": "north seat", "error": "z range", "value": [north_seat["min"][2], north_seat["max"][2]]})
    if abs(bridge["min"][2] - 5.314) > 0.003 or abs(bridge["max"][2] - 5.489) > 0.002:
        stack_errors.append({"part": "bridge", "error": "z range", "value": [bridge["min"][2], bridge["max"][2]]})
    record("support.stack", not stack_errors, stack_errors or {"adapter": adapter, "column": column, "yoke": yoke, "lower": lower, "south_seat": south_seat, "north_seat": north_seat, "bridge": bridge})

    envelope = measurements["armillary"]["envelope_bbox"]
    envelope_ok = (
        envelope["min"][2] >= 2.710 - 0.0001
        and envelope["max"][2] <= MEASURED_Z[1] + 0.0001
        and max(abs(envelope["min"][0]), abs(envelope["max"][0]), abs(envelope["min"][1]), abs(envelope["max"][1])) <= MEASURED_RADIUS + 0.0001
    )
    record("assembly.envelope", envelope_ok, envelope)

    integrity_errors = []
    normal_errors = []
    uv_errors = []
    for obj in meshes:
        topo = topology(obj)
        if any(topo.values()):
            integrity_errors.append({"object": obj.name, **topo})
        if signed_volume(obj) <= 0.0:
            normal_errors.append({"object": obj.name, "volume_m3": round(signed_volume(obj), 9)})
        if not obj.data.uv_layers:
            uv_errors.append({"object": obj.name, "error": "no UV layer"})
            continue
        uv = obj.data.uv_layers.active.data
        values = [component for loop in uv for component in loop.uv]
        if not values:
            uv_errors.append({"object": obj.name, "error": "empty UV layer"})
        elif min(values) < -1e-6 or max(values) > 1.0 + 1e-6:
            uv_errors.append({"object": obj.name, "error": "outside 0..1", "range": [min(values), max(values)]})
    record("mesh.topology", not integrity_errors, integrity_errors or {"meshes": len(meshes)})
    record("mesh.normals_outward", not normal_errors, normal_errors or {"meshes": len(meshes)})
    record("mesh.uvs", not uv_errors, uv_errors or {"meshes": len(meshes)})

    material_errors = []
    for obj in meshes:
        for material in object_materials(obj):
            if material not in ALLOWED_MATERIALS:
                material_errors.append({"object": obj.name, "material": material})
    record("materials.allowed", not material_errors, material_errors or {"allowed": sorted(ALLOWED_MATERIALS)})

    pbr_errors = []
    for element, material_name in ELEMENT_MATERIALS.items():
        material = bpy.data.materials.get(material_name)
        if material is None:
            pbr_errors.append({"material": material_name, "error": "missing"})
            continue
        principled = next((node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED"), None)
        if principled is None:
            pbr_errors.append({"material": material_name, "error": "no Principled BSDF"})
            continue
        if abs(float(principled.inputs["Metallic"].default_value) - 0.0) > 1e-8:
            pbr_errors.append({"material": material_name, "error": "metallic"})
        if abs(float(principled.inputs["Emission Strength"].default_value) - 0.0) > 1e-8:
            pbr_errors.append({"material": material_name, "error": "emission"})
        images = [node.image for node in material.node_tree.nodes if node.type == "TEX_IMAGE" and node.image]
        if len(images) != 3:
            pbr_errors.append({"material": material_name, "error": "map count", "count": len(images)})
        expected_spaces = {"basecolor": "sRGB", "roughness": "Non-Color", "normal": "Non-Color"}
        for image in images:
            role = next((role for role in expected_spaces if role in image.name), None)
            if role is None:
                pbr_errors.append({"material": material_name, "error": "unexpected image", "image": image.name})
            elif image.colorspace_settings.name != expected_spaces[role]:
                pbr_errors.append({"material": material_name, "error": "colorspace", "image": image.name})
        if not any(node.type == "NORMAL_MAP" for node in material.node_tree.nodes):
            pbr_errors.append({"material": material_name, "error": "no normal map node"})
    texture_manifest, texture_rows = texture_records()
    for row in texture_rows:
        if not row["exists"] or row["actual_sha256"] != row["sha256"] or row["actual_bytes"] != row["bytes"]:
            pbr_errors.append({"texture": row["file"], "error": "file hash/size"})
        if row["image"] is None or row["image"]["size"] != [512, 512]:
            pbr_errors.append({"texture": row["file"], "error": "resolution"})
    record("materials.pbr", not pbr_errors, pbr_errors or {"mineral_materials": 4, "maps": len(texture_rows)})

    globe_body = bpy.data.objects["Globe | Celestial atlas body"]
    globe_material = next(
        (bpy.data.materials[name] for name in object_materials(globe_body) if name and "P2 C Maximum" in name),
        None,
    )
    globe_errors = []
    if globe_material is None:
        globe_errors.append({"error": "missing P2 C globe material"})
    else:
        globe_images = {
            node.image.name: node.image
            for node in globe_material.node_tree.nodes
            if node.type == "TEX_IMAGE" and node.image is not None
        }
        for role, (filename, size, colorspace, expected_hash) in GLOBE_MAPS.items():
            name = "Globe | P2 Atlas | C | " + role
            image = globe_images.get(name)
            if image is None:
                globe_errors.append({"role": role, "error": "missing image"})
                continue
            if list(image.size) != size or image.colorspace_settings.name != colorspace:
                globe_errors.append({"role": role, "error": "metadata", "size": list(image.size), "colorspace": image.colorspace_settings.name})
            path = bpy.path.abspath(image.filepath)
            if not path.endswith(filename) or not os.path.exists(path):
                globe_errors.append({"role": role, "error": "file path", "path": path})
            elif sha256_file(path) != expected_hash:
                globe_errors.append({"role": role, "error": "hash"})
    record("globe.five_maps", not globe_errors, globe_errors or {"material": globe_material.name if globe_material else None, "roles": list(GLOBE_MAPS)})

    pivot_motion_errors = []
    for name, expected_axis, expected_allowed, expected_fixed in (
        ("MN5 | Pivot | Prime ring (fixed)", "LOCAL_Z", 0.0, True),
        ("MN5 | Pivot | Oblique ring", "LOCAL_Z", 360.0, False),
        ("MN5 | Pivot | Ecliptic ring", "LOCAL_Z", 360.0, False),
    ):
        obj = bpy.data.objects[name]
        if obj.get("rotation_axis") != expected_axis:
            pivot_motion_errors.append({"pivot": name, "error": "rotation axis"})
        if abs(float(obj.get("allowed_rotation_deg")) - expected_allowed) > 1e-6:
            pivot_motion_errors.append({"pivot": name, "error": "allowed rotation"})
        if bool(obj.get("fixed")) != expected_fixed:
            pivot_motion_errors.append({"pivot": name, "error": "fixed flag"})
    globe = bpy.data.objects["GlobePivot"]
    if globe.get("stage5_motion") != "globe_spin" or abs(float(globe.get("stage5_allowed_rotation_deg")) - 360.0) > 1e-6:
        pivot_motion_errors.append({"pivot": "GlobePivot", "error": "motion metadata"})
    record("motion.metadata", not pivot_motion_errors, pivot_motion_errors or measurements["motion"])

    motion_clearance_ok = True
    for name, values in clearances["mounts_to_moving_bands"].items():
        if min(value for part in values.values() for value in part.values()) < 0.010:
            motion_clearance_ok = False
    for name, values in clearances["gems_to_bands"].items():
        if min(values.values()) < 0.030:
            motion_clearance_ok = False
    record("motion.clearances", motion_clearance_ok, {"minimum_mount_to_moving_band_m": 0.010, "minimum_gem_to_band_m": 0.030, "measured": clearances["mounts_to_moving_bands"]})

    manifest_errors = []
    manifest_names = [item["name"] for item in manifest["components"]]
    if sorted(manifest_names) != sorted(obj.name for obj in collection.objects):
        manifest_errors.append({"error": "component name set"})
    if manifest["summary"]["mesh_count"] != len(meshes):
        manifest_errors.append({"error": "mesh count", "manifest": manifest["summary"]["mesh_count"], "scene": len(meshes)})
    scene_by_name = {obj.name: obj for obj in collection.objects}
    for item in manifest["components"]:
        obj = scene_by_name.get(item["name"])
        if obj is None:
            manifest_errors.append({"component": item["name"], "error": "missing in scene"})
            continue
        if not item.get("custom_properties"):
            manifest_errors.append({"component": item["name"], "error": "empty custom properties"})
        if obj.type == "MESH":
            if item["materials"] != object_materials(obj):
                manifest_errors.append({"component": item["name"], "error": "materials"})
            if item["mesh_hash"] != mesh_sha(obj):
                manifest_errors.append({"component": item["name"], "error": "mesh hash"})
            if item["parent"] != (obj.parent.name if obj.parent else None):
                manifest_errors.append({"component": item["name"], "error": "parent"})
    for key in ("stage", "blend", "source", "collection", "summary", "pivots", "components", "reusable_families", "interfaces"):
        if key not in manifest:
            manifest_errors.append({"error": "missing key", "key": key})
    record("manifest.fields", not manifest_errors, manifest_errors or {"components": len(manifest_names), "pivots": len(manifest["pivots"])})

    measurement_errors = []
    for key in ("stage", "units", "coordinate_system", "source", "output", "armillary", "elements", "preserved", "motion", "pbr"):
        if key not in measurements:
            measurement_errors.append({"error": "missing key", "key": key})
    if measurements["source"]["sha256"] != SOURCE_SHA256:
        measurement_errors.append({"error": "source hash"})
    record("measurements.fields", not measurement_errors, measurement_errors or {"sections": 10})

    return counts


def check_package():
    required_files = [
        "README.md",
        "TECHNICAL_REPORT.md",
        "measurements.json",
        "component_manifest.json",
        "qa/build_summary.json",
        "qa/preservation_baseline.json",
        "qa/render_stage5.json",
        "qa/render_before.json",
        "qa/motion_study.json",
    ]
    missing = [name for name in required_files if not os.path.exists(os.path.join(REVIEW, name))]
    record("package.files", not missing, missing or {"required": len(required_files)})

    render_meta_path = os.path.join(QA, "render_stage5.json")
    before_meta_path = os.path.join(QA, "render_before.json")
    render_errors = []
    if os.path.exists(render_meta_path):
        with open(render_meta_path, "r", encoding="utf-8") as handle:
            metadata = json.load(handle)
        if metadata.get("view_count") != 25 or len(metadata.get("records", [])) != 25:
            render_errors.append({"error": "stage5 view count", "value": metadata.get("view_count")})
        ids = [record["id"] for record in metadata.get("records", [])]
        if ids != ["%02d" % index for index in range(1, 26)]:
            render_errors.append({"error": "view ids", "ids": ids})
        for item in metadata.get("records", []):
            stem = os.path.basename(item["file"]).replace(".png", "")
            after = item["id"] in ("23", "24", "25")
            path = os.path.join(QA, "after", stem + ".png") if after else os.path.join(RENDERS, stem + ".png")
            if not os.path.exists(path):
                render_errors.append({"view": item["id"], "error": "missing", "path": relative(path)})
                continue
            if sha256_file(path) != item["sha256"]:
                render_errors.append({"view": item["id"], "error": "hash"})
            info = image_info(path)
            if info is None or info["size"] != [1200, 1200]:
                render_errors.append({"view": item["id"], "error": "resolution", "info": info})
    else:
        render_errors.append({"error": "missing render metadata"})
    if os.path.exists(before_meta_path):
        with open(before_meta_path, "r", encoding="utf-8") as handle:
            before = json.load(handle)
        if before.get("view_count") != 3:
            render_errors.append({"error": "before view count", "value": before.get("view_count")})
        for item in before.get("records", []):
            path = os.path.join(QA, "before", os.path.basename(item["file"]))
            if not os.path.exists(path):
                render_errors.append({"view": "before " + item["id"], "error": "missing"})
            elif sha256_file(path) != item["sha256"]:
                render_errors.append({"view": "before " + item["id"], "error": "hash"})
            elif image_info(path)["size"] != [1200, 1200]:
                render_errors.append({"view": "before " + item["id"], "error": "resolution"})
    else:
        render_errors.append({"error": "missing before metadata"})
    for stem in ("23_compare_full_front", "24_compare_three_quarter", "25_compare_bearing_detail"):
        path = os.path.join(RENDERS, stem + ".png")
        info = image_info(path)
        if info is None:
            render_errors.append({"comparison": stem, "error": "missing plate"})
        elif info["size"] != [2420, 1350]:
            render_errors.append({"comparison": stem, "error": "plate size", "info": info})
    record("package.renders", not render_errors, render_errors or {"renders": 25, "comparison_plates": 3, "before_renders": 3})

    motion_errors = []
    motion_path = os.path.join(QA, "motion_study.json")
    if not os.path.exists(motion_path):
        motion_errors.append({"error": "missing motion study"})
    else:
        with open(motion_path, "r", encoding="utf-8") as handle:
            motion = json.load(handle)
        if not motion.get("pass"):
            motion_errors.append({"error": "motion study did not pass"})
        for key in ("oblique_ring", "ecliptic_ring", "globe"):
            record_data = motion.get("records", {}).get(key, {})
            if len(record_data.get("angles_deg", [])) != 24:
                motion_errors.append({"pivot": key, "error": "angle count"})
        if motion.get("failures"):
            motion_errors.append({"error": "overlap failures", "count": len(motion["failures"])})
        criteria = motion.get("criteria", {})
        for key in ("min_gem_clearance_m", "min_mount_clearance_m", "min_trunnion_clearance_m"):
            if key not in criteria:
                motion_errors.append({"error": "missing criterion", "key": key})
    record("package.motion_study", not motion_errors, motion_errors or {
        "pivots": 3,
        "step_deg": 15,
        "angles_per_pivot": 24,
        "min_gem_clearance_m": motion["records"]["oblique_ring"]["min_gem_clearance_m"]
        if os.path.exists(motion_path) else None,
    })

    sheet_names = [
        "00_stage5_master_contact_sheet.png",
        "01_full_monument_contact_sheet.png",
        "02_armillary_contact_sheet.png",
        "03_elements_contact_sheet.png",
        "04_spatial_readability_contact_sheet.png",
        "05_before_after_contact_sheet.png",
    ]
    sheet_errors = []
    for name in sheet_names:
        path = os.path.join(SHEETS, name)
        info = image_info(path)
        if info is None:
            sheet_errors.append({"sheet": name, "error": "missing"})
        elif info["bytes"] < 10000 or min(info["size"]) < 800:
            sheet_errors.append({"sheet": name, "error": "too small", "info": info})
    record("package.contact_sheets", not sheet_errors, sheet_errors or {"sheets": len(sheet_names)})

    doc_errors = []
    for name, terms in (
        ("README.md", ("Stage 5", "PENDING", "armillary")),
        ("TECHNICAL_REPORT.md", ("Stage 5", "armillary", "VERIFIED")),
    ):
        path = os.path.join(REVIEW, name)
        if not os.path.exists(path):
            doc_errors.append({"document": name, "error": "missing"})
            continue
        text = open(path, "r", encoding="utf-8").read()
        for term in terms:
            if term.lower() not in text.lower():
                doc_errors.append({"document": name, "error": "missing term", "term": term})
    status_path = os.path.join(ROOT, "docs", "production_status.md")
    history_path = os.path.join(ROOT, "docs", "reviews", "meridian_nexus", "README.md")
    for path, term in ((status_path, "Stage 5"), (history_path, "Stage 5")):
        if not os.path.exists(path):
            doc_errors.append({"document": relative(path), "error": "missing"})
        elif term.lower() not in open(path, "r", encoding="utf-8").read().lower():
            doc_errors.append({"document": relative(path), "error": "missing term", "term": term})
    record("package.documents", not doc_errors, doc_errors or {"documents": 4})


def main():
    if os.path.abspath(bpy.data.filepath) != os.path.abspath(BLEND):
        raise RuntimeError("Open the Stage 5 blend, got %s" % bpy.data.filepath)
    if sha256_file(SOURCE) != SOURCE_SHA256:
        raise RuntimeError("Approved Stage 2 source hash changed")
    if not os.path.exists(BASELINE):
        raise RuntimeError("Missing preservation baseline")
    with open(BASELINE, "r", encoding="utf-8") as handle:
        baseline = json.load(handle)
    collection = bpy.data.collections.get(COLLECTION)
    if collection is None:
        raise RuntimeError("Missing Stage 5 collection")

    preservation = compare_preserved(baseline, set(baseline.get("temporary_materials", [])) | {
        "CTX | Fire (temporary)", "CTX | Frost (temporary)", "CTX | Nature (temporary)", "CTX | Arcane (temporary)",
    })
    measurements = build_measurements(collection, baseline, preservation)
    manifest = build_component_manifest(collection, measurements)
    write_json(os.path.join(REVIEW, "measurements.json"), measurements)
    write_json(os.path.join(REVIEW, "component_manifest.json"), manifest)
    print("WROTE", os.path.join(REVIEW, "measurements.json"), flush=True)
    print("WROTE", os.path.join(REVIEW, "component_manifest.json"), flush=True)

    counts = check_geometry(collection, baseline, measurements, manifest)
    if not GEOMETRY_ONLY:
        check_package()

    failed = [item for item in checks if not item["pass"]]
    summary = {
        "stage": 5,
        "generated": datetime.now(timezone.utc).isoformat(),
        "mode": "geometry-only" if GEOMETRY_ONLY else "full",
        "blend": {"path": relative(BLEND), "sha256": sha256_file(BLEND), "bytes": os.path.getsize(BLEND)},
        "source": {"path": relative(SOURCE), "sha256": sha256_file(SOURCE)},
        "counts": counts,
        "checks": checks,
        "failed": [item["check"] for item in failed],
        "pass": not failed,
        "limits": [
            "Headless geometry checks cannot establish visual quality or final lighting acceptance.",
            "Human visual acceptance of the Stage 5 mechanism remains PENDING.",
        ],
    }
    write_json(os.path.join(QA, "check_summary.json"), summary)
    print("CHECKS", len(checks) - len(failed), "/", len(checks), "passed", flush=True)
    if failed:
        print("STAGE5 CHECK FAIL:", ", ".join(item["check"] for item in failed), flush=True)
        sys.exit(1)
    print("STAGE5 CHECK PASS", flush=True)


if __name__ == "__main__":
    main()
