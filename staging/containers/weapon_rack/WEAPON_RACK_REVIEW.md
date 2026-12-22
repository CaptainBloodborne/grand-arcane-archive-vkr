# Weapon Rack · playable Grand Hall review · 2026-12-21

**Owner playtest pending. FIT BLOCKED — do not promote.** All nine targets and neutral previews work. Ghost matches final geometry, including its errors. Neither approved nor candidate placement meets the 1 mm contact target. Close-held weapons can also enter the backing. No approval requested for a shared fix or live replacement here.

## Play this scene

- Tested with Godot `4.8.stable.arch_linux.6b1d9928d`.
- **F6** `res://staging/containers/weapon_rack/weapon_rack_playable_fit.tscn`. F5/Title still starts production. From project root: `godot --path . res://staging/containers/weapon_rack/weapon_rack_playable_fit.tscn`.
- [Held and ghost](playable_views/preview.jpg) · [stocked frontage](playable_views/stocked.jpg) · [left approach](playable_views/side.jpg) · [right approach](playable_views/right.jpg) · [sword contact](playable_views/sword.jpg) · [box contact](playable_views/box.jpg).

### Owner checklist

1. Start at `(0, 1.05, 12)`. Use WASD/mouse, E on scattered stock. Carry Ember Blade, Icicle Spear and Thornbow Staff northwest to `ArmoryZone` (X −10 / −7.5 / −5, Z −12). Spear/staff really are blue/green boxes. Check one readable **Weapons** plaque per rack, no icons or second sign.
2. From about 1.8 m in front and 0.65 m either side, aim at each pair of hooks. Check near/far plaque contrast, held label, ghost, hilt left and tip right. E to place. Compare grip/blade and box corners with brass after settling. Look level while pressed against rack, then back away. Check held clipping, especially by posts and crown.
3. Mix elements. Fill all nine, then remove and return each with neighbours full. Check highlight, pulse, ink, notification, 9/45 and 3/15 falling to 8/45 and 2/15 then recovering. Try rapid E during settle. E facing open floor drops; pick up again. Check occupied refusal, LARGE armor refusal and wrong but fitting tome not counting.
4. Walk across frontage and into each blocker. Check Fire row recipes and preview; R should restart review. Check paused win and End. Play Again returns to production; use F6 again for review. Assess fit, readability and handling separately before integration.

## What changed

All new files here; no existing file modified. `weapon_rack_playable_fit.tscn` is a byte copy of **current** `scenes/main.tscn` except two substitutions:

```diff
-uid="uid://b8ou7xlx8da2t"
+uid="uid://dl7xn2rmqj8ct"
-path="res://scenes/shelf_weapon.tscn" id="scene_shelf_weapon"
+path="res://staging/containers/weapon_rack/weapon_rack_playable.tscn" id="scene_shelf_weapon"
```

`weapon_rack_playable.tscn` (`uid://cbv8v2mkj7yhe`) inherits approved `weapon_rack_review.tscn` (`uid://dbv0ttr3r0442`). Only overrides: `neutral_preview = true` on three slots. Approved wrapper gives box highlight, **no ghost**. No pose, geometry, stock, rule, lighting, player, route, blocker or other scene changes. `check_playable_fit.gd` + `.gd.uid` (`uid://b4h5tm8xa6f7n`) run measurements and captures. Other additions: this report, six linked JPGs and `playable_views/.gdignore` (evidence, not textures).

Verified SHA-256: canonical hall `0248dcc013b72e3b546c79a1220ad5fc6b5ed820e4b7f9885b090106c6a6039e`; candidate `3c82bcbd975622720a0e3301d1f37b9d380f142d341f08b0bf3482fd1a585f3c`; approved `models/weapon_rack.glb` `ae2dac7b3a94c63bbb86e12b8e12715a25ba22098ac0c8a5ae1c8b51edf84aaf`. No use of old 33-item hall or display swords as source. [Container standard](../../../docs/asset_standards/containers.md) · [frozen source](../../../assets/source/containers/weapon_rack_stage1/README.md) · [Stage 2 evidence](../../../docs/reviews/containers/weapon_rack/README.md) · [production scope](../../../docs/production_status.md).

## Fit evidence

Coordinates in rack frame: floor-centred, +Z front. `ShelfWeapon1..3` each use `rule_weapon.tres` CATEGORY=WEAPON, not element/subtype. Each `Slots/Slot1..3` is LONG at `(0, 0.47 / 0.87 / 1.27, 0.111)` m, rotation property `(0,0,-90)` degrees, zero offset. Horizontal target **620 × 100 × 140 mm** centred 50 mm above origin, not a weapon collider. Layer mask 12 ignores layer-1 structure. Five boxes: plinth, two posts, backing, crown. Cradles are visual geometry, not physics supports.

All three item resources use `(40,550,80)` mm × uniform random scalar 0.95–1.05. BoxShape dimensions min/nom/max `(38,522.5,76) / (40,550,80) / (42,577.5,84)` mm; collider child offset `(-0.501,+0.655,-5.639)` mm in item space, not used to compute lift. `Item.snap_transform()` uses `size.x/2` (19/20/21 mm), rotating +Y to +X. Preview and actual settled root = `slot.global_transform * item.snap_transform(slot)`; snap tween 0.2 s. Test compares each visible preview mesh resource and world transform with settled mesh, not only roots.

- Fire `weapon_fire.tres` uses `assets/production/items/tripo_sword/sword_tripo.tscn`. Hidden BoxMesh changes size, custom FBX does not. Model child translation `(147.070,138.306,2.729)` mm with authored rotated/scaled basis. Evaluated horizontal visible XYZ **556.074 × 193.897 × 56.965 mm**; relative to item origin X −280.890…275.184, Y −109.214…84.683, Z −26.130…30.835 mm. Overall guard minimum is not the bearing surface. Grip/blade minima at flats −32.353/−23.485 mm. First unchanged-wrapper run also measured full 26 mm hook projection −12.986/−4.375 mm at 19.367 mm lift, reproducing historical sink. Different sampling widths and randomized lifts explain differences from Stage 2.
- Frost and Nature have no model. Visible boxes follow randomized size, unlike sword. `get_faces()` returns slightly quantized coordinates (e.g. 522.4 / 550 / 577.6 mm spans). Flat contact within 0.03 mm, **not** clearance at curved heel/lip. Max half-span 288.8 mm leaves ≥431.2 mm to inner posts ±720 mm; fits Option A ±690 mm. Settled tiers do not overlap.

### Signed vertical clearance, mm (negative = penetration; positive = gap)

Before = current hall with original approved wrapper, after = inherited preview variant. **All 90 printed FIT rows identical before and after** (9 spawned + 81 controlled; 180 supports per run). These are measured placements, not a proposed correction. Slot numbers 1–9 enumerate racks left to right, bottom/middle/top within each. `flat` uses both imported `Mount_T*_L/R` origins at X ±200 mm, checked against triangle plane Y=0. Clip evaluated visible triangles to each 22 mm flat width including edge intersections, not just vertices. Sword Z lies within flat −34…+38 mm. For boxes spanning full hook width, also clip brass triangles to actual box depth and take highest intersecting profile below box top, excluding upper rivet. `surface` reports resulting vertical interference, not shortest 3D distance or a physics simulation. Small bevels outside flat width not solved for sword. Nominal ±44 mm throat alone misses raised edges.

| Slot | Spawned stock | Lift | Flat L/R before = after | Surface L/R before = after |
|---|---|---:|---:|---:|
|1|Fire 0|19.367|−12.99 / −4.12|−12.99 / −4.12|
|2|Frost 0|20.384|−0.02 / −0.02|−3.27 / −3.27|
|3|Nature 0|19.589|−0.01 / −0.01|−2.14 / −2.14|
|4|Fire 1|19.441|−12.91 / −4.04|−12.91 / −4.04|
|5|Frost 1|20.285|−0.02 / −0.02|−3.09 / −3.09|
|6|Nature 1|20.925|+0.03 / +0.03|−4.50 / −4.50|
|7|Fire 2|20.441|−11.91 / −3.04|−11.91 / −3.04|
|8|Frost 2|20.096|0.00 / 0.00|−2.78 / −2.78|
|9|Nature 2|19.226|+0.03 / +0.03|−1.65 / −1.65|

Each row below applies to **each slot 1–9**, independently exercised at all three factors. All copies rotated through tiers. Only test-instance size, collision and procedural BoxMesh dimensions set to exact endpoints; no resource edits or custom model scaling.

| Weapon | Factor | Flat L/R before = after | Surface L/R before | Surface L/R after |
|---|---:|---:|---:|---:|
|Fire|0.95|−13.35 / −4.48|−13.35 / −4.48|−13.35 / −4.48|
|Fire|1.00|−12.35 / −3.48|−12.35 / −3.48|−12.35 / −3.48|
|Fire|1.05|−11.35 / −2.48|−11.35 / −2.48|−11.35 / −2.48|
|Frost|0.95|0 / 0|−1.36 / −1.36|−1.36 / −1.36|
|Frost|1.00|0 / 0|−2.64 / −2.64|−2.64 / −2.64|
|Frost|1.05|0 / 0|−4.66 / −4.66|−4.66 / −4.66|
|Nature|0.95|0 / 0|−1.36 / −1.36|−1.36 / −1.36|
|Nature|1.00|0 / 0|−2.64 / −2.64|−2.64 / −2.64|
|Nature|1.05|0 / 0|−4.66 / −4.66|−4.66 / −4.66|

**Decision needed:** fixed lift cannot put sword within ±1 mm at both seats (required lifts differ by 8.87 mm). First-order tilt ≈−1.27° relative to horizontal would put levels ~8.87 mm apart for both boxes too. A nonzero `snap_offset` replaces randomized lift, does not add to it. No shared constant applied, no ID branch, no demo offsets. Minimum future Gameplay proposal: opt-in rack rest pose calculation called once through existing `Item.snap_transform(slot)` contract, with authored model-local two-point rest data for custom geometry and size-dependent box seat height from measured hook profile. Keep default elsewhere; solve lift/roll against both supports, then remeasure actual transformed triangles, collider and ghost across sizes. Requires separate owner decision on relaxing exact horizontal pose vs changing item art. No shared change here.

## Interaction and visual limits

Seed 421, live hall spawners, three per weapon. Test freezes scattered stock, silences landing streams and presents instances near player for deterministic pickup. Real `interact` actions, 2.5 m camera ray and grounded capsule at Z 1.8, X 0/±0.65. All 27 occupied pickup and empty return paths worked with other eight occupied. Front drop onto floor and re-pick on all nine. Correct held text, highlight, neutral ghost, refusal hints, wrong tome non-counting, reversible plaque ink, notification and HUD. Checked post clearance using mesh bounds during sampled settle frames (after input dispatch), not continuous swept collision. Walked 5 m across stocked front at Z 1.55; all front stops Z 0.6724 m. Rack pitch 2.5 m, gap 0.7 m, not a walk-through route.

**Separate held clipping risk:** camera Y ≈1.70 m, HoldPoint `(0.25,−0.309,−0.6)` m, local item approaches zero position/identity, collision layer 0. At blocker with level gaze, sampled visible vertices below Y 1.55 intrude past backing front Z 0.055 by **8.74 / 23.21 / 21.11 mm** (Fire 0 / Frost 1 / Nature 2). Same before/after. Do not fix with snap offsets. Gameplay could separately assess pulling held pose back near obstacles. No claim of all-angle clearance.

Runtime Forward+ RX 9070 XT, 1600×900. First-person captures show legible plaques, green completion ink, selected stock and ghost; adjacent Armor Stand lettering competes with upper-left HUD in preview. Detail shots use moved camera, 42° FOV, HUD and aiming disabled. No human playtest, editor check, rapid-input or packaged verification. Win test fills remaining fitting, matching slots directly, checks Fire IDs/rows, 45/45, 15/15, pause and End; not manual traversal. Existing tests cover production routes, not review reload.

## Validation

Run from project root. All regression rows exit **0** before and after, no failed assertions. Shutdown columns show leaked ObjectDB instances / resources still in use (warning / error); counts variable, not new diagnostic types. Fresh smoke repeat before candidate: 46/2. No ignored warnings counted as assertion passes.

| Command / script | Baseline | Candidate workspace |
|---|---|---|
|`python3 tests/check_paths.py`|PASS 413 UIDs, 60 classes|PASS 413/60 tracked; 416/60 including untracked¹|
|`godot --headless --path . res://tests/smoke.tscn`|SMOKE PASS 55; 46/2|SMOKE PASS 55; 74/2|
|`tests/check_grand_hall.gd`|407, 0 failed; 92/2|407, 0 failed; 92/2|
|`tests/check_production_fire.gd`|193 PASS|193 PASS|
|`tests/check_weapon_rack.gd`|282 PASS|282 PASS (historical only)|
|`tools/check_expanded_layout.gd`|3798, 0 failed; 60/2|3798, 0 failed; 84/2|
|`tools/check_stair_routes.gd`|0 failures; 92/2|0 failures; 92/2|
|`staging/containers/weapon_rack/check_playable_fit.gd`|`-- --baseline` 2374, 0 failed|2737, 0 failed; **not fit approval**|

¹ Checker reads `git ls-files`. Additional in-memory run extended only file enumeration with `--cached --others --exclude-standard`; no checker edits or staging. `git diff --check` clean. Existing regressions still load their own scenes. Focused runner explicitly instantiates new hall; `--baseline` replaces just three instances in memory before tree entry with unchanged approved wrapper, preserving transforms, rules and order. Original wrapper also measured directly before variant creation.

```sh
# For each .gd above, substitute its path for $script:
godot --headless --path . --fixed-fps 60 --script "$script"
script=staging/containers/weapon_rack/check_playable_fit.gd
godot --headless --path . --fixed-fps 60 --script "$script" -- --baseline
godot --headless --path . --fixed-fps 60 --script "$script"
godot --headless --path . --fixed-fps 60 --script "$script" -- --require-fit
godot --path . --windowed --resolution 1600x900 --fixed-fps 60 --script "$script" -- --capture
```

**Strict gate exit 1**, 2649 checks, one failed aggregate assertion `Support contact exceeds 1 mm`, 180/180 contacts outside tolerance including curved edges. Strict run skips final fill on failure. Normal focused repeats exit 0 with no shutdown diagnostics. Intermittent Jolt job-limit warning on baseline and strict runs, absent on clean reruns. Early headless preview teardown reported null material; freeing preview before teardown removed it. Capture exit 0, 259 checks, RADV non-conformance warning. Capture mode writes JPGs and stops after initial stock, not full suite.

## Smallest future shipping set — proposal only

Both Linux and Windows Desktop use `all_resources` excluding `staging/*`, `tests/*`, `tools/*`, `archive/*`, `docs/*`, `assets/source/*`. Never point production at this review. After fit decision and separate authorization:

1. Containers: one production wrapper `res://scenes/weapon_rack.tscn` with approved hierarchy, neutral preview and agreed pose (flatten inheritance; no staging parent). One production plaque controller + `.gd.uid`, rack GLB + `.glb.import` under `assets/production/containers/weapon_rack/` with correct source/remap paths. Preserve historical scenes and references. For independent copies assign new unique UIDs, never duplicate staged `uid://4m5vpq6ivyhg` (GLB), `uid://uvtsa1dot315` (controller) or scene/texture UIDs. Reimport from source, never copy caches.
2. Verified 78 meshes, 7 embedded materials: deep/rubbed/heart oak, petrol teal fabric/inlay, antique brass, parchment. No extracted material `.tres` for rack. Include all 14 imported images and corresponding `.import` sidecars: `weapon_rack_{oak_deep,oak_rubbed,oak_heart,petrol_teal_fabric,brass_antique,plaque_parchment}_{diff,rough}.png`, `weapon_rack_petrol_teal_fabric_nor.png`, `weapon_rack_dark_wood_nor_gl_1k.jpg`. Reuse production `assets/production/containers/apothecary_190/LiberationSerif-Bold.ttf` + import, `scripts/shelf.gd`, `scenes/slot.tscn`, `scripts/slot.gd`, slot highlight, `data/rules/rule_weapon.tres`, existing item/rule scripts, their UIDs and live stock dependencies.
3. Icon audit: plaque instantiates exported PackedScenes only; no dynamic path loads in controller. Both fields null, mounts empty. Historical demo references `emblem_weapon_sword.glb` and `emblem_element_{fire,frost,nature}.glb`; `tests/check_weapon_rack.gd` dynamically loads Arcane, `tools/capture_weapon_rack.gd` loads all four elements. Leave all five GLBs and imports in staging for those consumers. None needed for neutral shipping unless production gains an icon reference or runtime load, even one behind a disabled flag. Then promote required assets with sidecars and verify dynamic paths in package.
4. Gameplay, after reviewed dependencies land: only hall edit is `scene_shelf_weapon` path in canonical `scenes/main.tscn` to production wrapper. Keep UID, names, transforms, rules and Title. Reconcile existing `tests/check_grand_hall.gd` assumptions before promotion: rule label `Weapon` vs plaque `Weapons`, and neutral weapon ghosts do not suppress held text like Fire bottles. Preserve path checker and historical checks. Clean-import and rerun regression + strict fit checks on production, export both presets and launch each without staging. Check missing resources/UIDs/textures, title/reload/End routes, icons absent, nine real placements, held/drop/ghost, Fire reversal and 45/15 win. No export, shipping changes or promotion performed.
