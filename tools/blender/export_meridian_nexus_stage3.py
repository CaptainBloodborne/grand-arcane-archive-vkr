#!/usr/bin/env python3
"""Export the approved Meridian Nexus Stage 1.2 + Stage 2 Variant C monument.

Run from the repository root:
    blender -b --factory-startup --python-exit-code 1 \
        -P tools/blender/export_meridian_nexus_stage3.py

Outputs:
    staging/environment/nexus/stage3/meridian_nexus_stage3.glb
    assets/production/architecture/meridian_nexus/textures/*.png   (byte copies)
    docs/reviews/environment/stage3/export_manifest.json

Only the 37 approved Stage 1.2 lower-assembly meshes and the four approved
Stage 2 Variant C globe meshes are exported. The temporary armillary, mosaic,
reference human, review cameras/lights, text board and hidden source medallion
are review context and are excluded. The source .blend is never saved.

The GLB carries geometry, hierarchy, material slots, UVs, normals and tangents.
Approved PBR maps are copied byte-for-byte beside the GLB and are referenced by
the Godot StandardMaterial3D resources; the GLB intentionally carries no
embedded images so the runtime uses one compressed texture set only.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import struct
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "assets/source/architecture/meridian_nexus/meridian_nexus_stage2_refinement_pass2_c_maximum.blend"
TEXTURE_SOURCE = ROOT / "assets/source/architecture/meridian_nexus/textures/stage2_refinement_pass2/variant_c_maximum"
MODEL_DIR = ROOT / "assets/production/architecture/meridian_nexus"
TEXTURE_OUT = MODEL_DIR / "textures"
GLB_OUT = ROOT / "staging/environment/nexus/stage3/meridian_nexus_stage3.glb"
MANIFEST_OUT = ROOT / "docs/reviews/environment/stage3/export_manifest.json"

SOURCE_SHA256 = "f417ca09cf7a9154f1da3585d34e1ec748f268f544e226232d51de4f812cc343"
SOURCE_SIZE = 1_849_935
TEXTURES = {
    "globe_basecolor.png": "d9504b223641c43e31ac2db8464fa9b982a02e591a56246483ce7edafe4e1dcc",
    "globe_emission_mask.png": "56ac10ae8c36c70a55cea708fe8800871fb44975db06e7cd1e9a6c3a6999522f",
    "globe_metallic.png": "b7fa57487e06a7a1c7f6d9cfd5f5788baea8d5d0c657d7c42b05ca6bec425b64",
    "globe_normal.png": "dcf5411f800f47cd5683f09c797b57142c04f1fcb63d5ba2c4d0f933e30921d5",
    "globe_roughness.png": "df13560ea54ad184c048e85d218352ff368dc319a68b28caee00c4b7ef9cc7c4",
}
EXPECTED_MESHES = 41
EXPECTED_PRIMITIVES = 43
EXPECTED_TRIANGLES = 90_816
EXPECTED_MATERIALS = 7
EXPECTED_NODES = 44
EXPORTED_SCENE_NAME = "Meridian Nexus | Stage 3"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def vec(value) -> list[float]:
    return [round(float(x), 6) for x in value]


def world_bounds(obj: bpy.types.Object) -> dict | None:
    if obj.type != "MESH" or obj.data is None:
        return None
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    minimum = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    maximum = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    return {
        "min": vec(minimum),
        "max": vec(maximum),
        "size": vec(maximum - minimum),
        "center": vec((minimum + maximum) * 0.5),
    }


def parse_glb(path: Path) -> dict:
    data = path.read_bytes()
    magic, version, length = struct.unpack("<III", data[:12])
    assert magic == 0x46546C67, "not a GLB"
    assert version == 2, version
    assert length == len(data), (length, len(data))
    offset = 12
    chunks: list[tuple[int, bytes]] = []
    while offset < length:
        chunk_length, chunk_type = struct.unpack("<II", data[offset:offset + 8])
        offset += 8
        chunks.append((chunk_type, data[offset:offset + chunk_length]))
        offset += chunk_length
    return json.loads(chunks[0][1].decode("utf-8"))


def validate_glb(document: dict) -> dict:
    nodes = document.get("nodes", [])
    meshes = document.get("meshes", [])
    materials = document.get("materials", [])
    scenes = document.get("scenes", [])
    assert len(scenes) == 1, f"expected one scene, got {len(scenes)}"
    assert scenes[0].get("name") == EXPORTED_SCENE_NAME, scenes[0].get("name")
    assert len(nodes) == EXPECTED_NODES, f"expected {EXPECTED_NODES} nodes, got {len(nodes)}"
    assert len(meshes) == EXPECTED_MESHES, f"expected {EXPECTED_MESHES} meshes, got {len(meshes)}"
    assert len(materials) == EXPECTED_MATERIALS, f"expected {EXPECTED_MATERIALS} materials, got {len(materials)}"
    assert not document.get("images"), "GLB must not embed images"
    assert not document.get("textures"), "GLB must not embed textures"
    assert not document.get("animations"), "GLB must not contain animation"
    assert not document.get("cameras"), "GLB must not contain cameras"

    node_by_name = {node.get("name"): node for node in nodes}
    for required in ("Foundation | origin", "Pedestal | origin", "GlobePivot"):
        assert required in node_by_name, f"missing node {required}"
    assert len(node_by_name["Foundation | origin"].get("children", [])) == 4
    assert len(node_by_name["Pedestal | origin"].get("children", [])) == 33
    assert len(node_by_name["GlobePivot"].get("children", [])) == 4
    pivot_translation = node_by_name["GlobePivot"].get("translation")
    assert pivot_translation is not None
    assert abs(pivot_translation[1] - 4.08) < 1e-6, pivot_translation
    assert "rotation" not in node_by_name["GlobePivot"]
    assert "scale" not in node_by_name["GlobePivot"]

    triangles = 0
    primitives = 0
    accessors = document.get("accessors", [])
    for mesh in meshes:
        for primitive in mesh.get("primitives", []):
            primitives += 1
            attributes = primitive.get("attributes", {})
            for attribute in ("POSITION", "NORMAL", "TANGENT", "TEXCOORD_0"):
                assert attribute in attributes, f"{mesh.get('name')} missing {attribute}"
            index_accessor = accessors[primitive["indices"]]
            triangles += index_accessor["count"] // 3
    assert primitives == EXPECTED_PRIMITIVES, f"expected {EXPECTED_PRIMITIVES} primitives, got {primitives}"
    assert triangles == EXPECTED_TRIANGLES, f"expected {EXPECTED_TRIANGLES} triangles, got {triangles}"

    return {
        "scene_count": len(scenes),
        "scene_name": scenes[0].get("name"),
        "node_count": len(nodes),
        "mesh_count": len(meshes),
        "primitive_count": primitives,
        "material_count": len(materials),
        "triangle_count": triangles,
        "image_count": len(document.get("images", [])),
        "texture_count": len(document.get("textures", [])),
        "animation_count": len(document.get("animations", [])),
        "scenes": scenes,
    }


def main() -> None:
    if not SOURCE.exists():
        raise SystemExit(f"BLOCKED: missing source {SOURCE}")
    source_hash = sha256(SOURCE)
    assert source_hash == SOURCE_SHA256, f"source hash mismatch: {source_hash}"
    assert SOURCE.stat().st_size == SOURCE_SIZE, SOURCE.stat().st_size

    texture_records = []
    for name, expected_hash in TEXTURES.items():
        path = TEXTURE_SOURCE / name
        if not path.exists():
            raise SystemExit(f"BLOCKED: missing texture {path}")
        actual_hash = sha256(path)
        assert actual_hash == expected_hash, f"texture hash mismatch: {name}: {actual_hash}"
        texture_records.append({
            "name": name,
            "source": str(path.relative_to(ROOT)),
            "source_bytes": path.stat().st_size,
            "source_sha256": actual_hash,
            "runtime_copy": str((TEXTURE_OUT / name).relative_to(ROOT)),
        })

    scene = bpy.data.scenes["Meridian Nexus | Review"]
    if bpy.context.window_manager.windows:
        bpy.context.window_manager.windows[0].scene = scene
    else:
        bpy.context.scene = scene
    # Name the exported glTF scene for the Stage 3 deliverable. This is an
    # in-memory rename only; the approved .blend is never saved.
    scene.name = EXPORTED_SCENE_NAME

    approved: list[bpy.types.Object] = []
    for obj in scene.objects:
        if obj.type == "MESH" and obj.name.startswith(("Foundation |", "Pedestal |", "Globe |")):
            approved.append(obj)
        elif obj.type == "EMPTY" and obj.name in {"Foundation | origin", "Pedestal | origin", "GlobePivot"}:
            approved.append(obj)
    mesh_objects = sorted((o for o in approved if o.type == "MESH"), key=lambda o: o.name)
    empty_objects = sorted((o for o in approved if o.type == "EMPTY"), key=lambda o: o.name)
    assert len(mesh_objects) == EXPECTED_MESHES, (len(mesh_objects), [o.name for o in mesh_objects])
    assert [o.name for o in empty_objects] == ["Foundation | origin", "GlobePivot", "Pedestal | origin"], [o.name for o in empty_objects]

    object_records = []
    source_triangles = 0
    material_slot_counts: dict[str, int] = {}
    for obj in mesh_objects:
        mesh = obj.data
        mesh.calc_loop_triangles()
        source_triangles += len(mesh.loop_triangles)
        for slot in obj.material_slots:
            if slot.material:
                material_slot_counts[slot.material.name] = material_slot_counts.get(slot.material.name, 0) + 1
        object_records.append({
            "name": obj.name,
            "data_name": mesh.name,
            "parent": obj.parent.name if obj.parent else None,
            "location_blender": vec(obj.location),
            "rotation_euler_blender": vec(obj.rotation_euler),
            "scale_blender": vec(obj.scale),
            "bounds_world_blender": world_bounds(obj),
            "vertices": len(mesh.vertices),
            "triangles": len(mesh.loop_triangles),
            "uv_layers": [layer.name for layer in mesh.uv_layers],
            "material_slots": [slot.material.name if slot.material else None for slot in obj.material_slots],
        })
    assert source_triangles == EXPECTED_TRIANGLES, (source_triangles, EXPECTED_TRIANGLES)

    # In-memory re-root only. The approved globe pivot keeps its world matrix;
    # the temporary armillary parent is excluded from the production export.
    pivot = bpy.data.objects["GlobePivot"]
    pivot_world = pivot.matrix_world.copy()
    pivot.parent = None
    pivot.matrix_world = pivot_world
    assert (pivot.matrix_world.translation - Vector((0.0, 0.0, 4.08))).length < 1e-6

    # Triangulate evaluated export copies so tangents are calculated reliably.
    # The saved .blend is never written.
    for obj in mesh_objects:
        modifier = obj.modifiers.new(name="STAGE3_EXPORT_TRIANGULATE", type="TRIANGULATE")
        modifier.quad_method = "BEAUTY"
        modifier.ngon_method = "BEAUTY"
        modifier.keep_custom_normals = True

    bpy.ops.object.select_all(action="DESELECT")
    for obj in approved:
        obj.hide_set(False)
        obj.select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects["Globe | Celestial atlas body"]

    GLB_OUT.parent.mkdir(parents=True, exist_ok=True)
    TEXTURE_OUT.mkdir(parents=True, exist_ok=True)
    GLB_OUT.unlink(missing_ok=True)
    result = bpy.ops.export_scene.gltf(
        filepath=str(GLB_OUT),
        export_format="GLB",
        use_selection=True,
        use_active_scene=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="NONE",
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_extras=False,
        export_unused_images=False,
        export_unused_textures=False,
        export_meshopt_compression_enable=False,
    )
    assert "FINISHED" in result, result

    document = parse_glb(GLB_OUT)
    glb_summary = validate_glb(document)

    runtime_textures = []
    for record in texture_records:
        source_path = ROOT / record["source"]
        destination = TEXTURE_OUT / record["name"]
        shutil.copyfile(source_path, destination)
        copied_hash = sha256(destination)
        assert copied_hash == record["source_sha256"], (record["name"], copied_hash)
        runtime_textures.append({
            **record,
            "runtime_bytes": destination.stat().st_size,
            "runtime_sha256": copied_hash,
        })

    after_hash = sha256(SOURCE)
    assert after_hash == SOURCE_SHA256, f"source changed during export: {after_hash}"

    manifest = {
        "stage": "3.1",
        "generated": "2026-12-13",
        "source": {
            "path": str(SOURCE.relative_to(ROOT)),
            "bytes": SOURCE.stat().st_size,
            "sha256": source_hash,
            "hash_verified_before_and_after": True,
            "saved": False,
        },
        "approved_scope": {
            "lower_assembly": "Stage 1.2 foundation + pedestal, 37 meshes",
            "globe": "Stage 2 Pass 2 Variant C, 4 meshes",
            "globe_parent": "GlobePivot re-rooted at world (0, 0, 4.080) m; temporary armillary parent excluded",
        },
        "excluded_context": [
            "Armillary | origin and all temporary armillary meshes",
            "Mosaic | origin and all temporary compass mosaic meshes",
            "Human | origin and reference human",
            "Review | cameras, lights, floor and cyclorama",
            "Board | material board meshes and text",
            "SRC | Compass medallion",
        ],
        "export": {
            "path": str(GLB_OUT.relative_to(ROOT)),
            "bytes": GLB_OUT.stat().st_size,
            "sha256": sha256(GLB_OUT),
            "format": "GLB 2.0",
            "generator": document["asset"]["generator"],
            "settings": {
                "use_selection": True,
                "use_active_scene": True,
                "export_yup": True,
                "export_apply": True,
                "export_texcoords": True,
                "export_normals": True,
                "export_tangents": True,
                "export_materials": "EXPORT",
                "export_image_format": "NONE",
                "export_animations": False,
                "export_cameras": False,
                "export_lights": False,
            },
            **glb_summary,
        },
        "textures": runtime_textures,
        "objects": object_records,
        "material_slots": dict(sorted(material_slot_counts.items())),
    }
    MANIFEST_OUT.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2) + "\n")
    print("STAGE3 EXPORT PASS")
    print(f"  source_sha256={source_hash}")
    print(f"  glb={GLB_OUT.relative_to(ROOT)} bytes={GLB_OUT.stat().st_size} sha256={manifest['export']['sha256']}")
    print(f"  meshes={glb_summary['mesh_count']} nodes={glb_summary['node_count']} materials={glb_summary['material_count']} triangles={glb_summary['triangle_count']}")
    print(f"  manifest={MANIFEST_OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
