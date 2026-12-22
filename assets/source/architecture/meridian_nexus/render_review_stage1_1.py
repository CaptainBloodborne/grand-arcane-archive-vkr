"""Render the Stage 1.1 Meridian Nexus review set.

Run from the repository root:
    blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage1_1.blend \
        --python assets/source/architecture/meridian_nexus/render_review_stage1_1.py

The script does not save the .blend. It uses the existing Stage 1 review
cameras and lights for the full monument and pedestal close-up, so those two
images are directly comparable with review/01_full_monument.png and
review/05_pedestal_close.png. It creates temporary orthographic cameras for the
four 90-degree elevations and the eight panel faces, then composes the contact
sheet and the identical-camera before/after sheet with ImageMagick.
"""

import math
import os
import subprocess
import time

import bpy
from mathutils import Vector

SOURCE_DIR = os.path.dirname(bpy.data.filepath)
REVIEW_DIR = os.path.join(SOURCE_DIR, "review")
STAGE_DIR = os.path.join(REVIEW_DIR, "stage1_1")
FACE_DIR = os.path.join(STAGE_DIR, "faces")
os.makedirs(STAGE_DIR, exist_ok=True)
os.makedirs(FACE_DIR, exist_ok=True)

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

# Match the Stage 1 review render settings.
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


def make_camera(name, location, target, ortho_scale):
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = ortho_scale
    camera = bpy.data.objects.new(name, data)
    scene.collection.objects.link(camera)
    camera.location = Vector(location)
    direction = Vector(target) - Vector(location)
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return camera


def render_to(path, camera, resolution):
    scene.camera = camera
    if isinstance(resolution, int):
        scene.render.resolution_x = resolution
        scene.render.resolution_y = resolution
    else:
        scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.filepath = path
    started = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path, "%.1fs" % (time.time() - started), flush=True)


def run_magick(args):
    subprocess.run(["magick"] + args, check=True)


# Four orthographic elevations at 90-degree intervals. The front camera is the
# original Stage 1 camera; the other three are temporary and use its scale.
front_camera = bpy.data.objects["CAM | Front orthographic"]
right_camera = make_camera(
    "TMP | Stage 1.1 ortho right", (20.0, 0.0, 2.75), (0.0, 0.0, 2.75), 6.6
)
back_camera = make_camera(
    "TMP | Stage 1.1 ortho back", (0.0, 20.0, 2.75), (0.0, 0.0, 2.75), 6.6
)
left_camera = make_camera(
    "TMP | Stage 1.1 ortho left", (-20.0, 0.0, 2.75), (0.0, 0.0, 2.75), 6.6
)

set_asset_visible(True)
set_board_visible(False)
set_human_visible(False)

shots = [
    ("01_full_monument.png", bpy.data.objects["CAM | Full monument preview"], 1500),
    ("02_pedestal_close.png", bpy.data.objects["CAM | Pedestal close"], 1500),
    ("03_orthographic_front.png", front_camera, 1300),
    ("04_orthographic_right.png", right_camera, 1300),
    ("05_orthographic_back.png", back_camera, 1300),
    ("06_orthographic_left.png", left_camera, 1300),
]
for filename, camera, resolution in shots:
    render_to(os.path.join(STAGE_DIR, filename), camera, resolution)

# Eight face elevations for the panel contact sheet.
face_angles = [22.5 + 45.0 * k for k in range(8)]
face_types = ["decorated", "plain"] * 4
face_paths = []
for index, (angle, kind) in enumerate(zip(face_angles, face_types), start=1):
    theta = math.radians(angle)
    normal = Vector((math.cos(theta), math.sin(theta), 0.0))
    target = Vector((0.0, 0.0, 1.67))
    location = target + normal * 6.0
    camera = make_camera("TMP | Stage 1.1 face %02d" % index, location, target, 0.98)
    camera.data.sensor_fit = "VERTICAL"
    path = os.path.join(FACE_DIR, "face_%02d.png" % index)
    render_to(path, camera, (600, 900))
    face_paths.append(path)

# Contact sheet: label each face with its number, normal angle and panel type.
labeled_paths = []
for index, (path, angle, kind) in enumerate(zip(face_paths, face_angles, face_types), start=1):
    label = "FACE %d  |  %.1f deg  |  %s" % (index, angle, kind.upper())
    labeled = path.replace(".png", "_labeled.png")
    run_magick(
        [
            path,
            "-gravity",
            "south",
            "-background",
            "#101010",
            "-splice",
            "0x72",
            "-fill",
            "#efe7d4",
            "-pointsize",
            "30",
            "-annotate",
            "+0+16",
            label,
            labeled,
        ]
    )
    labeled_paths.append(labeled)

run_magick(
    ["montage"]
    + labeled_paths
    + [
        "-tile",
        "4x2",
        "-geometry",
        "+12+12",
        "-background",
        "#101010",
        os.path.join(STAGE_DIR, "07_face_contact_sheet.png"),
    ]
)
for path in labeled_paths:
    os.remove(path)

# Identical-camera before/after pedestal comparison.
before = os.path.join(REVIEW_DIR, "05_pedestal_close.png")
after = os.path.join(STAGE_DIR, "02_pedestal_close.png")
before_labeled = os.path.join(STAGE_DIR, "comparison_before_labeled.png")
after_labeled = os.path.join(STAGE_DIR, "comparison_after_labeled.png")
for source, target, label in (
    (before, before_labeled, "STAGE 1 - BEFORE  |  same camera and lighting"),
    (after, after_labeled, "STAGE 1.1 - AFTER  |  same camera and lighting"),
):
    run_magick(
        [
            source,
            "-resize",
            "1200x1200",
            "-gravity",
            "north",
            "-background",
            "#101010",
            "-splice",
            "0x74",
            "-fill",
            "#efe7d4",
            "-pointsize",
            "30",
            "-annotate",
            "+0+18",
            label,
            target,
        ]
    )
run_magick(
    [
        before_labeled,
        after_labeled,
        "+append",
        "-bordercolor",
        "#101010",
        "-border",
        "16x16",
        os.path.join(STAGE_DIR, "08_before_after_pedestal.png"),
    ]
)
for path in (before_labeled, after_labeled):
    os.remove(path)

# Restore saved defaults; this script never writes the .blend.
set_asset_visible(True)
set_board_visible(False)
set_human_visible(False)
scene.camera = bpy.data.objects["CAM | Full monument preview"]
scene.render.resolution_x = 1200
scene.render.resolution_y = 1200
print("RENDER_DONE", STAGE_DIR, flush=True)
