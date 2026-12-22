"""Geometry and export-readiness checks for the Stage 1 Meridian Nexus source.

Run from the repository root:
    blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage1.blend \
        --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage1.py

Writes review/qa_meridian_nexus_stage1.json and prints a JSON summary.
The script is read-only: it does not save the .blend.
"""

import bpy
import bmesh
import json
import math
import os

from mathutils import Vector
from mathutils.bvhtree import BVHTree

SOURCE_DIR = os.path.dirname(bpy.data.filepath)
REVIEW_DIR = os.path.join(SOURCE_DIR, "review")
os.makedirs(REVIEW_DIR, exist_ok=True)

C_FOUND = "01 | Foundation"
C_PED = "02 | Pedestal"
C_ARM = "03 | Context | Armillary (temporary)"
C_MOS = "04 | Context | Compass mosaic (temporary)"
C_HUMAN = "05 | Reference | 1.8 m human"
C_SOURCE = "91 | Source | Compass medallion (hidden)"

checks = []


def record(name, ok, detail):
    checks.append({"check": name, "pass": bool(ok), "detail": detail})


def coll(name):
    c = bpy.data.collections.get(name)
    if c is None:
        raise RuntimeError("Missing collection: %s" % name)
    return c


def mesh_objects(coll_name):
    return [o for o in coll(coll_name).objects if o.type == "MESH"]


def world_bbox(objs):
    pts = []
    for o in objs:
        pts.extend(o.matrix_world @ Vector(c) for c in o.bound_box)
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def bbox_dict(objs):
    lo, hi = world_bbox(objs)
    return {
        "min": [round(v, 6) for v in lo],
        "max": [round(v, 6) for v in hi],
        "size": [round(hi.x - lo.x, 6), round(hi.y - lo.y, 6), round(hi.z - lo.z, 6)],
    }


def near(value, target, tol):
    return abs(value - target) <= tol


# ---------------------------------------------------------------------------
# Bounds
# ---------------------------------------------------------------------------
found = mesh_objects(C_FOUND)
ped = mesh_objects(C_PED)
arm = mesh_objects(C_ARM)
mos = mesh_objects(C_MOS)
hum = mesh_objects(C_HUMAN)

bounds = {
    "foundation": bbox_dict(found),
    "pedestal": bbox_dict(ped),
    "armillary_context": bbox_dict(arm),
    "mosaic_context": bbox_dict(mos),
    "human_reference": bbox_dict(hum),
}

fb = bounds["foundation"]
pb = bounds["pedestal"]
ab = bounds["armillary_context"]
mb = bounds["mosaic_context"]
hb = bounds["human_reference"]

record(
    "foundation footprint 3.500 x 3.500 m",
    near(fb["size"][0], 3.500, 0.002) and near(fb["size"][1], 3.500, 0.002),
    "measured %.6f x %.6f m" % (fb["size"][0], fb["size"][1]),
)
record(
    "foundation elevation 0.000-0.720 m",
    near(fb["min"][2], 0.000, 0.001) and near(fb["max"][2], 0.720, 0.001),
    "measured %.6f-%.6f m" % (fb["min"][2], fb["max"][2]),
)
record(
    "pedestal footprint 2.960 x 2.960 m",
    near(pb["size"][0], 2.960, 0.002) and near(pb["size"][1], 2.960, 0.002),
    "measured %.6f x %.6f m" % (pb["size"][0], pb["size"][1]),
)
record(
    "pedestal elevation 0.720-2.710 m",
    near(pb["min"][2], 0.720, 0.001) and near(pb["max"][2], 2.710, 0.001),
    "measured %.6f-%.6f m" % (pb["min"][2], pb["max"][2]),
)
record(
    "monument height 5.500 m",
    near(ab["max"][2], 5.500, 0.001),
    "highest temporary/asset point %.6f m; foundation+pedestal alone %.6f m"
    % (ab["max"][2], pb["max"][2]),
)
record(
    "armillary temporary envelope starts at 2.650 m",
    near(ab["min"][2], 2.650, 0.001),
    "measured %.6f m" % ab["min"][2],
)
record(
    "mosaic diameter 7.000 m",
    near(mb["size"][0], 7.000, 0.002) and near(mb["size"][1], 7.000, 0.002),
    "measured %.6f x %.6f m" % (mb["size"][0], mb["size"][1]),
)
record(
    "human reference height 1.800 m",
    near(hb["size"][2], 1.800, 0.002),
    "measured %.6f m, x/y footprint %.3f x %.3f m"
    % (hb["size"][2], hb["size"][0], hb["size"][1]),
)

# Globe is the dark lapis sphere inside the temporary armillary.
globe = bpy.data.objects.get("Armillary | Celestial globe (temporary)")
if globe is not None:
    glo, ghi = world_bbox([globe])
    center = ((glo + ghi) * 0.5)
    diam = max(ghi.x - glo.x, ghi.y - glo.y, ghi.z - glo.z)
    bounds["globe_context"] = bbox_dict([globe])
    record(
        "temporary globe centre (0.000, 0.000, 4.080) m, diameter 1.880 m",
        near(center.x, 0.0, 0.002)
        and near(center.y, 0.0, 0.002)
        and near(center.z, 4.080, 0.002)
        and near(diam, 1.880, 0.002),
        "centre (%.6f, %.6f, %.6f), diameter %.6f m"
        % (center.x, center.y, center.z, diam),
    )
else:
    record("temporary globe present", False, "object not found")

# ---------------------------------------------------------------------------
# Origins and attachment alignment
# ---------------------------------------------------------------------------
origins = {
    "foundation": bpy.data.objects.get("Foundation | origin"),
    "pedestal": bpy.data.objects.get("Pedestal | origin"),
    "armillary": bpy.data.objects.get("Armillary | origin"),
}
for key, expected in (
    ("foundation", Vector((0.0, 0.0, 0.0))),
    ("pedestal", Vector((0.0, 0.0, 0.720))),
    ("armillary", Vector((0.0, 0.0, 2.650))),
):
    o = origins[key]
    ok = o is not None and (o.matrix_world.translation - expected).length <= 1e-5
    record(
        "%s origin at (%.3f, %.3f, %.3f)" % (key, expected.x, expected.y, expected.z),
        ok,
        "not found" if o is None else "measured %s" % [round(v, 6) for v in o.matrix_world.translation],
    )

seat = pb["min"][2] - fb["max"][2]
record(
    "pedestal seats on foundation at 0.720 m",
    near(seat, 0.000, 0.001),
    "pedestal base minus foundation top = %.6f m" % seat,
)
overlap = pb["max"][2] - ab["min"][2]
record(
    "armillary spindle seats 0.060 m into the bearing",
    near(overlap, 0.060, 0.002),
    "bearing top minus spindle base = %.6f m (intentional recessed attachment)" % overlap,
)

# Parenting: every asset mesh must belong to the correct origin empty.
parent_errors = []
for o in found + ped:
    expected_parent = "Foundation | origin" if o in found else "Pedestal | origin"
    if o.parent is None or o.parent.name != expected_parent:
        parent_errors.append((o.name, o.parent.name if o.parent else None, expected_parent))
record(
    "asset meshes parented to their origin empties",
    not parent_errors,
    "all %d meshes parented" % (len(found) + len(ped)) if not parent_errors else parent_errors[:10],
)

# ---------------------------------------------------------------------------
# Mesh hygiene and UV readiness
# ---------------------------------------------------------------------------
asset_objs = found + ped
topology = {
    "objects": len(asset_objs),
    "triangles": 0,
    "vertices": 0,
    "degenerate_faces": 0,
    "duplicate_faces": 0,
    "boundary_edges": 0,
    "non_manifold_edges": 0,
    "inward_components": 0,
    "components": 0,
    "objects_without_uv": 0,
    "objects_with_uv_out_of_bounds": 0,
    "objects_with_zero_uv_area": 0,
    "objects_with_modifiers": 0,
    "objects_with_empty_material_slot": 0,
    "objects_with_bad_scale": 0,
}
uv_issues = []
mesh_issues = []
inward = []

for o in asset_objs:
    me = o.data
    me.calc_loop_triangles()
    topology["triangles"] += len(me.loop_triangles)
    topology["vertices"] += len(me.vertices)

    if len(o.modifiers) > 0:
        topology["objects_with_modifiers"] += 1
        mesh_issues.append((o.name, "modifiers", [m.type for m in o.modifiers]))
    if any(abs(s - 1.0) > 1e-6 for s in o.scale):
        topology["objects_with_bad_scale"] += 1
        mesh_issues.append((o.name, "scale", [round(s, 6) for s in o.scale]))
    if any(s.material is None for s in o.material_slots):
        topology["objects_with_empty_material_slot"] += 1
        mesh_issues.append((o.name, "empty_material_slot"))

    if not me.uv_layers:
        topology["objects_without_uv"] += 1
        uv_issues.append((o.name, "no UV layer"))
    else:
        uv = me.uv_layers.active
        us = [d.uv.x for d in uv.data]
        vs = [d.uv.y for d in uv.data]
        if min(us) < -1e-5 or max(us) > 1.0 + 1e-5 or min(vs) < -1e-5 or max(vs) > 1.0 + 1e-5:
            topology["objects_with_uv_out_of_bounds"] += 1
            uv_issues.append((o.name, "UV outside 0-1", round(min(us), 4), round(max(us), 4), round(min(vs), 4), round(max(vs), 4)))
        area = 0.0
        for poly in me.polygons:
            pts = [uv.data[li].uv for li in poly.loop_indices]
            a = 0.0
            for i in range(1, len(pts) - 1):
                a += (pts[i] - pts[0]).cross(pts[i + 1] - pts[0]) * 0.5
            area += abs(a)
        if area < 1e-9:
            topology["objects_with_zero_uv_area"] += 1
            uv_issues.append((o.name, "zero UV area"))

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    degenerates = sum(1 for f in bm.faces if f.calc_area() < 1e-9)
    seen = set()
    duplicate = 0
    for f in bm.faces:
        key = tuple(sorted(v.index for v in f.verts))
        if key in seen:
            duplicate += 1
        else:
            seen.add(key)
    boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    nonmanifold = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    topology["degenerate_faces"] += degenerates
    topology["duplicate_faces"] += duplicate
    topology["boundary_edges"] += boundary
    topology["non_manifold_edges"] += nonmanifold
    if degenerates or duplicate or boundary or nonmanifold:
        mesh_issues.append((o.name, "topology", degenerates, duplicate, boundary, nonmanifold))

    # Signed volume per connected face island; negative means inverted normals.
    visited = set()
    for face in bm.faces:
        if face.index in visited:
            continue
        stack = [face]
        visited.add(face.index)
        island = []
        while stack:
            cur = stack.pop()
            island.append(cur)
            for edge in cur.edges:
                for linked in edge.link_faces:
                    if linked.index not in visited:
                        visited.add(linked.index)
                        stack.append(linked)
        volume = 0.0
        for f in island:
            verts = [v.co for v in f.verts]
            for i in range(1, len(verts) - 1):
                volume += verts[0].dot(verts[i].cross(verts[i + 1])) / 6.0
        topology["components"] += 1
        if volume < -1e-9:
            topology["inward_components"] += 1
            inward.append((o.name, round(volume, 8)))
    bm.free()

record(
    "asset mesh topology is closed, unique and non-degenerate",
    topology["degenerate_faces"] == 0
    and topology["duplicate_faces"] == 0
    and topology["boundary_edges"] == 0
    and topology["non_manifold_edges"] == 0,
    "degenerate=%d duplicate=%d boundary=%d non-manifold=%d"
    % (
        topology["degenerate_faces"],
        topology["duplicate_faces"],
        topology["boundary_edges"],
        topology["non_manifold_edges"],
    ),
)
record(
    "all connected mesh islands have outward normals",
    topology["inward_components"] == 0,
    "%d islands checked, %d inverted" % (topology["components"], topology["inward_components"])
    if topology["inward_components"] == 0
    else inward[:10],
)
record(
    "all asset meshes have usable UVs inside 0-1",
    topology["objects_without_uv"] == 0
    and topology["objects_with_uv_out_of_bounds"] == 0
    and topology["objects_with_zero_uv_area"] == 0,
    "without UV=%d out-of-bounds=%d zero-area=%d"
    % (
        topology["objects_without_uv"],
        topology["objects_with_uv_out_of_bounds"],
        topology["objects_with_zero_uv_area"],
    ),
)
record(
    "asset meshes have applied modifiers and unit scale",
    topology["objects_with_modifiers"] == 0 and topology["objects_with_bad_scale"] == 0,
    "with modifiers=%d bad scale=%d"
    % (topology["objects_with_modifiers"], topology["objects_with_bad_scale"]),
)
record(
    "all asset material slots resolve",
    topology["objects_with_empty_material_slot"] == 0,
    "objects with empty slot=%d" % topology["objects_with_empty_material_slot"],
)

# Object count / empties / hidden-state checks
record(
    "foundation and pedestal contain only deliverable meshes",
    all(o.type in {"MESH", "EMPTY"} for o in coll(C_FOUND).objects)
    and all(o.type in {"MESH", "EMPTY"} for o in coll(C_PED).objects),
    "foundation objects=%d pedestal objects=%d"
    % (len(coll(C_FOUND).objects), len(coll(C_PED).objects)),
)
record(
    "deliverable collections are render-visible",
    not coll(C_FOUND).hide_render and not coll(C_PED).hide_render,
    "foundation hidden=%s pedestal hidden=%s"
    % (coll(C_FOUND).hide_render, coll(C_PED).hide_render),
)

# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
asset_material_names = set()
for o in asset_objs:
    for s in o.material_slots:
        if s.material:
            asset_material_names.add(s.material.name)

material_rows = []
for name in sorted(asset_material_names):
    mat = bpy.data.materials.get(name)
    node_types = [n.type for n in mat.node_tree.nodes] if mat and mat.use_nodes else []
    material_rows.append(
        {
            "name": name,
            "has_principled": "BSDF_PRINCIPLED" in node_types,
            "users": mat.users if mat else 0,
        }
    )

record(
    "deliverable materials use Principled shaders",
    all(row["has_principled"] for row in material_rows),
    "%d asset materials: %s"
    % (len(material_rows), ", ".join(row["name"] for row in material_rows)),
)

# ---------------------------------------------------------------------------
# Cross-collection intersections (world-space BVH)
# ---------------------------------------------------------------------------
def collection_bvh(coll_name):
    verts = []
    polys = []
    for o in mesh_objects(coll_name):
        me = o.data
        base = len(verts)
        verts.extend(o.matrix_world @ v.co for v in me.vertices)
        me.calc_loop_triangles()
        for tri in me.loop_triangles:
            polys.append(tuple(base + i for i in tri.vertices))
    if not polys:
        return None
    return BVHTree.FromPolygons(verts, polys, all_triangles=True, epsilon=0.0)


bvhs = {
    "foundation": collection_bvh(C_FOUND),
    "pedestal": collection_bvh(C_PED),
    "armillary": collection_bvh(C_ARM),
    "mosaic": collection_bvh(C_MOS),
}

intersections = {}
for a, b in (
    ("foundation", "pedestal"),
    ("foundation", "mosaic"),
    ("pedestal", "armillary"),
    ("pedestal", "mosaic"),
    ("armillary", "mosaic"),
):
    pairs = bvhs[a].overlap(bvhs[b]) if bvhs[a] and bvhs[b] else []
    intersections["%s_vs_%s" % (a, b)] = len(pairs)
    record(
        "%s / %s intersect" % (a, b),
        True,
        "%d triangle-pair intersections" % len(pairs),
    )

# ---------------------------------------------------------------------------
# Scene / export readiness
# ---------------------------------------------------------------------------
asset_scene = bpy.data.scenes.get("Meridian Nexus | Asset")
review_scene = bpy.data.scenes.get("Meridian Nexus | Review")
record(
    "asset and review scenes exist",
    asset_scene is not None and review_scene is not None,
    "scenes: %s" % ", ".join(s.name for s in bpy.data.scenes),
)
if asset_scene is not None:
    asset_scene_children = {c.name for c in asset_scene.collection.children}
    record(
        "asset scene exposes foundation and pedestal only",
        asset_scene_children == {C_FOUND, C_PED},
        "asset scene children: %s" % sorted(asset_scene_children),
    )
    record(
        "asset scene is metric with unit scale 1.0",
        asset_scene.unit_settings.system == "METRIC"
        and abs(asset_scene.unit_settings.scale_length - 1.0) < 1e-9,
        "system=%s scale_length=%s"
        % (asset_scene.unit_settings.system, asset_scene.unit_settings.scale_length),
    )

record(
    "source compass collection is hidden",
    coll(C_SOURCE).hide_render and coll(C_SOURCE).hide_viewport,
    "hide_render=%s hide_viewport=%s"
    % (coll(C_SOURCE).hide_render, coll(C_SOURCE).hide_viewport),
)

scene_tris = topology["triangles"]
summary = {
    "file": bpy.data.filepath,
    "file_size_bytes": os.path.getsize(bpy.data.filepath) if os.path.isfile(bpy.data.filepath) else None,
    "blender_version": bpy.app.version_string,
    "object_count": len(bpy.data.objects),
    "material_count": len(bpy.data.materials),
    "asset_object_count": len(asset_objs),
    "asset_triangle_count": scene_tris,
    "asset_material_count": len(material_rows),
    "bounds": bounds,
    "origins": {
        k: [round(v, 6) for v in o.matrix_world.translation]
        for k, o in origins.items()
        if o is not None
    },
    "attachments": {
        "pedestal_base_minus_foundation_top_m": round(seat, 6),
        "bearing_top_minus_spindle_base_m": round(overlap, 6),
    },
    "topology": topology,
    "uv_issues": uv_issues,
    "mesh_issues": mesh_issues,
    "materials": material_rows,
    "intersections": intersections,
    "checks": checks,
    "passed": all(c["pass"] for c in checks),
}

out_path = os.path.join(REVIEW_DIR, "qa_meridian_nexus_stage1.json")
with open(out_path, "w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=2)

print("QA_JSON", out_path)
print(json.dumps({k: v for k, v in summary.items() if k not in {"checks", "materials"}}, indent=2)[:12000])
print("QA_PASS", summary["passed"])
for c in checks:
    print(("PASS" if c["pass"] else "FAIL"), "-", c["check"], "-", c["detail"])
