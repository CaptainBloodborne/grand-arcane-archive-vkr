"""Build editable Blender 5.3+ master for Grand Arcane Archive Weapon Rack (Art Stage 1).

Run:
    blender -b --factory-startup --python-exit-code 1 -P assets/source/containers/weapon_rack_stage1/build_weapon_rack.py
"""

import math
import os
import random
import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
DARK_WOOD_DIR = os.path.join(REPO, "assets", "production", "shared", "textures", "dark_wood")
TEX_DIR = os.path.join(HERE, "textures")
BLEND_PATH = os.path.join(HERE, "WeaponRack.blend")

# ---------------------------------------------------------------------------
# Authoritative dimensions (metres, Blender +Z up, front -Y == Godot +Z)
# ---------------------------------------------------------------------------
W_TOTAL = 1.800
D_TOTAL = 0.450
H_TOTAL = 2.000

HALF_W = W_TOTAL / 2.0        # 0.900
HALF_D = D_TOTAL / 2.0        # 0.225

POST_INNER_X = 0.720          # Clear post opening = 1.440 m
POST_OUTER_X = 0.856          # Post shaft width = 0.136 m
POST_CX = 0.5 * (POST_INNER_X + POST_OUTER_X)  # 0.788
POST_W = POST_OUTER_X - POST_INNER_X           # 0.136
POST_Y_FRONT = -0.165
POST_Y_BACK = 0.165
POST_D = POST_Y_BACK - POST_Y_FRONT            # 0.330

PLINTH_TOP_Z = 0.285
POST_CAP_Z0 = 1.665
POST_CAP_Z1 = 1.755
FINIAL_TOP_Z = 1.985

LINTEL_Z0 = 1.560
LINTEL_Z1 = 1.622

BACKING_Y_FRONT = -0.055      # Recessed 110 mm behind post front face
MOUNT_SADDLE_Y = -0.111       # 88 mm throat: backplate face -0.067 .. lip inner -0.155
MOUNT_X_PLAYABLE = 0.200
TIER_ZS = (0.470, 0.870, 1.270)

PLAQUE_W = 0.510
PLAQUE_H = 0.206
PLAQUE_CZ = 1.732
PLAQUE_Y_FACE = -0.156


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.15
    return scene


def generate_textures():
    """Generate crisp, subtle procedural textures for petrol-teal fabric and ivory parchment."""
    from PIL import Image, ImageDraw, ImageFilter

    os.makedirs(TEX_DIR, exist_ok=True)
    rng = random.Random(4207)

    # 1. Petrol-teal matte woven textile (diffuse, roughness, normal)
    size = 512
    diff = Image.new("RGB", (size, size))
    rough = Image.new("L", (size, size))
    height = [[0.0] * size for _ in range(size)]
    dp = diff.load()
    rp = rough.load()

    # Subtle warp/weft canvas weave (4 px pitch -> ~5 mm weave at 0.6 m tile, subtle & crisp)
    # Low-frequency tonal mottling so fabric feels hand-dyed, not flat plastic
    coarse = Image.new("L", (32, 32))
    cp = coarse.load()
    for y in range(32):
        for x in range(32):
            cp[x, y] = int(128 + rng.uniform(-24, 24))
    coarse = coarse.resize((size, size), Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(6))
    cm = coarse.load()

    base_r, base_g, base_b = 26, 65, 67  # sRGB petrol-teal (~#1A4143)
    for y in range(size):
        wy = math.sin(y * math.pi / 2.0)
        for x in range(size):
            wx = math.sin(x * math.pi / 2.0)
            # Plain weave alternation
            cell = ((x // 2) + (y // 2)) & 1
            warp = 0.5 + 0.5 * math.sin((x if cell == 0 else y) * math.pi / 2.0)
            cross = 0.5 + 0.5 * math.cos((y if cell == 0 else x) * math.pi / 2.0)
            h_val = 0.58 * warp + 0.42 * cross + rng.uniform(-0.07, 0.07)
            height[y][x] = h_val

            mottle = (cm[x, y] - 128) / 128.0
            shade = 1.0 + 0.11 * (h_val - 0.5) + 0.08 * mottle
            r = max(0, min(255, int(base_r * shade)))
            g = max(0, min(255, int(base_g * shade)))
            b = max(0, min(255, int(base_b * shade)))
            dp[x, y] = (r, g, b)
            # Matte fabric roughness 0.84..0.94
            rv = int(226 - 14 * (h_val - 0.5) - 6 * mottle)
            rp[x, y] = max(205, min(245, rv))

    nor = Image.new("RGB", (size, size))
    npix = nor.load()
    strength = 1.35
    for y in range(size):
        ym = (y - 1) % size
        yp = (y + 1) % size
        for x in range(size):
            xm = (x - 1) % size
            xp = (x + 1) % size
            dx = (height[y][xp] - height[y][xm]) * strength
            dy = (height[yp][x] - height[ym][x]) * strength
            nx, ny, nz = -dx, dy, 1.0
            inv = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
            npix[x, y] = (
                int((nx * inv * 0.5 + 0.5) * 255),
                int((ny * inv * 0.5 + 0.5) * 255),
                int((nz * inv * 0.5 + 0.5) * 255),
            )

    tex_paths = {
        "teal_diff": os.path.join(TEX_DIR, "petrol_teal_fabric_diff.png"),
        "teal_rough": os.path.join(TEX_DIR, "petrol_teal_fabric_rough.png"),
        "teal_nor": os.path.join(TEX_DIR, "petrol_teal_fabric_nor.png"),
        "parch_diff": os.path.join(TEX_DIR, "plaque_parchment_diff.png"),
        "parch_rough": os.path.join(TEX_DIR, "plaque_parchment_rough.png"),
    }
    diff.save(tex_paths["teal_diff"])
    rough.save(tex_paths["teal_rough"])
    nor.save(tex_paths["teal_nor"])

    # 2. Warm ivory parchment with gentle edge aging & subtle fiber grain
    pw, ph = 1024, 512
    p_noise = Image.new("L", (64, 32))
    pn = p_noise.load()
    for y in range(32):
        for x in range(64):
            pn[x, y] = int(128 + rng.uniform(-35, 35))
    p_noise = p_noise.resize((pw, ph), Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(10))
    pnm = p_noise.load()

    p_fine = Image.new("L", (256, 128))
    pf = p_fine.load()
    for y in range(128):
        for x in range(256):
            pf[x, y] = int(128 + rng.uniform(-22, 22))
    p_fine = p_fine.resize((pw, ph), Image.Resampling.BICUBIC)
    pfm = p_fine.load()

    p_diff = Image.new("RGB", (pw, ph))
    p_rough = Image.new("L", (pw, ph))
    pdp = p_diff.load()
    prp = p_rough.load()
    for y in range(ph):
        ny = abs((y / (ph - 1)) * 2.0 - 1.0)
        for x in range(pw):
            nx = abs((x / (pw - 1)) * 2.0 - 1.0)
            edge = max(nx ** 2.6, ny ** 2.6)
            m1 = (pnm[x, y] - 128) / 128.0
            m2 = (pfm[x, y] - 128) / 128.0
            # Ivory center (248, 232, 194) warming to rich golden-ochre parchment rim (192, 146, 84)
            t = max(0.0, min(1.0, edge * 0.92 + 0.10 * m1))
            r = (248 * (1 - t) + 190 * t) + 7 * m2
            g = (232 * (1 - t) + 146 * t) + 6 * m2
            b = (194 * (1 - t) + 84 * t) + 5 * m2
            pdp[x, y] = (
                max(0, min(255, int(r))),
                max(0, min(255, int(g))),
                max(0, min(255, int(b))),
            )
            rv = int(196 + 18 * t + 10 * m2)
            prp[x, y] = max(170, min(230, rv))

    p_diff.save(tex_paths["parch_diff"])
    p_rough.save(tex_paths["parch_rough"])
    return tex_paths


def load_packed_image(filepath, colorspace="sRGB"):
    img = bpy.data.images.load(filepath, check_existing=True)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def make_oak_material(name, tint_rgb, imgs, rough_bias=0.0, nor_strength=0.45, ao_dark=0.58):
    """Warm dark reddish oak using repo dark_wood PBR maps + AO cavity & soft bevel warmth."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.42
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    t_diff = nt.nodes.new("ShaderNodeTexImage")
    t_diff.image = imgs["wood_diff"]
    t_rough = nt.nodes.new("ShaderNodeTexImage")
    t_rough.image = imgs["wood_rough"]
    t_nor = nt.nodes.new("ShaderNodeTexImage")
    t_nor.image = imgs["wood_nor"]

    # Multiply warm reddish-oak tint over dark_wood_diff (matching Apothecary_190 pipeline)
    mix_tint = nt.nodes.new("ShaderNodeMix")
    mix_tint.data_type = "RGBA"
    mix_tint.blend_type = "MULTIPLY"
    mix_tint.inputs["Factor"].default_value = 1.0
    mix_tint.inputs["B"].default_value = (*tint_rgb, 1.0)
    nt.links.new(t_diff.outputs["Color"], mix_tint.inputs["A"])

    # Warm reddish lift so oak reads warm reddish-chestnut rather than cold grey-brown
    mix_warm = nt.nodes.new("ShaderNodeMix")
    mix_warm.data_type = "RGBA"
    mix_warm.blend_type = "MIX"
    mix_warm.inputs["Factor"].default_value = 0.22
    mix_warm.inputs["B"].default_value = (tint_rgb[0] * 0.42, tint_rgb[1] * 0.16, tint_rgb[2] * 0.06, 1.0)
    nt.links.new(mix_tint.outputs["Result"], mix_warm.inputs["A"])

    # Restrained AO crevice darkening for hand-painted architectural depth
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.075
    nt.links.new(mix_warm.outputs["Result"], ao.inputs["Color"])

    ramp_ao = nt.nodes.new("ShaderNodeMapRange")
    ramp_ao.inputs["From Min"].default_value = 0.25
    ramp_ao.inputs["From Max"].default_value = 1.0
    ramp_ao.inputs["To Min"].default_value = ao_dark
    ramp_ao.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], ramp_ao.inputs["Value"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 1.0
    nt.links.new(mix_warm.outputs["Result"], mix_ao.inputs["A"])
    nt.links.new(ramp_ao.outputs["Result"], mix_ao.inputs["B"])

    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    # Roughness with subtle bias
    r_math = nt.nodes.new("ShaderNodeMath")
    r_math.operation = "ADD"
    r_math.use_clamp = True
    r_math.inputs[1].default_value = rough_bias
    nt.links.new(t_rough.outputs["Color"], r_math.inputs[0])
    nt.links.new(r_math.outputs["Value"], bsdf.inputs["Roughness"])

    # Normal map
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = nor_strength
    nt.links.new(t_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def build_materials(tex_paths):
    imgs = {
        "wood_diff": load_packed_image(os.path.join(DARK_WOOD_DIR, "dark_wood_diff_1k.jpg"), "sRGB"),
        "wood_rough": load_packed_image(os.path.join(DARK_WOOD_DIR, "dark_wood_rough_1k.jpg"), "Non-Color"),
        "wood_nor": load_packed_image(os.path.join(DARK_WOOD_DIR, "dark_wood_nor_gl_1k.jpg"), "Non-Color"),
        "teal_diff": load_packed_image(tex_paths["teal_diff"], "sRGB"),
        "teal_rough": load_packed_image(tex_paths["teal_rough"], "Non-Color"),
        "teal_nor": load_packed_image(tex_paths["teal_nor"], "Non-Color"),
        "parch_diff": load_packed_image(tex_paths["parch_diff"], "sRGB"),
        "parch_rough": load_packed_image(tex_paths["parch_rough"], "Non-Color"),
    }

    mats = {}
    # Warm dark reddish oak family (harmonized with Apothecary_190 + Bookshelf while preserving reference warm reddish oak)
    mats["oak_heart"] = make_oak_material("Oak | heart", (0.50, 0.27, 0.15), imgs, rough_bias=0.00, nor_strength=0.45, ao_dark=0.52)
    mats["oak_rubbed"] = make_oak_material("Oak | rubbed", (0.72, 0.40, 0.20), imgs, rough_bias=-0.03, nor_strength=0.38, ao_dark=0.64)
    mats["oak_deep"] = make_oak_material("Oak | deep", (0.30, 0.16, 0.092), imgs, rough_bias=0.06, nor_strength=0.50, ao_dark=0.45)

    # Petrol-teal matte woven textile backing
    m_teal = bpy.data.materials.new("Petrol Teal | fabric")
    m_teal.use_nodes = True
    nt = m_teal.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.22
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.22
        bsdf.inputs["Sheen Roughness"].default_value = 0.65
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (4.5, 4.5, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = imgs["teal_diff"]
    tr = nt.nodes.new("ShaderNodeTexImage")
    tr.image = imgs["teal_rough"]
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = imgs["teal_nor"]
    for n in (td, tr, tn):
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])

    # Soft perimeter shadow vignette via AO so recess edges ground cleanly
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.14
    rmp = nt.nodes.new("ShaderNodeMapRange")
    rmp.inputs["From Min"].default_value = 0.15
    rmp.inputs["From Max"].default_value = 1.0
    rmp.inputs["To Min"].default_value = 0.50
    rmp.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], rmp.inputs["Value"])

    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 1.0
    nt.links.new(td.outputs["Color"], mx.inputs["A"])
    nt.links.new(rmp.outputs["Result"], mx.inputs["B"])
    nt.links.new(mx.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])

    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.42
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["teal_fabric"] = m_teal

    # Petrol-teal post/crown recessed inlay enamel (harmonized with Meridian Verdigris + backing)
    m_inlay = bpy.data.materials.new("Petrol Teal | inlay")
    m_inlay.use_nodes = True
    bsdf = next(n for n in m_inlay.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.032, 0.145, 0.125, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.12
    bsdf.inputs["Roughness"].default_value = 0.46
    mats["teal_inlay"] = m_inlay

    # Antique brass (edging, finials, plaque frame, cradles)
    m_brass = bpy.data.materials.new("Brass | antique")
    m_brass.use_nodes = True
    nt = m_brass.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.78
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.04
    rmp = nt.nodes.new("ShaderNodeMapRange")
    rmp.inputs["From Min"].default_value = 0.20
    rmp.inputs["From Max"].default_value = 1.0
    rmp.inputs["To Min"].default_value = 0.48
    rmp.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], rmp.inputs["Value"])

    # Subtle metallic patina noise
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 28.0
    ns.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    mx_c = nt.nodes.new("ShaderNodeMix")
    mx_c.data_type = "RGBA"
    mx_c.inputs["A"].default_value = (0.44, 0.255, 0.072, 1.0)
    mx_c.inputs["B"].default_value = (0.66, 0.425, 0.135, 1.0)
    nt.links.new(ns.outputs["Fac"], mx_c.inputs["Factor"])

    mx_ao = nt.nodes.new("ShaderNodeMix")
    mx_ao.data_type = "RGBA"
    mx_ao.blend_type = "MULTIPLY"
    mx_ao.inputs["Factor"].default_value = 1.0
    nt.links.new(mx_c.outputs["Result"], mx_ao.inputs["A"])
    nt.links.new(rmp.outputs["Result"], mx_ao.inputs["B"])
    nt.links.new(mx_ao.outputs["Result"], bsdf.inputs["Base Color"])

    rmp_r = nt.nodes.new("ShaderNodeMapRange")
    rmp_r.inputs["From Min"].default_value = 0.25
    rmp_r.inputs["From Max"].default_value = 0.75
    rmp_r.inputs["To Min"].default_value = 0.30
    rmp_r.inputs["To Max"].default_value = 0.46
    nt.links.new(ns.outputs["Fac"], rmp_r.inputs["Value"])
    nt.links.new(rmp_r.outputs["Result"], bsdf.inputs["Roughness"])
    mats["brass"] = m_brass

    # Warm ivory parchment (zero glow)
    m_parch = bpy.data.materials.new("Plaque | parchment")
    m_parch.use_nodes = True
    nt = m_parch.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.28
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = imgs["parch_diff"]
    tr = nt.nodes.new("ShaderNodeTexImage")
    tr.image = imgs["parch_rough"]
    nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    mats["parchment"] = m_parch

    def make_pigment(name, rgba, rough=0.58):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = rgba
        b.inputs["Metallic"].default_value = 0.0
        b.inputs["Roughness"].default_value = rough
        b.inputs["Specular IOR Level"].default_value = 0.30
        b.inputs["Emission Strength"].default_value = 0.0
        return m

    # Plaque matte pigments (zero glow, strong shape + color contrast)
    mats["pigment_sword"] = make_pigment("Plaque | sword ink", (0.042, 0.018, 0.008, 1.0), 0.54)
    mats["pigment_fire"] = make_pigment("Plaque | fire red", (0.66, 0.048, 0.009, 1.0), 0.54)
    mats["pigment_fire_inner"] = make_pigment("Plaque | fire gold", (0.94, 0.28, 0.016, 1.0), 0.52)
    mats["pigment_frost"] = make_pigment("Plaque | frost blue", (0.025, 0.34, 0.72, 1.0), 0.52)
    mats["pigment_nature"] = make_pigment("Plaque | nature green", (0.055, 0.30, 0.025, 1.0), 0.56)
    mats["pigment_nature_vein"] = make_pigment("Plaque | nature midrib", (0.42, 0.64, 0.18, 1.0), 0.60)
    mats["pigment_arcane"] = make_pigment("Plaque | arcane violet", (0.20, 0.038, 0.42, 1.0), 0.52)
    mats["pigment_arcane_inner"] = make_pigment("Plaque | arcane ivory", (0.90, 0.82, 0.64, 1.0), 0.60)
    return mats


# ---------------------------------------------------------------------------
# Mesh / UV helpers
# ---------------------------------------------------------------------------
def apply_box_uv(bm, scale=0.85, grain="H"):
    """Assign clean directional box-projected UVs matching dark_wood_diff_1k.jpg (grain runs along U!).
    grain='H' -> horizontal grain along X/Y; grain='V' -> vertical grain along Z.
    """
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ay >= ax:
                if grain == "V":
                    u, v = co.z * scale, co.x * scale
                else:
                    u, v = co.x * scale, co.z * scale
            else:
                if grain == "V":
                    u, v = co.z * scale, co.y * scale
                else:
                    u, v = co.y * scale, co.z * scale
            loop[uv_layer].uv = (u, v)


def finalize_bmesh(bm, name, mat, collection, parent, loc=(0, 0, 0), grain="H", uv_scale=0.85,
                   bevel_width=0.0, bevel_segs=2, smooth=False, planar_uv_box=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_width > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_width,
            segments=bevel_segs,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if planar_uv_box is not None:
        # Map (x, z) directly to 0..1 for plaques / flat fabric
        x0, x1, z0, z1 = planar_uv_box
        uv_layer = bm.loops.layers.uv.verify()
        dx = max(1e-6, x1 - x0)
        dz = max(1e-6, z1 - z0)
        for f in bm.faces:
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = ((co.x - x0) / dx, (co.z - z0) / dz)
    else:
        apply_box_uv(bm, scale=uv_scale, grain=grain)

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    if mat is not None:
        mesh.materials.append(mat)

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def add_box(bm, cx, cy, cz, sx, sy, sz):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=verts)
    return verts


def make_box_obj(name, cx, cy, cz, sx, sy, sz, mat, col, parent,
                 grain="H", bevel=0.004, segs=2, uv_scale=0.85, planar_uv=None):
    bm = bmesh.new()
    add_box(bm, cx, cy, cz, sx, sy, sz)
    return finalize_bmesh(
        bm, name, mat, col, parent,
        grain=grain, uv_scale=uv_scale, bevel_width=bevel, bevel_segs=segs,
        planar_uv_box=planar_uv,
    )


def extrude_2d_xz(pts_xz, y_front, y_back, name, mat, col, parent,
                  grain="H", bevel=0.0, segs=1, uv_scale=0.85, smooth=False, planar_uv=None):
    """Create a closed manifold solid from a CCW 2D polygon in the XZ plane, extruded along Y."""
    # Ensure CCW winding in XZ (signed area > 0)
    area = 0.0
    n = len(pts_xz)
    for i in range(n):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[(i + 1) % n]
        area += x0 * z1 - x1 * z0
    if area < 0:
        pts_xz = list(reversed(pts_xz))

    bm = bmesh.new()
    front_v = [bm.verts.new((x, y_front, z)) for (x, z) in pts_xz]
    back_v = [bm.verts.new((x, y_back, z)) for (x, z) in pts_xz]
    bm.faces.new(front_v)
    bm.faces.new(list(reversed(back_v)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([front_v[j], front_v[i], back_v[i], back_v[j]])

    return finalize_bmesh(
        bm, name, mat, col, parent,
        grain=grain, uv_scale=uv_scale, bevel_width=bevel, bevel_segs=segs,
        smooth=smooth, planar_uv_box=planar_uv,
    )


def extrude_ribbon_xz(outer_pts, inner_pts, y_front, y_back, name, mat, col, parent,
                      grain="H", bevel=0.0015, segs=1, uv_scale=0.85):
    """Create a closed manifold hollow frame/arch ribbon between matching outer & inner XZ loops."""
    n = len(outer_pts)
    assert len(inner_pts) == n
    bm = bmesh.new()
    of = [bm.verts.new((x, y_front, z)) for (x, z) in outer_pts]
    ob = [bm.verts.new((x, y_back, z)) for (x, z) in outer_pts]
    inf = [bm.verts.new((x, y_front, z)) for (x, z) in inner_pts]
    inb = [bm.verts.new((x, y_back, z)) for (x, z) in inner_pts]

    for i in range(n):
        j = (i + 1) % n
        # Front face, back face, outer rim, inner rim
        bm.faces.new([of[i], of[j], inf[j], inf[i]])
        bm.faces.new([ob[j], ob[i], inb[i], inb[j]])
        bm.faces.new([of[j], of[i], ob[i], ob[j]])
        bm.faces.new([inf[i], inf[j], inb[j], inb[i]])

    return finalize_bmesh(
        bm, name, mat, col, parent,
        grain=grain, uv_scale=uv_scale, bevel_width=bevel, bevel_segs=segs,
    )


def extrude_open_arch_ribbon(outer_pts, inner_pts, y_front, y_back, name, mat, col, parent,
                             grain="H", bevel=0.0015, segs=1, uv_scale=0.85):
    """Closed manifold open-bottom arch moulding between outer and inner point chains (left->right)."""
    n = len(outer_pts)
    assert len(inner_pts) == n
    bm = bmesh.new()
    of = [bm.verts.new((x, y_front, z)) for (x, z) in outer_pts]
    ob = [bm.verts.new((x, y_back, z)) for (x, z) in outer_pts]
    inf = [bm.verts.new((x, y_front, z)) for (x, z) in inner_pts]
    inb = [bm.verts.new((x, y_back, z)) for (x, z) in inner_pts]

    for i in range(n - 1):
        j = i + 1
        bm.faces.new([of[i], of[j], inf[j], inf[i]])
        bm.faces.new([ob[j], ob[i], inb[i], inb[j]])
        bm.faces.new([of[j], of[i], ob[i], ob[j]])
        bm.faces.new([inf[i], inf[j], inb[j], inb[i]])

    # End caps at i=0 and i=n-1
    bm.faces.new([of[0], inf[0], inb[0], ob[0]])
    bm.faces.new([of[-1], ob[-1], inb[-1], inf[-1]])

    return finalize_bmesh(
        bm, name, mat, col, parent,
        grain=grain, uv_scale=uv_scale, bevel_width=bevel, bevel_segs=segs,
    )


def make_empty(name, col, parent, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.08
    e.location = loc
    col.objects.link(e)
    if parent is not None:
        e.parent = parent
    return e


def share_mirror_x(obj, new_name, col, parent):
    """Create a sibling instance sharing mesh data, placed at mirrored X (for symmetric meshes)."""
    inst = bpy.data.objects.new(new_name, obj.data)
    inst.location = (-obj.location.x, obj.location.y, obj.location.z)
    col.objects.link(inst)
    inst.parent = parent
    return inst


# ---------------------------------------------------------------------------
# Gothic arch curve helper
# ---------------------------------------------------------------------------
def pointed_arch_chain(cx, z_spring, half_span, z_apex, steps=18, ogee=0.0):
    """Generate left-to-right pointed Gothic arch with a CRISP Gothic peak (matching reference)."""
    pts = []
    h = z_apex - z_spring
    # Left half: t in [0..1] from left spring to sharp pointed apex
    for i in range(steps + 1):
        t = i / steps
        x = cx - half_span * (1.0 - t)
        if ogee == 0.0:
            # Classic pointed Gothic lancet arc: rises steeply from spring, meets at crisp angle at apex
            z = z_spring + h * (1.0 - (1.0 - t) ** 1.65)
        else:
            # Classic Gothic pointed ogee gable: swells cleanly over plaque corners, then sweeps up into a crisp pointed Gothic peak!
            z_arch = 1.0 - (1.0 - t) ** 1.38
            # Subtle ogee tip inflection right near t -> 1 so the central peak points crisply upward like reference
            z_tip = ogee * (t ** 3.0) * (1.0 - t) * 2.2
            z = z_spring + h * min(1.0, max(0.0, z_arch - z_tip))
        pts.append((x, z))
    for i in range(steps - 1, -1, -1):
        x_l, z_l = pts[i]
        pts.append((2.0 * cx - x_l, z_l))
    return pts


def offset_arch_chain(pts, dx_out, dz_out, cx, z_spring):
    """Clean radial outward offset keeping a crisp pointed Gothic apex."""
    out = []
    n = len(pts)
    mid = n // 2
    for idx, (x, z) in enumerate(pts):
        if idx == 0:
            out.append((x - dx_out, z))
        elif idx == n - 1:
            out.append((x + dx_out, z))
        elif idx == mid:
            out.append((x, z + dz_out))
        else:
            # Use one-sided tangent on each side of the sharp apex so apex corner stays crisp!
            if idx < mid:
                x0, z0 = pts[idx - 1]
                x1, z1 = pts[idx + 1]
            else:
                x0, z0 = pts[idx - 1]
                x1, z1 = pts[idx + 1]
            tx, tz = x1 - x0, z1 - z0
            nx, nz = -tz, tx
            ln = math.hypot(nx, nz) or 1.0
            nx, nz = nx / ln, nz / ln
            out.append((x + nx * dx_out, z + nz * dz_out))
    return out


# ---------------------------------------------------------------------------
# Component builders
# ---------------------------------------------------------------------------
def build_plinth(mats, col, root):
    grp = make_empty("Plinth", col, root)

    # Lowest stepped plinth footing: exact 1.800 W x 0.450 D
    make_box_obj("Plinth_Step1", 0.0, 0.0, 0.029, W_TOTAL, D_TOTAL, 0.058,
                 mats["oak_heart"], col, grp, grain="H", bevel=0.005)
    # Rubbed top bevel lip on Step 1
    make_box_obj("Plinth_Step1_Lip", 0.0, 0.0, 0.058, W_TOTAL - 0.016, D_TOTAL - 0.016, 0.010,
                 mats["oak_rubbed"], col, grp, grain="H", bevel=0.003)

    # Second plinth step
    make_box_obj("Plinth_Step2", 0.0, 0.0, 0.088, 1.744, 0.412, 0.054,
                 mats["oak_heart"], col, grp, grain="H", bevel=0.004)
    # Moulded collar band
    make_box_obj("Plinth_Collar", 0.0, 0.0, 0.118, 1.762, 0.422, 0.016,
                 mats["oak_rubbed"], col, grp, grain="H", bevel=0.004)

    # Central base rail between posts (solid oak, no drawers or doors)
    make_box_obj("Plinth_BaseBeam", 0.0, 0.002, 0.190, 1.448, 0.344, 0.138,
                 mats["oak_heart"], col, grp, grain="H", bevel=0.004)
    # Recessed decorative horizontal moulding band on front of base rail
    make_box_obj("Plinth_BaseRecess", 0.0, -0.168, 0.190, 1.350, 0.016, 0.064,
                 mats["oak_deep"], col, grp, grain="H", bevel=0.003)
    make_box_obj("Plinth_BaseMouldTop", 0.0, -0.175, 0.228, 1.380, 0.016, 0.014,
                 mats["oak_rubbed"], col, grp, grain="H", bevel=0.003)
    make_box_obj("Plinth_BaseMouldBot", 0.0, -0.175, 0.152, 1.380, 0.016, 0.014,
                 mats["oak_rubbed"], col, grp, grain="H", bevel=0.003)
    # Projecting upper plinth cap rail across the opening
    make_box_obj("Plinth_TopCap", 0.0, -0.004, 0.272, 1.454, 0.368, 0.026,
                 mats["oak_rubbed"], col, grp, grain="H", bevel=0.005)

    # Left & right post pedestal blocks (shared meshes, centred at X = +/- POST_CX)
    ped_l = make_box_obj("Plinth_Pedestal_L", 0.0, 0.0, 0.194, 0.172, 0.386, 0.146,
                         mats["oak_heart"], col, grp, grain="V", bevel=0.004)
    ped_l.location = (-POST_CX, 0.0, 0.0)
    share_mirror_x(ped_l, "Plinth_Pedestal_R", col, grp)

    ped_cap_l = make_box_obj("Plinth_PedestalCap_L", 0.0, 0.0, 0.281, 0.194, 0.408, 0.028,
                             mats["oak_rubbed"], col, grp, grain="H", bevel=0.005)
    ped_cap_l.location = (-POST_CX, 0.0, 0.0)
    share_mirror_x(ped_cap_l, "Plinth_PedestalCap_R", col, grp)

    return grp


def build_finial_mesh(name, mat):
    """Build one turned + 4-faceted spear-shaped antique brass finial mesh (origin at base Z=0)."""
    bm = bmesh.new()

    # Turned base rings + bulbous urn (Z = 0.000 .. 0.088)
    profile = [
        (0.000, 0.050),
        (0.012, 0.050),
        (0.018, 0.042),
        (0.024, 0.046),
        (0.032, 0.038),
        (0.040, 0.028),
        (0.052, 0.040),
        (0.064, 0.046),
        (0.074, 0.042),
        (0.082, 0.030),
        (0.088, 0.034),
    ]
    segs = 16
    rings = []
    for z, r in profile:
        ring = []
        for i in range(segs):
            a = (2.0 * math.pi * i) / segs
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    bm.faces.new(list(reversed(rings[0])))
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
    bm.faces.new(rings[-1])

    # Crisp 4-faceted spear point (Z = 0.086 .. 0.230 -> world 1.755+0.230 = 1.985 m)
    spear_base_z = 0.086
    spear_mid_z = 0.112
    spear_tip_z = 0.230
    b_ring = [bm.verts.new((r * math.cos(a), r * math.sin(a), spear_base_z))
              for a, r in [(0, 0.030), (math.pi/2, 0.030), (math.pi, 0.030), (3*math.pi/2, 0.030)]]
    m_ring = [bm.verts.new((r * math.cos(a), r * math.sin(a), spear_mid_z))
              for a, r in [(0, 0.043), (math.pi/2, 0.043), (math.pi, 0.043), (3*math.pi/2, 0.043)]]
    # Tiny flat apex quad (0.002 m) for watertight manifold + clean catchlight
    t_ring = [bm.verts.new((r * math.cos(a), r * math.sin(a), spear_tip_z))
              for a, r in [(0, 0.0018), (math.pi/2, 0.0018), (math.pi, 0.0018), (3*math.pi/2, 0.0018)]]
    bm.faces.new(list(reversed(b_ring)))
    for r0, r1 in ((b_ring, m_ring), (m_ring, t_ring)):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
    bm.faces.new(t_ring)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_box_uv(bm, scale=2.0, grain="V")
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    return mesh


def build_posts(mats, col, root):
    grp = make_empty("Posts", col, root)

    # Shared post shaft (local X=0 placed at +/- POST_CX -> inner face +/- 0.720, outer +/- 0.856)
    shaft_h = POST_CAP_Z0 - 0.295
    shaft_cz = 0.295 + shaft_h * 0.5
    shaft_l = make_box_obj("Post_Shaft_L", 0.0, 0.0, shaft_cz, POST_W, POST_D, shaft_h,
                           mats["oak_heart"], col, grp, grain="V", bevel=0.005)
    shaft_l.location = (-POST_CX, 0.0, 0.0)
    share_mirror_x(shaft_l, "Post_Shaft_R", col, grp)

    # Vertical rubbed chamfer pilasters along front left/right arris of each post
    for tag, dx in (("Outer", -0.056), ("Inner", +0.056)):
        pil = make_box_obj(f"Post_Pilaster_{tag}_L", dx, POST_Y_FRONT - 0.002, shaft_cz,
                           0.022, 0.016, shaft_h - 0.010,
                           mats["oak_rubbed"], col, grp, grain="V", bevel=0.003)
        pil.location = (-POST_CX, 0.0, 0.0)
        # Mirror symmetrically across the rack
        inst = bpy.data.objects.new(f"Post_Pilaster_{tag}_R", pil.data)
        inst.location = (POST_CX, 0.0, 0.0)
        col.objects.link(inst)
        inst.parent = grp

    # Vertical central fluted oak recess on shaft front between upper & lower lancets
    flute_l = make_box_obj("Post_Flute_L", 0.0, POST_Y_FRONT + 0.003, 0.780, 0.054, 0.014, 0.620,
                           mats["oak_deep"], col, grp, grain="V", bevel=0.002)
    flute_l.location = (-POST_CX, 0.0, 0.0)
    share_mirror_x(flute_l, "Post_Flute_R", col, grp)

    # Upper Gothic pointed lancet teal recess + slim antique brass edging (Z = 1.09 .. 1.59)
    # Matching Weapon_Rack_Reference.png: elongated pointed Gothic arch top + pointed chevron base
    upper_in = [
        (0.0, 1.572),
        (-0.026, 1.500),
        (-0.026, 1.155),
        (0.0, 1.105),
        (0.026, 1.155),
        (0.026, 1.500),
    ]
    upper_out = [
        (0.0, 1.592),
        (-0.036, 1.506),
        (-0.036, 1.148),
        (0.0, 1.086),
        (0.036, 1.148),
        (0.036, 1.506),
    ]
    ul_teal = extrude_2d_xz(upper_in, POST_Y_FRONT - 0.002, POST_Y_FRONT + 0.010,
                            "Post_UpperTeal_L", mats["teal_inlay"], col, grp, grain="V")
    ul_teal.location = (-POST_CX, 0.0, 0.0)
    share_mirror_x(ul_teal, "Post_UpperTeal_R", col, grp)

    ul_brass = extrude_ribbon_xz(upper_out, upper_in, POST_Y_FRONT - 0.009, POST_Y_FRONT + 0.004,
                                 "Post_UpperBrass_L", mats["brass"], col, grp, grain="V", bevel=0.0015)
    ul_brass.location = (-POST_CX, 0.0, 0.0)
    share_mirror_x(ul_brass, "Post_UpperBrass_R", col, grp)

    # Upper Gothic chevron oak hood directly above upper lancet
    hood_in = [(-0.044, 1.530), (0.0, 1.612), (0.044, 1.530)]
    hood_out = [(-0.056, 1.536), (0.0, 1.632), (0.056, 1.536)]
    ul_hood = extrude_open_arch_ribbon(hood_out, hood_in, POST_Y_FRONT - 0.011, POST_Y_FRONT + 0.004,
                                       "Post_UpperHood_L", mats["oak_rubbed"], col, grp, grain="V", bevel=0.0015)
    ul_hood.location = (-POST_CX, 0.0, 0.0)
    share_mirror_x(ul_hood, "Post_UpperHood_R", col, grp)

    # Lower pointed Gothic triangular teal inlay + brass edging (Z = 0.34 .. 0.48)
    low_in = [
        (0.0, 0.460),
        (-0.026, 0.352),
        (0.026, 0.352),
    ]
    low_out = [
        (0.0, 0.480),
        (-0.036, 0.342),
        (0.036, 0.342),
    ]
    ll_teal = extrude_2d_xz(low_in, POST_Y_FRONT - 0.002, POST_Y_FRONT + 0.010,
                            "Post_LowerTeal_L", mats["teal_inlay"], col, grp, grain="V")
    ll_teal.location = (-POST_CX, 0.0, 0.0)
    share_mirror_x(ll_teal, "Post_LowerTeal_R", col, grp)

    ll_brass = extrude_ribbon_xz(low_out, low_in, POST_Y_FRONT - 0.009, POST_Y_FRONT + 0.004,
                                 "Post_LowerBrass_L", mats["brass"], col, grp, grain="V", bevel=0.0015)
    ll_brass.location = (-POST_CX, 0.0, 0.0)
    share_mirror_x(ll_brass, "Post_LowerBrass_R", col, grp)

    # Outer side architectural recessed oak panels (visible in side & 3/4 views!)
    side_l = make_box_obj("Post_SidePanel_L", -POST_OUTER_X - 0.002, 0.0, 0.980,
                          0.012, 0.195, 1.180, mats["oak_deep"], col, grp, grain="V", bevel=0.003)
    side_r = bpy.data.objects.new("Post_SidePanel_R", side_l.data)
    side_r.location = (2.0 * (POST_OUTER_X + 0.002), 0.0, 0.0)
    # Build cleanly centered so sharing works without offset trick
    bpy.data.objects.remove(side_r, do_unlink=True)
    bpy.data.objects.remove(side_l, do_unlink=True)

    sp_l = make_box_obj("Post_SidePanel_L", 0.0, 0.0, 0.980, 0.012, 0.195, 1.180,
                        mats["oak_deep"], col, grp, grain="V", bevel=0.003)
    sp_l.location = (-POST_OUTER_X, 0.0, 0.0)
    share_mirror_x(sp_l, "Post_SidePanel_R", col, grp)

    # Post capitals (stepped oak + slim antique brass collar band)
    cap_neck_l = make_box_obj("Post_BrassCollar_L", 0.0, 0.0, 1.668, 0.150, 0.344, 0.012,
                              mats["brass"], col, grp, grain="H", bevel=0.002)
    cap_neck_l.location = (-POST_CX, 0.0, 0.0)
    share_mirror_x(cap_neck_l, "Post_BrassCollar_R", col, grp)

    cap_mid_l = make_box_obj("Post_CapitalBase_L", 0.0, 0.0, 1.698, 0.172, 0.366, 0.048,
                             mats["oak_heart"], col, grp, grain="H", bevel=0.004)
    cap_mid_l.location = (-POST_CX, 0.0, 0.0)
    share_mirror_x(cap_mid_l, "Post_CapitalBase_R", col, grp)

    cap_top_l = make_box_obj("Post_CapitalCornice_L", 0.0, 0.0, 1.739, 0.198, 0.392, 0.032,
                             mats["oak_rubbed"], col, grp, grain="H", bevel=0.005)
    cap_top_l.location = (-POST_CX, 0.0, 0.0)
    share_mirror_x(cap_top_l, "Post_CapitalCornice_R", col, grp)

    # Two spear-shaped antique brass finials (shared mesh!)
    finial_mesh = build_finial_mesh("Post_Finial_Mesh", mats["brass"])
    for tag, x in (("L", -POST_CX), ("R", +POST_CX)):
        fo = bpy.data.objects.new(f"Post_Finial_{tag}", finial_mesh)
        fo.location = (x, 0.0, POST_CAP_Z1)
        col.objects.link(fo)
        fo.parent = grp

    return grp


def build_backing(mats, col, root):
    grp = make_empty("Backing", col, root)

    # Rigid solid oak backing board closing the rear cleanly (no exposed planks behind weapons)
    make_box_obj("Backing_RigidBoard", 0.0, 0.056, 0.930, 1.460, 0.194, 1.310,
                 mats["oak_heart"], col, grp, grain="V", bevel=0.003)

    # Rear oak trim rails so the back elevation looks finished
    make_box_obj("Backing_RearFrameTop", 0.0, 0.155, 1.530, 1.440, 0.016, 0.090,
                 mats["oak_rubbed"], col, grp, grain="H", bevel=0.003)
    make_box_obj("Backing_RearFrameBot", 0.0, 0.155, 0.340, 1.440, 0.016, 0.090,
                 mats["oak_rubbed"], col, grp, grain="H", bevel=0.003)

    # ONE continuous recessed matte petrol-teal fabric panel (front face exact Y = -0.055 m)
    fab_w = 2.0 * POST_INNER_X  # 1.440
    fab_z0 = PLINTH_TOP_Z       # 0.285
    fab_z1 = LINTEL_Z0          # 1.560
    fab_h = fab_z1 - fab_z0     # 1.275
    fab_thick = 0.016
    make_box_obj(
        "Backing_TealFabric",
        0.0, BACKING_Y_FRONT + fab_thick * 0.5, 0.5 * (fab_z0 + fab_z1),
        fab_w, fab_thick, fab_h,
        mats["teal_fabric"], col, grp,
        grain="H", bevel=0.002,
        planar_uv=(-POST_INNER_X, POST_INNER_X, fab_z0, fab_z1),
    )

    # Subtle recessed cove oak fillet framing left/right/bottom edges of fabric panel
    # Placed strictly behind Y = -0.055 .. -0.072 so clear post opening stays 1.440 at weapon depth!
    make_box_obj("Backing_SillBead", 0.0, BACKING_Y_FRONT - 0.009, fab_z0 + 0.009,
                 fab_w, 0.018, 0.018, mats["oak_deep"], col, grp, grain="H", bevel=0.003)

    # Subtle rounded Gothic upper-corner spandrels (Z = 1.480..1.560, clear above Tier 3 by 210 mm!)
    r_sp = 0.085
    pts_l = [(-POST_INNER_X, fab_z1)]
    for i in range(9):
        a = math.pi * 0.5 * (i / 8.0)  # 0 -> pi/2
        x = (-POST_INNER_X + r_sp) - r_sp * math.sin(a)
        z = (fab_z1 - r_sp) + r_sp * math.cos(a)
        pts_l.append((x, z))
    # Build clean triangle-fan corner spandrel on left and mirror on right
    sp_l = [(-POST_INNER_X, fab_z1), (-POST_INNER_X, fab_z1 - r_sp)]
    for i in range(1, 8):
        a = math.pi * 0.5 * (i / 8.0)
        sp_l.append(((-POST_INNER_X + r_sp) - r_sp * math.cos(a), (fab_z1 - r_sp) + r_sp * math.sin(a)))
    sp_l.append((-POST_INNER_X + r_sp, fab_z1))
    extrude_2d_xz(sp_l, -0.140, BACKING_Y_FRONT + 0.004,
                  "Backing_CornerSpandrel_L", mats["oak_deep"], col, grp, grain="H", bevel=0.003)
    sp_r = [(-x, z) for (x, z) in reversed(sp_l)]
    extrude_2d_xz(sp_r, -0.140, BACKING_Y_FRONT + 0.004,
                  "Backing_CornerSpandrel_R", mats["oak_deep"], col, grp, grain="H", bevel=0.003)

    return grp


def build_crown(mats, col, root):
    grp = make_empty("Crown", col, root)

    # Horizontal Gothic lintel / architrave across the opening (Z = 1.560 .. 1.622)
    make_box_obj("Crown_Lintel", 0.0, -0.005, 0.5 * (LINTEL_Z0 + LINTEL_Z1),
                 2.0 * POST_INNER_X + 0.012, 0.312, LINTEL_Z1 - LINTEL_Z0,
                 mats["oak_heart"], col, grp, grain="H", bevel=0.004)
    make_box_obj("Crown_LintelLip", 0.0, -0.158, LINTEL_Z1 - 0.008,
                 2.0 * POST_INNER_X + 0.012, 0.022, 0.016,
                 mats["oak_rubbed"], col, grp, grain="H", bevel=0.003)
    make_box_obj("Crown_LintelBrass", 0.0, -0.163, 1.590,
                 2.0 * POST_INNER_X, 0.010, 0.009,
                 mats["brass"], col, grp, grain="H", bevel=0.0015)

    # --- Central Pointed Gothic Gable (apex exact Z = 2.000 m, full clearance around plaque!) ---
    # Plaque spans X = +/-0.255, Z = 1.629..1.835 -> inner gable span +/-0.395 clears all 4 corners cleanly!
    c_span_in = 0.395
    c_z0 = LINTEL_Z1 - 0.004
    c_apex_in = 1.938
    c_inner = pointed_arch_chain(0.0, c_z0, c_span_in, c_apex_in, steps=16, ogee=0.14)
    tymp_poly = list(c_inner) + [(c_span_in, c_z0 - 0.006), (-c_span_in, c_z0 - 0.006)]
    extrude_2d_xz(tymp_poly, -0.130, 0.140, "Crown_CentralTympanum",
                  mats["oak_heart"], col, grp, grain="V", bevel=0.003)

    # Recessed dark cove step framing the tympanum
    c_mid = offset_arch_chain(c_inner, 0.020, 0.022, 0.0, c_z0)
    extrude_open_arch_ribbon(c_mid, c_inner, -0.146, -0.115,
                             "Crown_CentralCove", mats["oak_deep"], col, grp, grain="H", bevel=0.002)

    # Carved oak archivolt with warm rubbed bevel highlights
    c_outer = offset_arch_chain(c_mid, 0.032, 0.032, 0.0, c_z0)
    extrude_open_arch_ribbon(c_outer, c_mid, -0.162, 0.144,
                             "Crown_CentralArchivolt", mats["oak_rubbed"], col, grp, grain="H", bevel=0.0035)

    # Slim antique brass outer cresting peaking at EXACT Z = 2.000 m
    c_brass_in = offset_arch_chain(c_mid, 0.028, 0.030, 0.0, c_z0)
    c_brass_out = offset_arch_chain(c_mid, 0.040, 0.042, 0.0, c_z0)
    apex_now = max(z for _, z in c_brass_out)
    dz_fix = H_TOTAL - apex_now
    c_brass_out = [(x, z + dz_fix if z > c_z0 + 0.02 else z) for (x, z) in c_brass_out]
    c_brass_in = [(x, z + dz_fix if z > c_z0 + 0.02 else z) for (x, z) in c_brass_in]
    extrude_open_arch_ribbon(c_brass_out, c_brass_in, -0.165, -0.136,
                             "Crown_CentralBrassCrest", mats["brass"], col, grp, grain="H", bevel=0.0012)

    # --- Flanking Lower Pointed Gothic Arches (fit cleanly between posts +/-0.720 and central gable +/-0.415) ---
    for tag, sign in (("L", -1.0), ("R", +1.0)):
        cx = sign * 0.568
        s_span = 0.128
        s_apex_in = 1.775
        s_inner = pointed_arch_chain(cx, c_z0, s_span, s_apex_in, steps=12, ogee=0.0)

        # Solid oak body behind side arch (clean thickness, no overlap with posts or central gable)
        s_back_poly = offset_arch_chain(s_inner, 0.026, 0.030, cx, c_z0)
        s_back_poly = list(s_back_poly) + [(cx + s_span + 0.026, c_z0 - 0.004), (cx - s_span - 0.026, c_z0 - 0.004)]
        extrude_2d_xz(s_back_poly, -0.114, 0.132, f"Crown_SideBody_{tag}",
                      mats["oak_heart"], col, grp, grain="V", bevel=0.002)

        # Teal recessed spandrel inside side arch
        s_teal_poly = list(s_inner) + [(cx + s_span, c_z0), (cx - s_span, c_z0)]
        extrude_2d_xz(s_teal_poly, -0.132, -0.106, f"Crown_SideTeal_{tag}",
                      mats["teal_inlay"], col, grp, grain="H")

        # Slim antique brass inner trim around teal spandrel
        s_brass_in = offset_arch_chain(s_inner, -0.008, -0.009, cx, c_z0)
        extrude_open_arch_ribbon(s_inner, s_brass_in, -0.139, -0.124,
                                 f"Crown_SideBrassInner_{tag}", mats["brass"], col, grp, grain="H", bevel=0.001)

        # Carved oak archivolt framing side arch
        s_oak_out = offset_arch_chain(s_inner, 0.028, 0.032, cx, c_z0)
        extrude_open_arch_ribbon(s_oak_out, s_inner, -0.154, -0.106,
                                 f"Crown_SideArchivolt_{tag}", mats["oak_rubbed"], col, grp, grain="H", bevel=0.0025)

        # Slim antique brass outer crest on side arch
        s_bo_in = offset_arch_chain(s_inner, 0.024, 0.028, cx, c_z0)
        s_bo_out = offset_arch_chain(s_inner, 0.034, 0.038, cx, c_z0)
        extrude_open_arch_ribbon(s_bo_out, s_bo_in, -0.157, -0.134,
                                 f"Crown_SideBrassOuter_{tag}", mats["brass"], col, grp, grain="H", bevel=0.001)

    return grp


# ---------------------------------------------------------------------------
# Cartouche Plaque & Separately Replaceable Emblems
# ---------------------------------------------------------------------------
def cartouche_loop(half_w, half_h, notch_r, segs=6):
    """CCW 2D loop in XZ (centered at 0,0) for a concave-cornered Gothic brass plaque cartouche."""
    pts = []
    # 4 corners: TR (+,+), TL (-,+), BL (-,-), BR (+,-) with inward concave arcs
    corners = [
        (half_w, half_h, math.pi, 1.5 * math.pi),
        (-half_w, half_h, 1.5 * math.pi, 2.0 * math.pi),
        (-half_w, -half_h, 0.0, 0.5 * math.pi),
        (half_w, -half_h, 0.5 * math.pi, math.pi),
    ]
    for cx, cz, a0, a1 in corners:
        for i in range(segs + 1):
            t = i / segs
            # Trace CCW around cartouche (which means sweeping CW along the concave corner arc!)
            a = a1 - t * (a1 - a0)
            pts.append((cx + notch_r * math.cos(a), cz + notch_r * math.sin(a)))
    return pts


def build_rivet_mesh(name, radius, depth, mat):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=radius)
    bmesh.ops.scale(bm, vec=(1.0, depth / radius, 1.0), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_box_uv(bm, scale=4.0)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.materials.append(mat)
    return mesh


def add_polygon_slab_to_bm(bm, pts_xz, y_front, y_back):
    """Append a closed manifold extruded 2D XZ polygon to an existing bmesh."""
    area = 0.0
    n = len(pts_xz)
    for i in range(n):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[(i + 1) % n]
        area += x0 * z1 - x1 * z0
    if area < 0:
        pts_xz = list(reversed(pts_xz))
    fv = [bm.verts.new((x, y_front, z)) for (x, z) in pts_xz]
    bv = [bm.verts.new((x, y_back, z)) for (x, z) in pts_xz]
    bm.faces.new(fv)
    bm.faces.new(list(reversed(bv)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([fv[j], fv[i], bv[i], bv[j]])


def rot2d(pts, deg, ox=0.0, oz=0.0):
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    return [(ox + x * c - z * s, oz + x * s + z * c) for (x, z) in pts]


def sample_bezier_chain(segments, samples_per_seg=8):
    """Evaluate closed chain of cubic Bezier segments [(p0, c1, c2, p3), ...] -> smooth 2D polygon."""
    pts = []
    for p0, c1, c2, p3 in segments:
        for i in range(samples_per_seg):
            t = i / samples_per_seg
            mt = 1.0 - t
            x = (mt**3)*p0[0] + 3*(mt**2)*t*c1[0] + 3*mt*(t**2)*c2[0] + (t**3)*p3[0]
            z = (mt**3)*p0[1] + 3*(mt**2)*t*c1[1] + 3*mt*(t**2)*c2[1] + (t**3)*p3[1]
            pts.append((x, z))
    return pts


def build_sword_emblem(mats, col, parent):
    """Single dark sword angled 45 deg: round pommel lower-left, pointed blade upper-right.
    Blade ~75% of total length, short crossguard close to grip. Exact silhouette for all 4 plaques.
    """
    bm = bmesh.new()
    # Scaled cleanly for 0.510 x 0.206 plaque (total length 0.148 m, blade 0.111 m = 75.0%)
    blade_and_hilt = [
        (0.0, 0.074),       # sharp pointed blade tip
        (-0.0078, 0.056),
        (-0.0068, -0.034),  # blade base left
        (-0.0225, -0.034),  # crossguard left upper
        (-0.0225, -0.0425), # crossguard left lower
        (-0.0044, -0.0425), # grip top left
        (-0.0040, -0.065),  # grip bottom left
        (0.0040, -0.065),   # grip bottom right
        (0.0044, -0.0425),  # grip top right
        (0.0225, -0.0425),  # crossguard right lower
        (0.0225, -0.034),   # crossguard right upper
        (0.0068, -0.034),   # blade base right
        (0.0078, 0.056),
    ]
    cx, cz = -0.106, 0.0
    yf, yb = -0.0028, 0.0005
    add_polygon_slab_to_bm(bm, rot2d(blade_and_hilt, -45.0, cx, cz), yf, yb)

    pommel_pts = []
    pr = 0.0078
    for i in range(18):
        a = 2.0 * math.pi * i / 18
        pommel_pts.append((pr * math.cos(a), -0.069 + pr * math.sin(a)))
    add_polygon_slab_to_bm(bm, rot2d(pommel_pts, -45.0, cx, cz), yf - 0.0002, yb)

    return finalize_bmesh(
        bm, "Plaque_Weapon_Sword", mats["pigment_sword"], col, parent,
        grain="H", uv_scale=4.0, bevel_width=0.0003, bevel_segs=1,
    )


def build_fire_emblem(mats, col, parent):
    """Smooth organic red-orange split flame with golden inner tongue (matching Weapon_Rack_Reference.png)."""
    cx = +0.102
    yf, yb = -0.0028, 0.0005
    # High-resolution smooth Bezier split flame matching the sweeping curves in Weapon_Rack_Reference.png
    outer_segs = [
        # Bottom center -> sweeping left lobe -> upper-left split lick
        ((-0.006, -0.068), (-0.040, -0.056), (-0.058, -0.020), (-0.046, 0.014)),
        ((-0.046, 0.014), (-0.040, 0.030), (-0.030, 0.040), (-0.026, 0.046)),
        # Split cleft between left lick and tall central tongue
        ((-0.026, 0.046), (-0.030, 0.026), (-0.024, 0.016), (-0.018, 0.018)),
        # Tall main curving flame tongue sweeping up & right
        ((-0.018, 0.018), (-0.016, 0.042), (-0.002, 0.062), (0.010, 0.072)),
        ((0.010, 0.072), (0.016, 0.048), (0.032, 0.032), (0.026, 0.012)),
        # Right split flame tongue
        ((0.026, 0.012), (0.034, 0.022), (0.040, 0.032), (0.042, 0.040)),
        ((0.042, 0.040), (0.056, 0.016), (0.058, -0.026), (0.032, -0.054)),
        ((0.032, -0.054), (0.018, -0.066), (0.006, -0.068), (-0.006, -0.068)),
    ]
    bm_out = bmesh.new()
    pts_out = [(cx + x, z) for (x, z) in sample_bezier_chain(outer_segs, samples_per_seg=8)]
    add_polygon_slab_to_bm(bm_out, pts_out, yf, yb)
    outer_obj = finalize_bmesh(
        bm_out, "Plaque_Element_Fire", mats["pigment_fire"], col, parent,
        grain="H", uv_scale=4.0, bevel_width=0.0003, bevel_segs=1,
    )

    inner_segs = [
        ((0.000, -0.064), (-0.022, -0.050), (-0.028, -0.022), (-0.014, 0.002)),
        ((-0.014, 0.002), (-0.006, 0.014), (0.006, 0.026), (0.012, 0.032)),
        ((0.012, 0.032), (0.014, 0.010), (0.028, -0.008), (0.026, -0.030)),
        ((0.026, -0.030), (0.024, -0.048), (0.012, -0.060), (0.000, -0.064)),
    ]
    bm_in = bmesh.new()
    pts_in = [(cx + x, z) for (x, z) in sample_bezier_chain(inner_segs, samples_per_seg=7)]
    add_polygon_slab_to_bm(bm_in, pts_in, yf - 0.0008, yf + 0.0004)
    finalize_bmesh(
        bm_in, "Plaque_Element_Fire_Inner", mats["pigment_fire_inner"], col, outer_obj,
        grain="H", uv_scale=4.0, bevel_width=0.0002, bevel_segs=1,
    )
    return outer_obj


def build_frost_emblem(mats, col, parent):
    """Crisp single-outline blue six-armed snowflake with twin V-chevrons per arm (zero self-overlap!)."""
    cx = +0.102
    yf, yb = -0.0028, 0.0005

    # Build one half-arm profile in the +Z sector (angle 0..30 deg from +Z axis), mirror it across +Z,
    # then repeat 6 times around the origin for a single watertight non-overlapping 2D snowflake polygon!
    # Right side of one arm (+X, +Z), walking from valley at 30 deg -> outer tip at 0 deg:
    # Valley radius at 30 deg: r_v = 0.0155 -> (r_v*sin(30), r_v*cos(30)) = (0.00775, 0.01342)
    half_arm = [
        (0.0078, 0.0135),   # inner 30-deg valley between adjacent arms
        (0.0048, 0.0245),   # arm shaft right side below inner chevron
        (0.0195, 0.0350),   # inner barb outer lower edge
        (0.0225, 0.0415),   # inner barb tip
        (0.0165, 0.0420),   # inner barb upper edge
        (0.0048, 0.0335),   # arm shaft right side between chevrons
        (0.0048, 0.0445),   # arm shaft right side below outer chevron
        (0.0155, 0.0525),   # outer barb outer lower edge
        (0.0178, 0.0580),   # outer barb tip
        (0.0124, 0.0585),   # outer barb upper edge
        (0.0046, 0.0525),   # arm shaft right side above outer chevron
        (0.0046, 0.0620),   # near tip shoulder
        (0.0000, 0.0700),   # arm sharp point!
    ]
    # Trace one full 60-deg sector CCW: left side of arm (from left valley at -30 deg up to tip) -> right side down to right valley
    sector = []
    # Right side reversed goes tip -> right valley; left side (mirrored X) goes left valley -> tip (skipping duplicate valley/tip)
    left_side = [(-x, z) for (x, z) in half_arm[:-1]]   # valley(-30) .. shoulder
    right_side = list(reversed(half_arm[1:]))            # tip .. shaft (skip right valley since next sector starts there)
    sector = left_side + right_side

    pts = []
    for k in range(6):
        pts.extend(rot2d(sector, -k * 60.0, cx, 0.0))

    bm = bmesh.new()
    add_polygon_slab_to_bm(bm, pts, yf, yb)
    return finalize_bmesh(
        bm, "Plaque_Element_Frost", mats["pigment_frost"], col, parent,
        grain="H", uv_scale=4.0, bevel_width=0.00025, bevel_segs=1,
    )


def build_nature_emblem(mats, col, parent):
    """Smooth green leaf leaning right with visible pale-green midrib and non-overlapping lateral veins."""
    cx = +0.102
    yf, yb = -0.0028, 0.0005
    bm_leaf = bmesh.new()

    leaf_segs = [
        ((0.000, 0.070), (-0.026, 0.048), (-0.046, 0.012), (-0.038, -0.024)),
        ((-0.038, -0.024), (-0.032, -0.046), (-0.014, -0.054), (-0.004, -0.054)),
        ((-0.004, -0.054), (-0.004, -0.062), (-0.004, -0.068), (-0.0035, -0.072)),
        ((-0.0035, -0.072), (-0.001, -0.072), (0.001, -0.072), (0.0035, -0.072)),
        ((0.0035, -0.072), (0.004, -0.068), (0.004, -0.062), (0.004, -0.054)),
        ((0.004, -0.054), (0.016, -0.054), (0.034, -0.044), (0.040, -0.022)),
        ((0.040, -0.022), (0.046, 0.012), (0.026, 0.048), (0.000, 0.070)),
    ]
    pts_leaf = sample_bezier_chain(leaf_segs, samples_per_seg=7)
    add_polygon_slab_to_bm(bm_leaf, rot2d(pts_leaf, -22.0, cx, 0.0), yf, yb)
    leaf_obj = finalize_bmesh(
        bm_leaf, "Plaque_Element_Nature", mats["pigment_nature"], col, parent,
        grain="H", uv_scale=4.0, bevel_width=0.0003, bevel_segs=1,
    )

    bm_v = bmesh.new()
    midrib = [
        (-0.0018, 0.054),
        (-0.0032, -0.054),
        (0.0032, -0.054),
        (0.0018, 0.054),
    ]
    add_polygon_slab_to_bm(bm_v, rot2d(midrib, -22.0, cx, 0.0), yf - 0.0009, yf + 0.0004)
    # Start each lateral vein cleanly at the outer edge of the midrib (zero overlap!)
    for z0, vlen in ((-0.028, 0.024), (-0.002, 0.028), (0.022, 0.018)):
        for side in (-1.0, 1.0):
            x_start = side * 0.0032
            dx = side * vlen * 0.78
            dz = vlen * 0.62
            vein = [
                (x_start, z0 - 0.0018),
                (x_start + dx, z0 + dz - 0.0011),
                (x_start + dx, z0 + dz + 0.0011),
                (x_start, z0 + 0.0018),
            ]
            add_polygon_slab_to_bm(bm_v, rot2d(vein, -22.0, cx, 0.0), yf - 0.0009, yf + 0.0004)

    finalize_bmesh(
        bm_v, "Plaque_Element_Nature_Midrib", mats["pigment_nature_vein"], col, leaf_obj,
        grain="H", uv_scale=4.0, bevel_width=0.0002, bevel_segs=1,
    )
    return leaf_obj


def build_arcane_emblem(mats, col, parent):
    """Violet four-point concave star with crisp ivory inner star cutout."""
    cx = +0.102
    yf, yb = -0.0028, 0.0005

    def four_point_star(rx, rz, waist, segs=8):
        pts = []
        corners = [
            ((0.0, rz), (rx, 0.0), (waist, waist)),
            ((rx, 0.0), (0.0, -rz), (waist, -waist)),
            ((0.0, -rz), (-rx, 0.0), (-waist, -waist)),
            ((-rx, 0.0), (0.0, rz), (-waist, waist)),
        ]
        for p0, p1, pc in corners:
            for i in range(segs):
                t = i / segs
                mt = 1.0 - t
                x = mt * mt * p0[0] + 2 * mt * t * pc[0] + t * t * p1[0]
                z = mt * mt * p0[1] + 2 * mt * t * pc[1] + t * t * p1[1]
                pts.append((cx + x, z))
        return pts

    bm_out = bmesh.new()
    add_polygon_slab_to_bm(bm_out, four_point_star(0.064, 0.072, 0.011, segs=8), yf, yb)
    star_obj = finalize_bmesh(
        bm_out, "Plaque_Element_Arcane", mats["pigment_arcane"], col, parent,
        grain="H", uv_scale=4.0, bevel_width=0.0003, bevel_segs=1,
    )

    bm_in = bmesh.new()
    add_polygon_slab_to_bm(bm_in, four_point_star(0.028, 0.032, 0.0045, segs=6), yf - 0.0009, yf + 0.0004)
    finalize_bmesh(
        bm_in, "Plaque_Element_Arcane_Center", mats["pigment_arcane_inner"], col, star_obj,
        grain="H", uv_scale=4.0, bevel_width=0.0002, bevel_segs=1,
    )
    return star_obj


def build_plaque(mats, col, variants_col, root):
    grp = make_empty("Plaque", col, root, loc=(0.0, PLAQUE_Y_FACE, PLAQUE_CZ))

    hw = PLAQUE_W * 0.5   # 0.300
    hh = PLAQUE_H * 0.5   # 0.1175
    notch_out = 0.028
    rim = 0.020

    # Shared antique brass cartouche frame
    outer_loop = cartouche_loop(hw, hh, notch_out, segs=6)
    inner_loop = cartouche_loop(hw - rim, hh - rim, notch_out + 0.006, segs=6)
    extrude_ribbon_xz(outer_loop, inner_loop, -0.014, 0.032,
                      "Plaque_Frame", mats["brass"], col, grp, grain="H", bevel=0.003, segs=2)

    # Inner brass step bead
    bead_in = cartouche_loop(hw - rim - 0.005, hh - rim - 0.005, notch_out + 0.008, segs=6)
    extrude_ribbon_xz(inner_loop, bead_in, -0.007, 0.010,
                      "Plaque_FrameInnerBead", mats["brass"], col, grp, grain="H", bevel=0.0012, segs=1)

    # Four small domed brass corner rivets (shared mesh)
    rivet_mesh = build_rivet_mesh("Plaque_Rivet_Mesh", 0.0065, 0.0055, mats["brass"])
    rx, rz = hw - 0.024, hh - 0.024
    for tag, sx, sz in (("TL", -1, 1), ("TR", 1, 1), ("BL", -1, -1), ("BR", 1, -1)):
        rv = bpy.data.objects.new(f"Plaque_Rivet_{tag}", rivet_mesh)
        rv.location = (sx * rx, -0.013, sz * rz)
        col.objects.link(rv)
        rv.parent = grp

    # Neutral warm ivory parchment backing plate (front face at local Y = 0.0 -> world -0.158)
    parch_loop = cartouche_loop(hw - rim + 0.004, hh - rim + 0.004, notch_out + 0.005, segs=6)
    extrude_2d_xz(
        parch_loop, 0.000, 0.028,
        "Plaque_Parchment", mats["parchment"], col, grp,
        planar_uv=(-(hw - rim), hw - rim, -(hh - rim), hh - rim),
    )

    # Separately replaceable weapon emblem (left side, reused across all 4 variants)
    build_sword_emblem(mats, col, grp)

    # Installed default school insert (Fire) inside active Plaque group
    build_fire_emblem(mats, col, grp)

    # Three swappable school inserts stored cleanly in Plaque_School_Inserts collection
    # Parented to Plaque at identical local transform so swapping is one visibility toggle!
    frost_obj = build_frost_emblem(mats, variants_col, grp)
    nature_obj = build_nature_emblem(mats, variants_col, grp)
    arcane_obj = build_arcane_emblem(mats, variants_col, grp)
    for obj in (frost_obj, nature_obj, arcane_obj):
        obj.hide_viewport = True
        obj.hide_render = True
        for ch in obj.children_recursive:
            ch.hide_viewport = True
            ch.hide_render = True

    return grp


# ---------------------------------------------------------------------------
# Reusable Brass Cradle Fitting (1 shared mesh instanced 6 times)
# ---------------------------------------------------------------------------
def build_cradle_mesh(mat):
    """Build ONE reusable antique brass cradle mesh with local origin (0,0,0) at the
    weapon resting saddle centre:
      - Backplate rear flush at Y_local = +0.056 (world Y = -0.111 + 0.056 = -0.055 teal face)
      - Backplate front at Y_local = +0.044 (12 mm proud)
      - Flat bearing saddle at Z_local = 0.000, Y_local = +0.044 .. -0.044 (88 mm clear throat!)
      - Short rounded front lip rising to Z_local = +0.022, Y_local = -0.044 .. -0.060
    """
    bm = bmesh.new()

    # 1. Pill-shaped wall escutcheon backplate (W = 0.042, H = 0.112, Z = -0.024 .. +0.088)
    # Build in its own bmesh and bevel cleanly so flat plate face stays crisp (no pillowy shading)
    bm_bp = bmesh.new()
    bp_hw = 0.021
    bp_z0, bp_z1 = -0.003, 0.067
    bp_pts = []
    for i in range(11):
        a = math.pi * (i / 10.0)
        bp_pts.append((bp_hw * math.cos(a), bp_z1 + bp_hw * math.sin(a)))
    for i in range(11):
        a = math.pi + math.pi * (i / 10.0)
        bp_pts.append((bp_hw * math.cos(a), bp_z0 + bp_hw * math.sin(a)))
    add_polygon_slab_to_bm(bm_bp, bp_pts, 0.044, 0.056)
    bmesh.ops.recalc_face_normals(bm_bp, faces=bm_bp.faces)
    bmesh.ops.bevel(
        bm_bp,
        geom=list(bm_bp.edges),
        offset=0.0022,
        segments=2,
        profile=0.5,
        affect="EDGES",
        clamp_overlap=True,
    )
    tmp_bp = bpy.data.meshes.new("_tmp_bp")
    bm_bp.to_mesh(tmp_bp)
    bm_bp.free()
    bm.from_mesh(tmp_bp)
    bpy.data.meshes.remove(tmp_bp)

    # 2. Two domed securing rivets on backplate (top Z=+0.070, bottom Z=-0.011)
    for rz in (0.070, -0.011):
        ret = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=7, radius=0.0058)
        bmesh.ops.scale(bm, vec=(1.0, 0.65, 1.0), verts=ret["verts"])
        bmesh.ops.translate(bm, vec=(0.0, 0.0435, rz), verts=ret["verts"])

    # 3. Projecting rounded J-cradle hook (profile in YZ extruded across X in [-0.013, +0.013])
    # Exact flat saddle top along Z = 0.000 from Y = +0.044 to -0.042, then upturned rounded front lip!
    yz_profile = [
        (0.046, 0.014),    # upper heel socket into backplate
        (0.042, 0.004),
        (0.036, 0.000),    # saddle rear start (Z = 0.000 exact)
        (-0.040, 0.000),   # saddle front end (88 mm clear from backplate face +0.044 to inner lip -0.044)
        (-0.044, 0.005),   # inner lip curve
        (-0.045, 0.017),   # inner lip vertical
        (-0.049, 0.023),   # rounded lip crest top
        (-0.055, 0.022),   # lip nose outer-top
        (-0.060, 0.014),   # lip front tip (world Y = -0.171)
        (-0.059, -0.004),  # lower front curve
        (-0.050, -0.014),  # underside curve
        (0.038, -0.016),   # underside beam
        (0.046, -0.022),   # lower heel corbel into backplate
    ]
    hw_h = 0.013
    n = len(yz_profile)
    bm_hook = bmesh.new()
    lv = [bm_hook.verts.new((-hw_h, y, z)) for (y, z) in yz_profile]
    rv = [bm_hook.verts.new((+hw_h, y, z)) for (y, z) in yz_profile]
    bm_hook.faces.new(list(reversed(lv)))
    bm_hook.faces.new(rv)
    for i in range(n):
        j = (i + 1) % n
        bm_hook.faces.new([lv[i], lv[j], rv[j], rv[i]])
    bmesh.ops.recalc_face_normals(bm_hook, faces=bm_hook.faces)
    bmesh.ops.bevel(
        bm_hook,
        geom=list(bm_hook.edges),
        offset=0.0036,
        segments=3,
        profile=0.5,
        affect="EDGES",
        clamp_overlap=True,
    )
    tmp = bpy.data.meshes.new("_tmp_hook")
    bm_hook.to_mesh(tmp)
    bm_hook.free()
    bm.from_mesh(tmp)
    bpy.data.meshes.remove(tmp)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_box_uv(bm, scale=4.0, grain="V")
    mesh = bpy.data.meshes.new("BrassCradle_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    # Flat-shade planar backplate/saddle faces and smooth-shade bevels & rivets
    for poly in mesh.polygons:
        poly.use_smooth = poly.area < 0.00055
    mesh.materials.append(mat)
    return mesh


def build_mounts(mats, col, root):
    grp = make_empty("Mounts", col, root)
    cradle_mesh = build_cradle_mesh(mats["brass"])

    for idx, tz in enumerate(TIER_ZS, start=1):
        for side, sx in (("L", -MOUNT_X_PLAYABLE), ("R", +MOUNT_X_PLAYABLE)):
            obj = bpy.data.objects.new(f"Mount_T{idx}_{side}", cradle_mesh)
            obj.location = (sx, MOUNT_SADDLE_Y, tz)
            col.objects.link(obj)
            obj.parent = grp
    return grp


# ---------------------------------------------------------------------------
# Reproducible Review Setup (strictly outside exportable WeaponRack hierarchy)
# ---------------------------------------------------------------------------
def point_camera_at(cam_obj, target):
    direction = Vector(target) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def build_review_setup(scene, review_col):
    # Clean warm-neutral studio world
    world = bpy.data.worlds.new("ReviewWorld")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.095, 0.092, 0.088, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    # Studio backdrop: circular seamless studio bowl so front, 3/4, AND side elevations all have clean uniform backdrop!
    bm = bmesh.new()
    segs = 48
    # Concentric floor + rising smooth cyclorama bowl radius 12.5 m (fits all cameras cleanly inside)
    rings_rz = [
        (0.0, 0.0),
        (6.0, 0.0),
        (9.2, 0.0),
        (10.5, 0.35),
        (11.6, 1.40),
        (12.3, 3.20),
        (12.6, 9.00),
    ]
    center_v = bm.verts.new((0.0, 0.0, 0.0))
    rings = []
    for r, z in rings_rz[1:]:
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new([center_v, rings[0][i], rings[0][j]])
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new([r0[i], r1[i], r1[j], r0[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Review_StudioBackdrop_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    m_bg = bpy.data.materials.new("Review | studio backdrop")
    m_bg.use_nodes = True
    b = next(n for n in m_bg.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.44, 0.385, 0.365, 1.0)
    b.inputs["Roughness"].default_value = 0.94
    mesh.materials.append(m_bg)
    bg_obj = bpy.data.objects.new("Review_StudioBackdrop", mesh)
    review_col.objects.link(bg_obj)

    # Balanced 3-point warm archive studio lights
    def add_area(name, loc, target, energy, sx, sy, color, cast_shadow=True):
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.energy = energy
        ldata.shape = "RECTANGLE"
        ldata.size = sx
        ldata.size_y = sy
        ldata.color = color
        ldata.use_shadow = cast_shadow
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = loc
        point_camera_at(lobj, target)
        review_col.objects.link(lobj)
        return lobj

    add_area("Review_KeyLight", (-2.6, -3.5, 3.1), (0.0, 0.0, 1.05), 350.0, 2.6, 2.2, (1.0, 0.94, 0.86), True)
    add_area("Review_FillLight", (2.8, -3.0, 2.2), (0.0, 0.0, 1.00), 165.0, 3.0, 2.4, (0.90, 0.94, 1.0), True)
    add_area("Review_RimLight", (0.0, 1.2, 3.4), (0.0, 0.0, 1.25), 110.0, 3.6, 1.2, (1.0, 0.93, 0.84), False)

    # Reproducible cameras
    def add_cam(name, loc, target, lens=None, vfov_deg=None, ortho_scale=None):
        cdata = bpy.data.cameras.new(name)
        cdata.clip_start = 0.05
        cdata.clip_end = 100.0
        if ortho_scale is not None:
            cdata.type = "ORTHO"
            cdata.ortho_scale = ortho_scale
        elif vfov_deg is not None:
            cdata.sensor_fit = "VERTICAL"
            cdata.sensor_height = 24.0
            cdata.angle = math.radians(vfov_deg)
        else:
            cdata.lens = lens or 50.0
        cobj = bpy.data.objects.new(name, cdata)
        cobj.location = loc
        point_camera_at(cobj, target)
        review_col.objects.link(cobj)
        return cobj

    c_front = add_cam("Cam_EmptyFront", (0.0, -5.65, 1.02), (0.0, 0.0, 1.00), lens=50.0)
    add_cam("Cam_EmptySide", (5.55, -0.15, 1.02), (0.0, 0.0, 1.00), lens=50.0)
    add_cam("Cam_ThreeQuarter", (2.65, -4.35, 1.32), (0.0, -0.05, 1.00), lens=48.0)
    add_cam("Cam_CrownCloseup", (0.0, -1.45, 1.78), (0.0, -0.15, 1.76), lens=58.0)
    add_cam("Cam_CradleCloseup", (-0.52, -0.78, 0.96), (-0.18, -0.09, 0.87), lens=68.0)
    # Player cameras: exact 1.5 m & 3.0 m from front envelope (Y = -0.225), eye Z = 1.70 m, 75 deg vFOV!
    add_cam("Cam_Player_1p5m", (0.0, -HALF_D - 1.500, 1.700), (0.0, -0.10, 1.08), vfov_deg=75.0)
    add_cam("Cam_Player_3p0m", (0.0, -HALF_D - 3.000, 1.700), (0.0, -0.10, 1.08), vfov_deg=75.0)

    scene.camera = c_front
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080


def main():
    scene = reset_scene()
    tex_paths = generate_textures()
    mats = build_materials(tex_paths)

    # Top-level collections:
    # 1. WeaponRack_Asset (exportable empty furniture hierarchy)
    # 2. Plaque_School_Inserts (swappable Frost/Nature/Arcane inserts, hidden by default)
    # 3. Review_Setup (cameras, lights, backdrop — strictly outside exportable hierarchy)
    asset_col = bpy.data.collections.new("WeaponRack_Asset")
    variants_col = bpy.data.collections.new("Plaque_School_Inserts")
    review_col = bpy.data.collections.new("Review_Setup")
    scene.collection.children.link(asset_col)
    scene.collection.children.link(variants_col)
    scene.collection.children.link(review_col)

    root = make_empty("WeaponRack", asset_col, None, loc=(0.0, 0.0, 0.0))
    root["asset_stage"] = "Art Stage 1"
    root["intended_weapon_type"] = "Sword"
    root["intended_element_default"] = "Fire"
    root["playable_hook_x_m"] = MOUNT_X_PLAYABLE
    root["saddle_y_m"] = MOUNT_SADDLE_Y
    root["tier_z_m"] = list(TIER_ZS)
    root["clear_post_opening_m"] = round(2.0 * POST_INNER_X, 4)

    build_plinth(mats, asset_col, root)
    build_posts(mats, asset_col, root)
    build_backing(mats, asset_col, root)
    build_crown(mats, asset_col, root)
    build_plaque(mats, asset_col, variants_col, root)
    build_mounts(mats, asset_col, root)

    build_review_setup(scene, review_col)

    # Pack all external file images & save
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"BUILD_OK: saved {BLEND_PATH}")


if __name__ == "__main__":
    main()
