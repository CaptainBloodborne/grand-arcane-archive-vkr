"""Reproducible Cycles review render & contact-sheet suite for Weapon Rack Art Stage 1.

Opens WeaponRack.blend read-only (never modifies the saved master) and writes all
required full-resolution renders, plaque strips, 3 m comparisons, scale comparison,
three-rack ArmoryZone layout check, and contact sheet to review/.

Run from repo root:
    blender -b assets/source/containers/weapon_rack_stage1/WeaponRack.blend --python-exit-code 1 -P assets/source/containers/weapon_rack_stage1/render_review.py
"""

import math
import os
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
OUT_DIR = os.path.join(HERE, "review")
EMBER_BLADE_BLEND = os.path.join(REPO, "assets", "source", "items", "ember_blade", "ember_blade_shape.blend")
APOTHECARY_BLEND = os.path.join(REPO, "assets", "source", "containers", "apothecary_190", "Apothecary_190.blend")
BOOKSHELF_BLEND = os.path.join(REPO, "assets", "source", "architecture", "functional_bookshelf_v2", "clean_backing", "Bookshelf.blend")

TIER_ZS = (0.470, 0.870, 1.270)
SADDLE_Y = -0.111


def point_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def set_vis(obj, visible):
    obj.hide_viewport = not visible
    obj.hide_render = not visible
    for ch in obj.children_recursive:
        ch.hide_viewport = not visible
        ch.hide_render = not visible


def set_active_school(school_name):
    """Ensure strictly ONE school emblem is visible on the installed plaque."""
    for name in ("Fire", "Frost", "Nature", "Arcane"):
        obj = bpy.data.objects.get(f"Plaque_Element_{name}")
        if obj:
            set_vis(obj, name == school_name)


def make_mat(name, rgba, metallic=0.0, rough=0.45, emission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Strength"].default_value = emission
    if emission > 0.0:
        b.inputs["Emission Color"].default_value = rgba
    return m


def make_box(name, loc, size, mat, col, parent=None, rot_z=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    o = bpy.data.objects.new(name, mesh)
    o.location = loc
    o.rotation_euler = (0.0, 0.0, rot_z)
    col.objects.link(o)
    if parent:
        o.parent = parent
    return o


def render_to(scene, cam_obj, filename, res=(1920, 1080), samples=48):
    scene.camera = cam_obj
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.cycles.samples = samples
    path = os.path.join(OUT_DIR, filename)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def load_ember_blade_prototype(temp_col):
    """Append the approved 0.55 m Ember Blade meshes from ember_blade_shape.blend into a reusable prototype root."""
    with bpy.data.libraries.load(EMBER_BLADE_BLEND, link=False) as (data_from, data_to):
        data_to.collections = ["Ember_Blade"]
    eb_col = data_to.collections[0]
    temp_col.children.link(eb_col)
    eb_root = bpy.data.objects["EB_Root"]
    return eb_root, eb_col


def instance_ember_blade(eb_root, col, name, saddle_z):
    """Place one horizontal 0.55 m Ember Blade pointing right (+X) resting on hooks at X=+/-0.200, Z=saddle_z.
    In EB_Root local coords: tip is +Z, front face is -Y.
    Rotating +90 deg around Y maps +Z -> +X (pointing right!) while keeping -Y front face forward (-Y)!
    Grip radius at X=-0.200 is 0.0119 m; blade half-width at X=+0.200 is ~0.016 m -> resting center Z = saddle_z + 0.015 m.
    """
    # Grip radius at X=-0.200 is 0.0119 m -> resting center Z = saddle_z + 0.0120 m sits flush in contact with saddle!
    holder = bpy.data.objects.new(name, None)
    holder.location = (0.0, SADDLE_Y, saddle_z + 0.0120)
    holder.rotation_euler = Euler((0.0, math.pi * 0.5, 0.0), "XYZ")
    col.objects.link(holder)
    for src in eb_root.children_recursive:
        if src.type == "MESH":
            dup = bpy.data.objects.new(f"{name}_{src.name}", src.data)
            dup.matrix_local = src.matrix_local.copy()
            col.objects.link(dup)
            dup.parent = holder
    return holder


def build_long_fire_sword_proxy(col, length=1.360):
    """Build ONE removable 1.36 m review-only Fire sword (pointing right +X, matching reference look, no glow).
    Origin at horizontal center (X=0), resting bottom along grip/blade at Z=0 -> rests cleanly on Z=saddle_z!
    """
    root = bpy.data.objects.new("LongFireSword_Proto", None)
    col.objects.link(root)

    m_steel = make_mat("Proxy | sword steel", (0.36, 0.38, 0.42, 1.0), metallic=0.86, rough=0.28)
    m_fuller = make_mat("Proxy | ember fuller", (0.68, 0.22, 0.04, 1.0), metallic=0.55, rough=0.34)
    m_gold = make_mat("Proxy | sword gold", (0.58, 0.36, 0.10, 1.0), metallic=0.80, rough=0.34)
    m_leather = make_mat("Proxy | grip leather", (0.20, 0.048, 0.030, 1.0), metallic=0.0, rough=0.70)

    hl = length * 0.5  # 0.680
    x_pom = -hl + 0.035          # -0.645
    x_guard = -hl + 0.360        # -0.320 (grip spans -0.610 .. -0.335 -> left hook at -0.450 sits cleanly mid-grip!)
    x_tip = +hl                  # +0.680 (blade spans -0.305 .. +0.680 -> right hook at +0.380 sits cleanly on blade!)

    # Resting centerline Z = +0.022 m so bottom of grip/blade rests cleanly on saddle Z = 0.000
    cz = 0.022

    # 1. Pommel sphere + cap
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.032)
    bmesh.ops.scale(bm, vec=(1.15, 0.65, 1.0), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(x_pom, 0.0, cz), verts=bm.verts)
    m = bpy.data.meshes.new("LFS_Pommel_Mesh")
    bm.to_mesh(m); bm.free(); m.polygons.foreach_set("use_smooth", [True]*len(m.polygons)); m.materials.append(m_gold)
    o = bpy.data.objects.new("LFS_Pommel", m); col.objects.link(o); o.parent = root

    # 2. Wrapped crimson-brown leather grip (cylinder along X, r = 0.022 -> bottom at cz - 0.022 = 0.000!)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.021, radius2=0.023, depth=0.285)
    bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi*0.5, 3, "Y"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(-hl + 0.205, 0.0, cz), verts=bm.verts)
    m = bpy.data.meshes.new("LFS_Grip_Mesh")
    bm.to_mesh(m); bm.free(); m.polygons.foreach_set("use_smooth", [True]*len(m.polygons)); m.materials.append(m_leather)
    o = bpy.data.objects.new("LFS_Grip", m); col.objects.link(o); o.parent = root

    # 3. Swept Gothic gold crossguard (total height 0.215 m -> cz +/- 0.107 m, fits cleanly with 400 mm tier pitch!)
    bm = bmesh.new()
    # Central guard block + curved quillons
    pts_g = [
        (x_guard - 0.020, cz + 0.026),
        (x_guard + 0.004, cz + 0.072),
        (x_guard + 0.026, cz + 0.106),
        (x_guard + 0.006, cz + 0.112),
        (x_guard - 0.022, cz + 0.072),
        (x_guard - 0.032, cz + 0.024),
        (x_guard - 0.032, cz - 0.024),
        (x_guard - 0.022, cz - 0.072),
        (x_guard + 0.006, cz - 0.112),
        (x_guard + 0.026, cz - 0.106),
        (x_guard + 0.004, cz - 0.072),
        (x_guard - 0.020, cz - 0.026),
    ]
    fv = [bm.verts.new((x, -0.015, z)) for (x, z) in pts_g]
    bv = [bm.verts.new((x, +0.015, z)) for (x, z) in pts_g]
    bm.faces.new(fv); bm.faces.new(list(reversed(bv)))
    for i in range(len(pts_g)):
        j = (i + 1) % len(pts_g)
        bm.faces.new([fv[j], fv[i], bv[i], bv[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=2, affect="EDGES", clamp_overlap=True)
    m = bpy.data.meshes.new("LFS_Guard_Mesh")
    bm.to_mesh(m); bm.free(); m.materials.append(m_gold)
    o = bpy.data.objects.new("LFS_Guard", m); col.objects.link(o); o.parent = root

    # 4. Diamond-section double-edged steel blade (half-height 0.032 -> tapers to 0.022 at X=+0.380 -> point at +0.680)
    bm = bmesh.new()
    # Cross sections along X: (x, half_z, half_y)
    secs = [
        (x_guard + 0.012, 0.031, 0.011),
        (x_guard + 0.250, 0.028, 0.010),
        (x_guard + 0.650, 0.024, 0.0085),
        (x_tip - 0.110, 0.021, 0.0070),
    ]
    rings = []
    for x, hz, hy in secs:
        rings.append([
            bm.verts.new((x, 0.0, cz + hz)),
            bm.verts.new((x, -hy, cz)),
            bm.verts.new((x, 0.0, cz - hz)),
            bm.verts.new((x, +hy, cz)),
        ])
    bm.faces.new(list(reversed(rings[0])))
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
    tip_v = bm.verts.new((x_tip, 0.0, cz))
    last = rings[-1]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([last[i], last[j], tip_v])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new("LFS_Blade_Mesh")
    bm.to_mesh(m); bm.free(); m.materials.append(m_steel)
    o = bpy.data.objects.new("LFS_Blade", m); col.objects.link(o); o.parent = root

    # 5. Warm amber-bronze fuller inlay bar along blade spine (non-emissive metallic accent)
    make_box("LFS_Fuller", (0.10, 0.0, cz), (0.64, 0.0185, 0.011), m_fuller, col, root)

    return root


def instance_hierarchy(proto_root, col, name, loc):
    holder = bpy.data.objects.new(name, None)
    holder.location = loc
    col.objects.link(holder)
    for src in proto_root.children_recursive:
        if src.type == "MESH":
            dup = bpy.data.objects.new(f"{name}_{src.name}", src.data)
            dup.matrix_local = src.matrix_local.copy()
            col.objects.link(dup)
            dup.parent = holder
    return holder


def load_comparison_furniture(col):
    """Append approved 1.90 m Apothecary and 2.80 m Meridian Bookshelf for 1:1 scale comparison."""
    loaded = []
    # Apothecary 1.90 m -> place on left at X = -1.92 m (0.395 m gap from Weapon Rack left edge -0.90)
    with bpy.data.libraries.load(APOTHECARY_BLEND, link=False) as (df, dt):
        dt.objects = list(df.objects)
    apo_objs = [o for o in dt.objects if o is not None]
    apo_root = None
    for o in apo_objs:
        if o.type in ("MESH", "EMPTY", "FONT"):
            col.objects.link(o)
            loaded.append(o)
            if o.name.startswith("Grand Arcane Apothecary"):
                apo_root = o
    if apo_root:
        apo_root.location = (-1.92, 0.0, 0.0)

    # Meridian Bookshelf 2.80 m -> place on right at X = +2.48 m (0.39 m gap from Weapon Rack right edge +0.90)
    # Note: Bookshelf origin is rear-centre on walking floor (Y from 0 to -0.44); shift Y=+0.22 so center aligns!
    with bpy.data.libraries.load(BOOKSHELF_BLEND, link=False) as (df, dt):
        dt.objects = list(df.objects)
    bk_holder = bpy.data.objects.new("Comparison_Bookshelf_Holder", None)
    bk_holder.location = (2.48, 0.22, 0.0)
    col.objects.link(bk_holder)
    loaded.append(bk_holder)
    for o in dt.objects:
        if o is None or o.type in ("CAMERA", "LIGHT"):
            continue
        col.objects.link(o)
        loaded.append(o)
        if o.parent is None:
            o.parent = bk_holder
    return loaded


def remove_objects(objs):
    for o in list(objs):
        if o and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)


def compose_strip(img_paths, labels, out_path, tile_size=(580, 320), pad=16, header_h=44):
    """Compose crisp labelled horizontal strip."""
    n = len(img_paths)
    w = pad + n * (tile_size[0] + pad)
    h = pad + tile_size[1] + header_h + pad
    canvas = Image.new("RGB", (w, h), (34, 31, 30))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", 22)
    except Exception:
        font = ImageFont.load_default()
    for i, (p, lbl) in enumerate(zip(img_paths, labels)):
        im = Image.open(p).convert("RGB").resize(tile_size, Image.Resampling.LANCZOS)
        x = pad + i * (tile_size[0] + pad)
        canvas.paste(im, (x, pad))
        draw.text((x + 8, pad + tile_size[1] + 10), lbl, fill=(238, 224, 198), font=font)
    canvas.save(out_path, quality=94)


def compose_contact_sheet(tiles, out_path, cols=3, tile_w=760, tile_h=428, pad=18, label_h=34):
    rows = math.ceil(len(tiles) / cols)
    w = pad + cols * (tile_w + pad)
    h = 62 + pad + rows * (tile_h + label_h + pad)
    canvas = Image.new("RGB", (w, h), (28, 26, 25))
    draw = ImageDraw.Draw(canvas)
    try:
        title_font = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", 26)
        lbl_font = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans.ttf", 19)
    except Exception:
        title_font = ImageFont.load_default()
        lbl_font = title_font

    draw.text((pad, 18), "Grand Arcane Archive · Weapon Rack · Art Stage 1 Review Sheet (1.80 x 0.45 x 2.00 m)",
              fill=(242, 226, 194), font=title_font)

    for idx, (path, caption) in enumerate(tiles):
        r, c = divmod(idx, cols)
        x = pad + c * (tile_w + pad)
        y = 62 + pad + r * (tile_h + label_h + pad)
        im = Image.open(path).convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        canvas.paste(im, (x, y))
        draw.text((x + 4, y + tile_h + 6), caption, fill=(224, 214, 198), font=lbl_font)

    canvas.save(out_path, quality=92)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = bpy.context.scene
    scene.render.image_settings.file_format = "PNG"

    temp_col = bpy.data.collections.new("_TempReview")
    scene.collection.children.link(temp_col)

    rack_root = scene.objects["WeaponRack"]
    mounts = [scene.objects[f"Mount_T{i}_{s}"] for i in (1, 2, 3) for s in ("L", "R")]

    # 1 & 2. Empty Front and Side elevations (Fire plaque installed, playable hook spacing X = +/-0.200 m)
    set_active_school("Fire")
    p_empty_front = render_to(scene, scene.objects["Cam_EmptyFront"], "01_empty_front.png", samples=56)
    p_empty_side = render_to(scene, scene.objects["Cam_EmptySide"], "02_empty_side.png", samples=56)

    # 6. Crown & installed Fire plaque close-up
    p_crown = render_to(scene, scene.objects["Cam_CrownCloseup"], "06_crown_plaque_closeup.png", samples=64)

    # 9 & 10. Four interchangeable sword plaque configurations: close-up strip + 3.0 m comparison!
    # Dedicated tight plaque camera showing full brass cartouche corners & 4 rivets
    c_plaque_data = bpy.data.cameras.new("Cam_PlaqueTight")
    c_plaque_data.lens = 78.0
    c_plaque = bpy.data.objects.new("Cam_PlaqueTight", c_plaque_data)
    c_plaque.location = (0.0, -1.42, 1.732)
    point_at(c_plaque, (0.0, -0.156, 1.732))
    temp_col.objects.link(c_plaque)

    plaque_close_paths = []
    plaque_3m_crop_paths = []
    schools = ["Fire", "Frost", "Nature", "Arcane"]
    for sc in schools:
        set_active_school(sc)
        cp = render_to(scene, c_plaque, f"_tmp_plaque_close_{sc.lower()}.png", res=(960, 540), samples=48)
        plaque_close_paths.append(cp)

        # Render full 1920x1080 at EXACT 3.0 m player view (1.70 m eye, 75 deg vFOV) and crop around crown/plaque
        p3 = render_to(scene, scene.objects["Cam_Player_3p0m"], f"_tmp_plaque_3m_{sc.lower()}.png", res=(1920, 1080), samples=40)
        im3 = Image.open(p3)
        # At 3 m, crown/plaque is near upper-center of the 1920x1080 frame (around y=230..450, x=760..1160)
        crop = im3.crop((760, 220, 1160, 460))
        cpath = os.path.join(OUT_DIR, f"_tmp_plaque_3m_crop_{sc.lower()}.png")
        crop.save(cpath)
        plaque_3m_crop_paths.append(cpath)

    set_active_school("Fire")
    p_plaque_strip = os.path.join(OUT_DIR, "09_plaque_strip_closeup.png")
    compose_strip(
        plaque_close_paths,
        ["Sword + Fire (Split Flame)", "Sword + Frost (6-Arm Snowflake)", "Sword + Nature (Midrib Leaf)", "Sword + Arcane (4-Point Star)"],
        p_plaque_strip,
        tile_size=(580, 326),
    )
    p_plaque_3m = os.path.join(OUT_DIR, "10_plaque_comparison_3m.png")
    compose_strip(
        plaque_3m_crop_paths,
        ["3.0 m · Fire (75 deg vFOV)", "3.0 m · Frost (75 deg vFOV)", "3.0 m · Nature (75 deg vFOV)", "3.0 m · Arcane (75 deg vFOV)"],
        p_plaque_3m,
        tile_size=(580, 348),
    )

    # Also compose a clean 2x2 thumbnail of the 4 plaques so contact.jpg preserves exact plaque aspect ratio!
    p_plaque_2x2 = os.path.join(OUT_DIR, "_tmp_plaque_2x2.png")
    c2 = Image.new("RGB", (760, 428), (34, 31, 30))
    for idx, p in enumerate(plaque_close_paths):
        r, c = divmod(idx, 2)
        im = Image.open(p).convert("RGB").resize((368, 204), Image.Resampling.LANCZOS)
        c2.paste(im, (8 + c * 376, 8 + r * 212))
    c2.save(p_plaque_2x2)

    # 3, 7, 11, 12. Current playable 0.55 m Fire stock (Ember Blade reused across all 3 tiers, hooks at +/-0.200 m)
    eb_root, eb_col = load_ember_blade_prototype(temp_col)
    set_vis(eb_root, False)
    playable_swords = [instance_ember_blade(eb_root, temp_col, f"Playable_EmberBlade_T{i}", tz)
                       for i, tz in enumerate(TIER_ZS, start=1)]

    p_playable_3q = render_to(scene, scene.objects["Cam_ThreeQuarter"], "03_stocked_playable_3q.png", samples=56)
    p_cradle = render_to(scene, scene.objects["Cam_CradleCloseup"], "07_cradle_closeup.png", samples=64)
    p_player_1p5 = render_to(scene, scene.objects["Cam_Player_1p5m"], "11_player_1p5m_playable.png", samples=56)
    p_player_3p0 = render_to(scene, scene.objects["Cam_Player_3p0m"], "12_player_3p0m_playable.png", samples=56)

    for sw in playable_swords:
        set_vis(sw, False)

    # 4. Separate review-only wide-hook copy (L=-0.450, R=+0.380 m) with 3 matching 1.36 m Fire swords!
    for m in mounts:
        m.location.x = -0.450 if m.location.x < 0 else +0.380
    long_proto = build_long_fire_sword_proxy(temp_col, length=1.360)
    set_vis(long_proto, False)
    long_swords = [instance_hierarchy(long_proto, temp_col, f"Review_LongFireSword_T{i}", (0.0, SADDLE_Y, tz))
                   for i, tz in enumerate(TIER_ZS, start=1)]
    p_long_3q = render_to(scene, scene.objects["Cam_ThreeQuarter"], "04_stocked_long_review_3q.png", samples=56)
    for sw in long_swords:
        set_vis(sw, False)

    # 5. Long-weapon 1.55 m dimensional gauge check (showing 55 mm/side post-face interference!)
    m_red = make_mat("Gauge | 1.55m conflict", (0.78, 0.12, 0.08, 1.0), rough=0.45)
    m_amber = make_mat("Gauge | spear 1.55m", (0.82, 0.52, 0.10, 1.0), rough=0.45)
    m_green = make_mat("Gauge | 1.38m safe max", (0.14, 0.56, 0.22, 1.0), rough=0.45)
    m_cyan = make_mat("Gauge | 0.5775m playable max", (0.12, 0.52, 0.72, 1.0), rough=0.45)

    gauge_objs = []
    # Tier 3 (1.27 m): 1.55 m sword gauge with 0.22 m crossguard & pommel (overhangs +/-0.720 posts by 55 mm/side!)
    gauge_objs.append(make_box("Gauge_155_Sword_Bar", (0.0, SADDLE_Y, TIER_ZS[2] + 0.022), (1.550, 0.032, 0.044), m_red, temp_col))
    gauge_objs.append(make_box("Gauge_155_Sword_Guard", (-0.420, SADDLE_Y, TIER_ZS[2] + 0.022), (0.035, 0.040, 0.220), m_red, temp_col))
    gauge_objs.append(make_box("Gauge_155_Sword_Pommel", (-0.755, SADDLE_Y, TIER_ZS[2] + 0.022), (0.040, 0.040, 0.056), m_red, temp_col))
    # Tier 2 (0.87 m): 1.55 m spear/staff gauge (38 mm diameter shaft, same 55 mm/side post collision!)
    gauge_objs.append(make_box("Gauge_155_Spear_Bar", (0.0, SADDLE_Y, TIER_ZS[1] + 0.019), (1.550, 0.038, 0.038), m_amber, temp_col))
    # Tier 1 (0.47 m): 1.38 m max safe inside-opening gauge (30 mm clearance per side) + 0.5775 x 0.084 x 0.042 max playable box!
    gauge_objs.append(make_box("Gauge_138_SafeMax", (0.0, SADDLE_Y, TIER_ZS[0] + 0.020), (1.380, 0.034, 0.040), m_green, temp_col))
    gauge_objs.append(make_box("Gauge_05775_PlayableMax", (0.0, SADDLE_Y, TIER_ZS[0] + 0.068), (0.5775, 0.084, 0.042), m_cyan, temp_col))

    p_gauge = render_to(scene, scene.objects["Cam_EmptyFront"], "05_long_gauge_155_check.png", samples=48)
    remove_objects(gauge_objs)

    # Restore hooks back to playable X = +/-0.200 m
    for m in mounts:
        m.location.x = math.copysign(0.200, m.location.x)

    # 8. Same-scale 1:1 comparison: Apothecary (1.90 m) + Weapon Rack (2.00 m) + Meridian Bookshelf (2.80 m)
    comp_objs = load_comparison_furniture(temp_col)
    c_comp_data = bpy.data.cameras.new("Cam_ScaleComparison")
    c_comp_data.lens = 42.0
    c_comp = bpy.data.objects.new("Cam_ScaleComparison", c_comp_data)
    c_comp.location = (0.55, -8.85, 1.48)
    point_at(c_comp, (0.55, 0.0, 1.38))
    temp_col.objects.link(c_comp)
    p_comp = render_to(scene, c_comp, "08_scale_comparison.png", samples=48)
    remove_objects(comp_objs)

    # 13. Three-rack ArmoryZone layout check at exact scenes/main.tscn coordinates!
    # Map Godot (gx, gy, gz) -> Blender (bx = gx, by = -gz, bz = gy) so NorthWall is at +Y and player faces +Y!
    # Wait: rack front faces -Y (Godot +Z), so Godot Z=-12.0 maps to Blender Y=+12.0! Let's shift world so Rack 2 is at (0, 0, 0):
    # Shift: dx = +7.5, dy = -12.0 -> Rack 1 at (-2.5, 0, 0), Rack 2 at (0, 0, 0), Rack 3 at (+2.5, 0, 0)!
    # NorthWall (Godot Z=-13.0) -> Blender Y = +1.00 (rear clearance 0.775 m behind racks!)
    # ArmorStand1 (Godot X=-12.0, Z=-12.0, W=1.10 D=0.60 H=1.50) -> Blender (-4.5, 0.0, 0.75)
    # AnvilBase (Godot X=-3.0, Z=-12.0, 0.80x0.70x0.80) -> Blender (+4.5, 0.0, 0.35)
    # ArmorStand2 (Godot X=-3.0, Z=-10.0) -> Blender (+4.5, -2.0, 0.75)
    # ArmoryCrate1 (Godot X=-13.0, Z=-9.0, 0.83x0.36x0.42) -> Blender (-5.5, -3.0, 0.18)
    # Balcony Deck (Godot Y=2.875..3.125, Z=-13.0..-7.5) -> Blender Z=2.875..3.125, Y=+1.0..-4.5
    # Balcony Support Posts (Godot X=-13.7, -9.5, -5.3, -1.1; Z=-7.85; 0.32x2.675x0.36) -> Blender X=-6.2, -2.0, +2.2, +6.4; Y=-4.15!
    set_vis(scene.objects["Review_StudioBackdrop"], False)
    armory_objs = []
    m_wall = make_mat("Armory | plaster wall", (0.52, 0.47, 0.40, 1.0), rough=0.88)
    m_floor = make_mat("Armory | stone floor", (0.28, 0.27, 0.26, 1.0), rough=0.82)
    m_timber = make_mat("Armory | gallery timber", (0.16, 0.095, 0.055, 1.0), rough=0.72)
    m_stand = make_mat("Armory | armor stand proxy", (0.32, 0.34, 0.38, 1.0), metallic=0.35, rough=0.55)
    m_anvil = make_mat("Armory | anvil stone proxy", (0.24, 0.24, 0.25, 1.0), rough=0.78)

    armory_objs.append(make_box("Armory_Floor", (0.0, -3.0, -0.05), (16.0, 12.0, 0.10), m_floor, temp_col))
    armory_objs.append(make_box("Armory_NorthWall", (0.0, 1.10, 2.50), (16.0, 0.20, 5.00), m_wall, temp_col))
    armory_objs.append(make_box("Armory_WestWall", (-6.60, -3.0, 2.50), (0.20, 12.0, 5.00), m_wall, temp_col))
    armory_objs.append(make_box("Armory_BalconyDeck", (0.0, -1.75, 3.00), (16.0, 5.50, 0.25), m_timber, temp_col))
    armory_objs.append(make_box("Armory_BalconyBeam", (0.0, -4.15, 2.775), (16.0, 0.38, 0.20), m_timber, temp_col))
    for px in (-6.20, -2.00, 2.20, 6.40):
        armory_objs.append(make_box(f"Armory_BalconyPost_{px:.1f}", (px, -4.15, 1.3375), (0.32, 0.36, 2.675), m_timber, temp_col))
    # Nearby obstacle proxies (exact scenes/main.tscn bounds!)
    armory_objs.append(make_box("Armory_ArmorStand1_Base", (-4.50, 0.0, 0.06), (1.10, 0.60, 0.12), m_timber, temp_col))
    armory_objs.append(make_box("Armory_ArmorStand1_Pole", (-4.50, 0.0, 0.76), (0.08, 0.08, 1.40), m_stand, temp_col))
    armory_objs.append(make_box("Armory_ArmorStand1_Bar", (-4.50, 0.0, 1.25), (0.60, 0.05, 0.05), m_stand, temp_col))
    armory_objs.append(make_box("Armory_AnvilBase", (4.50, 0.0, 0.35), (0.80, 0.80, 0.70), m_anvil, temp_col))
    armory_objs.append(make_box("Armory_ArmorStand2_Base", (4.50, -2.0, 0.06), (1.10, 0.60, 0.12), m_timber, temp_col))
    armory_objs.append(make_box("Armory_ArmorStand2_Pole", (4.50, -2.0, 0.76), (0.08, 0.08, 1.40), m_stand, temp_col))
    armory_objs.append(make_box("Armory_Crate1", (-5.50, -3.0, 0.18), (0.83, 0.42, 0.36), m_timber, temp_col, rot_z=math.radians(45)))

    # Duplicate two sibling Weapon Rack instances at X = -2.50 m (Frost) and X = +2.50 m (Nature) (exact 2.50 m spacing!)
    for tag, rx, school in (("Rack1", -2.50, "Frost"), ("Rack3", +2.50, "Nature")):
        set_active_school(school)
        holder = bpy.data.objects.new(f"Armory_{tag}", None)
        holder.location = (rx, 0.0, 0.0)
        temp_col.objects.link(holder)
        armory_objs.append(holder)
        for src in rack_root.children_recursive:
            if src.type == "MESH" and not src.hide_render:
                dup = bpy.data.objects.new(f"Armory_{tag}_{src.name}", src.data)
                dup.matrix_world = Matrix.Translation((rx, 0.0, 0.0)) @ src.matrix_world
                temp_col.objects.link(dup)
                armory_objs.append(dup)
    set_active_school("Fire")

    # Show playable 0.55 m swords on center rack in layout check too
    for sw in playable_swords:
        set_vis(sw, True)

    # Add warm Armory overhead alcove fill so under-balcony area is clearly legible
    ldata = bpy.data.lights.new("Armory_AlcoveFill", type="AREA")
    ldata.energy = 600.0
    ldata.size = 9.0
    ldata.size_y = 2.2
    ldata.color = (1.0, 0.92, 0.82)
    lobj = bpy.data.objects.new("Armory_AlcoveFill", ldata)
    lobj.location = (0.0, -2.4, 2.75)
    point_at(lobj, (0.0, 0.0, 1.0))
    temp_col.objects.link(lobj)
    armory_objs.append(lobj)

    c_arm_data = bpy.data.cameras.new("Cam_ArmoryLayout")
    c_arm_data.sensor_fit = "VERTICAL"
    c_arm_data.sensor_height = 24.0
    c_arm_data.angle = math.radians(75.0)
    c_arm = bpy.data.objects.new("Cam_ArmoryLayout", c_arm_data)
    # Player standing in armory aisle (in front of balcony posts, 3.3 m from racks, 1.70 m eye height!)
    c_arm.location = (-0.25, -3.65, 1.70)
    point_at(c_arm, (0.0, 0.0, 1.15))
    temp_col.objects.link(c_arm)
    armory_objs.append(c_arm)

    p_armory = render_to(scene, c_arm, "13_armory_three_rack_layout.png", samples=48)

    # Clean up temporary intermediate plaque images
    for p in plaque_close_paths + plaque_3m_crop_paths + [os.path.join(OUT_DIR, f"_tmp_plaque_3m_{s.lower()}.png") for s in schools]:
        if os.path.exists(p):
            os.remove(p)
    for p in ("_preview_front.png", "_preview_3q.png", "_preview_crown.png", "_preview_cradle.png"):
        fp = os.path.join(OUT_DIR, p)
        if os.path.exists(fp):
            os.remove(fp)

    # Compose master contact sheet
    contact_tiles = [
        (p_empty_front, "01 · Empty Front (1.80 x 0.45 x 2.00 m, playable hooks ±0.20 m)"),
        (p_empty_side, "02 · Empty Side Elevation (0.45 m depth, solid stepped plinth)"),
        (p_playable_3q, "03 · Stocked 3/4 · Playable 0.55 m Fire Swords (Ember Blade)"),
        (p_long_3q, "04 · Review-Only Wide Hooks (-0.45/+0.38 m) · 1.36 m Fire Swords"),
        (p_gauge, "05 · Fit Gauges: 1.55 m Blocked (-55 mm/side) vs 1.38 m Max / 0.58 m Playable"),
        (p_crown, "06 · Crown & Fire Sword Plaque Close-Up (No Glow)"),
        (p_cradle, "07 · Brass Cradle & Matte Petrol-Teal Textile Close-Up"),
        (p_comp, "08 · 1:1 Scale: Apothecary (1.90 m) · Weapon Rack (2.00 m) · Bookshelf (2.80 m)"),
        (p_plaque_2x2, "09 · Four Interchangeable Sword Plaque Inserts (Shared Frame)"),
        (p_player_1p5, "11 · Player View 1.5 m (Eye 1.70 m, 75 deg vFOV)"),
        (p_player_3p0, "12 · Player View 3.0 m (Eye 1.70 m, 75 deg vFOV)"),
        (p_armory, "13 · ArmoryZone 3-Rack Layout (2.50 m spacing, synced main.tscn)"),
    ]
    compose_contact_sheet(contact_tiles, os.path.join(OUT_DIR, "contact.jpg"), cols=3)
    if os.path.exists(p_plaque_2x2):
        os.remove(p_plaque_2x2)
    print("RENDER_SUITE_PASS:", OUT_DIR)


if __name__ == "__main__":
    main()
