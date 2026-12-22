# Weapon Rack · dynamic plaque review

**Ready for owner playtest, not production approval.** Owner-approved layout: one weapon silhouette on the left, editable caption in the center, one element on the right. All three fields are independent. Only the backing, frame, fasteners and parchment are part of the rack model.

| Playable rack | Left `type_mark` | Center `display_label` | Right `school` |
|---|---|---|---|
|[ShelfWeapon1](after_ShelfWeapon1.jpg)|Sword|Fire Swords|Fire · split flame|
|[ShelfWeapon2](after_ShelfWeapon2.jpg)|Spear|Frost Spears|Frost · snowflake|
|[ShelfWeapon3](after_ShelfWeapon3.jpg)|Staff|Nature Staves|Nature · leaf|

[Playable crops](single_symbols.jpg) · [six studio layouts](layouts.jpg) · [before / after](matched.jpg) · [overview, pulse, walk and ghost](motion.jpg)

**Visual assignments only.** All three still use `rule_weapon.tres` (CATEGORY=WEAPON). Mixed racks complete. No subtype in `ItemData`, no new restrictions, no changes to stock. Nothing derives a symbol from position, caption, held item or slot contents. Specific captions can suggest stricter rules than gameplay enforces. Reconcile before production. No rarity display yet.

## Launch and review

Tested with Godot `4.8.stable.arch_linux.6b1d9928d`. F6 either scene below. F5 still opens production Title. From project root:

```sh
godot --path . res://staging/containers/weapon_rack/weapon_rack_plaque_review.tscn
godot --path . res://staging/containers/weapon_rack/weapon_rack_plaque_comparison.tscn
```

1. In the playable scene, inspect `ArmoryZone/ShelfWeapon1/Sign` before Play. Change each field separately, then undo. Check the other two racks stay unchanged.
2. Walk past at 1.5 and 3 m. Check caption size, reticle overlap, parallax, flicker and emblem detail. Mix weapon types, press E to retrieve during the green pulse, replace, verify sound, counters and R reload.
3. In comparison, watch the 28-second loop: overview, staff, spear and four sword close-ups, four seconds each. Only the sword caption and element change. Verify the flame center, leaf veins and star center remain visible. Spear and forked staff are provisional artwork.

## Evidence

Forward+ RX 9070 XT, 1920×1080. Before = prior playable fit, after = dynamic plaques. Same hall lights, grounded camera and stock seed. Distances are player Z from rack origin. Profile uses a diagnostic camera, not a reachable stance.

| Hall view | Before | After |
|---|---|---|
|Front 1.5 m|[text](before_front.jpg)|[spear](after_front.jpg)|
|Front 3 m|[text](before_far.jpg)|[three racks](after_far.jpg)|
|Oblique|[left](before_left.jpg) · [right](before_right.jpg)|[left](after_left.jpg) · [right](after_right.jpg)|
|Near profile|[mount](before_profile.jpg)|[mount](after_profile.jpg)|
|Strafe past at 1.5 m|[3](before_walk3.jpg) · [18](before_walk18.jpg) · [33](before_walk33.jpg)|[3](after_walk3.jpg) · [18](after_walk18.jpg) · [33](after_walk33.jpg)|
|Held and ghost|[preview](before_preview.jpg)|[preview](after_preview.jpg)|
|All nine seated|[full](before_full.jpg)|[full](after_full.jpg)|
|Green ink|[complete](before_complete.jpg)|[complete](after_complete.jpg) · [pulse](after_pulse.jpg)|

Studio: [overview](study_overview.jpg), [Fire Swords](study_Sword.jpg), [Frost Spears](study_Spear.jpg), [Nature Staves](study_Staff.jpg), [Frost Swords](study_Frost_Swords.jpg), [Nature Swords](study_Nature_Swords.jpg), [Arcane Swords](study_Arcane_Swords.jpg). Initial orthographic captures lost the inner flame and leaf veins. Reducing only the studio camera's far plane to 10 m restored them in the final captures. Stills cannot exclude temporal shimmer. The gameplay reticle crosses the caption when aiming directly at the plaque. Neighbouring Armor Stand lettering can compete with HUD when aiming down.

## Scope and provenance

This review builds on the [prior fit review](../../../../../staging/containers/weapon_rack/WEAPON_RACK_REVIEW.md) and [Stage 2 artwork](../README.md).

Review files in `staging/containers/weapon_rack/`: `weapon_rack_plaque_review.tscn` (`uid://dtkwp5k8gfs2u`), `weapon_rack_plaque_comparison.tscn` (`uid://dgb5tqt2tm6wl`), `rack_with_face.tscn` (`uid://d2he7q42rm8we`), `rack_face.gd`, `plaque_comparison.gd`, `check_rack_plaque.gd` and three `.gd.uid` sidecars. Evidence: report, 33 runtime captures and four contact sheets under existing `docs/reviews/.gdignore`. No new importable binary. Prior fit files and project settings left intact.

Hall delta from `scenes/main.tscn`: UID, common `scene_shelf_weapon` path and three editable `Sign` overrides. `rack_with_face.tscn` inherits the prior playable wrapper, overrides only `Sign` script and Z. `RackModel`, `Structure`, `Slots`, `PlaqueMount` and authored mounts unchanged. No fourth rack, hidden old label, new collider, group, HUD, camera-follow script or player input. No Blender edits.

SHA-256:

- `models/weapon_rack.glb` `ae2dac7b3a94c63bbb86e12b8e12715a25ba22098ac0c8a5ae1c8b51edf84aaf`
- `weapon_rack_playable.tscn` `5cf79347ed06ea03b23a4cae7e9001dc630c19cbe029edd0716353ea176038c5`
- `weapon_rack_playable_fit.tscn` `3c82bcbd975622720a0e3301d1f37b9d380f142d341f08b0bf3482fd1a585f3c`
- `check_playable_fit.gd` `e82249f9ad0f45a78c284e4d1d6b0b760e79d7f261e31ef0483fc2f0c55d61b1`
- `weapon_rack_plaque_review.tscn` `9ebd1675e8bf753b8fa5cbbaa2d80232c2550b380ec703cdf1152076c7758880`

## Physical and dynamic audit

- One frame, inner bead, parchment and four rivets on central tympanum. Cartouche 510 × 206 mm; opening 460 × 156 mm with 36 mm concave corner cuts. Rack-local +Z faces player. `PlaqueMount` center `(0,1732,156)` mm. Triangle rays at center, X ±210 and Y ±70 mm measured parchment front Z 156 and wood front Z 130 mm within 0.1 mm. Insert rear Z 128: 2 mm overlap. Frame rear Z 124, 6 mm into crown at X ±243 mm. Hardware transforms compared before, during and after pulse.
- Historical `weapon_rack_plaque.gd` icon demo unchanged. New `@tool` component restores the configured caption after `shelf.gd` initializes `Sign`. `completion_changed` and `is_complete` restore normal dark `#391b10` weapon/text and authored element pigments or apply green `#126136` with light green accents. Existing 1.15× pulse over 0.15 s then return over 0.25 s scales ink alone.
- Before: text Z 158.5 mm (+2.5). After: text and base symbols Z 156.5 (+0.5), element accents +0.12 mm farther forward, at most 0.638 mm from parchment at pulse peak. Depth testing on, no billboard. Sword and element GLB triangles projected about shared bounds per emblem. `WeaponSymbol` and `ElementSymbol` each use one mesh with local materials. A changed mark replaces only its mesh node; caption edits reuse both. No per-frame correction.
- Caption centered, 214 mm maximum advance with symbols at X ±151 mm. `Arcane Swords` line box 214 × 36.64 mm. Peak margins checked against bead, corners and text. Missing marks omit only the affected side; blank caption falls back to rule label at runtime. Twelve school swaps, three type replacements, caption-only change, unsupported school, no marks, empty label and extra-long text tested. Legibility of arbitrary strings not certified.

## Verification

Real player ray and interact actions at X 0/±0.65, Z 1.8 with neighbours occupied. Nine-slot pickup, preview, placement, drop, floor recovery, refusal, wrong fitting tome, reversal, replacement, movement and ghost/settled mesh checks reused from fit runner. Test presents frozen hall-spawned items and silences land streams. Refresh while green, interrupted pulse, quick replacement, neighbour independence and reload verified. Totals 45 items / 45 targets / 15 containers. Three racks at X −10/−7.5/−5, Y 0, Z −12; LONG slots `(0,0.47/0.87/1.27,0.111)` m, Z rotation −90°, neutral preview. **All 96 baseline/candidate rows identical** (90 FIT + 3 STOP + 3 HELD). All 180 support samples still outside 1 mm including curved edges. Sword penetration 11.35–13.35 / 2.48–4.48 mm; boxes 1.36–4.66 mm. Player stops at Z 0.6724 m; close-held backing clipping remains.

| Check | Prior single-symbol run | Dynamic plaques |
|---|---|---|
|`python3 tests/check_paths.py`|413 UIDs / 60 classes|413 / 60 tracked; 422 / 60 with untracked¹|
|`godot --headless --path . res://tests/smoke.tscn`|55 SMOKE PASS, 72/2|55 SMOKE PASS, 66/2|
|`tests/check_grand_hall.gd`|407, 92/2|407, 92/2|
|`tests/check_production_fire.gd`|193 PASS|193 PASS|
|`tests/check_weapon_rack.gd`|282 PASS, 66/2|282 PASS, clean shutdown|
|`tools/check_expanded_layout.gd`|3798, clean shutdown|3798, 92/2|
|`tools/check_stair_routes.gd`|zero failures, 92/2|zero failures, 92/2|
|`staging/containers/weapon_rack/check_playable_fit.gd`|2737, 0 failed|2737, 0 failed|
|`staging/containers/weapon_rack/check_rack_plaque.gd`|2997 headless / 841 rendered|3118 headless / 962 rendered, 0 failed|

Final commands exited 0. `N/2` denotes N ObjectDB leaks and two resources still in use at shutdown. Smoke baseline immediately before final run: PASS, 76/2. Expanded layout also emitted 92/2 before the first plaque iteration. Earlier parallel focused run logged a Jolt job-limit warning, not repeated in final run. Both final plaque runs intentionally warn about unsupported `ElementSymbol` mapping 99. Rendered run also reports RADV non-conformance. Manual inspector, audio, continuous motion, packaging and human acceptance remain open.

¹ Additional in-memory checker pass extended only enumeration to `git ls-files -z --cached --others --exclude-standard`; no index or checker edits. For `.gd` rows use `godot --headless --path . --fixed-fps 60 --script <path>`. Render with `godot --path . --windowed --resolution 1920x1080 --fixed-fps 60 --script staging/containers/weapon_rack/check_rack_plaque.gd -- --capture`.

Future integration only: both presets exclude staging. A production wrapper would need reviewed rack dependencies, the sword and all four element GLBs with imports and updated paths. Exclude fixture, tests and evidence. Reconcile gameplay hints and captions with sorting rules before altering the canonical hall. No promotion here.
