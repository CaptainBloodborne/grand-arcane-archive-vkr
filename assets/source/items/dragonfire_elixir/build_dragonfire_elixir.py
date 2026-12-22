"""Build the Dragonfire Elixir untextured silhouette study in live Blender.

Run in a dedicated/factory-startup scene (the script intentionally owns and
clears the current file). Geometry is authored in metres, Z up, front -Y.
Visual height is 0.160 m. The 0.070 x 0.160 x 0.070 m inventory envelope is
recorded as placement metadata only; the approved concept proportions are
preserved instead of squeezing the round flask to 7 cm width.
"""

from pathlib import Path
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ASSET_DIR = os.path.dirname(os.path.abspath(__file__))
if not os.path.isdir(ASSET_DIR):
    ASSET_DIR = str(Path(__file__).resolve().parent)
if ASSET_DIR not in sys.path:
    sys.path.insert(0, ASSET_DIR)

import importlib
import de_shape_common as common
importlib.reload(common)

from de_shape_common import (
    TAU, bead_loop, bezier_closed_outline, catmull_rom_chain, curved_shape_mesh,
    evaluated_bounds, lathe_body, mesh_from_data, revolved_loop, sweep_ribbon,
)

FONT_PATH = os.path.join(ASSET_DIR, "fonts", "PT_Serif_Bold.ttf")
BLEND_PATH = os.path.join(ASSET_DIR, "dragonfire_elixir_shape.blend")

# Flat, untextured shape-stage swatches (sRGB hex -> linear RGB for nodes).
PALETTE = {
    "vessel": "#B43A25",
    "cork": "#B98B60",
    "brass": "#B5873B",
    "parchment": "#E6D0A2",
    "ink": "#3E2819",
    "flame": "#E7A12C",
}

TOTAL_HEIGHT = 0.160
INVENTORY_ENVELOPE_M = (0.070, 0.160, 0.070)  # W x H x D
INVENTORY_ENVELOPE_CM = (7.0, 16.0, 7.0)


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear(hex_color):
    h = hex_color.lstrip("#")
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))


def make_clay_material(name, hex_color, roughness=0.62, specular=0.35):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    rgba = (*hex_to_linear(hex_color), 1.0)
    mat.diffuse_color = rgba
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    mat["asset_role"] = "untextured_shape_preview_swatch"
    mat["final_finish_applied"] = False
    mat["swatch_srgb_hex"] = hex_color
    return mat


# ---------------------------------------------------------------------------
# Clean scene and create the fresh collections
# ---------------------------------------------------------------------------

if bpy.context.object is not None and bpy.context.object.mode != "OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for coll in list(bpy.data.collections):
    bpy.data.collections.remove(coll)
for block in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
    for item in list(block):
        if item.users == 0:
            block.remove(item)
# Make repeated script runs deterministic: purge shape-stage datablocks from a
# previous run so material/font names never accumulate .001 suffixes.
for mat in list(bpy.data.materials):
    if mat.name.startswith(("DE_Shape_", "DE_Studio_")):
        bpy.data.materials.remove(mat, do_unlink=True)
for fnt in list(bpy.data.fonts):
    if fnt.filepath not in {"", "<builtin>"} and "PT_Serif" in (fnt.name + fnt.filepath):
        bpy.data.fonts.remove(fnt, do_unlink=True)
for world in list(bpy.data.worlds):
    if world.name.startswith("DE_Studio"):
        bpy.data.worlds.remove(world, do_unlink=True)

scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
scene.unit_settings.length_unit = "METERS"
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.render.image_settings.file_format = "PNG"

asset_coll = bpy.data.collections.new("Dragonfire_Elixir")
scene.collection.children.link(asset_coll)
vessel_coll = bpy.data.collections.new("DE_Vessel")
closure_coll = bpy.data.collections.new("DE_Closure")
label_coll = bpy.data.collections.new("DE_Label")
for child in (vessel_coll, closure_coll, label_coll):
    asset_coll.children.link(child)
studio_coll = bpy.data.collections.new("DE_PreviewStudio")
scene.collection.children.link(studio_coll)

root = bpy.data.objects.new("DE_Root", None)
root.empty_display_type = "PLAIN_AXES"
root.empty_display_size = 0.02
asset_coll.objects.link(root)
root["asset"] = "Dragonfire Elixir"
root["category"] = "apothecary potion"
root["element"] = "Fire"
root["rarity"] = "Common"
root["body_material"] = "opaque glazed ceramic"
root["closure"] = "cork and brass collar"
root["label_text"] = "FIRE"
root["label_typeface"] = "Archive serif (PT Serif Bold)"
root["liquid_surface_included"] = False
root["liquid_surface_rule"] = "Include a liquid surface only for glass; this vessel is opaque ceramic."
root["inventory_envelope_width_m"] = INVENTORY_ENVELOPE_M[0]
root["inventory_envelope_height_m"] = INVENTORY_ENVELOPE_M[1]
root["inventory_envelope_depth_m"] = INVENTORY_ENVELOPE_M[2]
root["inventory_axes"] = "game width (X) x height (Z) x depth (Y)"
root["inventory_bounds_role"] = "placement metadata only; do not squash approved visual proportions"
root["stage"] = "shape silhouette study - awaiting visual approval"

M_VESSEL = make_clay_material("DE_Shape_Vessel_AmberRed", PALETTE["vessel"], 0.58, 0.38)
M_CORK = make_clay_material("DE_Shape_Closure_Cork", PALETTE["cork"], 0.72, 0.25)
M_BRASS = make_clay_material("DE_Shape_Closure_Brass", PALETTE["brass"], 0.48, 0.45)
M_PARCH = make_clay_material("DE_Shape_Label_Parchment", PALETTE["parchment"], 0.68, 0.28)
M_INK = make_clay_material("DE_Shape_Label_Ink", PALETTE["ink"], 0.65, 0.25)
M_FLAME = make_clay_material("DE_Shape_Label_FlameAmber", PALETTE["flame"], 0.52, 0.35)


def tag(obj, role, layer):
    obj["asset_role"] = role
    obj["visual_layer"] = layer
    obj["untextured_shape_preview"] = True
    return obj


# ---------------------------------------------------------------------------
# Vessel: revolved opaque ceramic body, Gothic arch trim and frieze arcade
# ---------------------------------------------------------------------------

# Smooth outer profile from foot edge to top of neck, in (radius, z) metres.
PROFILE_SMOOTH = [
    (0.0340, -0.0800),
    (0.0372, -0.0794),
    (0.0390, -0.0778),
    (0.0392, -0.0760),
    (0.0372, -0.0738),
    (0.0342, -0.0720),
    (0.0318, -0.0700),
    (0.0322, -0.0682),
    (0.0358, -0.0664),
    (0.0408, -0.0632),
    (0.0468, -0.0588),
    (0.0520, -0.0538),
    (0.0558, -0.0490),
    (0.0578, -0.0455),
    (0.0590, -0.0418),
    (0.0598, -0.0360),
    (0.0600, -0.0280),
    (0.0599, -0.0180),
    (0.0595, -0.0060),
    (0.0584, 0.0060),
    (0.0558, 0.0170),
    (0.0517, 0.0270),
    (0.0462, 0.0352),
    (0.0398, 0.0415),
    (0.0330, 0.0460),
    (0.0270, 0.0492),
    (0.0232, 0.0518),
    (0.0212, 0.0545),
    (0.0205, 0.0570),
    (0.0202, 0.0594),
]
dense_profile = catmull_rom_chain(PROFILE_SMOOTH, samples_per_segment=8)
PROFILE_Z = np.array([p[1] for p in dense_profile], dtype=float)
PROFILE_R = np.array([p[0] for p in dense_profile], dtype=float)
R_MIN_Z, R_MAX_Z = float(PROFILE_Z[0]), float(PROFILE_Z[-1])


def r_of_z(z):
    return float(np.interp(z, PROFILE_Z, PROFILE_R))


def r_prime(z, eps=4e-4):
    z0 = max(R_MIN_Z, z - eps)
    z1 = min(R_MAX_Z, z + eps)
    return (r_of_z(z1) - r_of_z(z0)) / (z1 - z0)


def front_point(x, z, offset=0.0):
    rr = r_of_z(z) + offset
    return Vector((x, -math.sqrt(max(rr * rr - x * x, 1e-12)), z))


def front_normal(x, z):
    r = r_of_z(z)
    y = -math.sqrt(max(r * r - x * x, 1e-12))
    return Vector((x, y, -r * r_prime(z))).normalized()


def azimuth_point(phi, z, offset=0.0):
    r = r_of_z(z) + offset
    return Vector((r * math.sin(phi), -r * math.cos(phi), z))


def azimuth_normal(phi, z):
    return Vector((math.sin(phi), -math.cos(phi), -r_prime(z))).normalized()


body_profile = [(0.0, -0.0800)] + [(r, z) for r, z in dense_profile if z <= R_MAX_Z + 1e-9]
body_profile += [(0.0188, 0.0612), (0.0100, 0.0620), (0.0, 0.0620)]
body = tag(lathe_body(body_profile, 128, vessel_coll, M_VESSEL, root,
                      "Vessel_Body_OpaqueCeramic", sharp_angle_deg=52.0),
           "main opaque glazed ceramic flask, no liquid surface", "vessel")

# Horizontal raised band between the bulb and the lower frieze.
frieze_band = tag(revolved_loop(bead_loop(0.0585, -0.0445, 0.00135, 0.0022, 20),
                                128, vessel_coll, M_VESSEL, root,
                                "Vessel_FriezeBand", sharp_angle_deg=62.0),
                  "raised horizontal band above Gothic frieze", "vessel")
# Broad rounded foot ring.
foot_ring = tag(revolved_loop(bead_loop(0.0376, -0.0770, 0.0023, 0.00245, 20),
                              128, vessel_coll, M_VESSEL, root,
                              "Vessel_FootRing", sharp_angle_deg=62.0),
                "flared foot rim bead", "vessel")


def arch_path(ctrl, samples=11):
    half = catmull_rom_chain(ctrl, samples_per_segment=samples)
    half = [(max(0.0, x), z) for x, z in half]
    left = [(-x, z) for x, z in half]
    right = [(x, z) for x, z in reversed(half[:-1])]
    return left + right


OUTER_ARCH_CTRL = [
    (0.0410, -0.0442), (0.0430, -0.0360), (0.0444, -0.0240),
    (0.0450, -0.0090), (0.0438, 0.0040), (0.0403, 0.0142),
    (0.0342, 0.0226), (0.0254, 0.0293), (0.0138, 0.0340),
    (0.0000, 0.0374),
]
INNER_ARCH_CTRL = [
    (0.0367, -0.0442), (0.0385, -0.0360), (0.0397, -0.0240),
    (0.0400, -0.0100), (0.0388, 0.0020), (0.0355, 0.0112),
    (0.0300, 0.0186), (0.0220, 0.0246), (0.0118, 0.0287),
    (0.0000, 0.0314),
]


def make_arch_object(name, ctrl, width, height, embed):
    path_xz = arch_path(ctrl)
    pts = [front_point(x, z, 0.0) for x, z in path_xz]
    nrms = [front_normal(x, z) for x, z in path_xz]
    verts, faces = sweep_ribbon(pts, nrms, width, height, embed, closed=False)
    return tag(mesh_from_data(name, verts, faces, vessel_coll, M_VESSEL, root,
                              smooth=True, sharp_angle_deg=55.0, recalc_normals=True),
               "raised Gothic arch moulding", "vessel")


arch_outer = make_arch_object("Vessel_GothicArch_Outer", OUTER_ARCH_CTRL, 0.0042, 0.0023, 0.0007)
arch_inner = make_arch_object("Vessel_GothicArch_Inner", INNER_ARCH_CTRL, 0.0034, 0.0020, 0.0007)

# Wrapping Gothic lancet arcade on the lower skirt (16 modules, back included).
ARCADE_MODULES = 16
module_angle = TAU / ARCADE_MODULES
half_angle = module_angle * 0.335
arc_z_bot, arc_z_top = -0.0716, -0.0490
arc_verts, arc_faces = [], []


def append_ribbon(verts_acc, faces_acc, verts, faces):
    base = len(verts_acc)
    verts_acc.extend(verts)
    faces_acc.extend(tuple(base + i for i in f) for f in faces)


for k in range(ARCADE_MODULES):
    phi_c = k * module_angle
    left_path, right_path = [], []
    samples = 20
    for s in range(samples + 1):
        t = s / samples
        off = half_angle * (1.0 - t ** 1.55)
        z = arc_z_bot + (arc_z_top - arc_z_bot) * t
        left_path.append((phi_c - off, z))
        right_path.append((phi_c + off, z))
    path = left_path + list(reversed(right_path[:-1]))
    pts = [azimuth_point(phi, z, 0.0) for phi, z in path]
    nrms = [azimuth_normal(phi, z) for phi, z in path]
    v, f = sweep_ribbon(pts, nrms, 0.0026, 0.0017, 0.0008, closed=False)
    append_ribbon(arc_verts, arc_faces, v, f)

frieze_arcade = tag(mesh_from_data("Vessel_GothicFriezeArcade", arc_verts, arc_faces,
                                   vessel_coll, M_VESSEL, root, smooth=True,
                                   sharp_angle_deg=55.0, recalc_normals=True),
                    "raised Gothic lancet frieze, 16 modules around lower skirt", "vessel")

# ---------------------------------------------------------------------------
# Closure: brass collar and cork (separate layer, no liquid surface)
# ---------------------------------------------------------------------------

COLLAR_LOOP = [
    (0.0196, 0.0562), (0.0224, 0.0562), (0.0240, 0.0568),
    (0.0247, 0.0580), (0.0240, 0.0593), (0.0238, 0.0609),
    (0.0241, 0.0626), (0.0248, 0.0640), (0.0248, 0.0649),
    (0.0238, 0.0655), (0.0212, 0.0657), (0.0192, 0.0653),
    (0.0189, 0.0640), (0.0193, 0.0600), (0.0195, 0.0572),
]
collar = tag(revolved_loop(COLLAR_LOOP, 96, closure_coll, M_BRASS, root,
                           "Closure_BrassCollar", sharp_angle_deg=42.0),
             "brass ferrule collar", "closure")

CORK_SMOOTH = [
    (0.0196, 0.0615), (0.0194, 0.0635), (0.0197, 0.0660),
    (0.0201, 0.0700), (0.0207, 0.0745), (0.0212, 0.0780),
    (0.0208, 0.0792), (0.0192, 0.0799), (0.0135, 0.0800),
    (0.0075, 0.0800),
]
cork_dense = [(max(0.0, r), min(z, 0.0800)) for r, z in
              catmull_rom_chain(CORK_SMOOTH, samples_per_segment=6)]
cork_profile = [(0.0, 0.0615)] + cork_dense + [(0.0, 0.0800)]
cork = tag(lathe_body(cork_profile, 64, closure_coll, M_CORK, root,
                      "Closure_Cork", sharp_angle_deg=50.0),
           "tapered cork stopper", "closure")

# ---------------------------------------------------------------------------
# Label: curved bracket parchment plate, inset border, FIRE lettering, flame
# ---------------------------------------------------------------------------

PLATE_CX = 0.0
PLATE_CZ = -0.0275
PLATE_W = 0.0695
PLATE_H = 0.0285
PLATE_RX = 0.0060
PLATE_RZ = 0.0052
PLATE_OFFSET = 0.0012
PLATE_THICKNESS = 0.0018


def bracket_half_width(z_local, half_w, half_h, rx, rz):
    edge_z = half_h - rz
    az = abs(z_local)
    if az <= edge_z:
        return half_w
    t = min(1.0, (az - edge_z) / rz)
    return (half_w - rx) + rx * math.sqrt(max(0.0, 1.0 - t * t))


def bracket_boundary(half_w, half_h, rx, rz, straight_steps=6, arc_steps=8):
    pts = []
    edge_z = half_h - rz
    cx, cz = half_w - rx, edge_z

    def arc(cx_, cz_, a0, a1):
        for k in range(arc_steps):
            a = a0 + (a1 - a0) * k / (arc_steps - 1)
            pts.append((cx_ + rx * math.cos(a), cz_ + rz * math.sin(a)))

    # top straight, going left -> right
    for k in range(straight_steps + 1):
        t = k / straight_steps
        pts.append((-(half_w - rx) + 2 * (half_w - rx) * t, half_h))
    # top-right bracket arc: top -> right
    arc(cx, cz, math.pi / 2, 0.0)
    # right straight: top -> bottom
    for k in range(1, straight_steps):
        t = k / straight_steps
        pts.append((half_w, edge_z - 2 * edge_z * t))
    # bottom-right arc: right -> bottom
    arc(cx, -cz, 0.0, -math.pi / 2)
    # bottom straight: right -> left
    for k in range(1, straight_steps + 1):
        t = k / straight_steps
        pts.append(((half_w - rx) - 2 * (half_w - rx) * t, -half_h))
    # bottom-left arc: bottom -> left
    arc(-cx, -cz, -math.pi / 2, -math.pi)
    # left straight: bottom -> top
    for k in range(1, straight_steps):
        t = k / straight_steps
        pts.append((-half_w, -edge_z + 2 * edge_z * t))
    # top-left arc: left -> top
    arc(-cx, cz, math.pi, math.pi / 2)
    return pts


# Curved plate outer grid.
NX, NZ = 56, 24
plate_verts, plate_faces = [], []
for iz in range(NZ):
    v = iz / (NZ - 1)
    z_local = (v - 0.5) * PLATE_H
    hw = bracket_half_width(z_local, PLATE_W * 0.5, PLATE_H * 0.5, PLATE_RX, PLATE_RZ)
    z = PLATE_CZ + z_local
    for ix in range(NX):
        u = ix / (NX - 1)
        x = PLATE_CX + (u * 2.0 - 1.0) * hw
        plate_verts.append(tuple(front_point(x, z, PLATE_OFFSET)))
for iz in range(NZ - 1):
    for ix in range(NX - 1):
        a = iz * NX + ix
        b = a + 1
        c = a + NX + 1
        d = a + NX
        plate_faces.append((a, b, c, d))

plate_mesh = bpy.data.meshes.new("Label_ParchmentPlate_Mesh")
plate_mesh.from_pydata(plate_verts, [], plate_faces)
plate_mesh.update()
# Ensure the outer face points toward the front (-Y).
if plate_mesh.polygons[0].normal.y > 0.0:
    for poly in plate_mesh.polygons:
        poly.flip()
    plate_mesh.update()
plate = tag(common.link_object("Label_ParchmentPlate", plate_mesh, label_coll,
                               material=M_PARCH, parent=root, smooth=True),
            "curved bracket parchment plate", "label")
sol = plate.modifiers.new("Plate thickness inward", "SOLIDIFY")
sol.thickness = PLATE_THICKNESS
sol.offset = -1.0
sol.use_even_offset = True
sol.use_quality_normals = True
bev = plate.modifiers.new("Soft plate edge", "BEVEL")
bev.width = 0.00045
bev.segments = 2
bev.limit_method = "ANGLE"
bev.angle_limit = math.radians(45.0)

# Inset raised border line (follows the bracket shape).
BORDER_INSET_W = 0.0026
BORDER_INSET_H = 0.0021
bw = PLATE_W * 0.5 - BORDER_INSET_W
bh = PLATE_H * 0.5 - BORDER_INSET_H
brx = PLATE_RX - 0.0015
brz = PLATE_RZ - 0.0015
border_xz = bracket_boundary(bw, bh, brx, brz, straight_steps=7, arc_steps=8)
border_pts = [front_point(PLATE_CX + x, PLATE_CZ + z, 0.0) for x, z in border_xz]
border_nrms = [front_normal(PLATE_CX + x, PLATE_CZ + z) for x, z in border_xz]
bv, bf = sweep_ribbon(border_pts, border_nrms, 0.00095, PLATE_OFFSET + 0.00045,
                      0.0009, closed=True)
border = tag(mesh_from_data("Label_InsetBorder", bv, bf, label_coll, M_INK, root,
                            smooth=True, sharp_angle_deg=55.0, recalc_normals=True),
             "raised inset border line on parchment plate", "label")

# Archive serif lettering: exactly FIRE, remains an editable FONT object.
font_path = FONT_PATH if os.path.exists(FONT_PATH) else os.path.join(
    FONT_PATH)
font = bpy.data.fonts.load(font_path, check_existing=False)
font.name = "ArchiveSerif_PTSerifBold"
try:
    font.pack()
except Exception as exc:  # packing can fail only if already packed
    print("Font pack note:", exc)

text_curve = bpy.data.curves.new("Label_FIRE_Text_Curve", "FONT")
text_curve.body = "FIRE"
text_curve.font = font
text_curve.align_x = "CENTER"
text_curve.align_y = "CENTER"
text_curve.size = 1.0
text_curve.resolution_u = 16
text_curve.extrude = 0.0
text_obj = bpy.data.objects.new("Label_FIRE_Text", text_curve)
label_coll.objects.link(text_obj)
text_obj.parent = root
text_obj.data.materials.append(M_INK)
tag(text_obj, "editable Archive-serif FIRE lettering", "label")

bpy.context.view_layer.update()
TEXT_TARGET_WIDTH = 0.0505
bb = [Vector(corner) for corner in text_obj.bound_box]
xmin, xmax = min(c.x for c in bb), max(c.x for c in bb)
ymin, ymax = min(c.y for c in bb), max(c.y for c in bb)
scale_factor = TEXT_TARGET_WIDTH / max(xmax - xmin, 1e-9)
text_curve.size = scale_factor
bpy.context.view_layer.update()
bb = [Vector(corner) for corner in text_obj.bound_box]
xmin, xmax = min(c.x for c in bb), max(c.x for c in bb)
ymin, ymax = min(c.y for c in bb), max(c.y for c in bb)
cx_local = 0.5 * (xmin + xmax)
cy_local = 0.5 * (ymin + ymax)
text_obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
text_obj.location = (PLATE_CX - cx_local, -0.085, PLATE_CZ - cy_local)
bpy.context.view_layer.update()

wrap = text_obj.modifiers.new("Conform to curved parchment plate", "SHRINKWRAP")
wrap.target = plate
wrap.wrap_method = "PROJECT"
# The FONT object is rotated +90 degrees about X, so its local Z axis points
# toward world -Y: project along local Z to hit the curved plate behind it.
wrap.use_project_x = False
wrap.use_project_y = False
wrap.use_project_z = True
wrap.use_negative_direction = True
wrap.use_positive_direction = True
wrap.wrap_mode = "ON_SURFACE"
wrap.offset = 0.00045
print("FIRE text bounds (local):", round(xmax - xmin, 5), round(ymax - ymin, 5))

# Split amber flame: two separate editable low-relief curved shapes.
FLAME_Z_BOTTOM = -0.0096
FLAME_SCALE_X = 0.0150
FLAME_SCALE_Y = 0.0322
FLAME_CX = 0.0

MAIN_FLAME_SEGMENTS = [
    ((-0.08, 0.015), (-0.42, 0.03), (-0.92, 0.22), (-0.86, 0.46)),
    ((-0.86, 0.46), (-0.82, 0.67), (-0.64, 0.77), (-0.40, 0.84)),
    ((-0.40, 0.84), (-0.18, 0.91), (0.00, 0.99), (0.08, 1.00)),
    ((0.08, 1.00), (0.22, 0.91), (0.34, 0.80), (0.26, 0.70)),
    ((0.26, 0.70), (0.19, 0.58), (0.04, 0.52), (-0.14, 0.46)),
    ((-0.14, 0.46), (-0.28, 0.36), (-0.24, 0.12), (-0.08, 0.015)),
]
SECOND_FLAME_SEGMENTS = [
    ((0.12, 0.015), (0.50, 0.02), (0.90, 0.20), (0.86, 0.40)),
    ((0.86, 0.40), (0.84, 0.54), (0.76, 0.63), (0.64, 0.68)),
    ((0.64, 0.68), (0.54, 0.72), (0.44, 0.76), (0.36, 0.76)),
    ((0.36, 0.76), (0.30, 0.71), (0.26, 0.64), (0.24, 0.57)),
    ((0.24, 0.57), (0.20, 0.50), (0.12, 0.45), (0.04, 0.40)),
    ((0.04, 0.40), (-0.02, 0.34), (-0.02, 0.26), (0.06, 0.20)),
    ((0.06, 0.20), (0.14, 0.13), (0.18, 0.06), (0.12, 0.015)),
]


def make_flame(name, bezier_segments):
    outline = bezier_closed_outline(bezier_segments)

    def map_uv(u, v):
        x = FLAME_CX + u * FLAME_SCALE_X
        z = FLAME_Z_BOTTOM + v * FLAME_SCALE_Y
        return tuple(front_point(x, z, 0.00065))

    mesh = curved_shape_mesh(outline, map_uv, subdivisions=3, name=name)
    mesh.update()
    if mesh.polygons and mesh.polygons[0].normal.y > 0.0:
        for poly in mesh.polygons:
            poly.flip()
        mesh.update()
    obj = common.link_object(name, mesh, label_coll, material=M_FLAME, parent=root, smooth=True)
    tag(obj, "split amber flame - separate editable shape", "label")
    sm = obj.modifiers.new("Low relief outward", "SOLIDIFY")
    sm.thickness = 0.00105
    sm.offset = 1.0
    sm.use_even_offset = True
    # No Bevel modifier here: the pointed flame base cusp collapses bevel
    # faces into zero-area slivers, and the 1.05 mm relief rim already reads
    # cleanly at preview and gameplay distance.
    return obj


flame_main = make_flame("Label_Flame_Main", MAIN_FLAME_SEGMENTS)
flame_second = make_flame("Label_Flame_Secondary", SECOND_FLAME_SEGMENTS)

# ---------------------------------------------------------------------------
# Centre the visual asset bounds exactly on the root origin
# ---------------------------------------------------------------------------

bpy.context.view_layer.update()
asset_objects = list(vessel_coll.objects) + list(closure_coll.objects) + list(label_coll.objects)
dg = bpy.context.evaluated_depsgraph_get()
mins, maxs = evaluated_bounds(asset_objects, dg)
center = (mins + maxs) * 0.5
print("Pre-centre bounds:", mins.tolist(), maxs.tolist(), "centre:", center.tolist())
for obj in asset_objects:
    if obj.type == "MESH":
        # Bake the centring into the editable mesh data so every mesh object
        # keeps a clean identity transform under the origin-centred root.
        for vert in obj.data.vertices:
            vert.co.x -= float(center[0])
            vert.co.y -= float(center[1])
            vert.co.z -= float(center[2])
        obj.data.update()
    elif obj.type == "FONT":
        obj.location.x -= float(center[0])
        obj.location.y -= float(center[1])
        obj.location.z -= float(center[2])
bpy.context.view_layer.update()

# Store the build context for de_shape_studio.py.
bpy.app.driver_namespace["de_shape_context"] = {
    "asset_objects": asset_objects,
    "asset_coll": asset_coll,
    "vessel_coll": vessel_coll,
    "closure_coll": closure_coll,
    "label_coll": label_coll,
    "studio_coll": studio_coll,
    "root": root,
    "plate": plate,
    "text_obj": text_obj,
    "font": font,
    "blend_path": BLEND_PATH,
    "asset_dir": ASSET_DIR,
}
print("DRAGONFIRE_ELIXIR_ASSET_BUILT", len(asset_objects), "objects")
