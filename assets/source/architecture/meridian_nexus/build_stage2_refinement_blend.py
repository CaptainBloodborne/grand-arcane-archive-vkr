"""Create the Stage 2 refinement working copy and candidate .blend files.

Run against the approved Stage 2 source:

    blender --background \
        assets/source/architecture/meridian_nexus/meridian_nexus_stage2.blend \
        --python assets/source/architecture/meridian_nexus/build_stage2_refinement_blend.py

The approved source is never saved. The script creates four new files alongside
it: one master working copy carrying all three candidate materials, and one
standalone .blend per candidate with that candidate assigned to the globe.
"""

from __future__ import annotations

import hashlib
import json
import os
import time

import bpy

SOURCE_DIR = os.path.dirname(bpy.data.filepath)
ROOT = os.path.dirname(SOURCE_DIR)
REVIEW = os.path.join(SOURCE_DIR, "review", "stage2_refinement")
TEXTURES = os.path.join(SOURCE_DIR, "textures", "stage2_refinement")
SUMMARY_PATH = os.path.join(REVIEW, "refinement_texture_summary.json")
MASTER_PATH = os.path.join(SOURCE_DIR, "meridian_nexus_stage2_refinement.blend")

EXPECTED_SOURCE_SHA256 = "d61f12b5379e0b91aebec4a4933c6026c46125bd566f9f009edebdf29023a17d"
GLOBE_BODY = "Globe | Celestial atlas body"
GLOBE_MATERIAL = "MAT | Globe | Meridian Celestial Atlas"

CANDIDATES = [
    {
        "id": "candidate_01_smooth",
        "label": "Candidate 1 - Smooth Surface",
        "material": "MAT | Globe | Meridian Celestial Atlas | C1 Smooth",
        "blend": "meridian_nexus_stage2_refinement_c1_smooth.blend",
    },
    {
        "id": "candidate_02_balanced",
        "label": "Candidate 2 - Balanced Celestial Atlas",
        "material": "MAT | Globe | Meridian Celestial Atlas | C2 Balanced",
        "blend": "meridian_nexus_stage2_refinement_c2_balanced.blend",
    },
    {
        "id": "candidate_03_rich",
        "label": "Candidate 3 - Rich Celestial Atlas",
        "material": "MAT | Globe | Meridian Celestial Atlas | C3 Rich",
        "blend": "meridian_nexus_stage2_refinement_c3_rich.blend",
    },
]

NODE_IMAGES = {
    "Atlas Base colour": ("globe_basecolor.png", "sRGB"),
    "Atlas Roughness": ("globe_roughness.png", "Non-Color"),
    "Atlas Metallic": ("globe_metallic.png", "Non-Color"),
    "Atlas Normal": ("globe_normal.png", "Non-Color"),
    "Atlas Emission mask": ("globe_emission_mask.png", "sRGB"),
}


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    source_path = bpy.data.filepath
    if os.path.basename(source_path) != "meridian_nexus_stage2.blend":
        raise RuntimeError("Run against the approved Stage 2 source")
    source_hash = sha256_file(source_path)
    if source_hash != EXPECTED_SOURCE_SHA256:
        raise RuntimeError("Stage 2 source hash changed: %s" % source_hash)

    summary = json.load(open(SUMMARY_PATH, "r", encoding="utf-8"))
    accounting_by_id = {
        row["candidate_id"]: row for row in summary["candidates"]
    }

    scene = bpy.data.scenes["Meridian Nexus | Review"]
    if bpy.context.window_manager.windows:
        bpy.context.window_manager.windows[0].scene = scene
    body = bpy.data.objects[GLOBE_BODY]
    original_material = bpy.data.materials[GLOBE_MATERIAL]
    original_material["refinement_status"] = "approved Stage 2 source material, preserved"

    manifest = {
        "schema": "meridian_nexus_stage2_refinement_manifest_v1",
        "created_unix": int(time.time()),
        "approved_source": os.path.basename(source_path),
        "approved_source_sha256": source_hash,
        "static_emission_strength": 0.0,
        "candidates": [],
        "notes": [
            "Each candidate is a material/texture variant of the unchanged Stage 2 geometry.",
            "The static Emission Strength is 0.0 on every candidate material.",
            "The approved Stage 2 .blend is not modified.",
        ],
    }

    created_materials = {}
    for spec in CANDIDATES:
        material = original_material.copy()
        material.name = spec["material"]
        material.use_fake_user = True
        material["refinement_candidate_id"] = spec["id"]
        material["refinement_candidate_label"] = spec["label"]
        material["refinement_source"] = "approved Stage 2 geometry + refinement atlas"
        material["atlas_resolution"] = "4096 x 2048 base colour and emission; 2048 x 1024 supporting maps"
        material["emission_static_strength"] = 0.0
        material["emission_mask"] = "globe_emission_mask.png"
        material["texture_set"] = spec["id"]

        images = {}
        for node_name, (filename, colorspace) in NODE_IMAGES.items():
            absolute = os.path.join(
                TEXTURES, spec["id"], filename
            )
            if not os.path.isfile(absolute):
                raise FileNotFoundError(absolute)
            image = bpy.data.images.load(absolute, check_existing=False)
            image.name = "Globe | Atlas | %s | %s" % (
                spec["id"].replace("candidate_", "C").split("_")[0],
                node_name.replace("Atlas ", ""),
            )
            image.filepath = "//textures/stage2_refinement/%s/%s" % (
                spec["id"],
                filename,
            )
            image.colorspace_settings.name = colorspace
            image.reload()
            images[node_name] = image

        node_tree = material.node_tree
        for node in node_tree.nodes:
            if node.type != "TEX_IMAGE":
                continue
            if node.name not in NODE_IMAGES:
                raise RuntimeError("Unexpected atlas image node: %s" % node.name)
            node.image = images[node.name]
            node.interpolation = "Linear"
        principled = next(
            node for node in node_tree.nodes if node.type == "BSDF_PRINCIPLED"
        )
        principled.inputs["Emission Strength"].default_value = 0.0
        # Keep the restrained dielectric response of the approved material.
        principled.inputs["Specular IOR Level"].default_value = 0.13
        principled.inputs["Coat Weight"].default_value = 0.0

        created_materials[spec["id"]] = material
        manifest["candidates"].append(
            {
                "id": spec["id"],
                "label": spec["label"],
                "material": material.name,
                "texture_set": "textures/stage2_refinement/%s" % spec["id"],
                "blend": spec["blend"],
                "texture_accounting": accounting_by_id[spec["id"]],
            }
        )
        print("CREATED_MATERIAL", material.name, flush=True)

    # Master working copy: candidate 1 is the neutral surface baseline, while
    # candidates 2 and 3 remain available as named materials. This is not a
    # final selection.
    body.material_slots[0].material = created_materials["candidate_01_smooth"]
    manifest["master_blend"] = os.path.basename(MASTER_PATH)
    manifest["master_default_material"] = created_materials["candidate_01_smooth"].name

    manifest_text = bpy.data.texts.get("STAGE2_REFINEMENT_MANIFEST")
    if manifest_text is None:
        manifest_text = bpy.data.texts.new("STAGE2_REFINEMENT_MANIFEST")
    manifest_text.clear()
    manifest_text.write(json.dumps(manifest, indent=2) + "\n")

    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=MASTER_PATH, check_existing=False)
    print("SAVED", MASTER_PATH, flush=True)

    for spec in CANDIDATES:
        body.material_slots[0].material = created_materials[spec["id"]]
        target = os.path.join(SOURCE_DIR, spec["blend"])
        bpy.context.view_layer.update()
        bpy.ops.wm.save_as_mainfile(filepath=target, check_existing=False)
        print("SAVED", target, flush=True)

    # Leave the in-memory session on the master default; no further save.
    body.material_slots[0].material = created_materials["candidate_01_smooth"]
    bpy.context.view_layer.update()
    print("REFINEMENT_BLEND_PASS True", flush=True)


if __name__ == "__main__":
    main()
