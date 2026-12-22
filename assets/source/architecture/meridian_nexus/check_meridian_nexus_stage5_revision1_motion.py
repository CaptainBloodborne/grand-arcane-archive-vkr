"""Sweep the Stage 5 revision 1 armillary pivots and verify clearances.

Run against the revision blend:

    blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5_revision1.blend \
        --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage5_revision1_motion.py

The script does not modify or save the .blend. It rotates the oblique ring,
the ecliptic ring and the globe in 15 degree increments, rebuilds the evaluated
moving geometry at each step and checks triangle overlap plus worst-case
distance to the four containment shells, their energy cores and the mount
shoes/arms. It writes:

    docs/reviews/environment/stage5_revision1/qa/motion_study_revision1.json
"""

from __future__ import annotations

import json
import math
import os
import sys
from datetime import datetime, timezone

import bpy
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
QA = os.path.join(ROOT, "review", "stage5_revision1", "qa")
BLEND = os.path.join(HERE, "meridian_nexus_stage5_revision1.blend")
COLLECTION = "03 | Armillary mechanism (Stage 5)"
GLOBE_COLLECTION = "03a | Celestial globe (Stage 2)"
STEP_DEG = 15.0
ANGLES = [round(index * STEP_DEG, 6) for index in range(int(360 / STEP_DEG))]
ELEMENTS = ("Fire", "Frost", "Nature", "Arcane")
MOUNT_PARTS = ("mount shoe", "mount arm")

BODY_LIMIT = 0.010
MOUNT_LIMIT = 0.005
TRUNNION_LIMIT = 0.0035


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


def tree_and_vertices(objects):
    vertices = []
    triangles = []
    for obj in objects:
        object_vertices, object_triangles = evaluated_geometry(obj)
        offset = len(vertices)
        vertices.extend(object_vertices)
        triangles.extend(tuple(offset + index for index in triangle) for triangle in object_triangles)
    if not triangles:
        return None, vertices
    return BVHTree.FromPolygons(vertices, triangles, all_triangles=True), vertices


def nearest_distance(tree, points):
    if tree is None:
        return None
    best = None
    for point in points:
        hit = tree.find_nearest(point)
        if hit[0] is None:
            continue
        distance = hit[3]
        if best is None or distance < best:
            best = distance
    return best


def bidirectional_clearance(tree_a, vertices_a, tree_b, vertices_b):
    values = []
    for distance in (
        nearest_distance(tree_a, vertices_b),
        nearest_distance(tree_b, vertices_a),
    ):
        if distance is not None:
            values.append(distance)
    if not values:
        return None
    return min(values)


def descendants(pivot):
    result = []
    stack = list(pivot.children)
    while stack:
        obj = stack.pop()
        result.append(obj)
        stack.extend(obj.children)
    return result


def sorted_meshes(objects):
    return sorted((obj for obj in objects if obj.type == "MESH"), key=lambda obj: obj.name)


def base_rotation(pivot):
    """Authored local rotation that orients the pivot (local Z = ring normal)."""
    return pivot.matrix_basis.to_quaternion()


def rotate(pivot, base, angle_deg):
    """Spin about the pivot's authored local Z without changing its basis."""
    pivot.rotation_mode = "QUATERNION"
    pivot.rotation_quaternion = base @ Quaternion((0.0, 0.0, 1.0), math.radians(angle_deg))
    bpy.context.view_layer.update()


def main():
    if not os.path.exists(BLEND) or os.path.abspath(bpy.data.filepath) != os.path.abspath(BLEND):
        raise RuntimeError("Open the revision 1 blend, got %s" % bpy.data.filepath)
    collection = bpy.data.collections[COLLECTION]
    stage5_meshes = sorted_meshes(collection.objects)
    globe_meshes = sorted_meshes(bpy.data.collections[GLOBE_COLLECTION].objects)
    records = {}
    failures = []

    body_objects = [
        bpy.data.objects["MN5R | Element | %s %s" % (name, part)]
        for name in ELEMENTS
        for part in ("containment shell", "elemental core")
    ]
    mount_objects = [
        bpy.data.objects["MN5 | Element | %s %s" % (name, part)]
        for name in ELEMENTS
        for part in MOUNT_PARTS
    ]
    body_trees = {obj.name: tree_and_vertices([obj]) for obj in body_objects}
    mount_trees = {obj.name: tree_and_vertices([obj]) for obj in mount_objects}

    moving_pivots = {
        "oblique_ring": bpy.data.objects["MN5 | Pivot | Oblique ring"],
        "ecliptic_ring": bpy.data.objects["MN5 | Pivot | Ecliptic ring"],
    }
    for key, pivot in moving_pivots.items():
        moving = descendants(pivot)
        moving_set = set(moving)
        static = [obj for obj in stage5_meshes if obj not in moving_set] + globe_meshes
        static_trees = {obj.name: tree_and_vertices([obj]) for obj in static}
        rows = []
        previous_mode = pivot.rotation_mode
        previous_quaternion = pivot.rotation_quaternion.copy()
        base = base_rotation(pivot)
        for angle in ANGLES:
            rotate(pivot, base, angle)
            moving_tree, moving_vertices = tree_and_vertices(moving)
            overlap_errors = []
            overlap_counts = {}
            for name, (static_tree, _) in static_trees.items():
                count = len(moving_tree.overlap(static_tree)) if static_tree else 0
                overlap_counts[name] = count
                if count:
                    overlap_errors.append({"object": name, "triangles": count})
            body_clearance = {}
            for obj in body_objects:
                tree, body_vertices = body_trees[obj.name]
                distance = bidirectional_clearance(
                    tree, body_vertices, moving_tree, moving_vertices
                )
                body_clearance[obj.name] = round(distance, 6) if distance is not None else None
            mount_clearance = {}
            for obj in mount_objects:
                tree, mount_vertices = mount_trees[obj.name]
                distance = bidirectional_clearance(
                    tree, mount_vertices, moving_tree, moving_vertices
                )
                mount_clearance[obj.name] = round(distance, 6) if distance is not None else None
            row = {
                "angle_deg": angle,
                "overlap_errors": overlap_errors,
                "non_zero_overlap_objects": {name: count for name, count in overlap_counts.items() if count},
                "body_clearance_m": body_clearance,
                "mount_clearance_m": mount_clearance,
            }
            rows.append(row)
            if overlap_errors:
                failures.append({"pivot": key, "angle_deg": angle, "overlap_errors": overlap_errors})
        pivot.rotation_mode = previous_mode
        pivot.rotation_quaternion = previous_quaternion
        bpy.context.view_layer.update()
        all_body = [value for row in rows for value in row["body_clearance_m"].values() if value is not None]
        all_mount = [value for row in rows for value in row["mount_clearance_m"].values() if value is not None]
        records[key] = {
            "pivot": pivot.name,
            "axis": "LOCAL_Z",
            "angles_deg": ANGLES,
            "min_body_clearance_m": min(all_body),
            "min_mount_clearance_m": min(all_mount),
            "max_overlap_triangles": max(
                (count for row in rows for count in row["non_zero_overlap_objects"].values()), default=0
            ),
            "rows": rows,
        }

    globe_pivot = bpy.data.objects["GlobePivot"]
    globe_descendants = descendants(globe_pivot)
    globe_rows = []
    previous_mode = globe_pivot.rotation_mode
    previous_quaternion = globe_pivot.rotation_quaternion.copy()
    base = base_rotation(globe_pivot)
    trunnions = [
        bpy.data.objects["MN5 | Spindle | South trunnion"],
        bpy.data.objects["MN5 | Spindle | North trunnion"],
    ]
    trunnion_trees = {obj.name: tree_and_vertices([obj]) for obj in trunnions}
    stage5_trees = {obj.name: tree_and_vertices([obj]) for obj in stage5_meshes}
    for angle in ANGLES:
        rotate(globe_pivot, base, angle)
        globe_tree, globe_vertices = tree_and_vertices(globe_descendants)
        overlap_errors = []
        for name, (static_tree, _) in stage5_trees.items():
            count = len(globe_tree.overlap(static_tree)) if static_tree else 0
            if count:
                overlap_errors.append({"object": name, "triangles": count})
        clearances = {}
        for obj in trunnions:
            tree, _ = trunnion_trees[obj.name]
            clearances[obj.name] = round(nearest_distance(tree, globe_vertices), 6)
        row = {
            "angle_deg": angle,
            "overlap_errors": overlap_errors,
            "trunnion_clearance_m": clearances,
        }
        globe_rows.append(row)
        if overlap_errors:
            failures.append({"pivot": "globe", "angle_deg": angle, "overlap_errors": overlap_errors})
    globe_pivot.rotation_mode = previous_mode
    globe_pivot.rotation_quaternion = previous_quaternion
    bpy.context.view_layer.update()
    all_trunnion = [value for row in globe_rows for value in row["trunnion_clearance_m"].values()]
    records["globe"] = {
        "pivot": globe_pivot.name,
        "axis": "LOCAL_Z",
        "angles_deg": ANGLES,
        "min_trunnion_clearance_m": min(all_trunnion),
        "max_overlap_triangles": max(
            (error["triangles"] for row in globe_rows for error in row["overlap_errors"]), default=0
        ),
        "rows": globe_rows,
    }

    clearance_ok = all(
        record["min_body_clearance_m"] >= BODY_LIMIT
        and record["min_mount_clearance_m"] >= MOUNT_LIMIT
        for key, record in records.items()
        if key in ("oblique_ring", "ecliptic_ring")
    )
    trunnion_ok = records["globe"]["min_trunnion_clearance_m"] >= TRUNNION_LIMIT
    minimums = {
        "body_clearance_m": min(
            record["min_body_clearance_m"] for key, record in records.items() if key != "globe"
        ),
        "mount_clearance_m": min(
            record["min_mount_clearance_m"] for key, record in records.items() if key != "globe"
        ),
        "trunnion_clearance_m": records["globe"]["min_trunnion_clearance_m"],
    }
    payload = {
        "schema": "meridian_nexus_stage5_revision1_motion_study_v1",
        "stage": 5,
        "revision": 1,
        "generated": datetime.now(timezone.utc).isoformat(),
        "blend": {"path": os.path.relpath(BLEND, ROOT).replace(os.sep, "/")},
        "method": {
            "step_deg": STEP_DEG,
            "angles": ANGLES,
            "moving_parts": "pivot descendants, evaluated mesh at each step",
            "overlap": "BVHTree triangle-pair overlap against every static Stage 5 mesh and the preserved globe",
            "distance": "bidirectional nearest-surface sample",
            "excluded": "claw settings, because the shells are seated in them by design",
            "restored_rotation": True,
        },
        "criteria": {
            "max_overlap_triangles": 0,
            "body_clearance_m": BODY_LIMIT,
            "mount_clearance_m": MOUNT_LIMIT,
            "trunnion_clearance_m": TRUNNION_LIMIT,
        },
        "step_deg": STEP_DEG,
        "minimums": minimums,
        "records": records,
        "failures": failures,
        "pass": not failures and clearance_ok and trunnion_ok,
        "limits": [
            "The sweep proves sampled positions at 15 degree steps, not continuous motion.",
            "Rotational symmetry of each band makes the sampled envelope representative, but the discrete graduation and key geometry is only sampled at these steps.",
            "Claw settings are intentionally embedded in the shells and are excluded from the clearance threshold.",
        ],
    }
    os.makedirs(QA, exist_ok=True)
    path = os.path.join(QA, "motion_study_revision1.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=1)
    print("WROTE", path, flush=True)
    for key, record in records.items():
        if key == "globe":
            print(
                "MOTION", key, "min_trunnion_m", record["min_trunnion_clearance_m"],
                "max_overlap", record["max_overlap_triangles"], flush=True,
            )
        else:
            print(
                "MOTION", key, "min_body_m", record["min_body_clearance_m"],
                "min_mount_m", record["min_mount_clearance_m"],
                "max_overlap", record["max_overlap_triangles"], flush=True,
            )
    if failures:
        print("MOTION FAIL", json.dumps(failures[:3]), flush=True)
        sys.exit(1)
    if not payload["pass"]:
        print("MOTION FAIL clearance thresholds", flush=True)
        sys.exit(1)
    print("MOTION PASS", flush=True)


if __name__ == "__main__":
    main()
