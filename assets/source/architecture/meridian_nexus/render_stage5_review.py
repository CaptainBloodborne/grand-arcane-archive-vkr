#!/usr/bin/env python3
"""Render the Stage 5 Meridian Nexus review set.

Stage 5 views (25 files including three before/after comparisons):

    blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5.blend \
        --python assets/source/architecture/meridian_nexus/render_stage5_review.py

Before images for the three comparisons, from the approved Stage 2 source:

    blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage2_refinement_pass2_c_maximum.blend \
        --python assets/source/architecture/meridian_nexus/render_stage5_review.py -- --before

Add `--test` for 420 px / 8 sample framing checks in /tmp/grand-arcane-archive/stage5_test.
The script never saves the .blend.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

import bpy
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
BEFORE = "--before" in ARGS
TEST = "--test" in ARGS

BLEND = bpy.data.filepath
ROOT = os.path.abspath(os.path.join(os.path.dirname(BLEND), "..", "..", "..", ".."))
if TEST:
    OUT_DIR = "/tmp/grand-arcane-archive/stage5_test_before" if BEFORE else "/tmp/grand-arcane-archive/stage5_test"
elif BEFORE:
    OUT_DIR = os.path.join(ROOT, "review", "stage5", "qa", "before")
else:
    OUT_DIR = os.path.join(ROOT, "review", "stage5", "renders")
QA_DIR = os.path.join(ROOT, "review", "stage5", "qa")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(QA_DIR, exist_ok=True)

REVIEW_SCENE = "Meridian Nexus | Review"
SIZE = 420 if TEST else 1200
SAMPLES = 8 if TEST else 48

HIDE_COLLECTIONS = (
    "05 | Reference | 1.8 m human",
    "90b | Material board",
    "91 | Source | Compass medallion (hidden)",
    "99 | Temporary cutters",
)

# id, file stem, camera, label.  Camera is ("existing", name) or
# ("new", location, target, lens).
FULL_VIEWS = [
    ("01", "01_full_monument_front", ("existing", "CAM | Front orthographic"),
     "FULL MONUMENT | FRONT ELEVATION"),
    ("02", "02_full_monument_three_quarter", ("existing", "CAM | Three-quarter"),
     "FULL MONUMENT | THREE-QUARTER"),
    ("03", "03_full_monument_rear_three_quarter",
     ("new", (6.4, 8.4, 4.9), (0.0, 0.0, 2.9), 60.0),
     "FULL MONUMENT | REAR THREE-QUARTER"),
    ("04", "04_full_monument_west_lateral",
     ("new", (-10.2, 0.0, 3.6), (0.0, 0.0, 2.9), 60.0),
     "FULL MONUMENT | WEST LATERAL"),
    ("05", "05_full_monument_east_lateral",
     ("new", (10.2, 0.0, 3.6), (0.0, 0.0, 2.9), 60.0),
     "FULL MONUMENT | EAST LATERAL"),
]

ARMILLARY_VIEWS = [
    ("06", "06_armillary_three_quarter",
     ("new", (4.7, -5.8, 5.7), (0.0, 0.0, 4.15), 60.0),
     "ARMILLARY | THREE-QUARTER"),
    ("07", "07_armillary_front",
     ("new", (0.0, -7.6, 4.35), (0.0, 0.0, 4.2), 65.0),
     "ARMILLARY | FRONT"),
    ("08", "08_armillary_rear",
     ("new", (0.0, 7.6, 4.35), (0.0, 0.0, 4.2), 65.0),
     "ARMILLARY | REAR"),
    ("09", "09_armillary_top",
     ("new", (2.8, -4.6, 7.4), (0.0, 0.0, 4.1), 55.0),
     "ARMILLARY | TOP THREE-QUARTER"),
    ("10", "10_armillary_bearing_detail",
     ("new", (1.5, -3.3, 3.05), (0.0, 0.0, 2.95), 75.0),
     "ARMILLARY | SOUTH BEARING AND COLUMN"),
    ("11", "11_armillary_crown_detail",
     ("new", (0.8, -2.6, 5.7), (0.0, 0.0, 5.36), 90.0),
     "ARMILLARY | NORTH BEARING AND CROWN HANGER"),
    ("12", "12_armillary_guide_detail",
     ("new", (1.62, -1.3, 4.58), (1.281, 0.0, 3.926), 115.0),
     "ARMILLARY | ECLIPTIC GUIDE ROLLER"),
]

ELEMENT_VIEWS = [
    ("13", "13_element_fire",
     ("new", (-4.15, -2.55, 5.15), (-1.202458, -0.260365, 4.683022), 85.0),
     "ELEMENT | FIRE CARNELIAN"),
    ("14", "14_element_frost",
     ("new", (3.0, 2.1, 4.0), (1.202458, 0.260365, 3.476977), 85.0),
     "ELEMENT | FROST QUARTZ"),
    ("15", "15_element_nature",
     ("new", (-3.6, 1.4, 3.3), (-0.651755, 0.62905, 3.15), 70.0),
     "ELEMENT | NATURE JADE"),
    ("16", "16_element_arcane",
     ("new", (2.2, -2.5, 6.1), (0.651755, -0.62905, 5.108029), 85.0),
     "ELEMENT | ARCANE FLUORITE"),
    ("17", "17_elements_group_south",
     ("new", (4.8, -4.8, 5.4), (0.0, 0.0, 4.2), 50.0),
     "ELEMENTS | SOUTH-EAST GROUP"),
    ("18", "18_elements_group_north",
     ("new", (-4.8, 4.8, 4.8), (0.0, 0.0, 4.2), 50.0),
     "ELEMENTS | NORTH-WEST GROUP"),
]

SPATIAL_VIEWS = [
    ("19", "19_context_5m_eye_level",
     ("new", (0.0, -5.0, 1.65), (0.0, 0.0, 3.0), 24.0),
     "SPATIAL | 5 m EYE-LEVEL APPROACH"),
    ("20", "20_context_hall_wide",
     ("new", (-4.8, -6.4, 2.9), (0.0, 0.0, 2.6), 30.0),
     "SPATIAL | HALL CONTEXT"),
    ("21", "21_context_high_three_quarter",
     ("new", (5.0, -6.6, 5.6), (0.0, 0.0, 2.5), 32.0),
     "SPATIAL | HIGH THREE-QUARTER WITH MOSAIC"),
    ("22", "22_context_east_5m",
     ("new", (5.2, 0.0, 1.7), (0.0, 0.0, 3.0), 24.0),
     "SPATIAL | 5 m EAST EYE-LEVEL"),
]

COMPARISON_VIEWS = [
    ("23", "23_compare_full_front", ("existing", "CAM | Front orthographic"),
     "BEFORE / AFTER | FRONT ELEVATION"),
    ("24", "24_compare_three_quarter", ("existing", "CAM | Three-quarter"),
     "BEFORE / AFTER | THREE-QUARTER"),
    ("25", "25_compare_bearing_detail", ("existing", "CAM | Bearing close"),
     "BEFORE / AFTER | SOUTH BEARING"),
]

STAGE5_VIEWS = FULL_VIEWS + ARMILLARY_VIEWS + ELEMENT_VIEWS + SPATIAL_VIEWS + COMPARISON_VIEWS
BEFORE_VIEWS = COMPARISON_VIEWS


def activate_scene():
    scene = bpy.data.scenes[REVIEW_SCENE]
    if bpy.context.window_manager.windows:
        bpy.context.window_manager.windows[0].scene = scene
    else:
        bpy.context.scene = scene
    return scene


def prepare_scene(scene):
    for name in HIDE_COLLECTIONS:
        collection = bpy.data.collections.get(name)
        if collection is not None:
            collection.hide_render = True
    for name in ("03 | Context | Armillary (temporary)", "03 | Armillary mechanism (Stage 5)"):
        collection = bpy.data.collections.get(name)
        if collection is not None:
            collection.hide_render = False
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.render.resolution_x = SIZE
    scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    bpy.context.view_layer.update()


def make_camera(name, location, target, lens):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_fit = "AUTO"
    camera = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(camera)
    camera.location = Vector(location)
    camera.rotation_euler = (
        Vector(target) - camera.location
    ).to_track_quat("-Z", "Y").to_euler()
    return camera


def resolve_camera(spec, suffix):
    if spec[0] == "existing":
        camera = bpy.data.objects.get(spec[1])
        if camera is None:
            raise RuntimeError("Missing review camera: %s" % spec[1])
        return camera
    _, location, target, lens = spec
    return make_camera("TMP | Stage 5 | %s" % suffix, location, target, lens)


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    scene = activate_scene()
    prepare_scene(scene)
    views = BEFORE_VIEWS if BEFORE else STAGE5_VIEWS
    records = []
    for view_id, stem, spec, label in views:
        camera = resolve_camera(spec, stem)
        scene.camera = camera
        path = os.path.join(OUT_DIR, stem + ".png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        record = {
            "id": view_id,
            "file": os.path.relpath(path, ROOT),
            "label": label,
            "camera": camera.name,
            "camera_location": [round(float(v), 6) for v in camera.matrix_world.translation],
            "camera_rotation_euler": [round(float(v), 6) for v in camera.rotation_euler],
            "lens_mm": round(float(camera.data.lens), 3),
            "resolution": [SIZE, SIZE],
            "samples": SAMPLES,
            "sha256": sha256(path) if os.path.exists(path) else None,
        }
        records.append(record)
        print("RENDER", path, flush=True)
    payload = {
        "stage": 5,
        "before": BEFORE,
        "test": TEST,
        "blend": os.path.relpath(BLEND, ROOT),
        "scene": REVIEW_SCENE,
        "view_count": len(records),
        "records": records,
    }
    metadata = os.path.join(
        QA_DIR,
        ("render_before%s.json" % ("_test" if TEST else ""))
        if BEFORE
        else ("render_stage5%s.json" % ("_test" if TEST else "")),
    )
    with open(metadata, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
    print("RENDER_METADATA", metadata, flush=True)


if __name__ == "__main__":
    main()
