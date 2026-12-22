# Weapon Rack · Art Stage 2 — isolated Godot integration review

**Review status:** **APPROVED** by owner (2026-12-19) for isolated Godot Stage 2 integration review and merge into `main`. Production `scenes/main.tscn`, shared rules, item definitions, stock counts, hall lighting, and project settings remain unchanged; production promotion remains a separate authorized step.

[Contact sheet](contact.jpg) · [Editor 3-rack](01_editor_hall.png) · [Runtime playable](02_runtime_three_racks_playable.png) · [Runtime art demo](03_runtime_three_racks_art_demo.png) · [Empty front](04_empty_front_playable.png) · [Playable stocked + HUD](05_stocked_playable_live.png) · [Matched Blender vs Godot](15_blender_vs_godot_matched.png) · [Contact: Ember Blade](07_contact_detail_ember_blade.png) · [Contact: live sword_tripo](08_contact_detail_live_stock.png)

## Launch from repository root

```sh
godot --headless --path . --import
# 1. Playable Grand Hall review copy (neutral "Weapons" plaque, rule_weapon.tres, no baked stock)
godot --path . res://scenes/previews/weapon_rack_hall_review.tscn
# 2. Art demonstration copy (Sword+Fire w/ 3 removable Ember Blades, Sword+Frost empty, Sword+Nature empty)
godot --path . res://scenes/previews/weapon_rack_art_demo.tscn
```

Or open either preview scene in the Godot editor (`F6` to run). Controls: `WASD` move, mouse look, `E` pickup/place/retrieve, `R` restart. Walk north-west into `ArmoryZone` (`ShelfWeapon1`–`3`).

## Two review states

1. **Playable hall copy** (`scenes/previews/weapon_rack_hall_review.tscn`, UID `uid://c9wrhallrev2026`): exact copy of current `scenes/main.tscn` (`uid://b8ou7xlx8da2t`, SHA-256 `6f6669d416fed5058fa7f87ad794b0c43dc7621da3877831c0ff77b241e9cc11`) swapping only `scene_shelf_weapon` to `scenes/weapon_rack_review.tscn`. Retains all three `ArmoryZone` transforms (`(-10.0, 0, -12)`, `(-7.5, 0, -12)`, `(-5.0, 0, -12)`), `rule_weapon.tres`, neutral `"Weapons"` plaque inside the existing crown frame (no duplicate labels, zero hidden emblem meshes), and live item spawner (`33` items, `15` containers, `33` slots).
2. **Art demonstration copy** (`scenes/previews/weapon_rack_art_demo.tscn`, UID `uid://c9wrartdemo2026`): same hall copy showing modular icon plaques (`PlaqueMount/LeftIconMount` + `PlaqueMount/RightIconMount`, text hidden): Rack 1 Sword + Fire with 3 removable right-facing `assets/models/items/ember_blade/ember_blade.tscn` instances under `ArmoryZone/DemoStock` at authored `1.0` scale (independent of live `weapon_fire.tres` and outside the `item` group); Rack 2 Sword + Frost (empty); Rack 3 Sword + Nature (empty). Sword + Arcane is verified by swapping `right_icon_scene` on an existing rack with no 4th hall rack added.

## Export, geometry, and import accounting

Frozen Stage 1 Blender master `assets/source/props/weapon_rack_stage1/WeaponRack.blend` (SHA-256 `206614759613742a35697af8f77cb9e55b0f7b15fd5ea2c8232445196e869635`, committed on `art/weapon-rack-stage1` at `4f5fc5b`) was exported unmodified via `assets/source/props/weapon_rack_stage1/export_glb.py` into `assets/models/props/weapon_rack/`. Review weapons, `1.55 m` / `1.36 m` gauges, wide hooks, cameras, lights, and studio references were excluded.

| Exported GLB | Meshes | Tris | Materials | Bounds (m) | UVs / Normals / Emission |
| --- | ---: | ---: | ---: | --- | --- |
| `weapon_rack.glb` | 78 | 27,900 | 7 | `[-0.900..+0.900] × [0.000..1.9996] × [-0.225..+0.225]` (`1.800 × 2.000 × 0.450`) | 0 missing / 0 missing / 0 emissive |
| `emblem_weapon_sword.glb` | 1 | 364 | 1 | `0.109 × 0.109 × 0.0035` (left mount) | 0 missing / 0 missing / 0 emissive |
| `emblem_element_fire.glb` | 2 | 1,096 | 2 | `0.102 × 0.140 × 0.0041` (right mount) | 0 missing / 0 missing / 0 emissive |
| `emblem_element_frost.glb` | 1 | 1,724 | 1 | `0.121 × 0.140 × 0.0033` (right mount) | 0 missing / 0 missing / 0 emissive |
| `emblem_element_nature.glb` | 2 | 892 | 2 | `0.085 × 0.133 × 0.0042` (right mount) | 0 missing / 0 missing / 0 emissive |
| `emblem_element_arcane.glb` | 2 | 664 | 2 | `0.127 × 0.143 × 0.0042` (right mount) | 0 missing / 0 missing / 0 emissive |

- Clean `godot --headless --path . --import` extracted all glTF textures (oak deep/rubbed/heart diff+rough+normal, petrol-teal fabric diff+rough+normal, antique brass diff+rough, parchment diff+rough) with **0 import errors and 0 import warnings**.
- Floor-centred origin `(0, 0, 0)`, front `+Z`, metric `1.0` scale preserved.

## Local slot transforms, colliders, and hall clearances

In `scenes/weapon_rack_review.tscn`:
- **Slots (3 × `LONG`):**
  - `Slots/Slot1`: `position = (0, 0.470, 0.111)`, `snap_rotation_degrees = (0, 0, -90)`
  - `Slots/Slot2`: `position = (0, 0.870, 0.111)`, `snap_rotation_degrees = (0, 0, -90)`
  - `Slots/Slot3`: `position = (0, 1.270, 0.111)`, `snap_rotation_degrees = (0, 0, -90)`
  - `slot.gd` rotates the `LONG` interaction box (`0.10 × 0.62 × 0.14`) horizontally to `0.62 × 0.10 × 0.14 m` (`X ∈ [-0.31, +0.31]`), covering both brass cradles (`X = ±0.200 m`).
  - `snap_rotation_degrees = (0, 0, -90)` maps `+Y` blade tips to `+X` (right) and `-Y` hilts to `-X` (left) facing the rack. Corrections stay local to the review rack; held and dropped weapon poses are untouched.
- **Plaque mounts:** `PlaqueMount` at `(0, 1.732, 0.156)` with independent `LeftIconMount` (weapon type: sword now, spear/staff future) and `RightIconMount` (elemental school: Fire/Frost/Nature/Arcane); neutral `Sign` `Label3D` at `(0, 1.732, 0.1585)`.
- **Structure colliders (`StaticBody3D`):** 5 boxes matching `Plinth`, `PostL`, `PostR`, `Backing` (recessed behind teal cloth, leaving front bay open to `InteractRay`), and `Crown`. Player walking forward stops at `local Z = 0.672 m` (plinth front `0.225 m` + player capsule slice at `Y = 0.285 m`).
- **Measured `ArmoryZone` clearances:** inter-rack gap `0.700 m` (2.50 m pitch − 1.80 m width), `ArmorStand1` gap `0.550 m`, `AnvilBase` gap `0.700 m`, Option A weapon X limit `[-0.690, +0.690] m` (`30 mm/end` from posts at `±0.720 m`).

## Weapon model, pivot, and collision discrepancy report

| Weapon stock | Model / mesh | Collision `BoxShape3D` (`item.gd`) | Measured cradle contact (L / R at `X = ±0.200 m`) | Status / notes |
| --- | --- | --- | --- | --- |
| Art demo `ember_blade.tscn` (authored `1.0` scale) | `0.550 × 0.135 × 0.0272 m`, centered pivot (`DemoStock`) | N/A (removable review display) | `+0.13 mm` / `-0.05 mm` (at `Z = -89.30°`, `Y_off = +13.7 mm`) | **Flush two-support contact**, hilt left / tip right, clear inside cradle throat (`Z ∈ [0.0974, 0.1246]`). |
| Live `weapon_frost.tres` & `weapon_nature.tres` (`Icicle Spear`, `Thornbow Staff`) | Box placeholder (`model = null`) | Randomized `0.95..1.05` × `(0.04, 0.55, 0.08)` → length `0.523..0.576 m` | `0.0 mm` / `0.0 mm` across all 6 tested copies | **Exact two-support contact**, clear inside cradle throat (`Z ∈ [0.069, 0.153]`). |
| Live `weapon_fire.tres` (`Ember Blade`) | `assets/models/items/tripo_sword/sword_tripo.tscn` (`0.5561 × 0.1939 × 0.0570 m`) | Randomized `0.95..1.05` × `(0.04, 0.55, 0.08)` (**does not scale custom mesh**) | **`-12.2..-12.9 mm` (L)** / **`-3.2..-4.0 mm` (R)** | **Incompatible pivot & unscaled custom mesh:** `sword_tripo.tscn` has an asymmetric off-center pivot (`y_min = -32.4 mm` at grip, `-23.4 mm` at blade) while `item.gd` lifts items by randomized collision `size.x / 2 ≈ 19–21 mm`. Hilt points left and tip points right cleanly, stays inside cradle throat (`Z ∈ [0.0849, 0.1418]`), but visibly sinks into the left brass cradle (`08_contact_detail_live_stock.png`). Requires item-model pivot/origin alignment in a dedicated item/gameplay pass — not patched in `item.gd` or `weapon_fire.tres` here. |

## Lighting and plaque readability under actual Grand Hall lighting

Captures taken at `1920 × 1080`, `1.70 m` eye height, `75°` vertical FOV, unchanged `scenes/main.tscn` lighting:

| View / plaque | 1.5 m | 3.0 m | Closeup | Notes |
| --- | --- | --- | --- | --- |
| Playable `"Weapons"` | [1.5 m](09_player_1p5m_playable.png) | [3.0 m](10_player_3p0m_playable.png) | — | Serif `"Weapons"` clearly readable at 1.5 m and 3.0 m; green completion ink verified in [05_stocked_playable_live.png](05_stocked_playable_live.png). |
| Sword + Fire | [1.5 m (art demo)](11_player_1p5m_art_demo.png) | [3.0 m](12_fire_3p0m.png) | [Closeup](14_plaque_closeup_fire.png) | High-contrast split flame and dark diagonal sword clearly readable at 3.0 m. |
| Sword + Frost | — | [3.0 m](12_frost_3p0m.png) | [Closeup](13_plaque_closeup_frost.png) | Cerulean snowflake holds clear contrast against warm parchment at 3.0 m; sword silhouette stays crisp. |
| Sword + Nature | — | [3.0 m](12_nature_3p0m.png) | — | Green leaf + midrib silhouette distinct from Fire/Frost/Arcane at 3.0 m. |
| Sword + Arcane | — | [3.0 m](12_arcane_3p0m.png) | — | Violet four-point concave star + ivory core clearly legible at 3.0 m. |

## Gameplay compatibility audit (read-only findings — no rules or stock changed)

Verified directly from `scripts/item_data.gd`, `scripts/shelf_rule.gd`, `data/rules/rule_weapon.tres`, `data/items/weapon_*.tres`, and `scenes/main.tscn`:

1. **Missing weapon subtype metadata:** `ItemData` defines `category`, `element`, `rarity`, `shape`, `size_class`, `size`, `model`, and `color` only. There is **no weapon subtype field** (e.g., sword / spear / staff) and `ShelfRule` cannot filter by weapon subtype. Do not infer subtype from `display_name`.
2. **Actual checkout weapon resources & element mapping (3 copies each spawned by `ItemSpawner` = 9 weapons total):**
   - `data/items/weapon_fire.tres`: `id = "weapon_fire"`, `display_name = "Ember Blade"`, `category = WEAPON`, `element = FIRE`, `rarity = 1`, `size_class = LONG`, `model = res://assets/models/items/tripo_sword/sword_tripo.tscn`.
   - `data/items/weapon_frost.tres`: `id = "weapon_frost"`, `display_name = "Icicle Spear"`, `category = WEAPON`, `element = FROST`, `rarity = 3`, `size_class = LONG`, `model = null` (box placeholder).
   - `data/items/weapon_nature.tres`: `id = "weapon_nature"`, `display_name = "Thornbow Staff"`, `category = WEAPON`, `element = NATURE`, `rarity = 2`, `size_class = LONG`, `model = null` (box placeholder).
   - **No Arcane weapon resource exists** (`weapon_arcane.tres` absent); `emblem_element_arcane.glb` has no live weapon stock yet.
3. **Current sorting rule behavior:** All three `ArmoryZone` racks share `data/rules/rule_weapon.tres` (`property = CATEGORY`, `value = WEAPON`), accepting any weapon regardless of element or display name.
4. **Stock & emblem mismatches to resolve in a future gameplay/art task:**
   - Only **1 of 3** live weapon types (`Ember Blade`, Fire, 3 copies) is a sword; `Icicle Spear` (Frost, 3 copies) and `Thornbow Staff` (Nature, 3 copies) lack spear and staff left-side emblems (only `emblem_weapon_sword.glb` exists so far) and lack custom 3D weapon models.
   - If the three hall racks later split into element-specific or weapon-type rules (e.g., Fire / Frost / Nature), `ShelfRule` `COMPOSITE` already supports `CATEGORY = WEAPON` + `ELEMENT`, with exact 3-item stock per existing element (`3 × Fire`, `3 × Frost`, `3 × Nature`), whereas subtype-specific rules require an explicit `ItemData` subtype field and matching left emblems (`emblem_weapon_spear.glb`, `emblem_weapon_staff.glb`).

## Verification · Godot 4.8.stable (`6b1d9928d`), Forward+ RX 9070 XT

```sh
godot --headless --path . --fixed-fps 60 --script tests/check_weapon_rack.gd
godot --editor --path . --script tools/capture_weapon_rack.gd
godot --path . --windowed --resolution 1920x1080 --script tools/capture_weapon_rack.gd
godot --headless --path . res://tests/smoke.tscn
godot --headless --path . --fixed-fps 60 --script tests/check_grand_hall.gd
godot --headless --path . --fixed-fps 60 --script tools/check_expanded_layout.gd
godot --headless --path . --fixed-fps 60 --script tools/check_stair_routes.gd
```

- `tests/check_weapon_rack.gd`: **282 checks, `WEAPON_RACK_STAGE2_PASS`, exit 0.** Verified: GLB bounds/meshes/tris/materials/UVs/normals/zero emission, `ArmoryZone` positions & clearances, physical front blocker, front + `±0.65 m` lateral ray hits across all 9 slots, oversized `LARGE` armor rejection, wrong-category `MEDIUM` tome placement/non-counting/retrieval, full 9-slot exercise across all 3 racks using real `InteractRay` + `interact` input actions (pickup, highlight, placement, snap bounds, directional hilt-left/tip-right verification, HUD sorted & container counts, green completion ink, occupied-slot refusal, reversible pickup/replacement), Art Demo 3-blade fit, and independent Arcane right-emblem swap.
  - **Fixture/scope limits:** automated test stages already-spawned items beside the player before aiming/interacting (does not test manual carry from spawn table, full 15/15 room win on the review scene, or continuous player motion); please verify live in-editor / runtime playtest on target hardware.
- `tools/capture_weapon_rack.gd`: editor (`01_editor_hall.png`, exit 0 with known Godot editor `current_window` progress-dialog errors and shutdown RID/ObjectDB leaks matching baseline) and runtime (15 PNGs, `CAPTURE_DONE failed=false`, exit 0, only standard RADV conformance warning).
- Unchanged baseline regressions:
  - `tests/smoke.tscn`: **55 checks, `SMOKE PASS`, exit 0** (pre-existing shutdown diagnostics: 68 leaked ObjectDB instances, 2 resources in use; identical to pre-change baseline).
  - `tests/check_grand_hall.gd`: **`GRAND HALL checks=327 failures=0`, exit 0** (68 leaked ObjectDB, 2 resources).
  - `tools/check_expanded_layout.gd`: **`LAYOUT_CHECK: checks=3798 failures=0`, exit 0** (66 leaked ObjectDB, 2 resources).
  - `tools/check_stair_routes.gd`: **`STAIR_CHECK: failures=0`, exit 0** (66 leaked ObjectDB, 2 resources).
