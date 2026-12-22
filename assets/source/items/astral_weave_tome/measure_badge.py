#!/usr/bin/env python3
"""Measure the actual projected silhouette of the cover badge.

Run with Blender:
    blender --background --factory-startup --python measure_badge.py

The mask render is intentionally a separate scene so the source file is never
modified. The alpha sum is used instead of a hard pixel count to include
anti-aliased edge coverage.
"""
from __future__ import annotations

from pathlib import Path
import json
import os

import bpy
from mathutils import Vector

PROJECT = str(Path(__file__).resolve().parent)
SOURCE = os.path.join(PROJECT, "astral_weave_tome.blend")
MEASUREMENTS = os.path.join(PROJECT, "measurements.json")
MASK_PATH = os.path.join(PROJECT, "analysis", "badge_cover_mask.png")

bpy.ops.wm.open_mainfile(filepath=SOURCE)
source_scene = bpy.context.scene
os.makedirs(os.path.dirname(MASK_PATH), exist_ok=True)

badge_names = [
    "Badge_Cover_Arcane_Ring_Outer",
    "Badge_Cover_Arcane_Ring_Inner",
    "Badge_Cover_Arcane_Compass",
    "Badge_Cover_Arcane_Jewel",
]
originals = [bpy.data.objects[n] for n in badge_names]

mask_scene = bpy.data.scenes.new("MEASURE | Cover badge mask")
mask_col = mask_scene.collection

for src in originals:
    dup = src.copy()
    dup.data = src.data.copy()
    dup.parent = None
    dup.matrix_world = src.matrix_world.copy()
    dup.hide_render = False
    mask_col.objects.link(dup)
    for mat in list(dup.data.materials):
        pass
    # A flat white emission mask is independent of scene lighting.
    dup.data.materials.clear()
    mask = bpy.data.materials.get("MEASURE | White mask")
    if mask is None:
        mask = bpy.data.materials.new("MEASURE | White mask")
        mask.use_nodes = True
        nt = mask.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (1, 1, 1, 1)
        em.inputs["Strength"].default_value = 1.0
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    dup.data.materials.append(mask)

cam_data = bpy.data.cameras.new("MEASURE | Ortho front")
cam_data.type = "ORTHO"
cam_data.ortho_scale = source_scene.camera.data.ortho_scale if source_scene.camera else 0.405
cam = bpy.data.objects.new("MEASURE | Ortho front", cam_data)
mask_col.objects.link(cam)
cam.location = (0.0, -1.2, 0.17)
cam.rotation_euler = (Vector((0.0, 0.0, 0.17)) - cam.location).to_track_quat("-Z", "Y").to_euler()
mask_scene.camera = cam

mask_scene.render.engine = "CYCLES"
mask_scene.cycles.device = "CPU"
mask_scene.cycles.samples = 4
mask_scene.cycles.use_denoising = False
mask_scene.render.film_transparent = True
mask_scene.render.resolution_x = 1200
mask_scene.render.resolution_y = 1500
mask_scene.render.resolution_percentage = 100
mask_scene.render.image_settings.file_format = "PNG"
mask_scene.render.image_settings.color_mode = "RGBA"
mask_scene.render.image_settings.color_depth = "8"
mask_scene.render.filepath = MASK_PATH
bpy.ops.render.render(write_still=True, scene=mask_scene.name)

# Calibrate metres per pixel from the orthographic camera. Blender's AUTO
# sensor fit spans the larger image dimension; the source mask is portrait.
cam_data = cam.data
if cam_data.sensor_fit == "HORIZONTAL":
    pixel_m = cam_data.ortho_scale / mask_scene.render.resolution_x
elif cam_data.sensor_fit == "VERTICAL":
    pixel_m = cam_data.ortho_scale / mask_scene.render.resolution_y
else:
    pixel_m = cam_data.ortho_scale / max(mask_scene.render.resolution_x,
                                         mask_scene.render.resolution_y)

from PIL import Image
import numpy as np

rgba = np.asarray(Image.open(MASK_PATH).convert("RGBA"), dtype=np.float32) / 255.0
alpha = rgba[..., 3]
alpha_area_px = float(alpha.sum())
hard_pixels = int((alpha >= 0.5).sum())
area_m2 = alpha_area_px * pixel_m * pixel_m
cover_area = 0.245 * 0.340
ys, xs = np.where(alpha >= 0.5)
if len(xs):
    bbox_w = (xs.max() - xs.min() + 1) * pixel_m
    bbox_h = (ys.max() - ys.min() + 1) * pixel_m
else:
    bbox_w = bbox_h = 0.0

report = {
    "method": "orthographic Cycles alpha mask, alpha-sum area (1200x1500)",
    "mask_path": os.path.relpath(MASK_PATH, PROJECT),
    "mask_resolution": [1200, 1500],
    "metres_per_pixel": round(pixel_m, 9),
    "book_height_pixels": round(0.34 / pixel_m, 2),
    "silhouette_pixels_alpha_sum": round(alpha_area_px, 2),
    "silhouette_pixels_at_50pct": hard_pixels,
    "silhouette_area_m2": round(area_m2, 8),
    "cover_face_area_m2": round(cover_area, 8),
    "silhouette_coverage_pct": round(area_m2 / cover_area * 100, 3),
    "silhouette_bbox_m": [round(bbox_w, 5), round(bbox_h, 5)],
    "nominal_badge_bbox_m": 0.092,
}

with open(MEASUREMENTS) as f:
    data = json.load(f)
data["badge_silhouette"] = report
with open(MEASUREMENTS, "w") as f:
    json.dump(data, f, indent=2)
print(json.dumps(report, indent=2))
