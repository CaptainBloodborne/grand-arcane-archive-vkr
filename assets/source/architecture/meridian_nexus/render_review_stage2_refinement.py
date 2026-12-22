"""Render identical review views for the three Stage 2 refinement candidates.

Run against the refinement master working copy:

    blender --background \
        assets/source/architecture/meridian_nexus/meridian_nexus_stage2_refinement.blend \
        --python assets/source/architecture/meridian_nexus/render_review_stage2_refinement.py

Add `-- --test` for a small low-sample framing check. The full run renders ten
views per candidate at 1600 x 1600, Cycles CPU, 48 samples, with the preserved
AgX Medium High Contrast view transform and the preserved review lights. The
script never saves the .blend.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import time

import bpy
from mathutils import Vector

SOURCE_DIR = os.path.dirname(bpy.data.filepath)
REVIEW = os.path.join(SOURCE_DIR, "review", "stage2_refinement")
RENDER_ROOT = os.path.join(REVIEW, "renders")
SHEET_DIR = os.path.join(REVIEW, "contact_sheets")
TEST = "--test" in sys.argv
RESOLUTION = 700 if TEST else 1600
SAMPLES = 16 if TEST else 48
os.makedirs(RENDER_ROOT, exist_ok=True)
os.makedirs(SHEET_DIR, exist_ok=True)

MATERIAL_PROPERTY = "refinement_candidate_id"
GLOBE_BODY = "Globe | Celestial atlas body"

REVIEW_SCENE = "Meridian Nexus | Review"
scene = bpy.data.scenes[REVIEW_SCENE]
if bpy.context.window_manager.windows:
    bpy.context.window_manager.windows[0].scene = scene

C_FOUND = bpy.data.collections.get("01 | Foundation")
C_PED = bpy.data.collections.get("02 | Pedestal")
C_ARM = bpy.data.collections.get("03 | Context | Armillary (temporary)")
C_GLOBE = bpy.data.collections.get("03a | Celestial globe (Stage 2)")
C_MOS = bpy.data.collections.get("04 | Context | Compass mosaic (temporary)")
C_HUMAN = bpy.data.collections.get("05 | Reference | 1.8 m human")
C_BOARD = bpy.data.collections.get("90b | Material board")
C_SOURCE = bpy.data.collections.get("91 | Source | Compass medallion (hidden)")
C_TMP = bpy.data.collections.get("99 | Temporary cutters")

ASSET_COLLECTIONS = [C_FOUND, C_PED, C_ARM, C_MOS]

CANDIDATE_LABELS = {
    "candidate_01_smooth": "C1 SMOOTH SURFACE",
    "candidate_02_balanced": "C2 BALANCED CELESTIAL ATLAS",
    "candidate_03_rich": "C3 RICH CELESTIAL ATLAS",
}

VIEWS = [
    ("01_full_monument_three_quarter", "FULL MONUMENT | THREE-QUARTER"),
    ("02_full_monument_front_orthographic", "FULL MONUMENT | FRONT ORTHOGRAPHIC"),
    ("03_globe_isolated_front", "ISOLATED GLOBE | FRONT"),
    ("04_globe_isolated_three_quarter", "ISOLATED GLOBE | THREE-QUARTER"),
    ("05_globe_isolated_rear", "ISOLATED GLOBE | REAR"),
    ("06_constellation_closeup", "CONSTELLATION CLOSE-UP"),
    ("07_full_monument_5m", "FULL MONUMENT | 5 m"),
    ("08_full_monument_10m", "FULL MONUMENT | 10 m"),
    ("09_full_monument_15m", "FULL MONUMENT | 15 m"),
    ("10_surface_detail", "SURFACE DETAIL"),
]
TEST_VIEWS = {
    "01_full_monument_three_quarter",
    "03_globe_isolated_front",
    "04_globe_isolated_three_quarter",
    "05_globe_isolated_rear",
    "06_constellation_closeup",
    "07_full_monument_5m",
    "08_full_monument_10m",
    "09_full_monument_15m",
}


def set_visibility(full_asset, globe_only=False):
    for collection in ASSET_COLLECTIONS:
        if collection is not None:
            collection.hide_render = not full_asset
    if C_GLOBE is not None:
        C_GLOBE.hide_render = not (globe_only or full_asset)
    for collection in (C_HUMAN, C_BOARD, C_SOURCE, C_TMP):
        if collection is not None:
            collection.hide_render = True
    if C_ARM is not None:
        for obj in C_ARM.objects:
            obj.hide_render = False
    if C_GLOBE is not None:
        for obj in C_GLOBE.objects:
            obj.hide_render = False
    bpy.context.view_layer.update()


def make_camera(name, location, target, lens=55.0, ortho_scale=None, sensor_fit="AUTO"):
    data = bpy.data.cameras.new(name)
    if ortho_scale is not None:
        data.type = "ORTHO"
        data.ortho_scale = ortho_scale
    else:
        data.lens = lens
    data.sensor_fit = sensor_fit
    camera = bpy.data.objects.new(name, data)
    scene.collection.objects.link(camera)
    camera.location = Vector(location)
    camera.rotation_euler = (
        Vector(target) - camera.location
    ).to_track_quat("-Z", "Y").to_euler()
    return camera


def surface_view(lon_deg, lat_deg, distance, lens=70.0):
    longitude = math.radians(lon_deg)
    latitude = math.radians(lat_deg)
    direction = Vector(
        (
            math.cos(latitude) * math.sin(longitude),
            -math.cos(latitude) * math.cos(longitude),
            math.sin(latitude),
        )
    )
    center = Vector((0.0, 0.0, 4.08))
    return make_camera(
        "TMP | Refinement surface %.1f %.1f" % (lon_deg, lat_deg),
        center + direction * distance,
        center + direction * 0.94,
        lens=lens,
    )


def candidate_materials():
    materials = {}
    for material in bpy.data.materials:
        candidate = material.get(MATERIAL_PROPERTY)
        if candidate:
            materials[candidate] = material
    if set(materials) != set(CANDIDATE_LABELS):
        raise RuntimeError("Candidate materials not found: %s" % sorted(materials))
    return materials


def render_to(path, camera):
    scene.camera = camera
    scene.render.resolution_x = RESOLUTION
    scene.render.resolution_y = RESOLUTION
    scene.render.resolution_percentage = 100
    scene.render.filepath = path
    started = time.time()
    bpy.ops.render.render(write_still=True)
    elapsed = time.time() - started
    print("RENDERED", path, "%.1fs" % elapsed, flush=True)
    return elapsed


def run_magick(args):
    subprocess.run(["magick"] + args, check=True)


def label_image(source, target, label, resize):
    run_magick(
        [
            source,
            "-resize",
            resize,
            "-gravity",
            "north",
            "-background",
            "#101010",
            "-splice",
            "0x54",
            "-fill",
            "#efe7d4",
            "-pointsize",
            "17",
            "-annotate",
            "+0+11",
            label,
            target,
        ]
    )


def compose_sheet(rows, target, tile, geometry="700x700+10+10"):
    labeled = []
    for source, label in rows:
        output = source + ".labeled.png"
        label_image(source, output, label, "700x700")
        labeled.append(output)
    run_magick(
        ["montage"]
        + labeled
        + [
            "-tile",
            tile,
            "-geometry",
            geometry,
            "-background",
            "#101010",
            target,
        ]
    )
    for path in labeled:
        os.remove(path)
    print("COMPOSED", target, flush=True)


def main():
    if not os.path.basename(bpy.data.filepath).startswith(
        "meridian_nexus_stage2_refinement"
    ):
        raise RuntimeError("Run against the refinement working copy")
    body = bpy.data.objects[GLOBE_BODY]
    materials = candidate_materials()
    original_material = body.material_slots[0].material

    scene.render.engine = "CYCLES"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.film_transparent = False
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.cycles.samples = SAMPLES
    scene.cycles.device = "CPU"
    print(
        "RENDER_SETTINGS",
        scene.render.engine,
        RESOLUTION,
        SAMPLES,
        scene.view_settings.view_transform,
        scene.view_settings.look,
        flush=True,
    )

    cameras = {
        "three_quarter": bpy.data.objects["CAM | Three-quarter"],
        "front_orthographic": bpy.data.objects["CAM | Front orthographic"],
        "globe_front": make_camera(
            "TMP | Refinement globe front",
            (0.0, -3.4, 4.08),
            (0.0, 0.0, 4.08),
            lens=55.0,
        ),
        "globe_three_quarter": make_camera(
            "TMP | Refinement globe three quarter",
            (2.0, -2.8, 4.55),
            (0.0, 0.0, 4.08),
            lens=55.0,
        ),
        "globe_rear": make_camera(
            "TMP | Refinement globe rear",
            (0.0, 3.4, 4.08),
            (0.0, 0.0, 4.08),
            lens=55.0,
        ),
        "constellation": surface_view(-8.0, 18.0, 2.6, lens=70.0),
        "surface": surface_view(22.0, 27.0, 1.65, lens=95.0),
    }
    for distance, lens, target_z, key in (
        (5.0, 16.0, 2.30, "ground_5"),
        (10.0, 35.0, 3.25, "ground_10"),
        (15.0, 50.0, 3.25, "ground_15"),
    ):
        cameras[key] = make_camera(
            "TMP | Refinement ground %.0fm" % distance,
            (0.0, -distance, 1.7),
            (0.0, 0.0, target_z),
            lens=lens,
            sensor_fit="VERTICAL",
        )

    view_camera = {
        "01_full_monument_three_quarter": ("full", cameras["three_quarter"]),
        "02_full_monument_front_orthographic": ("full", cameras["front_orthographic"]),
        "03_globe_isolated_front": ("globe", cameras["globe_front"]),
        "04_globe_isolated_three_quarter": ("globe", cameras["globe_three_quarter"]),
        "05_globe_isolated_rear": ("globe", cameras["globe_rear"]),
        "06_constellation_closeup": ("globe", cameras["constellation"]),
        "07_full_monument_5m": ("full", cameras["ground_5"]),
        "08_full_monument_10m": ("full", cameras["ground_10"]),
        "09_full_monument_15m": ("full", cameras["ground_15"]),
        "10_surface_detail": ("globe", cameras["surface"]),
    }

    manifest = {
        "schema": "meridian_nexus_stage2_refinement_render_manifest_v1",
        "source_blend": os.path.basename(bpy.data.filepath),
        "render_settings": {
            "engine": scene.render.engine,
            "resolution": [RESOLUTION, RESOLUTION],
            "samples": SAMPLES,
            "device": scene.cycles.device,
            "view_transform": scene.view_settings.view_transform,
            "look": scene.view_settings.look,
        },
        "views": [{"file": name, "label": label} for name, label in VIEWS],
        "candidates": {},
        "test_mode": TEST,
    }

    for candidate_id, label in CANDIDATE_LABELS.items():
        material = materials[candidate_id]
        body.material_slots[0].material = material
        bpy.context.view_layer.update()
        candidate_dir = (
            os.path.join(RENDER_ROOT, "test", candidate_id)
            if TEST
            else os.path.join(RENDER_ROOT, candidate_id)
        )
        os.makedirs(candidate_dir, exist_ok=True)
        rows = []
        times = {}
        for view_id, view_label in VIEWS:
            if TEST and view_id not in TEST_VIEWS:
                continue
            visibility, camera = view_camera[view_id]
            set_visibility(full_asset=(visibility == "full"), globe_only=(visibility == "globe"))
            path = os.path.join(candidate_dir, view_id + ".png")
            times[view_id] = round(render_to(path, camera), 2)
            rows.append((path, "%s | %s" % (label, view_label)))
        manifest["candidates"][candidate_id] = {
            "label": label,
            "material": material.name,
            "emission_strength": float(
                next(
                    node
                    for node in material.node_tree.nodes
                    if node.type == "BSDF_PRINCIPLED"
                ).inputs["Emission Strength"].default_value
            ),
            "render_seconds": times,
            "directory": os.path.relpath(candidate_dir, REVIEW),
        }
        if TEST:
            compose_sheet(
                rows,
                os.path.join(SHEET_DIR, "%s_test_sheet.png" % candidate_id),
                "4x2",
                "700x700+10+10",
            )
        else:
            compose_sheet(
                rows,
                os.path.join(SHEET_DIR, "contact_sheet_%s.png" % candidate_id),
                "5x2",
                "700x700+10+10",
            )
            comparison_rows = [
                (
                    os.path.join(RENDER_ROOT, candidate_id, view_id + ".png"),
                    "%s | %s" % (label, view_label),
                )
                for view_id, view_label in VIEWS
            ]
            compose_sheet(
                comparison_rows,
                os.path.join(SHEET_DIR, "contact_sheet_%s_large.png" % candidate_id),
                "5x2",
                "620x620+8+8",
            )
        print("CANDIDATE_DONE", candidate_id, flush=True)

    if not TEST:
        # One comparison sheet per required view, and one large all-candidate
        # overview. Identical cameras make these directly comparable.
        overview_rows = []
        for view_id, view_label in VIEWS:
            view_rows = []
            for candidate_id, label in CANDIDATE_LABELS.items():
                path = os.path.join(RENDER_ROOT, candidate_id, view_id + ".png")
                view_rows.append((path, "%s | %s" % (label, view_label)))
                overview_rows.append(
                    (path, "%s | %s" % (label.split(" ", 1)[0], view_label))
                )
            compose_sheet(
                view_rows,
                os.path.join(SHEET_DIR, "comparison_%s.png" % view_id),
                "3x1",
                "760x760+10+10",
            )
        compose_sheet(
            overview_rows,
            os.path.join(SHEET_DIR, "contact_sheet_candidate_comparison.png"),
            "3x10",
            "520x520+6+6",
        )

        atlas_rows = []
        for candidate_id, label in CANDIDATE_LABELS.items():
            path = os.path.join(
                REVIEW, candidate_id, "flattened_atlas.png"
            )
            target = os.path.join(SHEET_DIR, "%s_atlas_700.png" % candidate_id)
            label_image(path, target, "%s | FLATTENED ATLAS" % label, "1400x700")
            atlas_rows.append(target)
        run_magick(
            atlas_rows
            + [
                "-append",
                "-bordercolor",
                "#101010",
                "-border",
                "16x16",
                os.path.join(SHEET_DIR, "contact_sheet_atlas_comparison.png"),
            ]
        )
        for path in atlas_rows:
            os.remove(path)
        print("COMPOSED", "contact_sheet_atlas_comparison.png", flush=True)

    with open(os.path.join(REVIEW, "render_manifest.json"), "w", encoding="utf-8") as handle:
        handle.write(json.dumps(manifest, indent=2) + "\n")

    body.material_slots[0].material = original_material
    for obj in [o for o in bpy.data.objects if o.name.startswith("TMP | Refinement")]:
        bpy.data.objects.remove(obj, do_unlink=True)
    set_visibility(full_asset=True)
    scene.camera = bpy.data.objects["CAM | Full monument preview"]
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    print("REFINEMENT_RENDER_DONE", RENDER_ROOT, flush=True)


if __name__ == "__main__":
    main()
