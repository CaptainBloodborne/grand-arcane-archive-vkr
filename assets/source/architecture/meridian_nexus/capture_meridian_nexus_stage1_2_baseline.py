"""Capture an immutable Stage 1.1 baseline fingerprint for the Stage 1.2 work.

Run against the untouched Stage 1.1 source before any Stage 1.2 edit:

    blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage1_1.blend \
        --python assets/source/architecture/meridian_nexus/capture_meridian_nexus_stage1_2_baseline.py

The script is read-only with respect to the .blend. It writes
review/stage1_2/stage1_1_baseline_geometry.json with object transforms, mesh
fingerprints, material assignments, material shader signatures, camera/light
settings, bounds, counts and a plinth outer-silhouette profile.
"""

import hashlib
import json
import math
import os
import struct

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SOURCE_DIR = os.path.dirname(bpy.data.filepath)
STAGE_DIR = os.path.join(SOURCE_DIR, "review", "stage1_2")
os.makedirs(STAGE_DIR, exist_ok=True)
OUT_PATH = os.path.join(STAGE_DIR, "stage1_1_baseline_geometry.json")

C_FOUND = "01 | Foundation"
C_PED = "02 | Pedestal"
C_ARM = "03 | Context | Armillary (temporary)"
C_MOS = "04 | Context | Compass mosaic (temporary)"
C_HUMAN = "05 | Reference | 1.8 m human"

FOUNDATION_DECORATIVE = sorted(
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


def mesh_objects(collection_name):
    collection = bpy.data.collections.get(collection_name)
    if collection is None:
        raise RuntimeError("Missing collection: %s" % collection_name)
    return [o for o in collection.objects if o.type == "MESH"]


def world_bbox(objects):
    points = []
    for obj in objects:
        points.extend(obj.matrix_world @ Vector(corner) for corner in obj.bound_box)
    if not points:
        return None
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return {
        "min": [round(value, 6) for value in lo],
        "max": [round(value, 6) for value in hi],
        "size": [round(hi[i] - lo[i], 6) for i in range(3)],
    }


def mesh_sha(mesh_object):
    digest = hashlib.sha256()
    mesh = mesh_object.data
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
    for slot in mesh_object.material_slots:
        digest.update((slot.material.name if slot.material else "<none>").encode("utf-8"))
    return digest.hexdigest()


def world_sha(mesh_object):
    digest = hashlib.sha256()
    digest.update(bytes.fromhex(mesh_sha(mesh_object)))
    for row in mesh_object.matrix_world:
        for value in row:
            digest.update(struct.pack("<f", value))
    return digest.hexdigest()


def jsonable(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            return None
        return value
    try:
        if len(value) in {2, 3, 4} and all(
            isinstance(item, (int, float)) for item in value
        ):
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
                        {
                            "name": socket.name,
                            "type": socket.type,
                            "default_value": serial,
                        }
                    )
        row["nodes"].append(
            {
                "name": node.name,
                "type": node.type,
                "label": node.label,
                "location": [round(v, 4) for v in node.location],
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


def material_sha(material):
    payload = json.dumps(material_signature(material), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def camera_signature(data):
    keys = (
        "type",
        "lens",
        "sensor_width",
        "sensor_height",
        "sensor_fit",
        "ortho_scale",
        "clip_start",
        "clip_end",
        "shift_x",
        "shift_y",
        "dof.use_dof",
        "dof.focus_distance",
        "dof.aperture_fstop",
    )
    return {key: jsonable(getattr(data, key)) if hasattr(data, key) else None for key in keys}


def light_signature(data):
    keys = (
        "type",
        "energy",
        "color",
        "shape",
        "size",
        "size_y",
        "spot_size",
        "spot_blend",
        "use_shadow",
        "use_custom_distance",
        "cutoff_distance",
    )
    return {key: jsonable(getattr(data, key)) if hasattr(data, key) else None for key in keys}


def object_row(obj):
    row = {
        "name": obj.name,
        "type": obj.type,
        "parent": obj.parent.name if obj.parent else None,
        "collections": sorted(collection.name for collection in obj.users_collection),
        "hide_render": bool(obj.hide_render),
        "hide_viewport": bool(obj.hide_viewport),
        "hide_get": bool(obj.hide_get()),
        "matrix_world": [[round(value, 8) for value in row] for row in obj.matrix_world],
        "location": [round(value, 8) for value in obj.location],
        "rotation_mode": obj.rotation_mode,
        "rotation_euler": [round(value, 8) for value in obj.rotation_euler],
        "scale": [round(value, 8) for value in obj.scale],
        "data_name": obj.data.name if obj.data else None,
    }
    if obj.type == "MESH":
        mesh = obj.data
        mesh.calc_loop_triangles()
        row.update(
            {
                "vertices": len(mesh.vertices),
                "polygons": len(mesh.polygons),
                "triangles": len(mesh.loop_triangles),
                "mesh_sha": mesh_sha(obj),
                "world_sha": world_sha(obj),
                "bounds": world_bbox([obj]),
                "materials": [
                    slot.material.name if slot.material else None
                    for slot in obj.material_slots
                ],
                "modifiers": [modifier.type for modifier in obj.modifiers],
            }
        )
    elif obj.type == "CAMERA":
        row["camera"] = camera_signature(obj.data)
    elif obj.type == "LIGHT":
        row["light"] = light_signature(obj.data)
    elif obj.type == "EMPTY":
        row["empty_display_type"] = obj.empty_display_type
        row["empty_display_size"] = round(float(obj.empty_display_size), 8)
    elif obj.type == "FONT":
        row["text"] = obj.data.body
        row["font_size"] = round(float(obj.data.size), 8)
        row["align_x"] = obj.data.align_x
        row["align_y"] = obj.data.align_y
    return row


def plinth_profile():
    obj = bpy.data.objects.get("Foundation | Octagonal plinth")
    if obj is None:
        return None
    mesh = obj.data
    mesh.calc_loop_triangles()
    verts = [obj.matrix_world @ vertex.co for vertex in mesh.vertices]
    polys = [tuple(tri.vertices) for tri in mesh.loop_triangles]
    bvh = BVHTree.FromPolygons(verts, polys, all_triangles=True, epsilon=0.0)
    angles = [float(value) for value in range(0, 360, 5)]
    z_values = [round(0.0 + 0.02 * index, 3) for index in range(37)]
    profile = []
    for z_value in z_values:
        radii = []
        for angle in angles:
            theta = math.radians(angle)
            direction = Vector((math.cos(theta), math.sin(theta), 0.0))
            origin = direction * 3.0 + Vector((0.0, 0.0, z_value))
            location, _normal, _index, _distance = bvh.ray_cast(origin, -direction, 3.0)
            radii.append(round(location.dot(direction), 6) if location is not None else None)
        profile.append({"z": z_value, "radii_by_angle": dict(zip([str(a) for a in angles], radii))})
    return {
        "angles_deg": angles,
        "z_values": z_values,
        "profile": profile,
        "bbox": world_bbox([obj]),
    }


found = mesh_objects(C_FOUND)
ped = mesh_objects(C_PED)
arm = mesh_objects(C_ARM)
mos = mesh_objects(C_MOS)
hum = mesh_objects(C_HUMAN)
asset_objects = found + ped

materials = sorted({slot.material for obj in asset_objects for slot in obj.material_slots if slot.material}, key=lambda material: material.name)
material_rows = []
for material in materials:
    material_rows.append(
        {
            "name": material.name,
            "signature_sha": material_sha(material),
            "users": material.users,
            "signature": material_signature(material),
        }
    )

scenes = {}
for scene in bpy.data.scenes:
    scenes[scene.name] = {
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

collections = {}
for collection in bpy.data.collections:
    collections[collection.name] = {
        "hide_render": bool(collection.hide_render),
        "hide_viewport": bool(collection.hide_viewport),
        "objects": sorted(obj.name for obj in collection.objects),
        "children": sorted(child.name for child in collection.children),
    }

with open(bpy.data.filepath, "rb") as handle:
    source_sha256 = hashlib.sha256(handle.read()).hexdigest()

summary = {
    "schema": "meridian_nexus_stage1_2_baseline_v1",
    "source_file": bpy.data.filepath,
    "source_file_name": os.path.basename(bpy.data.filepath),
    "source_file_size_bytes": os.path.getsize(bpy.data.filepath),
    "source_file_sha256": source_sha256,
    "blender_version": bpy.app.version_string,
    "captured_utc": __import__("datetime").datetime.utcnow().isoformat(timespec="seconds") + "Z",
    "object_count": len(bpy.data.objects),
    "data_object_count": len(bpy.data.objects),
    "material_datablock_count": len(bpy.data.materials),
    "asset_collections": [C_FOUND, C_PED],
    "foundation_decorative_objects": FOUNDATION_DECORATIVE,
    "foundation_mesh_objects": sorted(obj.name for obj in found),
    "pedestal_mesh_objects": sorted(obj.name for obj in ped),
    "asset_mesh_count": len(asset_objects),
    "foundation_mesh_count": len(found),
    "pedestal_mesh_count": len(ped),
    "asset_materials": [material.name for material in materials],
    "asset_material_count": len(materials),
    "bounds": {
        "foundation": world_bbox(found),
        "pedestal": world_bbox(ped),
        "armillary_context": world_bbox(arm),
        "mosaic_context": world_bbox(mos),
        "human_reference": world_bbox(hum),
    },
    "counts": {
        "asset_mesh_objects": len(asset_objects),
        "foundation_mesh_objects": len(found),
        "pedestal_mesh_objects": len(ped),
        "asset_vertices": sum(len(obj.data.vertices) for obj in asset_objects),
        "asset_triangles": sum(len(obj.data.loop_triangles) for obj in asset_objects),
        "foundation_vertices": sum(len(obj.data.vertices) for obj in found),
        "foundation_triangles": sum(len(obj.data.loop_triangles) for obj in found),
        "pedestal_vertices": sum(len(obj.data.vertices) for obj in ped),
        "pedestal_triangles": sum(len(obj.data.loop_triangles) for obj in ped),
        "total_objects": len(bpy.data.objects),
        "material_datablocks": len(bpy.data.materials),
        "asset_materials": len(materials),
    },
    "objects": {obj.name: object_row(obj) for obj in sorted(bpy.data.objects, key=lambda item: item.name)},
    "materials": {row["name"]: row for row in material_rows},
    "scenes": scenes,
    "collections": collections,
    "plinth_outer_profile": plinth_profile(),
}

with open(OUT_PATH, "w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=2)

print("BASELINE_JSON", OUT_PATH)
print(
    "BASELINE_COUNTS",
    json.dumps(summary["counts"], sort_keys=True),
)
print("BASELINE_SHA256", summary["source_file_sha256"])
