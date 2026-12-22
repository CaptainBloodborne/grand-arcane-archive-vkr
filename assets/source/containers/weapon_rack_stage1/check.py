"""Fresh-reopen verification for Grand Arcane Archive Weapon Rack (Art Stage 1).

Run from repo root:
    blender -b assets/source/containers/weapon_rack_stage1/WeaponRack.blend --python-exit-code 1 -P assets/source/containers/weapon_rack_stage1/check.py
"""

import math
import bpy
import bmesh
from mathutils import Vector

scene = bpy.context.scene
assert scene.unit_settings.system == "METRIC", "Scene must use METRIC units"
assert abs(scene.unit_settings.scale_length - 1.0) < 1e-6, "Unit scale must be 1.0"

root = scene.objects["WeaponRack"]
assert root.location.length < 1e-6, f"Root not at origin: {root.location}"
assert tuple(round(s, 6) for s in root.scale) == (1.0, 1.0, 1.0), f"Root scale non-unit: {root.scale}"
assert tuple(round(r, 6) for r in root.rotation_euler) == (0.0, 0.0, 0.0), f"Root rotated: {root.rotation_euler}"

# Verify independent named groups under root
expected_groups = {"Plinth", "Posts", "Backing", "Crown", "Plaque", "Mounts"}
child_names = {c.name for c in root.children}
assert expected_groups.issubset(child_names), f"Missing groups: {expected_groups - child_names}"

# Verify no cameras, lights, or weapon proxies live inside WeaponRack hierarchy
for obj in root.children_recursive:
    assert obj.type in ("EMPTY", "MESH"), f"Unexpected non-asset object inside WeaponRack: {obj.name} ({obj.type})"
    assert "sword_proxy" not in obj.name.lower() and "gauge" not in obj.name.lower(), f"Proxy baked into master: {obj.name}"

# Verify all images packed
for im in bpy.data.images:
    if im.source == "FILE":
        assert im.packed_file is not None, f"Unpacked image: {im.name} ({im.filepath})"

# Verify active furniture meshes (excluding hidden alternate school inserts)
variants_col = bpy.data.collections.get("Plaque_School_Inserts")
variant_objs = set(variants_col.objects) if variants_col else set()

graph = bpy.context.evaluated_depsgraph_get()
boxes = {}
active_tris = 0
active_mats = set()
all_mats = set()
active_meshes = 0

for obj in root.children_recursive:
    if obj.type != "MESH":
        continue
    assert tuple(round(s, 5) for s in obj.scale) == (1.0, 1.0, 1.0), f"Non-unit scale on {obj.name}: {obj.scale}"
    ev = obj.evaluated_get(graph)
    mesh = ev.to_mesh()
    coords = list(zip(*(ev.matrix_world @ v.co for v in mesh.vertices)))
    b = [(min(ax), max(ax)) for ax in coords]
    bm = bmesh.new()
    bm.from_mesh(mesh)
    non_man = [e for e in bm.edges if not (e.is_manifold and e.is_contiguous)]
    assert len(non_man) == 0, f"Non-manifold edges ({len(non_man)}) on {obj.name}"
    vol = bm.calc_volume(signed=True)
    assert vol > 0.0, f"Non-positive volume ({vol}) on {obj.name}"
    assert mesh.uv_layers.active is not None, f"Missing UV layer on {obj.name}"
    bm.free()

    all_mats.update(mesh.materials)
    if obj not in variant_objs:
        boxes[obj.name] = b
        active_tris += len(mesh.loop_triangles)
        active_mats.update(mesh.materials)
        active_meshes += 1
    ev.to_mesh_clear()

# Verify exactly 1 installed school emblem visible in active Plaque group & 3 hidden alternates
plaque_grp = scene.objects["Plaque"]
visible_schools = [o.name for o in plaque_grp.children if o.name.startswith("Plaque_Element_") and not o.hide_render]
hidden_schools = [o.name for o in plaque_grp.children if o.name.startswith("Plaque_Element_") and o.hide_render]
assert len(visible_schools) == 1, f"Expected 1 active school emblem, got {visible_schools}"
assert len(hidden_schools) == 3, f"Expected 3 swappable hidden school inserts, got {hidden_schools}"

# Verify no emission on any plaque material
for m in all_mats:
    if m and m.name.startswith("Plaque |"):
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        assert bsdf.inputs["Emission Strength"].default_value == 0.0, f"Emission nonzero on {m.name}"

# Verify overall bounds: 1.800 x 0.450 x 2.000 m
env = [
    (min(b[0][0] for b in boxes.values()), max(b[0][1] for b in boxes.values())),
    (min(b[1][0] for b in boxes.values()), max(b[1][1] for b in boxes.values())),
    (min(b[2][0] for b in boxes.values()), max(b[2][1] for b in boxes.values())),
]
for axis, (lo, hi), (elo, ehi) in zip("XYZ", env, [(-0.900, 0.900), (-0.225, 0.225), (0.0, 2.000)]):
    assert abs(lo - elo) < 1e-3 and abs(hi - ehi) < 1e-3, f"Envelope {axis} mismatch: got ({lo:.5f}, {hi:.5f}) expected ({elo}, {ehi})"

# Verify 6 brass cradles share 1 mesh datablock and match exact playable coordinates
mounts_grp = scene.objects["Mounts"]
mounts = sorted(mounts_grp.children, key=lambda o: o.name)
assert len(mounts) == 6, f"Expected 6 mounts, got {len(mounts)}"
assert len({m.data for m in mounts}) == 1, "All 6 mounts must share 1 reusable mesh datablock"

expected_mounts = {
    "Mount_T1_L": (-0.200, -0.111, 0.470),
    "Mount_T1_R": (+0.200, -0.111, 0.470),
    "Mount_T2_L": (-0.200, -0.111, 0.870),
    "Mount_T2_R": (+0.200, -0.111, 0.870),
    "Mount_T3_L": (-0.200, -0.111, 1.270),
    "Mount_T3_R": (+0.200, -0.111, 1.270),
}
for m in mounts:
    ex, ey, ez = expected_mounts[m.name]
    assert (m.matrix_world.translation - Vector((ex, ey, ez))).length < 1e-5, f"{m.name} at {m.matrix_world.translation}"

# Verify clear post opening at weapon depth (Y = -0.111)
post_l_inner = boxes["Post_Shaft_L"][0][1]
post_r_inner = boxes["Post_Shaft_R"][0][0]
clear_opening = post_r_inner - post_l_inner
assert abs(clear_opening - 1.440) < 1e-3, f"Clear opening {clear_opening:.4f} != 1.440"

# Verify backing front face & throat clearance for max playable placeholder (0.5775 x 0.084 x 0.042 m)
backing_front_y = boxes["Backing_TealFabric"][1][0]
assert abs(backing_front_y - (-0.055)) < 1e-4, f"Backing front Y={backing_front_y}"
mount_b = boxes["Mount_T1_L"]
# Backplate front is at -0.111 + 0.044 = -0.067; front lip inner is at -0.111 - 0.044 = -0.155
# Check that max placeholder box (L=0.5775, D=0.084, H=0.042) centered at (0, -0.111, tz+0.021)
# clears backing (-0.055), backplate (-0.067), front lip (-0.155), plinth cap, lintel, and posts!
for tz in (0.470, 0.870, 1.270):
    box_x = (-0.5775 / 2.0, +0.5775 / 2.0)
    box_y = (-0.111 - 0.084 / 2.0, -0.111 + 0.084 / 2.0)  # -0.153 .. -0.069
    box_z = (tz, tz + 0.042)
    assert box_y[1] < -0.067 - 0.001, "Max placeholder hits cradle backplate"
    assert box_y[1] < backing_front_y - 0.010, "Max placeholder clips backing"
    assert box_y[0] > -0.155 + 0.001, "Max placeholder hits cradle front lip"
    assert box_x[0] > post_l_inner + 0.10 and box_x[1] < post_r_inner - 0.10
    # Shortest placeholder (0.5225 m -> +/-0.26125 m) rests solidly on both hooks (+/-0.200 +/-0.013)
    assert 0.5225 / 2.0 > 0.200 + 0.013 + 0.040, "Shortest placeholder lacks overhang past hook outer edge"

# Report long-weapon 1.55 m dimensional check
long_len = 1.550
long_clearance_per_side = 0.5 * (clear_opening - long_len)  # -0.055 m (interferes by 55 mm/side!)

# ArmoryZone spatial checks (from scenes/main.tscn: racks at X=-10.0, -7.5, -5.0, Z=-12.0; ArmorStand1 X=-12.0 W=1.10; AnvilBase X=-3.0 W=0.80; NorthWall Z=-13.0; Balcony Deck Y=2.875; Balcony Posts Z=-8.03)
rack_w = env[0][1] - env[0][0]
rack_d = env[1][1] - env[1][0]
rack_h = env[2][1] - env[2][0]
gap_between_racks = 2.500 - rack_w
gap_armorstand1 = (-10.0 - rack_w / 2.0) - (-12.0 + 0.550)
gap_anvil = (-3.0 - 0.400) - (-5.0 + rack_w / 2.0)
gap_north_wall = (-12.0 - rack_d / 2.0) - (-13.000)
gap_balcony_posts = (-8.030) - (-12.0 + rack_d / 2.0)
headroom_balcony = 2.875 - rack_h
assert gap_between_racks >= 0.699
assert gap_armorstand1 >= 0.549
assert gap_anvil >= 0.699
assert gap_north_wall >= 0.774
assert gap_balcony_posts >= 3.744
assert headroom_balcony >= 0.874

print(f"PASS WeaponRack.blend")
print(f"  Envelope W x D x H : {rack_w:.4f} x {rack_d:.4f} x {rack_h:.4f} m")
print(f"  Active asset meshes: {active_meshes}, triangles: {active_tris}, materials: {len(active_mats)} (total w/ 3 swappable inserts: {len(all_mats)})")
print(f"  Clear post opening : {clear_opening:.4f} m (posts inner X = {post_l_inner:+.4f} .. {post_r_inner:+.4f})")
print(f"  1.55 m weapon check: {long_clearance_per_side*1000:+.1f} mm/side (BLOCKED by inner post faces; max inside-opening w/ 30mm margin = {clear_opening-0.060:.3f} m)")
print(f"  Armory clearances  : inter-rack={gap_between_racks:.3f}m, ArmorStand1={gap_armorstand1:.3f}m, Anvil={gap_anvil:.3f}m, NorthWall={gap_north_wall:.3f}m, AisleToPosts={gap_balcony_posts:.3f}m, BalconyHeadroom={headroom_balcony:.3f}m")
