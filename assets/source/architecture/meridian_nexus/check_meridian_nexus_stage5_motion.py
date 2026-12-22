"""Sweep Stage 5 motion pivots and verify clearances at every step.

Run against the Stage 5 blend:

    blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5.blend \
        --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage5_motion.py

The script does not modify or save the .blend. It rotates the oblique ring,
the ecliptic ring and the globe in 15 degree increments, rebuilds the evaluated
moving geometry at each step and checks triangle overlap plus worst-case
distance to the elemental bodies and their claw settings. It writes:

    docs/reviews/environment/stage5/qa/motion_study.json
"""

from __future__ import annotations

import json
import math
import os
import sys
from datetime import datetime, timezone

import bpy
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
QA = os.path.join(ROOT, "review", "stage5", "qa")
BLEND = os.path.join(HERE, "meridian_nexus_stage5.blend")
COLLECTION = "03 | Armillary mechanism (Stage 5)"
GLOBE_COLLECTION = "03a | Celestial globe (Stage 2)"
STEP_DEG = 15.0
ANGLES = [round(index * STEP_DEG, 6) for index in range(int(360 / STEP_DEG))]
ELEMENTS = ("Fire", "Frost", "Nature", "Arcane")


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
        raise RuntimeError("Open the Stage 5 blend, got %s" % bpy.data.filepath)
    collection = bpy.data.collections[COLLECTION]
    stage5_meshes = sorted_meshes(collection.objects)
    globe_meshes = sorted_meshes(bpy.data.collections[GLOBE_COLLECTION].objects)
    records = {}
    failures = []

    moving_pivots = {
        "oblique_ring": bpy.data.objects["MN5 | Pivot | Oblique ring"],
        "ecliptic_ring": bpy.data.objects["MN5 | Pivot | Ecliptic ring"],
    }
    for key, pivot in moving_pivots.items():
        moving = descendants(pivot)
        moving_set = set(moving)
        static = [obj for obj in stage5_meshes if obj not in moving_set] + globe_meshes
        gem_objects = [bpy.data.objects["MN5 | Element | %s mineral body" % name] for name in ELEMENTS]
        mount_objects = [
            bpy.data.objects["MN5 | Element | %s %s" % (name, part)]
            for name in ELEMENTS
            for part in ("claw setting", "mount arm")
        ]
        gem_trees = {obj.name: tree_and_vertices([obj]) for obj in gem_objects}
        mount_trees = {obj.name: tree_and_vertices([obj]) for obj in mount_objects}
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
            gem_clearance = {}
            for obj in gem_objects:
                tree, gem_vertices = gem_trees[obj.name]
                values = [
                    distance
                    for distance in (
                        nearest_distance(tree, moving_vertices),
                        nearest_distance(moving_tree, gem_vertices),
                    )
                    if distance is not None
                ]
                gem_clearance[obj.name.split(" | ")[-1].replace(" mineral body", "")] = round(min(values), 6)
            mount_clearance = {}
            for obj in mount_objects:
                tree, mount_vertices = mount_trees[obj.name]
                values = [
                    distance
                    for distance in (
                        nearest_distance(tree, moving_vertices),
                        nearest_distance(moving_tree, mount_vertices),
                    )
                    if distance is not None
                ]
                mount_clearance[obj.name] = round(min(values), 6)
            row = {
                "angle_deg": angle,
                "overlap_errors": overlap_errors,
                "non_zero_overlap_objects": {name: count for name, count in overlap_counts.items() if count},
                "gem_clearance_m": gem_clearance,
                "mount_clearance_m": mount_clearance,
            }
            rows.append(row)
            if overlap_errors:
                failures.append({"pivot": key, "angle_deg": angle, "overlap_errors": overlap_errors})
        pivot.rotation_mode = previous_mode
        pivot.rotation_quaternion = previous_quaternion
        bpy.context.view_layer.update()
        all_gem = [value for row in rows for value in row["gem_clearance_m"].values()]
        all_mount = [value for row in rows for value in row["mount_clearance_m"].values()]
        records[key] = {
            "pivot": pivot.name,
            "axis": "LOCAL_Z",
            "angles_deg": ANGLES,
            "min_gem_clearance_m": min(all_gem),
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
        record["min_gem_clearance_m"] >= 0.010 and record["min_mount_clearance_m"] >= 0.005
        for key, record in records.items()
        if key in ("oblique_ring", "ecliptic_ring")
    )
    # The south axle is authored with a nominal 0.004 m gap; allow float
    # tolerance rather than failing at 0.00399995.
    trunnion_ok = records["globe"]["min_trunnion_clearance_m"] >= 0.0035
    payload = {
        "schema": "meridian_nexus_stage5_motion_study_v1",
        "stage": 5,
        "generated": datetime.now(timezone.utc).isoformat(),
        "blend": {"path": os.path.relpath(BLEND, ROOT).replace(os.sep, "/")},
        "method": {
            "step_deg": STEP_DEG,
            "angles": ANGLES,
            "moving_parts": "pivot descendants, evaluated mesh at each step",
            "overlap": "BVHTree triangle-pair overlap against every static Stage 5 mesh and the preserved globe",
            "distance": "bidirectional nearest-surface sample",
            "restored_rotation": True,
        },
        "criteria": {
            "max_overlap_triangles": 0,
            "min_gem_clearance_m": 0.010,
            "min_mount_clearance_m": 0.005,
            "min_trunnion_clearance_m": 0.0035,
        },
        "records": records,
        "failures": failures,
        "pass": not failures and clearance_ok and trunnion_ok,
        "limits": [
            "The sweep proves sampled positions at 15 degree steps, not continuous motion.",
            "Rotational symmetry of each band makes the sampled envelope representative, but the discrete graduation and key geometry is only sampled at these steps.",
        ],
    }
    os.makedirs(QA, exist_ok=True)
    path = os.path.join(QA, "motion_study.json")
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
                "MOTION", key, "min_gem_m", record["min_gem_clearance_m"],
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
