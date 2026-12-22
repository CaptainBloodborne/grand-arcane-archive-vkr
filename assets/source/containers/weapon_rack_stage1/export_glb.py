"""Export clean glTF/GLB assets from WeaponRack.blend for Godot Art Stage 2.

Read-only against WeaponRack.blend. Excludes Review_Setup, gauges, and stock.
Converts Cycles-only shader nodes (Mix/AO/Noise/Mapping) into clean glTF-native
Principled BSDF PBR maps in memory before exporting:
  - staging/containers/weapon_rack/models/weapon_rack.glb (empty furniture + neutral parchment frame)
  - staging/containers/weapon_rack/models/emblem_weapon_sword.glb (independently replaceable left icon)
  - staging/containers/weapon_rack/models/emblem_element_{fire,frost,nature,arcane}.glb (right icons)

Run:
    blender -b assets/source/containers/weapon_rack_stage1/WeaponRack.blend --python-exit-code 1 -P assets/source/containers/weapon_rack_stage1/export_glb.py
"""

import math
import os
import random
import tempfile
import bpy
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
DARK_WOOD_DIR = os.path.join(REPO, "assets", "production", "shared", "textures", "dark_wood")
TEX_SRC_DIR = os.path.join(HERE, "textures")
OUT_DIR = os.path.join(REPO, "staging", "containers", "weapon_rack", "models")


def srgb_to_linear(arr):
    return np.where(arr <= 0.04045, arr / 12.92, ((arr + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(arr):
    arr = np.clip(arr, 0.0, 1.0)
    return np.where(arr <= 0.0031308, arr * 12.92, 1.055 * (arr ** (1.0 / 2.4)) - 0.055)


def bake_oak_maps(tmp_dir):
    """Bake glTF-compatible tinted oak diffuse and biased roughness maps matching build_weapon_rack.py."""
    diff_img = Image.open(os.path.join(DARK_WOOD_DIR, "dark_wood_diff_1k.jpg")).convert("RGB")
    rough_img = Image.open(os.path.join(DARK_WOOD_DIR, "dark_wood_rough_1k.jpg")).convert("L")
    diff_lin = srgb_to_linear(np.asarray(diff_img, dtype=np.float32) / 255.0)
    rough_f = np.asarray(rough_img, dtype=np.float32) / 255.0

    specs = {
        "Oak | heart": ((0.50, 0.27, 0.15), 0.00, 0.92),
        "Oak | rubbed": ((0.72, 0.40, 0.20), -0.03, 0.94),
        "Oak | deep": ((0.30, 0.16, 0.092), 0.06, 0.90),
    }
    baked = {}
    for mat_name, (tint, r_bias, ao_avg) in specs.items():
        tag = mat_name.split("|")[1].strip()
        tint_arr = np.array(tint, dtype=np.float32).reshape(1, 1, 3)
        warm_arr = np.array(
            [tint[0] * 0.42, tint[1] * 0.16, tint[2] * 0.06], dtype=np.float32
        ).reshape(1, 1, 3)
        tinted = diff_lin * tint_arr
        warmed = tinted * 0.78 + warm_arr * 0.22
        final_lin = warmed * ao_avg
        out_diff = (linear_to_srgb(final_lin) * 255.0 + 0.5).astype(np.uint8)
        dp = os.path.join(tmp_dir, f"oak_{tag}_diff.png")
        Image.fromarray(out_diff, mode="RGB").save(dp)

        out_rough = (np.clip(rough_f + r_bias, 0.05, 0.98) * 255.0 + 0.5).astype(np.uint8)
        rp = os.path.join(tmp_dir, f"oak_{tag}_rough.png")
        Image.fromarray(out_rough, mode="L").save(rp)
        baked[mat_name] = (dp, rp)
    return baked


def bake_brass_maps(tmp_dir):
    """Generate clean tileable antique brass patina maps matching Stage 1 Cycles brass."""
    rng = random.Random(4207)
    size = 256
    coarse = Image.new("L", (32, 32))
    cp = coarse.load()
    for y in range(32):
        for x in range(32):
            cp[x, y] = int(128 + rng.uniform(-64, 64))
    n1 = np.asarray(
        coarse.resize((size, size), Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(5)),
        dtype=np.float32,
    ) / 255.0

    fine = Image.new("L", (128, 128))
    fp = fine.load()
    for y in range(128):
        for x in range(128):
            fp[x, y] = int(128 + rng.uniform(-48, 48))
    n2 = np.asarray(
        fine.resize((size, size), Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(1)),
        dtype=np.float32,
    ) / 255.0

    fac = np.clip(0.65 * n1 + 0.35 * n2, 0.0, 1.0)
    col_a = np.array([0.44, 0.255, 0.072], dtype=np.float32)
    col_b = np.array([0.66, 0.425, 0.135], dtype=np.float32)
    # Slight AO darkening equivalent (~0.92) for antique warmth
    lin = (col_a * (1.0 - fac[..., None]) + col_b * fac[..., None]) * 0.92
    srgb = (linear_to_srgb(lin) * 255.0 + 0.5).astype(np.uint8)
    dp = os.path.join(tmp_dir, "brass_antique_diff.png")
    Image.fromarray(srgb, mode="RGB").save(dp)

    rough = np.clip(0.30 + fac * 0.16, 0.28, 0.48)
    rp = os.path.join(tmp_dir, "brass_antique_rough.png")
    Image.fromarray((rough * 255.0 + 0.5).astype(np.uint8), mode="L").save(rp)
    return dp, rp


def load_img(path, colorspace="sRGB"):
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = colorspace
    img.name = os.path.splitext(os.path.basename(path))[0]
    img.pack()
    return img


def rebuild_gltf_materials(tmp_dir):
    """Replace Cycles-specific shader graphs with direct glTF-native Principled BSDF graphs."""
    oak_maps = bake_oak_maps(tmp_dir)
    wood_nor_img = load_img(os.path.join(DARK_WOOD_DIR, "dark_wood_nor_gl_1k.jpg"), "Non-Color")

    nor_strengths = {"Oak | heart": 0.45, "Oak | rubbed": 0.38, "Oak | deep": 0.50}
    for mat_name, (dp, rp) in oak_maps.items():
        mat = bpy.data.materials[mat_name]
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Specular IOR Level"].default_value = 0.42
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        td = nt.nodes.new("ShaderNodeTexImage")
        td.image = load_img(dp, "sRGB")
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = load_img(rp, "Non-Color")
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = wood_nor_img
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = nor_strengths[mat_name]

        nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    # Petrol Teal | fabric: bake UV scale (4.5x) onto Backing_TealFabric UVs directly so no Mapping node needed
    fab_obj = bpy.data.objects["Backing_TealFabric"]
    uv_layer = fab_obj.data.uv_layers.active
    for loop in uv_layer.data:
        loop.uv = (loop.uv[0] * 4.5, loop.uv[1] * 4.5)

    m_teal = bpy.data.materials["Petrol Teal | fabric"]
    nt = m_teal.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.22
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = load_img(os.path.join(TEX_SRC_DIR, "petrol_teal_fabric_diff.png"), "sRGB")
    tr = nt.nodes.new("ShaderNodeTexImage")
    tr.image = load_img(os.path.join(TEX_SRC_DIR, "petrol_teal_fabric_rough.png"), "Non-Color")
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = load_img(os.path.join(TEX_SRC_DIR, "petrol_teal_fabric_nor.png"), "Non-Color")
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.42

    nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    # Brass | antique: clean tileable patina map
    brass_dp, brass_rp = bake_brass_maps(tmp_dir)
    m_brass = bpy.data.materials["Brass | antique"]
    nt = m_brass.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.78
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = load_img(brass_dp, "sRGB")
    tr = nt.nodes.new("ShaderNodeTexImage")
    tr.image = load_img(brass_rp, "Non-Color")
    nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])

    # Plaque | parchment: direct image texture nodes, zero glow
    m_parch = bpy.data.materials["Plaque | parchment"]
    nt = m_parch.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.28
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = load_img(os.path.join(TEX_SRC_DIR, "plaque_parchment_diff.png"), "sRGB")
    tr = nt.nodes.new("ShaderNodeTexImage")
    tr.image = load_img(os.path.join(TEX_SRC_DIR, "plaque_parchment_rough.png"), "Non-Color")
    nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])


def export_selection(objs, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_viewport = False
        o.hide_render = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_cameras=False,
        export_lights=False,
        export_extras=False,
    )
    print(f"EXPORTED: {os.path.relpath(filepath, REPO)} ({len(objs)} objects)")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp_dir:
        rebuild_gltf_materials(tmp_dir)

        root = bpy.data.objects["WeaponRack"]
        plaque = bpy.data.objects["Plaque"]

        # Separate emblem roots from the empty furniture export
        emblem_roots = {
            "emblem_weapon_sword": bpy.data.objects["Plaque_Weapon_Sword"],
            "emblem_element_fire": bpy.data.objects["Plaque_Element_Fire"],
            "emblem_element_frost": bpy.data.objects["Plaque_Element_Frost"],
            "emblem_element_nature": bpy.data.objects["Plaque_Element_Nature"],
            "emblem_element_arcane": bpy.data.objects["Plaque_Element_Arcane"],
        }
        emblem_all = set()
        for er in emblem_roots.values():
            emblem_all.add(er)
            for ch in er.children_recursive:
                emblem_all.add(ch)

        # 1. Export empty furniture (WeaponRack + structural Plaque frame/parchment/rivets, NO icons, NO Review_Setup)
        furniture_objs = [root] + [
            o for o in root.children_recursive if o not in emblem_all
        ]
        export_selection(furniture_objs, os.path.join(OUT_DIR, "weapon_rack.glb"))

        # 2. Export each modular plaque emblem centered at Plaque local origin (0,0,0)
        # All 5 emblems are authored directly in Plaque-local mesh space, so identity world transform places them identically.
        from mathutils import Matrix
        for fname, er in emblem_roots.items():
            group = [er] + list(er.children_recursive)
            for o in group:
                o.hide_viewport = False
                o.hide_render = False
            er.parent = None
            er.matrix_parent_inverse = Matrix.Identity(4)
            er.matrix_world = Matrix.Identity(4)
            for ch in er.children_recursive:
                ch.matrix_parent_inverse = Matrix.Identity(4)
                ch.matrix_local = Matrix.Identity(4)
            bpy.context.view_layer.update()
            export_selection(group, os.path.join(OUT_DIR, f"{fname}.glb"))

    print("EXPORT_ALL_OK")


if __name__ == "__main__":
    main()
