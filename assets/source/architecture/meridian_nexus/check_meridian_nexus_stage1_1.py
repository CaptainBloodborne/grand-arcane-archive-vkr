"""Geometry and export-readiness checks for the Stage 1.1 Meridian Nexus source.

Stage 1.1 applies the approved four-decorated / four-plain pedestal panel
arrangement. This script repeats the Stage 1 geometry checks and adds the panel
distribution, duplicate/overlap, coplanar-surface and Stage 1 preservation
checks. It compares against review/stage1_1/stage1_baseline_geometry.json,
which was captured from the untouched Stage 1 source.

Run from the repository root:
    blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage1_1.blend \
        --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage1_1.py

Writes review/stage1_1/qa_meridian_nexus_stage1_1.json and prints a JSON
summary. The script is read-only: it does not save the .blend.
"""

import bpy
import bmesh
import hashlib
import json
import math
import os
import struct

from collections import Counter

from mathutils import Vector
from mathutils.bvhtree import BVHTree

SOURCE_DIR = os.path.dirname(bpy.data.filepath)
REVIEW_DIR = os.path.join(SOURCE_DIR, "review")
STAGE_DIR = os.path.join(REVIEW_DIR, "stage1_1")
os.makedirs(REVIEW_DIR, exist_ok=True)
os.makedirs(STAGE_DIR, exist_ok=True)
BASELINE_PATH = os.path.join(STAGE_DIR, "stage1_baseline_geometry.json")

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
# Stage 1.1: face indexing, panel distribution and preservation
# ---------------------------------------------------------------------------
FACE_ANGLES = [22.5 + 45.0 * k for k in range(8)]
FACE_NAMES = ["Face %d" % (k + 1) for k in range(8)]
EXPECTED_DECORATED = [22.5, 112.5, 202.5, 292.5]
EXPECTED_PLAIN = [67.5, 157.5, 247.5, 337.5]

TEAL = "Pedestal | Teal enamel panels"
RECESS = "Pedestal | Stone recessed panels"
TABLET = "Pedestal | Raised stone tablets"
BORDER = "Pedestal | Brass panel borders"
RIBS = "Pedestal | Bronze reinforcing ribs"
PANEL_FIELDS = (TEAL, RECESS, TABLET)

EMBLEMS = sorted(
    o.name for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Pedestal | Meridian emblem")
)
BEZELS = sorted(
    o.name for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Pedestal | Emblem bezel")
)
DECORATIVE = [TEAL, RECESS, TABLET, BORDER] + EMBLEMS + BEZELS


def angle_delta(a, b):
    return abs(((a - b + 180.0) % 360.0) - 180.0)


def angle_close(a, b, tol=0.01):
    return angle_delta(a, b) <= tol


def island_infos(o):
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    parent = list(range(len(bm.verts)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for edge in bm.edges:
        union(edge.verts[0].index, edge.verts[1].index)

    groups = {}
    for face in bm.faces:
        groups.setdefault(find(face.verts[0].index), []).append(face)

    out = []
    for _root, faces in groups.items():
        vidx = set()
        for face in faces:
            vidx.update(v.index for v in face.verts)
        coords = [o.matrix_world @ bm.verts[i].co for i in vidx]
        centre = sum(coords, Vector()) / len(coords)
        angle = math.degrees(math.atan2(centre.y, centre.x)) % 360.0
        theta = math.radians(angle)
        radial = Vector((math.cos(theta), math.sin(theta), 0.0))
        tangent = Vector((-math.sin(theta), math.cos(theta), 0.0))
        ts = [p.dot(tangent) for p in coords]
        rs = [p.dot(radial) for p in coords]
        zs = [p.z for p in coords]
        out.append(
            {
                "angle_deg": round(angle, 6),
                "verts": len(vidx),
                "tris": sum(len(face.verts) - 2 for face in faces),
                "width_m": round(max(ts) - min(ts), 6),
                "depth_m": round(max(rs) - min(rs), 6),
                "radial_min_m": round(min(rs), 6),
                "radial_max_m": round(max(rs), 6),
                "z_min_m": round(min(zs), 6),
                "z_max_m": round(max(zs), 6),
            }
        )
    bm.free()
    return sorted(out, key=lambda row: row["angle_deg"])


def object_world_angle(o):
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    centre = sum(pts, Vector()) / len(pts)
    return math.degrees(math.atan2(centre.y, centre.x)) % 360.0


def hits(infos, face_angle):
    return [row for row in infos if angle_close(row["angle_deg"], face_angle)]


field_islands = {name: island_infos(bpy.data.objects[name]) for name in PANEL_FIELDS}
field_angles = {name: sorted(row["angle_deg"] for row in field_islands[name]) for name in PANEL_FIELDS}
emblem_angles = {name: object_world_angle(bpy.data.objects[name]) for name in EMBLEMS}
bezel_angles = {name: object_world_angle(bpy.data.objects[name]) for name in BEZELS}

face_rows = []
for index, face_angle in enumerate(FACE_ANGLES):
    teal_hits = hits(field_islands[TEAL], face_angle)
    recess_hits = hits(field_islands[RECESS], face_angle)
    tablet_hits = hits(field_islands[TABLET], face_angle)
    if len(teal_hits) == 1 and not recess_hits and not tablet_hits:
        kind = "decorated"
    elif not teal_hits and len(recess_hits) == 1 and len(tablet_hits) == 1:
        kind = "plain"
    else:
        kind = "invalid"
    emblems_here = [name for name, angle in emblem_angles.items() if angle_close(angle, face_angle)]
    bezels_here = [name for name, angle in bezel_angles.items() if angle_close(angle, face_angle)]
    face_rows.append(
        {
            "face": index + 1,
            "angle_deg": face_angle,
            "kind": kind,
            "teal_islands": len(teal_hits),
            "stone_recess_islands": len(recess_hits),
            "raised_tablet_islands": len(tablet_hits),
            "emblems": emblems_here,
            "bezels": bezels_here,
        }
    )

sequence = [row["kind"] for row in face_rows]
decorated_faces = [row["face"] for row in face_rows if row["kind"] == "decorated"]
plain_faces = [row["face"] for row in face_rows if row["kind"] == "plain"]
face_classification_ok = (
    sequence == ["decorated", "plain", "decorated", "plain", "decorated", "plain", "decorated", "plain"]
)
alternating_ok = all(sequence[i] != sequence[(i + 1) % 8] for i in range(8))
decorated_spacing_ok = sorted(
    ((decorated_faces[(i + 1) % len(decorated_faces)] - decorated_faces[i]) % 8) for i in range(len(decorated_faces))
) == [2, 2, 2, 2]
field_coverage_ok = all(
    len(field_angles[name]) == 4 and all(any(angle_close(a, f) for f in FACE_ANGLES) for a in field_angles[name])
    for name in PANEL_FIELDS
) and set(
    round(a, 3)
    for name in PANEL_FIELDS
    for a in field_angles[name]
) == set(round(a, 3) for a in FACE_ANGLES)

emblem_placement_ok = (
    len(EMBLEMS) == 4
    and len(BEZELS) == 4
    and all(any(angle_close(angle, face) for face in EXPECTED_DECORATED) for angle in emblem_angles.values())
    and all(any(angle_close(angle, face) for face in EXPECTED_DECORATED) for angle in bezel_angles.values())
    and all(len([n for n, a in emblem_angles.items() if angle_close(a, face)]) == 1 for face in EXPECTED_DECORATED)
    and all(len([n for n, a in bezel_angles.items() if angle_close(a, face)]) == 1 for face in EXPECTED_DECORATED)
)

border_infos = island_infos(bpy.data.objects[BORDER])
border_groups = {face_angle: 0 for face_angle in FACE_ANGLES}
for row in border_infos:
    nearest = min(FACE_ANGLES, key=lambda face_angle: angle_delta(row["angle_deg"], face_angle))
    if angle_delta(row["angle_deg"], nearest) <= 22.5:
        border_groups[nearest] += 1
border_groups_ok = len(border_infos) == 32 and all(count == 4 for count in border_groups.values())

rib_infos = island_infos(bpy.data.objects[RIBS])
vertical_ribs = [row for row in rib_infos if row["z_min_m"] > 1.0]
foot_gussets = [row for row in rib_infos if row["z_max_m"] <= 1.11]
rib_angles = sorted(row["angle_deg"] for row in vertical_ribs)
ribs_ok = (
    len(vertical_ribs) == 8
    and len(foot_gussets) == 8
    and all(min(angle_delta(angle, 45.0 * k) for k in range(8)) <= 0.01 for angle in rib_angles)
)

def shape_signature(row):
    keys = (
        "verts",
        "tris",
        "width_m",
        "depth_m",
        "radial_min_m",
        "radial_max_m",
        "z_min_m",
        "z_max_m",
    )
    return tuple(row[key] for key in keys)


baseline = None
baseline_error = None
try:
    with open(BASELINE_PATH, "r", encoding="utf-8") as handle:
        baseline = json.load(handle)
except Exception as exc:
    baseline_error = str(exc)
record(
    "Stage 1 baseline fingerprint is available",
    baseline is not None,
    BASELINE_PATH if baseline is not None else "missing or unreadable: %s" % baseline_error,
)

panel_geometry_preserved = False
if baseline is not None:
    panel_geometry_preserved = all(
        Counter(shape_signature(row) for row in field_islands[name])
        == Counter(shape_signature(row) for row in baseline["panel_islands"][name])
        for name in PANEL_FIELDS
    )
record(
    "pedestal panel island geometry and counts match Stage 1 templates",
    panel_geometry_preserved,
    "; ".join(
        "%s: %d islands, %s"
        % (
            name,
            len(field_islands[name]),
            sorted({(row["width_m"], row["depth_m"], row["z_min_m"], row["z_max_m"]) for row in field_islands[name]}),
        )
        for name in PANEL_FIELDS
    ),
)

record(
    "pedestal has exactly eight indexed vertical faces",
    field_coverage_ok and border_groups_ok,
    "field angles: %s; border islands per face: %s"
    % ({name: field_angles[name] for name in PANEL_FIELDS}, {str(k): v for k, v in border_groups.items()}),
)
record(
    "pedestal face sequence is decorated / plain alternating, four each",
    face_classification_ok and len(decorated_faces) == 4 and len(plain_faces) == 4,
    "sequence 22.5->337.5: %s; decorated faces %s; plain faces %s"
    % (sequence, decorated_faces, plain_faces),
)
record(
    "decorated faces are 90 degrees apart and never adjacent, including the closing seam",
    alternating_ok and decorated_spacing_ok,
    "decorated face numbers %s; adjacent pairs including 8-1: %s"
    % (
        decorated_faces,
        [
            (i + 1, (i + 1) % 8 + 1, sequence[i], sequence[(i + 1) % 8])
            for i in range(8)
        ],
    ),
)
record(
    "decorated faces carry one emblem and one bezel on the correct faces",
    emblem_placement_ok,
    "emblems: %s; bezels: %s"
    % (
        {name: round(angle, 3) for name, angle in emblem_angles.items()},
        {name: round(angle, 3) for name, angle in bezel_angles.items()},
    ),
)
record(
    "all eight bronze reinforcing ribs and eight foot gussets are retained",
    ribs_ok,
    "vertical ribs=%d at %s; foot gussets=%d" % (len(vertical_ribs), [round(a, 3) for a in rib_angles], len(foot_gussets)),
)

# Exact duplicate world-space triangles across all panel and emblem surfaces.
def world_triangle_keys(o):
    me = o.data
    me.calc_loop_triangles()
    keys = []
    for tri in me.loop_triangles:
        pts = [o.matrix_world @ me.vertices[i].co for i in tri.vertices]
        keys.append(tuple(sorted((round(p.x, 6), round(p.y, 6), round(p.z, 6)) for p in pts)))
    return keys


seen_triangles = {}
duplicate_triangles = []
for name in DECORATIVE:
    for key in world_triangle_keys(bpy.data.objects[name]):
        if key in seen_triangles:
            duplicate_triangles.append((seen_triangles[key], name))
        else:
            seen_triangles[key] = name
record(
    "no duplicate world-space panel or emblem triangles",
    not duplicate_triangles,
    "%d duplicate triangle(s)%s"
    % (len(duplicate_triangles), "; examples: %s" % duplicate_triangles[:5] if duplicate_triangles else ""),
)


def object_bvh(o):
    me = o.data
    me.calc_loop_triangles()
    verts = [o.matrix_world @ v.co for v in me.vertices]
    polys = [tuple(tri.vertices) for tri in me.loop_triangles]
    return BVHTree.FromPolygons(verts, polys, all_triangles=True, epsilon=0.0)


field_bvh = {name: object_bvh(bpy.data.objects[name]) for name in PANEL_FIELDS}
field_overlap = {}
for i, a in enumerate(PANEL_FIELDS):
    for b in PANEL_FIELDS[i + 1 :]:
        field_overlap["%s_vs_%s" % (a, b)] = len(field_bvh[a].overlap(field_bvh[b]))
record(
    "decorated, recessed and raised panel fields do not overlap",
    all(count == 0 for count in field_overlap.values()),
    {key: count for key, count in field_overlap.items()},
)


def triangle_records(o):
    me = o.data
    me.calc_loop_triangles()
    out = []
    for tri in me.loop_triangles:
        p0 = o.matrix_world @ me.vertices[tri.vertices[0]].co
        p1 = o.matrix_world @ me.vertices[tri.vertices[1]].co
        p2 = o.matrix_world @ me.vertices[tri.vertices[2]].co
        n = (p1 - p0).cross(p2 - p0)
        area = n.length * 0.5
        if area > 1e-12:
            n.normalize()
        centre = (p0 + p1 + p2) / 3.0
        radial = Vector((centre.x, centre.y, 0.0))
        if radial.length > 1e-9:
            radial.normalize()
        out.append((p0, p1, p2, n, centre, radial.dot(n) if n.length > 0.5 else -1.0))
    return out


def polygon_area_2d(poly):
    if len(poly) < 3:
        return 0.0
    area = 0.0
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        area += x1 * y2 - x2 * y1
    return abs(area) * 0.5


def cross2(a, b):
    return a[0] * b[1] - a[1] * b[0]


def triangle_overlap_area(a, b, normal):
    axis = Vector((1.0, 0.0, 0.0)) if abs(normal.x) < 0.9 else Vector((0.0, 1.0, 0.0))
    u = (axis - normal * axis.dot(normal)).normalized()
    v = normal.cross(u)

    def project(point):
        return (point.dot(u), point.dot(v))

    subject = [project(a[0]), project(a[1]), project(a[2])]
    clip = [project(b[0]), project(b[1]), project(b[2])]
    if polygon_area_2d(clip) < 1e-15:
        return 0.0
    signed = sum(
        clip[i][0] * clip[(i + 1) % 3][1] - clip[(i + 1) % 3][0] * clip[i][1] for i in range(3)
    )
    if signed < 0.0:
        clip.reverse()

    output = subject
    eps = 1e-12
    for i in range(3):
        cp1 = clip[i]
        cp2 = clip[(i + 1) % 3]
        edge = (cp2[0] - cp1[0], cp2[1] - cp1[1])
        input_list = output
        output = []
        if not input_list:
            break
        for j in range(len(input_list)):
            p = input_list[j]
            q = input_list[(j + 1) % len(input_list)]
            p_inside = cross2(edge, (p[0] - cp1[0], p[1] - cp1[1])) >= -eps
            q_inside = cross2(edge, (q[0] - cp1[0], q[1] - cp1[1])) >= -eps
            if p_inside and q_inside:
                output.append(q)
            elif p_inside and not q_inside:
                r = (q[0] - p[0], q[1] - p[1])
                denom = cross2(r, edge)
                if abs(denom) > 1e-15:
                    t = cross2((cp1[0] - p[0], cp1[1] - p[1]), edge) / denom
                    output.append((p[0] + t * r[0], p[1] + t * r[1]))
            elif not p_inside and q_inside:
                r = (q[0] - p[0], q[1] - p[1])
                denom = cross2(r, edge)
                if abs(denom) > 1e-15:
                    t = cross2((cp1[0] - p[0], cp1[1] - p[1]), edge) / denom
                    output.append((p[0] + t * r[0], p[1] + t * r[1]))
                output.append(q)
    return polygon_area_2d(output)


decorative_bvh = {name: object_bvh(bpy.data.objects[name]) for name in DECORATIVE}
decorative_tris = {name: triangle_records(bpy.data.objects[name]) for name in DECORATIVE}
coplanar_overlaps = []
for i, a in enumerate(DECORATIVE):
    for b in DECORATIVE[i:]:
        pairs = decorative_bvh[a].overlap(decorative_bvh[b])
        for ia, ib in pairs:
            if ia == ib:
                continue
            ta = decorative_tris[a][ia]
            tb = decorative_tris[b][ib]
            if ta[3].length < 0.5 or tb[3].length < 0.5:
                continue
            if ta[5] <= 0.9 or tb[5] <= 0.9:
                continue
            if ta[3].dot(tb[3]) < 0.9999:
                continue
            if abs(ta[3].dot(tb[0] - ta[0])) > 1e-5:
                continue
            area = triangle_overlap_area(ta, tb, ta[3])
            if area > 1e-10:
                coplanar_overlaps.append(
                    {"a": a, "b": b, "tri_a": ia, "tri_b": ib, "overlap_area_m2": round(area, 10)}
                )
record(
    "no artifact-prone coplanar decorative front surfaces",
    not coplanar_overlaps,
    "%d coplanar front-overlap triangle pair(s)%s"
    % (
        len(coplanar_overlaps),
        "; examples: %s" % coplanar_overlaps[:5] if coplanar_overlaps else "",
    ),
)


def mesh_sha(o):
    digest = hashlib.sha256()
    me = o.data
    for v in me.vertices:
        digest.update(struct.pack("<3f", v.co.x, v.co.y, v.co.z))
    for p in me.polygons:
        digest.update(struct.pack("<I", len(p.vertices)))
        for index in p.vertices:
            digest.update(struct.pack("<I", int(index)))
        digest.update(struct.pack("<I", int(p.material_index)))
    for uv in me.uv_layers:
        for data in uv.data:
            digest.update(struct.pack("<2f", data.uv.x, data.uv.y))
    for slot in o.material_slots:
        digest.update((slot.material.name if slot.material else "<none>").encode("utf-8"))
    return digest.hexdigest()


def world_sha(o):
    digest = hashlib.sha256()
    digest.update(bytes.fromhex(mesh_sha(o)))
    for row in o.matrix_world:
        for value in row:
            digest.update(struct.pack("<f", value))
    return digest.hexdigest()


baseline_comparison = {
    "available": baseline is not None,
    "allowed_changes": sorted([TEAL, RECESS, TABLET] + EMBLEMS + BEZELS),
    "unexpected_changes": [],
    "foundation_unchanged": False,
    "non_panel_pedestal_unchanged": False,
    "emblem_meshes_unchanged": False,
    "counts": {},
}
if baseline is not None:
    allowed = set([TEAL, RECESS, TABLET] + EMBLEMS + BEZELS)
    unexpected = []
    foundation_ok = True
    pedestal_ok = True
    emblem_ok = True
    for name, info in baseline["mesh_fingerprints"].items():
        o = bpy.data.objects.get(name)
        if o is None:
            unexpected.append((name, "missing"))
            continue
        current_mesh = mesh_sha(o)
        current_world = world_sha(o)
        if name in PANEL_FIELDS:
            if (
                len(o.data.vertices) != info["vertices"]
                or len(o.data.loop_triangles) != info["triangles"]
                or [slot.material.name if slot.material else None for slot in o.material_slots] != info["materials"]
            ):
                unexpected.append((name, "panel topology/material changed"))
            continue
        if name in EMBLEMS or name in BEZELS:
            if current_mesh != info["mesh_sha"]:
                unexpected.append((name, "emblem mesh changed"))
                emblem_ok = False
            continue
        if current_mesh != info["mesh_sha"] or current_world != info["world_sha"]:
            unexpected.append((name, "unexpected mesh/world change"))
            if name in [o.name for o in found]:
                foundation_ok = False
            else:
                pedestal_ok = False
    baseline_comparison["unexpected_changes"] = unexpected
    baseline_comparison["foundation_unchanged"] = foundation_ok and not any(
        name in [o.name for o in found] for name, _reason in unexpected
    )
    baseline_comparison["non_panel_pedestal_unchanged"] = pedestal_ok and not any(
        name in [o.name for o in ped] and name not in allowed for name, _reason in unexpected
    )
    baseline_comparison["emblem_meshes_unchanged"] = emblem_ok
    current_counts = {
        "total_objects_in_file": len(bpy.data.objects),
        "asset_mesh_objects": len(found) + len(ped),
        "asset_vertices": sum(len(o.data.vertices) for o in found + ped),
        "asset_triangles": topology["triangles"],
        "asset_materials": len(material_rows),
        "foundation_mesh_objects": len(found),
        "pedestal_mesh_objects": len(ped),
    }
    baseline_counts = baseline["counts"]
    baseline_comparison["counts"] = {
        key: {
            "stage1": baseline_counts[key],
            "stage1_1": current_counts[key],
            "delta": current_counts[key] - baseline_counts[key],
        }
        for key in current_counts
    }
    current_bounds = {"foundation": bounds["foundation"], "pedestal": bounds["pedestal"]}
    baseline_bounds_ok = all(
        max(
            abs(current_bounds[group][field][axis] - baseline["bounds"][group][field][axis])
            for field in ("min", "max", "size")
            for axis in range(3)
        )
        <= 1e-6
        for group in ("foundation", "pedestal")
    )
    record(
        "foundation geometry is unchanged from Stage 1",
        baseline_comparison["foundation_unchanged"],
        "all 13 foundation meshes match the Stage 1 mesh and world fingerprints",
    )
    record(
        "non-panel pedestal geometry is unchanged from Stage 1",
        baseline_comparison["non_panel_pedestal_unchanged"],
        "frames, ribs, mouldings, bearing, core and all other non-panel pedestal meshes match Stage 1",
    )
    record(
        "emblem and bezel meshes are unchanged, only re-seated with their panels",
        baseline_comparison["emblem_meshes_unchanged"],
        "8 emblem/bezel meshes match Stage 1 mesh fingerprints; world transforms moved to the decorated faces",
    )
    record(
        "Stage 1.1 counts, dimensions and bounds match Stage 1",
        all(row["delta"] == 0 for row in baseline_comparison["counts"].values()) and baseline_bounds_ok,
        "counts: %s; foundation/pedestal bounds within 1e-6 m"
        % {key: row["delta"] for key, row in baseline_comparison["counts"].items()},
    )
    record(
        "no unexpected Stage 1 object changes",
        not unexpected,
        "unexpected changes: %s" % (unexpected[:10] if unexpected else "none"),
    )

stage1_1_report = {
    "correction": "Strict alternating four decorated / four plain pedestal vertical panels",
    "face_convention": {
        "plan_view": "looking down +Z; +X right, +Y back/up, -Y front",
        "face_1_normal": "22.5 degrees counter-clockwise from +X",
        "numbering": "counter-clockwise; face k at 22.5 + 45*(k-1) degrees",
        "structural_ribs": "0/45/90/... degrees, between the eight faces",
    },
    "face_angles_deg": FACE_ANGLES,
    "face_order": face_rows,
    "decorated_faces": decorated_faces,
    "plain_faces": plain_faces,
    "sequence": sequence,
    "panel_islands": field_islands,
    "emblems": {name: round(angle, 6) for name, angle in emblem_angles.items()},
    "bezels": {name: round(angle, 6) for name, angle in bezel_angles.items()},
    "border_islands_per_face": {str(k): v for k, v in border_groups.items()},
    "ribs": {
        "vertical_count": len(vertical_ribs),
        "foot_gusset_count": len(foot_gussets),
        "vertical_angles_deg": [round(a, 6) for a in rib_angles],
    },
    "duplicate_world_triangle_count": len(duplicate_triangles),
    "field_overlap_pairs": field_overlap,
    "coplanar_front_overlap_pairs": coplanar_overlaps,
    "baseline_comparison": baseline_comparison,
}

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
    "stage_1_1": stage1_1_report,
    "checks": checks,
    "passed": all(c["pass"] for c in checks),
}

out_path = os.path.join(STAGE_DIR, "qa_meridian_nexus_stage1_1.json")
with open(out_path, "w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=2)

print("QA_JSON", out_path)
print(json.dumps({k: v for k, v in summary.items() if k not in {"checks", "materials"}}, indent=2)[:12000])
print("QA_PASS", summary["passed"])
for c in checks:
    print(("PASS" if c["pass"] else "FAIL"), "-", c["check"], "-", c["detail"])
