# Apothecary · Art Stage 2 — approved isolated Godot review

Owner approved this review package. Production replacement remains outside scope.

[Contact sheet](contact.jpg) · [Editor](editor.png) / [runtime](runtime.png) · [Blender](blender.png) / [Godot](full.png) · [Meridian](meridian.png) · [Empty](empty.png) / [three placements](three.png) · [Interaction](interaction.png) / [completion](pulse.png)

## Run from repository root

```sh
godot --headless --path . --import
godot --path . res://scenes/previews/apothecary_review.tscn
```

Or open `scenes/previews/apothecary_review.tscn` and use F6. WASD, mouse, E to take/place, R to restart. Collect potions near the centre and face east (+X). Cabinets stand at (16.7, 0, −6 / 0 / 6), facing −X. No offsets. Rear gap 0.70 m to wall, 0.59 m to skirting; 4.75 m between cabinets. Check all three rows, take one back and replace it. Please review relief and ink on target hardware before promotion.

- `scenes/apothecary_190.tscn`: saved unit-scale cabinet, +Z front, floor centre. `assets/models/props/apothecary_190/` contains GLBs, imports, baked wood colours, normal/roughness maps and Liberation Serif Bold with license. Frozen source `assets/source/props/apothecary_190/Apothecary_190.blend`, SHA-256 `043cef49669fee4fc077147fdb93aa4e98fa88f53f48a5dac29761cec5489627` unchanged. Blender 5.3.1 reopen check passed before export. Joined applied relief by branch, kept decks, four inserts and crown type separate. Sample names removed. Imported cabinet: **88,943 triangles, 32 surfaces, 9 materials** excluding live text. Wood UVs, normals and maps present. Old brass metallic/roughness 0.64/0.52, enamel 0.18/0.43.
- Playable copy has its own UID. Only potion scene reference and instance plaque overrides differ from `scenes/main.tscn` besides UID. Seven simple boxes per cabinet. `Slots` has three SMALL targets only. `PlacementMarkers` has 15 passive nodes. No additional stock, lights or sorting code. Main and project settings hashes unchanged.
- `scripts/apothecary_plaques.gd` uses `Sign.display_item` for independent review captions in editor and play. Existing `shelf.gd` still owns rule, completion and middle Sign pulse. Default caption uses rule label `Potion`; configured names replace visible caption only. **All three accept any potion** as in main. No named restrictions exist. Gameplay uses original randomized cylinders, not labelled Dragonfire art.
- `scenes/previews/apothecary_full_display.tscn`: inspect in 3D editor, not a standalone game. Fifteen upright instances of approved Dragonfire geometry, FIRE facing outward, no slots, items or gameplay script. Display-only conversion uses representative ramp colours instead of procedural grain/bump. Capture tool temporarily substitutes fixture at first cabinet; bookshelf comparison uses current `assets/models/architecture/review/meridian_bookshelf.glb`. Neither is saved in playable room.

## Measurements and visible limits

Imported W/D/H 1.250 / 0.400 / 1.900 m. All 45 marker rays intersected imported deck triangles within 0.1 mm: X −0.42 / −0.21 / 0 / +0.21 / +0.42, Y 0.64 / 0.96 / 1.28, Z +0.08. Central targets at identical base heights, no snap override. Clear height 295 mm. Actual 160 mm Dragonfire (120.011 mm wide) leaves 135 mm overhead, 89.99 mm adjacent. Separate sorting-preview fire/frost/nature meshes at max ×1.05 measured 136.5 × 273 × 136.5 mm W/H/D excluding text; 22 mm overhead, 73.5 mm adjacent, 36.75 mm at ends. Playable cylinders max 168 mm high. Static fit is not swept collision testing.

1920 × 1080, 1.70 m eye, 75° vertical, aimed at local Y 0.92. Distances from front:

| Caption | 1.5 m | 3 m |
|---|---|---|
| Dragonfire Elixir | [near](eye_1_1.5m.png) | [far](eye_1_3.0m.png) |
| Verdant Tonic | [near](eye_2_1.5m.png) | [far](eye_2_3.0m.png) |
| Winter Draught | [near](eye_3_1.5m.png) | [far](eye_3_3.0m.png) |

Crown readable at 3 m. All three names distinguishable on upper rows at native size near; bottom row marginal, especially Dragonfire. Not reliable at 3 m. Longest width 219.45 mm, 252.37 mm at peak pulse within 284 mm insert. Text 1.2 mm proud. No obvious overlap or flicker in sampled views; green completion ink has low contrast. Brass and side carving remain dark under unchanged room lighting. Editor world captured before Play with separate viewport, same pose as runtime (mean absolute RGB difference under 0.1 per channel on 0–255 scale). Blender matches full-display camera, not renderer: approximate local lights and plain background, not Godot lighting parity.

## Verification · Godot 4.7.2 stable, Forward+ RX 9070 XT

```sh
godot --headless --path . --fixed-fps 60 --quit-after 600 -s tests/check_apothecary.gd
godot --path . --resolution 1920x1080 --fixed-fps 60 --audio-driver Dummy --quit-after 600 -s tests/check_apothecary.gd -- --capture
godot --path . --resolution 1920x1080 --audio-driver Dummy -s tools/capture_apothecary.gd
godot --editor --path . --audio-driver Dummy --quit-after 1000 -s tools/capture_apothecary.gd
```

- Headless 480 checks PASS; rendered 483 PASS, exit 0. Automated walk from 3 m stopped at local Z 0.700. First cabinet tested straight and ±0.75 m lateral rays on all rows and closed doors. Test staged three already-spawned items beside player, sent actual interact actions, verified highlight, snap mesh contact, sign pulse, HUD, retrieval, replacement and reload. Not a manual carry from spawn, full-room win or continuous motion review. Counts 33 items, 33 slots, 15 containers. Shutdown: headless 68 leaked ObjectDB instances, rendered 4, both 2 resources in use. RADV conformance warning. Editor capture exited 0 with `current_window` progress-dialog errors and editor shutdown leaks (2,146 instances, 5 resources, rendering RIDs); runtime capture clean apart from RADV warning.
- Before/after `godot --headless --path . res://tests/smoke.tscn`: identical logs, 55 checks, `SMOKE PASS`, exit 0, 68 leaked instances and 2 resources in use. `godot --headless --path . -s tests/check_potion_sorting.gd`: PASS both, exit 0. Headless import exit 0. Scene path checker: 0 errors, 4 unrelated warnings.
- **Existing failure:** `tools/check_expanded_layout.gd` expects absent `Main/SortingTable`, then errors at lines 77–81. Baseline hung and was terminated (143); rerun with `--quit-after 300` exited 0 without passing, same errors. No shared fixes or production promotion.
