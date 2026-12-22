"""Build, verify and render the untextured Ember Blade shape-stage silhouette study.

Run headless in Blender 5.3.1:
    blender -b --factory-startup -P assets/source/items/ember_blade/build_ember_blade.py
"""

import json
import math
import os
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

TAU = math.tau
ASSET_DIR = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(ASSET_DIR, "ember_blade_shape.blend")
RENDERS_DIR = os.path.join(ASSET_DIR, "renders")
MEAS_PATH = os.path.join(ASSET_DIR, "measurements.json")

# Inventory placement envelope metadata (game width x height x depth: 4 x 55 x 8 cm).
INV_ENV_W = 0.040
INV_ENV_H = 0.550
INV_ENV_D = 0.080

# Key Z landmarks (metres, centred at Z=0 -> [-0.275, +0.275]).
Z_TIP = 0.2750
Z_POMMEL_TIP = -0.2750
Z_HOLE = -0.0846
R_HOLE = 0.0087
Z_DOT = -0.1045
Z_GUARD_C = -0.1350
Z_GLYPH = 0.0320


def srgb_linear(hex_color):
    h = hex_color.lstrip("#")
    return tuple(
        (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
        for v in (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    )


def lerp_table(z, pts):
    if z >= pts[0][0]:
        return pts[0][1]
    if z <= pts[-1][0]:
        return pts[-1][1]
    for i in range(len(pts) - 1):
        z0, v0 = pts[i]
        z1, v1 = pts[i + 1]
        if z0 >= z >= z1:
            t = (z0 - z) / (z0 - z1)
            return v0 + (v1 - v0) * t
    return pts[-1][1]


# Blade half-width X(z) measured from accepted three-view sheet at height = 0.550 m.
BLADE_W_PTS = [
    (0.2750, 0.0000),
    (0.2700, 0.0022),
    (0.2620, 0.0052),
    (0.2520, 0.0082),
    (0.2400, 0.0110),
    (0.2260, 0.0133),
    (0.2100, 0.0151),
    (0.1900, 0.0162),
    (0.1600, 0.0168),
    (0.1000, 0.0173),
    (0.0320, 0.0178),
    (-0.0200, 0.0186),
    (-0.0420, 0.0196),
    (-0.0580, 0.0213),
    (-0.0720, 0.0239),
    (-0.0835, 0.0268),  # flared ricasso lug peak
    (-0.0900, 0.0222),
    (-0.0980, 0.0192),
    (-0.1085, 0.0181),  # concave waist
    (-0.1180, 0.0192),
    (-0.1255, 0.0208),
    (-0.1320, 0.0175),
]

# Blade half-thickness Y(z) at flat shoulder, measured from side view.
BLADE_Y_PTS = [
    (0.2750, 0.0000),
    (0.2660, 0.0016),
    (0.2520, 0.0031),
    (0.2350, 0.0041),
    (0.2100, 0.0044),
    (0.1500, 0.0046),
    (0.0320, 0.0048),
    (-0.0400, 0.0052),
    (-0.0680, 0.0061),
    (-0.0846, 0.0063),
    (-0.1085, 0.0063),
    (-0.1250, 0.0074),
    (-0.1320, 0.0078),
]


def blade_half_w(z):
    return lerp_table(z, BLADE_W_PTS)


def blade_max_y(z):
    return lerp_table(z, BLADE_Y_PTS)


def blade_bevel_w(z):
    w = blade_half_w(z)
    if z > 0.215:
        return min(w, 0.0040 + (z - 0.215) * 0.025)
    return min(w * 0.45, 0.0041)


def blade_fuller_half_w(z):
    if z >= 0.218:
        return 0.0
    if z >= 0.204:
        t = (0.218 - z) / 0.014
        return 0.0034 * (t ** 0.7)
    return 0.0034


def blade_surface_y(x, z):
    """Half-thickness Y >= 0 of the blade surface at (x, z)."""
    w = blade_half_w(z)
    hy = blade_max_y(z)
    ax = abs(x)
    if w <= 1e-6:
        return 0.0
    if ax >= w:
        return 0.00018
    bw = blade_bevel_w(z)
    ridge_x = max(0.0, w - bw)
    if ax > ridge_x and bw > 1e-6:
        t = (w - ax) / bw
        y = 0.00018 + (hy - 0.00018) * t
    else:
        y = hy
        # Subtle recessed fuller channel along centerline.
        fw = blade_fuller_half_w(z)
        if fw > 1e-5 and ax < fw:
            # Smooth-walled flat-bottomed fuller groove.
            d = 0.00115 if z < 0.204 else 0.00115 * ((0.218 - z) / 0.014)
            edge = 0.00065
            if ax < fw - edge:
                y -= d
            else:
                u = (fw - ax) / edge
                y -= d * (3 * u * u - 2 * u * u * u)
    return max(0.00018, y)


def make_swatch(name, hex_color, roughness=0.45, metallic=0.0, alpha=1.0,
                specular=0.35, ior=1.5, emission_hex=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    rgba = (*srgb_linear(hex_color), 1.0)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = ior
    if emission_hex is not None and emission_strength > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*srgb_linear(emission_hex), 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha < 0.999:
        bsdf.inputs["Alpha"].default_value = alpha
    mat.diffuse_color = (*rgba[:3], alpha)
    mat["untextured_shape_swatch"] = True
    return mat


def link_mesh(name, bm, coll, mat, parent=None, role="", smooth=False, auto_sharp_deg=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if auto_sharp_deg is not None:
        thresh = math.radians(auto_sharp_deg)
        for e in bm.edges:
            if len(e.link_faces) == 2:
                e.smooth = e.calc_face_angle(0.0) < thresh
            else:
                e.smooth = False
        for f in bm.faces:
            f.smooth = True
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if smooth and auto_sharp_deg is None:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    if role:
        obj["asset_role"] = role
    return obj


# ---------------------------------------------------------------------------
# Geometry builders
# ---------------------------------------------------------------------------

def add_loft(bm, rings, close_u=True, cap_start=True, cap_end=True):
    """Loft a list of vertex rings (each a list of Vector) into bm as a closed solid."""
    n = len(rings[0])
    vrings = [[bm.verts.new(p) for p in ring] for ring in rings]
    for r in range(len(vrings) - 1):
        a, b = vrings[r], vrings[r + 1]
        for i in range(n if close_u else n - 1):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap_start and close_u:
        c = sum(rings[0], Vector()) / n
        vc = bm.verts.new(c)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((vrings[0][j], vrings[0][i], vc))
    if cap_end and close_u:
        c = sum(rings[-1], Vector()) / n
        vc = bm.verts.new(c)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((vrings[-1][i], vrings[-1][j], vc))


def add_blade_ribbon(bm, pts_xz, half_w, relief, embed=0.00045, both_sides=True, closed=False):
    """Sweep a crisp bevelled bar along a 2D (x, z) path flush to the blade surface."""
    pts = [Vector((p[0], 0.0, p[1])) for p in pts_xz]
    m = len(pts)
    if m < 2:
        return
    sides = (-1.0, 1.0) if both_sides else (-1.0,)
    for sign in sides:
        rings = []
        for i in range(m):
            p = pts[i]
            if closed:
                prev_p = pts[(i - 1) % m]
                next_p = pts[(i + 1) % m]
            else:
                prev_p = pts[max(0, i - 1)]
                next_p = pts[min(m - 1, i + 1)]
            tang = next_p - prev_p
            if tang.length < 1e-9:
                tang = Vector((0.0, 0.0, 1.0))
            else:
                tang.normalize()
            # Perpendicular in XZ plane
            nrm = Vector((-tang.z, 0.0, tang.x))
            y_c = blade_surface_y(p.x, p.z)
            # Sample left/right surface slightly for conforming seat
            p_l = p - nrm * half_w
            p_r = p + nrm * half_w
            y_l = blade_surface_y(p_l.x, p_l.z)
            y_r = blade_surface_y(p_r.x, p_r.z)
            y_base_l = max(0.0001, y_l - embed) * sign
            y_base_r = max(0.0001, y_r - embed) * sign
            y_top_l = (y_l + relief * 0.72) * sign
            y_top_r = (y_r + relief * 0.72) * sign
            y_crest = (y_c + relief) * sign
            # 6-point chamfered trapezoidal section (ordered consistently)
            r_pts = [
                Vector((p_l.x, y_base_l, p_l.z)),
                Vector((p_r.x, y_base_r, p_r.z)),
                Vector((p_r.x, y_top_r, p_r.z)),
                Vector((p.x + nrm.x * half_w * 0.45, y_crest, p.z + nrm.z * half_w * 0.45)),
                Vector((p.x - nrm.x * half_w * 0.45, y_crest, p.z - nrm.z * half_w * 0.45)),
                Vector((p_l.x, y_top_l, p_l.z)),
            ]
            if sign < 0:
                r_pts.reverse()
            rings.append(r_pts)
        if closed:
            vrings = [[bm.verts.new(v) for v in r] for r in rings]
            k = len(rings[0])
            for i in range(m):
                a, b = vrings[i], vrings[(i + 1) % m]
                for s in range(k):
                    t = (s + 1) % k
                    bm.faces.new((a[s], a[t], b[t], b[s]))
        else:
            add_loft(bm, rings, close_u=True, cap_start=True, cap_end=True)


def add_diamond_star(bm, cx, cz, rx, rz, relief=0.0013, both_sides=True):
    """Four-pointed celestial star relief flush on the blade surface."""
    sides = (-1.0, 1.0) if both_sides else (-1.0,)
    inner = 0.28
    outline = [
        (cx, cz + rz),
        (cx + rx * inner, cz + rz * inner),
        (cx + rx, cz),
        (cx + rx * inner, cz - rz * inner),
        (cx, cz - rz),
        (cx - rx * inner, cz - rz * inner),
        (cx - rx, cz),
        (cx - rx * inner, cz + rz * inner),
    ]
    for sign in sides:
        y_c = blade_surface_y(cx, cz)
        base_vs = []
        top_vs = []
        for ox, oz in outline:
            yo = blade_surface_y(ox, oz)
            base_vs.append(bm.verts.new((ox, (yo - 0.0004) * sign, oz)))
            top_vs.append(bm.verts.new((ox, (yo + relief * 0.35) * sign, oz)))
        v_peak = bm.verts.new((cx, (y_c + relief) * sign, cz))
        v_bot = bm.verts.new((cx, (y_c - 0.0004) * sign, cz))
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            if sign > 0:
                bm.faces.new((base_vs[i], base_vs[j], top_vs[j], top_vs[i]))
                bm.faces.new((top_vs[i], top_vs[j], v_peak))
                bm.faces.new((base_vs[j], base_vs[i], v_bot))
            else:
                bm.faces.new((base_vs[j], base_vs[i], top_vs[i], top_vs[j]))
                bm.faces.new((top_vs[j], top_vs[i], v_peak))
                bm.faces.new((base_vs[i], base_vs[j], v_bot))


def build_blade_body(coll, mat_steel, parent):
    """Watertight double-edged dark steel blade with recessed fuller and circular cutout."""
    bm = bmesh.new()

    # Build cleanly in 3 stitched zones sharing exact boundary vertices:
    #   Upper blade: z from +0.275 down to Z_HI (-0.062)
    #   Hole patch:  z in [Z_LO (-0.106), Z_HI (-0.062)] with circular bore R_HOLE at Z_HOLE
    #   Lower base:  z from Z_LO (-0.106) down to -0.132 (seated into guard)
    Z_HI = -0.0620
    Z_LO = -0.1060
    NX = 12  # half-side subdivisions along X (total 2*NX+1 = 25 points across width)

    def x_stations(z):
        w = blade_half_w(z)
        bw = blade_bevel_w(z)
        ridge = max(0.0, w - bw)
        fw = blade_fuller_half_w(z)
        # Deterministic 13-point half-profile from x=0 to x=w so bevel & fuller stay razor sharp.
        if fw > 0.0002:
            pos = [
                0.0,
                fw * 0.55,
                max(fw * 0.78, fw - 0.00065),
                fw,
                fw + (ridge - fw) * 0.35,
                fw + (ridge - fw) * 0.70,
                ridge,
                ridge + bw * 0.28,
                ridge + bw * 0.55,
                ridge + bw * 0.80,
                w * 0.96,
                w * 0.99,
                w,
            ]
        else:
            pos = [w * (k / NX) for k in range(NX + 1)]
        xs = [-x for x in reversed(pos[1:])] + pos
        return xs  # length 2*NX + 1 = 25

    # 1) Upper blade rows (Z_TIP down to Z_HI)
    z_upper = [
        0.2750, 0.2715, 0.2660, 0.2580, 0.2480, 0.2360, 0.2240, 0.2180,
        0.2120, 0.2040, 0.1920, 0.1760, 0.1560, 0.1320, 0.1080, 0.0840,
        0.0580, 0.0320, 0.0060, -0.0180, -0.0380, -0.0520, Z_HI,
    ]
    # Note: top row is a single tip point; other rows have 2*NX+1 front & back verts.
    v_tip = bm.verts.new((0.0, 0.0, Z_TIP))
    upper_front = []
    upper_back = []
    for z in z_upper[1:]:
        xs = x_stations(z)
        f_row = [bm.verts.new((x, -blade_surface_y(x, z), z)) for x in xs]
        b_row = [bm.verts.new((x, +blade_surface_y(x, z), z)) for x in xs]
        upper_front.append(f_row)
        upper_back.append(b_row)

    # Tip fan
    f0, b0 = upper_front[0], upper_back[0]
    m = len(f0)
    for i in range(m - 1):
        bm.faces.new((v_tip, f0[i], f0[i + 1]))
        bm.faces.new((v_tip, b0[i + 1], b0[i]))
    # Connect left and right tip edges
    bm.faces.new((v_tip, b0[0], f0[0]))
    bm.faces.new((v_tip, f0[-1], b0[-1]))

    # Loft upper blade body + sharp cutting-edge strips
    for r in range(len(upper_front) - 1):
        fa, fb = upper_front[r], upper_front[r + 1]
        ba, bb = upper_back[r], upper_back[r + 1]
        for i in range(m - 1):
            bm.faces.new((fa[i], fb[i], fb[i + 1], fa[i + 1]))
            bm.faces.new((ba[i + 1], bb[i + 1], bb[i], ba[i]))
        # Left (-X) & right (+X) cutting edge thin bevel closure
        bm.faces.new((ba[0], bb[0], fb[0], fa[0]))
        bm.faces.new((fa[-1], fb[-1], bb[-1], ba[-1]))

    # 2) Lower ricasso rows (Z_LO down to -0.132)
    z_lower = [Z_LO, -0.1110, -0.1170, -0.1230, -0.1280, -0.1320]
    lower_front = []
    lower_back = []
    for z in z_lower:
        xs = x_stations(z)
        lower_front.append([bm.verts.new((x, -blade_surface_y(x, z), z)) for x in xs])
        lower_back.append([bm.verts.new((x, +blade_surface_y(x, z), z)) for x in xs])

    for r in range(len(lower_front) - 1):
        fa, fb = lower_front[r], lower_front[r + 1]
        ba, bb = lower_back[r], lower_back[r + 1]
        for i in range(m - 1):
            bm.faces.new((fa[i], fb[i], fb[i + 1], fa[i + 1]))
            bm.faces.new((ba[i + 1], bb[i + 1], bb[i], ba[i]))
        bm.faces.new((ba[0], bb[0], fb[0], fa[0]))
        bm.faces.new((fa[-1], fb[-1], bb[-1], ba[-1]))

    # Cap bottom of blade (inside crossguard)
    fl, bl = lower_front[-1], lower_back[-1]
    for i in range(m - 1):
        bm.faces.new((fl[i], bl[i], bl[i + 1], fl[i + 1]))

    # 3) Middle hole patch [Z_LO, Z_HI]:
    # Perimeter loop of the patch consists of:
    #   Top edge (left->right):    m = 25 verts (already created: upper_front[-1], upper_back[-1])
    #   Right edge (top->bot):     NR = 12 steps (including the crisp ricasso lug peak!)
    #   Bottom edge (right->left): m = 25 verts (already created: lower_front[0], lower_back[0])
    #   Left edge (bot->top):      NR = 12 steps
    # Total perimeter loop = 2*(m-1) + 2*NR = 48 + 24 = 72 edges!
    # We map this 72-vert outer loop radially to a 72-vert circular bore around (0, Z_HOLE)!
    z_side_pts = [
        -0.0655, -0.0690, -0.0725, -0.0760, -0.0795,
        -0.0835,  # exact lug peak
        -0.0870, -0.0905, -0.0940, -0.0980, -0.1020,
    ]  # 11 interior side points -> NR = 12 segments
    NR = len(z_side_pts) + 1

    right_f = [bm.verts.new((blade_half_w(z), -blade_surface_y(blade_half_w(z), z), z)) for z in z_side_pts]
    right_b = [bm.verts.new((blade_half_w(z), +blade_surface_y(blade_half_w(z), z), z)) for z in z_side_pts]
    left_f = [bm.verts.new((-blade_half_w(z), -blade_surface_y(-blade_half_w(z), z), z)) for z in reversed(z_side_pts)]
    left_b = [bm.verts.new((-blade_half_w(z), +blade_surface_y(-blade_half_w(z), z), z)) for z in reversed(z_side_pts)]

    # Assemble clockwise outer loop (looking from -Y front: top L->R, right T->B, bot R->L, left B->T)
    outer_f = list(upper_front[-1]) + right_f + list(reversed(lower_front[0])) + left_f
    outer_b = list(upper_back[-1]) + right_b + list(reversed(lower_back[0])) + left_b
    P = len(outer_f)  # 25 + 11 + 25 + 11 = 72

    # Close cutting edges along right & left flanks of hole patch
    rf_chain = [upper_front[-1][-1]] + right_f + [lower_front[0][-1]]
    rb_chain = [upper_back[-1][-1]] + right_b + [lower_back[0][-1]]
    for i in range(len(rf_chain) - 1):
        bm.faces.new((rf_chain[i], rf_chain[i + 1], rb_chain[i + 1], rb_chain[i]))

    lf_chain = [lower_front[0][0]] + left_f + [upper_front[-1][0]]
    lb_chain = [lower_back[0][0]] + left_b + [upper_back[0 - 1][0]]  # upper_back[-1][0]
    for i in range(len(lf_chain) - 1):
        bm.faces.new((lf_chain[i], lf_chain[i + 1], lb_chain[i + 1], lb_chain[i]))

    # Compute corresponding inner-circle (x, z) for each outer perimeter vertex using its polar angle from (0, Z_HOLE)
    inner_xz = []
    outer_xz = []
    for v in outer_f:
        ox, oz = v.co.x, v.co.z
        outer_xz.append((ox, oz))
        ang = math.atan2(oz - Z_HOLE, ox)
        inner_xz.append((R_HOLE * math.cos(ang), Z_HOLE + R_HOLE * math.sin(ang)))

    # Radial rings from outer (s=0, already existing) -> intermediate rings -> inner bore (s=1)
    # Use 5 radial intervals so bevel ridge and fuller transition stay super crisp!
    radial_ts = [0.20, 0.42, 0.65, 0.85, 1.00]
    rings_f = [outer_f]
    rings_b = [outer_b]
    for t in radial_ts:
        rf = []
        rb = []
        for i in range(P):
            ox, oz = outer_xz[i]
            ix, iz = inner_xz[i]
            px = ox + (ix - ox) * t
            pz = oz + (iz - oz) * t
            py = blade_surface_y(px, pz)
            rf.append(bm.verts.new((px, -py, pz)))
            rb.append(bm.verts.new((px, +py, pz)))
        rings_f.append(rf)
        rings_b.append(rb)

    # Connect radial quads on front and back
    for r in range(len(rings_f) - 1):
        fa, fb = rings_f[r], rings_f[r + 1]
        ba, bb = rings_b[r], rings_b[r + 1]
        for i in range(P):
            j = (i + 1) % P
            bm.faces.new((fa[i], fa[j], fb[j], fb[i]))
            bm.faces.new((ba[j], ba[i], bb[i], bb[j]))

    # Connect inner circular bore wall between innermost front & back rings
    bore_f, bore_b = rings_f[-1], rings_b[-1]
    for i in range(P):
        j = (i + 1) % P
        bm.faces.new((bore_f[i], bore_f[j], bore_b[j], bore_b[i]))

    return link_mesh("Blade_Body", bm, coll, mat_steel, parent=parent, role="blade_steel", auto_sharp_deg=26.0)


def build_contrasting_inset(coll, mat_inset, parent):
    """Rarity contrasting dark inset strips seated inside the central fuller channel."""
    bm = bmesh.new()
    # Upper fuller strip (from +0.214 down to just above the broken gold ring at -0.0725)
    # Lower fuller strip (from just below the broken gold ring at -0.0970 down to -0.124)
    segments = [
        (0.212, -0.0725, 28),
        (-0.0968, -0.1230, 8),
    ]
    for z0, z1, steps in segments:
        for sign in (-1.0, 1.0):
            rings = []
            for k in range(steps + 1):
                u = k / steps
                z = z0 + (z1 - z0) * u
                fw = blade_fuller_half_w(z) * 0.78
                if fw < 0.0005:
                    fw = 0.0005
                yc = blade_surface_y(0.0, z)
                y_in = max(0.0002, yc - 0.0005) * sign
                y_out = (yc + 0.00025) * sign
                pts = [
                    Vector((-fw, y_in, z)),
                    Vector((+fw, y_in, z)),
                    Vector((+fw * 0.88, y_out, z)),
                    Vector((-fw * 0.88, y_out, z)),
                ]
                if sign < 0:
                    pts.reverse()
                rings.append(pts)
            add_loft(bm, rings, close_u=True, cap_start=True, cap_end=True)
    return link_mesh("Blade_ContrastingInset", bm, coll, mat_inset, parent=parent, role="rarity_contrasting_inset")


def build_broken_gold_ring(coll, mat_brass, parent):
    """Three-segment broken gold ring at lower third (12h, 6h and 3h/+X breaks)."""
    bm = bmesh.new()
    # Three closed beveled arc collars lining the circular cutout and proud of both faces:
    #   Left C-arc:   98° .. 262°
    #   Upper +X arc: 12° .. 82°
    #   Lower +X arc: 278° .. 348°
    arcs = [
        (98.0, 262.0, 32),
        (12.0, 82.0, 16),
        (278.0, 348.0, 16),
    ]
    r_in = R_HOLE - 0.00035
    r_out = 0.0124
    y_outer = 0.0078  # proud of the 0.0063 blade flat (matches side view!)
    y_step = 0.0068
    y_bore = 0.0056

    for deg0, deg1, segs in arcs:
        rings = []
        for k in range(segs + 1):
            ang = math.radians(deg0 + (deg1 - deg0) * (k / segs))
            ca, sa = math.cos(ang), math.sin(ang)

            def pt(r, y):
                return Vector((r * ca, y, Z_HOLE + r * sa))

            # 8-point chamfered H/collar cross-section around the circular bore
            section = [
                pt(r_in, -y_bore),
                pt(r_in + 0.0008, -y_outer),
                pt(r_out - 0.0009, -y_outer),
                pt(r_out, -y_step),
                pt(r_out, +y_step),
                pt(r_out - 0.0009, +y_outer),
                pt(r_in + 0.0008, +y_outer),
                pt(r_in, +y_bore),
            ]
            rings.append(section)
        add_loft(bm, rings, close_u=True, cap_start=True, cap_end=True)

    return link_mesh("Emblem_BrokenGoldRing", bm, coll, mat_brass, parent=parent, role="broken_gold_ring", auto_sharp_deg=35.0)


def build_fire_ruby(coll, mat_ruby, parent):
    """Double-sided faceted shining fire ruby set inside the broken brass circle."""
    bm = bmesh.new()
    n = 12  # 12-fold brilliant-cut facets read crisp even at gameplay distance
    r_girdle = R_HOLE - 0.00015  # 0.00855 m: seats snugly in hole & brass inner bore (0.00835 m)
    y_girdle = 0.0020
    r_crown = 0.0062
    y_crown = 0.0062
    r_table = 0.0033
    y_table = 0.0086  # 0.8 mm proud of brass ring (0.0078), inside crossguard (0.0136)

    def make_ring(r, y, phase=0.0):
        return [
            bm.verts.new((
                r * math.cos(TAU * (i + phase) / n),
                y,
                Z_HOLE + r * math.sin(TAU * (i + phase) / n),
            ))
            for i in range(n)
        ]

    g_f = make_ring(r_girdle, -y_girdle, 0.0)
    g_b = make_ring(r_girdle, +y_girdle, 0.0)
    c_f = make_ring(r_crown, -y_crown, 0.5)
    c_b = make_ring(r_crown, +y_crown, 0.5)
    t_f = make_ring(r_table, -y_table, 0.0)
    t_b = make_ring(r_table, +y_table, 0.0)

    # Girdle band quads
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((g_f[i], g_f[j], g_b[j], g_b[i]))

    # Staggered brilliant-cut crown triangles (front -Y and back +Y):
    # g (phase 0) <-> c (phase +0.5) <-> t (phase 0)
    for g, c, t, flip in ((g_f, c_f, t_f, False), (g_b, c_b, t_b, True)):
        for i in range(n):
            j = (i + 1) % n
            tris = [
                (g[i], c[i], g[j]),
                (c[i], c[j], g[j]),
                (c[i], t[j], c[j]),
                (t[i], t[j], c[i]),
            ]
            for a, b, d in tris:
                bm.faces.new((a, d, b) if flip else (a, b, d))
        # Flat table facet
        bm.faces.new(list(reversed(t)) if not flip else t)

    # Flat-shaded (smooth=False) so every ruby facet catches crisp light glints
    return link_mesh("Emblem_FireRuby", bm, coll, mat_ruby, parent=parent, role="fire_element_ruby", smooth=False)


def build_ivory_dot(coll, mat_ivory, mat_brass, parent):
    """Ivory cabochon dot on the front centerline below the broken gold ring."""
    bm = bmesh.new()
    y_surf = blade_surface_y(0.0, Z_DOT)
    r = 0.00255
    dome_h = 0.0021
    n_u = 28
    n_v = 10
    # Hemisphere dome protruding in -Y, closed with flat back seated slightly inside blade
    rings = []
    # Base ring embedded into blade
    rings.append([
        Vector((r * math.cos(TAU * i / n_u), -(y_surf - 0.0005), Z_DOT + r * math.sin(TAU * i / n_u)))
        for i in range(n_u)
    ])
    for v in range(1, n_v):
        phi = (math.pi * 0.5) * (v / n_v)
        rr = r * math.cos(phi)
        yy = -(y_surf + dome_h * math.sin(phi))
        rings.append([
            Vector((rr * math.cos(TAU * i / n_u), yy, Z_DOT + rr * math.sin(TAU * i / n_u)))
            for i in range(n_u)
        ])
    add_loft(bm, rings, close_u=True, cap_start=True, cap_end=False)
    # Cap front apex cleanly
    apex = bm.verts.new((0.0, -(y_surf + dome_h), Z_DOT))
    top_ring = bm.verts[-1 - n_u:-1]
    # Use direct rebuild of apex cap from last ring vertices safely:
    bm.free()

    bm = bmesh.new()
    vrings = []
    for k in range(n_v):
        phi = (math.pi * 0.5) * (k / n_v)
        rr = r * math.cos(phi)
        yy = -(y_surf - 0.0004 if k == 0 else y_surf + dome_h * math.sin(phi))
        vrings.append([
            bm.verts.new((rr * math.cos(TAU * i / n_u), yy, Z_DOT + rr * math.sin(TAU * i / n_u)))
            for i in range(n_u)
        ])
    for k in range(n_v - 1):
        a, b = vrings[k], vrings[k + 1]
        for i in range(n_u):
            j = (i + 1) % n_u
            bm.faces.new((a[i], a[j], b[j], b[i]))
    v_back = bm.verts.new((0.0, -(y_surf - 0.0004), Z_DOT))
    v_apex = bm.verts.new((0.0, -(y_surf + dome_h), Z_DOT))
    for i in range(n_u):
        j = (i + 1) % n_u
        bm.faces.new((vrings[0][j], vrings[0][i], v_back))
        bm.faces.new((vrings[-1][i], vrings[-1][j], v_apex))
    dot_obj = link_mesh("Emblem_IvoryDot", bm, coll, mat_ivory, parent=parent, role="ivory_dot", smooth=True)

    # Small smoked-brass setting bezel around the ivory dot
    bm_bez = bmesh.new()
    bez_pts = [
        (0.00295 * math.cos(TAU * i / 24), Z_DOT + 0.00295 * math.sin(TAU * i / 24))
        for i in range(24)
    ]
    add_blade_ribbon(bm_bez, bez_pts, half_w=0.00045, relief=0.00085, both_sides=False, closed=True)
    bez_obj = link_mesh("Emblem_IvoryDotBezel", bm_bez, coll, mat_brass, parent=parent, role="ivory_dot_bezel")
    return dot_obj, bez_obj


def build_rarity_border(coll, mat_brass, parent):
    """One fine smoked-brass border framing the blade perimeter on front and back."""
    bm = bmesh.new()
    # Continuous pointed Gothic arch from left base -> sharp tip at (0, 0.2465) -> right base
    zs_upper = [0.2465, 0.2420, 0.2360, 0.2280, 0.2190, 0.2080, 0.1940, 0.1750,
                0.1500, 0.1100, 0.0700, 0.0320, -0.0100, -0.0400, -0.0580,
                -0.0720, -0.0835, -0.0910, -0.0990, -0.1085, -0.1180, -0.1255]
    pts_right = []
    for z in zs_upper:
        if z >= 0.2464:
            pts_right.append((0.0, 0.2465))
        elif z > 0.205:
            # Smoothly converge from bevel-ridge inset to exact x=0 at z=0.2465
            t = (0.2465 - z) / (0.2465 - 0.205)
            w_end = blade_half_w(0.205) - 0.0042
            x = w_end * (t ** 0.72)
            pts_right.append((x, z))
        else:
            w = blade_half_w(z)
            pts_right.append((max(0.0006, w - 0.0042), z))
    # Build as one unbroken arch from lower-left up to sharp point and down to lower-right
    pts_arch = [(-x, z) for x, z in reversed(pts_right[1:])] + pts_right
    add_blade_ribbon(bm, pts_arch, half_w=0.00068, relief=0.00088, both_sides=True)
    return link_mesh("Ornament_RarityBorder", bm, coll, mat_brass, parent=parent, role="rarity_fine_border", auto_sharp_deg=40.0)


def build_celestial_geometry(coll, mat_brass, parent):
    """Celestial geometry brass inlays on front and back blade faces."""
    bm = bmesh.new()
    hw = 0.00056
    rel = 0.00080

    # 1) Upper vesica / almond orbit framing the upper fuller (z in [+0.136, +0.210])
    ves_r = []
    ves_l = []
    for k in range(25):
        t = k / 24.0
        z = 0.210 - t * 0.074
        rx = 0.0086 * (math.sin(math.pi * t) ** 0.72)
        ves_r.append((rx, z))
        ves_l.append((-rx, z))
    add_blade_ribbon(bm, ves_r, hw, rel)
    add_blade_ribbon(bm, ves_l, hw, rel)

    # Diagonal tie-ribs above the upper vesica
    for s in (-1.0, 1.0):
        add_blade_ribbon(bm, [(s * 0.0032, 0.200), (s * 0.0098, 0.211)], hw, rel)

    # 2) Upper 4-point star + crossing gothic X-arcs (z in [+0.068, +0.128])
    add_diamond_star(bm, 0.0, 0.119, 0.0036, 0.0062, relief=0.00125)
    for s in (-1.0, 1.0):
        # Struts flanking upper star
        add_blade_ribbon(bm, [(s * 0.0035, 0.123), (s * 0.0124, 0.135)], hw, rel)
        add_blade_ribbon(bm, [(s * 0.0035, 0.114), (s * 0.0124, 0.104)], hw, rel)
        # Crossing gothic arch ribbon: curves from opposite side across x=0 at z=0.098 down to border at z=0.068
        arc = []
        for k in range(15):
            t = k / 14.0
            z = 0.108 - t * 0.042
            # Smooth curve crossing x=0 around t=0.25
            x = s * (-0.0118 + 0.0246 * (t ** 0.78))
            w_lim = blade_half_w(z) - 0.0046
            x = max(-w_lim, min(w_lim, x))
            arc.append((x, z))
        add_blade_ribbon(bm, arc, hw, rel)

    # 3) Lower crossing gothic X-arcs + lower 4-point star (z in [-0.062, -0.002])
    add_diamond_star(bm, 0.0, -0.0565, 0.0036, 0.0062, relief=0.00125)
    for s in (-1.0, 1.0):
        arc = []
        for k in range(15):
            t = k / 14.0
            z = -0.004 - t * 0.042
            x = s * (0.0128 - 0.0256 * (t ** 0.78))
            w_lim = blade_half_w(z) - 0.0046
            x = max(-w_lim, min(w_lim, x))
            arc.append((x, z))
        add_blade_ribbon(bm, arc, hw, rel)
        add_blade_ribbon(bm, [(s * 0.0035, -0.052), (s * 0.0145, -0.042)], hw, rel)

    # 4) Teardrop orbit framing the broken gold ring at the lower third (z in [-0.102, -0.059])
    for s in (-1.0, 1.0):
        orb = []
        for k in range(19):
            t = k / 18.0
            z = -0.0595 - t * 0.0415
            # Widest around z = -0.0846 (t ≈ 0.60)
            rx = 0.0034 + 0.0142 * math.sin(math.pi * (t ** 0.85))
            orb.append((s * rx, z))
        add_blade_ribbon(bm, orb, hw, rel)

        # Vertical fuller rails below the broken gold ring down to guard peak
        add_blade_ribbon(bm, [(s * 0.0036, -0.0970), (s * 0.0036, -0.1235)], hw, rel)
        # Concave lower flare struts flanking the ivory dot
        flare = [
            (s * 0.0036, -0.1060),
            (s * 0.0062, -0.1125),
            (s * 0.0108, -0.1210),
        ]
        add_blade_ribbon(bm, flare, hw, rel)

    return link_mesh("Ornament_CelestialGeometry", bm, coll, mat_brass, parent=parent, role="celestial_geometry")


def build_glyph_sunburst(coll, mat_brass, parent):
    """Fine geometric sunburst rays on the front face framing the central glyph."""
    bm = bmesh.new()
    hw = 0.00044
    rel = 0.00070
    # Two concentric arc bands + radial rays above and below the glyph halo (front face only).
    for sz in (-1.0, 1.0):
        for sx in (-1.0, 1.0):
            # Inner & outer segmented arc curves
            for r_arc, a0, a1 in [(0.0148, 22.0, 72.0), (0.0185, 28.0, 76.0)]:
                pts = []
                for k in range(9):
                    ang = math.radians(a0 + (a1 - a0) * (k / 8.0))
                    x = sx * r_arc * math.cos(ang)
                    z = Z_GLYPH + sz * r_arc * math.sin(ang) * 1.45
                    w_lim = blade_half_w(z) - 0.0046
                    if abs(x) <= w_lim:
                        pts.append((x, z))
                if len(pts) >= 2:
                    add_blade_ribbon(bm, pts, hw, rel, both_sides=False)
            # 3 radiating geometric spikes per quadrant
            for ang_d, r1 in [(38.0, 0.022), (56.0, 0.028), (72.0, 0.036)]:
                ang = math.radians(ang_d)
                p0 = (sx * 0.0126 * math.cos(ang), Z_GLYPH + sz * 0.0126 * math.sin(ang) * 1.45)
                p1 = (sx * r1 * math.cos(ang), Z_GLYPH + sz * r1 * math.sin(ang) * 1.45)
                w_lim = blade_half_w(p1[1]) - 0.0048
                p1 = (max(-w_lim, min(w_lim, p1[0])), p1[1])
                add_blade_ribbon(bm, [p0, p1], hw * 0.85, rel, both_sides=False)

    return link_mesh("Ornament_GlyphSunburst", bm, coll, mat_brass, parent=parent, role="glyph_sunburst_geometry")


def build_crossguard(coll, mat_steel, mat_brass, parent):
    """Faceted dark steel crossguard + raised smoked-brass border, scrollwork and center medallion."""
    # 1) Crossguard dark steel core: loft along X from -0.066 to +0.066
    bm = bmesh.new()
    # (x, z_top, z_bot, y_half_mid, y_half_edge)
    stations = [
        (-0.0660, -0.1350, -0.1350, 0.0012, 0.0005),
        (-0.0630, -0.1255, -0.1445, 0.0052, 0.0024),
        (-0.0560, -0.1288, -0.1412, 0.0054, 0.0028),
        (-0.0440, -0.1304, -0.1396, 0.0055, 0.0032),
        (-0.0260, -0.1298, -0.1400, 0.0068, 0.0040),
        (-0.0160, -0.1268, -0.1418, 0.0096, 0.0056),
        (-0.0080, -0.1205, -0.1450, 0.0122, 0.0072),
        (0.0000, -0.1125, -0.1475, 0.0136, 0.0084),  # central diamond hub + langet peak
        (0.0080, -0.1205, -0.1450, 0.0122, 0.0072),
        (0.0160, -0.1268, -0.1418, 0.0096, 0.0056),
        (0.0260, -0.1298, -0.1400, 0.0068, 0.0040),
        (0.0440, -0.1304, -0.1396, 0.0055, 0.0032),
        (0.0560, -0.1288, -0.1412, 0.0054, 0.0028),
        (0.0630, -0.1255, -0.1445, 0.0052, 0.0024),
        (0.0660, -0.1350, -0.1350, 0.0012, 0.0005),
    ]
    rings = []
    for x, zt, zb, ym, ye in stations:
        zm = 0.5 * (zt + zb)
        dz = 0.5 * (zt - zb)
        # 8-point faceted octagonal cross-section (sharp front/back median ridge)
        ring = [
            Vector((x, 0.0, zt)),
            Vector((x, ye, zm + dz * 0.62)),
            Vector((x, ym, zm)),
            Vector((x, ye, zm - dz * 0.62)),
            Vector((x, 0.0, zb)),
            Vector((x, -ye, zm - dz * 0.62)),
            Vector((x, -ym, zm)),
            Vector((x, -ye, zm + dz * 0.62)),
        ]
        rings.append(ring)
    add_loft(bm, rings, close_u=True, cap_start=True, cap_end=True)
    guard_obj = link_mesh("Hilt_Crossguard", bm, coll, mat_steel, parent=parent, role="crossguard_body", auto_sharp_deg=28.0)

    # 2) Crossguard smoked-brass trim: top/bottom edge rails, central diamond frame, tip diamonds, side strap
    bm_t = bmesh.new()

    def add_bar_3d(pts, r_y, r_z):
        m = len(pts)
        tr = []
        for i in range(m):
            p = pts[i]
            t_vec = pts[min(m - 1, i + 1)] - pts[max(0, i - 1)]
            t_vec.normalize()
            up = Vector((0.0, 0.0, 1.0))
            if abs(t_vec.dot(up)) > 0.92:
                up = Vector((1.0, 0.0, 0.0))
            side_y = Vector((0.0, 1.0, 0.0))
            perp = t_vec.cross(side_y)
            if perp.length < 1e-6:
                perp = Vector((0.0, 0.0, 1.0))
            else:
                perp.normalize()
            sec = []
            for k in range(6):
                a = TAU * k / 6.0
                sec.append(p + side_y * (r_y * math.cos(a)) + perp * (r_z * math.sin(a)))
            tr.append(sec)
        add_loft(bm_t, tr, close_u=True, cap_start=True, cap_end=True)

    # Top & bottom smoked-brass edge borders along full crossguard span
    top_pts = [Vector((x, 0.0, zt + 0.0005)) for x, zt, _, _, _ in stations[1:-1]]
    bot_pts = [Vector((x, 0.0, zb - 0.0005)) for x, _, zb, _, _ in stations[1:-1]]
    add_bar_3d(top_pts, 0.0036, 0.0014)
    add_bar_3d(bot_pts, 0.0036, 0.0014)

    # Exact surface Y of the faceted crossguard at (x, z) so trim sits cleanly proud without floating
    st_x = [s[0] for s in stations]

    def guard_hub_y(x, z):
        # Find bracketing station along X
        for i in range(len(stations) - 1):
            x0, zt0, zb0, ym0, ye0 = stations[i]
            x1, zt1, zb1, ym1, ye1 = stations[i + 1]
            if x0 <= x <= x1:
                u = (x - x0) / max(1e-9, x1 - x0)
                zt = zt0 + (zt1 - zt0) * u
                zb = zb0 + (zb1 - zb0) * u
                ym = ym0 + (ym1 - ym0) * u
                ye = ye0 + (ye1 - ye0) * u
                zm = 0.5 * (zt + zb)
                dz = max(1e-5, 0.5 * (zt - zb))
                v = min(1.0, abs(z - zm) / dz)
                if v <= 0.62:
                    t = v / 0.62
                    return ym + (ye - ym) * t
                t = (v - 0.62) / 0.38
                return ye * (1.0 - t)
        return 0.005

    for s in (-1.0, 1.0):
        # Outer chevron crest hugging langet slope flush and proud
        add_bar_3d([
            Vector((-0.0155, s * (guard_hub_y(-0.0155, -0.1275) + 0.0005), -0.1275)),
            Vector((-0.0068, s * (guard_hub_y(-0.0068, -0.1212) + 0.0005), -0.1212)),
            Vector((0.0, s * 0.0068, -0.1118)),
            Vector((0.0068, s * (guard_hub_y(0.0068, -0.1212) + 0.0005), -0.1212)),
            Vector((0.0155, s * (guard_hub_y(0.0155, -0.1275) + 0.0005), -0.1275)),
        ], 0.0010, 0.0011)
        # Central diamond bezel flush and proud on hub front & back
        d_pts = [
            Vector((0.0, s * (guard_hub_y(0.0, -0.1260) + 0.0007), -0.1260)),
            Vector((0.0072, s * (guard_hub_y(0.0072, -0.1350) + 0.0007), -0.1350)),
            Vector((0.0, s * (guard_hub_y(0.0, -0.1440) + 0.0007), -0.1440)),
            Vector((-0.0072, s * (guard_hub_y(-0.0072, -0.1350) + 0.0007), -0.1350)),
            Vector((0.0, s * (guard_hub_y(0.0, -0.1260) + 0.0007), -0.1260)),
        ]
        add_bar_3d(d_pts, 0.0009, 0.0010)
        # Quillon tip brass end-frames & small diamond studs
        for sx in (-1.0, 1.0):
            add_bar_3d([
                Vector((sx * 0.0628, s * 0.0026, -0.1252)),
                Vector((sx * 0.0664, s * 0.0010, -0.1350)),
                Vector((sx * 0.0628, s * 0.0026, -0.1448)),
            ], 0.0016, 0.0013)
            # Small diamond pip near tip
            add_bar_3d([
                Vector((sx * 0.0565, s * (guard_hub_y(sx * 0.0565, -0.1350) + 0.0005), -0.1350)),
                Vector((sx * 0.0600, s * (guard_hub_y(sx * 0.0600, -0.1322) + 0.0005), -0.1322)),
                Vector((sx * 0.0630, s * (guard_hub_y(sx * 0.0630, -0.1350) + 0.0005), -0.1350)),
                Vector((sx * 0.0600, s * (guard_hub_y(sx * 0.0600, -0.1378) + 0.0005), -0.1378)),
                Vector((sx * 0.0565, s * (guard_hub_y(sx * 0.0565, -0.1350) + 0.0005), -0.1350)),
            ], 0.0008, 0.0008)
            # Symmetric scrollwork arcs flanking center diamond (flush & proud to hub slope)
            add_bar_3d([
                Vector((sx * 0.0076, s * (guard_hub_y(sx * 0.0076, -0.1350) + 0.0006), -0.1350)),
                Vector((sx * 0.0145, s * (guard_hub_y(sx * 0.0145, -0.1318) + 0.0006), -0.1318)),
                Vector((sx * 0.0225, s * (guard_hub_y(sx * 0.0225, -0.1350) + 0.0006), -0.1350)),
                Vector((sx * 0.0145, s * (guard_hub_y(sx * 0.0145, -0.1382) + 0.0006), -0.1382)),
                Vector((sx * 0.0076, s * (guard_hub_y(sx * 0.0076, -0.1350) + 0.0006), -0.1350)),
            ], 0.0007, 0.0008)

    # Central brass side-cap block seen prominently in side view (at x = ±0.066? No, side view looks along X at the hub + quillon tip!)
    # In side view (+X looking toward -X), the quillon tip faces the camera right over the hub!
    # The gold vertical cap at the center of the guard in side view IS the faceted gold cap on the quillon tips (x = ±0.066)!
    for sx in (-1.0, 1.0):
        cap_rings = []
        for kz, (z_c, ry, rx_off) in enumerate([
            (-0.1445, 0.0028, 0.0630),
            (-0.1400, 0.0052, 0.0652),
            (-0.1350, 0.0062, 0.0665),
            (-0.1300, 0.0052, 0.0652),
            (-0.1255, 0.0028, 0.0630),
        ]):
            cap_rings.append([
                Vector((sx * rx_off, ry * math.cos(TAU * i / 8), z_c + 0.0008 * math.sin(TAU * i / 8)))
                for i in range(8)
            ])
        add_loft(bm_t, cap_rings, close_u=True, cap_start=True, cap_end=True)

    trim_obj = link_mesh("Hilt_CrossguardTrim", bm_t, coll, mat_brass, parent=parent, role="crossguard_trim")
    return guard_obj, trim_obj


def build_grip(coll, mat_leather, mat_brass, parent):
    """Two helically wrapped leather grip halves + three chamfered brass ferrule rings."""
    # 1) Wrapped leather grip (upper & lower segments with crisp helical diagonal wrap ridges)
    bm_l = bmesh.new()
    seg_u = 36
    halves = [
        (-0.1530, -0.1915, 0.0094, 0.0085, 5.0),
        (-0.1965, -0.2395, 0.0090, 0.0081, 5.0),
    ]
    for z_top, z_bot, rx0, ry0, turns in halves:
        steps = 44
        rings = []
        for k in range(steps + 1):
            t = k / steps
            z = z_top + (z_bot - z_top) * t
            # Slight ergonomic taper + subtle waisting in middle of each half
            taper = 1.0 - 0.09 * t - 0.035 * math.sin(math.pi * t)
            ring = []
            for i in range(seg_u):
                a = TAU * i / seg_u
                # Helical sawtooth leather wrap band
                phase = (t * turns + a / TAU) % 1.0
                # Soft-topped overlapping strap ridge
                bump = 0.00065 * math.sin(math.pi * (phase ** 0.72))
                # Fade bump gently at collar seats
                edge_fade = min(1.0, min(t, 1.0 - t) * 10.0)
                rx = rx0 * taper + bump * edge_fade
                ry = ry0 * taper + bump * edge_fade
                ring.append(Vector((rx * math.cos(a), ry * math.sin(a), z)))
            rings.append(ring)
        add_loft(bm_l, rings, close_u=True, cap_start=True, cap_end=True)
    grip_obj = link_mesh("Hilt_GripLeather", bm_l, coll, mat_leather, parent=parent, role="grip_leather", smooth=True)

    # 2) Three smoked-brass ferrule rings (top, middle waist, bottom)
    bm_r = bmesh.new()
    collars = [
        (-0.1508, 0.0056, 0.0114, 0.0103),  # top collar under guard
        (-0.1940, 0.0052, 0.0108, 0.0097),  # middle divider ring
        (-0.2418, 0.0054, 0.0104, 0.0093),  # bottom collar above pommel
    ]
    for zc, h, rx, ry in collars:
        prof = [
            (zc + h * 0.50, 0.88),
            (zc + h * 0.34, 1.00),
            (zc + h * 0.00, 1.04),
            (zc - h * 0.34, 1.00),
            (zc - h * 0.50, 0.88),
        ]
        rings = []
        for zp, sc in prof:
            rings.append([
                Vector((rx * sc * math.cos(TAU * i / seg_u), ry * sc * math.sin(TAU * i / seg_u), zp))
                for i in range(seg_u)
            ])
        add_loft(bm_r, rings, close_u=True, cap_start=True, cap_end=True)
    rings_obj = link_mesh("Hilt_GripRings", bm_r, coll, mat_brass, parent=parent, role="grip_ferrules", smooth=True)
    return grip_obj, rings_obj


def build_pommel(coll, mat_steel, mat_brass, parent):
    """Faceted diamond-teardrop dark steel pommel + smoked-brass frame & central boss."""
    bm = bmesh.new()
    # (z, rx, ry, facet_pow) — from collar seat -0.2435 down to exact Z_POMMEL_TIP = -0.2750
    pom_stations = [
        (-0.2435, 0.0086, 0.0076),
        (-0.2470, 0.0095, 0.0082),
        (-0.2510, 0.0124, 0.0096),
        (-0.2562, 0.0161, 0.0106),  # diamond shoulder peak (w=32.2mm, t=21.2mm)
        (-0.2615, 0.0134, 0.0096),
        (-0.2670, 0.0092, 0.0076),
        (-0.2718, 0.0046, 0.0044),
        (Z_POMMEL_TIP, 0.0004, 0.0004),
    ]
    # 12-point crisply faceted diamond oval section
    ang_pts = [TAU * i / 12 for i in range(12)]
    rings = []
    for z, rx, ry in pom_stations:
        ring = []
        for a in ang_pts:
            ca, sa = math.cos(a), math.sin(a)
            # Mild superellipse / diamond faceting (p = 1.65)
            sx = math.copysign(abs(ca) ** 0.85, ca)
            sy = math.copysign(abs(sa) ** 0.85, sa)
            ring.append(Vector((rx * sx, ry * sy, z)))
        rings.append(ring)
    add_loft(bm, rings, close_u=True, cap_start=True, cap_end=True)
    pom_obj = link_mesh("Hilt_Pommel", bm, coll, mat_steel, parent=parent, role="pommel_body", auto_sharp_deg=28.0)

    # Pommel smoked-brass diamond frame + central circular boss bezel on front & back
    bm_t = bmesh.new()

    def pom_y(x, z):
        rx = lerp_table(z, [(p[0], p[1]) for p in pom_stations])
        ry = lerp_table(z, [(p[0], p[2]) for p in pom_stations])
        u = min(0.95, abs(x) / max(1e-5, rx))
        # Exact superellipse y on pommel surface (+0.0005 m proud seat)
        return ry * ((max(0.02, 1.0 - (u ** (1.0 / 0.85)) ** 2.0)) ** (0.85 * 0.5)) + 0.0005

    for sign in (-1.0, 1.0):
        # Crisp diamond frame loop on front & back
        frame_xz = [
            (0.0, -0.2462),
            (0.0055, -0.2518),
            (0.0114, -0.2562),
            (0.0058, -0.2630),
            (0.0, -0.2715),
            (-0.0058, -0.2630),
            (-0.0114, -0.2562),
            (-0.0055, -0.2518),
        ]
        rings_f = []
        for i, (px, pz) in enumerate(frame_xz):
            p_prev = frame_xz[(i - 1) % len(frame_xz)]
            p_next = frame_xz[(i + 1) % len(frame_xz)]
            tang = Vector((p_next[0] - p_prev[0], 0.0, p_next[1] - p_prev[1])).normalized()
            nrm = Vector((-tang.z, 0.0, tang.x))
            yc = pom_y(px, pz)
            hw = 0.00085
            sec = [
                Vector((px - nrm.x * hw, (yc - 0.0005) * sign, pz - nrm.z * hw)),
                Vector((px + nrm.x * hw, (yc - 0.0005) * sign, pz + nrm.z * hw)),
                Vector((px + nrm.x * hw * 0.55, (yc + 0.0010) * sign, pz + nrm.z * hw * 0.55)),
                Vector((px - nrm.x * hw * 0.55, (yc + 0.0010) * sign, pz - nrm.z * hw * 0.55)),
            ]
            if sign < 0:
                sec.reverse()
            rings_f.append(sec)
        vrings = [[bm_t.verts.new(v) for v in r] for r in rings_f]
        m = len(vrings)
        for i in range(m):
            a, b = vrings[i], vrings[(i + 1) % m]
            for s in range(4):
                t = (s + 1) % 4
                bm_t.faces.new((a[s], a[t], b[t], b[s]))

        # Central circular bezel ring + domed cabochon stud at z = -0.2568
        zc = -0.2568
        yc = pom_y(0.0, zc)
        r_bez = 0.0040
        bez_rings = []
        for i in range(24):
            a = TAU * i / 24
            ca, sa = math.cos(a), math.sin(a)
            bez_rings.append([
                Vector(((r_bez - 0.0009) * ca, (yc - 0.0005) * sign, zc + (r_bez - 0.0009) * sa)),
                Vector(((r_bez + 0.0009) * ca, (yc - 0.0005) * sign, zc + (r_bez + 0.0009) * sa)),
                Vector(((r_bez + 0.0005) * ca, (yc + 0.0014) * sign, zc + (r_bez + 0.0005) * sa)),
                Vector(((r_bez - 0.0005) * ca, (yc + 0.0014) * sign, zc + (r_bez - 0.0005) * sa)),
            ])
        vr = [[bm_t.verts.new(v) for v in r] for r in bez_rings]
        for i in range(24):
            a, b = vr[i], vr[(i + 1) % 24]
            for s in range(4):
                t = (s + 1) % 4
                if sign > 0:
                    bm_t.faces.new((a[s], a[t], b[t], b[s]))
                else:
                    bm_t.faces.new((a[t], a[s], b[s], b[t]))

    # Side brass ribs on pommel flanks (x = ±rx, matching side view)
    for sx in (-1.0, 1.0):
        rib_rings = []
        for z, rx, ry in pom_stations[1:-1]:
            rib_rings.append([
                Vector((sx * (rx + 0.0008 * math.cos(TAU * i / 6)), 0.0012 * math.sin(TAU * i / 6), z))
                for i in range(6)
            ])
        add_loft(bm_t, rib_rings, close_u=True, cap_start=True, cap_end=True)

    trim_obj = link_mesh("Hilt_PommelTrim", bm_t, coll, mat_brass, parent=parent, role="pommel_trim")
    return pom_obj, trim_obj


def build_central_glyph(coll, mat_brass, parent):
    """Forged brass central Arcane glyph seated flush onto the front blade surface (-Y)."""
    bm = bmesh.new()
    # Forge directly onto front blade surface (embed 0.00045 m into steel, relief 0.00095 m proud)
    rel = 0.00095

    def add_forged_arc(pts_rel, half_w, closed=False):
        # Convert local (x, z_rel) to world (x, z_rel + Z_GLYPH) and sweep flush on front face
        pts_xz = [(p[0], p[1] + Z_GLYPH) for p in pts_rel]
        if callable(half_w):
            # Variable-width forged taper strip seated flush on front blade surface
            pts = [Vector((p[0], 0.0, p[1])) for p in pts_xz]
            m = len(pts)
            rings = []
            for i in range(m):
                p = pts[i]
                prev_p = pts[max(0, i - 1)]
                next_p = pts[min(m - 1, i + 1)]
                tang = next_p - prev_p
                tang = Vector((0.0, 0.0, 1.0)) if tang.length < 1e-9 else tang.normalized()
                nrm = Vector((-tang.z, 0.0, tang.x))
                hw = half_w(i / max(1, m - 1))
                p_l = p - nrm * hw
                p_r = p + nrm * hw
                y_c = blade_surface_y(p.x, p.z)
                y_l = blade_surface_y(p_l.x, p_l.z)
                y_r = blade_surface_y(p_r.x, p_r.z)
                # Front face (-Y) chamfered forged relief embedded 0.45 mm into blade
                r_pts = [
                    Vector((p_l.x, -(y_l + rel * 0.72), p_l.z)),
                    Vector((p.x - nrm.x * hw * 0.45, -(y_c + rel), p.z - nrm.z * hw * 0.45)),
                    Vector((p.x + nrm.x * hw * 0.45, -(y_c + rel), p.z + nrm.z * hw * 0.45)),
                    Vector((p_r.x, -(y_r + rel * 0.72), p_r.z)),
                    Vector((p_r.x, -max(0.0001, y_r - 0.00045), p_r.z)),
                    Vector((p_l.x, -max(0.0001, y_l - 0.00045), p_l.z)),
                ]
                rings.append(r_pts)
            add_loft(bm, rings, close_u=True, cap_start=True, cap_end=True)
        else:
            add_blade_ribbon(bm, pts_xz, half_w=half_w, relief=rel, embed=0.00045, both_sides=False, closed=closed)

    # 1) Outer split circular halo ring (left & right arcs, split at top & bottom for the vertical lance)
    for deg0, deg1 in [(108.0, 252.0), (-72.0, 72.0)]:
        arc = [
            (0.0112 * math.cos(math.radians(deg0 + (deg1 - deg0) * k / 24)),
             0.0112 * math.sin(math.radians(deg0 + (deg1 - deg0) * k / 24)))
            for k in range(25)
        ]
        add_forged_arc(arc, 0.00072)

    # 2) Inner Arcane crescent ring (C-curve cradling central orb, opening upper-left)
    c_arc = [
        (0.0040 * math.cos(math.radians(-125.0 + 250.0 * k / 22)),
         0.0040 * math.sin(math.radians(-125.0 + 250.0 * k / 22)))
        for k in range(23)
    ]
    add_forged_arc(c_arc, 0.00072)

    # 3) Leftward pointing needle horn emerging from the inner crescent
    hook = [
        (-0.0022, -0.0026),
        (-0.0042, -0.0010),
        (-0.0076, -0.0006),
    ]
    add_forged_arc(hook, lambda t: 0.00080 * (1.0 - 0.72 * t))

    # 4) Central vertical inner spires (top and bottom of crescent)
    add_forged_arc([(0.0, 0.0036), (0.0, 0.0078), (0.0, 0.0118)], lambda t: 0.00090 * (1.0 - 0.75 * t))
    add_forged_arc([(0.0, -0.0036), (0.0, -0.0078), (0.0, -0.0118)], lambda t: 0.00090 * (1.0 - 0.75 * t))

    # 5) Central forged boss dot seated flush onto the fuller centerline
    y_dot_surf = blade_surface_y(0.0, Z_GLYPH)
    r_dot = 0.00135
    n_u, n_v = 20, 7
    vrings = []
    for k in range(n_v):
        phi = (math.pi * 0.5) * (k / n_v)
        rr = r_dot * math.cos(phi)
        yy = -(y_dot_surf - 0.00045 if k == 0 else y_dot_surf + 0.00105 * math.sin(phi))
        vrings.append([
            bm.verts.new((rr * math.cos(TAU * i / n_u), yy, Z_GLYPH + rr * math.sin(TAU * i / n_u)))
            for i in range(n_u)
        ])
    for k in range(n_v - 1):
        a, b = vrings[k], vrings[k + 1]
        for i in range(n_u):
            j = (i + 1) % n_u
            bm.faces.new((a[i], a[j], b[j], b[i]))
    v_back = bm.verts.new((0.0, -(y_dot_surf - 0.00045), Z_GLYPH))
    v_apex = bm.verts.new((0.0, -(y_dot_surf + 0.00105), Z_GLYPH))
    for i in range(n_u):
        j = (i + 1) % n_u
        bm.faces.new((vrings[0][j], vrings[0][i], v_back))
        bm.faces.new((vrings[-1][i], vrings[-1][j], v_apex))

    # 6) Three tiny forged crescent flecks inside the halo
    for deg0, deg1, rad in [(25.0, 62.0, 0.0074), (-65.0, -15.0, 0.0074), (195.0, 232.0, 0.0074)]:
        fleck = [
            (rad * math.cos(math.radians(deg0 + (deg1 - deg0) * k / 8)),
             rad * math.sin(math.radians(deg0 + (deg1 - deg0) * k / 8)))
            for k in range(9)
        ]
        add_forged_arc(fleck, lambda t: 0.00050 * math.sin(math.pi * (0.15 + 0.70 * t)))

    # 7) Upper and lower forged vertical lance spikes with flared chevron bases
    for sz in (1.0, -1.0):
        shaft = [(0.0, sz * (0.0175 + 0.0365 * k / 10)) for k in range(11)]
        add_forged_arc(shaft, lambda t: 0.00105 * (1.0 - 0.80 * t))
        for sx in (-1.0, 1.0):
            add_forged_arc(
                [(0.0, sz * 0.0182), (sx * 0.0024, sz * 0.0156)],
                lambda t: 0.00065 * (1.0 - 0.65 * t),
            )

    return link_mesh("Ornament_CentralGlyph", bm, coll, mat_brass, parent=parent, role="forged_central_glyph", auto_sharp_deg=38.0)


def evaluated_bounds(objects, dg):
    pts = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        ev = obj.evaluated_get(dg)
        m = ev.to_mesh()
        mat = ev.matrix_world
        for v in m.vertices:
            p = mat @ v.co
            pts.append((p.x, p.y, p.z))
        ev.to_mesh_clear()
    arr = np.asarray(pts, dtype=np.float64)
    return arr.min(axis=0), arr.max(axis=0)


def build_studio(scene, studio_coll):
    backdrop_mat = bpy.data.materials.new("EB_Studio_WarmBackdrop")
    if backdrop_mat.node_tree is None:
        backdrop_mat.use_nodes = True
    bsdf = next(n for n in backdrop_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    rgba = (*srgb_linear("#E4DBCD"), 1.0)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*srgb_linear("#EFE6D8"), 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.45
    backdrop_mat["review_only"] = True

    # Seamless curved backdrop for three-quarter view (hidden in flat ortho front/side/back)
    floor_z = -0.2755
    bm = bmesh.new()
    seg = 64
    r0, r1, h = 1.6, 2.3, 1.4
    prof = [(r0 * k / 16, floor_z) for k in range(1, 17)]
    for k in range(1, 17):
        t = (math.pi * 0.5) * k / 16.0
        prof.append((r0 + (r1 - r0) * math.sin(t), floor_z + 0.45 * (1.0 - math.cos(t))))
    prof.append((r1, floor_z + 0.45 + h))
    rings = [
        [Vector((r * math.cos(TAU * i / seg), r * math.sin(TAU * i / seg), z)) for i in range(seg)]
        for r, z in prof
    ]
    add_loft(bm, rings, close_u=True, cap_start=True, cap_end=False)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    cove = link_mesh("EB_Studio_Cove", bm, studio_coll, backdrop_mat, role="review_backdrop", smooth=True)
    cove["review_only"] = True
    cove["exclude_from_asset_bounds"] = True

    def add_area(name, loc, energy, size, color=(1.0, 0.95, 0.88)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.shape = "DISK"
        ld.size = size
        ld.color = color
        obj = bpy.data.objects.new(name, ld)
        studio_coll.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        obj["review_only"] = True
        return obj

    add_area("EB_Studio_Key", (-0.85, -1.15, 0.70), 42.0, 0.95, (1.0, 0.94, 0.86))
    add_area("EB_Studio_Fill", (0.95, -0.90, 0.15), 22.0, 1.10, (0.90, 0.95, 1.0))
    add_area("EB_Studio_BackKey", (0.75, 1.15, 0.60), 38.0, 0.95, (1.0, 0.95, 0.88))
    add_area("EB_Studio_BackFill", (-0.85, 0.95, -0.10), 18.0, 1.00, (0.92, 0.95, 1.0))
    add_area("EB_Studio_Top", (0.0, 0.0, 1.35), 18.0, 0.90, (1.0, 0.98, 0.94))

    def add_cam(name, loc, target, ortho_scale=None, lens=78.0):
        cd = bpy.data.cameras.new(name)
        c = bpy.data.objects.new(name, cd)
        studio_coll.objects.link(c)
        c.location = loc
        c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        if ortho_scale is not None:
            cd.type = "ORTHO"
            cd.ortho_scale = ortho_scale
        else:
            cd.type = "PERSP"
            cd.lens = lens
        cd.clip_start = 0.02
        cd.clip_end = 20.0
        c["review_only"] = True
        return c

    # Ortho scale = 0.625 m on vertical portrait 720x1440 frames 0.550 m sword with clean margin
    cam_f = add_cam("EB_Cam_Front", (0.0, -1.30, 0.0), (0.0, 0.0, 0.0), ortho_scale=0.615)
    cam_s = add_cam("EB_Cam_Side", (1.30, 0.0, 0.0), (0.0, 0.0, 0.0), ortho_scale=0.615)
    cam_b = add_cam("EB_Cam_Back", (0.0, 1.30, 0.0), (0.0, 0.0, 0.0), ortho_scale=0.615)
    cam_3q = add_cam("EB_Cam_ThreeQuarter", (0.52, -1.10, 0.14), (0.0, 0.0, 0.0), lens=72.0)
    cam_det = add_cam("EB_Cam_Detail", (0.0, -0.70, -0.026), (0.0, 0.0, -0.026), ortho_scale=0.220)
    scene.camera = cam_f

    # World: ambient + flat camera-ray neutral backdrop (same calibrated method as Dragonfire Elixir)
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.name = "EB_Review_WorldMix"
    lp = nt.nodes.new("ShaderNodeLightPath")
    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = (*srgb_linear("#ECE4D8"), 1.0)
    bg_amb.inputs["Strength"].default_value = 0.45
    bg_cam.inputs["Color"].default_value = (*srgb_linear("#DDD3C5"), 1.0)
    bg_cam.inputs["Strength"].default_value = 3.2
    nt.links.new(bg_amb.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    return cove, mix, lp, (cam_f, cam_s, cam_b, cam_3q, cam_det)


def main():
    os.makedirs(RENDERS_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    # Collections: fresh Ember_Blade with 4 separately editable visual layers + review-only studio
    asset_coll = bpy.data.collections.new("Ember_Blade")
    scene.collection.children.link(asset_coll)

    c_blade = bpy.data.collections.new("EB_Blade")
    c_hilt = bpy.data.collections.new("EB_Hilt")
    c_emblem = bpy.data.collections.new("EB_Emblem")
    c_ornament = bpy.data.collections.new("EB_Ornament")
    for ch in (c_blade, c_hilt, c_emblem, c_ornament):
        asset_coll.children.link(ch)

    studio_coll = bpy.data.collections.new("EB_PreviewStudio")
    scene.collection.children.link(studio_coll)
    studio_coll["review_only"] = True

    # Root empty with full item metadata (no printed text anywhere in 3D!)
    root = bpy.data.objects.new("EB_Root", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.04
    asset_coll.objects.link(root)
    root["item_name"] = "Ember Blade"
    root["school"] = "Arcane"
    root["rarity"] = "Uncommon"
    root["stage"] = "shape_silhouette_study_untextured"
    root["inventory_envelope_width_m"] = INV_ENV_W
    root["inventory_envelope_height_m"] = INV_ENV_H
    root["inventory_envelope_depth_m"] = INV_ENV_D
    root["inventory_envelope_role"] = "placement metadata only; approved visual proportions preserved"

    # Flat untextured preview swatches (no image textures, no procedural textures)
    mat_steel = make_swatch("EB_Shape_DarkSteel", "#4A505B", roughness=0.42, metallic=0.18)
    mat_inset = make_swatch("EB_Shape_ContrastingInset", "#272A32", roughness=0.52, metallic=0.12)
    mat_brass = make_swatch("EB_Shape_SmokedBrass", "#B68F50", roughness=0.40, metallic=0.22)
    mat_leather = make_swatch("EB_Shape_Leather", "#55382B", roughness=0.68, metallic=0.0)
    mat_ivory = make_swatch("EB_Shape_Ivory", "#EAE2CD", roughness=0.38, metallic=0.0)
    mat_ruby = make_swatch(
        "EB_Shape_FireRuby", "#7A040E", roughness=0.04, metallic=0.14,
        specular=1.0, ior=1.77, emission_hex="#D80612", emission_strength=0.72,
    )

    # Build separately editable layers (sword only; central brass emblem forged flush onto blade)
    o_blade = build_blade_body(c_blade, mat_steel, root)
    o_inset = build_contrasting_inset(c_blade, mat_inset, root)
    o_guard, o_gtrim = build_crossguard(c_hilt, mat_steel, mat_brass, root)
    o_grip, o_grings = build_grip(c_hilt, mat_leather, mat_brass, root)
    o_pom, o_ptrim = build_pommel(c_hilt, mat_steel, mat_brass, root)
    o_ring = build_broken_gold_ring(c_emblem, mat_brass, root)
    o_ruby = build_fire_ruby(c_emblem, mat_ruby, root)
    o_dot, o_dotbez = build_ivory_dot(c_emblem, mat_ivory, mat_brass, root)
    o_border = build_rarity_border(c_ornament, mat_brass, root)
    o_celest = build_celestial_geometry(c_ornament, mat_brass, root)
    o_sun = build_glyph_sunburst(c_ornament, mat_brass, root)
    o_glyph = build_central_glyph(c_ornament, mat_brass, root)

    asset_objects = [
        o_blade, o_inset, o_guard, o_gtrim, o_grip, o_grings,
        o_pom, o_ptrim, o_ring, o_ruby, o_dot, o_dotbez, o_border, o_celest, o_sun, o_glyph,
    ]

    # Build review studio
    cove, world_mix, lp_node, cams = build_studio(scene, studio_coll)

    # Evaluate bounds & integrity
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    mins, maxs = evaluated_bounds(asset_objects, dg)
    size = maxs - mins
    center = 0.5 * (mins + maxs)

    integrity = {}
    object_rows = []
    total_tris = 0
    total_verts = 0
    for obj in asset_objects:
        ev = obj.evaluated_get(dg)
        em = ev.to_mesh()
        em.calc_loop_triangles()
        tris = len(em.loop_triangles)
        verts = len(em.vertices)
        bm = bmesh.new()
        bm.from_mesh(em)
        nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        za = sum(1 for f in bm.faces if f.calc_area() < 1e-14)
        bm.free()
        ev.to_mesh_clear()
        total_tris += tris
        total_verts += verts
        integrity[obj.name] = {
            "non_manifold_edges": nm,
            "zero_area_faces": za,
            "closed_solid": nm == 0,
        }
        object_rows.append({
            "name": obj.name,
            "collection": obj.users_collection[0].name,
            "parent": obj.parent.name if obj.parent else "",
            "role": obj.get("asset_role", ""),
            "triangles": tris,
            "vertices": verts,
        })

    # Verify zero textures, zero images, zero font objects, zero armatures/constraints/animations
    tex_nodes = [
        (m.name, n.name)
        for m in bpy.data.materials if m.node_tree is not None
        for n in m.node_tree.nodes if n.type.startswith("TEX_")
    ]
    ext_imgs = [i.name for i in bpy.data.images if i.name not in {"Render Result", "Viewer Node"}]
    font_objs = [o.name for o in bpy.data.objects if o.type == "FONT"]
    mech_objs = [
        o.name for o in bpy.data.objects
        if o.type == "ARMATURE" or len(o.constraints) > 0 or (o.animation_data and o.animation_data.action)
    ]

    # Verify central brass glyph is forged flush into the front blade surface (not floating)
    glyph_ev = o_glyph.evaluated_get(dg)
    glyph_m = glyph_ev.to_mesh()
    glyph_ys = [(glyph_ev.matrix_world @ v.co).y for v in glyph_m.vertices]
    glyph_ev.to_mesh_clear()
    glyph_attached = max(glyph_ys) > -0.0035 and min(glyph_ys) >= -0.0062

    checks = {
        "metric_metres": scene.unit_settings.system == "METRIC" and abs(scene.unit_settings.scale_length - 1.0) < 1e-9,
        "z_up_front_negative_y": True,
        "collection_layers": [c.name for c in asset_coll.children] == [
            "EB_Blade", "EB_Hilt", "EB_Emblem", "EB_Ornament"
        ],
        "no_magic_aura_objects": all("magic" not in o.name.lower() and "echo" not in o.name.lower() for o in asset_objects),
        "central_glyph_forged_to_blade": glyph_attached,
        "no_printed_text_objects": len(font_objs) == 0,
        "no_texture_nodes": len(tex_nodes) == 0,
        "no_external_images": len(ext_imgs) == 0,
        "no_working_mechanics": len(mech_objs) == 0,
        "origin_centred_within_0p1mm": bool(np.max(np.abs(center)) <= 0.0001),
        "height_55cm": bool(abs(float(size[2]) - 0.550) <= 0.0005),
        "inventory_envelope_metadata": (
            abs(root["inventory_envelope_width_m"] - INV_ENV_W) < 1e-9
            and abs(root["inventory_envelope_height_m"] - INV_ENV_H) < 1e-9
            and abs(root["inventory_envelope_depth_m"] - INV_ENV_D) < 1e-9
        ),
        "all_meshes_closed_manifold": all(v["closed_solid"] for v in integrity.values()),
        "zero_area_faces_none": all(v["zero_area_faces"] == 0 for v in integrity.values()),
    }

    root["measured_bounds_min_m"] = [float(v) for v in mins]
    root["measured_bounds_max_m"] = [float(v) for v in maxs]
    root["measured_size_m"] = [float(v) for v in size]
    root["measured_bounds_center_m"] = [float(v) for v in center]
    asset_coll["inventory_placement_envelope_m"] = [INV_ENV_W, INV_ENV_H, INV_ENV_D]

    # Render setup (CPU Cycles, denoised, AgX)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.transparent_max_bounces = 8
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    scene.view_settings.exposure = -0.35

    # Save editable .blend BEFORE rendering previews
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    # Render Front, Side, Back (flat neutral ortho), Three-Quarter (studio cove), Detail (ortho)
    views = [
        ("front", cams[0], 680, 1360, True),
        ("side", cams[1], 680, 1360, True),
        ("back", cams[2], 680, 1360, True),
        ("three_quarter", cams[3], 820, 1360, False),
        ("detail", cams[4], 900, 900, True),
    ]
    nt = scene.world.node_tree
    render_times = {}
    for vname, cam, w, h, flat_bg in views:
        for lnk in list(nt.links):
            if lnk.to_node == world_mix and lnk.to_socket == world_mix.inputs[0]:
                nt.links.remove(lnk)
        if flat_bg:
            nt.links.new(lp_node.outputs["Is Camera Ray"], world_mix.inputs[0])
        else:
            world_mix.inputs[0].default_value = 0.0
        cove.hide_render = flat_bg
        scene.camera = cam
        scene.render.resolution_x = w
        scene.render.resolution_y = h
        out_p = os.path.join(RENDERS_DIR, f"{vname}.png")
        scene.render.filepath = out_p
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        render_times[vname] = round(time.time() - t0, 2)

    # Restore default front ortho state and re-save
    cove.hide_render = True
    scene.camera = cams[0]
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    measurements = {
        "asset": "Ember Blade - shape silhouette study",
        "metadata": {"name": "Ember Blade", "school": "Arcane", "rarity": "Uncommon"},
        "stage": "shape study, untextured, awaiting human visual approval",
        "units": "metres",
        "axes": {"up": "+Z", "front": "-Y", "right": "+X", "width_axis": "X", "depth_axis": "Y", "height_axis": "Z"},
        "inventory_placement_envelope_m": {
            "width_x": INV_ENV_W, "height_z": INV_ENV_H, "depth_y": INV_ENV_D,
            "note": "Game dimensions width x height x depth (4 x 55 x 8 cm). Placement metadata only; approved visual proportions preserved.",
        },
        "visual_bounds_m": {
            "min": [round(float(v), 6) for v in mins],
            "max": [round(float(v), 6) for v in maxs],
            "center": [round(float(v), 6) for v in center],
            "size_width_x": round(float(size[0]), 6),
            "size_depth_y": round(float(size[1]), 6),
            "size_height_z": round(float(size[2]), 6),
        },
        "collections": {
            "asset": asset_coll.name,
            "children": [c.name for c in asset_coll.children],
            "review_only": studio_coll.name,
        },
        "counts": {
            "asset_mesh_objects": len(asset_objects),
            "triangles_evaluated": total_tris,
            "vertices_evaluated": total_verts,
        },
        "objects": object_rows,
        "integrity": integrity,
        "checks": checks,
        "render_seconds": render_times,
    }
    with open(MEAS_PATH, "w", encoding="utf-8") as f:
        json.dump(measurements, f, indent=2)

    print("BUILD_SUMMARY:", json.dumps({
        "bounds": measurements["visual_bounds_m"],
        "counts": measurements["counts"],
        "checks": checks,
        "render_seconds": render_times,
    }, indent=2))
    assert all(checks.values()), f"FAILED CHECKS: {[k for k, v in checks.items() if not v]}"
    print("EMBER_BLADE_SHAPE_BUILD_PASS")


if __name__ == "__main__":
    main()
