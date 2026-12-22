# Dragonfire Elixir (Dragon Emblem) — Playable Grand Hall Review

This review candidate replaces only the 5 live `potion_fire` (Dragonfire Elixir) visuals in an isolated playable Grand Hall review copy while leaving live scenes, shared scripts, other Fire recipes, and the Blender master untouched.

## Playtest Entry (F6)

- **Review scene:** `res://staging/items/dragonfire_elixir/grand_hall_dragonfire_review.tscn` (`uid://c9dfemblemhall001`)
- **Bottles scene:** `res://staging/items/dragonfire_elixir/dragonfire_bottle_review.tscn` (`uid://c9dfemblembottle1`)

## Source & Export Manifest

| Field | Value |
| --- | --- |
| Source master (read-only) | `assets/source/items/dragonfire_elixir/dragonfire_elixir_dragon_label.blend` |
| Source SHA-256 (verified unchanged) | `0e594bfa80a8383f1879ce20bd07b19723c457e3730871d2ecaa563786a11503` |
| Exported GLB | `staging/items/dragonfire_elixir/dragonfire_elixir_dragon_label.glb` (`uid://djh7cbu76xqhh`, 30,335,232 B) |
| Exported GLB SHA-256 | `ea16ce6795068d78ed128a29ef088b473b48de9e07db13b400be574565e38731` |
| Tools | Blender `5.3.1` (`--disable-autoexec`), Godot `4.8.stable.arch_linux.6b1d9928d` |
| Export flags | `GLB`, `use_selection=True` (`DE_Root` + 13 meshes only), `export_apply=True`, `export_yup=True`, `export_normals=True`, `export_tangents=True`, `export_materials="EXPORT"`, no cameras/lights/animations |
| Geometry | 13 meshes (`Closure_BrassCollar`, `Closure_Cork`, `Label_Dragon_Emblem`, `Label_Flame_Main`, `Label_Flame_Secondary`, `Label_InsetBorder`, `Label_ParchmentPlate`, `Vessel_Body_OpaqueCeramic`, `Vessel_FootRing`, `Vessel_FriezeBand`, `Vessel_GothicArch_Inner`, `Vessel_GothicArch_Outer`, `Vessel_GothicFriezeArcade`), 79,587 verts, 159,082 tris; 0 `FONT` / `Label_FIRE_Text` |
| Materials & textures | 6 `DE_Finish_*` materials; 15 embedded 1024x1024 PNG maps (BaseColor sRGB, Roughness Non-Color, Tangent-Space Normal baked in memory from Blender `ColorRamp`/`MapRange`/`Bump` over packed grain maps); Godot default `gltf/embedded_image_handling=1` extracts 15 sidecar `.png` + `.png.import` files |
| Material fidelity caveat | Godot 4.8 glTF import omits `KHR_materials_clearcoat` and `KHR_materials_specular`; `dragonfire_visual_adapter.gd` restores `DE_Finish_Vessel_AmberRed` clearcoat (`0.26`, roughness `0.30`) and all 6 per-material `metallic_specular` levels at runtime. In neutral studio lighting without HDRI, `Closure_BrassCollar` reads slightly darker than Cycles studio render; in Grand Hall lighting it reflects normally. |
| Dimensions & axes | `0.120011 m (X) × 0.160000 m (Y) × 0.121471 m (Z)`, `+Y` up, `+Z` front (label faces `+Z`). GLB origin at geometric vertical centre (`Y ∈ [-0.080, +0.080]`); adapter aligns bottom-centre to `bottle.mesh` (`y = -size.y/2`) so `snap_transform()` seats base flush on shelf deck. |

## Measured Gameplay Fit

- **Procedural `PROFILES[0]` vs GLB:** `0.122 × 0.182 × 0.122 m` vs `0.120011 × 0.160000 × 0.121471 m` (**22 mm shorter**). No geometry stretching; per-instance cylinder collider set to `r = 0.060736 m`, `h = 0.160000 m`. Shared colliders and slot rules unchanged. Note: cabinet top-row brass plaque silhouette still reflects the 182 mm procedural outline.
- **Deck seating (5 top-row slots):** `max_deck_err = 0.000000 m`, front dot with cabinet `+Z` > `0.999`.
- **Top-row clearances:** neighbor gap `0.0900 m`, left/right sidewall gaps `0.0450 m` / `0.0450 m`, lintel headroom `0.1350 m`, back clearance `0.1772 m`.
- **Held view:** camera distance `0.7240 m`, front-axis alignment with camera `1.0000` (eye-ray dot `0.8372`), zero HUD answer leak.

## Architecture Seam

`grand_hall_dragonfire_review.tscn` inherits `res://scenes/main.tscn` and overrides only `FireStock.item_scene` to `dragonfire_bottle_review.tscn`. `dragonfire_bottle_review.tscn` inherits `res://scenes/fire_bottle.tscn` (preserving exact root script `res://scripts/fire_bottle.gd` so `player.gd::_describe()` blank hints, `snap_to()` settle tween, and unknown-profile errors stay untouched) and attaches `dragonfire_visual_adapter.gd` to swap visuals only when `data.id == &"potion_fire"`.

## Player Review Checklist

1. Open `res://staging/items/dragonfire_elixir/grand_hall_dragonfire_review.tscn` in Godot 4.8 and press **F6**.
2. Locate the 5 Dragonfire Elixirs around the Apothecary: confirm crisp dragon emblem + split amber flame + no `FIRE` text, while the 10 Ember / Live Lava bottles remain procedural.
3. Aim at and pick up a Dragonfire Elixir: confirm highlight covers all parts, no recipe answer leaks in the HUD hint, and held bottle sits cleanly in view without camera clipping.
4. Aim at matching top-row and wrong middle/bottom-row Fire Cabinet slots: confirm neutral translucent blue preview matches the dragon bottle's exact seated pose and leaks no hint.
5. Test wrong placement (row error + clearing on pickup), full 15-bottle fill (all 5 dragon bottles flush on top shelf, `15 / 45`, `1 / 15`), mid-settle rapid retrieval, `15 → 14 → 15` reversible completion, occupied/oversized rejection, and ordinary Nature/Frost potion sorting.

## Automated Checks

- `python3 tests/check_paths.py` — PASS (`413 UIDs, 60 global classes`)
- `godot --headless --path . --fixed-fps 60 --script staging/items/dragonfire_elixir/check_dragonfire_review.gd` — `DRAGONFIRE REVIEW PASS (400 checks, 0 failed)`
- `godot --headless --path . res://tests/smoke.tscn` — `SMOKE PASS` (66 ObjectDB / 2 resource baseline exit diagnostics)
- `godot --headless --path . --fixed-fps 60 --script tests/check_grand_hall.gd` — `407/407`
- `godot --headless --path . --fixed-fps 60 --script tests/check_production_fire.gd` — `193/193`
- `godot --headless --path . --fixed-fps 60 --script tests/check_placement_preview.gd` — `493/493`
- `godot --headless --path . --fixed-fps 60 --script tools/check_expanded_layout.gd` — `3798/3798`
- `godot --headless --path . --fixed-fps 60 --script tools/check_stair_routes.gd` — `failures=0`

## Production Promotion Plan (Not Executed)

1. Obtain owner visual + gameplay sign-off from F6 playtest (including decision on 160 mm vs 182 mm top-row plaque silhouette and whether 159k-tri hero mesh stays as-is or gets an LOD / lighter export + compressed textures for export size budget).
2. Promote `dragonfire_elixir_dragon_label.glb` (and its `.import` / texture sidecars, or a packed/optimized variant) from `staging/items/dragonfire_elixir/` to `assets/production/items/dragonfire_elixir/` with fresh production UIDs.
3. Integrate the `potion_fire` visual swap directly inside `scripts/fire_bottle.gd` (or a dedicated visual resource loaded by `fire_bottle.gd`), keeping `scenes/main.tscn` pointing at `scenes/fire_bottle.tscn` and updating `tests/check_production_fire.gd` if needed.
4. Remove or archive the staging review wrapper once integrated into `main`, verify `export_presets.cfg` includes the production asset path, and run full headless + exported build checks.
