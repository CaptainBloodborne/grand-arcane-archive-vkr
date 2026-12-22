"""Render the eight Stage 1 Meridian Nexus review views.

Run from the repository root:
    blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage1.blend \
        --python assets/source/architecture/meridian_nexus/render_review_stage1.py

The script does not save the .blend. It toggles review-only collections and
writes PNGs into review/.
"""

import bpy
import os
import time

SOURCE_DIR = os.path.dirname(bpy.data.filepath)
REVIEW_DIR = os.path.join(SOURCE_DIR, "review")
os.makedirs(REVIEW_DIR, exist_ok=True)

scene = bpy.data.scenes["Meridian Nexus | Review"]
if bpy.context.window_manager.windows:
    bpy.context.window_manager.windows[0].scene = scene

C_FOUND = bpy.data.collections["01 | Foundation"]
C_PED = bpy.data.collections["02 | Pedestal"]
C_ARM = bpy.data.collections["03 | Context | Armillary (temporary)"]
C_MOS = bpy.data.collections["04 | Context | Compass mosaic (temporary)"]
C_HUMAN = bpy.data.collections["05 | Reference | 1.8 m human"]
C_BOARD = bpy.data.collections["90b | Material board"]
C_SOURCE = bpy.data.collections["91 | Source | Compass medallion (hidden)"]
C_TMP = bpy.data.collections["99 | Temporary cutters"]

ASSET_COLLECTIONS = [C_FOUND, C_PED, C_ARM, C_MOS]

# Render quality
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.01
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.color_depth = "8"
scene.render.film_transparent = False
scene.render.use_persistent_data = True
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
scene.view_settings.exposure = 0.0

C_SOURCE.hide_render = True
C_SOURCE.hide_viewport = True
C_TMP.hide_render = True
C_TMP.hide_viewport = True
C_HUMAN.hide_render = True
C_BOARD.hide_render = True
for collection in ASSET_COLLECTIONS:
    collection.hide_render = False
for obj in C_HUMAN.objects:
    obj.hide_render = False
for obj in C_BOARD.objects:
    obj.hide_render = False


def set_asset_visible(visible):
    for collection in ASSET_COLLECTIONS:
        collection.hide_render = not visible


def set_board_visible(visible):
    C_BOARD.hide_render = not visible


def set_human_visible(visible):
    C_HUMAN.hide_render = not visible


shots = [
    {
        "name": "01_full_monument.png",
        "camera": "CAM | Full monument preview",
        "resolution": (1500, 1500),
        "asset": True,
        "human": False,
        "board": False,
    },
    {
        "name": "02_front_orthographic.png",
        "camera": "CAM | Front orthographic",
        "resolution": (1300, 1300),
        "asset": True,
        "human": False,
        "board": False,
    },
    {
        "name": "03_three_quarter.png",
        "camera": "CAM | Three-quarter",
        "resolution": (1500, 1500),
        "asset": True,
        "human": False,
        "board": False,
    },
    {
        "name": "04_foundation_close.png",
        "camera": "CAM | Foundation close",
        "resolution": (1500, 1500),
        "asset": True,
        "human": False,
        "board": False,
    },
    {
        "name": "05_pedestal_close.png",
        "camera": "CAM | Pedestal close",
        "resolution": (1500, 1500),
        "asset": True,
        "human": False,
        "board": False,
    },
    {
        "name": "06_bearing_close.png",
        "camera": "CAM | Bearing close",
        "resolution": (1400, 1400),
        "asset": True,
        "human": False,
        "board": False,
    },
    {
        "name": "07_materials.png",
        "camera": "CAM | Materials",
        "resolution": (1800, 1000),
        "asset": False,
        "human": False,
        "board": True,
    },
    {
        "name": "08_human_scale.png",
        "camera": "CAM | Human scale",
        "resolution": (1500, 1500),
        "asset": True,
        "human": True,
        "board": False,
    },
]

print("RENDER_START", scene.name, flush=True)
for shot in shots:
    set_asset_visible(shot["asset"])
    set_board_visible(shot["board"])
    set_human_visible(shot["human"])

    camera = bpy.data.objects[shot["camera"]]
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = shot["resolution"]
    output = os.path.join(REVIEW_DIR, shot["name"])
    scene.render.filepath = output

    started = time.time()
    bpy.ops.render.render(write_still=True)
    elapsed = time.time() - started
    print("RENDERED", output, "%.1fs" % elapsed, flush=True)

# Restore the saved defaults: board, human and source hidden; assets visible.
set_asset_visible(True)
set_board_visible(False)
set_human_visible(False)
scene.camera = bpy.data.objects["CAM | Full monument preview"]
scene.render.resolution_x = 1200
scene.render.resolution_y = 1200
print("RENDER_DONE", flush=True)
