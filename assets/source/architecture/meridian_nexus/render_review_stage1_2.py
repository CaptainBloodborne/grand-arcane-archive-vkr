"""Render the Stage 1.2 Meridian Nexus review set.

Run from the repository root, reference first and final second:

    blender --background \
        assets/source/architecture/meridian_nexus/meridian_nexus_stage1_1.blend \
        --python assets/source/architecture/meridian_nexus/render_review_stage1_2.py \
        -- --stage1-1-reference

    blender --background \
        assets/source/architecture/meridian_nexus/meridian_nexus_stage1_2.blend \
        --python assets/source/architecture/meridian_nexus/render_review_stage1_2.py

The script does not save the .blend. It uses the existing Stage 1 review cameras
and lights for the full monument, foundation close-up and human-scale views, so
the Stage 1.1 reference and Stage 1.2 result share camera, lighting, exposure and
render settings. Temporary cameras are created only inside the render session
for the four elevations, the foundation-to-pedestal transition and the eight
foundation faces. ImageMagick (`magick`) composes the contact sheet and the
before/after sheets.
"""

import math
import os
import subprocess
import sys
import time

import bpy
from mathutils import Vector

SOURCE_DIR = os.path.dirname(bpy.data.filepath)
REVIEW_DIR = os.path.join(SOURCE_DIR, "review")
STAGE_DIR = os.path.join(REVIEW_DIR, "stage1_2")
REFERENCE_DIR = os.path.join(STAGE_DIR, "stage1_1_reference")
FACE_DIR = os.path.join(STAGE_DIR, "faces")
os.makedirs(STAGE_DIR, exist_ok=True)
os.makedirs(REFERENCE_DIR, exist_ok=True)
os.makedirs(FACE_DIR, exist_ok=True)

REFERENCE_MODE = "--stage1-1-reference" in sys.argv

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

# Match the Stage 1 / Stage 1.1 review render settings exactly.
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


def make_camera(name, location, target, ortho_scale=None, lens=None, sensor_fit="AUTO"):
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


def label_image(source, target, label, pointsize=26, south=False, resize="1200x1200"):
    args = [source]
    if resize:
        args += ["-resize", resize]
    args += [
        "-gravity",
        "south" if south else "north",
        "-background",
        "#101010",
        "-splice",
        "0x64",
        "-fill",
        "#efe7d4",
        "-pointsize",
        str(pointsize),
        "-annotate",
        "+0+14",
        label,
        target,
    ]
    run_magick(args)


def compose_pair(before, after, before_label, after_label, target):
    before_labeled = target.replace(".png", "_before_labeled.png")
    after_labeled = target.replace(".png", "_after_labeled.png")
    label_image(before, before_labeled, before_label, pointsize=24)
    label_image(after, after_labeled, after_label, pointsize=24)
    run_magick(
        [
            before_labeled,
            after_labeled,
            "+append",
            "-bordercolor",
            "#101010",
            "-border",
            "16x16",
            target,
        ]
    )
    for path in (before_labeled, after_labeled):
        os.remove(path)
    print("COMPOSED", target, flush=True)


def reference_shot(filename, camera, resolution, human=False):
    set_asset_visible(True)
    set_board_visible(False)
    set_human_visible(human)
    render_to(os.path.join(REFERENCE_DIR, filename), camera, resolution)


if REFERENCE_MODE:
    if bpy.data.filepath.endswith("meridian_nexus_stage1_2.blend"):
        raise RuntimeError("Reference mode must run against the Stage 1.1 source")
    print("REFERENCE_MODE", bpy.data.filepath, flush=True)
    reference_shot("01_full_monument.png", bpy.data.objects["CAM | Full monument preview"], 1500)
    reference_shot("02_foundation_close.png", bpy.data.objects["CAM | Foundation close"], 1500)
    transition_camera = make_camera(
        "TMP | Stage 1.2 transition",
        (2.2, -4.2, 1.55),
        (0.0, 0.0, 0.92),
        lens=80,
    )
    reference_shot("03_foundation_to_pedestal.png", transition_camera, 1400)
    reference_shot("04_human_scale.png", bpy.data.objects["CAM | Human scale"], 1500, human=True)
    for obj in [o for o in bpy.data.objects if o.name.startswith("TMP | Stage 1.2")]:
        bpy.data.objects.remove(obj, do_unlink=True)
    set_asset_visible(True)
    set_board_visible(False)
    set_human_visible(False)
    scene.camera = bpy.data.objects["CAM | Full monument preview"]
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    print("RENDER_DONE", REFERENCE_DIR, flush=True)
else:
    if not bpy.data.filepath.endswith("meridian_nexus_stage1_2.blend"):
        raise RuntimeError("Final mode must run against the Stage 1.2 source")
    print("FINAL_MODE", bpy.data.filepath, flush=True)

    set_asset_visible(True)
    set_board_visible(False)
    set_human_visible(False)

    shots = [
        ("01_full_monument.png", bpy.data.objects["CAM | Full monument preview"], 1500),
        ("02_foundation_close.png", bpy.data.objects["CAM | Foundation close"], 1500),
    ]
    for filename, camera, resolution in shots:
        render_to(os.path.join(STAGE_DIR, filename), camera, resolution)

    transition_camera = make_camera(
        "TMP | Stage 1.2 transition",
        (2.2, -4.2, 1.55),
        (0.0, 0.0, 0.92),
        lens=80,
    )
    render_to(os.path.join(STAGE_DIR, "03_foundation_to_pedestal.png"), transition_camera, 1400)

    front_camera = bpy.data.objects["CAM | Front orthographic"]
    right_camera = make_camera(
        "TMP | Stage 1.2 ortho right", (20.0, 0.0, 2.75), (0.0, 0.0, 2.75), ortho_scale=6.6
    )
    back_camera = make_camera(
        "TMP | Stage 1.2 ortho back", (0.0, 20.0, 2.75), (0.0, 0.0, 2.75), ortho_scale=6.6
    )
    left_camera = make_camera(
        "TMP | Stage 1.2 ortho left", (-20.0, 0.0, 2.75), (0.0, 0.0, 2.75), ortho_scale=6.6
    )
    for filename, camera in (
        ("04_orthographic_front.png", front_camera),
        ("05_orthographic_right.png", right_camera),
        ("06_orthographic_back.png", back_camera),
        ("07_orthographic_left.png", left_camera),
    ):
        render_to(os.path.join(STAGE_DIR, filename), camera, 1300)

    # Eight foundation face elevations. All eight are flush limestone in Stage
    # 1.2; the label records the face index and outward-normal azimuth.
    face_paths = []
    for index, face_angle in enumerate([22.5 + 45.0 * k for k in range(8)], start=1):
        theta = math.radians(face_angle)
        normal = Vector((math.cos(theta), math.sin(theta), 0.0))
        target = Vector((0.0, 0.0, 0.53))
        location = target + normal * 6.0
        camera = make_camera(
            "TMP | Stage 1.2 face %02d" % index,
            location,
            target,
            ortho_scale=1.45,
            sensor_fit="HORIZONTAL",
        )
        path = os.path.join(FACE_DIR, "face_%02d.png" % index)
        render_to(path, camera, (800, 600))
        face_paths.append(path)

    labeled_paths = []
    for index, path in enumerate(face_paths, start=1):
        face_angle = 22.5 + 45.0 * (index - 1)
        label = "FACE %d  |  %.1f DEG  |  FLUSH LIMESTONE" % (index, face_angle)
        labeled = path.replace(".png", "_labeled.png")
        label_image(path, labeled, label, pointsize=30, south=True, resize=None)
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
            os.path.join(STAGE_DIR, "08_foundation_face_contact_sheet.png"),
        ]
    )
    for path in labeled_paths:
        os.remove(path)

    set_human_visible(True)
    set_board_visible(False)
    render_to(os.path.join(STAGE_DIR, "09_human_scale.png"), bpy.data.objects["CAM | Human scale"], 1500)
    set_human_visible(False)

    # Remove the temporary render cameras before composition; the .blend is
    # never saved, but keeping the session tidy avoids leaking objects if a
    # later review pass reuses it.
    for obj in [o for o in bpy.data.objects if o.name.startswith("TMP | Stage 1.2")]:
        bpy.data.objects.remove(obj, do_unlink=True)

    reference_files = {
        "full": os.path.join(REFERENCE_DIR, "01_full_monument.png"),
        "foundation": os.path.join(REFERENCE_DIR, "02_foundation_close.png"),
        "transition": os.path.join(REFERENCE_DIR, "03_foundation_to_pedestal.png"),
        "human": os.path.join(REFERENCE_DIR, "04_human_scale.png"),
    }
    missing = [path for path in reference_files.values() if not os.path.isfile(path)]
    if missing:
        print("MISSING_REFERENCE", missing, flush=True)
    else:
        compose_pair(
            reference_files["foundation"],
            os.path.join(STAGE_DIR, "02_foundation_close.png"),
            "STAGE 1.1 - BEFORE  |  FOUNDATION CLOSE  |  same camera and lighting",
            "STAGE 1.2 - AFTER  |  FOUNDATION CLOSE  |  same camera and lighting",
            os.path.join(STAGE_DIR, "10_before_after_foundation.png"),
        )
        compose_pair(
            reference_files["human"],
            os.path.join(STAGE_DIR, "09_human_scale.png"),
            "STAGE 1.1 - BEFORE  |  1.8 m HUMAN SCALE  |  same camera and lighting",
            "STAGE 1.2 - AFTER  |  1.8 m HUMAN SCALE  |  same camera and lighting",
            os.path.join(STAGE_DIR, "11_before_after_human_scale.png"),
        )
        compose_pair(
            reference_files["full"],
            os.path.join(STAGE_DIR, "01_full_monument.png"),
            "STAGE 1.1 - BEFORE  |  FULL MONUMENT  |  same camera and lighting",
            "STAGE 1.2 - AFTER  |  FULL MONUMENT  |  same camera and lighting",
            os.path.join(STAGE_DIR, "12_before_after_full_monument.png"),
        )
        compose_pair(
            reference_files["transition"],
            os.path.join(STAGE_DIR, "03_foundation_to_pedestal.png"),
            "STAGE 1.1 - BEFORE  |  FOUNDATION TO PEDESTAL",
            "STAGE 1.2 - AFTER  |  FOUNDATION TO PEDESTAL",
            os.path.join(STAGE_DIR, "13_before_after_transition.png"),
        )

    # Restore saved defaults; this script never writes the .blend.
    set_asset_visible(True)
    set_board_visible(False)
    set_human_visible(False)
    scene.camera = bpy.data.objects["CAM | Full monument preview"]
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    print("RENDER_DONE", STAGE_DIR, flush=True)
