"""Render the Stage 2 Meridian Nexus celestial globe review set.

Run from the repository root, Stage 1.2 reference first and Stage 2 second:

    blender --background \
        assets/source/architecture/meridian_nexus/meridian_nexus_stage1_2.blend \
        --python assets/source/architecture/meridian_nexus/render_review_stage2.py \
        -- --stage1-2-reference

    blender --background \
        assets/source/architecture/meridian_nexus/meridian_nexus_stage2.blend \
        --python assets/source/architecture/meridian_nexus/render_review_stage2.py

The script never saves the .blend. It uses the saved review render settings
(Cycles CPU, 1200 x 1200, 48 samples, AgX Medium High Contrast) and the
preserved review lights. Temporary cameras exist only inside the render
session. The emission diagnostic temporarily assigns a copied material with
Emission Strength 2.5, then restores the static zero-emission material.
"""

from __future__ import annotations

import math
import os
import shutil
import subprocess
import sys
import time

import bpy
from mathutils import Vector

SOURCE_DIR = os.path.dirname(bpy.data.filepath)
STAGE_DIR = os.path.join(SOURCE_DIR, "review", "stage2")
RENDER_DIR = os.path.join(STAGE_DIR, "renders")
REFERENCE_DIR = os.path.join(STAGE_DIR, "reference")
SHEET_DIR = os.path.join(STAGE_DIR, "contact_sheets")
PIVOT_DIR = os.path.join(RENDER_DIR, "pivot")
os.makedirs(RENDER_DIR, exist_ok=True)
os.makedirs(REFERENCE_DIR, exist_ok=True)
os.makedirs(SHEET_DIR, exist_ok=True)
os.makedirs(PIVOT_DIR, exist_ok=True)

REFERENCE_MODE = "--stage1-2-reference" in sys.argv
STAGE1_2 = bpy.data.filepath.endswith("meridian_nexus_stage1_2.blend")
STAGE2 = bpy.data.filepath.endswith("meridian_nexus_stage2.blend")
if not (STAGE1_2 or STAGE2):
    raise RuntimeError("This script must run against the Stage 1.2 or Stage 2 source")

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
PLACEHOLDER_NAMES = {
    "Armillary | Celestial globe (temporary)",
    "Armillary | Globe equator",
    "Armillary | Pole cap",
    "Armillary | Pole cap.001",
}
GLOBE_BODY = "Globe | Celestial atlas body"
GLOBE_MATERIAL = "MAT | Globe | Meridian Celestial Atlas"
GLOBE_PIVOT = "GlobePivot"


def set_visibility(full_asset, globe_only=False, placeholder_only=False):
    """Restore a known visibility state for every review collection."""
    for collection in ASSET_COLLECTIONS:
        if collection is not None:
            collection.hide_render = not full_asset
    if C_GLOBE is not None:
        C_GLOBE.hide_render = not (globe_only or (full_asset and not placeholder_only))
    for collection in (C_HUMAN, C_BOARD, C_SOURCE, C_TMP):
        if collection is not None:
            collection.hide_render = True
    if C_ARM is not None:
        if placeholder_only:
            C_ARM.hide_render = False
            for obj in C_ARM.objects:
                obj.hide_render = obj.name not in PLACEHOLDER_NAMES
        else:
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
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    return camera


def render_to(path, camera, resolution=None):
    scene.camera = camera
    if resolution is None:
        resolution = (1200, 1200)
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.filepath = path
    started = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path, "%.1fs" % (time.time() - started), flush=True)


def surface_view(lon_deg, lat_deg, distance=3.0, lens=70.0, target_radius=0.94):
    """Return a camera on the outward normal of a globe coordinate."""
    lon = math.radians(lon_deg)
    lat = math.radians(lat_deg)
    direction = Vector(
        (
            math.cos(lat) * math.sin(lon),
            -math.cos(lat) * math.cos(lon),
            math.sin(lat),
        )
    )
    center = Vector((0.0, 0.0, 4.08))
    camera = make_camera(
        "TMP | Stage 2 surface %.1f %.1f" % (lon_deg, lat_deg),
        center + direction * distance,
        center + direction * target_radius,
        lens=lens,
    )
    return camera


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


def compose_pair(left, right, left_label, right_label, target):
    left_labeled = target.replace(".png", "_left_labeled.png")
    right_labeled = target.replace(".png", "_right_labeled.png")
    label_image(left, left_labeled, left_label, pointsize=24)
    label_image(right, right_labeled, right_label, pointsize=24)
    run_magick(
        [
            left_labeled,
            right_labeled,
            "+append",
            "-bordercolor",
            "#101010",
            "-border",
            "16x16",
            target,
        ]
    )
    for path in (left_labeled, right_labeled):
        os.remove(path)
    print("COMPOSED", target, flush=True)


def compose_sheet(rows, target, tile, geometry="700x700+12+12"):
    labeled = []
    for source, label in rows:
        output = source.replace(".png", "_labeled.png")
        label_image(source, output, label, pointsize=24)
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


# Saved render settings are authoritative. Do not alter samples or lighting.
scene.render.engine = "CYCLES"
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.color_depth = "8"
scene.render.film_transparent = False
scene.render.resolution_percentage = 100
scene.render.use_persistent_data = True
print(
    "RENDER_SETTINGS",
    scene.render.engine,
    scene.render.resolution_x,
    scene.render.resolution_y,
    scene.cycles.samples,
    scene.cycles.device,
    scene.view_settings.view_transform,
    scene.view_settings.look,
    flush=True,
)


if REFERENCE_MODE:
    if not STAGE1_2:
        raise RuntimeError("Reference mode must run against the Stage 1.2 source")
    print("REFERENCE_MODE", bpy.data.filepath, flush=True)
    set_visibility(full_asset=True)
    render_to(
        os.path.join(REFERENCE_DIR, "stage1_2_full_monument.png"),
        bpy.data.objects["CAM | Full monument preview"],
    )
    set_visibility(full_asset=False, placeholder_only=True)
    front = make_camera(
        "TMP | Stage 1.2 reference isolated",
        (0.0, -3.4, 4.08),
        (0.0, 0.0, 4.08),
        lens=55.0,
    )
    render_to(os.path.join(REFERENCE_DIR, "stage1_2_isolated_globe.png"), front)
    for obj in [o for o in bpy.data.objects if o.name.startswith("TMP | Stage 1.2 reference")]:
        bpy.data.objects.remove(obj, do_unlink=True)
    set_visibility(full_asset=True)
    scene.camera = bpy.data.objects["CAM | Full monument preview"]
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    print("REFERENCE_DONE", REFERENCE_DIR, flush=True)
    raise SystemExit(0)

if not STAGE2:
    raise RuntimeError("Final mode must run against the Stage 2 source")
print("FINAL_MODE", bpy.data.filepath, flush=True)

body = bpy.data.objects[GLOBE_BODY]
pivot = bpy.data.objects[GLOBE_PIVOT]
globe_material = bpy.data.materials[GLOBE_MATERIAL]

# --- Monument, orthographic and three-quarter overviews. ---
set_visibility(full_asset=True)
render_to(os.path.join(RENDER_DIR, "01_full_monument.png"), bpy.data.objects["CAM | Full monument preview"])
render_to(os.path.join(RENDER_DIR, "02_front_orthographic.png"), bpy.data.objects["CAM | Front orthographic"])
render_to(os.path.join(RENDER_DIR, "03_three_quarter.png"), bpy.data.objects["CAM | Three-quarter"])

# --- Isolated globe views. ---
set_visibility(full_asset=False, globe_only=True)
front = make_camera("TMP | Stage 2 globe front", (0.0, -3.4, 4.08), (0.0, 0.0, 4.08), lens=55.0)
three = make_camera("TMP | Stage 2 globe three quarter", (2.0, -2.8, 4.55), (0.0, 0.0, 4.08), lens=55.0)
ortho = make_camera(
    "TMP | Stage 2 globe orthographic",
    (0.0, -5.0, 4.08),
    (0.0, 0.0, 4.08),
    ortho_scale=2.2,
    sensor_fit="HORIZONTAL",
)
north = make_camera("TMP | Stage 2 north pole", (0.0, -0.35, 6.1), (0.0, 0.0, 4.08), lens=55.0)
south = make_camera("TMP | Stage 2 south pole", (0.0, -0.35, 2.06), (0.0, 0.0, 4.08), lens=55.0)
band = make_camera("TMP | Stage 2 equatorial band", (1.1, -1.9, 4.2), (0.35, 0.0, 4.05), lens=70.0)
north_fit = make_camera("TMP | Stage 2 north fitting", (0.45, -0.75, 5.45), (0.0, 0.0, 4.98), lens=85.0)
south_fit = make_camera("TMP | Stage 2 south fitting", (0.45, -0.75, 2.71), (0.0, 0.0, 3.18), lens=85.0)
constellation = surface_view(-34.9, 35.1, distance=3.0, lens=70.0)
material_detail = surface_view(25.0, 12.0, distance=1.85, lens=100.0)

render_to(os.path.join(RENDER_DIR, "04_globe_isolated_front.png"), front)
render_to(os.path.join(RENDER_DIR, "05_globe_isolated_three_quarter.png"), three)
render_to(os.path.join(RENDER_DIR, "06_globe_isolated_orthographic.png"), ortho)

# --- Four cardinal globe orientations around the polar axis. ---
for index, angle in enumerate((0, 90, 180, 270), start=7):
    pivot.rotation_euler = (0.0, 0.0, math.radians(angle))
    bpy.context.view_layer.update()
    render_to(
        os.path.join(RENDER_DIR, "%02d_globe_orientation_%03d.png" % (index, angle)),
        front,
    )
pivot.rotation_euler = (0.0, 0.0, 0.0)
bpy.context.view_layer.update()

# --- Pole, fitting, band, constellation and material close-ups. ---
render_to(os.path.join(RENDER_DIR, "11_globe_north_pole.png"), north)
render_to(os.path.join(RENDER_DIR, "13_equatorial_band_detail.png"), band)
render_to(os.path.join(RENDER_DIR, "14_north_fitting_detail.png"), north_fit)
render_to(os.path.join(RENDER_DIR, "16_constellation_detail.png"), constellation)
render_to(os.path.join(RENDER_DIR, "17_material_detail.png"), material_detail)

# The preserved key light is above the globe, so the south cap is in shadow.
# Keep the preserved-light evidence, then repeat the two south shots with a
# temporary low fill so the fitting can actually be inspected. The fill is
# scoped to the two `_fill` diagnostics; the saved lighting, review materials
# and the .blend are never changed.
render_to(os.path.join(RENDER_DIR, "12_globe_south_pole.png"), south)
render_to(os.path.join(RENDER_DIR, "15_south_fitting_detail.png"), south_fit)
south_fill_data = bpy.data.lights.new("TMP | South review fill", "AREA")
south_fill_data.energy = 200.0
south_fill_data.size = 2.5
south_fill_data.color = (1.0, 0.90, 0.80)
south_fill = bpy.data.objects.new("TMP | South review fill", south_fill_data)
scene.collection.objects.link(south_fill)
south_fill.location = Vector((0.9, -2.2, 1.85))
south_fill.rotation_euler = (
    Vector((0.0, 0.0, 3.2)) - south_fill.location
).to_track_quat("-Z", "Y").to_euler()
render_to(os.path.join(RENDER_DIR, "12b_globe_south_pole_fill.png"), south)
render_to(os.path.join(RENDER_DIR, "15b_south_fitting_detail_fill.png"), south_fit)
bpy.data.objects.remove(south_fill, do_unlink=True)
bpy.data.lights.remove(south_fill_data)

# --- Mechanism, gallery and ring-obscured views. ---
set_visibility(full_asset=True)
mechanism = make_camera("TMP | Stage 2 mechanism", (2.0, -2.8, 4.55), (0.0, 0.0, 4.08), lens=55.0)
gallery = make_camera("TMP | Stage 2 gallery", (7.5, -12.5, 8.0), (0.0, 0.0, 3.5), lens=50.0)
ring = make_camera("TMP | Stage 2 ring obscured", (1.4, -3.2, 4.4), (0.0, 0.0, 4.05), lens=70.0)
render_to(os.path.join(RENDER_DIR, "18_globe_in_mechanism.png"), mechanism)
render_to(os.path.join(RENDER_DIR, "19_gallery_view.png"), gallery)
render_to(os.path.join(RENDER_DIR, "20_ring_obscured.png"), ring)

# --- Ground-level readability studies. ---
for index, distance in enumerate((5.0, 10.0, 15.0), start=21):
    camera = make_camera(
        "TMP | Stage 2 ground %.0fm" % distance,
        (0.0, -distance, 1.7),
        (0.0, 0.0, 4.08),
        lens=55.0,
    )
    render_to(os.path.join(RENDER_DIR, "%02d_ground_%02dm.png" % (index, int(distance))), camera)

# --- Isolated-globe distance studies at the globe equator. ---
set_visibility(full_asset=False, globe_only=True)
for index, distance in enumerate((5.0, 10.0, 15.0), start=24):
    camera = make_camera(
        "TMP | Stage 2 isolated %.0fm" % distance,
        (0.0, -distance, 4.08),
        (0.0, 0.0, 4.08),
        lens=55.0,
    )
    render_to(os.path.join(RENDER_DIR, "%02d_globe_isolated_%02dm.png" % (index, int(distance))), camera)

# --- Emission diagnostic. The saved material is never changed. ---
emission_material = globe_material.copy()
emission_material.name = "TMP | Emission diagnostic"
node_tree = emission_material.node_tree
principled = next(node for node in node_tree.nodes if node.type == "BSDF_PRINCIPLED")
for socket_name in ("Base Color", "Metallic", "Roughness", "Normal"):
    socket = principled.inputs[socket_name]
    for link in list(socket.links):
        node_tree.links.remove(link)
principled.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
principled.inputs["Metallic"].default_value = 0.0
principled.inputs["Roughness"].default_value = 1.0
principled.inputs["Emission Strength"].default_value = 2.5
body.material_slots[0].material = emission_material
bpy.context.view_layer.update()
emission_camera = make_camera(
    "TMP | Stage 2 emission", (2.0, -2.8, 4.55), (0.0, 0.0, 4.08), lens=55.0
)
render_to(os.path.join(RENDER_DIR, "27_emission_mask_render.png"), emission_camera)
body.material_slots[0].material = globe_material
bpy.data.materials.remove(emission_material)
bpy.context.view_layer.update()

# --- Eight-frame temporary 360 degree pivot study. ---
for index in range(8):
    angle = index * 45
    pivot.rotation_euler = (0.0, 0.0, math.radians(angle))
    bpy.context.view_layer.update()
    render_to(
        os.path.join(PIVOT_DIR, "pivot_%03d.png" % angle),
        front,
    )
pivot.rotation_euler = (0.0, 0.0, 0.0)
bpy.context.view_layer.update()

# --- Flattened atlas and authored mask reference copies. ---
for source, target in (
    (os.path.join(STAGE_DIR, "flattened_atlas.png"), os.path.join(RENDER_DIR, "28_flattened_atlas.png")),
    (os.path.join(STAGE_DIR, "flattened_emission_mask.png"), os.path.join(RENDER_DIR, "29_emission_mask_flat.png")),
    (os.path.join(STAGE_DIR, "atlas_annotated.png"), os.path.join(RENDER_DIR, "30_atlas_annotated.png")),
):
    if os.path.isfile(source):
        shutil.copy2(source, target)
        print("COPIED", source, target, flush=True)

# --- Stage 1.2 identical-camera comparison. ---
reference_full = os.path.join(REFERENCE_DIR, "stage1_2_full_monument.png")
reference_isolated = os.path.join(REFERENCE_DIR, "stage1_2_isolated_globe.png")
if os.path.isfile(reference_full) and os.path.isfile(reference_isolated):
    compose_pair(
        reference_full,
        os.path.join(RENDER_DIR, "01_full_monument.png"),
        "STAGE 1.2 - BEFORE  |  FULL MONUMENT  |  same camera and lighting",
        "STAGE 2 - AFTER  |  FULL MONUMENT  |  same camera and lighting",
        os.path.join(SHEET_DIR, "comparison_full_monument.png"),
    )
    compose_pair(
        reference_isolated,
        os.path.join(RENDER_DIR, "04_globe_isolated_front.png"),
        "STAGE 1.2 - BEFORE  |  ISOLATED GLOBE  |  same camera and lighting",
        "STAGE 2 - AFTER  |  ISOLATED GLOBE  |  same camera and lighting",
        os.path.join(SHEET_DIR, "comparison_isolated_globe.png"),
    )
    run_magick(
        [
            os.path.join(SHEET_DIR, "comparison_full_monument.png"),
            os.path.join(SHEET_DIR, "comparison_isolated_globe.png"),
            "-append",
            "-bordercolor",
            "#101010",
            "-border",
            "16x16",
            os.path.join(SHEET_DIR, "stage1_2_vs_stage2_comparison.png"),
        ]
    )
    print("COMPOSED", os.path.join(SHEET_DIR, "stage1_2_vs_stage2_comparison.png"), flush=True)
else:
    print("MISSING_REFERENCE", reference_full, reference_isolated, flush=True)

# --- Contact sheets. ---
compose_sheet(
    [
        (os.path.join(RENDER_DIR, "04_globe_isolated_front.png"), "GLOBE FRONT | ISOLATED"),
        (os.path.join(RENDER_DIR, "05_globe_isolated_three_quarter.png"), "GLOBE THREE-QUARTER | ISOLATED"),
        (os.path.join(RENDER_DIR, "07_globe_orientation_000.png"), "ORIENTATION 000 DEG"),
        (os.path.join(RENDER_DIR, "08_globe_orientation_090.png"), "ORIENTATION 090 DEG"),
        (os.path.join(RENDER_DIR, "09_globe_orientation_180.png"), "ORIENTATION 180 DEG"),
        (os.path.join(RENDER_DIR, "10_globe_orientation_270.png"), "ORIENTATION 270 DEG"),
        (os.path.join(RENDER_DIR, "11_globe_north_pole.png"), "NORTH POLAR VIEW"),
        (os.path.join(RENDER_DIR, "12b_globe_south_pole_fill.png"), "SOUTH POLAR VIEW | FILL-ASSISTED"),
    ],
    os.path.join(SHEET_DIR, "contact_sheet_globe.png"),
    "4x2",
)

compose_sheet(
    [
        (os.path.join(RENDER_DIR, "13_equatorial_band_detail.png"), "EQUATORIAL BAND DETAIL"),
        (os.path.join(RENDER_DIR, "14_north_fitting_detail.png"), "NORTH POLAR FITTING"),
        (os.path.join(RENDER_DIR, "15b_south_fitting_detail_fill.png"), "SOUTH POLAR FITTING | FILL-ASSISTED"),
        (os.path.join(RENDER_DIR, "16_constellation_detail.png"), "CONSTELLATION DETAIL"),
        (os.path.join(RENDER_DIR, "17_material_detail.png"), "SATIN MATERIAL DETAIL"),
        (os.path.join(RENDER_DIR, "18_globe_in_mechanism.png"), "GLOBE IN MECHANISM"),
        (os.path.join(RENDER_DIR, "20_ring_obscured.png"), "RING-OBSCURED VIEW"),
        (os.path.join(RENDER_DIR, "27_emission_mask_render.png"), "EMISSION MASK | DIAGNOSTIC ONLY"),
    ],
    os.path.join(SHEET_DIR, "contact_sheet_details.png"),
    "4x2",
)

compose_sheet(
    [
        (os.path.join(RENDER_DIR, "21_ground_05m.png"), "GROUND 5 m"),
        (os.path.join(RENDER_DIR, "22_ground_10m.png"), "GROUND 10 m"),
        (os.path.join(RENDER_DIR, "23_ground_15m.png"), "GROUND 15 m"),
        (os.path.join(RENDER_DIR, "24_globe_isolated_05m.png"), "ISOLATED 5 m"),
        (os.path.join(RENDER_DIR, "25_globe_isolated_10m.png"), "ISOLATED 10 m"),
        (os.path.join(RENDER_DIR, "26_globe_isolated_15m.png"), "ISOLATED 15 m"),
    ],
    os.path.join(SHEET_DIR, "contact_sheet_distance.png"),
    "3x2",
)

compose_sheet(
    [
        (os.path.join(RENDER_DIR, "12_globe_south_pole.png"), "SOUTH POLAR | PRESERVED LIGHTING"),
        (os.path.join(RENDER_DIR, "12b_globe_south_pole_fill.png"), "SOUTH POLAR | FILL-ASSISTED DIAGNOSTIC"),
        (os.path.join(RENDER_DIR, "15_south_fitting_detail.png"), "SOUTH FITTING | PRESERVED LIGHTING"),
        (os.path.join(RENDER_DIR, "15b_south_fitting_detail_fill.png"), "SOUTH FITTING | FILL-ASSISTED DIAGNOSTIC"),
    ],
    os.path.join(SHEET_DIR, "contact_sheet_south_diagnostic.png"),
    "2x2",
)

compose_sheet(
    [
        (os.path.join(RENDER_DIR, "01_full_monument.png"), "FULL MONUMENT"),
        (os.path.join(RENDER_DIR, "02_front_orthographic.png"), "FRONT ORTHOGRAPHIC"),
        (os.path.join(RENDER_DIR, "03_three_quarter.png"), "THREE-QUARTER"),
        (os.path.join(RENDER_DIR, "04_globe_isolated_front.png"), "ISOLATED GLOBE"),
        (os.path.join(RENDER_DIR, "18_globe_in_mechanism.png"), "IN MECHANISM"),
        (os.path.join(RENDER_DIR, "19_gallery_view.png"), "GALLERY VIEW"),
        (os.path.join(RENDER_DIR, "20_ring_obscured.png"), "RING-OBSCURED"),
        (os.path.join(RENDER_DIR, "17_material_detail.png"), "MATERIAL DETAIL"),
    ],
    os.path.join(SHEET_DIR, "contact_sheet_overview.png"),
    "4x2",
)

pivot_rows = [
    (os.path.join(PIVOT_DIR, "pivot_%03d.png" % angle), "PIVOT %03d DEG" % angle)
    for angle in (0, 45, 90, 135, 180, 225, 270, 315)
]
compose_sheet(pivot_rows, os.path.join(SHEET_DIR, "contact_sheet_pivot.png"), "4x2")
run_magick(
    [
        "-delay",
        "12",
        "-loop",
        "0",
    ]
    + [row[0] for row in pivot_rows]
    + ["-resize", "600x600", os.path.join(SHEET_DIR, "pivot_study_360.gif")]
)
print("COMPOSED", os.path.join(SHEET_DIR, "pivot_study_360.gif"), flush=True)

# Remove temporary cameras. The .blend is never saved.
for obj in [o for o in bpy.data.objects if o.name.startswith("TMP | Stage 2")]:
    bpy.data.objects.remove(obj, do_unlink=True)

# Restore saved defaults.
set_visibility(full_asset=True)
pivot.rotation_euler = (0.0, 0.0, 0.0)
scene.camera = bpy.data.objects["CAM | Full monument preview"]
scene.render.resolution_x = 1200
scene.render.resolution_y = 1200
print("RENDER_DONE", RENDER_DIR, flush=True)
