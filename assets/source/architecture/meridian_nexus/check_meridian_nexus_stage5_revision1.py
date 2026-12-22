"""Independently verify the Stage 5 revision 1 containment-orb package.

Run from the repository root:

    blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5_revision1.blend \
        --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage5_revision1.py

Add `-- --geometry-only` before the render, motion and documentation package
exists. The script never saves the .blend. It writes:

    docs/reviews/environment/stage5_revision1/qa/check_summary_revision1.json
    docs/reviews/environment/stage5_revision1/qa/measurements_revision1.json
    docs/reviews/environment/stage5_revision1/qa/component_manifest_revision1.json
"""

from __future__ import annotations

import hashlib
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
REVIEW = os.path.join(ROOT, "review", "stage5_revision1")
QA = os.path.join(REVIEW, "qa")
RENDERS = os.path.join(REVIEW, "renders")
SHEETS = os.path.join(REVIEW, "contact_sheets")
BEFORE = os.path.join(QA, "before")
BLEND = os.path.join(HERE, "meridian_nexus_stage5_revision1.blend")
SOURCE = os.path.join(HERE, "meridian_nexus_stage5.blend")
SOURCE_SHA256 = "a293c5c20f2bc5438a7a2096727df5d11f0a4bb39921609c4e1f28f335b49c98"
BASELINE = os.path.join(QA, "preservation_baseline_revision1.json")
BUILD_SUMMARY = os.path.join(QA, "build_summary_revision1.json")
MOTION = os.path.join(QA, "motion_study_revision1.json")
RENDER_METADATA = os.path.join(QA, "render_revision1.json")
BEFORE_METADATA = os.path.join(QA, "render_before_revision1.json")
COMPARISON = os.path.join(RENDERS, "14_before_after_orb_revision.png")
CONTACT_SHEET = os.path.join(SHEETS, "00_stage5_revision1_contact_sheet.png")

GEOMETRY_ONLY = "--geometry-only" in (
    sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
)

COLLECTION = "03 | Armillary mechanism (Stage 5)"
GLOBE_COLLECTION = "03a | Celestial globe (Stage 2)"
ELEMENT_ORDER = ("Fire", "Frost", "Nature", "Arcane")
ELEMENT_CENTERS = {
    "Fire": Vector((-1.202458, -0.260365, 4.683022)),
    "Frost": Vector((1.202458, 0.260365, 3.476977)),
    "Nature": Vector((-0.651755, 0.629050, 3.051971)),
    "Arcane": Vector((0.651755, -0.629050, 5.108029)),
}
ELEMENT_DIAMETER = 0.380
CORE_LIMIT = 0.160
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
ALL_ENERGY = {value for mapping in ENERGY.values() for value in mapping.values()}
OLD_OBJECTS = {
    "MN5 | Element | Fire mineral body",
    "MN5 | Element | Frost mineral body",
    "MN5 | Element | Nature mineral body",
    "MN5 | Element | Arcane mineral body",
}
OLD_MATERIALS = {
    "MN5 | Fire carnelian",
    "MN5 | Frost quartz",
    "MN5 | Nature jade",
    "MN5 | Arcane fluorite",
}
OLD_IMAGES = {
    "fire_carnelian_basecolor.png",
    "fire_carnelian_roughness.png",
    "fire_carnelian_normal.png",
    "frost_quartz_basecolor.png",
    "frost_quartz_roughness.png",
    "frost_quartz_normal.png",
    "nature_jade_basecolor.png",
    "nature_jade_roughness.png",
    "nature_jade_normal.png",
    "arcane_fluorite_basecolor.png",
    "arcane_fluorite_roughness.png",
    "arcane_fluorite_normal.png",
}
RING_BANDS = {
    "Prime": "MN5 | Ring | Prime band",
    "Oblique": "MN5 | Ring | Oblique band",
    "Ecliptic": "MN5 | Ring | Ecliptic band",
}
MOUNT_PARTS = ("claw setting", "mount shoe", "mount arm")

AFTER_VIEWS = [
    ("01", "01_element_fire", "ELEMENT CLOSE-UP | FIRE"),
    ("02", "02_element_frost", "ELEMENT CLOSE-UP | FROST"),
    ("03", "03_element_nature", "ELEMENT CLOSE-UP | NATURE"),
    ("04", "04_element_arcane", "ELEMENT CLOSE-UP | ARCANE"),
    ("05", "05_elements_group_south_east", "ELEMENTS | SOUTH-EAST GROUP"),
    ("06", "06_elements_group_north_west", "ELEMENTS | NORTH-WEST GROUP"),
    ("07", "07_armillary_three_quarter", "ARMILLARY | THREE-QUARTER"),
    ("08", "08_armillary_front", "ARMILLARY | FRONT"),
    ("09", "09_armillary_rear", "ARMILLARY | REAR"),
    ("10", "10_armillary_mechanical_detail", "ARMILLARY | MECHANICAL INTEGRATION"),
    ("11", "11_monument_front", "MONUMENT | FRONT"),
    ("12", "12_monument_three_quarter", "MONUMENT | THREE-QUARTER"),
    ("13", "13_hall_context", "MONUMENT | HALL CONTEXT"),
]
BEFORE_VIEWS = [
    ("B01", "before_armillary_three_quarter", "BEFORE | ARMILLARY THREE-QUARTER"),
    ("B02", "before_element_fire", "BEFORE | FIRE MINERAL BODY"),
]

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
    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]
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
        "diffuse_color": jsonable(material.diffuse_color),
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


def material_matches(expected, current):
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


def capture_object_row(obj):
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
    return row


def compare_preserved(baseline):
    object_errors = []
    object_pass = []
    for name, expected in baseline["objects"].items():
        if name in OLD_OBJECTS:
            continue
        obj = bpy.data.objects.get(name)
        if obj is None:
            object_errors.append({"object": name, "error": "missing"})
            continue
        if obj.type != expected["type"]:
            object_errors.append({"object": name, "error": "type"})
            continue
        current = capture_object_row(obj)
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
        if name in OLD_MATERIALS:
            continue
        material = bpy.data.materials.get(name)
        if material is None:
            material_errors.append({"material": name, "error": "missing"})
            continue
        matches, ignored = material_matches(expected, material_definition(material))
        if not matches:
            material_errors.append({"material": name, "error": "definition"})
        migrated_sockets.extend(ignored)

    image_errors = []
    missing_unused = []
    for name, expected in baseline["images"].items():
        if name in OLD_IMAGES:
            continue
        image = bpy.data.images.get(name)
        if image is None:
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
        "objects_compared": len(baseline["objects"]) - len(OLD_OBJECTS),
        "objects_passed": len(object_pass),
        "object_errors": object_errors,
        "materials_compared": len(baseline["materials"]) - len(OLD_MATERIALS),
        "material_errors": material_errors,
        "images_compared": len(baseline["images"]) - len(OLD_IMAGES),
        "image_errors": image_errors,
        "unused_images_not_saved": missing_unused,
        "migrated_socket_values": sorted(set(migrated_sockets)),
        "pass": not object_errors and not material_errors and not image_errors,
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


def world_bbox(objects):
    points = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        points.extend(obj.matrix_world @ vertex.co for vertex in obj.data.vertices)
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


def object_ray_visibility(obj):
    return {
        "camera": bool(obj.visible_camera),
        "diffuse": bool(obj.visible_diffuse),
        "glossy": bool(obj.visible_glossy),
        "transmission": bool(obj.visible_transmission),
        "shadow": bool(obj.visible_shadow),
    }


def principled(material):
    if material is None or not material.use_nodes or material.node_tree is None:
        return None
    for node in material.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            return node
    return None


def image_info(path):
    if not os.path.exists(path):
        return None
    with Image.open(path) as image:
        return {
            "path": os.path.relpath(path, ROOT),
            "size": list(image.size),
            "mode": image.mode,
            "bytes": os.path.getsize(path),
            "sha256": sha256_file(path),
        }


def load_json(path):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(jsonable(payload), handle, indent=2)
    print("WROTE", os.path.relpath(path, ROOT), flush=True)


def build_element_records():
    collection = bpy.data.collections.get(COLLECTION)
    if collection is None:
        raise RuntimeError("Missing Stage 5 collection")
    globe_meshes = [
        obj
        for obj in bpy.data.collections[GLOBE_COLLECTION].objects
        if obj.type == "MESH"
    ]
    collection_meshes = [obj for obj in collection.objects if obj.type == "MESH"]
    rows = {}
    for name in ELEMENT_ORDER:
        center = ELEMENT_CENTERS[name]
        shell = bpy.data.objects.get("MN5R | Element | %s containment shell" % name)
        core = bpy.data.objects.get("MN5R | Element | %s elemental core" % name)
        pivot = bpy.data.objects.get("MN5 | Element | %s | Fixed pivot" % name)
        if shell is None or core is None or pivot is None:
            raise RuntimeError("Missing revision objects for %s" % name)
        shell_bbox = world_bbox([shell])
        core_max_radius = max(
            ((core.matrix_world @ vertex.co) - center).length for vertex in core.data.vertices
        )
        core_shell_gap = min_distance(core, shell)
        band_distances = {
            band: round(min_distance(shell, bpy.data.objects[obj_name]), 6)
            for band, obj_name in RING_BANDS.items()
        }
        mount_objects = {
            part: bpy.data.objects["MN5 | Element | %s %s" % (name, part)]
            for part in MOUNT_PARTS
        }
        mount_overlaps = {
            part: overlap_count(shell, obj)
            for part, obj in mount_objects.items()
        }
        forbidden = []
        allowed_names = {"MN5R | Element | %s containment shell" % name}
        allowed_names.update(obj.name for obj in mount_objects.values())
        for other in collection_meshes + globe_meshes:
            if other.name in allowed_names:
                continue
            count = overlap_count(shell, other)
            if count:
                forbidden.append({"object": other.name, "triangles": count})
        core_forbidden = []
        for other in collection_meshes + globe_meshes:
            if other.name == core.name:
                continue
            count = overlap_count(core, other)
            if count:
                core_forbidden.append({"object": other.name, "triangles": count})
        rows[name] = {
            "center_world_m": [round(float(value), 8) for value in center],
            "center_error_m": round((shell.matrix_world.translation - center).length, 8),
            "core_center_error_m": round((core.matrix_world.translation - center).length, 8),
            "parent": shell.parent.name if shell.parent else None,
            "core_parent": core.parent.name if core.parent else None,
            "fixed_pivot": pivot.name,
            "shell": {
                "name": shell.name,
                "type": shell.type,
                "diameter_m": shell_bbox["size"],
                "bbox": shell_bbox,
                "materials": object_materials(shell),
                "ray_visibility": object_ray_visibility(shell),
                "topology": topology(shell),
                "animation": shell.animation_data is not None,
                "particles": bool(shell.particle_systems),
                "mesh": mesh_stats(shell),
            },
            "core": {
                "name": core.name,
                "type": core.type,
                "max_radius_m": round(core_max_radius, 8),
                "materials": object_materials(core),
                "ray_visibility": object_ray_visibility(core),
                "topology": topology(core),
                "animation": core.animation_data is not None,
                "particles": bool(core.particle_systems),
                "mesh": mesh_stats(core),
                "custom": {
                    key: jsonable(core[key]) for key in core.keys() if key != "_RNA_UI"
                },
            },
            "core_shell_gap_m": round(core_shell_gap, 8),
            "shell_to_bands_m": band_distances,
            "mount_overlaps": mount_overlaps,
            "forbidden_overlaps": forbidden,
            "core_forbidden_overlaps": core_forbidden,
        }
    return rows


def check_geometry(baseline, build_summary):
    collection = bpy.data.collections.get(COLLECTION)
    record(
        "source.hash",
        sha256_file(SOURCE) == SOURCE_SHA256,
        {"source": os.path.relpath(SOURCE, ROOT), "sha256": sha256_file(SOURCE)},
    )
    record(
        "build.summary",
        build_summary is not None
        and build_summary.get("source_sha256") == SOURCE_SHA256
        and all(item.get("pass") for item in build_summary.get("checks", []))
        and build_summary.get("preservation", {}).get("pass") is True,
        {
            "path": os.path.relpath(BUILD_SUMMARY, ROOT),
            "checks": len(build_summary.get("checks", [])) if build_summary else 0,
            "source_sha256": build_summary.get("source_sha256") if build_summary else None,
        },
    )

    preservation = compare_preserved(baseline)
    record(
        "preservation.fingerprints",
        preservation["pass"],
        preservation,
    )

    old_present = {
        "objects": sorted(name for name in OLD_OBJECTS if bpy.data.objects.get(name)),
        "materials": sorted(name for name in OLD_MATERIALS if bpy.data.materials.get(name)),
        "images": sorted(name for name in OLD_IMAGES if bpy.data.images.get(name)),
    }
    record(
        "old_bodies.removed",
        not any(old_present.values()),
        old_present or {"removed": sorted(OLD_OBJECTS | OLD_MATERIALS | OLD_IMAGES)},
    )

    elements = build_element_records()

    counts = {
        "collection_objects": len(collection.objects),
        "collection_meshes": len([obj for obj in collection.objects if obj.type == "MESH"]),
        "collection_empties": len([obj for obj in collection.objects if obj.type == "EMPTY"]),
        "new_shells": len(
            [obj for obj in bpy.data.objects if obj.name.startswith("MN5R | Element |") and obj.name.endswith("containment shell")]
        ),
        "new_cores": len(
            [obj for obj in bpy.data.objects if obj.name.startswith("MN5R | Element |") and obj.name.endswith("elemental core")]
        ),
    }
    record(
        "revision.counts",
        counts["new_shells"] == 4
        and counts["new_cores"] == 4
        and counts["collection_objects"] == 53
        and counts["collection_meshes"] == 45
        and counts["collection_empties"] == 8,
        counts,
    )

    center_errors = []
    parent_errors = []
    shell_errors = []
    core_errors = []
    mount_errors = []
    topology_errors = []
    visibility_errors = []
    material_errors = []
    for name, row in elements.items():
        if row["center_error_m"] > 1e-6 or row["core_center_error_m"] > 1e-6:
            center_errors.append({"element": name, "shell": row["center_error_m"], "core": row["core_center_error_m"]})
        if row["parent"] != row["fixed_pivot"] or row["core_parent"] != row["fixed_pivot"]:
            parent_errors.append({"element": name, "shell": row["parent"], "core": row["core_parent"], "expected": row["fixed_pivot"]})
        for axis, value in enumerate(row["shell"]["diameter_m"]):
            if abs(value - ELEMENT_DIAMETER) > 0.001:
                shell_errors.append({"element": name, "axis": axis, "diameter_m": value})
        if row["core"]["max_radius_m"] > CORE_LIMIT + 1e-5:
            core_errors.append({"element": name, "error": "envelope", "max_radius_m": row["core"]["max_radius_m"]})
        if row["core_shell_gap_m"] < 0.020:
            core_errors.append({"element": name, "error": "shell gap", "gap_m": row["core_shell_gap_m"]})
        for part, count in row["mount_overlaps"].items():
            if part == "claw setting" and count <= 0:
                mount_errors.append({"element": name, "part": part, "error": "shell not seated"})
            if part not in MOUNT_PARTS and count:
                mount_errors.append({"element": name, "part": part, "error": "unexpected mount overlap"})
        if row["forbidden_overlaps"] or row["core_forbidden_overlaps"]:
            mount_errors.append(
                {
                    "element": name,
                    "shell_forbidden": row["forbidden_overlaps"],
                    "core_forbidden": row["core_forbidden_overlaps"],
                }
            )
        for part in ("shell", "core"):
            topo = row[part]["topology"]
            if any(topo.values()):
                topology_errors.append({"element": name, "part": part, "topology": topo})
            if row[part]["animation"] or row[part]["particles"]:
                topology_errors.append({"element": name, "part": part, "error": "animation or particles"})
        shell_vis = row["shell"]["ray_visibility"]
        core_vis = row["core"]["ray_visibility"]
        if not (
            shell_vis["camera"]
            and shell_vis["diffuse"]
            and shell_vis["glossy"]
            and shell_vis["transmission"]
            and shell_vis["shadow"]
        ):
            visibility_errors.append({"element": name, "part": "shell", "visibility": shell_vis})
        if not (
            core_vis["camera"]
            and not core_vis["diffuse"]
            and core_vis["glossy"]
            and core_vis["transmission"]
            and not core_vis["shadow"]
        ):
            visibility_errors.append({"element": name, "part": "core", "visibility": core_vis})
        if row["shell"]["materials"] != [GLASS]:
            material_errors.append({"element": name, "part": "shell", "materials": row["shell"]["materials"]})
        core_materials = set(row["core"]["materials"])
        if not core_materials.issubset(set(ENERGY[name].values())) or None in core_materials:
            material_errors.append({"element": name, "part": "core", "materials": row["core"]["materials"]})
        if row["center_error_m"] <= 1e-6:
            pass

    record("elements.centers", not center_errors, center_errors or {name: elements[name]["center_world_m"] for name in ELEMENT_ORDER})
    record("elements.parenting", not parent_errors, parent_errors or {name: elements[name]["fixed_pivot"] for name in ELEMENT_ORDER})
    record("elements.shell_geometry", not shell_errors, shell_errors or {"diameter_m": ELEMENT_DIAMETER, "count": 4})
    record(
        "elements.core_envelope",
        not core_errors,
        core_errors or {name: {"max_radius_m": elements[name]["core"]["max_radius_m"], "core_shell_gap_m": elements[name]["core_shell_gap_m"]} for name in ELEMENT_ORDER},
    )
    record(
        "elements.mount_engagement",
        not mount_errors,
        mount_errors or {
            name: {
                "overlaps": elements[name]["mount_overlaps"],
                "forbidden": elements[name]["forbidden_overlaps"],
                "core_forbidden": elements[name]["core_forbidden_overlaps"],
            }
            for name in ELEMENT_ORDER
        },
    )
    record("elements.topology_static", not topology_errors, topology_errors or {"meshes": 8})
    record("elements.ray_visibility", not visibility_errors, visibility_errors or {"shells": 4, "cores": 4})
    record("elements.materials", not material_errors, material_errors or {"glass": GLASS, "energy_materials": len(ALL_ENERGY)})

    glass = bpy.data.materials.get(GLASS)
    shader = principled(glass)
    glass_errors = []
    if shader is None:
        glass_errors.append({"error": "missing principled shader"})
    else:
        if float(shader.inputs["Transmission Weight"].default_value) < 0.95:
            glass_errors.append({"error": "transmission"})
        if abs(float(shader.inputs["Roughness"].default_value) - 0.06) > 1e-5:
            glass_errors.append({"error": "roughness"})
        if abs(float(shader.inputs["IOR"].default_value) - 1.08) > 1e-5:
            glass_errors.append({"error": "ior"})
        if abs(float(shader.inputs["Specular IOR Level"].default_value) - 0.30) > 1e-5:
            glass_errors.append({"error": "specular"})
        if not bool(shader.inputs["Thin Wall"].default_value):
            glass_errors.append({"error": "thin wall"})
        if float(shader.inputs["Emission Strength"].default_value) != 0.0:
            glass_errors.append({"error": "emission"})
    record("materials.glass", not glass_errors, glass_errors or {"material": GLASS})

    energy_errors = []
    image_texture_errors = []
    for name in sorted(ALL_ENERGY):
        material = bpy.data.materials.get(name)
        if material is None:
            energy_errors.append({"material": name, "error": "missing"})
            continue
        shader = principled(material)
        if shader is None:
            energy_errors.append({"material": name, "error": "missing principled"})
            continue
        if material.get("static_emission") is not True:
            energy_errors.append({"material": name, "error": "not static"})
        if material.get("active_emission") is not True:
            energy_errors.append({"material": name, "error": "inactive"})
        if material.get("emission_policy") != "camera_transmission_glossy_only":
            energy_errors.append({"material": name, "error": "policy"})
        if float(material.get("emission_strength", 0.0)) <= 0.0:
            energy_errors.append({"material": name, "error": "zero strength"})
        if material.node_tree.animation_data is not None:
            energy_errors.append({"material": name, "error": "animated node tree"})
        for node in material.node_tree.nodes:
            if node.type == "TEX_IMAGE":
                image_texture_errors.append({"material": name, "node": node.name})
    record("materials.energy", not energy_errors, energy_errors or {"materials": len(ALL_ENERGY)})
    record("materials.energy_no_image_textures", not image_texture_errors, image_texture_errors or {"materials": len(ALL_ENERGY)})

    channel_rows = {}
    for name, key in (("Fire", "heart"), ("Frost", "crystal"), ("Nature", "leaf"), ("Arcane", "filament")):
        material = bpy.data.materials[ENERGY[name][key]]
        channel_rows[name] = jsonable(material.get("emission_color"))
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

    return elements, counts


def check_motion():
    motion = load_json(MOTION)
    if motion is None:
        record("motion.study", False, {"path": os.path.relpath(MOTION, ROOT), "error": "missing"})
        return
    record(
        "motion.study",
        motion.get("pass") is True,
        {
            "path": os.path.relpath(MOTION, ROOT),
            "pass": motion.get("pass"),
            "step_deg": motion.get("step_deg"),
            "minimums": motion.get("minimums"),
        },
    )


def check_renders():
    metadata = load_json(RENDER_METADATA)
    if metadata is None:
        record("package.renders", False, {"path": os.path.relpath(RENDER_METADATA, ROOT), "error": "missing"})
        return
    records = {record_row["file"].split("/")[-1].replace(".png", ""): record_row for record_row in metadata.get("records", [])}
    errors = []
    for view_id, stem, label in AFTER_VIEWS:
        path = os.path.join(RENDERS, stem + ".png")
        info = image_info(path)
        if info is None:
            errors.append({"view": stem, "error": "missing"})
            continue
        if info["size"] != [1200, 1200]:
            errors.append({"view": stem, "error": "resolution", "size": info["size"]})
        row = records.get(stem)
        if row is None:
            errors.append({"view": stem, "error": "metadata missing"})
            continue
        if row.get("samples") != 48:
            errors.append({"view": stem, "error": "samples", "samples": row.get("samples")})
        if row.get("sha256") != info["sha256"]:
            errors.append({"view": stem, "error": "sha256"})
    record(
        "package.renders",
        not errors,
        errors or {"renders": len(AFTER_VIEWS), "resolution": [1200, 1200], "samples": 48},
    )

    before_metadata = load_json(BEFORE_METADATA)
    before_records = {}
    if before_metadata:
        before_records = {
            record_row["file"].split("/")[-1].replace(".png", ""): record_row
            for record_row in before_metadata.get("records", [])
        }
    before_errors = []
    for view_id, stem, label in BEFORE_VIEWS:
        info = image_info(os.path.join(BEFORE, stem + ".png"))
        if info is None:
            before_errors.append({"view": stem, "error": "missing"})
            continue
        if info["size"] != [1200, 1200]:
            before_errors.append({"view": stem, "error": "resolution", "size": info["size"]})
        row = before_records.get(stem)
        if row is None:
            before_errors.append({"view": stem, "error": "metadata missing"})
        elif row.get("sha256") != info["sha256"]:
            before_errors.append({"view": stem, "error": "sha256"})
    record(
        "package.before_renders",
        not before_errors,
        before_errors or {"renders": len(BEFORE_VIEWS), "resolution": [1200, 1200]},
    )

    comparison = image_info(COMPARISON)
    record(
        "package.comparison",
        comparison is not None and min(comparison["size"]) >= 1200,
        comparison or {"path": os.path.relpath(COMPARISON, ROOT), "error": "missing"},
    )
    sheet = image_info(CONTACT_SHEET)
    record(
        "package.contact_sheet",
        sheet is not None and min(sheet["size"]) >= 1200,
        sheet or {"path": os.path.relpath(CONTACT_SHEET, ROOT), "error": "missing"},
    )


def check_documents():
    required = [
        os.path.join(REVIEW, "README.md"),
        os.path.join(ROOT, "docs", "production_status.md"),
        os.path.join(ROOT, "docs", "reviews", "meridian_nexus", "README.md"),
    ]
    missing = [path for path in required if not os.path.exists(path)]
    record("package.documents", not missing, missing or {"documents": [os.path.relpath(path, ROOT) for path in required]})
    if missing:
        return
    revision_readme = open(required[0], "r", encoding="utf-8").read()
    production = open(required[1], "r", encoding="utf-8").read()
    review_readme = open(required[2], "r", encoding="utf-8").read()
    checks = {
        "revision_readme_pending": "PENDING" in revision_readme,
        "revision_readme_not_authorized": "NOT AUTHORIZED" in revision_readme,
        "revision_readme_query": "not decorative stones" in revision_readme,
        "production_stage5_revision1": "stage5_revision1" in production,
        "production_pending": "PENDING" in production,
        "review_stage5_revision1": "stage5_revision1" in review_readme,
        "review_armillary_approved": "armillary" in review_readme.lower() and "APPROVED" in review_readme,
    }
    record("package.document_content", all(checks.values()), checks)


def check_package():
    check_motion()
    check_renders()
    check_documents()


def main():
    if os.path.abspath(bpy.data.filepath) != os.path.abspath(BLEND):
        raise RuntimeError("Open the revision 1 blend, got %s" % bpy.data.filepath)
    if sha256_file(SOURCE) != SOURCE_SHA256:
        raise RuntimeError("Stage 5 source hash changed")
    baseline = load_json(BASELINE)
    if baseline is None:
        raise RuntimeError("Missing preservation baseline")
    build_summary = load_json(BUILD_SUMMARY)
    elements, counts = check_geometry(baseline, build_summary)

    measurements = {
        "stage": 5,
        "revision": 1,
        "generated": datetime.now(timezone.utc).isoformat(),
        "blend": {
            "path": os.path.relpath(BLEND, ROOT),
            "sha256": sha256_file(BLEND),
            "bytes": os.path.getsize(BLEND),
        },
        "source": {
            "path": os.path.relpath(SOURCE, ROOT),
            "sha256": sha256_file(SOURCE),
        },
        "collection": COLLECTION,
        "counts": counts,
        "elements": elements,
        "rings": RING_BANDS,
        "limits": [
            "Headless geometry and package checks cannot establish visual quality or human acceptance.",
            "The glass is a single thin-walled surface, not a modelled wall thickness.",
            "Emission is static and hidden from diffuse and shadow rays; it is a review-presentation choice, not exported game lighting.",
        ],
    }
    manifest = {
        "stage": 5,
        "revision": 1,
        "blend": measurements["blend"],
        "source": measurements["source"],
        "collection": COLLECTION,
        "summary": counts,
        "elements": [
            {
                "name": name,
                "center_world_m": elements[name]["center_world_m"],
                "fixed_pivot": elements[name]["fixed_pivot"],
                "shell": elements[name]["shell"]["name"],
                "core": elements[name]["core"]["name"],
                "mounts": {
                    part: "MN5 | Element | %s %s" % (name, part) for part in MOUNT_PARTS
                },
                "core_max_radius_m": elements[name]["core"]["max_radius_m"],
                "core_shell_gap_m": elements[name]["core_shell_gap_m"],
            }
            for name in ELEMENT_ORDER
        ],
        "render_views": [
            {"id": view_id, "file": "renders/%s.png" % stem, "label": label}
            for view_id, stem, label in AFTER_VIEWS
        ],
        "limits": [
            "This manifest describes the review revision only; it is not a production export manifest.",
            "No bloom, particles, animation or lighting changes are included.",
        ],
    }
    write_json(os.path.join(QA, "measurements_revision1.json"), measurements)
    write_json(os.path.join(QA, "component_manifest_revision1.json"), manifest)

    if not GEOMETRY_ONLY:
        check_package()

    failed = [item for item in checks if not item["pass"]]
    summary = {
        "stage": 5,
        "revision": 1,
        "generated": datetime.now(timezone.utc).isoformat(),
        "mode": "geometry-only" if GEOMETRY_ONLY else "full",
        "blend": measurements["blend"],
        "source": measurements["source"],
        "counts": counts,
        "checks": checks,
        "failed": [item["check"] for item in failed],
        "pass": not failed,
        "limits": measurements["limits"],
    }
    write_json(os.path.join(QA, "check_summary_revision1.json"), summary)
    print("CHECKS", len(checks) - len(failed), "/", len(checks), "passed", flush=True)
    if failed:
        print("STAGE5 REVISION1 CHECK FAIL:", ", ".join(item["check"] for item in failed), flush=True)
        sys.exit(1)
    print("STAGE5 REVISION1 CHECK PASS", flush=True)


if __name__ == "__main__":
    main()
