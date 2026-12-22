# Meridian Nexus 6.1 — compact mount standardization

2026-12-16 · Isolated revision. **APPROVED (human, 2026-12-17).** Owner’s final mount brief releases the prior orb position lock, not the globe, structure, shell diameter, elemental art or hall. [Previous Stage 6.1](../TECHNICAL_REPORT.md) remains available. No animation, VFX, lighting or production changes.

## Review

Open [standalone hall](../../../scenes/previews/meridian_nexus_stage6_1_final_review.tscn) or [editable Nexus](../../../scenes/architecture/meridian_nexus_stage6_1_final.tscn). The only hall file differences are its Nexus resource path and placard title. No runtime assembly or material binding. In the Nexus, expand `Model / Armillary | origin / MN5 | Pivot | Prime ring (fixed)` and any elemental fixed pivot. Each pivot now moves all five pieces together, including the shoe and connector previously parented directly to Prime.

- [Four equivalent local mount views](contact_sheets/mounts.png): [Fire](renders/runtime_mount_fire.png), [Frost](renders/runtime_mount_frost.png), [Nature](renders/runtime_mount_nature.png), [Arcane](renders/runtime_mount_arcane.png). Same radial-up frame, 39° vertical field, aim 55 mm toward the ring and 20 mm inward from the shell centre. Eye relative to aim: −650 mm tangent, +220 mm radial, −170 mm axial. Background and illumination change with physical orientation; lighting was not adjusted.
- [Front](renders/runtime_front.png), [rear](renders/runtime_rear.png), [three-quarter](renders/runtime_three_quarter.png), [profile](renders/runtime_profile.png), [matched previous/current](contact_sheets/before_after.png). Profile shows removal of Arcane’s long cantilever.
- Standing eye at Y 1.70 m, horizontal distance to central axis [3 m](renders/runtime_monument_3m.png), [5 m](renders/runtime_monument_5m.png), [10 m](renders/runtime_monument_10m.png). Vertical field changes to fit the entire monument, not constant magnification. [West](renders/runtime_player_west.png) and [east](renders/runtime_player_east.png) approaches use the same 36° field. Globe remains dominant. Opposing pairs balance geometrically; the far pair is partially obscured by Prime or the globe from straight ahead. Circulation reveals the other side. Judge visibility and visual weight in motion before approval.
- [Editor vs runtime](contact_sheets/editor_vs_runtime.png). Editor uses the opened scene’s World3D via a separate viewport, not editor chrome. Clean views exclude HUD, loose stock and station labels, not architecture. [Runtime poses](qa/capture.json), [editor poses](qa/editor_capture.json), [mean absolute RGB differences, 0–255](qa/editor_runtime_mean_absolute_rgb.json): all 13 matched views ≤0.0083 per channel; four exactly zero. First editor attempts timed out under low-processor mode after 2 and 7 shots; the capture script now disables it, and the completed rerun exited 0 with 13/13 shots.

## Source and dimensions

[New editable Blender file](../../../assets/source/architecture/meridian_nexus/meridian_nexus_stage6_1_final.blend) built by [parametric exporter](../../../tools/blender/export_meridian_nexus_stage6_1_final.py) from frozen Stage 5 Revision 1, compared with the Stage 6.1 GLB `43cc3b2e95823d5f386bd97afaaf1bc2d45013766c0186be80ee954e4fc118b4`. The exporter replaces the earlier per-element repairs. Three linked mesh data blocks, four users each: shoe, connector, collar with hub, spokes and claws. Antique brass for plate, taper, collar and claws; existing aged bronze for boss, cuff, hub and spokes. All geometry uses rigid placement, not scaling.

Plate 80 × 116 × 14 mm, 1 mm seated into the rail. Connector 42 mm including cuff, taper Ø52 to Ø32 mm. Collar Ø210 mm centreline, Ø24 mm section. Four claws taper from Ø18 to Ø9 mm at the tips. Shell Ø380 mm. Same projected radius 1.370 m and absolute offset 0.314 m from Prime’s plane, retaining original angular directions and front/back assignments. Centres in Godot XYZ metres:

| Element | X | Y | Z |
|---|---:|---:|---:|
| Fire | −1.224634 | 4.694143 | +0.314000 |
| Frost | +1.224633 | 3.465856 | −0.314000 |
| Nature | −0.733559 | 2.922939 | −0.314000 |
| Arcane | +0.733559 | 5.237062 | +0.314000 |

[Export inventory and hashes](export.json), [energy references](energy.json), [GLB](../../../assets/models/architecture/meridian_nexus_stage6_1_final/meridian_nexus_stage6_1_final.glb): 97 nodes, 86 mesh entries, 192,080 triangles, 125 surfaces, 26 materials. Independent decoded accessor comparison found identical indices, vertex attributes and material keys across all four copies of each fitting. For the 74 non-fitting meshes, local positions, indices, normals, UVs and materials match previous Stage 6.1. Only Fire molten-heart generated tangents differed (max absolute component difference 0.000100; energy shader does not use tangents). No atlas edits.

## Contact and full rotation

[Joint table](mounts.md) and [measurements](mounts.json). Blender triangle tests: 23/23 intended component interfaces per mount, 92/92 total, including all 16 collar-to-claw and 16 claw-to-glass joints. Seating overlap intentional. No other tested crossing pairs. Exported mount chains also checked against the other meshes. At least 82.25 mm from glass to non-elemental structure in the static pose, 29.54 mm core clearance and 1.562 m between nearest shells. No claims about load capacity or manufacturing tolerances.

[Independent swept clearance checker](../../../tools/blender/check_meridian_nexus_stage6_1_clearance.py) reopened the final Blender source. [Results](clearance.json): continuous 0–360° rigid local-Z spins, not sampled frames. Each rotating assembly is bounded in axial and radial coordinates against triangles of 39 fixed meshes. Spherical radius intervals separate independently rotating groups, allowing for pivot offsets. Bounds include a 0.01 mm numerical margin. Conservative minimum separations in mm, rounded down:

| Moving group | Shell/core | Entire fitting incl. claws |
|---|---:|---:|
| Oblique | 155.36 | 245.81 |
| Ecliptic | 333.08 | 323.01 |
| Globe | 243.69 | 237.22 |

Ring-to-ring ≥51.15 mm; globe-to-nearest-ring ≥122.26 mm. Closest overall fixed feature is an existing guide wheel, ≥1.51 mm. No uncertified pairs. Same-rotor and unrelated fixed-to-fixed geometry are not part of this sweep.

## Godot checks

[Real time](qa/realtime.log) and [fixed 60 FPS](qa/check.log) **67/67 PASS**, exit 0. Compared all four local fitting face arrays, relative transforms, unit scales, material references, shell axes and diameters. All 16 imported joint interfaces connected. 125 saved overrides before tree entry; 411 static records matched running scene. Hall, classification, reversible progress, floor circulation, crypt and gallery checks passed. Previous [Stage 6.1 suite](qa/baseline_after.log) 47/47 before and after, exit 0. Accelerated checks reported 6 leaked instances on previous scene and 4 on compact scene, 2 resources in use each; compact real time clean. [Smoke before](qa/smoke_before.log) and [after](qa/smoke_after.log) `SMOKE PASS`, exit 0, identical 68 leaked ObjectDB instances and 2 resources in use.

Project path scan: 0 errors, 4 warnings. Generic 3D framing diagnostic exits 1 on both scenes: six west-wall details and randomized loose items behind spawn camera (9 findings before, 8 after), none on Nexus. Import exit 0 with known Tripo Bridge port 60650 error. Editor capture also reported RADV conformance warning, null progress-dialog window and shutdown leaks, as in previous Stage 6.1 editor captures. No changes to plugins or project settings.

## Reproduce from project root

Regenerating the source overwrites the **final revision**; preserve manual Blender edits before rebuilding. Use `--compact` for the new tools mode; omit it only for the older Stage 6.1 workflow.

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/blender/export_meridian_nexus_stage6_1_final.py
blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage6_1_final.blend --python-exit-code 1 -P tools/blender/check_meridian_nexus_stage6_1_clearance.py
godot --headless --path . --import
godot --headless --path . --script res://tools/serialize_meridian_nexus_stage6_1.gd -- --compact
godot --headless --path . --script res://tools/check_meridian_nexus_stage6_1.gd -- --compact
godot --path . --resolution 1920x1080 --script res://tools/capture_meridian_nexus_stage6_1.gd -- --compact
godot --editor --path . --disable-vsync --script res://tools/capture_meridian_nexus_stage6_1.gd -- --compact
python3 tools/compose_meridian_nexus_stage6_1.py --compact
```
