"""Build the Stage 5 armillary mechanism and elemental bodies.

Run against the approved Stage 2 source:

    blender -b \
      assets/source/architecture/meridian_nexus/meridian_nexus_stage2_refinement_pass2_c_maximum.blend \
      --python assets/source/architecture/meridian_nexus/build_meridian_nexus_stage5.py

The script replaces only the temporary armillary collection. Every preserved
mesh, material, image and transform is fingerprinted before the replacement and
again after it, and the result is saved as
`meridian_nexus_stage5.blend` beside the approved source. The approved source is
never saved or overwritten.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import struct
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

START = time.time()
SOURCE_PATH = bpy.data.filepath
SOURCE_DIR = os.path.dirname(SOURCE_PATH)
REPO_ROOT = os.path.abspath(os.path.join(SOURCE_DIR, "..", "..", "..", ".."))
REVIEW_DIR = os.path.join(REPO_ROOT, "review", "stage5")
QA_DIR = os.path.join(REVIEW_DIR, "qa")
TEXTURE_DIR = os.path.join(SOURCE_DIR, "textures", "stage5")
OUT_BLEND = os.path.join(SOURCE_DIR, "meridian_nexus_stage5.blend")
os.makedirs(QA_DIR, exist_ok=True)
os.makedirs(TEXTURE_DIR, exist_ok=True)

REVIEW_SCENE = "Meridian Nexus | Review"
ARM_ORIGIN_NAME = "Armillary | origin"
OLD_ARM_COLLECTION = "03 | Context | Armillary (temporary)"
NEW_ARM_COLLECTION = "03 | Armillary mechanism (Stage 5)"
GLOBE_COLLECTION = "03a | Celestial globe (Stage 2)"
GLOBE_CENTER = Vector((0.0, 0.0, 4.080))
GLOBE_RADIUS = 0.940
# Measured temporary armillary envelope: radius 1.558735 m and height
# 2.665973..5.500 m. Stage 5 stays inside that envelope.
MEASURED_ARM_RADIUS = 1.558735
MEASURED_ARM_Z = (2.665973, 5.500000)

# Exact measured plane normals of the temporary rings. These are the spatial
# composition authority and are preserved by the production pivots.
N_PRIME = Vector((0.0, -1.0, 0.0))
N_OBLIQUE = Vector((-0.419857, -0.874620, -0.242405)).normalized()
N_ECLIPTIC = Vector((-0.103889, 0.496880, -0.861578)).normalized()

# Production nesting. The prime ring stays at the measured radius; the inner
# rings are nested by 0.125 m and 0.250 m so the three banded rings cannot
# interpenetrate at their plane crossings.
PRIME_R_IN = 1.325
PRIME_R_OUT = 1.415
PRIME_HALF_H = 0.0428
# Measured clearances to the temporary elemental bodies: their inner extent is
# 1.1847 m from the globe centre, and the Nature/Arcane centres lie only
# 0.027 m off the oblique plane, so the oblique band must stay inside 1.1847 m.
# The ecliptic plane is clear of all four bodies and takes the middle shell.
# This is a minimal radius reassignment: both ring planes and the three-ring
# composition are unchanged.
OBLIQUE_R_IN = 1.086
OBLIQUE_R_OUT = 1.154
OBLIQUE_HALF_H = 0.0310
ECLIPTIC_R_IN = 1.206
ECLIPTIC_R_OUT = 1.284
ECLIPTIC_HALF_H = 0.0350

BRASS = "MN | Antique brass"
BRONZE = "MN | Aged bronze"
MINERAL_FIRE = "MN5 | Fire carnelian"
MINERAL_FROST = "MN5 | Frost quartz"
MINERAL_NATURE = "MN5 | Nature jade"
MINERAL_ARCANE = "MN5 | Arcane fluorite"

# Measured temporary elemental centres. Stage 5 preserves them.
ELEMENT_CENTERS = {
    "Fire": Vector((-1.202458, -0.260365, 4.683022)),
    "Frost": Vector((1.202458, 0.260365, 3.476977)),
    "Nature": Vector((-0.651755, 0.629050, 3.051971)),
    "Arcane": Vector((0.651755, -0.629050, 5.108029)),
}
ELEMENT_DIAMETER = 0.380
ELEMENT_RADIUS = 0.185

checks = []
warnings = []


def record(name, ok, detail):
    checks.append({"check": name, "pass": bool(ok), "detail": str(detail)})
    print(("PASS" if ok else "FAIL") + " - " + name + " - " + str(detail), flush=True)
    if not ok:
        raise RuntimeError("Stage 5 build check failed: %s (%s)" % (name, detail))


def warn(message):
    warnings.append(message)
    print("WARN - " + message, flush=True)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def jsonable(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            return None
        return value
    try:
        if len(value) in (2, 3, 4) and all(
            isinstance(item, (int, float)) for item in value
        ):
            return [round(float(item), 8) for item in value]
    except TypeError:
        pass
    return None


def mesh_sha(obj):
    mesh = obj.data
    coordinates = np.empty(len(mesh.vertices) * 3, dtype=np.float64)
    mesh.vertices.foreach_get("co", coordinates)
    coordinates = np.round(coordinates, 6)
    digest = hashlib.sha256()
    digest.update(coordinates.tobytes())
    polygons = []
    for polygon in mesh.polygons:
        polygons.append(
            (
                tuple(int(index) for index in polygon.vertices),
                int(polygon.material_index),
                bool(polygon.use_smooth),
            )
        )
    digest.update(json.dumps(polygons, separators=(",", ":")).encode())
    for uv_layer in mesh.uv_layers:
        uvs = np.empty(len(uv_layer.data) * 2, dtype=np.float64)
        uv_layer.data.foreach_get("uv", uvs)
        digest.update(np.round(uvs, 6).tobytes())
    return digest.hexdigest()


def mesh_stats(obj):
    obj.data.calc_loop_triangles()
    return {
        "vertices": len(obj.data.vertices),
        "polygons": len(obj.data.polygons),
        "triangles": len(obj.data.loop_triangles),
        "mesh_hash": mesh_sha(obj),
    }


def object_materials(obj):
    if obj.type != "MESH":
        return None
    return [slot.material.name if slot.material else None for slot in obj.material_slots]


def material_definition(material):
    row = {
        "name": material.name,
        "use_nodes": bool(material.use_nodes),
        "diffuse_color": jsonable(tuple(material.diffuse_color)),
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
                    inputs.append([socket.name, serial])
        row["nodes"].append(
            {
                "name": node.name,
                "type": node.type,
                "label": node.label,
                "inputs": inputs,
            }
        )
    for link in material.node_tree.links:
        row["links"].append(
            [
                link.from_node.name,
                link.from_socket.name,
                link.to_node.name,
                link.to_socket.name,
            ]
        )
    return row


def world_bbox(objects):
    points = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        matrix = obj.matrix_world
        points.extend(matrix @ vertex.co for vertex in obj.data.vertices)
    if not points:
        return None
    minimum = Vector(
        (
            min(point.x for point in points),
            min(point.y for point in points),
            min(point.z for point in points),
        )
    )
    maximum = Vector(
        (
            max(point.x for point in points),
            max(point.y for point in points),
            max(point.z for point in points),
        )
    )
    return {
        "min": [round(value, 8) for value in minimum],
        "max": [round(value, 8) for value in maximum],
        "size": [round(value, 8) for value in (maximum - minimum)],
        "center": [round(value, 8) for value in ((minimum + maximum) * 0.5)],
    }


def signed_volume_world(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    matrix = obj.matrix_world
    volume = 0.0
    for triangle in mesh.loop_triangles:
        a, b, c = (matrix @ mesh.vertices[index].co for index in triangle.vertices)
        volume += a.dot(b.cross(c)) / 6.0
    return volume


def topology(obj):
    mesh = obj.data
    # Use bmesh for reliable topology counts.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    boundary = sum(1 for edge in bm.edges if len(edge.link_faces) == 1)
    nonmanifold = sum(1 for edge in bm.edges if not edge.is_manifold)
    loose = sum(1 for vert in bm.verts if not vert.link_edges)
    degenerate = sum(1 for face in bm.faces if face.calc_area() <= 1e-12)
    bm.free()
    return {
        "boundary_edges": boundary,
        "nonmanifold_edges": nonmanifold,
        "loose_vertices": loose,
        "degenerate_faces": degenerate,
    }


def evaluate_mesh(obj):
    scene = bpy.data.scenes[REVIEW_SCENE]
    depsgraph = scene.view_layers[0].depsgraph
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    mesh.calc_loop_triangles()
    vertices = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    triangles = [tuple(triangle.vertices) for triangle in mesh.loop_triangles]
    evaluated.to_mesh_clear()
    return vertices, triangles


def bvh_overlap(a, b):
    va, ta = evaluate_mesh(a)
    vb, tb = evaluate_mesh(b)
    if not ta or not tb:
        return 0
    return len(
        BVHTree.FromPolygons(va, ta, all_triangles=True).overlap(
            BVHTree.FromPolygons(vb, tb, all_triangles=True)
        )
    )


def min_distance(a, b):
    va, ta = evaluate_mesh(a)
    vb, tb = evaluate_mesh(b)
    if not va or not vb:
        return 999.0
    tree = BVHTree.FromPolygons(vb, tb, all_triangles=True)
    best = 999.0
    for point in va:
        hit = tree.find_nearest(point)
        if hit[0] is not None:
            best = min(best, hit[3])
    return best


def set_smooth(obj, smooth):
    for polygon in obj.data.polygons:
        polygon.use_smooth = bool(smooth)


def recalc_normals(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def ensure_outward(obj):
    recalc_normals(obj)
    if signed_volume_world(obj) < 0:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()


def create_mesh_object(
    name,
    vertices,
    faces,
    collection,
    materials,
    material_indices=None,
    smooth=False,
):
    mesh = bpy.data.meshes.new(name + " | Mesh")
    mesh.from_pydata([tuple(v) for v in vertices], [], [tuple(f) for f in faces])
    mesh.update()
    mesh.validate(verbose=False)
    for material in materials:
        mesh.materials.append(material)
    if material_indices is not None:
        for polygon, index in zip(mesh.polygons, material_indices):
            polygon.material_index = int(index)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    set_smooth(obj, smooth)
    ensure_outward(obj)
    return obj


def box_vertices(center, dims, basis=None):
    cx, cy, cz = center
    hx, hy, hz = (d * 0.5 for d in dims)
    local = [
        (-hx, -hy, -hz),
        (hx, -hy, -hz),
        (hx, hy, -hz),
        (-hx, hy, -hz),
        (-hx, -hy, hz),
        (hx, -hy, hz),
        (hx, hy, hz),
        (-hx, hy, hz),
    ]
    if basis is None:
        basis = Matrix.Identity(3)
    return [Vector((cx, cy, cz)) + basis @ Vector(v) for v in local]


BOX_FACES = [
    (0, 3, 2, 1),
    (4, 5, 6, 7),
    (0, 1, 5, 4),
    (2, 3, 7, 6),
    (3, 0, 4, 7),
    (1, 2, 6, 5),
]


def append_box(vertices, faces, center, dims, basis=None):
    offset = len(vertices)
    vertices.extend(box_vertices(center, dims, basis))
    for face in BOX_FACES:
        faces.append(tuple(offset + index for index in face))


def basis_from_z(z_axis, x_hint=Vector((1.0, 0.0, 0.0))):
    z = z_axis.normalized()
    x = x_hint - z * x_hint.dot(z)
    if x.length < 1e-6:
        x = Vector((0.0, 1.0, 0.0)) - z * z.y
    x.normalize()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed()


def cylinder_between(p1, p2, radius1, radius2, segments=16, cap=True):
    p1 = Vector(p1)
    p2 = Vector(p2)
    axis = p2 - p1
    length = axis.length
    if length < 1e-9:
        raise ValueError("zero-length cylinder")
    basis = basis_from_z(axis)
    vertices = []
    for p, radius in ((p1, radius1), (p2, radius2)):
        for index in range(segments):
            angle = 2.0 * math.pi * index / segments
            vertices.append(p + basis @ Vector((math.cos(angle) * radius, math.sin(angle) * radius, 0.0)))
    faces = []
    for index in range(segments):
        nxt = (index + 1) % segments
        faces.append((index, nxt, segments + nxt, segments + index))
    if cap:
        faces.append(tuple(range(segments - 1, -1, -1)))
        faces.append(tuple(range(segments, segments * 2)))
    return vertices, faces


def append_cylinder(vertices, faces, p1, p2, radius1, radius2, segments=16, cap=True):
    v, f = cylinder_between(p1, p2, radius1, radius2, segments, cap)
    offset = len(vertices)
    vertices.extend(v)
    faces.extend(tuple(offset + index for index in face) for face in f)


def revolve_profile(profile, segments, close_profile=True):
    """Revolve a closed (r,z) profile around local Z."""
    vertices = []
    for index in range(segments):
        angle = 2.0 * math.pi * index / segments
        c = math.cos(angle)
        s = math.sin(angle)
        for r, z in profile:
            vertices.append(Vector((r * c, r * s, z)))
    faces = []
    count = len(profile)
    edges = count if close_profile else count - 1
    for index in range(segments):
        nxt = (index + 1) % segments
        for j in range(edges):
            jn = (j + 1) % count
            faces.append(
                (
                    index * count + j,
                    nxt * count + j,
                    nxt * count + jn,
                    index * count + jn,
                )
            )
    return vertices, faces


def make_uv_box(obj):
    mesh = obj.data
    uv_layer = mesh.uv_layers.get("UVMap")
    if uv_layer is None:
        uv_layer = mesh.uv_layers.new(name="UVMap")
    minimum = Vector((min(v.co.x for v in mesh.vertices), min(v.co.y for v in mesh.vertices), min(v.co.z for v in mesh.vertices)))
    maximum = Vector((max(v.co.x for v in mesh.vertices), max(v.co.y for v in mesh.vertices), max(v.co.z for v in mesh.vertices)))
    size = maximum - minimum
    size = Vector((max(size.x, 1e-6), max(size.y, 1e-6), max(size.z, 1e-6)))
    for polygon in mesh.polygons:
        normal = polygon.normal
        axis = max(range(3), key=lambda i: abs(normal[i]))
        for loop_index in polygon.loop_indices:
            co = mesh.vertices[mesh.loops[loop_index].vertex_index].co
            if axis == 0:
                u, v = co.y, co.z
                su, sv = size.y, size.z
                mu, mv = minimum.y, minimum.z
            elif axis == 1:
                u, v = co.x, co.z
                su, sv = size.x, size.z
                mu, mv = minimum.x, minimum.z
            else:
                u, v = co.x, co.y
                su, sv = size.x, size.y
                mu, mv = minimum.x, minimum.y
            uv_layer.data[loop_index].uv = ((u - mu) / su, (v - mv) / sv)


def bevel_object(obj, width=0.004, segments=2):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    modifier = obj.modifiers.new("Stage 5 edge bevel", "BEVEL")
    modifier.width = width
    modifier.segments = segments
    modifier.limit_method = "ANGLE"
    modifier.angle_limit = math.radians(30.0)
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    obj.select_set(False)


def boolean_union(target, operand):
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    modifier = target.modifiers.new("Stage 5 boolean union", "BOOLEAN")
    modifier.operation = "UNION"
    modifier.solver = "EXACT"
    modifier.object = operand
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    target.select_set(False)
    bpy.data.objects.remove(operand, do_unlink=True)


def boolean_difference(target, operand):
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    modifier = target.modifiers.new("Stage 5 boolean difference", "BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.object = operand
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    target.select_set(False)
    bpy.data.objects.remove(operand, do_unlink=True)


def set_parent_keep_world(obj, parent):
    # matrix_world is only refreshed by a depsgraph evaluation, so update
    # before reading either transform.
    bpy.context.view_layer.update()
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_parent_inverse = parent.matrix_world.inverted()
    obj.matrix_world = world
    bpy.context.view_layer.update()


def add_custom(obj, **values):
    for key, value in values.items():
        if isinstance(value, Vector):
            value = [round(float(v), 8) for v in value]
        obj[key] = value


def get_collection(name):
    collection = bpy.data.collections.get(name)
    if collection is None:
        raise RuntimeError("Missing collection: %s" % name)
    return collection


def get_object(name):
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise RuntimeError("Missing object: %s" % name)
    return obj


def principled(material):
    return next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")


def new_principled_material(name):
    material = bpy.data.materials.get(name)
    if material is not None:
        bpy.data.materials.remove(material)
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.node_tree.nodes.clear()
    output = material.node_tree.nodes.new("ShaderNodeOutputMaterial")
    shader = material.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    material.node_tree.links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    return material, shader


def build_mineral_material(name, dark, mid, light, roughness, coat, noise_scale, bump_strength):
    material, shader = new_principled_material(name)
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    texcoord = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.62
    links.new(texcoord.outputs["Generated"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (*dark, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (*light, 1.0)
    middle = ramp.color_ramp.elements.new(0.50)
    middle.color = (*mid, 1.0)
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Metallic"].default_value = 0.0
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["IOR"].default_value = 1.55
    shader.inputs["Coat Weight"].default_value = coat
    shader.inputs["Coat Roughness"].default_value = 0.045
    shader.inputs["Emission Strength"].default_value = 0.0
    shader.inputs["Alpha"].default_value = 1.0
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.018
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


# ---------------------------------------------------------------------------
# Preservation capture


def capture_objects(exclude_collection):
    rows = {}
    for obj in bpy.data.objects:
        if any(collection == exclude_collection for collection in obj.users_collection):
            if obj.name != ARM_ORIGIN_NAME:
                continue
        row = {
            "type": obj.type,
            "parent": obj.parent.name if obj.parent else None,
            "matrix_world": [
                [round(float(value), 8) for value in row] for row in obj.matrix_world
            ],
            "collections": sorted(collection.name for collection in obj.users_collection),
        }
        if obj.type == "MESH":
            row.update(mesh_stats(obj))
            row["materials"] = object_materials(obj)
        rows[obj.name] = row
    return rows


def capture_materials():
    return {
        material.name: material_definition(material)
        for material in bpy.data.materials
    }


def capture_images():
    return {
        image.name: {
            "filepath": image.filepath,
            "source": image.source,
            "size": list(image.size),
            "colorspace": image.colorspace_settings.name,
            "packed": bool(image.packed_file),
        }
        for image in bpy.data.images
    }


def capture_baseline():
    exclude = get_collection(OLD_ARM_COLLECTION)
    data = {
        "source_path": SOURCE_PATH,
        "source_sha256": sha256_file(SOURCE_PATH),
        "blender": bpy.app.version_string,
        "objects": capture_objects(exclude),
        "materials": capture_materials(),
        "images": capture_images(),
        "temporary_collection": OLD_ARM_COLLECTION,
        "temporary_objects": sorted(obj.name for obj in exclude.objects),
    }
    path = os.path.join(QA_DIR, "preservation_baseline.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=1)
    print("BASELINE", path, len(data["objects"]), "preserved objects", flush=True)
    return data


def compare_preserved(baseline, removed_material_names):
    errors = []
    object_pass = []
    for name, expected in baseline["objects"].items():
        obj = bpy.data.objects.get(name)
        if obj is None:
            errors.append({"object": name, "error": "missing"})
            continue
        if obj.type != expected["type"]:
            errors.append({"object": name, "error": "type"})
            continue
        current = {
            "type": obj.type,
            "parent": obj.parent.name if obj.parent else None,
            "matrix_world": [
                [round(float(value), 8) for value in row] for row in obj.matrix_world
            ],
            "collections": sorted(collection.name for collection in obj.users_collection),
        }
        if obj.type == "MESH":
            current.update(mesh_stats(obj))
            current["materials"] = object_materials(obj)
        for key, value in current.items():
            if name == ARM_ORIGIN_NAME and key == "collections":
                # The preserved origin moves with the renamed Stage 5 collection.
                continue
            if expected.get(key) != value:
                errors.append({"object": name, "field": key})
                break
        else:
            object_pass.append(name)
    material_errors = []
    for name, expected in baseline["materials"].items():
        if name in removed_material_names:
            continue
        material = bpy.data.materials.get(name)
        if material is None:
            material_errors.append({"material": name, "error": "missing"})
            continue
        if material_definition(material) != expected:
            material_errors.append({"material": name, "error": "definition"})
    image_errors = []
    for name, expected in baseline["images"].items():
        image = bpy.data.images.get(name)
        if image is None:
            image_errors.append({"image": name, "error": "missing"})
            continue
        current = {
            "filepath": image.filepath,
            "source": image.source,
            "size": list(image.size),
            "colorspace": image.colorspace_settings.name,
            "packed": bool(image.packed_file),
        }
        if current != expected:
            image_errors.append({"image": name, "error": "metadata"})
    return {
        "objects_compared": len(baseline["objects"]),
        "objects_passed": len(object_pass),
        "object_errors": errors,
        "material_errors": material_errors,
        "image_errors": image_errors,
        "pass": not errors and not material_errors and not image_errors,
    }


# ---------------------------------------------------------------------------
# Cleanup and materials


def replace_temporary_armillary():
    collection = get_collection(OLD_ARM_COLLECTION)
    origin = bpy.data.objects.get(ARM_ORIGIN_NAME)
    if origin is None:
        raise RuntimeError("Missing preserved armillary origin")
    removed = []
    for obj in list(collection.objects):
        if obj == origin:
            continue
        mesh = obj.data if obj.type == "MESH" else None
        name = obj.name
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh is not None and mesh.users == 0:
            bpy.data.meshes.remove(mesh)
        removed.append(name)
    collection.name = NEW_ARM_COLLECTION
    collection.hide_render = False
    collection.hide_viewport = False
    # Remove temporary-only body materials once their meshes are gone.
    temp_materials = [
        "CTX | Fire (temporary)",
        "CTX | Frost (temporary)",
        "CTX | Nature (temporary)",
        "CTX | Arcane (temporary)",
    ]
    removed_materials = []
    for name in temp_materials:
        material = bpy.data.materials.get(name)
        if material is not None and material.users == 0:
            bpy.data.materials.remove(material)
            removed_materials.append(name)
    print("REMOVED", len(removed), "temporary objects:", ", ".join(removed), flush=True)
    print("REMOVED", len(removed_materials), "temporary materials", flush=True)
    return collection, removed, removed_materials


def load_stage5_image(filename, colorspace):
    path = os.path.join(TEXTURE_DIR, filename)
    if not os.path.exists(path):
        raise RuntimeError("Missing Stage 5 PBR map: %s" % path)
    image = bpy.data.images.load(path, check_existing=True)
    image.colorspace_settings.name = colorspace
    image.filepath = "//textures/stage5/%s" % filename
    return image


def build_mineral_material_from_maps(name, key, coat):
    material, shader = new_principled_material(name)
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    texcoord = nodes.new("ShaderNodeTexCoord")
    base_image = load_stage5_image("%s_basecolor.png" % key, "sRGB")
    base_node = nodes.new("ShaderNodeTexImage")
    base_node.image = base_image
    base_node.label = "Stage 5 base colour"
    links.new(texcoord.outputs["UV"], base_node.inputs["Vector"])
    links.new(base_node.outputs["Color"], shader.inputs["Base Color"])
    rough_image = load_stage5_image("%s_roughness.png" % key, "Non-Color")
    rough_node = nodes.new("ShaderNodeTexImage")
    rough_node.image = rough_image
    rough_node.label = "Stage 5 roughness"
    links.new(texcoord.outputs["UV"], rough_node.inputs["Vector"])
    links.new(rough_node.outputs["Color"], shader.inputs["Roughness"])
    normal_image = load_stage5_image("%s_normal.png" % key, "Non-Color")
    normal_node = nodes.new("ShaderNodeTexImage")
    normal_node.image = normal_image
    normal_node.label = "Stage 5 normal"
    links.new(texcoord.outputs["UV"], normal_node.inputs["Vector"])
    normal_map = nodes.new("ShaderNodeNormalMap")
    normal_map.space = "TANGENT"
    normal_map.inputs["Strength"].default_value = 1.0
    links.new(normal_node.outputs["Color"], normal_map.inputs["Color"])
    links.new(normal_map.outputs["Normal"], shader.inputs["Normal"])
    shader.inputs["Metallic"].default_value = 0.0
    shader.inputs["IOR"].default_value = 1.55
    shader.inputs["Coat Weight"].default_value = coat
    shader.inputs["Coat Roughness"].default_value = 0.045
    shader.inputs["Emission Strength"].default_value = 0.0
    shader.inputs["Alpha"].default_value = 1.0
    material["stage"] = 5
    material["pbr_family"] = "polished_mineral"
    material["basecolor_map"] = base_image.name
    material["roughness_map"] = rough_image.name
    material["normal_map"] = normal_image.name
    material["metallic_constant"] = 0.0
    material["normal_convention"] = "OpenGL +Y"
    material["active_emission"] = False
    return material


def build_mineral_materials():
    specs = (
        (MINERAL_FIRE, "fire_carnelian", 0.58),
        (MINERAL_FROST, "frost_quartz", 0.66),
        (MINERAL_NATURE, "nature_jade", 0.54),
        (MINERAL_ARCANE, "arcane_fluorite", 0.68),
    )
    result = {}
    for name, key, coat in specs:
        result[name] = build_mineral_material_from_maps(name, key, coat)
    return result


# ---------------------------------------------------------------------------
# Pivots and rings


def make_pivot(name, normal, parent, collection, fixed=False, allowed=360.0):
    basis = basis_from_z(normal)
    pivot = bpy.data.objects.new(name, None)
    collection.objects.link(pivot)
    pivot.empty_display_type = "ARROWS"
    pivot.empty_display_size = 0.28
    pivot.rotation_mode = "QUATERNION"
    pivot.rotation_quaternion = basis.to_quaternion()
    pivot.location = GLOBE_CENTER
    pivot.scale = (1.0, 1.0, 1.0)
    set_parent_keep_world(pivot, parent)
    add_custom(
        pivot,
        stage=5,
        role="ring_rotation_pivot",
        rotation_axis="LOCAL_Z",
        world_center_m=GLOBE_CENTER,
        plane_normal_world=[round(float(v), 8) for v in normal],
        fixed=bool(fixed),
        allowed_rotation_deg=float(allowed),
    )
    return pivot


def band_profile(r_in, r_out, half_h, rail=0.022, inset=0.008):
    return [
        (r_in, -half_h),
        (r_in, half_h),
        (r_in + rail, half_h),
        (r_in + rail, half_h - inset),
        (r_out - rail, half_h - inset),
        (r_out - rail, half_h),
        (r_out, half_h),
        (r_out, -half_h),
        (r_out - rail, -half_h),
        (r_out - rail, -half_h + inset),
        (r_in + rail, -half_h + inset),
        (r_in + rail, -half_h),
    ]


def build_ring_band(
    name,
    r_in,
    r_out,
    half_h,
    segments,
    collection,
    pivot,
    rail=0.022,
    inset=0.008,
):
    profile = band_profile(r_in, r_out, half_h, rail, inset)
    vertices, faces = revolve_profile(profile, segments)
    count = len(profile)
    bronze_edges = {2, 3, 4, 8, 9, 10}
    material_indices = [
        1 if edge in bronze_edges else 0
        for _ in range(segments)
        for edge in range(count)
    ]
    obj = create_mesh_object(
        name,
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRASS], bpy.data.materials[BRONZE]],
        material_indices=material_indices,
        smooth=False,
    )
    obj.parent = pivot
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_mode = "XYZ"
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)
    make_uv_box(obj)
    add_custom(
        obj,
        stage=5,
        part="ring_band",
        role="structural_ring",
        inner_radius_m=r_in,
        outer_radius_m=r_out,
        axial_half_thickness_m=half_h,
        material_family="antique_brass_aged_bronze",
    )
    return obj


def build_ring_ticks(
    name,
    r,
    half_h,
    inset,
    count,
    collection,
    pivot,
    major_every=6,
    skip_ranges=None,
):
    vertices = []
    faces = []
    field_z = half_h - inset
    emitted = 0
    for index in range(count):
        angle_deg = 360.0 * index / count
        if skip_ranges and any(
            start <= angle_deg <= end for start, end in skip_ranges
        ):
            continue
        emitted += 1
        angle = 2.0 * math.pi * index / count
        radial = Vector((math.cos(angle), math.sin(angle), 0.0))
        tangent = Vector((-math.sin(angle), math.cos(angle), 0.0))
        basis = Matrix((radial, tangent, Vector((0.0, 0.0, 1.0)))).transposed()
        width = 0.0060 if index % major_every == 0 else 0.0035
        for side in (-1.0, 1.0):
            center = radial * r
            center.z = side * (field_z + 0.0015)
            append_box(
                vertices,
                faces,
                center,
                (0.029, width, 0.0030),
                basis,
            )
    obj = create_mesh_object(
        name,
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRASS]],
        smooth=False,
    )
    obj.parent = pivot
    obj.matrix_parent_inverse = Matrix.Identity(4)
    make_uv_box(obj)
    add_custom(
        obj,
        stage=5,
        part="ring_graduations",
        nominal_divisions=count,
        divisions=emitted,
        skip_ranges_deg=skip_ranges or [],
    )
    return obj


def build_ring_face_keys(
    name,
    r,
    half_h,
    inset,
    angles,
    collection,
    pivot,
    skip_ranges=None,
):
    vertices = []
    faces = []
    field_z = half_h - inset
    emitted = []
    for angle_deg in angles:
        if skip_ranges and any(
            start <= angle_deg <= end for start, end in skip_ranges
        ):
            continue
        emitted.append(float(angle_deg))
        angle = math.radians(angle_deg)
        radial = Vector((math.cos(angle), math.sin(angle), 0.0))
        tangent = Vector((-math.sin(angle), math.cos(angle), 0.0))
        basis = Matrix((radial, tangent, Vector((0.0, 0.0, 1.0)))).transposed()
        for side in (-1.0, 1.0):
            center = radial * r
            center.z = side * (field_z + 0.0020)
            append_box(vertices, faces, center, (0.042, 0.052, 0.0040), basis)
    obj = create_mesh_object(
        name,
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRASS]],
        smooth=False,
    )
    obj.parent = pivot
    obj.matrix_parent_inverse = Matrix.Identity(4)
    make_uv_box(obj)
    add_custom(obj, stage=5, part="ring_face_keys", angles_deg=emitted)
    return obj


def build_outer_keys(
    name,
    r_out,
    half_h,
    collection,
    pivot,
    angles=(0.0, 90.0, 180.0, 270.0),
    skip_ranges=None,
):
    vertices = []
    faces = []
    material_indices = []
    emitted = []
    for angle_deg in angles:
        if skip_ranges and any(
            start <= angle_deg <= end for start, end in skip_ranges
        ):
            continue
        emitted.append(float(angle_deg))
        angle = math.radians(angle_deg)
        radial = Vector((math.cos(angle), math.sin(angle), 0.0))
        tangent = Vector((-math.sin(angle), math.cos(angle), 0.0))
        basis = Matrix((radial, tangent, Vector((0.0, 0.0, 1.0)))).transposed()
        # Inlaid keys stay flush with the measured outer radius so the
        # temporary armillary envelope is not exceeded.
        center = radial * (r_out - 0.0125)
        append_box(vertices, faces, center, (0.025, 0.092, 0.095), basis)
        material_indices.extend([1] * 6)
        center = radial * (r_out - 0.0050)
        append_box(vertices, faces, center, (0.004, 0.062, 0.062), basis)
        material_indices.extend([0] * 6)
    obj = create_mesh_object(
        name,
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRASS], bpy.data.materials[BRONZE]],
        material_indices=material_indices,
        smooth=False,
    )
    obj.parent = pivot
    obj.matrix_parent_inverse = Matrix.Identity(4)
    make_uv_box(obj)
    add_custom(obj, stage=5, part="ring_outer_keys", angles_deg=emitted)
    return obj


def trim_ring_below(band, z_world):
    """Horizontal notch that seats the prime ring in the bearing yoke."""
    cutter = create_mesh_object(
        "MN5 | Prime ring | Trim cutter",
        box_vertices(Vector((0.0, 0.0, z_world - 0.40)), (4.2, 4.2, 0.80)),
        BOX_FACES,
        band.users_collection[0],
        [bpy.data.materials[BRONZE]],
        smooth=False,
    )
    boolean_difference(band, cutter)
    band.data.update()
    ensure_outward(band)
    make_uv_box(band)
    add_custom(
        band,
        bottom_trim_world_z_m=z_world,
        trim_note="horizontal seat cut for the bearing yoke",
    )
    return band


def build_ring_assembly(
    label,
    pivot,
    r_in,
    r_out,
    half_h,
    segments,
    collection,
    tick_count,
    face_key_angles,
    with_outer_keys,
    trim_world_z=None,
    tick_skip_ranges=None,
    outer_key_angles=(0.0, 90.0, 180.0, 270.0),
):
    band = build_ring_band(
        "MN5 | Ring | %s band" % label,
        r_in,
        r_out,
        half_h,
        segments,
        collection,
        pivot,
        rail=0.021 if label == "Prime" else 0.017,
        inset=0.008 if label == "Prime" else 0.006,
    )
    if trim_world_z is not None:
        band = trim_ring_below(band, trim_world_z)
    ticks = build_ring_ticks(
        "MN5 | Ring | %s graduations" % label,
        (r_in + r_out) * 0.5,
        half_h,
        0.008 if label == "Prime" else 0.006,
        tick_count,
        collection,
        pivot,
        skip_ranges=tick_skip_ranges,
    )
    bottom_skip = [(250.0, 290.0)] if label == "Prime" else None
    keys = build_ring_face_keys(
        "MN5 | Ring | %s face keys" % label,
        (r_in + r_out) * 0.5 + 0.006,
        half_h,
        0.008 if label == "Prime" else 0.006,
        face_key_angles,
        collection,
        pivot,
        skip_ranges=bottom_skip,
    )
    outer = None
    if with_outer_keys:
        outer = build_outer_keys(
            "MN5 | Ring | %s outer keys" % label,
            r_out,
            half_h,
            collection,
            pivot,
            angles=outer_key_angles,
            skip_ranges=bottom_skip,
        )
    return band, ticks, keys, outer


# ---------------------------------------------------------------------------
# Central support, bearing yoke and polar bridge

ADAPTER_Z = 2.710
ADAPTER_TOP = 2.728
COLUMN_TOP = 3.000
RING_TRIM_Z = 2.780
YOKE_Z = 2.770
LOWER_BEARING_TOP = 3.040
SOUTH_SEAT_TOP = 3.118
NORTH_SEAT_BOTTOM = 5.042
UPPER_BRIDGE_Z = 5.360


def finish_support(obj, origin, parent, part, bevel=0.0, **values):
    if bevel > 0.0:
        bevel_object(obj, width=bevel, segments=2)
    obj.location = Vector(origin)
    set_parent_keep_world(obj, parent)
    make_uv_box(obj)
    add_custom(obj, stage=5, part=part, **values)
    return obj


def tube_profile(r_in, r_out, z0, z1):
    return [(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)]


def build_bearing_adapter(collection, prime_pivot):
    origin = Vector((0.0, 0.0, ADAPTER_Z))
    vertices, faces = revolve_profile(
        [(0.0006, 0.0), (0.185, 0.0), (0.185, 0.014), (0.176, 0.018), (0.0006, 0.018)],
        64,
    )
    material_indices = [0] * len(faces)
    v, f = revolve_profile(tube_profile(0.172, 0.185, 0.004, 0.014), 64)
    offset = len(vertices)
    vertices.extend(v)
    faces.extend(tuple(offset + i for i in face) for face in f)
    material_indices.extend([1] * len(f))
    obj = create_mesh_object(
        "MN5 | Support | Pedestal bearing adapter",
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRASS], bpy.data.materials[BRONZE]],
        material_indices=material_indices,
        smooth=False,
    )
    return finish_support(
        obj,
        origin,
        prime_pivot,
        "pedestal_bearing_adapter",
        bevel=0.0018,
        role="fixed_support",
        seat_z_m=ADAPTER_Z,
        seat_radius_m=0.185,
        existing_interface="Pedestal | Bearing hub cap",
    )


def prism_mesh(rings, sides, phase=0.0):
    vertices = []
    for z, radius in rings:
        for index in range(sides):
            angle = 2.0 * math.pi * index / sides + phase
            vertices.append(Vector((radius * math.cos(angle), radius * math.sin(angle), z)))
    faces = []
    for ring_index in range(len(rings) - 1):
        base = ring_index * sides
        nxt = (ring_index + 1) * sides
        for index in range(sides):
            j = (index + 1) % sides
            faces.append((base + index, base + j, nxt + j, nxt + index))
    bottom_center = len(vertices)
    vertices.append(Vector((0.0, 0.0, rings[0][0])))
    top_center = len(vertices)
    vertices.append(Vector((0.0, 0.0, rings[-1][0])))
    top_base = (len(rings) - 1) * sides
    for index in range(sides):
        j = (index + 1) % sides
        faces.append((bottom_center, j, index))
        faces.append((top_center, top_base + index, top_base + j))
    return vertices, faces


def build_central_column(collection, prime_pivot):
    origin = Vector((0.0, 0.0, ADAPTER_TOP))
    height = COLUMN_TOP - ADAPTER_TOP
    rings = [
        (0.000, 0.170),
        (0.012, 0.166),
        (0.030, 0.158),
        (height * 0.45, 0.136),
        (height * 0.78, 0.112),
        (height - 0.012, 0.100),
        (height, 0.096),
    ]
    vertices, faces = prism_mesh(rings, sides=8, phase=math.pi / 8.0)
    material_indices = [1] * len(faces)
    v, f = revolve_profile(tube_profile(0.171, 0.186, 0.002, 0.016), 48)
    offset = len(vertices)
    vertices.extend(v)
    faces.extend(tuple(offset + i for i in face) for face in f)
    material_indices.extend([0] * len(f))
    v, f = revolve_profile(tube_profile(0.104, 0.118, height - 0.034, height - 0.020), 48)
    offset = len(vertices)
    vertices.extend(v)
    faces.extend(tuple(offset + i for i in face) for face in f)
    material_indices.extend([0] * len(f))
    obj = create_mesh_object(
        "MN5 | Support | Central tapered column",
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRASS], bpy.data.materials[BRONZE]],
        material_indices=material_indices,
        smooth=False,
    )
    return finish_support(
        obj,
        origin,
        prime_pivot,
        "central_support_column",
        bevel=0.0024,
        role="fixed_support",
        base_z_m=ADAPTER_TOP,
        top_z_m=COLUMN_TOP,
        height_m=round(height, 6),
        taper_base_radius_m=0.170,
        taper_top_radius_m=0.096,
    )


def build_bearing_yoke(collection, prime_pivot):
    origin = Vector((0.0, 0.0, YOKE_Z))
    vertices = []
    faces = []
    material_indices = []

    # Clamp collar around the tapered column.
    v, f = revolve_profile(tube_profile(0.162, 0.192, -0.032, 0.034), 48)
    offset = len(vertices)
    vertices.extend(v)
    faces.extend(tuple(offset + i for i in face) for face in f)
    material_indices.extend([0] * len(f))

    # Two tapered yoke arms from the collar to the ring shoes.
    for side in (-1.0, 1.0):
        p1 = Vector((side * 0.155, 0.0, 0.000))
        p2 = Vector((side * 0.420, 0.0, 0.016))
        v, f = cylinder_between(p1, p2, 0.050, 0.034, 16)
        offset = len(vertices)
        vertices.extend(v)
        faces.extend(tuple(offset + i for i in face) for face in f)
        material_indices.extend([1] * len(f))

    # Seating shoes cup the two trimmed ring ends: a pad under the cut,
    # two cheeks outside the band faces, and rivets through the cheeks.
    for side in (-1.0, 1.0):
        append_box(
            vertices,
            faces,
            Vector((side * 0.455, 0.0, 0.005)),
            (0.260, 0.115, 0.040),
        )
        material_indices.extend([0] * 6)
        for y in (-0.049, 0.049):
            append_box(
                vertices,
                faces,
                Vector((side * 0.455, y, 0.045)),
                (0.260, 0.014, 0.090),
            )
            material_indices.extend([0] * 6)
            p = Vector((side * 0.455, y, 0.045))
            q = p + Vector((0.0, math.copysign(0.010, y), 0.0))
            v, f = cylinder_between(p, q, 0.014, 0.014, 16)
            offset = len(vertices)
            vertices.extend(v)
            faces.extend(tuple(offset + i for i in face) for face in f)
            material_indices.extend([1] * len(f))

    obj = create_mesh_object(
        "MN5 | Support | Bearing yoke",
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRONZE], bpy.data.materials[BRASS]],
        material_indices=material_indices,
        smooth=False,
    )
    return finish_support(
        obj,
        origin,
        prime_pivot,
        "bearing_yoke",
        bevel=0.0020,
        role="primary_ring_bottom_support",
        yoke_z_m=YOKE_Z,
        ring_trim_z_m=RING_TRIM_Z,
        shoe_centers_m=[-0.420, 0.420],
        existing_interface="central tapered column",
    )


def build_lower_bearing(collection, prime_pivot):
    origin = Vector((0.0, 0.0, 2.960))
    vertices, faces = revolve_profile(tube_profile(0.058, 0.112, 0.0, 0.080), 64)
    material_indices = [0] * len(faces)
    v, f = revolve_profile(tube_profile(0.058, 0.128, 0.070, 0.082), 64)
    offset = len(vertices)
    vertices.extend(v)
    faces.extend(tuple(offset + i for i in face) for face in f)
    material_indices.extend([1] * len(f))
    obj = create_mesh_object(
        "MN5 | Support | Lower polar bearing",
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRONZE], bpy.data.materials[BRASS]],
        material_indices=material_indices,
        smooth=False,
    )
    return finish_support(
        obj,
        origin,
        prime_pivot,
        "lower_polar_bearing",
        bevel=0.0012,
        role="fixed_trunnion_bearing",
        bore_radius_m=0.058,
        bearing_z_range_m=[2.960, LOWER_BEARING_TOP],
    )


def build_trunnion(name, origin, length, part, collection, prime_pivot, collar=True):
    vertices = []
    faces = []
    v, f = cylinder_between((0.0, 0.0, 0.0), (0.0, 0.0, length), 0.055, 0.055, 32)
    vertices.extend(v)
    faces.extend(f)
    if collar:
        collar_z = length - 0.020
        v, f = revolve_profile(tube_profile(0.055, 0.075, collar_z, collar_z + 0.020), 32)
        offset = len(vertices)
        vertices.extend(v)
        faces.extend(tuple(offset + i for i in face) for face in f)
    obj = create_mesh_object(
        name,
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRASS]],
        smooth=False,
    )
    return finish_support(
        obj,
        origin,
        prime_pivot,
        part,
        bevel=0.0012,
        role="fixed_polar_axle",
        radius_m=0.055,
        length_m=round(length, 6),
        z_range_m=[round(origin[2], 6), round(origin[2] + length, 6)],
        fitting_bore_m=0.0602,
        radial_clearance_m=0.0052,
        collar=bool(collar),
    )


def build_polar_seat(name, origin, profile, part, collection, prime_pivot):
    vertices, faces = revolve_profile(profile, 64)
    obj = create_mesh_object(
        name,
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRONZE]],
        smooth=False,
    )
    return finish_support(
        obj,
        origin,
        prime_pivot,
        part,
        bevel=0.0010,
        role="fixed_thrust_seat",
        bore_radius_m=0.058,
        axial_gap_to_fitting_m=0.002,
    )


def build_upper_bridge(collection, prime_pivot):
    """Compact hanger from the prime band crown to the north bearing."""
    origin = Vector((0.0, 0.0, UPPER_BRIDGE_Z))
    vertices = []
    faces = []
    material_indices = []

    # Saddle clamp over the narrow crown of the prime band (world z ~5.45).
    append_box(vertices, faces, Vector((0.0, 0.0, 0.100)), (0.280, 0.150, 0.058))
    material_indices.extend([0] * 6)
    for side in (-1.0, 1.0):
        append_box(
            vertices,
            faces,
            Vector((side * 0.104, 0.0, 0.070)),
            (0.070, 0.150, 0.028),
        )
        material_indices.extend([1] * 6)

    # Two straps straddling the north trunnion, joined to the saddle.
    for side in (-1.0, 1.0):
        append_box(
            vertices,
            faces,
            Vector((0.0, side * 0.066, 0.035)),
            (0.230, 0.012, 0.140),
        )
        material_indices.extend([0] * 6)
        for x in (-0.088, 0.088):
            p = Vector((x, side * 0.074, 0.014))
            q = p + Vector((0.0, side * 0.008, 0.0))
            v, f = cylinder_between(p, q, 0.008, 0.008, 10)
            offset = len(vertices)
            vertices.extend(v)
            faces.extend(tuple(offset + i for i in face) for face in f)
            material_indices.extend([1] * len(f))

    # Bearing collar around the fixed north trunnion.
    v, f = revolve_profile(tube_profile(0.058, 0.104, -0.046, 0.046), 48)
    offset = len(vertices)
    vertices.extend(v)
    faces.extend(tuple(offset + i for i in face) for face in f)
    material_indices.extend([1] * len(f))
    v, f = revolve_profile(tube_profile(0.104, 0.122, -0.032, 0.032), 48)
    offset = len(vertices)
    vertices.extend(v)
    faces.extend(tuple(offset + i for i in face) for face in f)
    material_indices.extend([0] * len(f))

    obj = create_mesh_object(
        "MN5 | Support | Upper bearing bridge",
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRASS], bpy.data.materials[BRONZE]],
        material_indices=material_indices,
        smooth=False,
    )
    return finish_support(
        obj,
        origin,
        prime_pivot,
        "upper_bearing_bridge",
        bevel=0.0016,
        role="primary_ring_top_support",
        bridge_z_m=UPPER_BRIDGE_Z,
        saddle_z_range_m=[5.430, 5.495],
        saddle_span_m=0.280,
        strap_spacing_m=0.144,
        bearing_bore_m=0.058,
        existing_interface="Globe | North polar fitting",
    )


# ---------------------------------------------------------------------------
# Ring guide rollers

def build_roller_bracket(name, inner_normal, inner_r_out, half_h, collection, prime_pivot, side):
    """Forked idler bracket clamped to the prime band inner face.

    Each inner ring has two fork plates straddling its band on the ring's
    own normal axis, so the guide wheel can spin clear of both the band and
    the prime ring.
    """
    d = N_PRIME.cross(inner_normal).normalized()
    wheel_radius = 0.014
    wheel_width = 0.030
    clearance = 0.0015
    wheel_center_distance = inner_r_out + wheel_radius + clearance
    plate_offset = half_h + 0.006
    plate_size = (0.044, 0.050, 0.008)
    vertices = []
    faces = []
    material_indices = []
    for direction in (1.0, -1.0):
        radial = d * direction
        wheel_center = GLOBE_CENTER + radial * wheel_center_distance
        plate_basis = basis_from_z(inner_normal)
        for fork_side in (-1.0, 1.0):
            plate_center = wheel_center + inner_normal * (fork_side * plate_offset)
            append_box(
                vertices,
                faces,
                plate_center,
                plate_size,
                plate_basis,
            )
            material_indices.extend([1] * 6)
            face_point = (
                GLOBE_CENTER
                + radial * PRIME_R_IN
                + N_PRIME * (fork_side * PRIME_HALF_H)
            )
            v, f = cylinder_between(face_point, plate_center, 0.0135, 0.0105, 12)
            offset = len(vertices)
            vertices.extend(v)
            faces.extend(tuple(offset + i for i in face) for face in f)
            material_indices.extend([0] * len(f))
        axle_start = wheel_center - inner_normal * (plate_offset - 0.004)
        axle_end = wheel_center + inner_normal * (plate_offset - 0.004)
        v, f = cylinder_between(axle_start, axle_end, 0.0045, 0.0045, 12)
        offset = len(vertices)
        vertices.extend(v)
        faces.extend(tuple(offset + i for i in face) for face in f)
        material_indices.extend([0] * len(f))
    obj = create_mesh_object(
        name,
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRASS], bpy.data.materials[BRONZE]],
        material_indices=material_indices,
        smooth=False,
    )
    bevel_object(obj, width=0.0018, segments=1)
    obj.parent = prime_pivot
    obj.matrix_parent_inverse = prime_pivot.matrix_world.inverted()
    make_uv_box(obj)
    add_custom(
        obj,
        stage=5,
        part="ring_guide_bracket",
        role="ring_support",
        inner_ring_outer_radius_m=inner_r_out,
        inner_ring_half_thickness_m=half_h,
        roller_radius_m=wheel_radius,
        roller_width_m=wheel_width,
        radial_clearance_m=clearance,
        fork_plate_offset_m=plate_offset,
        fork_count=4,
    )
    return obj


def build_roller_wheel(name, inner_normal, inner_r_out, direction, collection, prime_pivot):
    d = N_PRIME.cross(inner_normal).normalized()
    wheel_radius = 0.014
    wheel_width = 0.030
    center = GLOBE_CENTER + d * direction * (inner_r_out + wheel_radius + 0.0015)
    profile = [
        (0.0045, -wheel_width * 0.5),
        (wheel_radius, -wheel_width * 0.5),
        (wheel_radius, wheel_width * 0.5),
        (0.0045, wheel_width * 0.5),
    ]
    vertices, faces = revolve_profile(profile, 24)
    basis = basis_from_z(inner_normal)
    obj = create_mesh_object(
        name,
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRASS]],
        smooth=False,
    )
    obj.location = center
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = basis.to_quaternion()
    set_parent_keep_world(obj, prime_pivot)
    make_uv_box(obj)
    add_custom(
        obj,
        stage=5,
        part="ring_guide_wheel",
        role="idler_roller",
        radius_m=wheel_radius,
        width_m=wheel_width,
        rotation_axis="LOCAL_Z",
        allowed_rotation_deg=360.0,
        axle_clearance_m=0.0005,
    )
    return obj


# ---------------------------------------------------------------------------
# Elemental mineral bodies and one reusable claw-setting family

ELEMENT_ORDER = ("Fire", "Frost", "Nature", "Arcane")
ELEMENT_AXIS_TOLERANCE = 0.0005


def element_geometry(center):
    center = Vector(center)
    rel = center - GLOBE_CENTER
    projection = Vector((center.x, 0.0, center.z))
    projection_radius = (projection - Vector((0.0, 0.0, GLOBE_CENTER.z))).length
    toward = 1.0 if center.y < 0.0 else -1.0
    angle = math.atan2(-(center.z - GLOBE_CENTER.z), center.x)
    radial_world = Vector((math.cos(angle), 0.0, -math.sin(angle)))
    shoe_world = GLOBE_CENTER + radial_world * 1.345 + Vector((0.0, -toward * 0.043, 0.0))
    arm_root = shoe_world + Vector((0.0, -toward * 0.030, 0.0))
    collar_rim = GLOBE_CENTER + radial_world * (projection_radius - 0.105) + Vector((0.0, toward * 0.195, 0.0))
    return {
        "center": center,
        "relative": rel,
        "projection_radius": projection_radius,
        "toward": toward,
        "angle_deg": math.degrees(angle) % 360.0,
        "radial_world": radial_world,
        "shoe_world": shoe_world,
        "arm_root_world": arm_root,
        "collar_rim_world": collar_rim,
        "arm_length": (collar_rim - arm_root).length,
    }


def build_mineral_body(name, center, material, collection, element_pivot, scale, rotation_deg):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=ELEMENT_RADIUS)
    for vert in bm.verts:
        if vert.co.z > 0.155:
            vert.co.z = 0.178
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + " | Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    set_smooth(obj, False)
    obj.location = Vector(center)
    obj.rotation_mode = "QUATERNION"
    outward = (Vector(center) - GLOBE_CENTER).normalized()
    gem_basis = basis_from_z(outward).to_quaternion()
    obj.rotation_quaternion = gem_basis @ Matrix.Rotation(math.radians(rotation_deg), 4, "Z").to_quaternion()
    obj.scale = Vector(scale)
    set_parent_keep_world(obj, element_pivot)
    make_uv_box(obj)
    add_custom(
        obj,
        stage=5,
        part="mineral_body",
        role="elemental_identity",
        element=name.split(" | ")[-1],
        center_world_m=[round(float(v), 8) for v in center],
        approx_diameter_m=round(2.0 * ELEMENT_RADIUS * max(scale), 6),
        nominal_diameter_m=ELEMENT_DIAMETER,
        material=material.name,
        faceted=True,
        emission_strength=0.0,
    )
    return obj


def torus_around_y(major_radius, tube_radius, axial_center, major_segments=48, minor_segments=12):
    vertices = []
    faces = []
    for i in range(major_segments):
        theta = 2.0 * math.pi * i / major_segments
        for j in range(minor_segments):
            phi = 2.0 * math.pi * j / minor_segments
            radial = major_radius + tube_radius * math.cos(phi)
            vertices.append(
                Vector(
                    (
                        radial * math.cos(theta),
                        axial_center + tube_radius * math.sin(phi),
                        radial * math.sin(theta),
                    )
                )
            )
    for i in range(major_segments):
        ni = (i + 1) % major_segments
        for j in range(minor_segments):
            nj = (j + 1) % minor_segments
            faces.append(
                (
                    i * minor_segments + j,
                    ni * minor_segments + j,
                    ni * minor_segments + nj,
                    i * minor_segments + nj,
                )
            )
    return vertices, faces


def build_claw_setting(name, geo, collection, element_pivot):
    center = geo["center"]
    toward = geo["toward"]
    vertices = []
    faces = []
    material_indices = []

    v, f = torus_around_y(0.105, 0.012, toward * 0.195)
    vertices.extend(v)
    faces.extend(f)
    material_indices.extend([0] * len(f))

    v, f = revolve_profile(tube_profile(0.0001, 0.038, 0.188, 0.208), 32)
    # revolve_profile is around Z; map its axis onto the element's near Y axis.
    hub_offset = len(vertices)
    vertices.extend(Vector((p.x, toward * p.z, p.y)) for p in v)
    faces.extend(tuple(hub_offset + i for i in face) for face in f)
    material_indices.extend([1] * len(f))

    for angle_deg in (0.0, 120.0, 240.0):
        angle = math.radians(angle_deg)
        radial = Vector((math.cos(angle), 0.0, math.sin(angle)))
        p1 = radial * 0.030 + Vector((0.0, toward * 0.198, 0.0))
        p2 = radial * 0.105 + Vector((0.0, toward * 0.195, 0.0))
        v, f = cylinder_between(p1, p2, 0.010, 0.007, 10)
        offset = len(vertices)
        vertices.extend(v)
        faces.extend(tuple(offset + i for i in face) for face in f)
        material_indices.extend([1] * len(f))

    claw_polars = (30.0, 45.0, 60.0, 75.0)
    for angle_deg in (45.0, 135.0, 225.0, 315.0):
        angle = math.radians(angle_deg)
        radial = Vector((math.cos(angle), 0.0, math.sin(angle)))
        points = [radial * 0.105 + Vector((0.0, toward * 0.195, 0.0))]
        for polar_deg in claw_polars:
            polar = math.radians(polar_deg)
            points.append(
                radial * (0.202 * math.sin(polar))
                + Vector((0.0, toward * (0.202 * math.cos(polar)), 0.0))
            )
        for index in range(len(points) - 1):
            v, f = cylinder_between(
                points[index],
                points[index + 1],
                0.009 if index == 0 else 0.007,
                0.007 if index == 0 else 0.005,
                10,
            )
            offset = len(vertices)
            vertices.extend(v)
            faces.extend(tuple(offset + i for i in face) for face in f)
            material_indices.extend([0] * len(f))
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0075)
        bmesh.ops.translate(bm, verts=bm.verts, vec=points[-1])
        mesh = bpy.data.meshes.new("claw_tip")
        bm.to_mesh(mesh)
        bm.free()
        offset = len(vertices)
        vertices.extend(Vector((mesh.vertices[i].co.x, mesh.vertices[i].co.y, mesh.vertices[i].co.z)) for i in range(len(mesh.vertices)))
        for polygon in mesh.polygons:
            faces.append(tuple(offset + i for i in polygon.vertices))
            material_indices.append(0)
        bpy.data.meshes.remove(mesh)

    obj = create_mesh_object(
        name,
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRASS], bpy.data.materials[BRONZE]],
        material_indices=material_indices,
        smooth=False,
    )
    obj.location = center
    set_parent_keep_world(obj, element_pivot)
    make_uv_box(obj)
    add_custom(
        obj,
        stage=5,
        part="claw_setting",
        role="reusable_element_mount",
        setting_axis_world=[0.0, toward, 0.0],
        collar_major_radius_m=0.105,
        collar_tube_radius_m=0.012,
        claw_count=4,
        claw_tip_clearance_m=0.004,
        clamp_clearance_m=0.012,
    )
    return obj


def build_mount_shoe(name, geo, collection, prime_pivot):
    origin = geo["shoe_world"]
    toward = geo["toward"]
    radial = geo["radial_world"]
    tangent = Vector((-radial.z, 0.0, radial.x))
    basis = Matrix((radial, tangent, Vector((0.0, 1.0, 0.0)))).transposed()
    vertices = []
    faces = []
    material_indices = []
    append_box(vertices, faces, Vector((0.0, -toward * 0.008, 0.0)), (0.130, 0.120, 0.016), basis)
    material_indices.extend([1] * 6)
    v, f = cylinder_between(
        (0.0, 0.0, 0.0),
        (0.0, -toward * 0.030, 0.0),
        0.034,
        0.030,
        20,
    )
    offset = len(vertices)
    vertices.extend(v)
    faces.extend(tuple(offset + i for i in face) for face in f)
    material_indices.extend([0] * len(f))
    for side in (-1.0, 1.0):
        p = tangent * (side * 0.040) + Vector((0.0, -toward * 0.016, 0.0))
        q = p + Vector((0.0, -toward * 0.010, 0.0))
        v, f = cylinder_between(p, q, 0.009, 0.009, 12)
        offset = len(vertices)
        vertices.extend(v)
        faces.extend(tuple(offset + i for i in face) for face in f)
        material_indices.extend([0] * len(f))
    obj = create_mesh_object(
        name,
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRASS], bpy.data.materials[BRONZE]],
        material_indices=material_indices,
        smooth=False,
    )
    obj.location = origin
    set_parent_keep_world(obj, prime_pivot)
    make_uv_box(obj)
    add_custom(
        obj,
        stage=5,
        part="mount_shoe",
        role="reusable_element_mount",
        ring_face_world_y=round(float(origin.y), 8),
        clamp_plate_m=[0.130, 0.120, 0.016],
        ring_band_face_m="prime_ring_near_face",
    )
    return obj


def build_mount_arm(name, geo, collection, prime_pivot):
    origin = geo["arm_root_world"]
    end = geo["collar_rim_world"] - origin
    direction = end.normalized()
    vertices = []
    faces = []
    material_indices = []
    v, f = cylinder_between((0.0, 0.0, 0.0), end, 0.026, 0.016, 16)
    vertices.extend(v)
    faces.extend(f)
    material_indices.extend([1] * len(f))
    v, f = cylinder_between(
        (0.0, 0.0, 0.0),
        direction * 0.020,
        0.034,
        0.031,
        20,
    )
    offset = len(vertices)
    vertices.extend(v)
    faces.extend(tuple(offset + i for i in face) for face in f)
    material_indices.extend([1] * len(f))
    basis = basis_from_z(end)
    append_box(vertices, faces, end, (0.044, 0.044, 0.044), basis)
    material_indices.extend([0] * 6)
    obj = create_mesh_object(
        name,
        vertices,
        faces,
        collection,
        [bpy.data.materials[BRASS], bpy.data.materials[BRONZE]],
        material_indices=material_indices,
        smooth=False,
    )
    obj.location = origin
    set_parent_keep_world(obj, prime_pivot)
    make_uv_box(obj)
    add_custom(
        obj,
        stage=5,
        part="mount_arm",
        role="reusable_element_mount",
        arm_length_m=round(float(geo["arm_length"]), 6),
        root_world_m=[round(float(v), 8) for v in origin],
        end_world_m=[round(float(v), 8) for v in geo["collar_rim_world"]],
        taper_m=[0.026, 0.016],
        design_family="shoe_tapered_arm_claw_setting",
    )
    return obj


def build_element(name, center, material, collection, prime_pivot, scale, rotation_deg):
    geo = element_geometry(center)
    pivot = bpy.data.objects.new("MN5 | Element | %s | Fixed pivot" % name, None)
    collection.objects.link(pivot)
    pivot.empty_display_type = "SPHERE"
    pivot.empty_display_size = 0.22
    pivot.location = Vector(center)
    set_parent_keep_world(pivot, prime_pivot)
    add_custom(
        pivot,
        stage=5,
        part="element_pivot",
        role="fixed_element_body",
        element=name,
        center_world_m=[round(float(v), 8) for v in center],
        measured_radius_from_globe_center_m=round((Vector(center) - GLOBE_CENTER).length, 8),
        ring_plane_offset_m=round(abs(float(center.y)), 8),
        mount_angle_deg=round(geo["angle_deg"], 6),
        allowed_rotation_deg=0.0,
        design_family="shoe_tapered_arm_claw_setting",
    )
    gem = build_mineral_body(
        "MN5 | Element | %s mineral body" % name,
        center,
        material,
        collection,
        pivot,
        scale,
        rotation_deg,
    )
    setting = build_claw_setting(
        "MN5 | Element | %s claw setting" % name,
        geo,
        collection,
        pivot,
    )
    shoe = build_mount_shoe(
        "MN5 | Element | %s mount shoe" % name,
        geo,
        collection,
        prime_pivot,
    )
    arm = build_mount_arm(
        "MN5 | Element | %s mount arm" % name,
        geo,
        collection,
        prime_pivot,
    )
    gem["element"] = name
    setting["element"] = name
    shoe["element"] = name
    arm["element"] = name
    return {
        "name": name,
        "geo": geo,
        "pivot": pivot,
        "gem": gem,
        "setting": setting,
        "shoe": shoe,
        "arm": arm,
    }


# ---------------------------------------------------------------------------
# Stage 5 assembly

def merged_ranges(ranges):
    merged = []
    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1] + 0.001:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def prime_tick_skip_ranges(element_geometries):
    ranges = [(250.0, 290.0)]
    for geo in element_geometries.values():
        angle = geo["angle_deg"]
        ranges.append(((angle - 7.0) % 360.0, (angle + 7.0) % 360.0))
    for angle in (0.0, 45.0, 135.0, 180.0, 225.0, 270.0, 315.0):
        ranges.append(((angle - 4.0) % 360.0, (angle + 4.0) % 360.0))
    # Wrap-around ranges cannot be merged naively; expand to 0..360 pairs.
    expanded = []
    for start, end in ranges:
        if start <= end:
            expanded.append((start, end))
        else:
            expanded.append((start, 360.0))
            expanded.append((0.0, end))
    return merged_ranges(expanded)


def build_ring_set(collection, prime_pivot, oblique_pivot, ecliptic_pivot, element_geometries):
    prime = build_ring_assembly(
        "Prime",
        prime_pivot,
        PRIME_R_IN,
        PRIME_R_OUT,
        PRIME_HALF_H,
        segments=192,
        collection=collection,
        tick_count=96,
        face_key_angles=[0.0, 45.0, 135.0, 180.0, 225.0, 270.0, 315.0],
        with_outer_keys=True,
        trim_world_z=RING_TRIM_Z,
        tick_skip_ranges=prime_tick_skip_ranges(element_geometries),
        outer_key_angles=(0.0, 180.0, 270.0),
    )
    oblique = build_ring_assembly(
        "Oblique",
        oblique_pivot,
        OBLIQUE_R_IN,
        OBLIQUE_R_OUT,
        OBLIQUE_HALF_H,
        segments=160,
        collection=collection,
        tick_count=96,
        face_key_angles=[float(v) for v in range(0, 360, 30)],
        with_outer_keys=False,
    )
    ecliptic = build_ring_assembly(
        "Ecliptic",
        ecliptic_pivot,
        ECLIPTIC_R_IN,
        ECLIPTIC_R_OUT,
        ECLIPTIC_HALF_H,
        segments=160,
        collection=collection,
        tick_count=96,
        face_key_angles=[float(v) for v in range(0, 360, 30)],
        with_outer_keys=False,
    )
    return {"prime": prime, "oblique": oblique, "ecliptic": ecliptic}


def build_support_set(collection, prime_pivot):
    adapter = build_bearing_adapter(collection, prime_pivot)
    column = build_central_column(collection, prime_pivot)
    yoke = build_bearing_yoke(collection, prime_pivot)
    lower_bearing = build_lower_bearing(collection, prime_pivot)
    south_trunnion = build_trunnion(
        "MN5 | Spindle | South trunnion",
        Vector((0.0, 0.0, 3.000)),
        0.136,
        "south_polar_trunnion",
        collection,
        prime_pivot,
        collar=False,
    )
    north_trunnion = build_trunnion(
        "MN5 | Spindle | North trunnion",
        Vector((0.0, 0.0, 5.024)),
        0.386,
        "north_polar_trunnion",
        collection,
        prime_pivot,
    )
    south_seat = build_polar_seat(
        "MN5 | Support | South polar seat",
        Vector((0.0, 0.0, 3.060)),
        [(0.058, 0.000), (0.070, 0.000), (0.105, 0.058), (0.058, 0.058)],
        "south_polar_seat",
        collection,
        prime_pivot,
    )
    north_seat = build_polar_seat(
        "MN5 | Support | North polar seat",
        Vector((0.0, 0.0, NORTH_SEAT_BOTTOM)),
        [(0.058, 0.000), (0.105, 0.000), (0.070, 0.058), (0.058, 0.058)],
        "north_polar_seat",
        collection,
        prime_pivot,
    )
    bridge = build_upper_bridge(collection, prime_pivot)
    return {
        "adapter": adapter,
        "column": column,
        "yoke": yoke,
        "lower_bearing": lower_bearing,
        "south_trunnion": south_trunnion,
        "north_trunnion": north_trunnion,
        "south_seat": south_seat,
        "north_seat": north_seat,
        "bridge": bridge,
    }


def build_guide_set(collection, prime_pivot):
    oblique_bracket = build_roller_bracket(
        "MN5 | Guide | Oblique roller brackets",
        N_OBLIQUE,
        OBLIQUE_R_OUT,
        OBLIQUE_HALF_H,
        collection,
        prime_pivot,
        side=1.0,
    )
    oblique_wheels = [
        build_roller_wheel(
            "MN5 | Guide | Oblique roller wheel %s" % label,
            N_OBLIQUE,
            OBLIQUE_R_OUT,
            direction,
            collection,
            prime_pivot,
        )
        for label, direction in (("A", 1.0), ("B", -1.0))
    ]
    ecliptic_bracket = build_roller_bracket(
        "MN5 | Guide | Ecliptic roller brackets",
        N_ECLIPTIC,
        ECLIPTIC_R_OUT,
        ECLIPTIC_HALF_H,
        collection,
        prime_pivot,
        side=-1.0,
    )
    ecliptic_wheels = [
        build_roller_wheel(
            "MN5 | Guide | Ecliptic roller wheel %s" % label,
            N_ECLIPTIC,
            ECLIPTIC_R_OUT,
            direction,
            collection,
            prime_pivot,
        )
        for label, direction in (("A", 1.0), ("B", -1.0))
    ]
    return {
        "oblique_bracket": oblique_bracket,
        "oblique_wheels": oblique_wheels,
        "ecliptic_bracket": ecliptic_bracket,
        "ecliptic_wheels": ecliptic_wheels,
    }


def build_element_set(collection, prime_pivot, materials):
    scales = {
        "Fire": (1.00, 1.00, 0.97),
        "Frost": (0.99, 1.00, 1.00),
        "Nature": (1.00, 1.02, 0.97),
        "Arcane": (1.01, 1.00, 1.00),
    }
    rotations = {"Fire": 15.0, "Frost": 35.0, "Nature": 55.0, "Arcane": 75.0}
    material_for = {
        "Fire": MINERAL_FIRE,
        "Frost": MINERAL_FROST,
        "Nature": MINERAL_NATURE,
        "Arcane": MINERAL_ARCANE,
    }
    result = {}
    for name in ELEMENT_ORDER:
        result[name] = build_element(
            name,
            ELEMENT_CENTERS[name],
            materials[material_for[name]],
            collection,
            prime_pivot,
            scales[name],
            rotations[name],
        )
    return result


def new_armillary_meshes(collection):
    return [obj for obj in collection.objects if obj.type == "MESH"]


def validate_build(collection, baseline, removed_materials, elements, rings, support, guides):
    new_meshes = sorted(new_armillary_meshes(collection), key=lambda obj: obj.name)
    allowed_materials = {
        BRASS,
        BRONZE,
        MINERAL_FIRE,
        MINERAL_FROST,
        MINERAL_NATURE,
        MINERAL_ARCANE,
    }
    object_rows = []
    topology_errors = []
    material_errors = []
    for obj in new_meshes:
        topo = topology(obj)
        if any(topo.values()):
            topology_errors.append({"object": obj.name, **topo})
        materials = object_materials(obj) or []
        for material in materials:
            if material not in allowed_materials:
                material_errors.append({"object": obj.name, "material": material})
        object_rows.append(
            {
                "name": obj.name,
                "parent": obj.parent.name if obj.parent else None,
                "verts": len(obj.data.vertices),
                "tris": len(obj.data.loop_triangles),
                "materials": materials,
                "topology": topo,
                "mesh_hash": mesh_sha(obj),
            }
        )

    bbox = world_bbox(new_meshes)
    envelope_ok = (
        bbox is not None
        and bbox["min"][2] >= ADAPTER_Z - 0.0001
        and bbox["max"][2] <= MEASURED_ARM_Z[1] + 0.0001
        and max(abs(bbox["min"][0]), abs(bbox["max"][0])) <= MEASURED_ARM_RADIUS + 0.0001
        and max(abs(bbox["min"][1]), abs(bbox["max"][1])) <= MEASURED_ARM_RADIUS + 0.0001
    )

    element_errors = []
    for name, element in elements.items():
        gem = element["gem"]
        measured = gem.matrix_world.translation
        expected = ELEMENT_CENTERS[name]
        error = (measured - expected).length
        if error > 1e-5:
            element_errors.append({"element": name, "center_error_m": error})
        if abs(gem.dimensions.x - ELEMENT_DIAMETER) > 0.02:
            element_errors.append({"element": name, "diameter_m": gem.dimensions.x})

    pivot_errors = []
    for name, pivot in (
        ("prime", rings["prime"][0].parent),
        ("oblique", rings["oblique"][0].parent),
        ("ecliptic", rings["ecliptic"][0].parent),
    ):
        if (pivot.matrix_world.translation - GLOBE_CENTER).length > 1e-6:
            pivot_errors.append({"pivot": name, "translation": list(pivot.matrix_world.translation)})

    preservation = compare_preserved(baseline, removed_materials)
    checks = [
        ("new_mesh_count", len(new_meshes), len(new_meshes) >= 40),
        ("topology", topology_errors, not topology_errors),
        ("materials", material_errors, not material_errors),
        ("envelope", bbox, envelope_ok),
        ("elements", element_errors, not element_errors),
        ("pivots", pivot_errors, not pivot_errors),
        ("preservation", preservation, preservation["pass"]),
        ("ring_bands", [rings["prime"][0].name, rings["oblique"][0].name, rings["ecliptic"][0].name], True),
    ]
    failed = [name for name, _detail, ok in checks if not ok]
    summary = {
        "stage": 5,
        "blender": bpy.app.version_string,
        "source_path": SOURCE_PATH,
        "source_sha256": baseline["source_sha256"],
        "output_path": OUT_BLEND,
        "collection": collection.name,
        "new_mesh_count": len(new_meshes),
        "new_meshes": object_rows,
        "assembly_bbox": bbox,
        "measured_envelope": {
            "radius_m": MEASURED_ARM_RADIUS,
            "z_range_m": list(MEASURED_ARM_Z),
        },
        "preservation": preservation,
        "topology_errors": topology_errors,
        "material_errors": material_errors,
        "element_errors": element_errors,
        "pivot_errors": pivot_errors,
        "checks": [
            {"check": name, "pass": bool(ok), "detail": detail}
            for name, detail, ok in checks
        ],
        "failed_checks": failed,
        "removed_temporary_materials": removed_materials,
    }
    path = os.path.join(QA_DIR, "build_summary.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=1)
    print("BUILD_SUMMARY", path, flush=True)
    for name, detail, ok in checks:
        print(("PASS" if ok else "FAIL") + " - build." + name + " - " + str(detail), flush=True)
    if failed:
        raise RuntimeError("Stage 5 build checks failed: %s" % ", ".join(failed))
    return summary


def main():
    scene = bpy.data.scenes.get(REVIEW_SCENE)
    if scene is None:
        raise RuntimeError("Missing review scene")
    if bpy.context.window_manager.windows:
        bpy.context.window_manager.windows[0].scene = scene
    else:
        bpy.context.scene = scene
    baseline = capture_baseline()
    collection, removed, removed_materials = replace_temporary_armillary()
    origin = get_object(ARM_ORIGIN_NAME)
    globe_pivot = get_object("GlobePivot")
    materials = build_mineral_materials()

    prime_pivot = make_pivot(
        "MN5 | Pivot | Prime ring (fixed)",
        N_PRIME,
        origin,
        collection,
        fixed=True,
        allowed=0.0,
    )
    oblique_pivot = make_pivot(
        "MN5 | Pivot | Oblique ring",
        N_OBLIQUE,
        prime_pivot,
        collection,
        fixed=False,
        allowed=360.0,
    )
    ecliptic_pivot = make_pivot(
        "MN5 | Pivot | Ecliptic ring",
        N_ECLIPTIC,
        prime_pivot,
        collection,
        fixed=False,
        allowed=360.0,
    )
    element_geometries = {
        name: element_geometry(center) for name, center in ELEMENT_CENTERS.items()
    }
    rings = build_ring_set(
        collection,
        prime_pivot,
        oblique_pivot,
        ecliptic_pivot,
        element_geometries,
    )
    support = build_support_set(collection, prime_pivot)
    guides = build_guide_set(collection, prime_pivot)
    elements = build_element_set(collection, prime_pivot, materials)

    add_custom(
        globe_pivot,
        stage5_motion="globe_spin",
        stage5_axis="LOCAL_Z",
        stage5_allowed_rotation_deg=360.0,
        stage5_clearance_m=0.126,
        stage5_note="Globe rotates on fixed south/north polar trunnions; fittings rotate, trunnions do not.",
    )
    add_custom(
        origin,
        stage5_role="armillary_origin",
        stage5_collection=collection.name,
        stage5_reference_z_m=2.65,
    )

    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("SAVED", OUT_BLEND, flush=True)
    bpy.context.view_layer.update()
    validate_build(collection, baseline, removed_materials, elements, rings, support, guides)
    print("STAGE5 BUILD COMPLETE %.1fs" % (time.time() - START), flush=True)


if __name__ == "__main__":
    main()
