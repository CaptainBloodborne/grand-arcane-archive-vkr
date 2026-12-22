"""Capture read-only Stage 2 geometry, mesh and texture accounting.

Run against the saved Stage 2 source:

    blender --background \
        assets/source/architecture/meridian_nexus/meridian_nexus_stage2.blend \
        --python assets/source/architecture/meridian_nexus/capture_meridian_nexus_stage2_accounting.py \
        --python-exit-code 1

The script never saves the .blend. It writes
`review/stage2/stage2_accounting.json` with the delivered lower-assembly and
globe meshes, context aggregates, material users, bounds and texture memory.
"""

from __future__ import annotations

import hashlib
import json
import os

import bpy
from mathutils import Vector

SOURCE = bpy.data.filepath
if not SOURCE.endswith("meridian_nexus_stage2.blend"):
    raise RuntimeError("Accounting must run against meridian_nexus_stage2.blend")

SOURCE_DIR = os.path.dirname(SOURCE)
REVIEW_DIR = os.path.join(SOURCE_DIR, "review", "stage2")
TARGET = os.path.join(REVIEW_DIR, "stage2_accounting.json")
TEXTURE_ACCOUNTING = os.path.join(REVIEW_DIR, "texture_accounting.json")
GLOBE_COLLECTION = "03a | Celestial globe (Stage 2)"
LOWER_COLLECTIONS = {"01 | Foundation", "02 | Pedestal"}
ARMILLARY_COLLECTION = "03 | Context | Armillary (temporary)"


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def rounded(value: float, digits: int = 9) -> float:
    return round(float(value), digits)


def mesh_stats(obj: bpy.types.Object) -> dict:
    mesh = obj.data
    mesh.calc_loop_triangles()
    materials = []
    for slot in obj.material_slots:
        name = slot.material.name if slot.material else None
        if name not in materials:
            materials.append(name)
    return {
        "vertices": len(mesh.vertices),
        "edges": len(mesh.edges),
        "polygons": len(mesh.polygons),
        "triangles": len(mesh.loop_triangles),
        "materials": materials,
        "mesh_datablock": mesh.name,
        "mesh_users": mesh.users,
        "parent": obj.parent.name if obj.parent else None,
        "matrix_world_translation": [rounded(v) for v in obj.matrix_world.translation],
    }


def world_bbox(objects: list[bpy.types.Object]) -> dict:
    points = []
    for obj in objects:
        for corner in obj.bound_box:
            points.append(obj.matrix_world @ Vector(corner))
    xs = [p.x for p in points]
    ys = [p.y for p in points]
    zs = [p.z for p in points]
    return {
        "min": [rounded(min(xs)), rounded(min(ys)), rounded(min(zs))],
        "max": [rounded(max(xs)), rounded(max(ys)), rounded(max(zs))],
        "size": [rounded(max(xs) - min(xs)), rounded(max(ys) - min(ys)), rounded(max(zs) - min(zs))],
        "center": [
            rounded((min(xs) + max(xs)) * 0.5),
            rounded((min(ys) + max(ys)) * 0.5),
            rounded((min(zs) + max(zs)) * 0.5),
        ],
    }


def collection_meshes(name: str) -> list[bpy.types.Object]:
    collection = bpy.data.collections.get(name)
    if collection is None:
        return []
    return [obj for obj in collection.objects if obj.type == "MESH"]


scene = bpy.context.scene
scene.view_layers[0].update()
asset_scene = bpy.data.scenes.get("Meridian Nexus | Asset")
if asset_scene is None:
    raise RuntimeError("Missing asset scene")

globe_meshes = collection_meshes(GLOBE_COLLECTION)
lower_meshes = []
for collection_name in sorted(LOWER_COLLECTIONS):
    lower_meshes.extend(collection_meshes(collection_name))
armillary_meshes = collection_meshes(ARMILLARY_COLLECTION)
delivered_meshes = lower_meshes + globe_meshes

rows = []
for obj in delivered_meshes:
    collections = sorted(collection.name for collection in obj.users_collection)
    stats = mesh_stats(obj)
    stats.update(
        {
            "name": obj.name,
            "collections": collections,
            "bbox": world_bbox([obj]),
        }
    )
    rows.append(stats)

type_counts = {}
scene_triangles = 0
for obj in bpy.data.objects:
    type_counts[obj.type] = type_counts.get(obj.type, 0) + 1
    if obj.type == "MESH":
        obj.data.calc_loop_triangles()
        scene_triangles += len(obj.data.loop_triangles)

with open(TEXTURE_ACCOUNTING, "r", encoding="utf-8") as handle:
    textures = json.load(handle)

accounting = {
    "schema": "meridian_nexus_stage2_accounting_v1",
    "generated_by": "capture_meridian_nexus_stage2_accounting.py",
    "source": "meridian_nexus_stage2.blend",
    "source_sha256": sha256_file(SOURCE),
    "source_size_bytes": os.path.getsize(SOURCE),
    "blender_version": bpy.app.version_string,
    "scene": {
        "name": scene.name,
        "objects": len(bpy.data.objects),
        "type_counts": type_counts,
        "meshes": len(bpy.data.meshes),
        "materials": len(bpy.data.materials),
        "images": len(bpy.data.images),
        "texts": len(bpy.data.texts),
        "triangles_all_meshes": scene_triangles,
    },
    "asset_scene": {
        "objects": len(asset_scene.objects),
        "meshes": len([obj for obj in asset_scene.objects if obj.type == "MESH"]),
        "triangles": sum(len(obj.data.loop_triangles) for obj in lower_meshes),
        "vertices": sum(len(obj.data.vertices) for obj in lower_meshes),
    },
    "counts": {
        "lower_assembly_meshes": len(lower_meshes),
        "lower_assembly_triangles": sum(len(obj.data.loop_triangles) for obj in lower_meshes),
        "lower_assembly_vertices": sum(len(obj.data.vertices) for obj in lower_meshes),
        "armillary_meshes": len(armillary_meshes),
        "armillary_triangles": sum(
            mesh_stats(obj)["triangles"] for obj in armillary_meshes
        ),
        "globe_objects": len(bpy.data.collections[GLOBE_COLLECTION].objects),
        "globe_meshes": len(globe_meshes),
        "globe_triangles": sum(len(obj.data.loop_triangles) for obj in globe_meshes),
        "globe_vertices": sum(len(obj.data.vertices) for obj in globe_meshes),
        "delivered_meshes": len(delivered_meshes),
        "delivered_triangles": sum(len(obj.data.loop_triangles) for obj in delivered_meshes),
        "delivered_vertices": sum(len(obj.data.vertices) for obj in delivered_meshes),
    },
    "materials": [
        {
            "name": material.name,
            "users": material.users,
            "use_nodes": material.use_nodes,
        }
        for material in sorted(bpy.data.materials, key=lambda item: item.name)
    ],
    "textures": textures,
    "delivered_meshes": rows,
    "notes": [
        "Read-only capture; the .blend is not saved or modified.",
        "The asset scene is the preserved Stage 1.2 lower assembly. The Stage 2 globe is a separate collection in the review scene.",
        "Triangle counts are evaluated loop triangles from the saved meshes.",
        "Texture memory is the estimated uncompressed RGBA8 footprint, not the PNG payload.",
    ],
}

with open(TARGET, "w", encoding="utf-8") as handle:
    json.dump(accounting, handle, indent=1)
    handle.write("\n")

print(
    "ACCOUNTING_WRITTEN",
    TARGET,
    "delivered_meshes", len(delivered_meshes),
    "delivered_triangles", accounting["counts"]["delivered_triangles"],
    "source_sha256", accounting["source_sha256"],
    flush=True,
)
