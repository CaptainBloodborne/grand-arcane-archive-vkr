#!/usr/bin/env python3
"""Render the clean studio deliverable set for THE ASTRAL WEAVE.

    blender --background --factory-startup --python render_final.py

CPU Cycles is deliberate: the isolated Blender on this workstation has an
unstable HIP path for long renders. Nothing is saved back into the source.
"""
from __future__ import annotations

from pathlib import Path
import os
import time

import bpy

PROJECT = str(Path(__file__).resolve().parent)
SOURCE = os.path.join(PROJECT, "astral_weave_tome.blend")
OUT = os.path.join(PROJECT, "renders")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=SOURCE)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 96
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.015
scene.cycles.use_denoising = True
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.color_depth = "8"
scene.render.image_settings.compression = 18

print("LOOK", scene.view_settings.look, "EXPOSURE", scene.view_settings.exposure)

shots = [
    ("CAM_Ortho_Front", 1200, 1500, "01_front_orthographic.png"),
    ("CAM_Ortho_Spine", 600, 1500, "02_spine_orthographic.png"),
    ("CAM_ThreeQuarter", 1400, 1600, "03_three_quarter.png"),
    ("CAM_Detail_TitleBadge", 1200, 1500, "04_typography_badge.png"),
    ("CAM_Detail_Badge", 1100, 1100, "05_badge_detail.png"),
]
for cam_name, rx, ry, filename in shots:
    scene.camera = bpy.data.objects[cam_name]
    scene.render.resolution_x = rx
    scene.render.resolution_y = ry
    scene.render.filepath = os.path.join(OUT, filename)
    start = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDERED", filename, "seconds", round(time.time() - start, 1))

print("DONE", OUT)
