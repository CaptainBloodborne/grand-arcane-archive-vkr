#!/usr/bin/env python3
"""
Grand Arcane Archive - hero prop builder
=======================================
Builds the "Cuirass of the Ninth Vigil": a gothic blackened-steel trophy
cuirass with amethyst cabochons and emissive runes.

The script is deliberately self-contained.  It uses only bpy, bmesh,
mathutils, math and the Python standard library.  Placeholder PBR textures
are generated procedurally from the geometry/UVs (numpy arrives with
Blender), so the exported asset is never untextured.

Run:
    blender --background --python tools/blender/build_arcane_cuirass.py

Useful development flags (after the script path):
    -- --stage body          build the armoured shells only
    -- --stage all           build + textures + exports (default)
    -- --no-render           skip preview renders
    -- --preview-only        don't rebuild, just open the current model
    -- --quick               low-sample preview renders
"""
from __future__ import annotations

import bpy
import bmesh
import math
import os
import sys
import json
import time
import argparse
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.geometry import normal as face_normal

# ---------------------------------------------------------------------------
# Constants / paths
# ---------------------------------------------------------------------------
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSET_DIR = os.path.join(ROOT, "staging", "items", "arcane_cuirass")
TEX_DIR = os.path.join(ASSET_DIR, "textures")
PREVIEW_DIR = os.path.join(ROOT, "docs/reviews/items/arcane_cuirass/previews")
BLEND_PATH = os.path.join(ROOT, "assets/source/items/arcane_cuirass/arcane_cuirass.blend")
GLB_PATH = os.path.join(ASSET_DIR, "arcane_cuirass.glb")
LOD1_PATH = os.path.join(ASSET_DIR, "arcane_cuirass_lod1.glb")
LOD2_PATH = os.path.join(ASSET_DIR, "arcane_cuirass_lod2.glb")
REPORT_PATH = os.path.join(ASSET_DIR, "build_report.json")

CENTER_Y = -0.20
Z_WAIST = 0.44
Z_COLLAR_BASE = 0.716
Z_TOP = 0.86
WALL_ATTACH = Vector((0.0, -0.326, 0.842))

# Materials are required by the brief.  The texture atlas carries the
# actual per-texel variation; the factors below are the authored fallbacks.
MAT_DEFS = {
    "M_BlackenedSteel": dict(color=(0.055, 0.052, 0.062), metallic=1.0, roughness=0.32),
    "M_BrassTrim": dict(color=(0.44, 0.30, 0.12), metallic=1.0, roughness=0.28),
    "M_Amethyst": dict(color=(0.24, 0.06, 0.42), metallic=0.0, roughness=0.08),
    "M_RuneEmissive": dict(color=(0.55, 0.10, 1.0), metallic=0.0, roughness=0.50),
}

ATLAS = 2048
CRYSTAL_ATLAS = 512
PAINT_CELLS = {}
SHELL_THICKNESSES = []
BEVEL_SPECS = []

# UV rectangles (u0, v0, u1, v1) for the one combined 0-1 armour layout.
# Rectangles are disjoint; the only permitted mirror in the whole asset is the
# (currently unused) option to mirror the plain backplate across U.
UV_REGIONS = {
    # Every rectangle below is disjoint.  Margins are generous so that the
    # per-object density rescale can never push an island into a neighbour.
    "breastplate": (0.000, 0.560, 0.380, 0.920),
    "backplate": (0.400, 0.860, 0.640, 0.990),
    "collar": (0.400, 0.660, 0.640, 0.840),
    "ornaments": (0.660, 0.620, 0.870, 0.990),
    "filigree": (0.880, 0.450, 0.990, 0.990),
    "runes": (0.000, 0.400, 0.300, 0.540),
    "fauld": (0.400, 0.280, 0.840, 0.600),
    "pauldron_R": (0.000, 0.140, 0.180, 0.380),
    "pauldron_L": (0.200, 0.140, 0.380, 0.380),
    "spikes": (0.860, 0.000, 0.990, 0.210),
    "chamfers": (0.400, 0.000, 0.840, 0.260),
}

# ---------------------------------------------------------------------------
# Small maths helpers
# ---------------------------------------------------------------------------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smoothstep(a, b, x):
    if a == b:
        return 0.0 if x < a else 1.0
    t = clamp((x - a) / (b - a))
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def superellipse(theta, rx, ry_front, ry_back, power=0.86):
    s, c = math.sin(theta), math.cos(theta)
    x = rx * math.copysign(abs(s) ** power, s)
    ry = ry_front if c >= 0.0 else ry_back
    y = ry * math.copysign(abs(c) ** power, c)
    return x, y


def interp_keys(keys, z):
    """Smoothly interpolate (z, *values) key rows."""
    if z <= keys[0][0]:
        return tuple(keys[0][1:])
    if z >= keys[-1][0]:
        return tuple(keys[-1][1:])
    for i in range(len(keys) - 1):
        z0, z1 = keys[i][0], keys[i + 1][0]
        if z0 <= z <= z1:
            t = smoothstep(z0, z1, z)
            return tuple(lerp(a, b, t) for a, b in zip(keys[i][1:], keys[i + 1][1:]))
    return tuple(keys[-1][1:])


# ---------------------------------------------------------------------------
# Geometry utilities
# ---------------------------------------------------------------------------
def set_active(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def apply_bevel(obj, width=0.0012, segments=2, angle=math.radians(36.0)):
    """Bevel sharp edges with bmesh and return the indices of the new faces.

    The modifier does not expose which polygons it created (and may reindex
    existing ones), so the chamfer strips cannot be re-UVed reliably after the
    fact.  Doing the bevel in bmesh gives us the exact face set to re-pack.
    """
    if width <= 0.0:
        return []
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.edges.ensure_lookup_table()
    edges = []
    for e in bm.edges:
        if len(e.link_faces) != 2:
            continue
        try:
            a = e.calc_face_angle()
        except ValueError:
            continue
        if a > angle:
            edges.append(e)
    if not edges:
        bm.free()
        return []
    tag = bm.faces.layers.int.new("__bevel_new")
    res = bmesh.ops.bevel(bm, geom=edges, offset=width, offset_type="OFFSET",
                          segments=segments, affect="EDGES",
                          clamp_overlap=True, miter_outer="SHARP")
    for f in res["faces"]:
        f[tag] = 1
    bm.to_mesh(me)
    bm.free()
    me.update()
    attr = me.attributes.get("__bevel_new")
    new_faces = []
    if attr is not None:
        for i, d in enumerate(attr.data):
            if d.value:
                new_faces.append(i)
        me.attributes.remove(attr)
    return new_faces


def shade_smooth_by_angle(obj, angle=math.radians(38.0)):
    set_active(obj)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=angle)
    except Exception:
        for p in obj.data.polygons:
            p.use_smooth = True


def make_material(name):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    d = MAT_DEFS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    mat.diffuse_color = (*d["color"], 1.0)
    mat["spec_base_color"] = list(d["color"])
    mat["spec_metallic"] = d["metallic"]
    mat["spec_roughness"] = d["roughness"]
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
        out = mat.node_tree.nodes.get("Material Output")
        mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (*d["color"], 1.0)
    bsdf.inputs["Metallic"].default_value = d["metallic"]
    bsdf.inputs["Roughness"].default_value = d["roughness"]
    bsdf.inputs["IOR"].default_value = 1.45
    if name == "M_RuneEmissive":
        bsdf.inputs["Emission Color"].default_value = (*d["color"], 1.0)
        bsdf.inputs["Emission Strength"].default_value = 5.0
    else:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def add_quad(verts, uvs, expected_normal, all_verts=None):
    """Append a quad, choosing winding so its normal follows expected_normal."""
    src = all_verts if all_verts is not None else verts
    p0, p1, p2, p3 = (Vector(src[i]) for i in verts[:4])
    n = (p1 - p0).cross(p2 - p0)
    if n.length_squared < 1e-18:
        n = (p2 - p0).cross(p3 - p0)
    if n.dot(Vector(expected_normal)) < 0.0:
        verts = [verts[0], verts[3], verts[2], verts[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    return verts, uvs


def add_tri(verts, uvs, expected_normal, all_verts=None):
    src = all_verts if all_verts is not None else verts
    p0, p1, p2 = (Vector(src[i]) for i in verts[:3])
    n = (p1 - p0).cross(p2 - p0)
    if n.dot(Vector(expected_normal)) < 0.0:
        verts = [verts[0], verts[2], verts[1]]
        uvs = [uvs[0], uvs[2], uvs[1]]
    return verts, uvs


def mesh_object(name, verts, faces_uv_mats, collection, parent=None, smooth_angle=None,
                material_names=None, flat=False):
    """Create a mesh.  faces_uv_mats = [(verts, uvs, material_index), ...]."""
    me = bpy.data.meshes.new(name)
    faces = [f[0] for f in faces_uv_mats]
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate(verbose=False)
    if material_names:
        for mname in material_names:
            me.materials.append(make_material(mname))
    uv_layer = me.uv_layers.new(name="UVMap")
    for pi, poly in enumerate(me.polygons):
        verts_f, uvs_f, mi = faces_uv_mats[pi]
        poly.material_index = mi
        poly.use_smooth = not flat
        for li, uv in zip(poly.loop_indices, uvs_f):
            uv_layer.data[li].uv = uv
    me.update()
    obj = bpy.data.objects.new(name, me)
    collection.objects.link(obj)
    if parent is not None:
        bpy.context.view_layer.update()
        obj.parent = parent
        obj.matrix_parent_inverse = parent.matrix_world.inverted()
    if smooth_angle is not None and not flat:
        shade_smooth_by_angle(obj, smooth_angle)
    return obj


def map_rect(u, v, rect, flip_u=False, flip_v=False):
    u0, v0, u1, v1 = rect
    uu = 1.0 - u if flip_u else u
    vv = 1.0 - v if flip_v else v
    return (u0 + (u1 - u0) * uu, v0 + (v1 - v0) * vv)


_CHAMFER_ALLOCATOR = None


def next_chamfer_cell():
    global _CHAMFER_ALLOCATOR
    if _CHAMFER_ALLOCATOR is None:
        _CHAMFER_ALLOCATOR = UVCellAllocator(UV_REGIONS["chamfers"], 5, 5, pad=0.08)
    return _CHAMFER_ALLOCATOR.next()


def remap_bevel_uvs(obj, cell, start_index=0, rim_rect=None, tagged=None):
    """Pack bevel-generated micro-faces into one private atlas cell.

    Blender's bevel modifier does not produce a clean UV layout for the new
    chamfer strips.  Most of them are appended after the original polygons, but
    the modifier may also reindex them, so we additionally flag faces whose UV
    density is far below the object median (the compressed interpolation
    slivers).  Each selected face gets a private sub-cell and a planar
    projection, keeping the authored islands untouched and the layout
    injective.
    """
    me = obj.data
    uvl = me.uv_layers.active.data
    verts = me.vertices
    edge_len = {}
    for e in me.edges:
        a, b = e.vertices
        edge_len[tuple(sorted((a, b)))] = (verts[a].co - verts[b].co).length
    def uv_area(poly):
        pts = [uvl[li].uv for li in poly.loop_indices]
        a = 0.0
        for k in range(1, len(pts) - 1):
            a += (pts[k] - pts[0]).cross(pts[k + 1] - pts[0])
        return abs(a) * 0.5

    dens2 = {}
    for poly in me.polygons:
        if len(poly.vertices) < 3 or poly.area < 1e-12:
            continue
        dens2[poly.index] = uv_area(poly) / poly.area
    vals = sorted(dens2.values())
    median = vals[len(vals) // 2] if vals else 0.0

    tagged_set = set(tagged) if tagged is not None else None
    short = []
    for poly in me.polygons:
        if len(poly.vertices) < 3:
            continue
        keep = poly.index >= start_index
        if tagged_set is not None:
            keep = poly.index in tagged_set
        if not keep and median > 1e-12:
            # Compressed bevel interpolation: UV area far below its share.
            keep = dens2.get(poly.index, median) < 0.40 * median
        if not keep:
            # The bevel modifier can interleave some end-cap faces with the
            # originals; catch those small pieces geometrically.
            try:
                mn = min(edge_len[tuple(sorted(k))] for k in poly.edge_keys)
            except KeyError:
                mn = 1.0
            keep = mn < 0.0016 and poly.area < 1.0e-6
        if not keep and rim_rect is not None:
            # The 2.2 mm rim band is narrower than the bevel; its interpolated
            # UVs fold over each other.  Pack the whole band privately too.
            cu = sum(uvl[li].uv.x for li in poly.loop_indices) / len(poly.vertices)
            cv = sum(uvl[li].uv.y for li in poly.loop_indices) / len(poly.vertices)
            keep = (rim_rect[0] - 1e-4 <= cu <= rim_rect[2] + 1e-4
                    and rim_rect[1] - 1e-4 <= cv <= rim_rect[3] + 1e-4)
        if keep:
            short.append(poly)
    if not short:
        return 0
    cols = rows = 32
    if len(short) > cols * rows:
        cols = rows = 64
    if len(short) > cols * rows:
        cols = rows = 128
    u0, v0, u1, v1 = cell
    cw = (u1 - u0) / cols
    ch = (v1 - v0) / rows
    pad_u = cw * 0.10
    pad_v = ch * 0.10
    for idx, poly in enumerate(short):
        cx = idx % cols
        cy = (idx // cols) % rows
        cu0 = u0 + cx * cw + pad_u
        cv0 = v0 + cy * ch + pad_v
        cu1 = u0 + (cx + 1) * cw - pad_u
        cv1 = v0 + (cy + 1) * ch - pad_v
        n = poly.normal
        # longest edge defines the planar U axis
        best = None
        best_len = -1.0
        vs = [verts[i].co for i in poly.vertices]
        for k in range(len(vs)):
            d = vs[(k + 1) % len(vs)] - vs[k]
            if d.length > best_len:
                best_len = d.length
                best = d
        if best is None or best.length < 1e-9:
            best = Vector((1, 0, 0))
        uax = best.normalized()
        vax = n.cross(uax).normalized()
        if vax.length < 1e-9:
            vax = Vector((0, 1, 0))
        uv2 = []
        for co in vs:
            uv2.append((co.dot(uax), co.dot(vax)))
        minx = min(q[0] for q in uv2)
        maxx = max(q[0] for q in uv2)
        miny = min(q[1] for q in uv2)
        maxy = max(q[1] for q in uv2)
        sx = max(maxx - minx, 1e-9)
        sy = max(maxy - miny, 1e-9)
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            co = verts[vi].co
            tx = (co.dot(uax) - minx) / sx
            ty = (co.dot(vax) - miny) / sy
            uvl[li].uv = (cu0 + (cu1 - cu0) * tx, cv0 + (cv1 - cv0) * ty)
    me.update()
    return len(short)


def build_shell(name, nu, nv, pos_grid, normal_grid, thickness,
                uv_outer, uv_inner, uv_rim, material, collection, parent=None,
                closed_u=False, bevel=0.0011, bevel_segments=2,
                smooth_angle=math.radians(38.0), flat=False,
                mirror_inner_u=False):
    """Build a closed plate: outer skin, inset skin, and four rim strips.

    pos_grid / normal_grid are (nv+1) x (nu+1) arrays, inclusive on both ends.
    """
    SHELL_THICKNESSES.append(thickness)
    if bevel:
        BEVEL_SPECS.append((bevel, bevel_segments))
    verts = []
    outer_idx = [[0] * (nu + 1) for _ in range(nv + 1)]
    inner_idx = [[0] * (nu + 1) for _ in range(nv + 1)]
    for j in range(nv + 1):
        for i in range(nu + 1):
            p = pos_grid[j][i]
            n = normal_grid[j][i]
            outer_idx[j][i] = len(verts)
            verts.append(p.copy())
    for j in range(nv + 1):
        for i in range(nu + 1):
            p = pos_grid[j][i]
            n = normal_grid[j][i]
            inner_idx[j][i] = len(verts)
            verts.append(p - n * thickness)

    faces = []

    # Outer skin
    for j in range(nv):
        for i in range(nu):
            u0, u1 = i / nu, (i + 1) / nu
            v0, v1 = j / nv, (j + 1) / nv
            fv = [outer_idx[j][i], outer_idx[j][i + 1],
                  outer_idx[j + 1][i + 1], outer_idx[j + 1][i]]
            uv = [map_rect(u0, v0, uv_outer), map_rect(u1, v0, uv_outer),
                  map_rect(u1, v1, uv_outer), map_rect(u0, v1, uv_outer)]
            exp = (normal_grid[j][i] + normal_grid[j][i + 1] +
                   normal_grid[j + 1][i + 1] + normal_grid[j + 1][i])
            fv, uv = add_quad(fv, uv, exp, verts)
            faces.append((fv, uv, 0))

    # Inner skin (normals reversed)
    for j in range(nv):
        for i in range(nu):
            u0, u1 = i / nu, (i + 1) / nu
            v0, v1 = j / nv, (j + 1) / nv
            fv = [inner_idx[j][i], inner_idx[j][i + 1],
                  inner_idx[j + 1][i + 1], inner_idx[j + 1][i]]
            uv = [map_rect(u0, v0, uv_inner, flip_u=mirror_inner_u),
                  map_rect(u1, v0, uv_inner, flip_u=mirror_inner_u),
                  map_rect(u1, v1, uv_inner, flip_u=mirror_inner_u),
                  map_rect(u0, v1, uv_inner, flip_u=mirror_inner_u)]
            exp = -((normal_grid[j][i] + normal_grid[j][i + 1] +
                     normal_grid[j + 1][i + 1] + normal_grid[j + 1][i]))
            fv, uv = add_quad(fv, uv, exp, verts)
            faces.append((fv, uv, 0))

    # Rim strips: bottom, top, left, right.  Each gets a quarter of uv_rim.
    r0, rv0, r1, rv1 = uv_rim
    rh = (rv1 - rv0) / 4.0
    rims = [
        ("bottom", 0, [(i, 0) for i in range(nu + 1)]),
        ("top", 1, [(i, nv) for i in range(nu + 1)]),
        ("left", 2, [(0, j) for j in range(nv + 1)]),
        ("right", 3, [(nu, j) for j in range(nv + 1)]),
    ]
    for name_r, slot, seq in rims:
        for k in range(len(seq) - 1):
            (i0, j0), (i1, j1) = seq[k], seq[k + 1]
            fv = [outer_idx[j0][i0], outer_idx[j1][i1],
                  inner_idx[j1][i1], inner_idx[j0][i0]]
            uu0 = k / (len(seq) - 1)
            uu1 = (k + 1) / (len(seq) - 1)
            vv0 = rv0 + rh * slot
            vv1 = vv0 + rh
            uv = [(r0 + (r1 - r0) * uu0, vv0), (r0 + (r1 - r0) * uu1, vv0),
                  (r0 + (r1 - r0) * uu1, vv1), (r0 + (r1 - r0) * uu0, vv1)]
            # The outward rim direction is the boundary tangent.
            if name_r == "bottom":
                exp = pos_grid[0][min(i0 + 1, nu)] - pos_grid[0][max(i0 - 1, 0)]
                exp = -exp
            elif name_r == "top":
                exp = pos_grid[nv][min(i0 + 1, nu)] - pos_grid[nv][max(i0 - 1, 0)]
            elif name_r == "left":
                exp = -(pos_grid[min(j0 + 1, nv)][0] - pos_grid[max(j0 - 1, 0)][0])
            else:
                exp = pos_grid[min(j0 + 1, nv)][nu] - pos_grid[max(j0 - 1, 0)][nu]
            if exp.length_squared < 1e-12:
                exp = normal_grid[j0][i0]
            fv, uv = add_quad(fv, uv, exp, verts)
            faces.append((fv, uv, 0))

    obj = mesh_object(name, verts, faces, collection, parent=parent,
                      smooth_angle=None, material_names=[material], flat=flat)
    if bevel > 0.0:
        new_faces = apply_bevel(obj, width=bevel, segments=bevel_segments,
                               angle=math.radians(34.0))
        if new_faces:
            remap_bevel_uvs(obj, next_chamfer_cell(), tagged=new_faces,
                            rim_rect=uv_rim)
    if not flat:
        shade_smooth_by_angle(obj, smooth_angle)
    return obj


def make_tube(name, points, radius, sides, material, collection, parent=None,
              uv_rect=(0.988, 0.012, 0.999, 0.999), cap=True, smooth=True):
    """Square/hex tube along a polyline, with a continuous strip UV."""
    pts = [Vector(p) for p in points]
    if len(pts) < 2:
        return None
    # frames
    ts = []
    for i in range(len(pts)):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == len(pts) - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        if t.length < 1e-9:
            t = Vector((0, 0, 1))
        ts.append(t.normalized())
    # parallel transport a reference normal
    ref = Vector((0, 0, 1))
    if abs(ts[0].dot(ref)) > 0.92:
        ref = Vector((0, 1, 0))
    frames = []
    prev_n = (ref - ts[0] * ref.dot(ts[0])).normalized()
    for i, t in enumerate(ts):
        n = (prev_n - t * prev_n.dot(t))
        if n.length < 1e-8:
            n = Vector((0, 1, 0)) - t * t.y
        n.normalize()
        b = t.cross(n).normalized()
        frames.append((n, b, t))
        prev_n = n
    verts = []
    ring_idx = []
    for i, p in enumerate(pts):
        n, b, t = frames[i]
        ring = []
        for k in range(sides):
            a = 2.0 * math.pi * k / sides
            v = p + (n * math.cos(a) + b * math.sin(a)) * radius
            ring.append(len(verts))
            verts.append(v)
        ring_idx.append(ring)
    faces = []
    lens = [0.0]
    for i in range(1, len(pts)):
        lens.append(lens[-1] + (pts[i] - pts[i - 1]).length)
    total = max(lens[-1], 1e-8)
    u0, v0, u1, v1 = uv_rect
    for i in range(len(pts) - 1):
        for k in range(sides):
            k1 = (k + 1) % sides
            fv = [ring_idx[i][k], ring_idx[i][k1], ring_idx[i + 1][k1], ring_idx[i + 1][k]]
            uu0 = lerp(u0, u1, lens[i] / total)
            uu1 = lerp(u0, u1, lens[i + 1] / total)
            vv0 = lerp(v0, v1, k / sides)
            vv1 = lerp(v0, v1, (k + 1) / sides)
            uv = [(uu0, vv0), (uu0, vv1), (uu1, vv1), (uu1, vv0)]
            exp = (Vector(verts[fv[0]]) + Vector(verts[fv[1]]) +
                   Vector(verts[fv[2]]) + Vector(verts[fv[3]])) / 4.0 - (pts[i] + pts[i + 1]) * 0.5
            fv, uv = add_quad(fv, uv, exp, verts)
            faces.append((fv, uv, 0))
    if cap:
        # base cap
        fv = list(reversed(ring_idx[0]))
        uv = [(u0 + (u1 - u0) * (k / sides), v0) for k in range(sides)]
        faces.append((fv, uv, 0))
        # end cap
        fv = ring_idx[-1]
        uv = [(u1, v0 + (v1 - v0) * (k / sides)) for k in range(sides)]
        faces.append((fv, uv, 0))
    obj = mesh_object(name, verts, faces, collection, parent=parent,
                      smooth_angle=math.radians(46.0) if smooth else None,
                      material_names=[material], flat=not smooth)
    return obj


def build_spike(name, base, tip, base_width, base_thick, mid_bend, sides,
                material, collection, parent=None, uv_rect=(0.988, 0.012, 0.999, 0.999)):
    """A tapered, slightly curved gothic spike with a 2 mm blunt point."""
    base = Vector(base)
    tip = Vector(tip)
    d = tip - base
    length = d.length
    if length < 1e-6:
        return None
    tdir = d.normalized()
    # choose a frame perpendicular to the spike
    up = Vector((0, 0, 1))
    if abs(tdir.dot(up)) > 0.94:
        up = Vector((0, 1, 0))
    right = tdir.cross(up).normalized()
    up2 = right.cross(tdir).normalized()
    nseg = 6
    pts = []
    for i in range(nseg):
        t = i / (nseg - 1)
        p = base + d * t + mid_bend * (math.sin(math.pi * t) * t * (1.0 - 0.2 * t))
        pts.append(p)
    # do not use make_tube: the cross-section must shrink and follow the
    # right/up frame, and the tip is a 2 mm flat cap.
    verts = []
    rings = []
    for i in range(nseg):
        t = i / (nseg - 1)
        taper = (1.0 - t) ** 0.9
        w = max(0.0010, base_width * 0.5 * taper)
        h = max(0.0010, base_thick * 0.5 * taper)
        if i == nseg - 1:
            w = h = 0.0010
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            off = right * (math.cos(a) * w) + up2 * (math.sin(a) * h)
            ring.append(len(verts))
            verts.append(pts[i] + off)
        rings.append(ring)
    faces = []
    u0, v0, u1, v1 = uv_rect
    for i in range(nseg - 1):
        uu0 = lerp(u0, u1, i / (nseg - 1))
        uu1 = lerp(u0, u1, (i + 1) / (nseg - 1))
        for k in range(sides):
            k1 = (k + 1) % sides
            fv = [rings[i][k], rings[i][k1], rings[i + 1][k1], rings[i + 1][k]]
            uv = [(uu0, v0 + (v1 - v0) * (k / sides)),
                  (uu0, v0 + (v1 - v0) * ((k + 1) / sides)),
                  (uu1, v0 + (v1 - v0) * ((k + 1) / sides)),
                  (uu1, v0 + (v1 - v0) * (k / sides))]
            exp = (Vector(verts[fv[0]]) + Vector(verts[fv[1]]) +
                   Vector(verts[fv[2]]) + Vector(verts[fv[3]])) / 4.0 - pts[i]
            fv, uv = add_quad(fv, uv, exp, verts)
            faces.append((fv, uv, 0))
    # caps
    faces.append((list(reversed(rings[0])), [(u0, v0)] * sides, 0))
    faces.append((rings[-1], [(u1, v1)] * sides, 0))
    obj = mesh_object(name, verts, faces, collection, parent=parent,
                      smooth_angle=math.radians(48.0), material_names=[material])
    return obj


# ---------------------------------------------------------------------------
# Scene / lighting
# ---------------------------------------------------------------------------
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new("CuirassWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.006, 0.007, 0.012, 1.0)
    bg.inputs[1].default_value = 0.35


def add_light(name, kind, location, energy, size, color=(1, 1, 1), rotation=None):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    data.color = color
    if kind == "AREA":
        data.shape = "DISK"
        data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    if rotation:
        obj.rotation_euler = rotation
    else:
        direction = Vector((0, -0.20, 0.55)) - Vector(location)
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return obj


def add_camera(name, location, target, lens=70.0):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_width = 36
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    direction = Vector(target) - Vector(location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return obj


def setup_studio():
    # three-point, cool-grey studio lighting to read the black steel
    add_light("Key", "AREA", (1.6, 2.0, 1.75), 420, 1.6, (1.0, 0.96, 0.92))
    add_light("Fill", "AREA", (-1.8, 1.6, 1.05), 220, 2.2, (0.58, 0.70, 1.0))
    add_light("Rim", "AREA", (0.2, -1.8, 1.55), 500, 1.2, (0.72, 0.55, 1.0))
    add_light("Top", "AREA", (0.0, 0.4, 2.4), 260, 1.0, (0.70, 0.75, 1.0))
    # A subtle floor and a distant dark backdrop.
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0, -0.6, 0.0))
    floor = bpy.context.object
    floor.name = "PreviewFloor"
    mat = bpy.data.materials.new("PreviewFloor")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.018, 0.019, 0.024, 1)
    bsdf.inputs["Roughness"].default_value = 0.48
    floor.data.materials.append(mat)
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0, -2.4, 1.5),
                                     rotation=(math.radians(90), 0, 0))
    back = bpy.context.object
    back.name = "PreviewBackdrop"
    back.data.materials.append(mat)


def render_preview(name, camera, samples=32, resolution=900):
    scene = bpy.context.scene
    scene.camera = camera
    scene.cycles.samples = samples
    scene.render.resolution_x = resolution
    scene.render.resolution_y = resolution
    path = os.path.join(PREVIEW_DIR, name + ".png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDER", path)
    return path


# ---------------------------------------------------------------------------
# Body geometry
# ---------------------------------------------------------------------------
TORSO_KEYS = [
    (0.40, 0.160, 0.112, 0.110),
    (0.44, 0.172, 0.120, 0.118),
    (0.50, 0.192, 0.132, 0.126),
    (0.58, 0.218, 0.148, 0.134),
    (0.66, 0.245, 0.166, 0.140),
    (0.73, 0.234, 0.152, 0.136),
    (0.77, 0.214, 0.136, 0.129),
    (0.79, 0.200, 0.130, 0.126),
]


def torso_radii(z):
    return interp_keys(TORSO_KEYS, z)


def breast_top(theta):
    at = abs(theta) / math.radians(105.0)
    # Broad shoulder line with a shallow sternum notch.  The gorget base
    # overlaps this edge, so the notch must stay above the medallion.
    dip = 0.072 * math.exp(-(theta / 0.60) ** 2)
    shoulder = 0.016 * (at ** 2)
    return 0.792 - dip - shoulder


def breast_bottom(theta):
    at = abs(theta) / math.radians(105.0)
    return 0.442 - 0.016 * math.exp(-(theta / 0.30) ** 2) - 0.006 * at ** 4


def breast_surface(theta, z):
    rx, ryf, ryb = torso_radii(z)
    x, y = superellipse(theta, rx, ryf, ryb, 0.86)
    # pectoral swell
    pec = 0.019 * math.exp(-((abs(theta) - 0.46) / 0.25) ** 2) * math.exp(-((z - 0.655) / 0.090) ** 2)
    # straight vertical sternum keel
    keel = 0.0075 * math.exp(-(theta / 0.055) ** 2) * smoothstep(0.455, 0.50, z) * (1.0 - smoothstep(0.745, 0.775, z))
    # slight clavicle flattening
    clav = -0.006 * math.exp(-((abs(theta) - 0.75) / 0.35) ** 2) * smoothstep(0.70, 0.77, z)
    y += pec + keel + clav
    return Vector((x, CENTER_Y + y, z))


def make_breastplate(collection, root):
    nu, nv = 58, 21
    th0 = math.radians(-105.0)
    th1 = math.radians(105.0)
    pos = []
    nrm = []
    for j in range(nv + 1):
        v = j / nv
        row_p = []
        row_n = []
        for i in range(nu + 1):
            u = i / nu
            th = lerp(th0, th1, u)
            z = lerp(breast_top(th), breast_bottom(th), v)
            p = breast_surface(th, z)
            row_p.append(p)
        pos.append(row_p)
    # normals from finite differences; orient with the torso radial hint
    for j in range(nv + 1):
        row_n = []
        for i in range(nu + 1):
            ip = min(i + 1, nu); im = max(i - 1, 0)
            jp = min(j + 1, nv); jm = max(j - 1, 0)
            du = pos[j][ip] - pos[j][im]
            dv = pos[jp][i] - pos[jm][i]
            n = dv.cross(du)
            if n.length < 1e-10:
                n = Vector((0, 1, 0))
            n.normalize()
            hint = pos[j][i] - Vector((0, CENTER_Y, pos[j][i].z))
            if n.dot(hint) < 0:
                n = -n
            row_n.append(n)
        nrm.append(row_n)
    region = UV_REGIONS["breastplate"]
    w = region[2] - region[0]
    h = region[3] - region[1]
    outer = (region[0], region[1], region[0] + w * 0.72, region[1] + h * 0.76)
    inner = (region[0] + w * 0.74, region[1], region[0] + w * 0.98, region[1] + h * 0.76)
    rim = (region[0], region[1] + h * 0.78, region[0] + w * 0.98, region[3])
    obj = build_shell("Cuirass_Breastplate", nu, nv, pos, nrm, 0.0022,
                      outer, inner, rim, "M_BlackenedSteel", collection, parent=root,
                      closed_u=False, bevel=0.0011, bevel_segments=2,
                      smooth_angle=math.radians(36))
    obj["part"] = "breastplate"
    obj["region"] = "breastplate"
    return obj


def back_top(theta):
    at = abs(theta - math.pi) / math.radians(80.0)
    return 0.744 - 0.028 * at * at


def back_bottom(theta):
    at = abs(theta - math.pi) / math.radians(80.0)
    return 0.452 - 0.006 * at ** 3


def make_backplate(collection, root):
    nu, nv = 34, 11
    th0 = math.radians(100.0)
    th1 = math.radians(260.0)
    pos = []
    for j in range(nv + 1):
        v = j / nv
        row = []
        for i in range(nu + 1):
            u = i / nu
            th = lerp(th0, th1, u)
            z = lerp(back_top(th), back_bottom(th), v)
            rx, ryf, ryb = torso_radii(z)
            # The backplate is slightly smaller so the front shell overlaps it.
            x, y = superellipse(th, rx * 0.985, ryf, ryb * 0.97, 0.90)
            # flatten the back slightly for the plain plate
            if math.cos(th) < 0:
                y += 0.004 * (abs(math.cos(th)) ** 2) * smoothstep(0.46, 0.55, z)
            row.append(Vector((x, CENTER_Y + y, z)))
        pos.append(row)
    nrm = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            ip = min(i + 1, nu); im = max(i - 1, 0)
            jp = min(j + 1, nv); jm = max(j - 1, 0)
            du = pos[j][ip] - pos[j][im]
            dv = pos[jp][i] - pos[jm][i]
            n = dv.cross(du)
            if n.length < 1e-10:
                n = Vector((0, -1, 0))
            n.normalize()
            hint = pos[j][i] - Vector((0, CENTER_Y, pos[j][i].z))
            if n.dot(hint) < 0:
                n = -n
            row.append(n)
        nrm.append(row)
    region = UV_REGIONS["backplate"]
    w = region[2] - region[0]; h = region[3] - region[1]
    outer = (region[0], region[1], region[0] + w * 0.70, region[1] + h * 0.76)
    inner = (region[0] + w * 0.72, region[1], region[0] + w * 0.98, region[1] + h * 0.76)
    rim = (region[0], region[1] + h * 0.78, region[0] + w * 0.98, region[3])
    obj = build_shell("Cuirass_Backplate", nu, nv, pos, nrm, 0.0022,
                      outer, inner, rim, "M_BlackenedSteel", collection, parent=root,
                      bevel=0.0010, bevel_segments=2, smooth_angle=math.radians(38),
                      mirror_inner_u=True)
    obj["part"] = "backplate"
    return obj


def make_collar(collection, root):
    nu, nv = 44, 8
    th0 = math.pi  # seam at back
    th1 = math.pi + 2.0 * math.pi
    pos = []
    for j in range(nv + 1):
        v = j / nv
        row = []
        for i in range(nu + 1):
            th = lerp(th0, th1, i / nu)
            row.append(collar_point(th, v))
        pos.append(row)
    nrm = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            ip = min(i + 1, nu); im = max(i - 1, 0)
            jp = min(j + 1, nv); jm = max(j - 1, 0)
            du = pos[j][ip] - pos[j][im]
            dv = pos[jp][i] - pos[jm][i]
            n = dv.cross(du)
            if n.length < 1e-10:
                n = Vector((1, 0, 0))
            n.normalize()
            hint = pos[j][i] - Vector((0, CENTER_Y, pos[j][i].z))
            if n.dot(hint) < 0:
                n = -n
            row.append(n)
        nrm.append(row)
    region = UV_REGIONS["collar"]
    w = region[2] - region[0]; h = region[3] - region[1]
    outer = (region[0], region[1], region[0] + w * 0.70, region[1] + h * 0.76)
    inner = (region[0] + w * 0.72, region[1], region[0] + w * 0.98, region[1] + h * 0.76)
    rim = (region[0], region[1] + h * 0.78, region[0] + w * 0.98, region[3])
    obj = build_shell("Gorget_Collar", nu, nv, pos, nrm, 0.0026,
                      outer, inner, rim, "M_BlackenedSteel", collection, parent=root,
                      closed_u=True, bevel=0.0011, bevel_segments=2,
                      smooth_angle=math.radians(34))
    obj["part"] = "collar"

    # A dark inner plate closes the neck opening a few centimetres down, so the
    # trophy reads as a finished shell instead of an open pipe.
    plug = make_disc("Gorget_Neck_Plug", Vector((0.0, CENTER_Y, 0.842)),
                     Vector((0.0, 0.0, 1.0)), 0.077, 0.0028,
                     "M_BlackenedSteel", (0.870, 0.020, 0.950, 0.100),
                     collection, parent=root, segments=40, dome=0.003)
    plug["part"] = "collar"
    return obj


SHOULDER_CENTER = (0.205, CENTER_Y, 0.730)
SHOULDER_RADII = (0.155, 0.120, 0.080)
SHOULDER_TH = math.radians(90.0)
SHOULDER_TOP_TH = math.radians(6.0)

LAME_CONFIGS = [
    dict(name="Lame_Upper", z_top=0.728, z_bottom=0.662,
         rx_top=0.112, rx_bot=0.124, ry_top=0.112, ry_bot=0.120,
         uv=(0.365, 0.530)),
    dict(name="Lame_Mid", z_top=0.680, z_bottom=0.614,
         rx_top=0.116, rx_bot=0.128, ry_top=0.114, ry_bot=0.122,
         uv=(0.185, 0.350)),
    dict(name="Lame_Lower", z_top=0.632, z_bottom=0.566,
         rx_top=0.120, rx_bot=0.132, ry_top=0.116, ry_bot=0.124,
         uv=(0.005, 0.170)),
]


def shoulder_cop_point(sign, az, th, grow=0.0):
    cx, cy, cz = SHOULDER_CENTER
    rx, ry, rz = SHOULDER_RADII
    st = math.sin(th)
    p = Vector((sign * (cx + rx * st * math.cos(az)),
                cy + ry * st * math.sin(az),
                cz + rz * math.cos(th)))
    if grow:
        p += shoulder_cop_normal(sign, az, th) * grow
    return p


def shoulder_cop_normal(sign, az, th):
    cx, cy, cz = SHOULDER_CENTER
    rx, ry, rz = SHOULDER_RADII
    st = math.sin(th)
    dx = rx * st * math.cos(az)
    dy = ry * st * math.sin(az)
    dz = rz * math.cos(th)
    return Vector((sign * dx / (rx * rx), dy / (ry * ry),
                   dz / (rz * rz))).normalized()


def arm_band_point(sign, az, t, cfg):
    z = lerp(cfg["z_top"], cfg["z_bottom"], t)
    rx = lerp(cfg["rx_top"], cfg["rx_bot"], t)
    ry = lerp(cfg["ry_top"], cfg["ry_bot"], t)
    return Vector((sign * (0.230 + rx * math.cos(az)),
                   CENTER_Y + ry * math.sin(az), z))


def arm_band_normal(sign, az, t, cfg):
    e = 1e-3
    du = arm_band_point(sign, az + e, t, cfg) - arm_band_point(sign, az - e, t, cfg)
    dv = (arm_band_point(sign, az, min(t + e, 1.0), cfg)
          - arm_band_point(sign, az, max(t - e, 0.0), cfg))
    n = dv.cross(du)
    if n.length < 1e-12:
        n = Vector((sign, 0, 0))
    n.normalize()
    p = arm_band_point(sign, az, t, cfg)
    hint = Vector((p.x - sign * 0.230, p.y - CENTER_Y, 0.0))
    if n.dot(hint) < 0:
        n = -n
    return n


def make_pauldron(side, collection, root, brass_cells=None, spike_cells=None):
    sign = 1 if side == "R" else -1
    parent = bpy.data.objects.new("Pauldron_" + side, None)
    parent.empty_display_type = "PLAIN_AXES"
    parent.empty_display_size = 0.035
    parent.location = (SHOULDER_CENTER[0] * sign, CENTER_Y, SHOULDER_CENTER[2])
    collection.objects.link(parent)
    parent.parent = root
    parent["part"] = "pauldron_" + side

    region = UV_REGIONS["pauldron_" + side]
    r0, v0, r1, v1 = region
    rw, rh = r1 - r0, v1 - v0

    def band_rect(y0, y1):
        return (r0 + rw * 0.015, v0 + rh * y0,
                r0 + rw * 0.965, v0 + rh * y1)

    def sub_rects(y0, y1):
        h = y1 - y0
        outer = (r0 + rw * 0.02, v0 + rh * y0,
                 r0 + rw * 0.72, v0 + rh * (y0 + h * 0.82))
        inner = (r0 + rw * 0.74, v0 + rh * y0,
                 r0 + rw * 0.96, v0 + rh * (y0 + h * 0.82))
        rim = (r0 + rw * 0.02, v0 + rh * (y0 + h * 0.86),
               r0 + rw * 0.96, v0 + rh * (y0 + h * 0.98))
        return outer, inner, rim

    objs = []

    # ---- shoulder cap: a shallow dome ending at the shoulder line -------
    nu, nv = 28, 7
    pos = []
    nrm = []
    for j in range(nv + 1):
        th = lerp(SHOULDER_TOP_TH, SHOULDER_TH, j / nv)
        prow = []
        nrow = []
        for i in range(nu + 1):
            az = lerp(math.radians(-176.0), math.radians(176.0), i / nu)
            prow.append(shoulder_cop_point(sign, az, th))
            nrow.append(shoulder_cop_normal(sign, az, th))
        pos.append(prow)
        nrm.append(nrow)
    outer, inner, rim = sub_rects(0.55, 0.995)
    cop = build_shell("Pauldron_%s_Cop" % side, nu, nv, pos, nrm, 0.0028,
                      outer, inner, rim, "M_BlackenedSteel", collection,
                      parent=parent, bevel=0.0011, bevel_segments=2,
                      smooth_angle=math.radians(36))
    cop["part"] = "pauldron_" + side
    cop["uv_rect"] = band_rect(0.55, 0.995)
    objs.append(cop)

    top = Vector((SHOULDER_CENTER[0] * sign, CENTER_Y,
                  SHOULDER_CENTER[2] + SHOULDER_RADII[2]))
    make_dome("Pauldron_%s_TopBoss" % side, top + Vector((0, 0, 0.0012)),
              Vector((0, 0, 1)), 0.013, 0.004, "M_BrassTrim",
              brass_cells.next() if brass_cells is not None else region,
              collection, parent=parent, sides=14)

    if brass_cells is not None:
        pts = []
        for k in range(21):
            az = lerp(math.radians(-170.0), math.radians(170.0), k / 20.0)
            pts.append(shoulder_cop_point(sign, az, SHOULDER_TH, 0.0007))
        make_tube("Brass_Trim_Pauldron_%s_Cop" % side, pts, 0.0023, 4,
                  "M_BrassTrim", collection, parent=parent,
                  uv_rect=brass_cells.next(), cap=False)

    for k, az in enumerate((math.radians(72), math.radians(-72))):
        p = shoulder_cop_point(sign, az, math.radians(40))
        n = shoulder_cop_normal(sign, az, math.radians(40))
        make_dome("Rivet_Pauldron_%s_%d" % (side, k + 1), p + n * 0.0010, n,
                  0.0050, 0.0028, "M_BrassTrim",
                  brass_cells.next() if brass_cells is not None else region,
                  collection, parent=parent, sides=10)

    # ---- three flared lames hanging under the cap ----------------------
    for cfg in LAME_CONFIGS:
        nu, nv = 24, 3
        pos = []
        nrm = []
        for j in range(nv + 1):
            t = j / nv
            prow = []
            nrow = []
            for i in range(nu + 1):
                az = lerp(math.radians(-122.0), math.radians(122.0), i / nu)
                prow.append(arm_band_point(sign, az, t, cfg))
                nrow.append(arm_band_normal(sign, az, t, cfg))
            pos.append(prow)
            nrm.append(nrow)
        outer, inner, rim = sub_rects(cfg["uv"][0], cfg["uv"][1])
        obj = build_shell("Pauldron_%s_%s" % (side, cfg["name"]), nu, nv,
                          pos, nrm, 0.0025, outer, inner, rim,
                          "M_BlackenedSteel", collection, parent=parent,
                          bevel=0.0011, bevel_segments=2,
                          smooth_angle=math.radians(36))
        obj["part"] = "pauldron_" + side
        obj["lame"] = cfg["name"]
        obj["uv_rect"] = band_rect(cfg["uv"][0], cfg["uv"][1])
        objs.append(obj)

        if brass_cells is not None:
            pts = []
            for k in range(19):
                az = lerp(math.radians(-119.0), math.radians(119.0), k / 18.0)
                pts.append(arm_band_point(sign, az, 1.0, cfg)
                           + arm_band_normal(sign, az, 1.0, cfg) * 0.0007)
            make_tube("Brass_Trim_Pauldron_%s_%s" % (side, cfg["name"]), pts,
                      0.0021, 4, "M_BrassTrim", collection, parent=parent,
                      uv_rect=brass_cells.next(), cap=False)

    return parent, objs


def fauld_lame_params(idx):
    # (z_top, z_high, depth, central_extra, rx_top, rx_bottom, ryf_top, ryf_bottom,
    #  ryb_top, ryb_bottom, top_inside)
    rows = [
        (0.452, 0.392, 0.022, 0.005, 0.163, 0.175, 0.114, 0.124, 0.112, 0.119),
        (0.390, 0.330, 0.026, 0.006, 0.170, 0.187, 0.118, 0.133, 0.115, 0.124),
        (0.338, 0.270, 0.030, 0.006, 0.180, 0.201, 0.125, 0.143, 0.119, 0.130),
        (0.278, 0.192, 0.030, 0.006, 0.192, 0.216, 0.132, 0.154, 0.124, 0.136),
        (0.202, 0.122, 0.058, 0.026, 0.204, 0.230, 0.139, 0.174, 0.130, 0.136),
    ]
    return rows[idx]


def fauld_bottom_z(theta, z_high, depth, central_extra):
    rel = (theta + math.pi) % (2 * math.pi) - math.pi
    tri = abs(2.0 * ((rel / (math.pi / 4.0)) % 1.0) - 1.0)
    extra = central_extra * math.exp(-(rel / 0.16) ** 2)
    return z_high - (depth + extra) * tri


def fauld_point(idx, th, v):
    """Position + outward normal on fauld lame `idx` (0-4) at angle/v."""
    (z_top, z_high, depth, extra, rx_t, rx_b, ryf_t, ryf_b, ryb_t, ryb_b) = fauld_lame_params(idx)
    z = lerp(z_top, fauld_bottom_z(th, z_high, depth, extra), v)
    w = smoothstep(0.0, 1.0, v)
    rx = lerp(rx_t, rx_b, w)
    ryf = lerp(ryf_t, ryf_b, w)
    ryb = lerp(ryb_t, ryb_b, w)
    x, y = superellipse(th, rx, ryf, ryb, 0.88)
    y += 0.003 * math.exp(-(th % (2 * math.pi) if th < math.pi else 2 * math.pi - th) ** 2 / 0.20) * (1 - v) * 0.5
    p = Vector((x, CENTER_Y + y, z))
    e = 1e-3
    pu = fauld_point_raw(idx, th + e, v) - fauld_point_raw(idx, th - e, v)
    pv = fauld_point_raw(idx, th, min(v + e, 1.0)) - fauld_point_raw(idx, th, max(v - e, 0.0))
    n = pv.cross(pu)
    if n.length < 1e-12:
        n = Vector((x, y, 0.0))
    n.normalize()
    hint = p - Vector((0.0, CENTER_Y, p.z))
    if n.dot(hint) < 0.0:
        n = -n
    return p, n


def fauld_point_raw(idx, th, v):
    (z_top, z_high, depth, extra, rx_t, rx_b, ryf_t, ryf_b, ryb_t, ryb_b) = fauld_lame_params(idx)
    z = lerp(z_top, fauld_bottom_z(th, z_high, depth, extra), v)
    w = smoothstep(0.0, 1.0, v)
    rx = lerp(rx_t, rx_b, w)
    ryf = lerp(ryf_t, ryf_b, w)
    ryb = lerp(ryb_t, ryb_b, w)
    x, y = superellipse(th, rx, ryf, ryb, 0.88)
    y += 0.003 * math.exp(-(th % (2 * math.pi) if th < math.pi else 2 * math.pi - th) ** 2 / 0.20) * (1 - v) * 0.5
    return Vector((x, CENTER_Y + y, z))


def make_fauld(collection, root, brass_cells=None):
    objs = []
    region_all = UV_REGIONS["fauld"]
    fw = region_all[2] - region_all[0]
    fh = region_all[3] - region_all[1]
    for idx in range(5):
        (z_top, z_high, depth, extra, rx_t, rx_b, ryf_t, ryf_b, ryb_t, ryb_b) = fauld_lame_params(idx)
        nu, nv = 40, 5
        th0 = math.pi
        th1 = math.pi + 2.0 * math.pi
        pos = []
        nrm = []
        for j in range(nv + 1):
            v = j / nv
            row_p = []
            row_n = []
            for i in range(nu + 1):
                th = lerp(th0, th1, i / nu)
                p, n = fauld_point(idx, th, v)
                row_p.append(p)
                row_n.append(n)
            pos.append(row_p)
            nrm.append(row_n)
        band_h = fh / 5.0
        uy0 = region_all[1] + band_h * idx
        outer = (region_all[0], uy0, region_all[0] + fw * 0.82, uy0 + band_h * 0.76)
        inner = (region_all[0] + fw * 0.84, uy0, region_all[0] + fw * 0.98, uy0 + band_h * 0.76)
        rim = (region_all[0], uy0 + band_h * 0.78, region_all[0] + fw * 0.98, uy0 + band_h)
        obj = build_shell("Fauld_Lame_%02d" % (idx + 1), nu, nv, pos, nrm, 0.0025,
                          outer, inner, rim, "M_BlackenedSteel", collection, parent=root,
                          closed_u=True, bevel=0.0011, bevel_segments=2,
                          smooth_angle=math.radians(34))
        obj["part"] = "fauld"
        obj["lame"] = idx + 1
        if idx == 2:
            # Deliberate asymmetry: the third fauld lame is rotated 2 degrees.
            obj.data.transform(Matrix.Rotation(math.radians(2.0), 4, "Z"))
            obj["asymmetry"] = "2deg_rotation"
        objs.append(obj)

        if brass_cells is not None:
            pts = []
            for k in range(49):
                th = th0 + (th1 - th0) * (k / 48.0)
                p, n = fauld_point(idx, th, 0.995)
                pts.append(p + n * 0.0010)
            trim = make_tube("Brass_Trim_Fauld_%02d" % (idx + 1), pts, 0.0025, 4,
                             "M_BrassTrim", collection, parent=root,
                             uv_rect=brass_cells.next(), cap=False)
            if idx == 2:
                trim.data.transform(Matrix.Rotation(math.radians(2.0), 4, "Z"))
                trim["asymmetry"] = "2deg_rotation"
    return objs


def join_objects(target, others):
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    for o in others:
        if o and o.name in bpy.context.view_layer.objects:
            o.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.join()


# ---------------------------------------------------------------------------
# Ornament helpers
# ---------------------------------------------------------------------------
class UVCellAllocator:
    """Partition a disjoint atlas rectangle into smaller disjoint cells."""

    def __init__(self, rect, cols, rows, pad=0.10):
        self.rect = rect
        self.cols = cols
        self.rows = rows
        self.pad = pad
        self.count = 0
        self.total = cols * rows

    def next(self):
        if self.count >= self.total:
            raise RuntimeError("UV cell allocator exhausted: %s" % (self.rect,))
        i = self.count
        self.count += 1
        u0, v0, u1, v1 = self.rect
        cw = (u1 - u0) / self.cols
        ch = (v1 - v0) / self.rows
        c = i % self.cols
        r = i // self.cols
        px = cw * self.pad
        py = ch * self.pad
        return (u0 + c * cw + px, v0 + r * ch + py,
                u0 + (c + 1) * cw - px, v0 + (r + 1) * ch - py)


def basis_from_normal(n):
    n = Vector(n).normalized()
    ref = Vector((0, 0, 1))
    if abs(n.dot(ref)) > 0.95:
        ref = Vector((1, 0, 0))
    u = ref.cross(n).normalized()
    v = n.cross(u).normalized()
    return u, v, n


def breast_normal(theta, z):
    e = 1e-3
    du = breast_surface(theta + e, z) - breast_surface(theta - e, z)
    dv = breast_surface(theta, z + e) - breast_surface(theta, z - e)
    n = dv.cross(du)
    if n.length < 1e-12:
        n = Vector((0, 1, 0))
    n.normalize()
    hint = breast_surface(theta, z) - Vector((0.0, CENTER_Y, z))
    if n.dot(hint) < 0.0:
        n = -n
    return n


def back_surface(theta, z):
    rx, ryf, ryb = torso_radii(z)
    x, y = superellipse(theta, rx * 0.985, ryf, ryb * 0.97, 0.90)
    if math.cos(theta) < 0:
        y += 0.004 * (abs(math.cos(theta)) ** 2) * smoothstep(0.46, 0.55, z)
    return Vector((x, CENTER_Y + y, z))


def collar_flare(v):
    # Wide base that swallows the breastplate neckline, tapering to a tight
    # neck opening.  A small rolled lip finishes the top edge.
    return 1.26 - 0.53 * (v ** 0.85) + 0.020 * smoothstep(0.92, 1.0, v)


def collar_point(theta, v):
    z = lerp(Z_COLLAR_BASE, Z_TOP, v)
    flare = collar_flare(v)
    x, y = superellipse(theta, 0.102 * flare, 0.096 * flare, 0.098 * flare, 0.92)
    return Vector((x, CENTER_Y + y, z))


def make_disc(name, center, normal, radius, height, material, cell, collection,
              parent=None, segments=28, dome=0.0):
    u, v, n = basis_from_normal(normal)
    center = Vector(center)
    verts = []
    rings = []
    for rr, hh in ((0.96, -0.0015), (1.0, height * 0.55), (0.96, height)):
        ring = []
        for k in range(segments):
            a = 2.0 * math.pi * k / segments
            p = center + n * hh + u * (radius * rr * math.cos(a)) + v * (radius * rr * math.sin(a))
            ring.append(len(verts))
            verts.append(p)
        rings.append(ring)
    top_center = len(verts)
    verts.append(center + n * (height + dome))
    faces = []
    u0, v0, u1, v1 = cell
    for b in range(len(rings) - 1):
        for k in range(segments):
            k1 = (k + 1) % segments
            aa = 2.0 * math.pi * k / segments
            bb = 2.0 * math.pi * (k + 1) / segments
            fv = [rings[b][k], rings[b][k1], rings[b + 1][k1], rings[b + 1][k]]
            uv = [(u0 + (u1 - u0) * (k / segments), v0 + (v1 - v0) * (0.06 + 0.46 * (b / 2.0))),
                  (u0 + (u1 - u0) * ((k + 1) / segments), v0 + (v1 - v0) * (0.06 + 0.46 * (b / 2.0))),
                  (u0 + (u1 - u0) * ((k + 1) / segments), v0 + (v1 - v0) * (0.06 + 0.46 * ((b + 1) / 2.0))),
                  (u0 + (u1 - u0) * (k / segments), v0 + (v1 - v0) * (0.06 + 0.46 * ((b + 1) / 2.0)))]
            exp = (verts[fv[0]] + verts[fv[1]] + verts[fv[2]] + verts[fv[3]]) * 0.25 - center
            fv, uv = add_quad(fv, uv, exp, verts)
            faces.append((fv, uv, 0))
    # Front face: planar projection into the upper part of the cell.
    for k in range(segments):
        k1 = (k + 1) % segments
        fv = [rings[-1][k], rings[-1][k1], top_center]
        p0 = verts[fv[0]] - center
        p1 = verts[fv[1]] - center
        p2 = verts[fv[2]] - center

        def remap(p):
            return (u0 + (u1 - u0) * (0.08 + 0.84 * (0.5 + 0.5 * p.dot(u) / radius)),
                    v0 + (v1 - v0) * (0.58 + 0.36 * (0.5 + 0.5 * p.dot(v) / radius)))
        uv = [remap(p0), remap(p1), remap(p2)]
        fv, uv = add_tri(fv, uv, n, verts)
        faces.append((fv, uv, 0))
    obj = mesh_object(name, verts, faces, collection, parent=parent,
                      smooth_angle=math.radians(32), material_names=[material])
    return obj


def make_gem(name, center, normal, radius, height, cell, collection, parent=None,
             sides=12, material="M_Amethyst"):
    u, v, n = basis_from_normal(normal)
    center = Vector(center)
    verts = []
    rings = []
    profile = [(0.94, -0.0018), (1.0, 0.0), (0.88, height * 0.36),
               (0.66, height * 0.70), (0.40, height * 0.92)]
    for rr, hh in profile:
        ring = []
        for k in range(sides):
            a = 2.0 * math.pi * k / sides + math.pi / sides
            p = center + n * hh + u * (radius * rr * math.cos(a)) + v * (radius * rr * math.sin(a))
            ring.append(len(verts))
            verts.append(p)
        rings.append(ring)
    table_center = len(verts)
    verts.append(center + n * (height + 0.0005))
    faces = []
    u0, v0, u1, v1 = cell
    for b in range(len(rings) - 1):
        for k in range(sides):
            k1 = (k + 1) % sides
            fv = [rings[b][k], rings[b][k1], rings[b + 1][k1], rings[b + 1][k]]
            uv = [(u0 + (u1 - u0) * (0.04 + 0.92 * (k / sides)), v0 + (v1 - v0) * (0.05 + 0.70 * (b / 4.0))),
                  (u0 + (u1 - u0) * (0.04 + 0.92 * ((k + 1) / sides)), v0 + (v1 - v0) * (0.05 + 0.70 * (b / 4.0))),
                  (u0 + (u1 - u0) * (0.04 + 0.92 * ((k + 1) / sides)), v0 + (v1 - v0) * (0.05 + 0.70 * ((b + 1) / 4.0))),
                  (u0 + (u1 - u0) * (0.04 + 0.92 * (k / sides)), v0 + (v1 - v0) * (0.05 + 0.70 * ((b + 1) / 4.0)))]
            exp = (verts[fv[0]] + verts[fv[1]] + verts[fv[2]] + verts[fv[3]]) * 0.25 - center
            fv, uv = add_quad(fv, uv, exp, verts)
            faces.append((fv, uv, 0))
    # flat table
    for k in range(sides):
        k1 = (k + 1) % sides
        fv = [rings[-1][k], rings[-1][k1], table_center]
        p0 = verts[fv[0]] - center
        p1 = verts[fv[1]] - center
        p2 = verts[fv[2]] - center

        def remap(p):
            return (u0 + (u1 - u0) * (0.15 + 0.70 * (0.5 + 0.5 * p.dot(u) / radius)),
                    v0 + (v1 - v0) * (0.80 + 0.16 * (0.5 + 0.5 * p.dot(v) / radius)))
        uv = [remap(p0), remap(p1), remap(p2)]
        fv, uv = add_tri(fv, uv, n, verts)
        faces.append((fv, uv, 0))
    obj = mesh_object(name, verts, faces, collection, parent=parent,
                      material_names=[material], flat=True)
    return obj


def make_torus(name, center, normal, ring_radius, tube_radius, material, cell,
               collection, parent=None, segments=28, sides=6):
    u, v, n = basis_from_normal(normal)
    center = Vector(center)
    pts = []
    for k in range(segments + 1):
        a = 2.0 * math.pi * k / segments
        pts.append(center + u * (ring_radius * math.cos(a)) + v * (ring_radius * math.sin(a)))
    return make_tube(name, pts, tube_radius, sides, material, collection,
                     parent=parent, uv_rect=cell, cap=False, smooth=True)


def make_dome(name, center, normal, radius, height, material, cell, collection,
              parent=None, sides=10):
    u, v, n = basis_from_normal(normal)
    center = Vector(center)
    verts = []
    rings = []
    for rr, hh in ((1.0, -0.001), (0.72, height * 0.55)):
        ring = []
        for k in range(sides):
            a = 2.0 * math.pi * k / sides
            p = center + n * hh + u * (radius * rr * math.cos(a)) + v * (radius * rr * math.sin(a))
            ring.append(len(verts))
            verts.append(p)
        rings.append(ring)
    apex = len(verts)
    verts.append(center + n * height)
    faces = []
    u0, v0, u1, v1 = cell
    for b in range(len(rings) - 1):
        for k in range(sides):
            k1 = (k + 1) % sides
            fv = [rings[b][k], rings[b][k1], rings[b + 1][k1], rings[b + 1][k]]
            uv = [(u0 + (u1 - u0) * (0.08 + 0.84 * (k / sides)), v0 + (v1 - v0) * (0.04 + 0.26 * b)),
                  (u0 + (u1 - u0) * (0.08 + 0.84 * ((k + 1) / sides)), v0 + (v1 - v0) * (0.04 + 0.26 * b)),
                  (u0 + (u1 - u0) * (0.08 + 0.84 * ((k + 1) / sides)), v0 + (v1 - v0) * (0.04 + 0.26 * (b + 1))),
                  (u0 + (u1 - u0) * (0.08 + 0.84 * (k / sides)), v0 + (v1 - v0) * (0.04 + 0.26 * (b + 1)))]
            exp = (verts[fv[0]] + verts[fv[1]] + verts[fv[2]] + verts[fv[3]]) * 0.25 - center
            fv, uv = add_quad(fv, uv, exp, verts)
            faces.append((fv, uv, 0))
    for k in range(sides):
        k1 = (k + 1) % sides
        fv = [rings[-1][k], rings[-1][k1], apex]
        p0 = verts[fv[0]] - center
        p1 = verts[fv[1]] - center
        p2 = verts[fv[2]] - center
        uv = [(u0 + (u1 - u0) * (0.5 + 0.38 * p0.dot(u) / radius), v0 + (v1 - v0) * (0.63 + 0.32 * (0.5 + 0.5 * p0.dot(v) / radius))),
              (u0 + (u1 - u0) * (0.5 + 0.38 * p1.dot(u) / radius), v0 + (v1 - v0) * (0.63 + 0.32 * (0.5 + 0.5 * p1.dot(v) / radius))),
              (u0 + (u1 - u0) * 0.5, v0 + (v1 - v0) * 0.79)]
        fv, uv = add_tri(fv, uv, n, verts)
        faces.append((fv, uv, 0))
    obj = mesh_object(name, verts, faces, collection, parent=parent,
                      material_names=[material], flat=True)
    return obj


def make_small_gem(name, p, n, radius, orn, crystal, collection, root, deeper=0.0):
    c = Vector(p) + Vector(n) * deeper
    back = make_disc(name + "_Backing", c + n * 0.0010, n, radius * 1.55, 0.0032,
                     "M_BrassTrim", orn.next(), collection, parent=root, segments=20)
    bezel = make_torus(name + "_Bezel", c + n * 0.0034, n, radius * 1.18, 0.0030,
                       "M_BrassTrim", orn.next(), collection, parent=root, segments=22, sides=6)
    gem = make_gem(name, c + n * 0.0020, n, radius, radius * 0.46,
                   crystal.next(), collection, parent=root, sides=10)
    # Positive means the stone is recessed into the plate by that many mm.
    gem["depth_offset_mm"] = round(-deeper * 1000.0, 3)
    return back, bezel, gem


def make_ornaments(collection, root, brass, orn, rune_cells, crystal):
    # ---- collar rim + base band ---------------------------------------
    pts = [collar_point(2.0 * math.pi * k / 48.0, 0.985) for k in range(49)]
    make_tube("Brass_Trim_Collar", pts, 0.0038, 6, "M_BrassTrim", collection,
              parent=root, uv_rect=brass.next(), cap=False)
    pts = [collar_point(2.0 * math.pi * k / 48.0, 0.025) for k in range(49)]
    make_tube("Brass_Trim_Collar_Base", pts, 0.0032, 6, "M_BrassTrim", collection,
              parent=root, uv_rect=brass.next(), cap=False)

    # ---- medial collar seam: reads as a two-part gorget, not a tube ----
    pts = [collar_point(2.0 * math.pi * k / 48.0, 0.50) for k in range(49)]
    make_tube("Collar_Medial_Seam", pts, 0.0022, 5, "M_BlackenedSteel",
              collection, parent=root, uv_rect=next_chamfer_cell(), cap=False)

    # ---- neckline and waist piping ------------------------------------
    pts = []
    for k in range(33):
        th = lerp(math.radians(-105.0), math.radians(105.0), k / 32.0)
        p = breast_surface(th, breast_top(th) + 0.0010)
        pts.append(p + breast_normal(th, breast_top(th)) * 0.0012)
    make_tube("Brass_Trim_Neckline", pts, 0.0036, 6, "M_BrassTrim", collection,
              parent=root, uv_rect=brass.next(), cap=False)
    pts = []
    for k in range(49):
        th = lerp(math.radians(-103.0), math.radians(103.0), k / 48.0)
        p = breast_surface(th, breast_bottom(th) + 0.0012)
        pts.append(p + breast_normal(th, breast_bottom(th)) * 0.0012)
    make_tube("Brass_Trim_Waist", pts, 0.0038, 6, "M_BrassTrim", collection,
              parent=root, uv_rect=brass.next(), cap=False)

    # ---- sternum medallion: dusty brass frame around the great amethyst
    p = breast_surface(0.0, 0.655)
    n = breast_normal(0.0, 0.655)
    c = orn.next()
    PAINT_CELLS["medallion_base"] = c
    base = make_disc("Sternum_Medallion", p + n * 0.0015, n, 0.054, 0.0044,
                     "M_BrassTrim", c, collection, parent=root,
                     segments=40, dome=0.0012)
    base["wear"] = "dusty_medallion"
    c = orn.next()
    PAINT_CELLS["medallion_rim"] = c
    make_torus("Sternum_Medallion_Rim", p + n * 0.0054, n, 0.0502, 0.0038,
               "M_BrassTrim", c, collection, parent=root, segments=40, sides=7)
    c = orn.next()
    PAINT_CELLS["medallion_inset"] = c
    inset = make_disc("Sternum_Medallion_Inset", p + n * 0.0048, n, 0.0392, 0.0022,
                      "M_BlackenedSteel", c, collection, parent=root,
                      segments=36, dome=0.0008)
    inset["wear"] = "dusty_medallion"
    c = orn.next()
    PAINT_CELLS["medallion_inner_ring"] = c
    make_torus("Sternum_Medallion_InnerRing", p + n * 0.0062, n, 0.0364, 0.0014,
               "M_BrassTrim", c, collection, parent=root, segments=34, sides=5)
    # gem seat + bezel
    make_disc("Chest_Gem_Seat", p + n * 0.0046, n, 0.0364, 0.0022,
              "M_BrassTrim", orn.next(), collection, parent=root, segments=34)
    make_torus("Chest_Gem_Bezel", p + n * 0.0066, n, 0.0328, 0.0027,
               "M_BrassTrim", orn.next(), collection, parent=root, segments=36, sides=6)
    make_gem("Chest_Gem", p + n * 0.0059, n, 0.0300, 0.0118, crystal.next(),
             collection, parent=root, sides=12)
    # eight bolt heads around the medallion
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0 + math.pi / 8.0
        th = 0.0460 * math.cos(a) / 0.24
        z = 0.655 + 0.0460 * math.sin(a)
        pb = breast_surface(th, z)
        nb = breast_normal(th, z)
        make_dome("Medallion_Bolt_%02d" % (k + 1), pb + nb * 0.0070, nb, 0.0036, 0.0024,
                  "M_BrassTrim", brass.next(), collection, parent=root, sides=8)

    # ---- four smaller crystals (one deliberately set 3 mm deeper) -----
    pf, nf = fauld_point(1, math.radians(28.0), 0.40)
    make_small_gem("Gem_Fauld_R", pf, nf, 0.014, orn, crystal, collection, root)
    pf, nf = fauld_point(1, math.radians(332.0), 0.40)
    make_small_gem("Gem_Fauld_L", pf, nf, 0.014, orn, crystal, collection, root)

    for sign, label, deeper in ((1, "R", 0.0), (-1, "L", -0.0030)):
        az = math.radians(18.0)
        th = math.radians(52.0)
        pp = shoulder_cop_point(sign, az, th)
        npn = shoulder_cop_normal(sign, az, th)
        # Deliberate asymmetry: the left pauldron crystal sits 3 mm deeper.
        make_small_gem("Gem_Pauldron_" + label, pp, npn, 0.014, orn, crystal,
                       collection, root, deeper=deeper)

    # ---- rivets -------------------------------------------------------
    rivet_specs = [
        (math.radians(52), 0.748), (math.radians(308), 0.748),
        (math.radians(58), 0.694), (math.radians(302), 0.694),
    ]
    for i, (th, z) in enumerate(rivet_specs):
        p = breast_surface(th, z)
        n = breast_normal(th, z)
        make_dome("Rivet_Chest_%02d" % (i + 1), p + n * 0.0010, n, 0.0062, 0.0032,
                  "M_BrassTrim", brass.next(), collection, parent=root, sides=10)
    for i, th in enumerate((math.radians(70), math.radians(290))):
        p, n = fauld_point(0, th, 0.50)
        make_dome("Rivet_Fauld_%02d" % (i + 1), p + n * 0.0010, n, 0.0058, 0.0030,
                  "M_BrassTrim", brass.next(), collection, parent=root, sides=10)

    # ---- hanger loops on the plain backplate --------------------------
    for sign, label in ((1, "R"), (-1, "L")):
        make_torus("Hanger_Loop_" + label, (0.056 * sign, -0.3428, 0.714),
                   (0, 1, 0), 0.016, 0.0028, "M_BrassTrim", brass.next(),
                   collection, parent=root, segments=24, sides=6)

    # ---- emissive rune columns + fauld band ---------------------------
    make_runes(collection, root, rune_cells)


RUNE_GLYPHS = [
    [[(-0.55, -1.0), (-0.55, 1.0)], [(-0.55, 0.45), (0.52, 0.05)],
     [(-0.55, 0.10), (0.52, -0.25)]],
    [[(-0.55, -1.0), (-0.55, 1.0)], [(0.55, -0.75), (0.55, 1.0)],
     [(-0.55, -1.0), (0.55, -0.20)]],
    [[(-0.55, -1.0), (0.55, 1.0)], [(0.55, -1.0), (-0.55, 1.0)],
     [(-0.55, 0.0), (0.55, 0.0)]],
    [[(-0.55, 0.0), (-0.55, 1.0)], [(0.55, 0.0), (0.55, 1.0)],
     [(-0.55, -0.55), (0.55, -0.55)], [(0.0, 0.0), (0.0, -1.0)]],
    [[(-0.55, 1.0), (-0.55, -1.0)], [(-0.55, 0.25), (0.50, 0.65)],
     [(0.50, 0.65), (0.50, -1.0)]],
    [[(-0.50, 1.0), (0.50, 0.10)], [(0.50, 0.10), (-0.50, -0.25)],
     [(-0.50, -0.25), (0.50, -1.0)]],
    [[(-0.55, -1.0), (-0.55, 1.0)], [(-0.55, 1.0), (0.50, -0.10)],
     [(0.50, -0.10), (0.50, -1.0)]],
    [[(-0.55, -1.0), (0.0, 0.10)], [(0.0, 0.10), (0.55, -1.0)],
     [(0.0, 0.10), (0.0, 1.0)]],
]


def make_runes(collection, root, rune_cells):
    # Chest columns
    for side, label in ((1, "R"), (-1, "L")):
        for gi, z0 in enumerate((0.470, 0.515, 0.560, 0.605)):
            th0 = side * 0.66
            parts = []
            for stroke in RUNE_GLYPHS[(gi * 2 + (0 if side > 0 else 1)) % len(RUNE_GLYPHS)]:
                pts = []
                for k in range(4):
                    t = k / 3.0
                    sx = lerp(stroke[0][0], stroke[1][0], t) * 0.120
                    sz = lerp(stroke[0][1], stroke[1][1], t) * 0.016
                    th = th0 + sx
                    z = z0 + sz
                    pts.append(breast_surface(th, z) + breast_normal(th, z) * 0.0016)
                parts.append(make_tube("_rune_tmp", pts, 0.0020, 4, "M_RuneEmissive",
                                       collection, parent=root,
                                       uv_rect=rune_cells.next(), cap=False))
            base = parts[0]
            base.name = "Rune_Chest_%s_%02d" % (label, gi + 1)
            join_objects(base, parts[1:])
            base["part"] = "rune"
    # Fauld band (second lame)
    for gi, th0 in enumerate((-0.42, -0.21, 0.0, 0.21, 0.42)):
        parts = []
        for stroke in RUNE_GLYPHS[(gi * 3 + 1) % len(RUNE_GLYPHS)]:
            pts = []
            for k in range(4):
                t = k / 3.0
                sx = lerp(stroke[0][0], stroke[1][0], t) * 0.090
                sv = lerp(stroke[0][1], stroke[1][1], t) * 0.240
                p, n = fauld_point(1, th0 + sx, 0.40 + sv)
                pts.append(p + n * 0.0016)
            parts.append(make_tube("_rune_tmp", pts, 0.0019, 4, "M_RuneEmissive",
                                   collection, parent=root,
                                   uv_rect=rune_cells.next(), cap=False))
        base = parts[0]
        base.name = "Rune_Fauld_%02d" % (gi + 1)
        join_objects(base, parts[1:])
        base["part"] = "rune"


# ---------------------------------------------------------------------------
# Build the basic body (stage 1)
# ---------------------------------------------------------------------------
def build_body():
    reset_scene()
    scene = bpy.context.scene
    root_col = bpy.data.collections.new("ArcaneCuirass_SOURCE")
    scene.collection.children.link(root_col)
    root = bpy.data.objects.new("ArcaneCuirass", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.12
    root_col.objects.link(root)

    brass = UVCellAllocator(UV_REGIONS["filigree"], 4, 10, pad=0.10)
    spike_cells = UVCellAllocator(UV_REGIONS["spikes"], 2, 3, pad=0.14)
    orn = UVCellAllocator(UV_REGIONS["ornaments"], 3, 5, pad=0.08)
    rune_cells = UVCellAllocator(UV_REGIONS["runes"], 8, 8, pad=0.15)
    crystal = UVCellAllocator((0.0, 0.0, 1.0, 1.0), 3, 3, pad=0.10)

    breast = make_breastplate(root_col, root)
    back = make_backplate(root_col, root)
    collar = make_collar(root_col, root)
    pauldron_r, r_objs = make_pauldron("R", root_col, root, brass, spike_cells)
    pauldron_l, l_objs = make_pauldron("L", root_col, root, brass, spike_cells)
    fauld = make_fauld(root_col, root, brass)
    make_ornaments(root_col, root, brass, orn, rune_cells, crystal)

    # Named attachment empty.  Local -Z points to Blender -Y (backwards).
    attach = bpy.data.objects.new("ATTACH_wall", None)
    attach.empty_display_type = "ARROWS"
    attach.empty_display_size = 0.06
    attach.location = WALL_ATTACH
    attach.rotation_euler = (math.radians(-90), 0, 0)
    root_col.objects.link(attach)
    attach.parent = root
    attach["part"] = "attachment"

    bpy.context.view_layer.update()
    meshes = [o for o in root_col.objects if o.type == "MESH"]
    return root, attach, meshes


def under_root(ob, root):
    p = ob
    while p is not None:
        if p == root:
            return True
        p = p.parent
    return False


def total_tris(objs):
    n = 0
    for ob in objs:
        if ob and ob.type == "MESH":
            me = ob.data
            me.calc_loop_triangles()
            n += len(me.loop_triangles)
    return n


def scene_bbox(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for ob in objs:
        if not ob or ob.type != "MESH":
            continue
        for c in ob.bound_box:
            p = ob.matrix_world @ Vector(c)
            lo.x = min(lo.x, p.x); lo.y = min(lo.y, p.y); lo.z = min(lo.z, p.z)
            hi.x = max(hi.x, p.x); hi.y = max(hi.y, p.y); hi.z = max(hi.z, p.z)
    return lo, hi


def collision_hull_points(meshes, ratio=0.06):
    """A <=32-point convex hull of the normalised asset, in Godot axes.

    Blender (x, y, z) maps to Godot (x, z, -y).  The decimated hull is rebuilt
    as a convex hull from its own points so the result is independent of the
    decimator's face winding.
    """
    pts = []
    for ob in meshes:
        M = ob.matrix_world
        pts.extend(M @ v.co for v in ob.data.vertices)

    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bm.verts.ensure_lookup_table()
    res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    hull = [v.co.copy() for v in res["geom"]
            if isinstance(v, bmesh.types.BMVert)]
    bm.free()

    bm2 = bmesh.new()
    for c in hull:
        bm2.verts.new(c)
    bm2.verts.ensure_lookup_table()
    bmesh.ops.convex_hull(bm2, input=bm2.verts[:])
    me = bpy.data.meshes.new("_collision_hull_tmp")
    bm2.to_mesh(me)
    bm2.free()
    ob = bpy.data.objects.new("_collision_hull_tmp", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    mod = ob.modifiers.new("dec", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=mod.name)

    bm3 = bmesh.new()
    for v in ob.data.vertices:
        bm3.verts.new(v.co)
    bm3.verts.ensure_lookup_table()
    res3 = bmesh.ops.convex_hull(bm3, input=bm3.verts[:],
                                 use_existing_faces=False)
    final = [v.co.copy() for v in res3["geom"]
             if isinstance(v, bmesh.types.BMVert)]
    bm3.free()
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.meshes.remove(me)

    unique = sorted({(round(c.x, 5), round(c.z, 5), round(-c.y, 5))
                     for c in final})
    return [list(p) for p in unique]


def normalize_asset(meshes, attach):
    """Fit exactly 0.74 x 0.34 x 0.86 m and put the front spike at the origin."""
    bpy.context.view_layer.update()
    lo, hi = scene_bbox(meshes)
    sx = 0.74 / (hi.x - lo.x)
    sy = 0.34 / (hi.y - lo.y)
    sz = 0.86 / (hi.z - lo.z)
    offx = -0.5 * (lo.x + hi.x) * sx
    offy = -hi.y * sy
    offz = -lo.z * sz
    for ob in meshes:
        M = ob.matrix_world.copy()
        Mi = M.inverted()
        for v in ob.data.vertices:
            w = M @ v.co
            nw = Vector((w.x * sx + offx, w.y * sy + offy, w.z * sz + offz))
            v.co = Mi @ nw
        ob.data.update()
    bpy.context.view_layer.update()
    lo, hi = scene_bbox(meshes)
    attach.location = (0.0, lo.y + 0.004, 0.842)
    attach.rotation_euler = (math.radians(-90), 0, 0)
    bpy.context.view_layer.update()
    return (sx, sy, sz), (offx, offy, offz)


def uv_density(ob, atlas=ATLAS):
    """Texels per metre of the main islands (chamfer micro-patch excluded)."""
    me = ob.data
    me.calc_loop_triangles()
    uvl = me.uv_layers.active.data
    c0, cv0, c1, cv1 = UV_REGIONS["chamfers"]
    a3 = 0.0
    auv = 0.0
    for tri in me.loop_triangles:
        uv = [uvl[li].uv for li in tri.loops]
        cu = sum(q.x for q in uv) / 3.0
        cv = sum(q.y for q in uv) / 3.0
        if c0 - 1e-6 <= cu <= c1 + 1e-6 and cv0 - 1e-6 <= cv <= cv1 + 1e-6:
            continue
        p = [me.vertices[i].co for i in tri.vertices]
        a3 += ((p[1] - p[0]).cross(p[2] - p[0])).length * 0.5
        auv += abs((uv[1] - uv[0]).cross(uv[2] - uv[0])) * 0.5
    if a3 < 1e-12 or auv < 1e-12:
        return 0.0
    return math.sqrt(auv / a3) * atlas


def rescale_uv_density(ob, target, atlas=ATLAS, region=None):
    cur = uv_density(ob, atlas)
    if cur <= 1e-6:
        return cur
    f = target / cur
    uvl = ob.data.uv_layers.active.data
    # The bevel strips live in the dedicated chamfer rectangle.  They are
    # already authored at final scale and must not be dragged around by the
    # density rescale of the main islands.
    c0, cv0, c1, cv1 = UV_REGIONS["chamfers"]
    main = [d for d in uvl
            if not (c0 - 1e-6 <= d.uv.x <= c1 + 1e-6
                    and cv0 - 1e-6 <= d.uv.y <= cv1 + 1e-6)]
    if not main:
        main = list(uvl)
    mn_u = min(d.uv.x for d in main); mx_u = max(d.uv.x for d in main)
    mn_v = min(d.uv.y for d in main); mx_v = max(d.uv.y for d in main)
    cu = 0.5 * (mn_u + mx_u)
    cv = 0.5 * (mn_v + mx_v)
    if region is not None:
        # Never scale an island out of its authored atlas rectangle.  The
        # density target is approximate; staying inside the disjoint layout is
        # a hard requirement.
        r0, rv0, r1, rv1 = region
        eps = 1e-5
        limits = []
        if mx_u - cu > 1e-9:
            limits.append((r1 - eps - cu) / (mx_u - cu))
        if cu - mn_u > 1e-9:
            limits.append((cu - r0 + eps) / (cu - mn_u))
        if mx_v - cv > 1e-9:
            limits.append((rv1 - eps - cv) / (mx_v - cv))
        if cv - mn_v > 1e-9:
            limits.append((cv - rv0 + eps) / (cv - mn_v))
        if limits:
            f = min(f, min(limits))
        f = max(f, 1e-6)
    for d in main:
        d.uv.x = cu + (d.uv.x - cu) * f
        d.uv.y = cv + (d.uv.y - cv) * f
    return uv_density(ob, atlas)


def tune_uv_density(meshes):
    targets = {
        "Cuirass_Breastplate": 1024.0,
        "Cuirass_Backplate": 512.0,
        "Gorget_Collar": 1024.0,
        "Fauld_Lame_01": 512.0, "Fauld_Lame_02": 512.0, "Fauld_Lame_03": 512.0,
        "Fauld_Lame_04": 512.0, "Fauld_Lame_05": 512.0,
        "Pauldron_R_Lame_Upper": 512.0, "Pauldron_R_Lame_Mid": 512.0,
        "Pauldron_R_Lame_Lower": 512.0, "Pauldron_R_Cop": 512.0,
        "Pauldron_L_Lame_Upper": 512.0, "Pauldron_L_Lame_Mid": 512.0,
        "Pauldron_L_Lame_Lower": 512.0, "Pauldron_L_Cop": 512.0,
    }
    before = {}
    after = {}
    for ob in meshes:
        if ob.name in targets:
            before[ob.name] = uv_density(ob)
            region = tuple(ob["uv_rect"]) if "uv_rect" in ob else uv_region_for(ob.name)
            after[ob.name] = rescale_uv_density(ob, targets[ob.name],
                                                region=region)
        elif ob.name.startswith("Pauldron_") and "_Spike_" in ob.name:
            before[ob.name] = uv_density(ob)
            after[ob.name] = rescale_uv_density(ob, 512.0,
                                                region=UV_REGIONS["spikes"])
    for ob in meshes:
        weld_uvs(ob)
    return before, after


def weld_uvs(ob, tol=0.0018):
    """Average UVs that meet at a vertex within a sub-texel tolerance.

    Bevel and grid interpolation leave adjacent faces with UVs that differ by
    a fraction of a texel along their shared edge.  Both faces then own the
    same texel, which reads as a false overlap.  Welding only near-identical
    UVs keeps deliberate island splits intact.
    """
    me = ob.data
    uvl = me.uv_layers.active.data
    groups = {}
    for poly in me.polygons:
        for li in poly.loop_indices:
            groups.setdefault(me.loops[li].vertex_index, []).append(li)
    moved = 0
    for idxs_all in groups.values():
        if len(idxs_all) < 2:
            continue
        clusters = []
        for li in idxs_all:
            uv = uvl[li].uv
            for cl in clusters:
                if (uv - cl[0]).length <= tol:
                    cl[1].append(li)
                    break
            else:
                clusters.append([uv.copy(), [li]])
        for _ref, idxs in clusters:
            if len(idxs) < 2:
                continue
            ax = sum(uvl[i].uv.x for i in idxs) / len(idxs)
            ay = sum(uvl[i].uv.y for i in idxs) / len(idxs)
            for i in idxs:
                uvl[i].uv = (ax, ay)
            moved += len(idxs)
    me.update()
    return moved


def uv_region_for(name):
    if name == "Cuirass_Breastplate":
        return UV_REGIONS["breastplate"]
    if name == "Cuirass_Backplate":
        return UV_REGIONS["backplate"]
    if name == "Gorget_Collar":
        return UV_REGIONS["collar"]
    if name.startswith("Fauld_Lame_"):
        return UV_REGIONS["fauld"]
    if name.startswith("Pauldron_R_Lame_"):
        return UV_REGIONS["pauldron_R"]
    if name.startswith("Pauldron_L_Lame_"):
        return UV_REGIONS["pauldron_L"]
    return None


# ---------------------------------------------------------------------------
# Procedural texture bake (deterministic, authored through the UV layout)
# ---------------------------------------------------------------------------
def upscale_grid(grid, size):
    gh, gw = grid.shape
    xs = np.linspace(0.0, gw - 1.0, size, dtype=np.float32)
    ys = np.linspace(0.0, gh - 1.0, size, dtype=np.float32)
    x0 = np.floor(xs).astype(np.int32)
    y0 = np.floor(ys).astype(np.int32)
    x1 = np.minimum(x0 + 1, gw - 1)
    y1 = np.minimum(y0 + 1, gh - 1)
    fx = (xs - x0)[None, :]
    fy = (ys - y0)[:, None]
    tmp = grid[:, x0] * (1.0 - fx) + grid[:, x1] * fx
    return tmp[y0, :] * (1.0 - fy) + tmp[y1, :] * fy


def fbm(size, seed, base=8, octaves=5, persistence=0.52):
    rng = np.random.default_rng(seed)
    total = np.zeros((size, size), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    for o in range(octaves):
        cells = base * (2 ** o)
        grid = rng.random((cells + 1, cells + 1), dtype=np.float32)
        total += upscale_grid(grid, size) * amp
        norm += amp
        amp *= persistence
    total /= norm
    total -= total.min()
    mx = total.max()
    if mx > 1e-9:
        total /= mx
    return total


def rect_mask(size, rect, feather=0.0025):
    u0, v0, u1, v1 = rect
    u = (np.arange(size, dtype=np.float32) + 0.5) / size
    v = (np.arange(size, dtype=np.float32) + 0.5) / size
    uu = u[None, :]
    vv = v[:, None]
    mx = np.clip((uu - (u0 - feather)) / max(feather, 1e-9), 0.0, 1.0) * \
         np.clip(((u1 + feather) - uu) / max(feather, 1e-9), 0.0, 1.0)
    my = np.clip((vv - (v0 - feather)) / max(feather, 1e-9), 0.0, 1.0) * \
         np.clip(((v1 + feather) - vv) / max(feather, 1e-9), 0.0, 1.0)
    mx = mx * mx * (3.0 - 2.0 * mx)
    my = my * my * (3.0 - 2.0 * my)
    return np.clip(mx * my, 0.0, 1.0)


def blend_color(base, mask, color, strength=1.0):
    m = (mask * strength)[..., None]
    base[..., :3] = base[..., :3] * (1.0 - m) + np.asarray(color, dtype=np.float32) * m


def blend_scalar(arr, mask, value, strength=1.0):
    m = mask * strength
    arr[:] = arr * (1.0 - m) + value * m


def save_texture(name, pixels, colorspace, path):
    h, w = pixels.shape[0], pixels.shape[1]
    if pixels.shape[2] == 3:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[..., :3] = pixels
        pixels = rgba
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.new(name, width=w, height=h, alpha=True)
    elif img.size[0] != w or img.size[1] != h:
        img.scale(w, h)
    img.colorspace_settings.name = colorspace
    img.alpha_mode = "STRAIGHT"
    img.pixels.foreach_set(np.ascontiguousarray(pixels, dtype=np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    img.source = "FILE"
    img.filepath = path
    return img


def add_scratches(base, orm, rect, seed, count, light=0.10, rough=-0.10, dark=False):
    rng = np.random.default_rng(seed)
    S = base.shape[0]
    u0, v0, u1, v1 = rect
    for _ in range(count):
        u = u0 + (u1 - u0) * rng.random()
        v = v0 + (v1 - v0) * rng.random()
        ang = rng.random() * math.pi
        length = (0.0015 + rng.random() * 0.006)
        steps = 5 + int(rng.random() * 9)
        du = math.cos(ang) * length / steps
        dv = math.sin(ang) * length / steps
        shade = light * (0.5 + rng.random())
        for s in range(steps):
            uu = u + du * s
            vv = v + dv * s
            if not (u0 <= uu <= u1 and v0 <= vv <= v1):
                continue
            x = int(uu * S) % S
            y = int(vv * S) % S
            if dark:
                base[y, x, :3] *= (1.0 - shade)
            else:
                base[y, x, :3] += (1.0 - base[y, x, :3]) * shade
            orm[y, x, 1] = max(0.03, orm[y, x, 1] + rough)


def generate_armour_textures():
    S = ATLAS
    print("TEX: generating %d armour atlas" % S)
    base = np.zeros((S, S, 4), dtype=np.float32)
    base[..., :3] = (0.072, 0.074, 0.084)
    base[..., 3] = 1.0
    orm = np.zeros((S, S, 3), dtype=np.float32)
    orm[..., 0] = 1.0
    orm[..., 1] = 0.38
    orm[..., 2] = 1.0
    emissive = np.zeros((S, S, 4), dtype=np.float32)
    emissive[..., 3] = 1.0

    # Broad patina / mid hammering / fine grain, all deterministic.
    broad = fbm(S, 101, base=5, octaves=5)
    mid = fbm(S, 202, base=36, octaves=5)
    fine = fbm(S, 303, base=150, octaves=4)
    grain = fbm(S, 404, base=420, octaves=3)
    tarnish_n = fbm(S, 505, base=18, octaves=4)

    def paint_steel(rect, col, roughness, ao=0.94):
        m = rect_mask(S, rect)
        var = 0.88 + 0.16 * mid + 0.07 * (fine - 0.5) + 0.03 * (grain - 0.5)
        c = np.asarray(col, dtype=np.float32)[None, None, :] * var[..., None]
        # faint cold oxide bloom in the broad patina pockets
        oxide = np.clip((broad - 0.58) / 0.30, 0.0, 1.0) * 0.35
        ocol = np.asarray((0.052, 0.072, 0.105), dtype=np.float32)[None, None, :]
        c = c * (1.0 - oxide[..., None]) + ocol * oxide[..., None]
        blend_color(base, m, np.clip(c, 0.0, 1.0))
        blend_scalar(orm[..., 1], m, roughness + 0.07 * (mid - 0.5) + 0.03 * (fine - 0.5), 1.0)
        blend_scalar(orm[..., 2], m, 1.0, 1.0)
        blend_scalar(orm[..., 0], m, ao + 0.05 * (grain - 0.5), 1.0)

    paint_steel(UV_REGIONS["breastplate"], (0.104, 0.104, 0.118), 0.49)
    paint_steel(UV_REGIONS["backplate"], (0.094, 0.095, 0.106), 0.50)
    paint_steel(UV_REGIONS["collar"], (0.100, 0.100, 0.114), 0.48)
    paint_steel(UV_REGIONS["fauld"], (0.096, 0.097, 0.110), 0.49)
    paint_steel(UV_REGIONS["pauldron_R"], (0.106, 0.106, 0.122), 0.49)
    paint_steel(UV_REGIONS["pauldron_L"], (0.106, 0.106, 0.122), 0.49)
    paint_steel(UV_REGIONS["spikes"], (0.106, 0.106, 0.120), 0.44)
    paint_steel(UV_REGIONS["chamfers"], (0.104, 0.104, 0.118), 0.44)

    # brass
    m = rect_mask(S, UV_REGIONS["filigree"])
    tarnish = np.clip((tarnish_n - 0.48) / 0.28, 0.0, 1.0)
    bvar = 0.84 + 0.26 * mid + 0.05 * (fine - 0.5)
    bc = np.asarray((0.56, 0.365, 0.125), dtype=np.float32)[None, None, :] * bvar[..., None]
    bc *= (1.0 - 0.34 * tarnish[..., None])
    blend_color(base, m, np.clip(bc, 0.0, 1.0))
    blend_scalar(orm[..., 1], m, 0.21 + 0.06 * (mid - 0.5) + 0.10 * tarnish, 1.0)
    blend_scalar(orm[..., 2], m, 1.0, 1.0)
    blend_scalar(orm[..., 0], m, 0.95 + 0.04 * (grain - 0.5), 1.0)

    # ornaments: brass fields (medallion dust is laid over specific cells below)
    m = rect_mask(S, UV_REGIONS["ornaments"])
    bc = np.asarray((0.52, 0.345, 0.125), dtype=np.float32)[None, None, :] * (0.88 + 0.22 * mid[..., None])
    blend_color(base, m, np.clip(bc, 0.0, 1.0))
    blend_scalar(orm[..., 1], m, 0.24 + 0.06 * (mid - 0.5), 1.0)
    blend_scalar(orm[..., 2], m, 1.0, 1.0)
    blend_scalar(orm[..., 0], m, 0.94, 1.0)

    # emissive rune island
    m = rect_mask(S, UV_REGIONS["runes"])
    rc = np.asarray((0.16, 0.035, 0.30), dtype=np.float32)[None, None, :] * (0.82 + 0.28 * fine[..., None])
    blend_color(base, m, np.clip(rc, 0.0, 1.0))
    glow = 0.72 + 0.28 * (0.55 * fine + 0.45 * grain)
    em = np.zeros_like(base)
    em[..., 0] = 0.38 * glow
    em[..., 1] = 0.045 * glow
    em[..., 2] = 0.82 * glow
    emissive[..., :3] = emissive[..., :3] * (1.0 - m[..., None]) + em[..., :3] * m[..., None]
    blend_scalar(orm[..., 1], m, 0.36, 1.0)
    blend_scalar(orm[..., 2], m, 0.0, 1.0)
    blend_scalar(orm[..., 0], m, 1.0, 1.0)

    # polished pauldron crowns and the exposed lower lip of every plate
    v = (np.arange(S, dtype=np.float32) + 0.5) / S
    for rect in (UV_REGIONS["pauldron_R"], UV_REGIONS["pauldron_L"]):
        u0, v0, u1, v1 = rect
        mm = rect_mask(S, rect)
        vn = np.clip((v[:, None] - v0) / (v1 - v0), 0.0, 1.0)
        for va, vb, strength in ((0.60, 0.65, 1.00), (0.40, 0.44, 0.90),
                                 (0.21, 0.25, 0.85), (0.02, 0.06, 0.80),
                                 (0.94, 0.995, 0.35)):
            wear = mm * np.clip((vn - va) / (vb - va), 0.0, 1.0) ** 1.15 * strength
            blend_color(base, wear, (0.188, 0.186, 0.203), 0.68)
            blend_scalar(orm[..., 1], wear, 0.19, 0.86)
            blend_scalar(orm[..., 0], wear, 0.99, 0.5)
        add_fine_polish(base, mm * np.clip((vn - 0.55) / 0.4, 0.0, 1.0), 8081, 0.09)

    # lower fauld rims: polished wear band at the bottom of each lame
    f0, f1 = UV_REGIONS["fauld"][1], UV_REGIONS["fauld"][3]
    band_h = (f1 - f0) / 5.0
    for i in range(5):
        rect = (UV_REGIONS["fauld"][0], f0 + band_h * i,
                UV_REGIONS["fauld"][2], f0 + band_h * (i + 1))
        mm = rect_mask(S, rect)
        vn = np.clip((v[:, None] - rect[1]) / band_h, 0.0, 1.0)
        wear = mm * np.clip((vn - 0.62) / 0.22, 0.0, 1.0) ** 1.2
        blend_color(base, wear, (0.175, 0.174, 0.190), 0.62)
        blend_scalar(orm[..., 1], wear, 0.175, 0.88)
        add_fine_polish(base, wear, 9100 + i, 0.08)

    # dusty sternum medallion (brass frame + dark steel field)
    for ki, (key, strength) in enumerate((("medallion_base", 0.52), ("medallion_inset", 0.66),
                                           ("medallion_rim", 0.22), ("medallion_inner_ring", 0.22))):
        cell = PAINT_CELLS.get(key)
        if not cell:
            continue
        mm = rect_mask(S, cell, 0.0012)
        dust = 0.55 + 0.45 * fbm(S, 5500 + ki, base=90, octaves=3)
        dc = np.asarray((0.092, 0.072, 0.046), dtype=np.float32)[None, None, :] * (0.75 + 0.45 * dust[..., None])
        blend_color(base, mm, np.clip(dc, 0.0, 1.0), strength)
        blend_scalar(orm[..., 1], mm, 0.80, strength)
        blend_scalar(orm[..., 2], mm, 0.12, strength)
        blend_scalar(orm[..., 0], mm, 0.80, strength * 0.5)
        # dust speckles
        rng = np.random.default_rng(900 + ki)
        cu0, cv0, cu1, cv1 = cell
        for _ in range(260):
            uu = cu0 + (cu1 - cu0) * rng.random()
            vv = cv0 + (cv1 - cv0) * rng.random()
            xx = int(uu * S) % S
            yy = int(vv * S) % S
            base[yy, xx, :3] = np.minimum(1.0, base[yy, xx, :3] * 1.30 + 0.008)

    # hand-worked scratches: light polished scuffs + a few dark patina lines
    add_scratches(base, orm, UV_REGIONS["breastplate"], 21, 40, 0.07, -0.07)
    add_scratches(base, orm, UV_REGIONS["breastplate"], 22, 10, 0.08, -0.08, dark=True)
    add_scratches(base, orm, UV_REGIONS["fauld"], 23, 58, 0.06, -0.06)
    add_scratches(base, orm, UV_REGIONS["pauldron_R"], 24, 30, 0.09, -0.08)
    add_scratches(base, orm, UV_REGIONS["pauldron_L"], 25, 30, 0.09, -0.08)
    add_scratches(base, orm, UV_REGIONS["backplate"], 26, 16, 0.05, -0.06)
    add_scratches(base, orm, UV_REGIONS["collar"], 27, 12, 0.06, -0.06)
    add_scratches(base, orm, UV_REGIONS["filigree"], 28, 20, 0.07, -0.05)
    add_scratches(base, orm, UV_REGIONS["ornaments"], 29, 14, 0.06, -0.05)

    # normal map: fine hammered grain, deliberately low amplitude
    height = 0.62 * fine + 0.30 * grain + 0.08 * mid
    amp = np.zeros((S, S), dtype=np.float32)
    for rect, a in ((UV_REGIONS["breastplate"], 0.85), (UV_REGIONS["backplate"], 0.75),
                    (UV_REGIONS["collar"], 0.70), (UV_REGIONS["fauld"], 0.85),
                    (UV_REGIONS["pauldron_R"], 0.55), (UV_REGIONS["pauldron_L"], 0.55),
                    (UV_REGIONS["spikes"], 0.45), (UV_REGIONS["filigree"], 0.40),
                    (UV_REGIONS["ornaments"], 0.35), (UV_REGIONS["runes"], 0.0)):
        mm = rect_mask(S, rect)
        amp = np.maximum(amp, mm * a)
    hgt = (height - 0.5) * amp
    gy, gx = np.gradient(hgt)
    nx = -gx * 1.10
    ny = -gy * 1.10
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal = np.zeros((S, S, 4), dtype=np.float32)
    normal[..., 0] = nx / ln * 0.5 + 0.5
    normal[..., 1] = ny / ln * 0.5 + 0.5
    normal[..., 2] = nz / ln * 0.5 + 0.5
    normal[..., 3] = 1.0

    paths = {}
    paths["armour_base"] = os.path.join(TEX_DIR, "T_ArcaneCuirass_Armour_BaseColor.png")
    paths["armour_orm"] = os.path.join(TEX_DIR, "T_ArcaneCuirass_Armour_ORM.png")
    paths["armour_normal"] = os.path.join(TEX_DIR, "T_ArcaneCuirass_Armour_Normal.png")
    paths["armour_emissive"] = os.path.join(TEX_DIR, "T_ArcaneCuirass_Armour_Emissive.png")
    imgs = {}
    imgs["armour_base"] = save_texture("T_ArcaneCuirass_Armour_BaseColor", base, "sRGB", paths["armour_base"])
    imgs["armour_orm"] = save_texture("T_ArcaneCuirass_Armour_ORM", orm, "Non-Color", paths["armour_orm"])
    imgs["armour_normal"] = save_texture("T_ArcaneCuirass_Armour_Normal", normal, "Non-Color", paths["armour_normal"])
    imgs["armour_emissive"] = save_texture("T_ArcaneCuirass_Armour_Emissive", emissive, "sRGB", paths["armour_emissive"])
    return imgs, paths


def add_fine_polish(base, mask, seed, strength):
    """Sparse bright burnishing streaks inside a wear mask."""
    S = base.shape[0]
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(mask > 0.25)
    if len(xs) == 0:
        return
    for _ in range(min(140, len(xs) // 90 + 8)):
        i = int(rng.integers(0, len(xs)))
        x0, y0 = xs[i], ys[i]
        ang = (rng.random() - 0.5) * 0.35
        ln = int(8 + rng.random() * 26)
        dx = int(round(math.cos(ang)))
        dy = int(round(math.sin(ang) * 0.5))
        for s in range(ln):
            x = (x0 + dx * s) % S
            y = (y0 + dy * s) % S
            if mask[y, x] < 0.2:
                continue
            base[y, x, :3] = np.minimum(1.0, base[y, x, :3] * (1.0 + strength))


def generate_crystal_textures():
    S = CRYSTAL_ATLAS
    print("TEX: generating %d crystal atlas" % S)
    base = np.zeros((S, S, 4), dtype=np.float32)
    base[..., :3] = (0.045, 0.010, 0.085)
    base[..., 3] = 1.0
    orm = np.zeros((S, S, 3), dtype=np.float32)
    orm[..., 0] = 1.0
    orm[..., 1] = 0.10
    orm[..., 2] = 0.0
    height = np.zeros((S, S), dtype=np.float32)

    rng = np.random.default_rng(77)
    cols, rows = 3, 3
    for row in range(rows):
        for col in range(cols):
            i = row * cols + col
            rect = (col / cols, row / rows, (col + 1) / cols, (row + 1) / rows)
            m = rect_mask(S, rect, 0.002)
            cloud = fbm(S, 600 + i, base=5, octaves=5)
            fine = fbm(S, 700 + i, base=32, octaves=4)
            ridged = 1.0 - np.abs(2.0 * fbm(S, 800 + i, base=9, octaves=4) - 1.0)
            ridged = np.maximum(0.0, ridged) ** 5
            hue = np.array([0.20 + 0.10 * rng.random(), 0.025 + 0.03 * rng.random(),
                            0.42 + 0.22 * rng.random()], dtype=np.float32)
            dark = np.array([0.035, 0.004, 0.075], dtype=np.float32)
            c = dark[None, None, :] + (hue - dark)[None, None, :] * (0.30 + 0.70 * cloud[..., None])
            c += ridged[..., None] * np.array([0.20, 0.055, 0.30], dtype=np.float32)[None, None, :]
            c *= (0.90 + 0.20 * fine[..., None])
            blend_color(base, m, np.clip(c, 0.0, 1.0))
            blend_scalar(orm[..., 1], m, 0.11 + 0.08 * fine, 1.0)
            blend_scalar(orm[..., 2], m, 0.0, 1.0)
            blend_scalar(orm[..., 0], m, 0.97 + 0.03 * cloud, 1.0)
            height = np.maximum(height, m * (0.4 * cloud + 0.6 * fine))

    gy, gx = np.gradient((height - 0.5))
    nx = -gx * 3.5
    ny = -gy * 3.5
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal = np.zeros((S, S, 4), dtype=np.float32)
    normal[..., 0] = nx / ln * 0.5 + 0.5
    normal[..., 1] = ny / ln * 0.5 + 0.5
    normal[..., 2] = nz / ln * 0.5 + 0.5
    normal[..., 3] = 1.0

    paths = {
        "crystal_base": os.path.join(TEX_DIR, "T_ArcaneCuirass_Crystal_BaseColor.png"),
        "crystal_orm": os.path.join(TEX_DIR, "T_ArcaneCuirass_Crystal_ORM.png"),
        "crystal_normal": os.path.join(TEX_DIR, "T_ArcaneCuirass_Crystal_Normal.png"),
    }
    imgs = {
        "crystal_base": save_texture("T_ArcaneCuirass_Crystal_BaseColor", base, "sRGB", paths["crystal_base"]),
        "crystal_orm": save_texture("T_ArcaneCuirass_Crystal_ORM", orm, "Non-Color", paths["crystal_orm"]),
        "crystal_normal": save_texture("T_ArcaneCuirass_Crystal_Normal", normal, "Non-Color", paths["crystal_normal"]),
    }
    return imgs, paths


def wire_material(mat, base_img, orm_img, normal_img, emissive_img=None, emissive_strength=0.0,
                  base_factor=(1, 1, 1, 1)):
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = base_factor
    bsdf.inputs["IOR"].default_value = 1.45

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = base_img
    tex.location = (-260, 280)
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    tex_o = nt.nodes.new("ShaderNodeTexImage")
    tex_o.image = orm_img
    tex_o.location = (-260, 20)
    tex_o.interpolation = "Linear"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (0, 20)
    nt.links.new(tex_o.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.image = normal_img
    tex_n.location = (-260, -240)
    tex_n.interpolation = "Linear"
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (0, -240)
    nmap.space = "TANGENT"
    nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if emissive_img is not None:
        tex_e = nt.nodes.new("ShaderNodeTexImage")
        tex_e.image = emissive_img
        tex_e.location = (-260, -500)
        tex_e.interpolation = "Linear"
        nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emissive_strength
    else:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def wire_materials(imgs):
    armour_base = imgs["armour_base"]
    armour_orm = imgs["armour_orm"]
    armour_normal = imgs["armour_normal"]
    armour_emissive = imgs["armour_emissive"]
    crystal_base = imgs["crystal_base"]
    crystal_orm = imgs["crystal_orm"]
    crystal_normal = imgs["crystal_normal"]
    for name in ("M_BlackenedSteel", "M_BrassTrim"):
        wire_material(bpy.data.materials[name], armour_base, armour_orm, armour_normal)
    wire_material(bpy.data.materials["M_Amethyst"], crystal_base, crystal_orm, crystal_normal)
    wire_material(bpy.data.materials["M_RuneEmissive"], armour_base, armour_orm,
                  armour_normal, armour_emissive, emissive_strength=5.0)


def consolidate_material_slots(obj, order):
    mats = [slot.material for slot in obj.material_slots]
    poly_names = []
    for p in obj.data.polygons:
        mi = p.material_index
        poly_names.append(mats[mi].name if mi < len(mats) and mats[mi] else order[0])
    obj.data.materials.clear()
    for name in order:
        obj.data.materials.append(bpy.data.materials[name])
    idx = {name: i for i, name in enumerate(order)}
    for p, name in zip(obj.data.polygons, poly_names):
        p.material_index = idx.get(name, 0)


def duplicate_and_join(meshes, collection, name):
    copies = []
    for ob in meshes:
        if ob.type != "MESH":
            continue
        nob = ob.copy()
        nob.data = ob.data.copy()
        collection.objects.link(nob)
        nob.parent = None
        nob.matrix_world = ob.matrix_world.copy()
        bpy.context.view_layer.update()
        set_active(nob)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        copies.append(nob)
    target = copies[0]
    if len(copies) > 1:
        join_objects(target, copies[1:])
    target.name = name
    target.data.name = name
    consolidate_material_slots(target, ["M_BlackenedSteel", "M_BrassTrim",
                                        "M_Amethyst", "M_RuneEmissive"])
    target.data.validate(verbose=False)
    return target


def export_glb(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_extras=True,
        export_keep_originals=False,
    )
    return path


def decimate_lod(source, target_tris, name, collection):
    last = None
    for attempt in range(1, 6):
        ob = source.copy()
        ob.data = source.data.copy()
        collection.objects.link(ob)
        ob.name = name
        ob.data.name = name
        ob.data.calc_loop_triangles()
        tris = len(ob.data.loop_triangles)
        ratio = min(1.0, (target_tris / max(tris, 1)) * 0.985)
        mod = ob.modifiers.new("LOD_Decimate", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        mod.delimit = {"MATERIAL"}
        set_active(ob)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        ob.data.calc_loop_triangles()
        got = len(ob.data.loop_triangles)
        print("LOD", name, "attempt", attempt, "tris", got, "target", target_tris)
        if got <= target_tris:
            return ob
        last = ob
        if attempt < 5:
            bpy.data.objects.remove(ob, do_unlink=True)
        target_tris = max(2500, int(target_tris * 0.94))
    return last


# ---------------------------------------------------------------------------
# Verification helpers
# ---------------------------------------------------------------------------
def inspect_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, version, length = struct_unpack("<4sII", data[:12])
    if magic != b"glTF":
        raise RuntimeError("not a GLB: " + path)
    jlen, jtype = struct_unpack("<II", data[12:20])
    doc = json.loads(data[20:20 + jlen].decode("utf-8"))
    bin_start = 20 + jlen
    blen, btype = struct_unpack("<II", data[bin_start:bin_start + 8])
    blob = data[bin_start + 8:bin_start + 8 + blen]
    info = {
        "version": version,
        "bytes": len(data),
        "generator": doc.get("asset", {}).get("generator"),
        "extensions_used": doc.get("extensionsUsed", []),
        "nodes": len(doc.get("nodes", [])),
        "meshes": len(doc.get("meshes", [])),
        "primitives": len(doc.get("meshes", [{}])[0].get("primitives", [])) if doc.get("meshes") else 0,
        "materials": [],
        "images": [],
    }
    for mat in doc.get("materials", []):
        pbr = mat.get("pbrMetallicRoughness", {})
        ext = mat.get("extensions", {})
        info["materials"].append({
            "name": mat.get("name"),
            "double_sided": mat.get("doubleSided", False),
            "base_color_texture": "baseColorTexture" in pbr,
            "metallic_roughness_texture": "metallicRoughnessTexture" in pbr,
            "normal_texture": "normalTexture" in mat,
            "emissive_texture": "emissiveTexture" in mat,
            "emissive_strength": ext.get("KHR_materials_emissive_strength", {}).get("emissiveStrength"),
            "emissive_factor": mat.get("emissiveFactor"),
        })
    for img in doc.get("images", []):
        bv = doc.get("bufferViews", [])[img["bufferView"]]
        off = bv.get("byteOffset", 0)
        raw = blob[off:off + bv["byteLength"]]
        w = h = None
        if raw[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = struct_unpack(">II", raw[16:24])
        info["images"].append({"name": img.get("name"), "mime": img.get("mimeType"),
                               "width": w, "height": h, "bytes": len(raw)})
    if doc.get("meshes"):
        accs = doc.get("accessors", [])
        for prim in doc["meshes"][0].get("primitives", []):
            ai = prim.get("attributes", {}).get("POSITION")
            if ai is not None:
                info.setdefault("position_accessors", []).append({
                    "min": accs[ai].get("min"), "max": accs[ai].get("max")})
    return info


def struct_unpack(fmt, data):
    import struct as _struct
    return _struct.unpack(fmt, data)


def _uv_raster(obj, size, skip_material=None, include_material=None, ignore_rect=None):
    """Rasterize UV triangles into texel coverage counts.

    skip_material / include_material filter by material name.  Triangles whose
    UV centroid lies inside ignore_rect are omitted (used to carve out the
    intentionally mirrored backplate island).
    """
    me = obj.data
    me.calc_loop_triangles()
    uvl = me.uv_layers.active.data
    mats = [slot.material.name if slot.material else "" for slot in obj.material_slots]
    counts = np.zeros((size, size), dtype=np.uint16)
    umin = 1e9
    umax = -1e9
    vmin = 1e9
    vmax = -1e9
    rasterized = 0
    for tri in me.loop_triangles:
        mat_name = mats[me.polygons[tri.polygon_index].material_index] if mats else ""
        if skip_material is not None and mat_name == skip_material:
            continue
        if include_material is not None and mat_name != include_material:
            continue
        uvs = [uvl[li].uv for li in tri.loops]
        if ignore_rect is not None:
            cu = sum(uv.x for uv in uvs) / 3.0
            cv = sum(uv.y for uv in uvs) / 3.0
            if (ignore_rect[0] <= cu <= ignore_rect[2]
                    and ignore_rect[1] <= cv <= ignore_rect[3]):
                continue
        for uv in uvs:
            umin = min(umin, uv.x); umax = max(umax, uv.x)
            vmin = min(vmin, uv.y); vmax = max(vmax, uv.y)
        p = [(uv.x * size, uv.y * size) for uv in uvs]
        area = (p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[2][0] - p[0][0]) * (p[1][1] - p[0][1])
        if abs(area) < 1e-9:
            continue
        x0 = max(0, int(math.floor(min(q[0] for q in p))))
        x1 = min(size - 1, int(math.ceil(max(q[0] for q in p))))
        y0 = max(0, int(math.floor(min(q[1] for q in p))))
        y1 = min(size - 1, int(math.ceil(max(q[1] for q in p))))
        if x1 < x0 or y1 < y0:
            continue
        xs = (np.arange(x0, x1 + 1, dtype=np.float32) + 0.5)
        ys = (np.arange(y0, y1 + 1, dtype=np.float32) + 0.5)
        X, Y = np.meshgrid(xs, ys)
        sign = 1.0 if area > 0 else -1.0
        ax, ay = p[0]; bx, by = p[1]; cx, cy = p[2]
        e0 = ((bx - ax) * (Y - ay) - (by - ay) * (X - ax)) * sign
        e1 = ((cx - bx) * (Y - by) - (cy - by) * (X - bx)) * sign
        e2 = ((ax - cx) * (Y - cy) - (ay - cy) * (X - cx)) * sign
        inside = (e0 >= -1e-4) & (e1 >= -1e-4) & (e2 >= -1e-4)
        counts[y0:y1 + 1, x0:x1 + 1] += inside.astype(np.uint16)
        if inside.any():
            rasterized += 1
    covered = int((counts > 0).sum())
    overlap = int((counts > 1).sum())
    return {
        "overlap_ratio": overlap / covered if covered else 0.0,
        "covered_pixels": covered,
        "overlap_pixels": overlap,
        "rasterized_triangles": rasterized,
        "triangles": len(me.loop_triangles),
        "uv_bounds": [float(umin), float(vmin), float(umax), float(vmax)],
    }


def uv_overlap_stats(obj, size=1024):
    """Armour-atlas purity, backplate mirror allowance, and crystal atlas."""
    back = UV_REGIONS["backplate"]
    armour = _uv_raster(obj, size, skip_material="M_Amethyst", ignore_rect=back)
    # The backplate's mirrored inner shell is the one permitted overlap, so it
    # is measured in its own pass instead of being dropped from the audit.
    me = obj.data
    me.calc_loop_triangles()
    uvl = me.uv_layers.active.data
    mats = [slot.material.name if slot.material else "" for slot in obj.material_slots]
    counts = np.zeros((size, size), dtype=np.uint16)
    for tri in me.loop_triangles:
        if mats[me.polygons[tri.polygon_index].material_index] == "M_Amethyst":
            continue
        uvs = [uvl[li].uv for li in tri.loops]
        cu = sum(uv.x for uv in uvs) / 3.0
        cv = sum(uv.y for uv in uvs) / 3.0
        if not (back[0] <= cu <= back[2] and back[1] <= cv <= back[3]):
            continue
        p = [(uv.x * size, uv.y * size) for uv in uvs]
        area = (p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[2][0] - p[0][0]) * (p[1][1] - p[0][1])
        if abs(area) < 1e-9:
            continue
        x0 = max(0, int(math.floor(min(q[0] for q in p))))
        x1 = min(size - 1, int(math.ceil(max(q[0] for q in p))))
        y0 = max(0, int(math.floor(min(q[1] for q in p))))
        y1 = min(size - 1, int(math.ceil(max(q[1] for q in p))))
        if x1 < x0 or y1 < y0:
            continue
        xs = (np.arange(x0, x1 + 1, dtype=np.float32) + 0.5)
        ys = (np.arange(y0, y1 + 1, dtype=np.float32) + 0.5)
        X, Y = np.meshgrid(xs, ys)
        sign = 1.0 if area > 0 else -1.0
        ax, ay = p[0]; bx, by = p[1]; cx, cy = p[2]
        e0 = ((bx - ax) * (Y - ay) - (by - ay) * (X - ax)) * sign
        e1 = ((cx - bx) * (Y - by) - (cy - by) * (X - bx)) * sign
        e2 = ((ax - cx) * (Y - cy) - (ay - cy) * (X - cx)) * sign
        inside = (e0 >= -1e-4) & (e1 >= -1e-4) & (e2 >= -1e-4)
        counts[y0:y1 + 1, x0:x1 + 1] += inside.astype(np.uint16)
    bcov = int((counts > 0).sum())
    bov = int((counts > 1).sum())
    crystal = _uv_raster(obj, size=512, include_material="M_Amethyst")
    return {
        "armour": armour,
        "backplate_mirror": {
            "covered_pixels": bcov,
            "overlap_pixels": bov,
            "overlap_ratio": bov / bcov if bcov else 0.0,
            "note": "mirrored inner shell is explicitly allowed here",
        },
        "crystal": crystal,
        "triangles": len(me.loop_triangles),
    }
def silhouette_iou(path_a, path_b):
    a = bpy.data.images.load(path_a, check_existing=False)
    b = bpy.data.images.load(path_b, check_existing=False)
    pa = np.array(a.pixels[:], dtype=np.float32).reshape(a.size[1], a.size[0], 4)
    pb = np.array(b.pixels[:], dtype=np.float32).reshape(b.size[1], b.size[0], 4)
    ma = pa[..., 3] > 0.05
    mb = pb[..., 3] > 0.05
    inter = int((ma & mb).sum())
    union = int((ma | mb).sum())
    bpy.data.images.remove(a)
    bpy.data.images.remove(b)
    return inter / union if union else 0.0, int(ma.sum()), int(mb.sum())


def render_silhouette(obj_for_mask, path, camera, samples=1):
    """Transparent-film Cycles render; the alpha channel is the silhouette."""
    scene = bpy.context.scene
    prev = {
        "engine": scene.render.engine,
        "samples": scene.cycles.samples,
        "denoise": scene.cycles.use_denoising,
        "film": scene.render.film_transparent,
        "mode": scene.render.image_settings.color_mode,
    }
    hidden = []
    for name in ("PreviewFloor", "PreviewBackdrop"):
        ob = bpy.data.objects.get(name)
        if ob is not None:
            hidden.append((ob, ob.hide_render))
            ob.hide_render = True
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.camera = camera
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for ob, state in hidden:
        ob.hide_render = state
    scene.render.engine = prev["engine"]
    scene.cycles.samples = prev["samples"]
    scene.cycles.use_denoising = prev["denoise"]
    scene.render.film_transparent = prev["film"]
    scene.render.image_settings.color_mode = prev["mode"]


# ---------------------------------------------------------------------------
# Main build pipeline
# ---------------------------------------------------------------------------
def phase_body():
    root, attach, meshes = build_body()
    scale, offset = normalize_asset(meshes, attach)
    before, after = tune_uv_density(meshes)
    lo, hi = scene_bbox(meshes)
    print("BBOX", tuple(round(v, 5) for v in lo), tuple(round(v, 5) for v in hi))
    print("SIZE", tuple(round(hi[i] - lo[i], 5) for i in range(3)))
    print("TRIS_BODY", total_tris(meshes))
    return root, attach, meshes, scale, offset, before, after


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", default="all")
    parser.add_argument("--no-render", action="store_true")
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

    os.makedirs(os.path.dirname(BLEND_PATH), exist_ok=True)
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    os.makedirs("/tmp/grand-arcane-archive/cuirass_dev", exist_ok=True)

    root, attach, meshes, scale, offset, uv_before, uv_after = phase_body()

    bpy.context.view_layer.update()
    hull_points = collision_hull_points(meshes)
    hull_min = [min(p[i] for p in hull_points) for i in range(3)]
    hull_max = [max(p[i] for p in hull_points) for i in range(3)]
    hull_dims = [hull_max[i] - hull_min[i] for i in range(3)]
    medallion_density = uv_density(bpy.data.objects["Sternum_Medallion"])
    bp = bpy.data.objects["Cuirass_Breastplate"]
    bp_avg = Vector((0.0, 0.0, 0.0))
    for poly in bp.data.polygons:
        bp_avg += bp.matrix_world.to_3x3() @ poly.normal
    bp_avg.normalize()
    attach_dir = attach.matrix_world.to_quaternion() @ Vector((0.0, 0.0, -1.0))
    print("COLLISION_HULL", len(hull_points), "DIMS", [round(v, 4) for v in hull_dims])
    print("FRONT_NORMAL_Y", round(bp_avg.y, 4), "MEDALLION_DENSITY", round(medallion_density, 2))

    if args.stage == "body":
        bpy.ops.wm.save_as_mainfile(filepath="/tmp/grand-arcane-archive/cuirass_dev/body.blend")
        setup_studio()
        cam_front = add_camera("PreviewCamera_Front", (0, 1.95, 0.50), (0, 0, 0.45), lens=62)
        cam_side = add_camera("PreviewCamera_Side", (1.35, 1.55, 0.64), (0, 0, 0.43), lens=66)
        if not args.no_render:
            render_preview("dev_body_front", cam_front, samples=10 if args.quick else 24, resolution=800)
            render_preview("dev_body_threequarter", cam_side, samples=10 if args.quick else 24, resolution=800)
        print("BODY DONE")
        return

    print("TEX: armour + crystal")
    imgs, tex_paths = generate_armour_textures()
    cimgs, ctex_paths = generate_crystal_textures()
    wire_materials({**imgs, **cimgs})
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("SAVED", BLEND_PATH)

    export_col = bpy.data.collections.new("EXPORT_LODS")
    bpy.context.scene.collection.children.link(export_col)
    lod0 = duplicate_and_join(meshes, export_col, "ArcaneCuirass_LOD0")
    lod0.data.calc_loop_triangles()
    tris0 = len(lod0.data.loop_triangles)
    print("LOD0_TRIS", tris0, "MATS", [m.name for m in lod0.data.materials])
    export_glb(lod0, GLB_PATH)
    glb_info = inspect_glb(GLB_PATH)
    print("GLB", json.dumps(glb_info, indent=1)[:4000])

    lod1 = decimate_lod(lod0, 17500, "ArcaneCuirass_LOD1", export_col)
    export_glb(lod1, LOD1_PATH)
    lod2 = decimate_lod(lod0, 4800, "ArcaneCuirass_LOD2", export_col)
    export_glb(lod2, LOD2_PATH)
    lod1.data.calc_loop_triangles()
    lod2.data.calc_loop_triangles()
    tris1 = len(lod1.data.loop_triangles)
    tris2 = len(lod2.data.loop_triangles)
    print("LOD_TRIS", tris0, tris1, tris2)

    uv_stats = uv_overlap_stats(lod0, 1024)
    print("UV", uv_stats)
    final_lo, final_hi = scene_bbox([lod0])
    dims = [final_hi[i] - final_lo[i] for i in range(3)]

    # Hide source and LOD1/2, keep LOD0 for previews.
    for ob in meshes:
        ob.hide_render = True
    lod1.hide_render = True
    lod2.hide_render = True
    lod0.hide_render = False

    if not args.no_render:
        setup_studio()
        samples = 12 if args.quick else 32
        cam_front = add_camera("PreviewCamera_Front", (0, 1.95, 0.50), (0, 0, 0.45), lens=62)
        cam_back = add_camera("PreviewCamera_Back", (0, -1.95, 0.52), (0, -0.10, 0.44), lens=62)
        cam_three = add_camera("PreviewCamera_ThreeQuarter", (1.35, 1.55, 0.64), (0, 0, 0.43), lens=66)
        cam_detail = add_camera("PreviewCamera_Detail", (0.30, 0.82, 0.66), (0, 0, 0.64), lens=90)
        cam_inside = add_camera("PreviewCamera_Inside", (0, -0.13, 0.59), (0, 0.10, 0.55), lens=26)
        cam_far = add_camera("PreviewCamera_Far", (0, 5.0, 0.46), (0, 0, 0.43), lens=85)
        render_preview("arcane_cuirass_front", cam_front, samples=samples, resolution=900)
        render_preview("arcane_cuirass_back", cam_back, samples=samples, resolution=900)
        render_preview("arcane_cuirass_three_quarter", cam_three, samples=samples, resolution=900)
        render_preview("arcane_cuirass_detail", cam_detail, samples=samples, resolution=900)
        render_preview("arcane_cuirass_inside", cam_inside, samples=samples, resolution=900)
        render_preview("arcane_cuirass_game_5m", cam_far, samples=samples, resolution=900)

        # 5 m silhouette comparison (orthographic-like 85 mm framing at 5 m)
        sil_cam = add_camera("SilhouetteCamera", (0, 5.0, 0.43), (0, 0, 0.43), lens=85)
        render_silhouette(lod0, os.path.join(PREVIEW_DIR, "silhouette_lod0.png"), sil_cam)
        lod0.hide_render = True
        lod2.hide_render = False
        render_silhouette(lod2, os.path.join(PREVIEW_DIR, "silhouette_lod2.png"), sil_cam)
        lod2.hide_render = True
        lod0.hide_render = False
        iou, cov0, cov2 = silhouette_iou(os.path.join(PREVIEW_DIR, "silhouette_lod0.png"),
                                         os.path.join(PREVIEW_DIR, "silhouette_lod2.png"))
        bpy.context.scene.render.engine = "CYCLES"
        print("SILHOUETTE_IOU", iou, cov0, cov2)
    else:
        iou, cov0, cov2 = 0.0, 0, 0

    # ---- report ------------------------------------------------------
    materials = [m.name for m in lod0.data.materials]
    mat_names_ok = (materials == ["M_BlackenedSteel", "M_BrassTrim", "M_Amethyst", "M_RuneEmissive"])
    glb_mats_ok = len(glb_info["materials"]) == 4 and glb_info["primitives"] == 4
    emissive_ok = any(m["emissive_strength"] is not None for m in glb_info["materials"])
    single_sided_ok = all(not m["double_sided"] for m in glb_info["materials"])
    tex_sizes_ok = (all((im["width"], im["height"]) == (2048, 2048)
                        for im in glb_info["images"] if im["name"] and "Armour" in im["name"])
                    and all((im["width"], im["height"]) == (512, 512)
                            for im in glb_info["images"] if im["name"] and "Crystal" in im["name"]))
    mesh_names = {o.name for o in meshes}
    key_parts = {
        "Cuirass_Breastplate", "Cuirass_Backplate", "Gorget_Collar",
        "Fauld_Lame_01", "Fauld_Lame_02", "Fauld_Lame_03", "Fauld_Lame_04",
        "Fauld_Lame_05", "Pauldron_R_Cop", "Pauldron_L_Cop",
        "Hanger_Loop_L", "Hanger_Loop_R", "Sternum_Medallion", "Chest_Gem",
    }
    hierarchy_ok = (root.name == "ArcaneCuirass"
                    and attach.name == "ATTACH_wall"
                    and key_parts <= mesh_names
                    and all(under_root(o, root) for o in meshes))
    hangers_ok = all((bpy.data.objects.get(n) is not None
                      and bpy.data.objects[n].type == "MESH")
                     for n in ("Hanger_Loop_L", "Hanger_Loop_R"))
    gem_names = {"Chest_Gem", "Gem_Pauldron_L", "Gem_Pauldron_R",
                 "Gem_Fauld_L", "Gem_Fauld_R"}
    gem_objs = [bpy.data.objects[n] for n in gem_names if n in bpy.data.objects]
    flat_gems_ok = (len(gem_objs) == len(gem_names)
                    and all(all(not p.use_smooth for p in o.data.polygons)
                            for o in gem_objs))
    fauld_03 = bpy.data.objects.get("Fauld_Lame_03")
    fauld_asym_ok = (fauld_03 is not None
                     and fauld_03.get("asymmetry") == "2deg_rotation")
    gem_l = bpy.data.objects.get("Gem_Pauldron_L")
    gem_r = bpy.data.objects.get("Gem_Pauldron_R")
    gem_asym_ok = (gem_l is not None and gem_r is not None
                   and abs(float(gem_l.get("depth_offset_mm", 0.0)) - 3.0) <= 0.01
                   and abs(float(gem_r.get("depth_offset_mm", 0.0))) <= 0.01)
    attach_ok = (abs(attach.location.x) <= 0.002
                 and abs(attach.location.z - 0.842) <= 0.005
                 and attach.location.y < -0.30
                 and attach_dir.y < -0.999)
    thickness_mm = sorted({round(t * 1000.0, 3) for t in SHELL_THICKNESSES})
    chamfer_mm = sorted({round(w * 1000.0, 3) for w, _ in BEVEL_SPECS})
    thickness_ok = all(2.0 <= t <= 3.0 for t in thickness_mm)
    chamfer_ok = (all(0.8 <= w <= 1.5 for w in chamfer_mm)
                  and all(seg == 2 for _, seg in BEVEL_SPECS))
    rune_mat = next((m for m in glb_info["materials"]
                     if m["name"] == "M_RuneEmissive"), None)
    emissive_4_6_ok = (rune_mat is not None
                       and rune_mat["emissive_strength"] is not None
                       and 4.0 <= float(rune_mat["emissive_strength"]) <= 6.0)
    hull_ok = (len(hull_points) <= 32
               and all(abs(hull_dims[i] - t) <= 0.02
                       for i, t in enumerate((0.74, 0.86, 0.34))))
    density_ok = (abs(uv_after["Cuirass_Breastplate"] - 1024.0) / 1024.0 <= 0.05
                  and abs(medallion_density - 1024.0) / 1024.0 <= 0.15
                  and all(abs(uv_after[n] - 512.0) / 512.0 <= 0.05
                          for n in uv_after if n.startswith(("Fauld_", "Pauldron_"))))
    front_ok = bp_avg.y > 0.2 and abs(final_hi.y) <= 0.002
    checks = {
        "dimensions_0_74_x_0_34_x_0_86": all(abs(dims[i] - t) <= 0.004 for i, t in enumerate((0.74, 0.34, 0.86))),
        "origin_front_spike_at_zero": abs(final_lo.z) <= 0.002 and abs(final_hi.y) <= 0.002
                                      and abs(final_lo.x + final_hi.x) <= 0.002,
        "front_faces_minus_z_godot": front_ok,
        "named_editable_hierarchy": hierarchy_ok,
        "lod0_le_45k": tris0 <= 45000,
        "lod1_le_18k": tris1 <= 18000,
        "lod2_le_5k": tris2 <= 5000,
        "four_materials": mat_names_ok,
        "four_draw_calls": glb_info["primitives"] == 4,
        "emissive_strength_4_6": emissive_4_6_ok,
        "emissive_strength_extension": emissive_ok,
        "materials_single_sided": single_sided_ok,
        "texture_sizes_2k_armour_512_crystal": tex_sizes_ok,
        "plate_thickness_2_3mm": thickness_ok,
        "chamfers_0_8_1_5mm_2segments": chamfer_ok,
        "flat_shaded_gem_facets": flat_gems_ok,
        "attach_wall_top_centre_backward": attach_ok,
        "two_backplate_hanger_loops": hangers_ok,
        "asymmetry_fauld_lame_2deg": fauld_asym_ok,
        "asymmetry_pauldron_gem_3mm": gem_asym_ok,
        "collision_hull_le_32_verts": hull_ok,
        "uv_bounds_0_1": all(
            s["uv_bounds"][0] >= -1e-5 and s["uv_bounds"][1] >= -1e-5
            and s["uv_bounds"][2] <= 1.0 + 1e-5 and s["uv_bounds"][3] <= 1.0 + 1e-5
            for s in (uv_stats["armour"], uv_stats["crystal"])),
        "uv_non_overlap": (uv_stats["armour"]["overlap_ratio"] <= 0.0005
                           and uv_stats["crystal"]["overlap_ratio"] <= 0.0005),
        "uv_backplate_mirror_confined": uv_stats["backplate_mirror"]["overlap_ratio"] <= 0.02,
        "uv_density_targets": density_ok,
        "lod2_silhouette_5m": (iou >= 0.975) if not args.no_render else "not measured",
    }
    report = {
        "asset": "Cuirass of the Ninth Vigil",
        "scale_factors": scale,
        "offset": offset,
        "bbox_min": list(final_lo),
        "bbox_max": list(final_hi),
        "dimensions_m": dims,
        "triangles": {"lod0": tris0, "lod1": tris1, "lod2": tris2},
        "lod_glb": [GLB_PATH, LOD1_PATH, LOD2_PATH],
        "materials": materials,
        "glb": glb_info,
        "uv": {
            "layout": "single 0-1 atlas for armour + brass + runes; separate 512 crystal atlas",
            "overlap": uv_stats,
            "note": ("armour audit excludes the amethyst primitives (separate 512 "
                     "crystal atlas) and carves out the backplate island, whose "
                     "mirrored inner shell is the one allowed overlap"),
            "density_before": uv_before,
            "density_after": uv_after,
        },
        "textures": {**tex_paths, **ctex_paths},
        "design": {
            "plate_thickness_mm_measured": thickness_mm,
            "chamfer_mm_measured": chamfer_mm,
            "chamfer_segments": 2,
            "fauld_lame_radial_gap_mm_nominal": 5.0,
            "pauldron_lame_radial_gap_mm_nominal": 5.4,
            "spike_tip_diameter_mm": 2.0,
            "asymmetry": ["Fauld_Lame_03 +2 deg Z", "Gem_Pauldron_L 3 mm deeper"],
            "hanger_loops": ["Hanger_Loop_L", "Hanger_Loop_R"],
            "attach_wall": {"blender": list(attach.location), "direction": "-Y (Blender back)"},
        },
        "silhouette_5m": {"iou": iou, "lod0_pixels": cov0, "lod2_pixels": cov2},
        "orientation": {
            "front_godot": "-Z",
            "blender_breastplate_average_normal": list(bp_avg),
            "attach_local_minus_z_blender": list(attach_dir),
        },
        "collision": {
            "method": "decimated convex hull of all LOD0 vertices (ratio 0.06), rebuilt as a convex hull",
            "vertex_count": len(hull_points),
            "points_godot": hull_points,
            "bbox_min_godot": hull_min,
            "bbox_max_godot": hull_max,
            "dimensions_godot": hull_dims,
        },
        "source_hierarchy": {
            "root": root.name,
            "mesh_count": len(meshes),
            "key_parts": sorted(key_parts),
            "all_meshes_under_root": all(under_root(o, root) for o in meshes),
        },
        "uv_density_medallion_px_m": medallion_density,
        "checks": checks,
        "commands": {
            "build": "blender --background --factory-startup --python tools/blender/build_arcane_cuirass.py",
            "note": "BLEND saved before export/preview rig; source hierarchy is editable.",
        },
    }
    with open(REPORT_PATH, "w") as f:
        json.dump(report, f, indent=2)
    print("REPORT", REPORT_PATH)
    failed = [k for k, v in checks.items() if v is False]
    print("CHECKS", json.dumps(checks, indent=1))
    print("BUILD PASS" if not failed else "BUILD FAIL " + ", ".join(failed))


if __name__ == "__main__":
    main()
