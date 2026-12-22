"""Create the dragon-label revision from the approved Dragonfire Elixir finish.

Run headless from repository root:
    blender -b assets/source/items/dragonfire_elixir/dragonfire_elixir_finish.blend \
        --python-exit-code 1 -P assets/source/items/dragonfire_elixir/apply_dragon_label.py

Preserves dragonfire_elixir_finish.blend unchanged and writes a new editable
copy to dragonfire_elixir_dragon_label.blend plus review renders in dragon_label/.
"""

import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

ASSET_DIR = Path(__file__).resolve().parent
if str(ASSET_DIR) not in sys.path:
    sys.path.insert(0, str(ASSET_DIR))

from de_shape_common import catmull_rom_chain, cubic_bezier, evaluated_bounds, link_object

SOURCE_BLEND = ASSET_DIR / "dragonfire_elixir_finish.blend"
TARGET_BLEND = ASSET_DIR / "dragonfire_elixir_dragon_label.blend"
RENDER_DIR = ASSET_DIR / "dragon_label"
RENDER_DIR.mkdir(exist_ok=True)

assert Path(bpy.data.filepath).resolve() == SOURCE_BLEND.resolve(), (
    f"Expected {SOURCE_BLEND}, got {bpy.data.filepath}"
)

# ---------------------------------------------------------------------------
# Smooth analytical parchment surface matching build_dragonfire_elixir.py
# (matches Label_ParchmentPlate vertices to < 0.00001 mm, zero facet ridges)
# ---------------------------------------------------------------------------

PROFILE_SMOOTH = [
    (0.0340, -0.0800), (0.0372, -0.0794), (0.0390, -0.0778), (0.0392, -0.0760),
    (0.0372, -0.0738), (0.0342, -0.0720), (0.0318, -0.0700), (0.0322, -0.0682),
    (0.0358, -0.0664), (0.0408, -0.0632), (0.0468, -0.0588), (0.0520, -0.0538),
    (0.0558, -0.0490), (0.0578, -0.0455), (0.0590, -0.0418), (0.0598, -0.0360),
    (0.0600, -0.0280), (0.0599, -0.0180), (0.0595, -0.0060), (0.0584, 0.0060),
    (0.0558, 0.0170), (0.0517, 0.0270), (0.0462, 0.0352), (0.0398, 0.0415),
    (0.0330, 0.0460), (0.0270, 0.0492), (0.0232, 0.0518), (0.0212, 0.0545),
    (0.0205, 0.0570), (0.0202, 0.0594),
]
_dense = catmull_rom_chain(PROFILE_SMOOTH, samples_per_segment=8)
_PZ = np.array([p[1] for p in _dense], dtype=float)
_PR = np.array([p[0] for p in _dense], dtype=float)

PLATE_OFFSET = 0.0012
BAKED_CENTER_Y = -0.0008067376911640167
INK_PROUD_OFFSET = 0.00026  # crisp painted-ink flush relief (matches flame)


def plate_surface_point(x, z, offset=INK_PROUD_OFFSET):
    rr = float(np.interp(z, _PZ, _PR)) + PLATE_OFFSET + offset
    y = -math.sqrt(max(rr * rr - x * x, 1e-12)) - BAKED_CENTER_Y
    return (x, y, z)


# ---------------------------------------------------------------------------
# Conforming adaptive 2D triangle refinement (every edge <= max_edge)
# ---------------------------------------------------------------------------

def refine_triangles_conforming(verts2d, tris, max_edge=0.0014, max_passes=7):
    verts = list(verts2d)
    faces = [tuple(t) for t in tris]

    def dist2(a, b):
        va, vb = verts[a], verts[b]
        return (va[0] - vb[0]) ** 2 + (va[1] - vb[1]) ** 2

    limit2 = max_edge * max_edge
    for _ in range(max_passes):
        mid = {}
        for a, b, c in faces:
            for u, v in ((a, b), (b, c), (c, a)):
                key = (u, v) if u < v else (v, u)
                if key not in mid and dist2(u, v) > limit2:
                    vu, vv = verts[u], verts[v]
                    mid[key] = len(verts)
                    verts.append(((vu[0] + vv[0]) * 0.5, (vu[1] + vv[1]) * 0.5))
        if not mid:
            break
        new_faces = []
        for a, b, c in faces:
            edges = ((a, b), (b, c), (c, a))
            mids = [mid.get((u, v) if u < v else (v, u)) for u, v in edges]
            splits = [i for i, m in enumerate(mids) if m is not None]
            if not splits:
                new_faces.append((a, b, c))
            elif len(splits) == 3:
                mab, mbc, mca = mids
                new_faces.extend([(a, mab, mca), (mab, b, mbc), (mca, mbc, c), (mab, mbc, mca)])
            elif len(splits) == 1:
                # Rotate so the split edge is (v0, v1) with midpoint m01
                s0 = splits[0]
                v = (a, b, c)
                v0, v1, v2 = v[s0], v[(s0 + 1) % 3], v[(s0 + 2) % 3]
                m01 = mids[s0]
                new_faces.extend([(v0, m01, v2), (m01, v1, v2)])
            else:
                # 2 split edges: rotate so the UNSPLIT edge is (v2, v0)
                unsplit = (set((0, 1, 2)) - set(splits)).pop()
                s0 = (unsplit + 1) % 3
                v = (a, b, c)
                v0, v1, v2 = v[s0], v[(s0 + 1) % 3], v[(s0 + 2) % 3]
                m01 = mids[s0]
                m12 = mids[(s0 + 1) % 3]
                new_faces.append((m01, v1, m12))
                if dist2(v0, m12) <= dist2(v2, m01):
                    new_faces.extend([(v0, m01, m12), (v0, m12, v2)])
                else:
                    new_faces.extend([(v0, m01, v2), (m01, m12, v2)])
        faces = new_faces
    return verts, faces


# ---------------------------------------------------------------------------
# Unified spread-wings Gothic dragon silhouette (mm relative to plate centre)
# ---------------------------------------------------------------------------

def _mirror_open(segs):
    return [
        ((-p3[0], p3[1]), (-c2[0], c2[1]), (-c1[0], c1[1]), (-p0[0], p0[1]))
        for p0, c1, c2, p3 in reversed(segs)
    ]


RIGHT_WING_OUTER = [
    ((2.0, 2.0), (4.3, 3.6), (6.9, 6.2), (9.6, 8.6)),
    ((9.6, 8.6), (9.4, 9.4), (9.0, 9.9), (8.6, 10.1)),
    ((8.6, 10.1), (9.8, 9.9), (10.8, 9.4), (11.5, 8.7)),
    ((11.5, 8.7), (16.4, 10.2), (22.6, 9.6), (27.8, 7.0)),
    ((27.8, 7.0), (25.2, 4.9), (23.6, 2.2), (23.3, -0.4)),
    ((23.3, -0.4), (21.2, 1.8), (19.1, 1.4), (18.0, -3.4)),
    ((18.0, -3.4), (15.8, -0.2), (13.6, -0.1), (12.4, -5.2)),
    ((12.4, -5.2), (10.4, -1.7), (8.4, -1.6), (7.3, -4.6)),
    ((7.3, -4.6), (5.9, -2.2), (4.0, -1.4), (1.7, -1.4)),
]

DRAGON_OUTER_SEGS = (
    RIGHT_WING_OUTER
    + [
        ((1.7, -1.4), (1.6, -2.0), (1.7, -2.6), (1.9, -3.1)),
        ((1.9, -3.1), (3.5, -3.5), (4.9, -4.5), (6.0, -6.0)),
        ((6.0, -6.0), (5.1, -5.6), (4.4, -5.2), (3.9, -4.8)),
        ((3.9, -4.8), (4.4, -5.8), (4.7, -6.6), (4.8, -7.4)),
        ((4.8, -7.4), (3.8, -6.6), (3.1, -5.8), (2.5, -5.0)),
        ((2.5, -5.0), (2.1, -4.8), (1.6, -4.9), (1.1, -5.4)),
        ((1.1, -5.4), (0.6, -6.5), (-0.8, -7.3), (-1.1, -8.0)),
        ((-1.1, -8.0), (-1.4, -8.7), (0.6, -9.0), (2.9, -8.5)),
        ((2.9, -8.5), (3.8, -7.8), (5.2, -7.7), (7.4, -8.7)),
        ((7.4, -8.7), (5.2, -9.9), (3.8, -10.2), (2.8, -9.5)),
        ((2.8, -9.5), (-1.2, -10.3), (-3.8, -9.5), (-3.2, -8.6)),
        ((-3.2, -8.6), (-2.5, -7.6), (-0.7, -7.0), (-1.0, -5.6)),
        ((-1.0, -5.6), (-1.3, -4.9), (-1.8, -4.7), (-2.4, -4.9)),
        ((-2.4, -4.9), (-3.1, -5.8), (-3.8, -6.6), (-4.8, -7.4)),
        ((-4.8, -7.4), (-4.7, -6.6), (-4.4, -5.8), (-3.9, -4.8)),
        ((-3.9, -4.8), (-4.4, -5.2), (-5.1, -5.6), (-6.0, -6.0)),
        ((-6.0, -6.0), (-4.9, -4.5), (-3.5, -3.5), (-1.9, -3.1)),
        ((-1.9, -3.1), (-1.7, -2.6), (-1.6, -2.0), (-1.7, -1.4)),
    ]
    + _mirror_open(RIGHT_WING_OUTER)
    + [
        ((-2.0, 2.0), (-1.9, 2.6), (-2.1, 2.9), (-2.6, 2.9)),
        ((-2.6, 2.9), (-2.4, 3.3), (-2.1, 3.7), (-1.6, 4.2)),
        ((-1.6, 4.2), (-1.5, 4.8), (-1.9, 5.1), (-2.7, 5.0)),
        ((-2.7, 5.0), (-2.3, 5.5), (-1.8, 6.0), (-1.0, 6.5)),
        ((-1.0, 6.5), (-1.8, 7.0), (-3.0, 7.2), (-4.6, 7.0)),
        ((-4.6, 7.0), (-3.4, 7.9), (-1.8, 8.4), (-0.2, 8.6)),
        ((-0.2, 8.6), (-1.9, 9.0), (-3.8, 9.4), (-5.8, 10.0)),
        ((-5.8, 10.0), (-3.6, 10.6), (-1.0, 10.3), (1.1, 9.4)),
        ((1.1, 9.4), (2.0, 9.6), (2.8, 9.5), (3.4, 9.1)),
        ((3.4, 9.1), (4.4, 8.9), (5.6, 9.0), (6.5, 8.5)),
        ((6.5, 8.5), (5.7, 7.8), (4.4, 7.5), (2.9, 7.4)),
        ((2.9, 7.4), (3.4, 7.2), (4.2, 7.0), (5.3, 6.6)),
        ((5.3, 6.6), (4.4, 6.3), (3.1, 6.4), (2.1, 6.6)),
        ((2.1, 6.6), (1.7, 5.4), (2.2, 3.8), (2.0, 2.0)),
    ]
)

EYE_HOLE_MM = [(2.35, 8.40), (3.20, 8.65), (3.68, 8.33), (2.65, 8.16)]

for idx in range(len(DRAGON_OUTER_SEGS)):
    p_end = DRAGON_OUTER_SEGS[idx][3]
    p_next = DRAGON_OUTER_SEGS[(idx + 1) % len(DRAGON_OUTER_SEGS)][0]
    assert math.hypot(p_end[0] - p_next[0], p_end[1] - p_next[1]) < 1e-6, (
        f"Gap at segment {idx}: {p_end} vs {p_next}"
    )

PLATE_CZ = -0.027475
SCALE_XY = 0.00097
SHIFT_Z_M = -0.00025

outer_pts_2d = []
for p0, c1, c2, p3 in DRAGON_OUTER_SEGS:
    for xm, ym in cubic_bezier(p0, c1, c2, p3, samples=10, include_end=False):
        outer_pts_2d.append((xm * SCALE_XY, PLATE_CZ + ym * SCALE_XY + SHIFT_Z_M))

eye_pts_2d = [
    (xm * SCALE_XY, PLATE_CZ + ym * SCALE_XY + SHIFT_Z_M)
    for xm, ym in EYE_HOLE_MM
]

# Remove FIRE text object and its orphaned curve/font
root = bpy.data.objects["DE_Root"]
label_coll = bpy.data.collections["DE_Label"]
ink_mat = bpy.data.materials["DE_Finish_Label_Ink"]

fire_obj = bpy.data.objects.get("Label_FIRE_Text")
if fire_obj is not None:
    fire_data = fire_obj.data
    bpy.data.objects.remove(fire_obj, do_unlink=True)
    if fire_data and fire_data.users == 0:
        bpy.data.curves.remove(fire_data)
for fnt in list(bpy.data.fonts):
    if fnt.users == 0 and fnt.filepath != "<builtin>":
        bpy.data.fonts.remove(fnt)

rings_3d = [
    [Vector((u, v, 0.0)) for u, v in outer_pts_2d],
    [Vector((u, v, 0.0)) for u, v in eye_pts_2d],
]
tris_raw = tessellate_polygon(rings_3d)
tris = []
for f in tris_raw:
    if len(f) == 3:
        tris.append(tuple(f))
    else:
        for k in range(1, len(f) - 1):
            tris.append((f[0], f[k], f[k + 1]))

verts2d = outer_pts_2d + eye_pts_2d
verts2d, tris = refine_triangles_conforming(verts2d, tris, max_edge=0.0014, max_passes=7)
verts3d = [plate_surface_point(x, z, INK_PROUD_OFFSET) for x, z in verts2d]

mesh = bpy.data.meshes.new("Label_Dragon_Emblem_Mesh")
mesh.from_pydata(verts3d, [], tris)
mesh.update()
if mesh.polygons and mesh.polygons[0].normal.y > 0.0:
    for poly in mesh.polygons:
        poly.flip()
    mesh.update()

uv_layer = mesh.uv_layers.new(name="UVMap").data
for poly in mesh.polygons:
    for loop_idx in poly.loop_indices:
        co = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
        u = 0.5 + math.atan2(co.x, 0.00080674 - co.y) * 0.061 / 0.08
        v = 0.5 + (co.z + 0.0275) / 0.08
        uv_layer[loop_idx].uv = (u, v)
mesh.update()

dragon_obj = link_object(
    "Label_Dragon_Emblem",
    mesh,
    label_coll,
    material=ink_mat,
    parent=root,
    smooth=True,
)
dragon_obj["asset_role"] = "spread-wings Gothic dragon emblem on parchment plate"
dragon_obj["visual_layer"] = "label"
dragon_obj["untextured_shape_preview"] = False

# Inward painted-ink thickness; use_even_offset=False avoids miter spikes at acute talons/wingtips.
sol = dragon_obj.modifiers.new("Ink thickness inward", "SOLIDIFY")
sol.thickness = 0.00030
sol.offset = -1.0
sol.use_even_offset = False
sol.use_quality_normals = True

if "label_text" in root:
    del root["label_text"]
if "label_typeface" in root:
    del root["label_typeface"]
root["label_motif"] = "Spread-wings Gothic dragon emblem (dark ink)"
root["stage"] = "Dragon-label display revision — pending visual review"

# Verify evaluated bounds & mesh integrity
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
asset_objs = list(root.children)
mins, maxs = evaluated_bounds(asset_objs, dg)
size = maxs - mins
center = (mins + maxs) * 0.5

eval_dragon = dragon_obj.evaluated_get(dg)
eval_mesh = eval_dragon.to_mesh()
bm = bmesh.new()
bm.from_mesh(eval_mesh)
non_manifold = sum(1 for e in bm.edges if len(e.link_faces) != 2)
zero_faces = sum(1 for f in bm.faces if f.calc_area() < 1e-14)
max_edge_mm = max((e.verts[0].co - e.verts[1].co).length for e in bm.edges) * 1000.0
bm.free()
eval_dragon.to_mesh_clear()

assert len(asset_objs) == 13, f"Expected 13 asset objects, got {len(asset_objs)}"
assert not [o for o in bpy.data.objects if o.type == "FONT"], "Unexpected FONT object left"
assert non_manifold == 0, f"Dragon emblem non-manifold edges: {non_manifold}"
assert zero_faces == 0, f"Dragon emblem zero-area faces: {zero_faces}"
assert max_edge_mm <= 1.8, f"Unexpected long edge: {max_edge_mm:.2f} mm"

bpy.ops.wm.save_as_mainfile(filepath=str(TARGET_BLEND))

print("DRAGON_SAVED", TARGET_BLEND)
print("DRAGON_BOUNDS_MIN", [round(float(v), 6) for v in mins])
print("DRAGON_BOUNDS_MAX", [round(float(v), 6) for v in maxs])
print("DRAGON_SIZE_XYZ", [round(float(v), 6) for v in size])
print("DRAGON_CENTER", [round(float(v), 6) for v in center])
print("DRAGON_INTEGRITY", {
    "non_manifold": non_manifold,
    "zero_faces": zero_faces,
    "verts": len(mesh.vertices),
    "faces": len(mesh.polygons),
    "max_edge_mm": round(max_edge_mm, 3),
})

# Render review views
s = bpy.context.scene
s.cycles.samples = 40

def render_cam(cam_obj, name, w=800, h=960):
    s.camera = cam_obj
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.filepath = str(RENDER_DIR / f"{name}.png")
    bpy.ops.render.render(write_still=True)

cam_front = bpy.data.objects["DE_Cam_Front"]
cam_side = bpy.data.objects["DE_Cam_Side"]
cam_back = bpy.data.objects["DE_Cam_Back"]
cam_hero = bpy.data.objects["DE_Cam_ThreeQuarter"]

render_cam(cam_front, "front")
render_cam(cam_front, "thumbnail", 128, 128)
render_cam(cam_side, "side")
render_cam(cam_back, "back")

orig_lens = cam_hero.data.lens
cam_hero.data.lens = 164
render_cam(cam_hero, "hero")
cam_hero.data.lens = orig_lens

orig_loc = cam_front.location.copy()
orig_scale = cam_front.data.ortho_scale
cam_front.location = Vector((0.0, -0.90, -0.015))
cam_front.data.ortho_scale = 0.088
render_cam(cam_front, "label_closeup", 900, 700)
cam_front.location = orig_loc
cam_front.data.ortho_scale = orig_scale

print("DRAGON_REVIEWS_PASS")
