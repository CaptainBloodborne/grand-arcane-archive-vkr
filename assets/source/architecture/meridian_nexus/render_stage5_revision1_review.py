#!/usr/bin/env python3
"""Render the Stage 5 revision 1 Meridian Nexus review set.

After renders, from the revision blend:

    blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5_revision1.blend \
        --python assets/source/architecture/meridian_nexus/render_stage5_revision1_review.py

Matching before renders, from the Stage 5 blend:

    blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5.blend \
        --python assets/source/architecture/meridian_nexus/render_stage5_revision1_review.py -- --before

Add `--test` for 420 px / 8 sample framing checks in /tmp/grand-arcane-archive.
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
    OUT_DIR = "/tmp/grand-arcane-archive/stage5_revision1_test_before" if BEFORE else "/tmp/grand-arcane-archive/stage5_revision1_test"
elif BEFORE:
    OUT_DIR = os.path.join(ROOT, "review", "stage5_revision1", "qa", "before")
else:
    OUT_DIR = os.path.join(ROOT, "review", "stage5_revision1", "renders")
QA_DIR = os.path.join(ROOT, "review", "stage5_revision1", "qa")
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

ELEMENT_CENTERS = {
    "fire": (-1.202458, -0.260365, 4.683022),
    "frost": (1.202458, 0.260365, 3.476977),
    "nature": (-0.651755, 0.629050, 3.051971),
    "arcane": (0.651755, -0.629050, 5.108029),
}
ELEMENT_DIRECTIONS = {
    "fire": (-4.15, -2.55, 5.15),
    "frost": (3.0, 2.1, 4.0),
    "nature": (-3.6, 1.4, 3.3),
    "arcane": (1.6, -3.1, 5.0),
}

AFTER_VIEWS = [
    ("01", "01_element_fire", ("element", "fire", 1.90, 85.0), "ELEMENT CLOSE-UP | FIRE"),
    ("02", "02_element_frost", ("element", "frost", 1.90, 85.0), "ELEMENT CLOSE-UP | FROST"),
    ("03", "03_element_nature", ("element", "nature", 1.75, 85.0), "ELEMENT CLOSE-UP | NATURE"),
    ("04", "04_element_arcane", ("element", "arcane", 1.90, 85.0), "ELEMENT CLOSE-UP | ARCANE"),
    ("05", "05_elements_group_south_east",
     ("new", (4.8, -4.8, 5.4), (0.0, 0.0, 4.2), 50.0),
     "ELEMENTS | SOUTH-EAST GROUP"),
    ("06", "06_elements_group_north_west",
     ("new", (-4.8, 4.8, 5.4), (0.0, 0.0, 4.2), 50.0),
     "ELEMENTS | NORTH-WEST GROUP"),
    ("07", "07_armillary_three_quarter",
     ("new", (4.7, -5.8, 5.7), (0.0, 0.0, 4.15), 60.0),
     "ARMILLARY | THREE-QUARTER"),
    ("08", "08_armillary_front",
     ("new", (0.0, -7.6, 4.35), (0.0, 0.0, 4.2), 65.0),
     "ARMILLARY | FRONT"),
    ("09", "09_armillary_rear",
     ("new", (0.0, 7.6, 4.35), (0.0, 0.0, 4.2), 65.0),
     "ARMILLARY | REAR"),
    ("10", "10_armillary_mechanical_detail",
     ("new", (-2.65, -1.55, 4.85), (-1.28, -0.12, 4.69), 100.0),
     "ARMILLARY | ELEMENT MOUNT INTEGRATION"),
    ("11", "11_monument_front", ("existing", "CAM | Front orthographic"), "MONUMENT | FRONT"),
    ("12", "12_monument_three_quarter", ("existing", "CAM | Three-quarter"), "MONUMENT | THREE-QUARTER"),
    ("13", "13_hall_context",
     ("new", (-4.8, -6.4, 2.9), (0.0, 0.0, 2.6), 30.0),
     "MONUMENT | HALL CONTEXT"),
]

BEFORE_VIEWS = [
    ("B01", "before_armillary_three_quarter",
     ("new", (4.7, -5.8, 5.7), (0.0, 0.0, 4.15), 60.0),
     "BEFORE | ARMILLARY THREE-QUARTER"),
    ("B02", "before_element_fire", ("element", "fire", 1.90, 85.0), "BEFORE | FIRE MINERAL BODY"),
]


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
    if spec[0] == "element":
        _, element, distance, lens = spec
        target = Vector(ELEMENT_CENTERS[element])
        direction = (Vector(ELEMENT_DIRECTIONS[element]) - target).normalized()
        return make_camera(
            "TMP | Revision 1 | element %s" % element,
            target + direction * distance,
            target,
            lens,
        )
    _, location, target, lens = spec
    return make_camera("TMP | Revision 1 | %s" % suffix, location, target, lens)


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    scene = activate_scene()
    prepare_scene(scene)
    views = BEFORE_VIEWS if BEFORE else AFTER_VIEWS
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
        "revision": 1,
        "before": BEFORE,
        "test": TEST,
        "blend": os.path.relpath(BLEND, ROOT),
        "scene": REVIEW_SCENE,
        "view_count": len(records),
        "records": records,
    }
    metadata = os.path.join(
        QA_DIR,
        ("render_before_revision1%s.json" % ("_test" if TEST else ""))
        if BEFORE
        else ("render_revision1%s.json" % ("_test" if TEST else "")),
    )
    with open(metadata, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
    print("RENDER_METADATA", metadata, flush=True)


if __name__ == "__main__":
    main()
