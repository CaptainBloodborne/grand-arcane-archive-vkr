"""Render the Dragonfire Elixir shape-stage review previews.

Run inside the saved shape study or live Blender after de_shape_studio.py:

    blender -b assets/source/items/dragonfire_elixir/dragonfire_elixir_shape.blend \
        -P assets/source/items/dragonfire_elixir/render_shape_review.py

The cameras, backdrop and lighting live in the review-only
DE_PreviewStudio collection; nothing in the asset collections is modified by
this script. Orthographic views hide the physical cyclorama and use a flat
camera-ray background so the silhouette study reads on one clean warm-neutral
field; the three-quarter view keeps the seamless studio floor and backdrop.
"""

from pathlib import Path
import os
import time

import bpy

ASSET_DIR = os.path.dirname(os.path.abspath(__file__))
if not os.path.isdir(ASSET_DIR):
    ASSET_DIR = str(Path(__file__).resolve().parent)
RENDERS_DIR = os.path.join(ASSET_DIR, "renders")
os.makedirs(RENDERS_DIR, exist_ok=True)

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.012
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    pass
scene.view_settings.exposure = -0.5

# ---------------------------------------------------------------------------
# World: separate flat camera-ray background from ambient light. The ambient
# background is unchanged from the studio build; non-camera rays keep it.
# ---------------------------------------------------------------------------

world = scene.world
world.use_nodes = True
nt = world.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld")
mix = nt.nodes.new("ShaderNodeMixShader")
mix.name = "DE_Review_WorldMix"
light_path = nt.nodes.new("ShaderNodeLightPath")
bg_ambient = nt.nodes.new("ShaderNodeBackground")
bg_ambient.name = "DE_Review_AmbientBackground"
bg_camera = nt.nodes.new("ShaderNodeBackground")
bg_camera.name = "DE_Review_CameraBackground"
nt.links.new(bg_ambient.outputs["Background"], mix.inputs[1])
nt.links.new(bg_camera.outputs["Background"], mix.inputs[2])
nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def srgb_linear(hex_color):
    h = hex_color.lstrip("#")
    return tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
                 for v in (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)))


bg_ambient.inputs["Color"].default_value = (*srgb_linear("#ECE4D8"), 1.0)
bg_ambient.inputs["Strength"].default_value = 0.42
# Calibrated under AgX - Punchy at exposure -0.5: renders as a flat warm
# neutral about sRGB (206, 197, 186).
bg_camera.inputs["Color"].default_value = (*srgb_linear("#EAD4B5"), 1.0)
bg_camera.inputs["Strength"].default_value = 3.8

studio_backdrop_objects = [
    o for o in bpy.data.collections["DE_PreviewStudio"].objects
    if o.name in {"DE_Studio_SeamlessCove", "DE_Studio_CoveDownstand"}
]
if len(studio_backdrop_objects) != 2:
    raise RuntimeError("Expected the two review-only studio backdrop objects")


def configure_world(flat_camera_background):
    # Clear the mix-factor link first so it can be driven or fixed per view.
    for link in list(nt.links):
        if link.to_node == mix and link.to_socket == mix.inputs[0]:
            nt.links.remove(link)
    if flat_camera_background:
        nt.links.new(light_path.outputs["Is Camera Ray"], mix.inputs[0])
    else:
        mix.inputs[0].default_value = 0.0
    for obj in studio_backdrop_objects:
        obj.hide_render = flat_camera_background


# view name, camera object, width, height, flat background
VIEWS = [
    ("front", "DE_Cam_Front", 900, 1100, True),
    ("side", "DE_Cam_Side", 900, 1100, True),
    ("back", "DE_Cam_Back", 900, 1100, True),
    ("three_quarter", "DE_Cam_ThreeQuarter", 1000, 1100, False),
]

results = []
for view_name, cam_name, width, height, flat_bg in VIEWS:
    cam = bpy.data.objects.get(cam_name)
    if cam is None:
        raise RuntimeError(f"Missing review camera {cam_name}; run de_shape_studio.py first")
    configure_world(flat_bg)
    scene.camera = cam
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    out_path = os.path.join(RENDERS_DIR, f"{view_name}.png")
    scene.render.filepath = out_path
    started = time.time()
    bpy.ops.render.render(write_still=True)
    elapsed = time.time() - started
    size_bytes = os.path.getsize(out_path) if os.path.exists(out_path) else 0
    if size_bytes <= 0:
        raise RuntimeError(f"Render failed for {view_name}: {out_path}")
    results.append((view_name, out_path, width, height, round(elapsed, 2), size_bytes))
    print("SHAPE_RENDER", view_name, cam_name, f"{width}x{height}", f"{elapsed:.2f}s", size_bytes)

# Restore the front orthographic camera, default preview resolution and the
# studio backdrop visibility so the review file stays ready for inspection.
configure_world(True)
scene.camera = bpy.data.objects["DE_Cam_Front"]
scene.render.resolution_x = 900
scene.render.resolution_y = 1100
print("SHAPE_RENDERS_COMPLETE", len(results))
