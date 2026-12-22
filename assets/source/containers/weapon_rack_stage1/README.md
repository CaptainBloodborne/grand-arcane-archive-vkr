# Weapon Rack — Art Stage 1 (Blender Source & Fit Report)

**Status:** **APPROVED — Blender furniture and all four interchangeable sword plaques, Option A selected** (owner, 2026-12-19). Frozen as the Stage 1 Blender baseline for isolated Godot Stage 2 review. No production scene replacement authorized yet.

- **Approved artistic reference:** `references/weapon_rack/Weapon_Rack_Reference.png`
- **Production brief:** `references/weapon_rack/Weapon_Rack_Art_Stage_1.md`
- **Editable master:** `assets/source/containers/weapon_rack_stage1/WeaponRack.blend`
- **Build & QA scripts:** `build_weapon_rack.py`, `check.py`, `render_review.py`
- **Review sheet & full-res renders:** `review/contact.jpg`, `review/01_empty_front.png` .. `review/13_armory_three_rack_layout.png`

---

## 1. Envelope, Origin & Hierarchy

| Property | Value |
| --- | --- |
| Overall bounds (`W × D × H`) | **1.8000 × 0.4500 × 1.9996 m** (matches `Weapon_Rack_Reference.png` `0.906` aspect at `0.900`) |
| Root empty & origin | `WeaponRack` at `(0.0, 0.0, 0.0)` floor-centred, unit scale, zero rotation |
| Coordinate mapping | Blender `(+X right, -Y front, +Z up)` → Godot `(+X right, +Z front, +Y up)` via `(gx, gy, gz) = (bx, bz, -by)` |
| Clear opening between posts | **1.440 m** (`X = -0.720 .. +0.720 m`), height `1.275 m` (`Z = 0.285 .. 1.560 m`), backing recessed `110 mm` (`Y = -0.055 m`) |
| Independent named groups | `Plinth`, `Posts`, `Backing`, `Crown`, `Plaque`, `Mounts` (in `WeaponRack_Asset`) |
| Swappable plaque inserts | `Plaque_Element_Frost`, `Plaque_Element_Nature`, `Plaque_Element_Arcane` in `Plaque_School_Inserts` (parented to `Plaque`, hidden by default; `Plaque_Element_Fire` installed) |
| Review setup isolation | `Review_Setup` collection holds studio bowl, lights, and reproducible cameras strictly outside `WeaponRack` |
| Geometry & materials (active) | `81` closed manifold meshes, `29,360` triangles, `10` active materials (`15` including 3 hidden school inserts); all 6 cradles share `1` mesh datablock (`BrassCradle_Mesh`); all 8 texture maps packed |

---

## 2. Support Centres & Resting Coordinates

All six cradles share `BrassCradle_Mesh` with local origin at the flat bearing saddle centre (`Z_local = 0.000`, clear throat `88 mm` between backplate face `Y = -0.067 m` and inner upturned front lip `Y = -0.155 m`; front tip `Y = -0.171 m`).

| Node | Blender local `(X, Y, Z)` m | Godot local `(X, Y, Z)` m | Notes |
| --- | --- | --- | --- |
| `Mount_T1_L` / `Mount_T1_R` | `(±0.200, -0.111, 0.470)` | `(±0.200, 0.470, +0.111)` | Tier 1 saddle (matches `shelf_weapon.tscn` `Y = 0.47`) |
| `Mount_T2_L` / `Mount_T2_R` | `(±0.200, -0.111, 0.870)` | `(±0.200, 0.870, +0.111)` | Tier 2 saddle (matches `shelf_weapon.tscn` `Y = 0.87`) |
| `Mount_T3_L` / `Mount_T3_R` | `(±0.200, -0.111, 1.270)` | `(±0.200, 1.270, +0.111)` | Tier 3 saddle (matches `shelf_weapon.tscn` `Y = 1.27`) |
| **Resting weapon centres** (3 tiers) | `(0.000, -0.111, 0.470 / 0.870 / 1.270 + r)` | `(0.000, 0.470 / 0.870 / 1.270 + r, +0.111)` | `r = 0.012 m` for `ember_blade_shape.blend` grip (`r = size.x / 2` for box stock via `Item.snap_to()`) |

---

## 3. Weapon Fit Verification

### A. Current playable stock (`0.55 m ± 5%` + live `sword_tripo.tscn` + `ember_blade_shape.blend`)
- **Placeholder range** (`0.5225 .. 0.5775 m` length × `0.038 .. 0.042 m` H × `0.076 .. 0.084 m` D, from `data/items/weapon_*.tres` & `scripts/item.gd`):
  - **PASS** at playable hook spacing `X = ±0.200 m` (`400 mm` centre-to-centre, outer cradle edge `±0.213 m`):
    - Shortest `0.5225 m` item overhangs each cradle outer edge by `48.2 mm`.
    - Deepest `0.084 m` item sits at `Y = -0.153 .. -0.069 m`: `2 mm` clear inside inner lip (`-0.155 m`), `2 mm` clear in front of backplate (`-0.067 m`), `14 mm` clear of fabric backing (`-0.055 m`).
- **Ember Blade shape study** (`ember_blade_shape.blend`: `0.550 m` L × `0.1351 m` crossguard W × `0.0272 m` D):
  - **PASS** (`03_stocked_playable_3q.png`, `07_cradle_closeup.png`): left cradle at `X = -0.200 m` supports the leather grip (`-0.245 .. -0.148 m`), right cradle at `X = +0.200 m` supports the blade cleanly; crossguard (`X = -0.149 .. -0.111 m`) clears both cradles and leaves `265 mm` clear between tiers (`400 mm` pitch).
- **Live `sword_tripo.tscn`** (measured `0.5561 m` L × `0.1939 m` guard W × `0.0570 m` D):
  - **PASS**: `57 mm` depth fits inside the `88 mm` cradle throat (`31 mm` spare); `194 mm` guard clears adjacent tiers by `206 mm`.

### B. Long-weapon `1.55 m` gauge check & Approved Option A Asset Constraint (`05_long_gauge_155_check.png`)
- **Measured result:** With a `1.440 m` clear post opening (`X = -0.720 .. +0.720 m`), a centered `1.550 m` weapon gauge intersects each inner post face by **`55 mm` per side** (`-55.0 mm/side`).
- **Approved Option A constraint (rack-specific, owner 2026-12-19):**
  - Keep the rack at `1.800 × 0.450 × 2.000 m` with existing post faces, cradle depth (`Y = -0.111 m`), and stepped plinth — no widening or forward extension.
  - Preserve **`30 mm` clearance per end** inside the posts: for this horizontal weapon rack only, any complete mounted weapon (actual transformed geometry including pommel and tip) must remain within local **`X ∈ [-0.690, +0.690] m`**, making **`1.380 m`** the maximum centered span.
  - Crossguard height, backing depth, cradle engagement, and adjacent-row clearance must still be checked independently on actual transformed geometry.
  - Playable hooks stay at **`X = ±0.200 m`** (`Y = -0.111 m`, `Z = 0.470 / 0.870 / 1.270 m`) for current short stock. The `1.36 m` sword proxy and wide hooks (`X = -0.450 / +0.380 m`) belong strictly to the long-fit review study (`04_stocked_long_review_3q.png`) and are excluded from the playable export.

---

## 4. ArmoryZone Spatial Check (`scenes/main.tscn`)

Checked against synced `ArmoryZone` (`WeaponRack1/2/3` at `X = -10.0, -7.5, -5.0`, `Z = -12.0`, facing `+Z`; `13_armory_three_rack_layout.png`):

| Clearance | Measured | Status |
| --- | --- | --- |
| Inter-rack gap (`2.50 m` centres, `1.80 m` wide) | **0.700 m** | Clear |
| Left gap to `ArmorStand1` (`X = -12.0`, `1.10 m` W) | **0.550 m** | Clear |
| Right gap to `AnvilBase` (`X = -3.0`, `0.80 m` W) | **0.700 m** | Clear |
| Rear clearance to `NorthWall` (`Z = -13.0`) | **0.775 m** | Clear |
| Front walkway to `Balcony/Supports` posts (`Z = -8.03`) | **3.745 m** | Clear |
| Headroom under `Balcony/Deck` (`Y = 2.875 m`) | **0.875 m** | Clear |

---

## 5. Flagged Stage 2 / Production Differences (Not Changed in Stage 1)

1. **Sorting rule granularity:** `data/rules/rule_weapon.tres` currently accepts any `WEAPON` (`property = 0`, `value = 2`) without element filtering. The four interchangeable sword-plus-element plaques (`Fire`, `Frost`, `Nature`, `Arcane`) anticipate per-element weapon sorting rules or single-rack assignments in Stage 2.
2. **Weapon horizontal orientation:** `scenes/shelf_weapon.tscn` currently sets `snap_rotation_degrees = (0, 0, 90)`, which rotates a `+Y` vertical sword to point **left (`-X`)**. Matching `Weapon_Rack_Reference.png` (all swords pointing **right, `+X`**) requires `snap_rotation_degrees = (0, 0, -90)` in Godot Stage 2.
3. **Weapon stock visuals:** `weapon_fire.tres` still references `sword_tripo.tscn` (`0.556 m`), while `weapon_frost.tres` and `weapon_nature.tres` still use `0.04 × 0.55 × 0.08 m` box placeholders; `ember_blade_shape.blend` is not yet wired to gameplay.
4. **Signage replacement:** `scenes/shelf_weapon.tscn` currently uses a `Label3D` (`WEAPONS`) rather than the icon-only interchangeable cartouche plaque.
5. **Slot Z depth:** Existing `shelf_weapon.tscn` slots sit at `Z = +0.080 m`; new cradle saddles sit at Godot `Z = +0.111 m` (`+31 mm` forward) to provide an `88 mm` clear throat against the recessed textile backing.

---

## 6. Verification Commands & Results

```bash
blender -b --factory-startup --python-exit-code 1 -P assets/source/containers/weapon_rack_stage1/build_weapon_rack.py
blender -b assets/source/containers/weapon_rack_stage1/WeaponRack.blend --python-exit-code 1 -P assets/source/containers/weapon_rack_stage1/check.py
blender -b assets/source/containers/weapon_rack_stage1/WeaponRack.blend --python-exit-code 1 -P assets/source/containers/weapon_rack_stage1/render_review.py
```

- **Blender 5.3.1 fresh reopen (`check.py`):** `PASS WeaponRack.blend` — metric metres, origin-centred, `1.8000 × 0.4500 × 1.9996 m`, 81 active closed manifold meshes with outward normals and UVs, 0 non-manifold edges, all 8 images packed, 0 emission on plaque materials, 6 cradles sharing 1 datablock at exact coordinates, playable stock fit & ArmoryZone clearances verified.
- **Visual inspection (Cycles renders):** Verified all 13 renders + `contact.jpg` (`01`–`13`): wood grain aligned vertically on posts and horizontally on plinth/lintel, zero glow, flush cradle contact on `Ember Blade`, crisp 4-plaque close-up strip and 3.0 m legibility at `75°` vFOV, 1:1 scale match with `Apothecary_190.blend` and `Bookshelf.blend`, and 3-rack ArmoryZone layout.
- **Not checked in Stage 1 (deferred to Stage 2):** Godot GLB import, collision shapes, interaction raycast targeting, in-engine Grand Hall lighting, and `SMOKE PASS` runtime integration.
