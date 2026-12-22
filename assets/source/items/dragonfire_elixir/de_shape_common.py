"""Geometry helpers for the Dragonfire Elixir shape study (Blender 5.x, bpy)."""

import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

TAU = math.tau


def vec2_lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def catmull_rom_chain(points, samples_per_segment=10, closed=False, alpha=0.5):
    """Centripetal Catmull-Rom chain through 2D or 3D tuples."""
    pts = [tuple(float(v) for v in p) for p in points]
    dim = len(pts[0])
    if closed:
        ext = [pts[-1]] + pts + [pts[0], pts[1]]
        segment_count = len(pts)
    else:
        first = tuple(2 * pts[0][d] - pts[1][d] for d in range(dim))
        last = tuple(2 * pts[-1][d] - pts[-2][d] for d in range(dim))
        ext = [first] + pts + [last]
        segment_count = len(pts) - 1

    out = []

    def knot(t, p0, p1):
        dist = math.sqrt(sum((p1[d] - p0[d]) ** 2 for d in range(dim)))
        return t + max(dist, 1e-9) ** alpha

    for seg in range(segment_count):
        p0, p1, p2, p3 = ext[seg], ext[seg + 1], ext[seg + 2], ext[seg + 3]
        t0 = 0.0
        t1 = knot(t0, p0, p1)
        t2 = knot(t1, p1, p2)
        t3 = knot(t2, p2, p3)
        for k in range(samples_per_segment):
            u = k / samples_per_segment
            t = t1 + (t2 - t1) * u
            a1 = tuple((t1 - t) / (t1 - t0) * p0[d] + (t - t0) / (t1 - t0) * p1[d] for d in range(dim))
            a2 = tuple((t2 - t) / (t2 - t1) * p1[d] + (t - t1) / (t2 - t1) * p2[d] for d in range(dim))
            a3 = tuple((t3 - t) / (t3 - t2) * p2[d] + (t - t2) / (t3 - t2) * p3[d] for d in range(dim))
            b1 = tuple((t2 - t) / (t2 - t0) * a1[d] + (t - t0) / (t2 - t0) * a2[d] for d in range(dim))
            b2 = tuple((t3 - t) / (t3 - t1) * a2[d] + (t - t1) / (t3 - t1) * a3[d] for d in range(dim))
            c = tuple((t2 - t) / (t2 - t1) * b1[d] + (t - t1) / (t2 - t1) * b2[d] for d in range(dim))
            out.append(c)
    if not closed:
        out.append(pts[-1])
    return out


def cubic_bezier(p0, c1, c2, p3, samples=16, include_end=False):
    pts = []
    steps = samples + 1 if include_end else samples
    for k in range(steps):
        t = k / samples
        s = 1.0 - t
        x = s * s * s * p0[0] + 3 * s * s * t * c1[0] + 3 * s * t * t * c2[0] + t * t * t * p3[0]
        z = s * s * s * p0[1] + 3 * s * s * t * c1[1] + 3 * s * t * t * c2[1] + t * t * t * p3[1]
        pts.append((x, z))
    return pts


def bezier_closed_outline(anchors):
    """anchors: list of (point, c1, c2, next_point) cubic Bezier segments."""
    pts = []
    for p0, c1, c2, p3 in anchors:
        pts.extend(cubic_bezier(p0, c1, c2, p3, samples=14, include_end=False))
    return pts


def link_object(name, mesh, collection, material=None, parent=None, smooth=True,
                sharp_angle_deg=None, recalc_normals=False):
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    if material is not None:
        mesh.materials.append(material)
    for poly in mesh.polygons:
        poly.use_smooth = smooth
    if recalc_normals:
        recalc_mesh_normals(mesh)
    if sharp_angle_deg is not None:
        mark_sharp_edges(mesh, sharp_angle_deg)
    mesh.update()
    return obj


def recalc_mesh_normals(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def mark_sharp_edges(mesh, angle_deg):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    threshold = math.radians(angle_deg)
    for edge in bm.edges:
        if len(edge.link_faces) == 2:
            edge.smooth = edge.calc_face_angle(0.0) < threshold
        else:
            edge.smooth = False
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def mesh_from_data(name, verts, faces, collection, material=None, parent=None,
                   smooth=True, sharp_angle_deg=None, recalc_normals=False):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    mesh.update()
    return link_object(name, mesh, collection, material=material, parent=parent,
                       smooth=smooth, sharp_angle_deg=sharp_angle_deg,
                       recalc_normals=recalc_normals)


# ---------------------------------------------------------------------------
# Solids of revolution
# ---------------------------------------------------------------------------

def lathe_body(profile_rz, segments, collection, material, parent, name,
               sharp_angle_deg=55.0):
    """Closed solid of revolution. profile_rz is a bottom-to-top (r, z) list,
    optionally starting/ending at r=0 poles."""
    verts = []
    rings = []
    for r, z in profile_rz:
        if abs(r) < 1e-9:
            rings.append([len(verts)])
            verts.append((0.0, 0.0, z))
        else:
            ring = []
            for i in range(segments):
                a = TAU * i / segments
                ring.append(len(verts))
                verts.append((r * math.cos(a), r * math.sin(a), z))
            rings.append(ring)

    faces = []
    for k in range(len(rings) - 1):
        lo, hi = rings[k], rings[k + 1]
        if len(lo) == 1 and len(hi) == 1:
            continue
        if len(lo) == 1:
            for i in range(segments):
                j = (i + 1) % segments
                faces.append((lo[0], hi[j], hi[i]))
        elif len(hi) == 1:
            for i in range(segments):
                j = (i + 1) % segments
                faces.append((lo[i], lo[j], hi[0]))
        else:
            for i in range(segments):
                j = (i + 1) % segments
                faces.append((lo[i], lo[j], hi[j], hi[i]))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return link_object(name, mesh, collection, material=material, parent=parent,
                       smooth=True, sharp_angle_deg=sharp_angle_deg,
                       recalc_normals=True)


def revolved_loop(loop_rz, segments, collection, material, parent, name,
                  sharp_angle_deg=50.0):
    """Revolve a closed, CCW (r, z) cross-section loop around Z."""
    m = len(loop_rz)
    verts = []
    for i in range(segments):
        a = TAU * i / segments
        ca, sa = math.cos(a), math.sin(a)
        for r, z in loop_rz:
            verts.append((r * ca, r * sa, z))
    faces = []
    for i in range(segments):
        i2 = (i + 1) % segments
        for j in range(m):
            j2 = (j + 1) % m
            faces.append((i * m + j, i2 * m + j, i2 * m + j2, i * m + j2))
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return link_object(name, mesh, collection, material=material, parent=parent,
                       smooth=True, sharp_angle_deg=sharp_angle_deg,
                       recalc_normals=True)


def bead_loop(major_r, z0, half_x, half_z, steps=20):
    loop = []
    for k in range(steps):
        t = TAU * k / steps
        loop.append((major_r + half_x * math.cos(t), z0 + half_z * math.sin(t)))
    return loop


# ---------------------------------------------------------------------------
# Surface-conforming ribbons
# ---------------------------------------------------------------------------

def ribbon_cross_section(width, height, embed=0.0008):
    w2 = width * 0.5
    pts = [
        (-w2, -embed),
        (-w2, height * 0.34),
        (-w2 * 0.84, height * 0.78),
        (0.0, height),
        (w2 * 0.84, height * 0.78),
        (w2, height * 0.34),
        (w2, -embed),
    ]
    return pts


def sweep_ribbon(path_pts, normals, width, height, embed, closed=False,
                 cross_section=None):
    """Sweep a rounded rib along path_pts on a surface with outward normals."""
    pts = [Vector(p) for p in path_pts]
    nrm = [Vector(n).normalized() for n in normals]
    n = len(pts)
    section = cross_section or ribbon_cross_section(width, height, embed)

    tangents = []
    for i in range(n):
        if closed:
            prev_p = pts[(i - 1) % n]
            next_p = pts[(i + 1) % n]
        else:
            prev_p = pts[max(i - 1, 0)]
            next_p = pts[min(i + 1, n - 1)]
        t = (next_p - prev_p)
        if t.length < 1e-12:
            t = Vector((0.0, 0.0, 1.0))
        tangents.append(t.normalized())

    m = len(section)
    verts = []
    for i in range(n):
        t = tangents[i]
        side = nrm[i].cross(t)
        if side.length < 1e-10:
            side = Vector((1.0, 0.0, 0.0))
        side.normalize()
        up = side.cross(t)
        if up.dot(nrm[i]) < 0:
            up = -up
        up.normalize()
        for u, v in section:
            verts.append(tuple(pts[i] + side * u + up * v))

    faces = []
    ring_count = n if closed else n - 1
    for i in range(ring_count):
        i2 = (i + 1) % n
        for j in range(m):
            j2 = (j + 1) % m
            faces.append((i * m + j, i2 * m + j, i2 * m + j2, i * m + j2))
    if not closed:
        faces.append(tuple(reversed(range(m))))
        faces.append(tuple((n - 1) * m + j for j in range(m)))
    return verts, faces


# ---------------------------------------------------------------------------
# Curved label and emblem surfaces
# ---------------------------------------------------------------------------

def subdivide_triangles(verts2d, tris, iterations=2):
    verts = list(verts2d)
    faces = [tuple(t) for t in tris]
    for _ in range(iterations):
        cache = {}
        new_faces = []

        def midpoint(a, b):
            key = (a, b) if a < b else (b, a)
            idx = cache.get(key)
            if idx is None:
                idx = len(verts)
                cache[key] = idx
                va, vb = verts[a], verts[b]
                verts.append(((va[0] + vb[0]) * 0.5, (va[1] + vb[1]) * 0.5))
            return idx

        for a, b, c in faces:
            ab = midpoint(a, b)
            bc = midpoint(b, c)
            ca = midpoint(c, a)
            new_faces.extend([(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)])
        faces = new_faces
    return verts, faces


def curved_shape_mesh(outline_uv, map_uv_to_point, subdivisions=2, name="CurvedShape"):
    """Triangulate a 2D outline, subdivide it and map to a 3D curved surface."""
    poly = [Vector((u, v, 0.0)) for u, v in outline_uv]
    tris_raw = tessellate_polygon([poly])
    # tessellate_polygon can return quads/other polygons; fan-triangulate them.
    tris = []
    for face in tris_raw:
        if len(face) == 3:
            tris.append(tuple(face))
        else:
            for k in range(1, len(face) - 1):
                tris.append((face[0], face[k], face[k + 1]))
    verts2d = list(outline_uv)
    verts2d, tris = subdivide_triangles(verts2d, tris, iterations=subdivisions)
    verts3d = [map_uv_to_point(u, v) for u, v in verts2d]
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts3d, [], tris)
    mesh.update()
    return mesh


# ---------------------------------------------------------------------------
# Bounds
# ---------------------------------------------------------------------------

def evaluated_bounds(objects, depsgraph):
    mins = np.array([1e9, 1e9, 1e9])
    maxs = np.array([-1e9, -1e9, -1e9])
    for obj in objects:
        if obj.type not in {"MESH", "FONT", "CURVE"}:
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        try:
            mesh = eval_obj.to_mesh()
        except RuntimeError:
            continue
        if mesh is None:
            continue
        mat = np.array(eval_obj.matrix_world)
        for v in mesh.vertices:
            p = np.array(v.co)
            w = mat[:3, :3] @ p + mat[:3, 3]
            mins = np.minimum(mins, w)
            maxs = np.maximum(maxs, w)
        eval_obj.to_mesh_clear()
    return mins, maxs
