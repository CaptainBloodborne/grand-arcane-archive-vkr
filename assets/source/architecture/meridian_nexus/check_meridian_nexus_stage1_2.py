"""Geometry and export-readiness checks for the Stage 1.2 Meridian Nexus source.

Stage 1.2 keeps the approved Stage 1.1 pedestal unchanged and refines the
foundation: the nine applied ornament objects are removed, and the eight
built-in panel recesses in the octagonal plinth are closed with flush limestone
caps. This script repeats the applicable Stage 1 / Stage 1.1 checks, compares
every preserved object against review/stage1_2/stage1_1_baseline_geometry.json,
and verifies the refined foundation surface.

Run from the repository root:
    blender --background \
        assets/source/architecture/meridian_nexus/meridian_nexus_stage1_2.blend \
        --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage1_2.py \
        --python-exit-code 1

Writes review/stage1_2/qa_meridian_nexus_stage1_2.json and prints a JSON
summary. The script is read-only: it does not save the .blend.
"""

import bmesh
import bpy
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
STAGE_DIR = os.path.join(REVIEW_DIR, "stage1_2")
os.makedirs(STAGE_DIR, exist_ok=True)

BASELINE_PATH = os.path.join(STAGE_DIR, "stage1_1_baseline_geometry.json")
BUILD_REPORT_PATH = os.path.join(STAGE_DIR, "stage1_2_build.json")
QA_PATH = os.path.join(STAGE_DIR, "qa_meridian_nexus_stage1_2.json")
STAGE1_1_PATH = os.path.join(SOURCE_DIR, "meridian_nexus_stage1_1.blend")
STAGE1_PATH = os.path.join(SOURCE_DIR, "meridian_nexus_stage1.blend")

STAGE1_1_SHA256 = "50a8c46a0314b2e2dcb9356db511ae3f553f9ca66dbac058dbef72fee71da0b6"
STAGE1_SHA256 = "bfd78b30134c61b81e06ecd1bc452e99f08b48bf993d82602e749625937fa8fb"

C_FOUND = "01 | Foundation"
C_PED = "02 | Pedestal"
C_ARM = "03 | Context | Armillary (temporary)"
C_MOS = "04 | Context | Compass mosaic (temporary)"
C_HUMAN = "05 | Reference | 1.8 m human"
C_SOURCE = "91 | Source | Compass medallion (hidden)"

PLINTH = "Foundation | Octagonal plinth"
BANDS = ["Foundation | Brass cornice band", "Foundation | Brass lower band"]
KEYS = "Foundation | Top bronze keys"
STRUCTURAL_FOUNDATION = sorted([PLINTH] + BANDS + [KEYS])
REMOVED_OBJECTS = sorted(
    [
        "Foundation | Compass relief",
        "Foundation | Compass relief.001",
        "Foundation | Compass relief.002",
        "Foundation | Compass relief.003",
        "Foundation | Compass recess backings",
        "Foundation | Bronze plaques",
        "Foundation | Brass panel borders",
        "Foundation | Raised panel tablets",
        "Foundation | Recessed panels",
    ]
)

FACE_ANGLES = [22.5 + 45.0 * k for k in range(8)]
SMALL_CAVITY_FACES = {22.5, 157.5, 202.5, 337.5}
FACE_PLAN_DOT = 1.515162
PANEL_Z_MIN = 0.229
PANEL_Z_MAX = 0.541
CAPPED_FACE_AREA = {
    22.5: 0.38819082,
    157.5: 0.38819082,
    202.5: 0.38819082,
    337.5: 0.38819082,
    67.5: 0.38910827,
    112.5: 0.38910836,
    247.5: 0.38910837,
    292.5: 0.38910837,
}
# The old opening extents, used only to find and count the new cap fans.
OPENING_BOUNDS = {
    22.5: (0.3215, 0.2886, 0.4903),
    157.5: (0.3215, 0.2886, 0.4903),
    202.5: (0.3215, 0.2886, 0.4903),
    337.5: (0.3215, 0.2886, 0.4903),
    67.5: (0.1534, 0.2366, 0.5434),
    112.5: (0.1534, 0.2366, 0.5434),
    247.5: (0.1534, 0.2366, 0.5434),
    292.5: (0.1534, 0.2366, 0.5434),
}
EXPECTED_CAP_TRIANGLES = {22.5: 4, 157.5: 4, 202.5: 4, 337.5: 4,
                          67.5: 34, 112.5: 34, 247.5: 34, 292.5: 34}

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

checks = []


def record(name, ok, detail):
    checks.append({"check": name, "pass": bool(ok), "detail": detail})


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def coll(name):
    collection = bpy.data.collections.get(name)
    if collection is None:
        raise RuntimeError("Missing collection: %s" % name)
    return collection


def mesh_objects(collection_name):
    return [obj for obj in coll(collection_name).objects if obj.type == "MESH"]


def world_bbox(objects):
    points = []
    for obj in objects:
        points.extend(obj.matrix_world @ Vector(corner) for corner in obj.bound_box)
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return lo, hi


def bbox_dict(objects):
    lo, hi = world_bbox(objects)
    return {
        "min": [round(value, 6) for value in lo],
        "max": [round(value, 6) for value in hi],
        "size": [round(hi.x - lo.x, 6), round(hi.y - lo.y, 6), round(hi.z - lo.z, 6)],
    }


def near(value, target, tol):
    return abs(value - target) <= tol


def jsonable(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            return None
        return value
    try:
        if len(value) in {2, 3, 4} and all(isinstance(item, (int, float)) for item in value):
            return [round(float(item), 8) for item in value]
    except TypeError:
        pass
    return None


def material_signature(material):
    row = {
        "name": material.name,
        "use_nodes": material.use_nodes,
        "diffuse_color": jsonable(material.diffuse_color),
        "metallic": round(float(getattr(material, "metallic", 0.0)), 8),
        "roughness": round(float(getattr(material, "roughness", 0.0)), 8),
        "users": material.users,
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
                    inputs.append(
                        {"name": socket.name, "type": socket.type, "default_value": serial}
                    )
        row["nodes"].append(
            {
                "name": node.name,
                "type": node.type,
                "label": node.label,
                "location": [round(value, 4) for value in node.location],
                "inputs": inputs,
            }
        )
    for link in material.node_tree.links:
        row["links"].append(
            {
                "from_node": link.from_node.name,
                "from_socket": link.from_socket.name,
                "to_node": link.to_node.name,
                "to_socket": link.to_socket.name,
            }
        )
    return row


def mesh_sha(obj):
    digest = hashlib.sha256()
    mesh = obj.data
    for vertex in mesh.vertices:
        digest.update(struct.pack("<3f", vertex.co.x, vertex.co.y, vertex.co.z))
    for polygon in mesh.polygons:
        digest.update(struct.pack("<I", len(polygon.vertices)))
        for index in polygon.vertices:
            digest.update(struct.pack("<I", int(index)))
        digest.update(struct.pack("<I", int(polygon.material_index)))
    for uv_layer in mesh.uv_layers:
        for data in uv_layer.data:
            digest.update(struct.pack("<2f", data.uv.x, data.uv.y))
    for slot in obj.material_slots:
        digest.update((slot.material.name if slot.material else "<none>").encode("utf-8"))
    return digest.hexdigest()


def world_sha(obj):
    digest = hashlib.sha256()
    digest.update(bytes.fromhex(mesh_sha(obj)))
    for row in obj.matrix_world:
        for value in row:
            digest.update(struct.pack("<f", value))
    return digest.hexdigest()


def matrix_rounded(obj):
    return [[round(value, 8) for value in row] for row in obj.matrix_world]


def angle_delta(a, b):
    return abs(((a - b + 180.0) % 360.0) - 180.0)


def angle_close(a, b, tol=0.01):
    return angle_delta(a, b) <= tol


def object_bvh(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    vertices = [obj.matrix_world @ vertex.co for vertex in mesh.vertices]
    polygons = [tuple(triangle.vertices) for triangle in mesh.loop_triangles]
    return BVHTree.FromPolygons(vertices, polygons, all_triangles=True, epsilon=0.0)


def collection_bvh(collection_name):
    vertices = []
    polygons = []
    for obj in mesh_objects(collection_name):
        mesh = obj.data
        base = len(vertices)
        vertices.extend(obj.matrix_world @ vertex.co for vertex in mesh.vertices)
        mesh.calc_loop_triangles()
        for triangle in mesh.loop_triangles:
            polygons.append(tuple(base + index for index in triangle.vertices))
    if not polygons:
        return None
    return BVHTree.FromPolygons(vertices, polygons, all_triangles=True, epsilon=0.0)


def island_infos(obj):
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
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
        coords = [obj.matrix_world @ bm.verts[index].co for index in vidx]
        centre = sum(coords, Vector()) / len(coords)
        angle = math.degrees(math.atan2(centre.y, centre.x)) % 360.0
        theta = math.radians(angle)
        radial = Vector((math.cos(theta), math.sin(theta), 0.0))
        tangent = Vector((-math.sin(theta), math.cos(theta), 0.0))
        ts = [point.dot(tangent) for point in coords]
        rs = [point.dot(radial) for point in coords]
        zs = [point.z for point in coords]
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


def object_world_angle(obj):
    points = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    centre = sum(points, Vector()) / len(points)
    return math.degrees(math.atan2(centre.y, centre.x)) % 360.0


def world_triangle_keys(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    keys = []
    for triangle in mesh.loop_triangles:
        points = [obj.matrix_world @ mesh.vertices[index].co for index in triangle.vertices]
        keys.append(tuple(sorted((round(p.x, 6), round(p.y, 6), round(p.z, 6)) for p in points)))
    return keys


def triangle_records(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    out = []
    for triangle in mesh.loop_triangles:
        p0 = obj.matrix_world @ mesh.vertices[triangle.vertices[0]].co
        p1 = obj.matrix_world @ mesh.vertices[triangle.vertices[1]].co
        p2 = obj.matrix_world @ mesh.vertices[triangle.vertices[2]].co
        normal = (p1 - p0).cross(p2 - p0)
        area = normal.length * 0.5
        if area > 1e-12:
            normal.normalize()
        centre = (p0 + p1 + p2) / 3.0
        radial = Vector((centre.x, centre.y, 0.0))
        if radial.length > 1e-9:
            radial.normalize()
        out.append((p0, p1, p2, normal, centre, radial.dot(normal) if normal.length > 0.5 else -1.0))
    return out


def polygon_area_2d(poly):
    if len(poly) < 3:
        return 0.0
    area = 0.0
    for index in range(len(poly)):
        x1, y1 = poly[index]
        x2, y2 = poly[(index + 1) % len(poly)]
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
        clip[index][0] * clip[(index + 1) % 3][1]
        - clip[(index + 1) % 3][0] * clip[index][1]
        for index in range(3)
    )
    if signed < 0.0:
        clip.reverse()

    output = subject
    eps = 1e-12
    for index in range(3):
        cp1 = clip[index]
        cp2 = clip[(index + 1) % 3]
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


# ---------------------------------------------------------------------------
# Preconditions and build-report agreement
# ---------------------------------------------------------------------------
with open(BASELINE_PATH, "r", encoding="utf-8") as handle:
    baseline = json.load(handle)
with open(BUILD_REPORT_PATH, "r", encoding="utf-8") as handle:
    build_report = json.load(handle)

current_hash = sha256_file(bpy.data.filepath)
source_hashes = {}
for name, path, expected in (
    ("Stage 1", STAGE1_PATH, STAGE1_SHA256),
    ("Stage 1.1", STAGE1_1_PATH, STAGE1_1_SHA256),
):
    if os.path.isfile(path):
        actual = sha256_file(path)
        source_hashes[name] = {"path": path, "sha256": actual, "expected": expected, "unchanged": actual == expected}
    else:
        source_hashes[name] = {"path": path, "sha256": None, "expected": expected, "unchanged": False}

record(
    "Stage 1.2 is checked against the approved Stage 1.1 baseline",
    baseline.get("source_file_sha256") == STAGE1_1_SHA256,
    "baseline source SHA-256 %s" % baseline.get("source_file_sha256"),
)
record(
    "the saved Stage 1.2 source matches its build report",
    current_hash == build_report.get("target", {}).get("sha256"),
    "source SHA-256 %s; report %s"
    % (current_hash, build_report.get("target", {}).get("sha256")),
)
record(
    "the Stage 1.2 build report passed",
    build_report.get("passed") is True and all(row.get("pass") for row in build_report.get("checks", [])),
    "%d build checks, all passed: %s"
    % (len(build_report.get("checks", [])), build_report.get("passed")),
)
record(
    "Stage 1 and Stage 1.1 sources remain byte-unchanged",
    all(row["unchanged"] for row in source_hashes.values()),
    {name: row["sha256"] for name, row in source_hashes.items()},
)

# ---------------------------------------------------------------------------
# Bounds, origins and attachment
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
    "foundation footprint is 3.500 x 3.500 m",
    near(fb["size"][0], 3.500, 0.002) and near(fb["size"][1], 3.500, 0.002),
    "measured %.6f x %.6f m" % (fb["size"][0], fb["size"][1]),
)
record(
    "foundation elevation is 0.000-0.720 m",
    near(fb["min"][2], 0.000, 0.001) and near(fb["max"][2], 0.720, 0.001),
    "measured %.6f-%.6f m" % (fb["min"][2], fb["max"][2]),
)
record(
    "pedestal footprint is 2.960 x 2.960 m",
    near(pb["size"][0], 2.960, 0.002) and near(pb["size"][1], 2.960, 0.002),
    "measured %.6f x %.6f m" % (pb["size"][0], pb["size"][1]),
)
record(
    "pedestal elevation is 0.720-2.710 m",
    near(pb["min"][2], 0.720, 0.001) and near(pb["max"][2], 2.710, 0.001),
    "measured %.6f-%.6f m" % (pb["min"][2], pb["max"][2]),
)
record(
    "foundation flat-to-flat width remains 3.234 m",
    near(fb["size"][0] * math.cos(math.pi / 8.0), 3.234, 0.002),
    "vertex-to-vertex %.6f m gives flat-to-flat %.6f m" % (fb["size"][0], fb["size"][0] * math.cos(math.pi / 8.0)),
)
record(
    "monument height remains 5.500 m",
    near(ab["max"][2], 5.500, 0.001),
    "highest temporary/asset point %.6f m" % ab["max"][2],
)
record(
    "temporary mosaic remains 7.000 m across",
    near(mb["size"][0], 7.000, 0.002) and near(mb["size"][1], 7.000, 0.002),
    "measured %.6f x %.6f m" % (mb["size"][0], mb["size"][1]),
)
record(
    "human reference remains 1.800 m tall",
    near(hb["size"][2], 1.800, 0.002),
    "measured %.6f m" % hb["size"][2],
)

globe = bpy.data.objects.get("Armillary | Celestial globe (temporary)")
if globe is not None:
    glo, ghi = world_bbox([globe])
    centre = (glo + ghi) * 0.5
    diameter = max(ghi.x - glo.x, ghi.y - glo.y, ghi.z - glo.z)
    record(
        "temporary globe remains centred at Z 4.080 m with 1.880 m diameter",
        near(centre.x, 0.0, 0.002)
        and near(centre.y, 0.0, 0.002)
        and near(centre.z, 4.080, 0.002)
        and near(diameter, 1.880, 0.002),
        "centre (%.6f, %.6f, %.6f), diameter %.6f m"
        % (centre.x, centre.y, centre.z, diameter),
    )
else:
    record("temporary globe remains present", False, "object not found")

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
    obj = origins[key]
    ok = obj is not None and (obj.matrix_world.translation - expected).length <= 1e-5
    record(
        "%s origin remains at (%.3f, %.3f, %.3f)" % (key, expected.x, expected.y, expected.z),
        ok,
        "not found" if obj is None else "measured %s" % [round(v, 6) for v in obj.matrix_world.translation],
    )

seat = pb["min"][2] - fb["max"][2]
record(
    "pedestal still seats on the foundation at 0.720 m",
    near(seat, 0.000, 0.001),
    "pedestal base minus foundation top = %.6f m" % seat,
)
overlap = pb["max"][2] - ab["min"][2]
record(
    "armillary spindle still seats 0.060 m into the bearing",
    near(overlap, 0.060, 0.002),
    "bearing top minus spindle base = %.6f m" % overlap,
)

parent_errors = []
for obj in found + ped:
    expected_parent = "Foundation | origin" if obj in found else "Pedestal | origin"
    if obj.parent is None or obj.parent.name != expected_parent:
        parent_errors.append((obj.name, obj.parent.name if obj.parent else None, expected_parent))
record(
    "asset meshes remain parented to their origin empties",
    not parent_errors,
    "all %d meshes parented" % (len(found) + len(ped)) if not parent_errors else parent_errors[:10],
)

# ---------------------------------------------------------------------------
# Foundation ornament removal and preserved structure
# ---------------------------------------------------------------------------
record(
    "foundation contains exactly the four structural meshes",
    sorted(obj.name for obj in found) == STRUCTURAL_FOUNDATION,
    "foundation meshes: %s" % sorted(obj.name for obj in found),
)
record(
    "all nine applied foundation ornaments are absent",
    all(name not in bpy.data.objects and name not in bpy.data.meshes for name in REMOVED_OBJECTS),
    "removed objects: %d; any present: %s"
    % (len(REMOVED_OBJECTS), [name for name in REMOVED_OBJECTS if name in bpy.data.objects or name in bpy.data.meshes]),
)
forbidden = ("compass", "plaque", "relief", "backing", "border", "tablet", "recess", "panel")
named_remnants = [
    obj.name
    for obj in found
    if any(word in obj.name.lower() for word in forbidden)
]
record(
    "no replacement symbol, inscription or panel object was added to the foundation",
    not named_remnants,
    "foundation object names: %s" % sorted(obj.name for obj in found),
)

plinth = bpy.data.objects.get(PLINTH)
if plinth is None or plinth.type != "MESH":
    raise RuntimeError("Missing foundation plinth")
plinth_mesh = plinth.data
plinth_bm = bmesh.new()
plinth_bm.from_mesh(plinth_mesh)
plinth_bm.faces.ensure_lookup_table()
plinth_bm.verts.ensure_lookup_table()
boundary = sum(1 for edge in plinth_bm.edges if len(edge.link_faces) == 1)
nonmanifold = sum(1 for edge in plinth_bm.edges if len(edge.link_faces) > 2)
degenerate = sum(1 for face in plinth_bm.faces if face.calc_area() < 1e-9)
duplicate = len(plinth_bm.faces) - len({tuple(sorted(v.index for v in face.verts)) for face in plinth_bm.faces})
visited = set()
components = 0
inward = 0
for face in plinth_bm.faces:
    if face.index in visited:
        continue
    components += 1
    stack = [face]
    visited.add(face.index)
    island = []
    while stack:
        current = stack.pop()
        island.append(current)
        for edge in current.edges:
            for linked in edge.link_faces:
                if linked.index not in visited:
                    visited.add(linked.index)
                    stack.append(linked)
    volume = 0.0
    for island_face in island:
        verts = [vertex.co for vertex in island_face.verts]
        for index in range(1, len(verts) - 1):
            volume += verts[0].dot(verts[index].cross(verts[index + 1])) / 6.0
    if volume < -1e-9:
        inward += 1
plinth_bm.free()

record(
    "foundation plinth remains one closed, outward, non-degenerate solid",
    boundary == 0 and nonmanifold == 0 and degenerate == 0 and duplicate == 0 and components == 1 and inward == 0,
    "boundary=%d non-manifold=%d degenerate=%d duplicate=%d islands=%d inward=%d"
    % (boundary, nonmanifold, degenerate, duplicate, components, inward),
)

record(
    "foundation plinth uses limestone only on every face",
    [slot.material.name if slot.material else None for slot in plinth.material_slots] == ["MN | Limestone"]
    and all(polygon.material_index == 0 for polygon in plinth_mesh.polygons),
    "slots: %s; material indices: %s"
    % (
        [slot.material.name if slot.material else None for slot in plinth.material_slots],
        dict(Counter(polygon.material_index for polygon in plinth_mesh.polygons)),
    ),
)
record(
    "foundation plinth shades continuously, with no panel-perimeter seam",
    all(polygon.use_smooth for polygon in plinth_mesh.polygons)
    and not any(edge.use_edge_sharp for edge in plinth_mesh.edges),
    "flat-shaded faces=%d; sharp edges=%d"
    % (sum(1 for polygon in plinth_mesh.polygons if not polygon.use_smooth), sum(1 for edge in plinth_mesh.edges if edge.use_edge_sharp)),
)

uv_layer = plinth_mesh.uv_layers.active
zero_uv = 0
uv_area = 0.0
for polygon in plinth_mesh.polygons:
    points = [uv_layer.data[loop].uv for loop in polygon.loop_indices]
    area = 0.0
    for index in range(1, len(points) - 1):
        area += (points[index] - points[0]).cross(points[index + 1] - points[0]) * 0.5
    uv_area += abs(area)
    if abs(area) < 1e-12:
        zero_uv += 1
uv_us = [data.uv.x for data in uv_layer.data]
uv_vs = [data.uv.y for data in uv_layer.data]
record(
    "foundation plinth UVs remain inside 0-1 with usable area",
    min(uv_us) >= -1e-5
    and max(uv_us) <= 1.0 + 1e-5
    and min(uv_vs) >= -1e-5
    and max(uv_vs) <= 1.0 + 1e-5
    and zero_uv == 0
    and uv_area > 0.2,
    "U %.6f-%.6f; V %.6f-%.6f; UV area %.6f; zero-area faces %d"
    % (min(uv_us), max(uv_us), min(uv_vs), max(uv_vs), uv_area, zero_uv),
)

# Rebuild a world-space BVH for the plinth surface checks.
plinth_mesh.calc_loop_triangles()
plinth_vertices = [plinth.matrix_world @ vertex.co for vertex in plinth_mesh.vertices]
plinth_polygons = [tuple(triangle.vertices) for triangle in plinth_mesh.loop_triangles]
plinth_bvh = BVHTree.FromPolygons(plinth_vertices, plinth_polygons, all_triangles=True, epsilon=0.0)

ray_rows = []
for face_angle in FACE_ANGLES:
    theta = math.radians(face_angle)
    normal = Vector((math.cos(theta), math.sin(theta), 0.0))
    tangent = Vector((-math.sin(theta), math.cos(theta), 0.0))
    samples = []
    for z in (0.24, 0.27, 0.30, 0.33, 0.36, 0.39, 0.42, 0.45, 0.48, 0.51, 0.54):
        for offset in (-0.55, -0.4125, -0.275, -0.1375, 0.0, 0.1375, 0.275, 0.4125, 0.55):
            origin = normal * 3.0 + tangent * offset + Vector((0.0, 0.0, z))
            location, hit_normal, _index, _distance = plinth_bvh.ray_cast(origin, -normal, 3.0)
            radial = location.dot(normal) if location is not None else None
            alignment = hit_normal.dot(normal) if hit_normal is not None else None
            samples.append((z, offset, radial, alignment))
    ray_rows.append(
        {
            "face_angle_deg": face_angle,
            "samples": len(samples),
            "max_radial_error_m": round(max(abs(sample[2] - FACE_PLAN_DOT) for sample in samples), 8)
            if all(sample[2] is not None for sample in samples)
            else None,
            "min_normal_alignment": round(min(sample[3] for sample in samples), 8)
            if all(sample[3] is not None for sample in samples)
            else None,
            "all_hit": all(sample[2] is not None for sample in samples),
        }
    )
record(
    "all eight foundation faces are continuous flush limestone",
    all(
        row["all_hit"]
        and row["max_radial_error_m"] is not None
        and row["max_radial_error_m"] <= 0.0005
        and row["min_normal_alignment"] is not None
        and row["min_normal_alignment"] >= 0.9999
        for row in ray_rows
    ),
    "per-face maximum radial error and minimum normal alignment: %s"
    % [(row["face_angle_deg"], row["max_radial_error_m"], row["min_normal_alignment"]) for row in ray_rows],
)

residual_rows = []
face_area_rows = []
cap_rows = []
for face_angle in FACE_ANGLES:
    theta = math.radians(face_angle)
    normal = Vector((math.cos(theta), math.sin(theta), 0.0))
    tangent = Vector((-math.sin(theta), math.cos(theta), 0.0))
    residual = 0
    plane_area = 0.0
    cap_triangles = 0
    half_width, opening_z_min, opening_z_max = OPENING_BOUNDS[face_angle]
    for polygon in plinth_mesh.polygons:
        centre = plinth.matrix_world @ polygon.center
        delta = math.degrees(math.atan2(centre.dot(tangent), centre.dot(normal)))
        if abs(delta) > 16.0 or not (PANEL_Z_MIN <= centre.z <= PANEL_Z_MAX):
            continue
        dot = centre.dot(normal)
        if 1.0 < dot < FACE_PLAN_DOT - 0.001:
            residual += 1
        if abs(dot - FACE_PLAN_DOT) <= 1e-4:
            plane_area += polygon.area
        vertices = [plinth.matrix_world @ plinth_mesh.vertices[index].co for index in polygon.vertices]
        inside_opening = all(
            abs(vertex.dot(tangent)) <= half_width + 0.002
            and opening_z_min - 0.002 <= vertex.z <= opening_z_max + 0.002
            and abs(vertex.dot(normal) - FACE_PLAN_DOT) <= 1e-4
            for vertex in vertices
        )
        if inside_opening:
            cap_triangles += 1
    residual_rows.append({"face_angle_deg": face_angle, "residual_cavity_faces": residual})
    face_area_rows.append({"face_angle_deg": face_angle, "limestone_face_area_m2": round(plane_area, 8)})
    cap_rows.append(
        {
            "face_angle_deg": face_angle,
            "cap_triangles": cap_triangles,
            "expected_cap_triangles": EXPECTED_CAP_TRIANGLES[face_angle],
        }
    )

record(
    "no unfinished recess or cavity face remains",
    all(row["residual_cavity_faces"] == 0 for row in residual_rows),
    "residual cavity faces: %s" % residual_rows,
)
record(
    "all eight former panel openings are capped with flush limestone",
    all(row["cap_triangles"] == row["expected_cap_triangles"] for row in cap_rows),
    "cap triangles per face: %s" % cap_rows,
)
record(
    "the eight foundation faces carry consistent flush limestone areas",
    all(
        abs(row["limestone_face_area_m2"] - CAPPED_FACE_AREA[row["face_angle_deg"]]) <= 1e-4
        for row in face_area_rows
    ),
    "face-plane areas: %s" % face_area_rows,
)

# The silhouette and all geometry outside the former panel centres must match
# the Stage 1.1 outer profile within the 2 mm review tolerance.
baseline_profile = baseline.get("plinth_outer_profile") or {}
profile_rows = []
profile_ok = bool(baseline_profile)
profile_max_delta = 0.0
outside_max_delta = 0.0
if baseline_profile:
    baseline_by_z = {row["z"]: row["radii_by_angle"] for row in baseline_profile["profile"]}
    for z_value in baseline_profile["z_values"]:
        theta_radii = []
        outside_radii = []
        for angle in baseline_profile["angles_deg"]:
            theta = math.radians(angle)
            direction = Vector((math.cos(theta), math.sin(theta), 0.0))
            origin = direction * 3.0 + Vector((0.0, 0.0, z_value))
            location, _normal, _index, _distance = plinth_bvh.ray_cast(origin, -direction, 3.0)
            if location is None:
                profile_ok = False
                continue
            radius = location.dot(direction)
            theta_radii.append(radius)
            nearest_face = min(FACE_ANGLES, key=lambda face: angle_delta(angle, face))
            if angle_delta(angle, nearest_face) >= 12.0:
                outside_radii.append(radius)
                expected = baseline_by_z[z_value][str(angle)]
                if expected is not None:
                    outside_max_delta = max(outside_max_delta, abs(radius - expected))
        if not theta_radii:
            profile_ok = False
            continue
        expected_max = max(
            value for value in baseline_by_z[z_value].values() if value is not None
        )
        profile_max_delta = max(profile_max_delta, abs(max(theta_radii) - expected_max))
        profile_rows.append(
            {
                "z": z_value,
                "max_radius_current": round(max(theta_radii), 6),
                "max_radius_baseline": round(expected_max, 6),
            }
        )
record(
    "foundation outer silhouette is unchanged within 2 mm",
    profile_ok and profile_max_delta <= 0.002,
    "max per-row silhouette delta %.8f m over %d rows" % (profile_max_delta, len(profile_rows)),
)
record(
    "foundation surface outside the former panels is unchanged within 2 mm",
    profile_ok and outside_max_delta <= 0.002,
    "max sampled radial delta away from panel centres %.8f m" % outside_max_delta,
)

plinth_before_bbox = baseline["objects"][PLINTH]["bounds"]
plinth_after_bbox = bbox_dict([plinth])
record(
    "foundation plinth dimensions and seating envelope are unchanged",
    all(
        abs(plinth_before_bbox[field][axis] - plinth_after_bbox[field][axis]) <= 1e-6
        for field in ("min", "max", "size")
        for axis in range(3)
    )
    and near(plinth_after_bbox["size"][2], 0.720, 1e-6),
    "before %s; after %s" % (plinth_before_bbox, plinth_after_bbox),
)

# Preserved brass inlays and bronze keys.
for name in BANDS:
    obj = bpy.data.objects.get(name)
    row = baseline["objects"][name]
    record(
        "%s is preserved exactly" % name,
        obj is not None
        and obj.type == "MESH"
        and mesh_sha(obj) == row["mesh_sha"]
        and world_sha(obj) == row["world_sha"],
        "mesh and world fingerprint match Stage 1.1" if obj is not None else "missing",
    )

band_ray_rows = []
for name in BANDS:
    obj = bpy.data.objects[name]
    bvh = object_bvh(obj)
    z_min = min((obj.matrix_world @ vertex.co).z for vertex in obj.data.vertices)
    z_max = max((obj.matrix_world @ vertex.co).z for vertex in obj.data.vertices)
    for z in (z_min + 0.25 * (z_max - z_min), z_min + 0.5 * (z_max - z_min), z_min + 0.75 * (z_max - z_min)):
        misses = []
        for angle in range(0, 360, 5):
            theta = math.radians(angle)
            direction = Vector((math.cos(theta), math.sin(theta), 0.0))
            location, _normal, _index, _distance = bvh.ray_cast(
                direction * 3.0 + Vector((0.0, 0.0, z)), -direction, 3.0
            )
            if location is None:
                misses.append(angle)
        band_ray_rows.append({"band": name, "z": round(z, 6), "misses": misses})
record(
    "both brass inlay bands are continuous through 360 degrees",
    all(not row["misses"] for row in band_ray_rows),
    "band continuity samples: %s"
    % [
        {"band": row["band"], "z": row["z"], "misses": row["misses"]}
        for row in band_ray_rows
    ],
)

keys_obj = bpy.data.objects.get(KEYS)
keys_infos = island_infos(keys_obj) if keys_obj is not None else []
key_angles = sorted(row["angle_deg"] for row in keys_infos)
keys_row = baseline["objects"][KEYS]
record(
    "all eight structural bronze keys are preserved",
    keys_obj is not None
    and mesh_sha(keys_obj) == keys_row["mesh_sha"]
    and world_sha(keys_obj) == keys_row["world_sha"]
    and len(keys_infos) == 8
    and all(min(angle_delta(angle, 45.0 * k) for k in range(8)) <= 0.01 for angle in key_angles)
    and all(near(row["z_min_m"], 0.7125, 1e-4) and near(row["z_max_m"], 0.7185, 1e-4) for row in keys_infos),
    "8 key islands at %s; Z %.4f-%.4f m; fingerprint match"
    % ([round(angle, 3) for angle in key_angles], min(row["z_min_m"] for row in keys_infos) if keys_infos else -1, max(row["z_max_m"] for row in keys_infos) if keys_infos else -1),
)

# ---------------------------------------------------------------------------
# Pedestal preservation and repeated Stage 1.1 panel checks
# ---------------------------------------------------------------------------
pedestal_rows = []
pedestal_ok = True
for obj in ped:
    row = baseline["objects"].get(obj.name)
    if row is None:
        pedestal_ok = False
        pedestal_rows.append({"name": obj.name, "status": "not in baseline"})
        continue
    current = {
        "mesh_sha": mesh_sha(obj),
        "world_sha": world_sha(obj),
        "vertices": len(obj.data.vertices),
        "triangles": len(obj.data.loop_triangles),
    }
    matches = (
        current["mesh_sha"] == row["mesh_sha"]
        and current["world_sha"] == row["world_sha"]
        and current["vertices"] == row["vertices"]
        and current["triangles"] == row["triangles"]
    )
    pedestal_ok = pedestal_ok and matches
    pedestal_rows.append({"name": obj.name, "status": "unchanged" if matches else "changed"})
record(
    "all 33 pedestal meshes are byte-identical to Stage 1.1",
    pedestal_ok and len(ped) == 33,
    "%d pedestal meshes, changed: %s"
    % (len(ped), [row["name"] for row in pedestal_rows if row["status"] != "unchanged"]),
)

field_islands = {name: island_infos(bpy.data.objects[name]) for name in PANEL_FIELDS}
field_angles = {name: sorted(row["angle_deg"] for row in field_islands[name]) for name in PANEL_FIELDS}
emblem_angles = {name: object_world_angle(bpy.data.objects[name]) for name in EMBLEMS}
bezel_angles = {name: object_world_angle(bpy.data.objects[name]) for name in BEZELS}

face_rows = []
for index, face_angle in enumerate(FACE_ANGLES):
    teal_hits = [row for row in field_islands[TEAL] if angle_close(row["angle_deg"], face_angle)]
    recess_hits = [row for row in field_islands[RECESS] if angle_close(row["angle_deg"], face_angle)]
    tablet_hits = [row for row in field_islands[TABLET] if angle_close(row["angle_deg"], face_angle)]
    if len(teal_hits) == 1 and not recess_hits and not tablet_hits:
        kind = "decorated"
    elif not teal_hits and len(recess_hits) == 1 and len(tablet_hits) == 1:
        kind = "plain"
    else:
        kind = "invalid"
    face_rows.append(
        {
            "face": index + 1,
            "angle_deg": face_angle,
            "kind": kind,
            "teal_islands": len(teal_hits),
            "stone_recess_islands": len(recess_hits),
            "raised_tablet_islands": len(tablet_hits),
            "emblems": [name for name, angle in emblem_angles.items() if angle_close(angle, face_angle)],
            "bezels": [name for name, angle in bezel_angles.items() if angle_close(angle, face_angle)],
        }
    )
sequence = [row["kind"] for row in face_rows]
decorated_faces = [row["face"] for row in face_rows if row["kind"] == "decorated"]
plain_faces = [row["face"] for row in face_rows if row["kind"] == "plain"]
field_coverage_ok = all(
    len(field_angles[name]) == 4
    and all(any(angle_close(angle, face) for face in FACE_ANGLES) for angle in field_angles[name])
    for name in PANEL_FIELDS
) and set(round(angle, 3) for name in PANEL_FIELDS for angle in field_angles[name]) == set(
    round(angle, 3) for angle in FACE_ANGLES
)
record(
    "pedestal still has eight indexed faces with the four-decorated / four-plain alternation",
    field_coverage_ok
    and sequence == ["decorated", "plain"] * 4
    and decorated_faces == [1, 3, 5, 7]
    and plain_faces == [2, 4, 6, 8],
    "sequence: %s; decorated %s; plain %s" % (sequence, decorated_faces, plain_faces),
)
record(
    "pedestal still carries one emblem and one bezel on each decorated face",
    len(EMBLEMS) == 4
    and len(BEZELS) == 4
    and all(
        len([name for name, angle in emblem_angles.items() if angle_close(angle, row["angle_deg"])]) == 1
        and len([name for name, angle in bezel_angles.items() if angle_close(angle, row["angle_deg"])]) == 1
        for row in face_rows
        if row["kind"] == "decorated"
    ),
    "emblems: %s; bezels: %s"
    % (
        {name: round(angle, 3) for name, angle in emblem_angles.items()},
        {name: round(angle, 3) for name, angle in bezel_angles.items()},
    ),
)

border_infos = island_infos(bpy.data.objects[BORDER])
border_groups = {face_angle: 0 for face_angle in FACE_ANGLES}
for row in border_infos:
    nearest = min(FACE_ANGLES, key=lambda face_angle: angle_delta(row["angle_deg"], face_angle))
    if angle_delta(row["angle_deg"], nearest) <= 22.5:
        border_groups[nearest] += 1
rib_infos = island_infos(bpy.data.objects[RIBS])
vertical_ribs = [row for row in rib_infos if row["z_min_m"] > 1.0]
foot_gussets = [row for row in rib_infos if row["z_max_m"] <= 1.11]
record(
    "pedestal still has 32 brass border islands, 8 ribs and 8 foot gussets",
    len(border_infos) == 32
    and all(count == 4 for count in border_groups.values())
    and len(vertical_ribs) == 8
    and len(foot_gussets) == 8,
    "border islands=%d per face=%s; vertical ribs=%d; foot gussets=%d"
    % (len(border_infos), {str(key): value for key, value in border_groups.items()}, len(vertical_ribs), len(foot_gussets)),
)

seen_triangles = {}
duplicate_triangles = []
for name in DECORATIVE:
    for key in world_triangle_keys(bpy.data.objects[name]):
        if key in seen_triangles:
            duplicate_triangles.append((seen_triangles[key], name))
        else:
            seen_triangles[key] = name
record(
    "no duplicate world-space pedestal panel or emblem triangles",
    not duplicate_triangles,
    "%d duplicate triangle(s)" % len(duplicate_triangles),
)

field_bvh = {name: object_bvh(bpy.data.objects[name]) for name in PANEL_FIELDS}
field_overlap = {}
for index, first in enumerate(PANEL_FIELDS):
    for second in PANEL_FIELDS[index + 1:]:
        field_overlap["%s_vs_%s" % (first, second)] = len(field_bvh[first].overlap(field_bvh[second]))
record(
    "pedestal panel fields still do not overlap",
    all(count == 0 for count in field_overlap.values()),
    field_overlap,
)

decorative_bvh = {name: object_bvh(bpy.data.objects[name]) for name in DECORATIVE}
decorative_tris = {name: triangle_records(bpy.data.objects[name]) for name in DECORATIVE}
coplanar_overlaps = []
for index, first in enumerate(DECORATIVE):
    for second in DECORATIVE[index:]:
        for ia, ib in decorative_bvh[first].overlap(decorative_bvh[second]):
            if ia == ib:
                continue
            ta = decorative_tris[first][ia]
            tb = decorative_tris[second][ib]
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
                    {"a": first, "b": second, "tri_a": ia, "tri_b": ib, "overlap_area_m2": round(area, 10)}
                )
record(
    "no artifact-prone coplanar decorative front surfaces remain on the pedestal",
    not coplanar_overlaps,
    "%d coplanar front-overlap triangle pair(s)" % len(coplanar_overlaps),
)

# ---------------------------------------------------------------------------
# Asset-wide topology and UV readiness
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
inward_names = []
for obj in asset_objs:
    mesh = obj.data
    mesh.calc_loop_triangles()
    topology["triangles"] += len(mesh.loop_triangles)
    topology["vertices"] += len(mesh.vertices)
    if len(obj.modifiers) > 0:
        topology["objects_with_modifiers"] += 1
        mesh_issues.append((obj.name, "modifiers", [modifier.type for modifier in obj.modifiers]))
    if any(abs(scale - 1.0) > 1e-6 for scale in obj.scale):
        topology["objects_with_bad_scale"] += 1
        mesh_issues.append((obj.name, "scale", [round(scale, 6) for scale in obj.scale]))
    if any(slot.material is None for slot in obj.material_slots):
        topology["objects_with_empty_material_slot"] += 1
        mesh_issues.append((obj.name, "empty_material_slot"))
    if not mesh.uv_layers:
        topology["objects_without_uv"] += 1
        uv_issues.append((obj.name, "no UV layer"))
    else:
        uv = mesh.uv_layers.active
        us = [data.uv.x for data in uv.data]
        vs = [data.uv.y for data in uv.data]
        if min(us) < -1e-5 or max(us) > 1.0 + 1e-5 or min(vs) < -1e-5 or max(vs) > 1.0 + 1e-5:
            topology["objects_with_uv_out_of_bounds"] += 1
            uv_issues.append((obj.name, "UV outside 0-1"))
        area = 0.0
        for polygon in mesh.polygons:
            points = [uv.data[loop].uv for loop in polygon.loop_indices]
            triangle_area = 0.0
            for index in range(1, len(points) - 1):
                triangle_area += (points[index] - points[0]).cross(points[index + 1] - points[0]) * 0.5
            area += abs(triangle_area)
        if area < 1e-9:
            topology["objects_with_zero_uv_area"] += 1
            uv_issues.append((obj.name, "zero UV area"))
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    degenerates = sum(1 for face in bm.faces if face.calc_area() < 1e-9)
    seen = set()
    duplicate_faces = 0
    for face in bm.faces:
        key = tuple(sorted(vertex.index for vertex in face.verts))
        if key in seen:
            duplicate_faces += 1
        else:
            seen.add(key)
    boundary_edges = sum(1 for edge in bm.edges if len(edge.link_faces) == 1)
    nonmanifold_edges = sum(1 for edge in bm.edges if len(edge.link_faces) > 2)
    topology["degenerate_faces"] += degenerates
    topology["duplicate_faces"] += duplicate_faces
    topology["boundary_edges"] += boundary_edges
    topology["non_manifold_edges"] += nonmanifold_edges
    if degenerates or duplicate_faces or boundary_edges or nonmanifold_edges:
        mesh_issues.append((obj.name, "topology", degenerates, duplicate_faces, boundary_edges, nonmanifold_edges))
    visited_faces = set()
    for face in bm.faces:
        if face.index in visited_faces:
            continue
        stack = [face]
        visited_faces.add(face.index)
        island = []
        while stack:
            current = stack.pop()
            island.append(current)
            for edge in current.edges:
                for linked in edge.link_faces:
                    if linked.index not in visited_faces:
                        visited_faces.add(linked.index)
                        stack.append(linked)
        volume = 0.0
        for island_face in island:
            verts = [vertex.co for vertex in island_face.verts]
            for index in range(1, len(verts) - 1):
                volume += verts[0].dot(verts[index].cross(verts[index + 1])) / 6.0
        topology["components"] += 1
        if volume < -1e-9:
            topology["inward_components"] += 1
            inward_names.append((obj.name, round(volume, 8)))
    bm.free()

record(
    "asset mesh topology remains closed, unique and non-degenerate",
    topology["degenerate_faces"] == 0
    and topology["duplicate_faces"] == 0
    and topology["boundary_edges"] == 0
    and topology["non_manifold_edges"] == 0,
    "degenerate=%d duplicate=%d boundary=%d non-manifold=%d"
    % (topology["degenerate_faces"], topology["duplicate_faces"], topology["boundary_edges"], topology["non_manifold_edges"]),
)
record(
    "all connected asset mesh islands have outward normals",
    topology["inward_components"] == 0,
    "%d islands checked, %d inverted" % (topology["components"], topology["inward_components"])
    if topology["inward_components"] == 0
    else inward_names[:10],
)
record(
    "all asset meshes have usable UVs inside 0-1",
    topology["objects_without_uv"] == 0
    and topology["objects_with_uv_out_of_bounds"] == 0
    and topology["objects_with_zero_uv_area"] == 0,
    "without UV=%d out-of-bounds=%d zero-area=%d"
    % (topology["objects_without_uv"], topology["objects_with_uv_out_of_bounds"], topology["objects_with_zero_uv_area"]),
)
record(
    "asset meshes still have applied modifiers and unit scale",
    topology["objects_with_modifiers"] == 0 and topology["objects_with_bad_scale"] == 0,
    "with modifiers=%d bad scale=%d"
    % (topology["objects_with_modifiers"], topology["objects_with_bad_scale"]),
)
record(
    "all asset material slots resolve",
    topology["objects_with_empty_material_slot"] == 0,
    "objects with empty slot=%d" % topology["objects_with_empty_material_slot"],
)

# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
asset_material_names = set()
for obj in asset_objs:
    for slot in obj.material_slots:
        if slot.material:
            asset_material_names.add(slot.material.name)
material_rows = []
materials_unchanged = True
for name in sorted(asset_material_names):
    material = bpy.data.materials.get(name)
    row = baseline["materials"].get(name)
    if material is None or row is None:
        materials_unchanged = False
        material_rows.append({"name": name, "status": "missing"})
        continue
    expected = json.loads(json.dumps(row["signature"]))
    expected["users"] = None
    current = material_signature(material)
    current["users"] = None
    unchanged = json.dumps(current, sort_keys=True, separators=(",", ":")) == json.dumps(
        expected, sort_keys=True, separators=(",", ":")
    )
    materials_unchanged = materials_unchanged and unchanged
    material_rows.append(
        {
            "name": name,
            "users": material.users,
            "shader_unchanged": unchanged,
            "has_principled": material.use_nodes
            and any(node.type == "BSDF_PRINCIPLED" for node in material.node_tree.nodes),
        }
    )
record(
    "all six palette materials keep their Stage 1.1 shader properties",
    materials_unchanged and len(material_rows) == 6,
    "%d asset materials: %s"
    % (
        len(material_rows),
        [
            {
                "name": row["name"],
                "users": row["users"],
                "shader_unchanged": row.get("shader_unchanged"),
            }
            for row in material_rows
        ],
    ),
)
recess_material = bpy.data.materials.get("MN | Limestone recess")
record(
    "the limestone-recess palette material remains available",
    recess_material is not None and recess_material.users >= 1,
    "users: %d" % (recess_material.users if recess_material is not None else 0),
)
record(
    "the file still contains the six palette materials and 17 material datablocks",
    len(bpy.data.materials) == 17
    and all(name in bpy.data.materials for name in baseline["asset_materials"]),
    "%d material datablocks; asset materials present: %s"
    % (len(bpy.data.materials), [name for name in baseline["asset_materials"] if name in bpy.data.materials]),
)

# ---------------------------------------------------------------------------
# Preservation of pedestal, context, review setup and collections
# ---------------------------------------------------------------------------
expected_names = set(baseline["objects"]) - set(REMOVED_OBJECTS)
current_names = set(bpy.data.objects.keys())
missing_objects = sorted(expected_names - current_names)
extra_objects = sorted(current_names - expected_names)
record(
    "no object was added, renamed or lost beyond the nine removed ornaments",
    not missing_objects and not extra_objects,
    "missing: %s; extra: %s" % (missing_objects[:10], extra_objects[:10]),
)

changed_objects = []
for name in sorted(expected_names):
    if name == PLINTH:
        continue
    obj = bpy.data.objects.get(name)
    row = baseline["objects"].get(name)
    if obj is None or row is None:
        changed_objects.append((name, "missing"))
        continue
    if matrix_rounded(obj) != row["matrix_world"]:
        changed_objects.append((name, "world transform"))
        continue
    if bool(obj.hide_render) != row["hide_render"] or bool(obj.hide_viewport) != row["hide_viewport"]:
        changed_objects.append((name, "visibility"))
        continue
    if obj.type == "MESH":
        if mesh_sha(obj) != row["mesh_sha"] or world_sha(obj) != row["world_sha"]:
            changed_objects.append((name, "mesh/world fingerprint"))
    elif obj.type == "CAMERA":
        signature = {
            "type": obj.data.type,
            "lens": obj.data.lens,
            "sensor_width": obj.data.sensor_width,
            "sensor_height": obj.data.sensor_height,
            "sensor_fit": obj.data.sensor_fit,
            "ortho_scale": obj.data.ortho_scale,
            "clip_start": obj.data.clip_start,
            "clip_end": obj.data.clip_end,
            "shift_x": obj.data.shift_x,
            "shift_y": obj.data.shift_y,
        }
        for key, value in signature.items():
            expected = row["camera"].get(key)
            if expected is None:
                continue
            if isinstance(expected, str):
                if str(value) != expected:
                    changed_objects.append((name, "camera %s" % key))
                    break
            elif abs(float(value) - float(expected)) > 1e-6:
                changed_objects.append((name, "camera %s" % key))
                break
    elif obj.type == "LIGHT":
        signature = {
            "type": obj.data.type,
            "energy": obj.data.energy,
            "color": list(obj.data.color),
            "shape": obj.data.shape,
            "size": obj.data.size,
            "use_shadow": obj.data.use_shadow,
        }
        for key, value in signature.items():
            expected = row["light"].get(key)
            if expected is None:
                continue
            if isinstance(expected, str):
                if str(value) != expected:
                    changed_objects.append((name, "light %s" % key))
                    break
            elif isinstance(expected, list):
                if any(abs(float(value[i]) - float(expected[i])) > 1e-6 for i in range(min(len(value), len(expected)))):
                    changed_objects.append((name, "light %s" % key))
                    break
            elif abs(float(value) - float(expected)) > 1e-6:
                changed_objects.append((name, "light %s" % key))
                break
    elif obj.type == "EMPTY":
        if obj.data is not None or row.get("data_name") is not None:
            changed_objects.append((name, "empty data"))
record(
    "pedestal, temporary context, cameras, lights and review geometry are unchanged",
    not changed_objects,
    "changed: %s" % (changed_objects[:10] if changed_objects else "none"),
)

collection_changes = []
for name, row in baseline["collections"].items():
    collection = bpy.data.collections.get(name)
    if collection is None:
        collection_changes.append((name, "missing"))
        continue
    if bool(collection.hide_render) != row["hide_render"] or bool(collection.hide_viewport) != row["hide_viewport"]:
        collection_changes.append((name, "visibility"))
        continue
    if name == C_FOUND:
        expected_objects = sorted(STRUCTURAL_FOUNDATION + ["Foundation | origin"])
        if sorted(obj.name for obj in collection.objects) != expected_objects:
            collection_changes.append((name, "foundation object list"))
    elif sorted(obj.name for obj in collection.objects) != row["objects"]:
        collection_changes.append((name, "object list"))
    if sorted(child.name for child in collection.children) != row["children"]:
        collection_changes.append((name, "child collections"))
record(
    "collections are unchanged except for the removed foundation ornaments",
    not collection_changes,
    "changes: %s" % (collection_changes[:10] if collection_changes else "none"),
)

scene_changes = []
for name, row in baseline["scenes"].items():
    scene = bpy.data.scenes.get(name)
    if scene is None:
        scene_changes.append((name, "missing"))
        continue
    values = {
        "camera": scene.camera.name if scene.camera else None,
        "engine": scene.render.engine,
        "resolution_x": scene.render.resolution_x,
        "resolution_y": scene.render.resolution_y,
        "resolution_percentage": scene.render.resolution_percentage,
        "samples": scene.cycles.samples if hasattr(scene, "cycles") else None,
        "use_denoising": scene.cycles.use_denoising if hasattr(scene, "cycles") else None,
        "view_transform": scene.view_settings.view_transform,
        "look": scene.view_settings.look,
        "exposure": scene.view_settings.exposure,
        "film_transparent": scene.render.film_transparent,
    }
    for key, expected in row.items():
        if values.get(key) != expected:
            scene_changes.append((name, key, values.get(key), expected))
record(
    "review and asset scene settings are unchanged",
    not scene_changes,
    "changes: %s" % (scene_changes[:10] if scene_changes else "none"),
)

record(
    "no temporary build objects remain in the file",
    not any(obj.name.startswith("TMP") for obj in bpy.data.objects),
    "total objects: %d" % len(bpy.data.objects),
)

# ---------------------------------------------------------------------------
# Counts, accounting and intersections
# ---------------------------------------------------------------------------
counts = {
    "total_objects": len(bpy.data.objects),
    "asset_mesh_objects": len(asset_objs),
    "foundation_mesh_objects": len(found),
    "pedestal_mesh_objects": len(ped),
    "asset_vertices": topology["vertices"],
    "asset_triangles": topology["triangles"],
    "foundation_vertices": sum(len(obj.data.vertices) for obj in found),
    "foundation_triangles": sum(len(obj.data.loop_triangles) for obj in found),
    "pedestal_vertices": sum(len(obj.data.vertices) for obj in ped),
    "pedestal_triangles": sum(len(obj.data.loop_triangles) for obj in ped),
    "plinth_vertices": len(plinth.data.vertices),
    "plinth_polygons": len(plinth.data.polygons),
    "plinth_triangles": len(plinth.data.loop_triangles),
}
record(
    "Stage 1.2 counts match the verified structural result",
    counts["total_objects"] == 108
    and counts["asset_mesh_objects"] == 37
    and counts["foundation_mesh_objects"] == 4
    and counts["pedestal_mesh_objects"] == 33
    and counts["asset_triangles"] == 59104
    and counts["asset_vertices"] == 30368
    and counts["foundation_triangles"] == 3948
    and counts["foundation_vertices"] == 1992
    and counts["plinth_triangles"] == 2188
    and counts["plinth_vertices"] == 1096,
    counts,
)
baseline_counts = baseline["counts"]
triangle_reduction = {
    "asset_total": baseline_counts["asset_triangles"] - counts["asset_triangles"],
    "foundation_total": baseline_counts["foundation_triangles"] - counts["foundation_triangles"],
    "pedestal_total": baseline_counts["pedestal_triangles"] - counts["pedestal_triangles"],
    "removed_ornaments": sum(row["triangles"] for row in build_report.get("removed_objects", [])),
    "plinth_cavity_and_caps": 3900 - counts["plinth_triangles"],
}
record(
    "triangle reduction is fully accounted for",
    triangle_reduction["asset_total"] == 18272
    and triangle_reduction["foundation_total"] == 18272
    and triangle_reduction["pedestal_total"] == 0
    and triangle_reduction["removed_ornaments"] == 16560
    and triangle_reduction["plinth_cavity_and_caps"] == 1712,
    triangle_reduction,
)
record(
    "vertex reduction is fully accounted for",
    baseline_counts["asset_vertices"] - counts["asset_vertices"] == 9720
    and baseline_counts["foundation_vertices"] - counts["foundation_vertices"] == 9720
    and baseline_counts["pedestal_vertices"] - counts["pedestal_vertices"] == 0
    and len(plinth.data.vertices) == 1096,
    {
        "asset_vertices": baseline_counts["asset_vertices"] - counts["asset_vertices"],
        "foundation_vertices": baseline_counts["foundation_vertices"] - counts["foundation_vertices"],
        "pedestal_vertices": baseline_counts["pedestal_vertices"] - counts["pedestal_vertices"],
    },
)
record(
    "foundation and pedestal bounds remain within the 2 mm tolerance",
    all(
        abs(bounds["foundation"][field][axis] - baseline["bounds"]["foundation"][field][axis]) <= 0.002
        and abs(bounds["pedestal"][field][axis] - baseline["bounds"]["pedestal"][field][axis]) <= 0.002
        for field in ("min", "max", "size")
        for axis in range(3)
    ),
    "foundation %s; pedestal %s" % (bounds["foundation"], bounds["pedestal"]),
)

bvhs = {
    "foundation": collection_bvh(C_FOUND),
    "pedestal": collection_bvh(C_PED),
    "armillary": collection_bvh(C_ARM),
    "mosaic": collection_bvh(C_MOS),
}
intersections = {}
for first, second in (
    ("foundation", "pedestal"),
    ("foundation", "mosaic"),
    ("pedestal", "armillary"),
    ("pedestal", "mosaic"),
    ("armillary", "mosaic"),
):
    pairs = bvhs[first].overlap(bvhs[second]) if bvhs[first] and bvhs[second] else []
    intersections["%s_vs_%s" % (first, second)] = len(pairs)
record(
    "intersections remain limited to the intended seating and spindle socket",
    intersections["foundation_vs_pedestal"] == 176
    and intersections["pedestal_vs_armillary"] == 248
    and intersections["foundation_vs_mosaic"] == 0
    and intersections["pedestal_vs_mosaic"] == 0
    and intersections["armillary_vs_mosaic"] == 0,
    intersections,
)

# ---------------------------------------------------------------------------
# Scene and export readiness
# ---------------------------------------------------------------------------
asset_scene = bpy.data.scenes.get("Meridian Nexus | Asset")
review_scene = bpy.data.scenes.get("Meridian Nexus | Review")
record(
    "asset and review scenes still exist",
    asset_scene is not None and review_scene is not None,
    "scenes: %s" % ", ".join(scene.name for scene in bpy.data.scenes),
)
if asset_scene is not None:
    asset_scene_children = {collection.name for collection in asset_scene.collection.children}
    record(
        "asset scene still exposes foundation and pedestal only",
        asset_scene_children == {C_FOUND, C_PED},
        "asset scene children: %s" % sorted(asset_scene_children),
    )
    record(
        "asset scene remains metric with unit scale 1.0",
        asset_scene.unit_settings.system == "METRIC"
        and abs(asset_scene.unit_settings.scale_length - 1.0) < 1e-9,
        "system=%s scale_length=%s"
        % (asset_scene.unit_settings.system, asset_scene.unit_settings.scale_length),
    )
record(
    "source compass collection remains hidden",
    coll(C_SOURCE).hide_render and coll(C_SOURCE).hide_viewport,
    "hide_render=%s hide_viewport=%s"
    % (coll(C_SOURCE).hide_render, coll(C_SOURCE).hide_viewport),
)

summary = {
    "file": bpy.data.filepath,
    "file_sha256": current_hash,
    "file_size_bytes": os.path.getsize(bpy.data.filepath) if os.path.isfile(bpy.data.filepath) else None,
    "blender_version": bpy.app.version_string,
    "baseline": {
        "path": BASELINE_PATH,
        "source_sha256": baseline.get("source_file_sha256"),
    },
    "sources": source_hashes,
    "object_count": len(bpy.data.objects),
    "material_count": len(bpy.data.materials),
    "asset_object_count": len(asset_objs),
    "asset_triangle_count": topology["triangles"],
    "asset_material_count": len(material_rows),
    "bounds": bounds,
    "origins": {
        key: [round(value, 6) for value in obj.matrix_world.translation]
        for key, obj in origins.items()
        if obj is not None
    },
    "attachments": {
        "pedestal_base_minus_foundation_top_m": round(seat, 6),
        "bearing_top_minus_spindle_base_m": round(overlap, 6),
    },
    "topology": topology,
    "uv_issues": uv_issues,
    "mesh_issues": mesh_issues,
    "materials": material_rows,
    "material_datablocks": len(bpy.data.materials),
    "counts": counts,
    "triangle_reduction": triangle_reduction,
    "intersections": intersections,
    "foundation": {
        "structural_meshes": sorted(obj.name for obj in found),
        "removed_ornaments": REMOVED_OBJECTS,
        "plinth_topology": {
            "boundary_edges": boundary,
            "non_manifold_edges": nonmanifold,
            "degenerate_faces": degenerate,
            "duplicate_faces": duplicate,
            "components": components,
            "inward_components": inward,
            "vertices": len(plinth.data.vertices),
            "polygons": len(plinth.data.polygons),
            "triangles": len(plinth.data.loop_triangles),
        },
        "plinth_uv": {
            "bounds_u": [round(min(uv_us), 6), round(max(uv_us), 6)],
            "bounds_v": [round(min(uv_vs), 6), round(max(uv_vs), 6)],
            "uv_area": round(uv_area, 6),
            "zero_area_faces": zero_uv,
        },
        "plinth_surface_rays": ray_rows,
        "residual_cavity_faces": residual_rows,
        "limestone_face_areas": face_area_rows,
        "cap_triangles": cap_rows,
        "silhouette": {
            "max_delta_m": round(profile_max_delta, 8),
            "outside_panel_max_delta_m": round(outside_max_delta, 8),
            "rows": profile_rows,
        },
        "brass_band_continuity": band_ray_rows,
        "bronze_keys": {
            "count": len(keys_infos),
            "angles_deg": [round(angle, 6) for angle in key_angles],
            "islands": keys_infos,
        },
    },
    "pedestal": {
        "mesh_status": pedestal_rows,
        "faces": face_rows,
        "decorated_faces": decorated_faces,
        "plain_faces": plain_faces,
        "emblems": {name: round(angle, 6) for name, angle in emblem_angles.items()},
        "bezels": {name: round(angle, 6) for name, angle in bezel_angles.items()},
        "border_islands_per_face": {str(key): value for key, value in border_groups.items()},
        "ribs": {
            "vertical_count": len(vertical_ribs),
            "foot_gusset_count": len(foot_gussets),
        },
        "duplicate_world_triangle_count": len(duplicate_triangles),
        "field_overlap_pairs": field_overlap,
        "coplanar_front_overlap_pairs": coplanar_overlaps,
    },
    "checks": checks,
    "passed": all(check["pass"] for check in checks),
}

with open(QA_PATH, "w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=2)

print("QA_JSON", QA_PATH)
print("QA_PASS", summary["passed"])
for check in checks:
    print(("PASS" if check["pass"] else "FAIL"), "-", check["check"], "-", check["detail"])
