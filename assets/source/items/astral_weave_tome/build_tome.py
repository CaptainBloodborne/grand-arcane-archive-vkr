#!/usr/bin/env python3
"""Build THE ASTRAL WEAVE — enlarged fantasy tome prototype (Blender 5.x).

Run inside Blender:  exec(open(".../build_tome.py").read())

The script starts from an empty scene, appends the four-object Arcane emblem
reference from reference/arcane_emblem_source.blend, builds the tome, packs
textures, sets up a neutral studio, and saves astral_weave_tome.blend next to
this script.

Coordinate convention
---------------------
origin     : bottom-centre of the closed book
+X         : fore-edge direction (cover width)
+Y         : back cover direction
+Z         : up
front cover: faces -Y
spine      : -X
"""
from __future__ import annotations

from pathlib import Path
import math
import os

import bpy
from mathutils import Matrix, Vector

PROJECT = str(Path(__file__).resolve().parent)
TEXTURES = os.path.join(PROJECT, "textures")
SOURCE_BLEND = os.path.join(PROJECT, "astral_weave_tome.blend")
EMBLEM_BLEND = os.path.join(PROJECT, "reference", "arcane_emblem_source.blend")

# ---------------------------------------------------------------- dimensions
H = 0.340          # book height (m)
W = 0.245          # cover width, spine outer edge to fore-edge
T = 0.090          # spine thickness, front cover to back cover
BOARD = 0.0045     # cover board thickness
SPINE_W = 0.0090   # spine strip width in X
PAGE_INSET = 0.0050

# front cover layout
BORDER_INSET = 0.014
TITLE_W = 0.192
AUTHOR_W = 0.095
COLLECTION_W = 0.135
BADGE_D = 0.092
BADGE_X = 0.052
BADGE_Z = 0.078
BADGE_SCALE = BADGE_D / 0.336
SPINE_BADGE_D = 0.044
SPINE_BADGE_SCALE = SPINE_BADGE_D / 0.336

# fonts
FONT_DISPLAY_BOLD = "/usr/share/fonts/noto/NotoSerifDisplay-Bold.ttf"
FONT_SERIF = "/usr/share/fonts/noto/NotoSerif-Regular.ttf"
FONT_SERIF_BOLD = "/usr/share/fonts/noto/NotoSerif-Bold.ttf"

# ---------------------------------------------------------------- helpers


def reset_scene() -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "ASTRAL WEAVE | Tome"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    for look in ("AgX - Punchy", "AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            scene.view_settings.look = look
            break
        except Exception:
            continue
    scene.view_settings.exposure = 0.30
    return scene


def collection(name: str, parent: bpy.types.Collection | None = None) -> bpy.types.Collection:
    col = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(col)
    return col


def empty(name: str, location=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1),
          col: bpy.types.Collection | None = None, parent=None, size=0.02):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = size
    obj.location = location
    obj.rotation_euler = rotation
    obj.scale = scale
    (col or bpy.context.scene.collection).objects.link(obj)
    if parent:
        obj.parent = parent
        obj.matrix_parent_inverse = Matrix.Identity(4)
    return obj


def move_to_collection(obj, col):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    col.objects.link(obj)
    # Unlinking can clear the active object; restore it for the operator calls
    # that follow (UV projection, mode changes).
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)


def add_box(name, dims, center, material, col, parent, bevel=0.0012, segments=3,
            uv_scale=0.16):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    obj.data.name = name + "_mesh"
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    move_to_collection(obj, col)

    # world-scale UVs for image-textured PBR materials
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=uv_scale, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    if bevel > 0:
        mod = obj.modifiers.new("Soft bindery arris", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(40)
        mod.harden_normals = False

    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.data.materials.append(material)
    obj.parent = parent
    obj.matrix_parent_inverse = Matrix.Identity(4)
    return obj


def add_frame(name, x_extent, z_min, z_max, chamfer, radius, material, col, parent,
              y=-0.04505):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = 1
    cu.bevel_depth = radius
    cu.bevel_resolution = 2
    cu.fill_mode = "FULL"
    sp = cu.splines.new("POLY")
    pts = []
    x0, x1 = -x_extent + chamfer, x_extent - chamfer
    z0, z1 = z_min + chamfer, z_max - chamfer
    pts += [(x0, z_min), (x1, z_min), (x_extent, z0), (x_extent, z1),
            (x1, z_max), (x0, z_max), (-x_extent, z1), (-x_extent, z0)]
    sp.points.add(len(pts) - 1)
    for p, (x, z) in zip(sp.points, pts):
        p.co = (x, y, z, 1.0)
    sp.use_cyclic_u = True
    obj = bpy.data.objects.new(name, cu)
    col.objects.link(obj)
    obj.data.materials.append(material)
    obj.parent = parent
    obj.matrix_parent_inverse = Matrix.Identity(4)
    return obj


def add_diamond(name, center, w, h, d, material, col, parent, bevel=0.00012):
    cx, cy, cz = center
    verts = [(0, -d / 2, 0), (w / 2, 0, 0), (0, 0, h / 2),
             (-w / 2, 0, 0), (0, 0, -h / 2), (0, d / 2, 0)]
    faces = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1),
             (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
    me = bpy.data.meshes.new(name + "_mesh")
    me.from_pydata(verts, [], faces)
    me.validate()
    me.update()
    obj = bpy.data.objects.new(name, me)
    obj.location = (cx, cy, cz)
    col.objects.link(obj)
    obj.data.materials.append(material)
    if bevel > 0:
        mod = obj.modifiers.new("Burnished edge", "BEVEL")
        mod.width = bevel
        mod.segments = 1
    obj.parent = parent
    obj.matrix_parent_inverse = Matrix.Identity(4)
    return obj


def add_text(name, body, font, size, location, rotation, material, col, parent,
             target_width=None, spacing=1.0, extrude=0.00035, bevel=0.00005,
             resolution=2):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.font = font
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.space_character = spacing
    cu.resolution_u = resolution
    obj = bpy.data.objects.new(name, cu)
    col.objects.link(obj)
    obj.location = location
    obj.rotation_euler = rotation
    obj.data.materials.append(material)
    obj.parent = parent
    obj.matrix_parent_inverse = Matrix.Identity(4)

    if target_width:
        bpy.context.view_layer.update()
        xs = [v[0] for v in obj.bound_box]
        width = max(xs) - min(xs)
        if width > 1e-9:
            cu.size *= target_width / width
    cu.extrude = extrude
    # Sharp extruded edges keep the typography light enough for realtime use;
    # the high-contrast serif still catches the key light on its cut edges.
    cu.bevel_depth = 0.0
    cu.bevel_resolution = 0
    bpy.context.view_layer.update()
    return obj


def add_page_lines(col, parent, material):
    x = 0.11710
    y0, y1 = -0.0372, 0.0372
    z0, z1 = 0.0078, 0.3322
    step = 0.00345
    verts, faces = [], []
    z = z0
    while z < z1:
        i = len(verts)
        verts += [(x, y0, z), (x, y1, z), (x, y1, z + 0.00038), (x, y0, z + 0.00038)]
        faces.append((i, i + 3, i + 2, i + 1))
        z += step
    me = bpy.data.meshes.new("Base_PageLines_ForeEdge_mesh")
    me.from_pydata(verts, [], faces)
    me.validate()
    me.update()
    obj = bpy.data.objects.new("Base_PageLines_ForeEdge", me)
    col.objects.link(obj)
    obj.data.materials.append(material)
    obj.parent = parent
    obj.matrix_parent_inverse = Matrix.Identity(4)
    return obj


# ---------------------------------------------------------------- materials


def load_image(filename, non_color=False):
    path = os.path.join(TEXTURES, filename)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    return img


def pbr(name, base_color, metallic, roughness, albedo=None, rough_map=None,
        normal_map=None, normal_strength=1.0, sheen=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if sheen and "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen
        if "Sheen Roughness" in bsdf.inputs:
            bsdf.inputs["Sheen Roughness"].default_value = 0.55

    if albedo:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.name = tex.label = "Albedo | " + albedo
        tex.image = load_image(albedo)
        tex.location = (-460, 280)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if rough_map:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.name = tex.label = "Roughness | " + rough_map
        tex.image = load_image(rough_map, non_color=True)
        tex.location = (-460, 20)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Roughness"])

    if normal_map:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.name = tex.label = "Normal | " + normal_map
        tex.image = load_image(normal_map, non_color=True)
        tex.location = (-620, -240)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal_strength
        nm.location = (-300, -240)
        nt.links.new(tex.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    # A compact, consistent node layout for future emissive work.
    mat["export_notes"] = "Principled BSDF + packed image textures; glTF compatible"
    return mat


# ---------------------------------------------------------------- build


def main():
    scene = reset_scene()
    main_col = collection("TOME | Astral Weave")
    base_col = collection("BASE | Shared tome geometry", main_col)
    book_col = collection("BOOK | The Astral Weave", main_col)
    studio_col = collection("STUDIO | Tome renders")

    root = empty("AstralWeave_Tome", col=main_col, size=0.05)
    base_root = empty("Base", col=main_col, parent=root, size=0.04)
    book_root = empty("TheAstralWeave_Identity", col=main_col, parent=root, size=0.04)

    root["title"] = "THE ASTRAL WEAVE"
    root["author"] = "Elarion Voss"
    root["volume"] = "III"
    root["element"] = "Arcane"
    root["nominal_height_m"] = H
    root["nominal_cover_width_m"] = W
    root["nominal_spine_thickness_m"] = T
    root["badge_diameter_m"] = BADGE_D
    root["notes"] = "Prototype only; no Godot integration"

    # ------------------------------------------------------------ materials
    leather = pbr("Tome | Violet leather", (0.100, 0.070, 0.140), 0.0, 0.56,
                  albedo="leather_violet_albedo_1024.png",
                  rough_map="leather_violet_roughness_1024.png",
                  normal_map="leather_violet_normal_1024.png",
                  normal_strength=0.65, sheen=0.06)
    gold = pbr("Tome | Antique gold", (0.24, 0.135, 0.035), 0.85, 0.44)
    ivory = pbr("Tome | Ivory gilt", (0.78, 0.65, 0.40), 0.12, 0.38)
    paper = pbr("Tome | Aged paper", (0.38, 0.31, 0.19), 0.0, 0.68,
                albedo="paper_albedo_512.png",
                rough_map="paper_roughness_512.png",
                normal_map="paper_normal_512.png",
                normal_strength=0.7)
    page_shadow = pbr("Tome | Page shadow", (0.24, 0.185, 0.115), 0.0, 0.80)

    # Isolated, clearly named roles so a later emissive/runes pass can target
    # ornament or emblem materials without touching leather, paper or type.
    # No emission is implemented in this prototype.
    for mat, role in (
        (leather, "cover_leather"),
        (gold, "ornament_metal"),
        (ivory, "typography"),
        (paper, "page_block"),
        (page_shadow, "page_edge_detail"),
    ):
        mat["asset_role"] = role

    # ------------------------------------------------------------ base book
    add_box("Base_Cover_Front", (W - SPINE_W, BOARD, H),
            ((W - SPINE_W) / 2 - W / 2 + SPINE_W, -T / 2 + BOARD / 2, H / 2),
            leather, base_col, base_root, bevel=0.0011, segments=3, uv_scale=0.16)
    add_box("Base_Cover_Back", (W - SPINE_W, BOARD, H),
            ((W - SPINE_W) / 2 - W / 2 + SPINE_W, T / 2 - BOARD / 2, H / 2),
            leather, base_col, base_root, bevel=0.0011, segments=3, uv_scale=0.16)
    add_box("Base_Spine", (SPINE_W, T, H - 0.003),
            (-W / 2 + SPINE_W / 2, 0, H / 2 + 0.0005),
            leather, base_col, base_root, bevel=0.0028, segments=5, uv_scale=0.12)
    add_box("Base_PageBlock", (0.230, T - 2 * PAGE_INSET, H - 0.009),
            (0.0020, 0, H / 2 + 0.0005),
            paper, base_col, base_root, bevel=0.0012, segments=3, uv_scale=0.14)
    add_page_lines(base_col, base_root, page_shadow)

    # ------------------------------------------------------------ cover frame
    add_frame("Decor_Border_Outer", W / 2 - BORDER_INSET, BORDER_INSET, H - BORDER_INSET,
              0.012, 0.00115, gold, book_col, book_root)
    add_frame("Decor_Border_Inner", W / 2 - BORDER_INSET - 0.006, BORDER_INSET + 0.006,
              H - BORDER_INSET - 0.006, 0.009, 0.00048, gold, book_col, book_root)

    # small gold diamonds on the frame
    add_diamond("Decor_Diamond_Top", (0, -0.04505, H - BORDER_INSET),
                0.0085, 0.0105, 0.0018, gold, book_col, book_root)
    add_diamond("Decor_Diamond_Bottom", (0, -0.04505, BORDER_INSET),
                0.0085, 0.0105, 0.0018, gold, book_col, book_root)

    # collection heading + divider
    font_serif = bpy.data.fonts.load(FONT_SERIF, check_existing=True)
    font_display = bpy.data.fonts.load(FONT_DISPLAY_BOLD, check_existing=True)
    font_bold = bpy.data.fonts.load(FONT_SERIF_BOLD, check_existing=True)

    add_text("Type_Cover_Collection", "THE GRAND ARCANE ARCHIVE", font_serif, 0.008,
             (0, -0.04505, 0.300), (math.pi / 2, 0, 0), gold, book_col, book_root,
             target_width=COLLECTION_W, spacing=1.18)
    add_box("Decor_Divider_Rule", (0.032, 0.0012, 0.0006), (0, -0.04503, 0.2835),
            gold, book_col, book_root, bevel=0.00018, segments=2)
    add_diamond("Decor_Divider_Diamond", (0, -0.04505, 0.2835),
                0.0060, 0.0080, 0.0016, gold, book_col, book_root)

    # title / author / volume
    add_text("Type_Cover_Title", "THE ASTRAL WEAVE", font_display, 0.02,
             (0, -0.04505, 0.225), (math.pi / 2, 0, 0), ivory, book_col, book_root,
             target_width=TITLE_W, spacing=1.035, extrude=0.00042, resolution=3)
    add_text("Type_Cover_Author", "ELARION VOSS", font_serif, 0.009,
             (0, -0.04505, 0.180), (math.pi / 2, 0, 0), ivory, book_col, book_root,
             target_width=AUTHOR_W, spacing=1.14, extrude=0.00030, bevel=0.00004)
    add_text("Type_Cover_VolumeLabel", "VOLUME", font_serif, 0.0045,
             (-0.079, -0.04505, 0.105), (math.pi / 2, 0, 0), gold, book_col, book_root,
             target_width=0.030, spacing=1.15, extrude=0.00022, bevel=0.00003)
    add_text("Type_Cover_Volume", "III", font_display, 0.014,
             (-0.079, -0.04505, 0.076), (math.pi / 2, 0, 0), ivory, book_col, book_root,
             target_width=0.024, spacing=1.0, extrude=0.00038, bevel=0.00005)

    # ------------------------------------------------------------ emblem source
    with bpy.data.libraries.load(EMBLEM_BLEND, link=False) as (data_from, data_to):
        data_to.collections = ["EMBLEM | Arcane source"]
    src_col = data_to.collections[0]
    bpy.context.scene.collection.children.link(src_col)

    src_parts = sorted(list(src_col.objects), key=lambda o: max(o.dimensions), reverse=True)
    if len(src_parts) != 4:
        raise RuntimeError(f"Expected 4 emblem parts, found {len(src_parts)}")
    ordered = src_parts
    part_names = ["Ring_Outer", "Ring_Inner", "Compass", "Jewel"]

    def make_badge(tag, location, rotation, scale):
        badge = empty(tag, location=location, rotation=rotation, scale=(scale, scale, scale),
                      col=book_col, parent=book_root, size=0.025)
        for part, label in zip(ordered, part_names):
            obj = part.copy()
            obj.data = part.data.copy()
            obj.name = f"{tag}_{label}"
            obj.data.name = obj.name + "_mesh"
            for old in list(obj.users_collection):
                old.objects.unlink(obj)
            book_col.objects.link(obj)
            obj.parent = badge
            obj.matrix_parent_inverse = Matrix.Identity(4)
            obj.location = (0, 0, 0)
            obj.rotation_euler = (0, 0, 0)
            obj.scale = (1, 1, 1)
        return badge

    cover_badge = make_badge("Badge_Cover_Arcane", (BADGE_X, -0.0452, BADGE_Z),
                             (0, 0, 0), BADGE_SCALE)
    spine_badge = make_badge("Badge_Spine_Arcane", (-W / 2, 0, 0.307),
                             (0, 0, -math.pi / 2), SPINE_BADGE_SCALE)

    for o in list(src_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(src_col)

    for mat_name, role in (
        ("Meridian | Old brass", "emblem_metal"),
        ("Meridian | Verdigris enamel", "emblem_jewel"),
    ):
        mat = bpy.data.materials.get(mat_name)
        if mat:
            mat["asset_role"] = role

    # ------------------------------------------------------------ spine
    add_text("Type_Spine_Title", "THE ASTRAL WEAVE", font_display, 0.009,
             (-W / 2 - 0.00006, 0, 0.205), (0, -math.pi / 2, 0), ivory,
             book_col, book_root, target_width=0.090, spacing=1.02,
             extrude=0.00032, resolution=3)
    add_text("Type_Spine_Author", "E. VOSS", font_serif, 0.006,
             (-W / 2 - 0.00006, 0, 0.135), (0, -math.pi / 2, 0), ivory,
             book_col, book_root, target_width=0.030, spacing=1.10,
             extrude=0.00026, bevel=0.00004)
    add_text("Type_Spine_Volume", "III", font_display, 0.012,
             (-W / 2 - 0.00006, 0, 0.103), (math.pi / 2, 0, -math.pi / 2), ivory,
             book_col, book_root, target_width=0.020, spacing=1.0,
             extrude=0.00032, bevel=0.000045)

    for idx, (z, name) in enumerate(((0.265, "Upper"), (0.075, "Lower"))):
        add_box(f"Decor_Spine_Band_{name}", (0.0076, T + 0.0004, 0.0135),
                (-W / 2 + 0.0036, 0, z), leather, book_col, book_root,
                bevel=0.0028, segments=4, uv_scale=0.10)
        for off, label in ((-0.0079, "A"), (0.0079, "B")):
            add_box(f"Decor_Spine_Band_{name}_GoldRule_{label}", (0.0007, T - 0.004, 0.0007),
                    (-W / 2 + 0.00025, 0, z + off), gold, book_col, book_root,
                    bevel=0.00022, segments=2)

    # ------------------------------------------------------------ studio
    build_studio(studio_col)

    # ------------------------------------------------------------ finish
    notes = bpy.data.texts.new("README | Tome conventions")
    notes.write(
        "THE ASTRAL WEAVE - prototype tome source\n"
        "Origin: bottom-centre of the closed book. +Z up. +X toward the fore-edge.\n"
        "Front cover faces -Y. Spine is at -X.\n"
        "Nominal case: 0.245 W x 0.090 T x 0.340 H m.\n"
        "Collections: BASE | Shared tome geometry; BOOK | The Astral Weave.\n"
        "Geometry, typography, borders and both emblems stay separate and editable.\n"
        "Materials are split by role; no emission, runes or magic is implemented.\n"
        "Arcane emblems are copies of the Meridian bookshelf emblem, scaled 0.092 m\n"
        "(cover) and 0.044 m (spine). Textures and fonts are packed.\n"
    )
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=SOURCE_BLEND, check_existing=False)
    print("SAVED", SOURCE_BLEND)
    print("OBJECTS", len(bpy.data.objects), "MATERIALS", len(bpy.data.materials))
    measure_and_report()


# ---------------------------------------------------------------- studio


def aim(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def area_light(name, location, target, energy, size, color, col, shape="DISK"):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = shape
    data.size = size
    if shape == "RECTANGLE":
        data.size_y = size * 0.65
    data.color = color
    obj = bpy.data.objects.new(name, data)
    col.objects.link(obj)
    obj.location = location
    aim(obj, target)
    return obj


def camera(name, location, target, lens=85.0, ortho=None, res=(1200, 1500), col=None):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_width = 36.0
    data.sensor_fit = "AUTO"
    if ortho:
        data.type = "ORTHO"
        data.ortho_scale = ortho
    data.dof.use_dof = False
    obj = bpy.data.objects.new(name, data)
    col.objects.link(obj)
    obj.location = location
    aim(obj, target)
    obj["resolution"] = res
    return obj


def studio_material(name, color, roughness):
    mat = pbr(name, color, 0.0, roughness)
    return mat


def build_studio(col):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Studio | Archive dusk")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.020, 0.018, 0.016, 1.0)
    bg.inputs[1].default_value = 0.40
    scene.world = world

    backdrop_mat = studio_material("Studio | Warm charcoal", (0.050, 0.044, 0.038), 0.88)
    floor_mat = studio_material("Studio | Dark stone", (0.038, 0.034, 0.030), 0.50)

    # inward-facing cyclorama
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=3.0, depth=5.0,
                                        end_fill_type="NOTHING", location=(0, 0, 2.2))
    cyc = bpy.context.view_layer.objects.active
    cyc.name = "Studio_Cyclorama"
    move_to_collection(cyc, col)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.flip_normals()
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth()
    cyc.data.materials.append(backdrop_mat)

    bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0, 0, -0.0008))
    floor = bpy.context.view_layer.objects.active
    floor.name = "Studio_Floor"
    move_to_collection(floor, col)
    floor.data.materials.append(floor_mat)

    area_light("Studio_Key", (-0.55, -0.68, 0.80), (0, -0.03, 0.18),
               50.0, 0.55, (1.0, 0.86, 0.70), col, "RECTANGLE")
    area_light("Studio_Fill", (0.62, -0.48, 0.44), (0, 0.0, 0.16),
               10.0, 0.75, (0.80, 0.85, 1.0), col, "DISK")
    area_light("Studio_Rim", (0.18, 0.58, 0.72), (0, 0.02, 0.20),
               30.0, 0.45, (1.0, 0.78, 0.56), col, "DISK")
    area_light("Studio_Top", (0.0, 0.0, 1.05), (0, 0.0, 0.20),
               7.0, 0.65, (1.0, 0.94, 0.84), col, "DISK")

    cam_front = camera("CAM_Ortho_Front", (0.0, -1.2, H / 2), (0.0, 0.0, H / 2),
                       ortho=0.405, res=(1200, 1500), col=col)
    cam_spine = camera("CAM_Ortho_Spine", (-1.2, 0.0, H / 2), (0.0, 0.0, H / 2),
                       ortho=0.390, res=(600, 1500), col=col)
    cam_3q = camera("CAM_ThreeQuarter", (-0.53, -0.70, 0.38), (0.0, 0.0, 0.165),
                    lens=70.0, res=(1400, 1600), col=col)
    cam_detail = camera("CAM_Detail_TitleBadge", (0.0, -0.98, 0.17),
                        (0.0, -0.045, 0.17), lens=85.0, res=(1200, 1500), col=col)
    cam_badge = camera("CAM_Detail_Badge", (0.06, -0.33, 0.083),
                       (BADGE_X, -0.045, BADGE_Z), lens=100.0, res=(1100, 1100), col=col)
    scene.camera = cam_front
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1500
    scene.render.resolution_percentage = 100


# ---------------------------------------------------------------- measurement


def measure_and_report():
    scene = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    root = bpy.data.objects["AstralWeave_Tome"]

    def descendants(o):
        yield o
        for c in o.children:
            yield from descendants(c)

    tome_objs = [o for o in descendants(root) if o.type in {"MESH", "FONT", "CURVE"}]
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    tris = verts = 0
    mats = set()
    per_obj = {}
    for o in tome_objs:
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        if me is None:
            continue
        mw = eo.matrix_world
        lo = Vector((1e9, 1e9, 1e9))
        hi = Vector((-1e9, -1e9, -1e9))
        for v in me.vertices:
            w = mw @ v.co
            for i in range(3):
                mn[i] = min(mn[i], w[i])
                mx[i] = max(mx[i], w[i])
                lo[i] = min(lo[i], w[i])
                hi[i] = max(hi[i], w[i])
        me.calc_loop_triangles()
        t = len(me.loop_triangles)
        tris += t
        verts += len(me.vertices)
        for m in me.materials:
            if m:
                mats.add(m.name)
        per_obj[o.name] = {"tris": t, "verts": len(me.vertices),
                           "dims": [round(hi[i] - lo[i], 6) for i in range(3)]}
        eo.to_mesh_clear()

    dims = [mx[i] - mn[i] for i in range(3)]
    cover_area = W * H
    badge_square = BADGE_D * BADGE_D
    report = {
        "bounds_min_m": [round(v, 6) for v in mn],
        "bounds_max_m": [round(v, 6) for v in mx],
        "overall_dims_m": [round(v, 6) for v in dims],
        "nominal_case_m": {"height": H, "cover_width": W, "spine_thickness": T},
        "badge_diameter_m": BADGE_D,
        "spine_badge_diameter_m": SPINE_BADGE_D,
        "badge_bounding_square_m2": round(badge_square, 8),
        "cover_face_m2": round(cover_area, 8),
        "badge_bounding_coverage_pct": round(badge_square / cover_area * 100, 3),
        "triangles": tris,
        "vertices": verts,
        "materials": sorted(mats),
        "material_count": len(mats),
        "object_count": len(tome_objs),
        "per_object": per_obj,
    }
    out = os.path.join(PROJECT, "measurements.json")
    with open(out, "w") as f:
        import json
        json.dump(report, f, indent=2)
    print("MEASURE", out)
    print(json.dumps({k: report[k] for k in
                      ("overall_dims_m", "badge_bounding_coverage_pct", "triangles",
                       "material_count", "object_count")}, indent=2))


if __name__ == "__main__":
    main()
