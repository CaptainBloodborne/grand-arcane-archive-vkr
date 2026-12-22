# Meridian Nexus 6.1 — static assembly and Grand Hall

2026-12-15 · Implemented and technically verified in isolation. **Human visual approval pending.** No production promotion, animation, particles, bloom, lighting revision or Stage 7.

Open [standalone review](../../scenes/previews/meridian_nexus_stage6_1_review.tscn) in Godot 4.7.2 and run current scene. Compare [mount profiles](contact_sheets/supports_before_after.png), [four elements](contact_sheets/elements.png) and [matched editor/runtime views](contact_sheets/editor_vs_runtime.png). Please inspect fittings at oblique angles, walk around the mosaic, descend through the north arch, return via the landing and check gallery access. Check H, pointer capture and restart manually.

## Source and diagnosis

The defect predates Godot. The Blender builder used globe-relative terminal offsets for orb-relative collars. Stage 6 preserved those transforms; matching pivots alone did not prove contact. Nature/Arcane missed by roughly 325–327 mm. Fire/Frost touched incidentally but their fittings cut glass and ring details. Every shoe missed Prime by about 0.20 mm. [Measurements and correction](mounts.md), [before/after matrices, distances and witnesses](mounts.json), [export inventory](export.json).

[Blender exporter](../../tools/blender/export_meridian_nexus_stage6_1.py) corrects geometry in memory before export. Plate backs extend 1 mm; shafts terminate at their own collars. Fire/Frost use shallower fittings because only 27.565 mm separates band and glass. No Godot offsets. All 16 adjacent interfaces cross, with 12 unintended mount-related crossing pairs reduced to zero. Independent Godot segment/triangle tests on imported world geometry reproduce the original four shoe gaps and two disconnected arms, then find all 16 contacts. [Godot contact points, local and parent transforms](qa/realtime.log). Static surface tests do not establish load capacity or swept clearance.

SHA-256 rechecked: frozen Stage 5 Revision 1 `139b89f87968f150e3166fe5e296664c89051354dd0ef04a57c57c4e9ea6f658`; Stage 6 `d6b73b3d57e31b071dd9a482d116a2498f4ffaf617c6acc84b78a2d04e9f9fc6`; [new GLB](../../assets/models/architecture/meridian_nexus_stage6_1/meridian_nexus_stage6_1.glb) `43cc3b2e95823d5f386bd97afaaf1bc2d45013766c0186be80ee954e4fc118b4` plus Godot import settings. All 97 node transforms and parents retained. Only four arms and four shoes changed vertex positions among 86 meshes. Globe, foundation, pedestal, 380 mm shells, cores, settings, independent pivots and five atlas textures retained.

## Serialized scenes

[Offline serializer](../../tools/serialize_meridian_nexus_stage6_1.gd) applies Stage 6 materials once, removes binder and saves [reusable Nexus](../../scenes/architecture/meridian_nexus_stage6_1.tscn). Editable GLB instance owns hierarchy and transforms; scene stores all 125 surface overrides. No startup binding. Standalone review contains one Nexus and no previous review host. [Review controls](../../scripts/meridian_nexus_stage6_1_review.gd) handle presentation, not construction. Gameplay retains stock scatter, player, slots, rules and progression. Large and rotated slot preview shapes match runtime sizes.

Compared with running Stage 6, 14 obsolete nodes removed: old north floor, north parapet/cap and guard, superseded crypt walls, plinth and blockout pedestal subtree. West wall bays retained under `WestWallBays`. No temporary adjacent displays, duplicate stair or old armillary. Medallion, foundation and pedestal collision, opening slabs, stair at Z −9.65, lintel Y 2.4, landing Y −3, doorway, gallery Y 3.125, environment and local lights retained.

[Checker](../../tools/check_meridian_nexus_stage6_1.gd) compares 411 static 3D node records before tree entry and after startup: local transforms, visibility, mesh bounds, active material names, shader paths/parameters, collision bounds and selected light/CSG properties. Excludes player, loose stock and labels. Only eight fitting bounds differ from Stage 6 after obsolete-node removal and wall name normalization. This is not a byte comparison of every resource.

[Capture script](../../tools/capture_meridian_nexus_stage6_1.gd) and [sheet builder](../../tools/compose_meridian_nexus_stage6_1.py): 16 [frames](renders/) at 1920×1080, nine poses. Five [editor shots](qa/editor_capture.json) use the open edited scene's World3D via a separate viewport, not editor chrome or a stripped runtime scene. [Runtime poses](qa/capture.json) use matching cameras. Clean views suppress gameplay clutter. Sheets show matching placement and materials, not pixel identity. Gallery obscures the shaft from overhead; see entrance view and route checks.

## Verification

[Logs](qa/) · fresh pre-change baseline compared with post-change runs. Baseline logs did not survive server restart; figures below are recorded observations.

| Check | Before | After |
|---|---|---|
| Smoke | SMOKE PASS, exit 0 | SMOKE PASS, exit 0; same 68 leaked ObjectDB instances and 2 resources in use |
| Sandbox routes | PASS, exit 0 | PASS, exit 0 |
| Stages 3 / 4 / 6 | 86 / 102 / 227 passed | Same, exit 0 each |
| Sandbox gameplay | Inventory/capacity failure, exit 1 | Same first assertion, exit 1; subsequent checks not reached |
| Stage 6.1 | Not present | 47/47, exit 0 both real time and fixed 60 FPS |

Review has 7 containers, 9 slots and 8 items, not sandbox test's expected 6 containers and 8 slots. No gameplay changes to force a pass. Stage 6.1 checks classification parity, input-driven circulation, basement and gallery round trips, plus matching armor placement and pickup reversing both HUD counts. Full win not demonstrated. Real-time checker clean; accelerated run reported 6 leaked instances and 2 resources at shutdown (verbose run identified `bookPlace1.ogg` playback). Import exited 0 with known Tripo Bridge port 60650 error. Runtime and editor captures exited 0 with RADV conformance warning. Editor script also reported null progress-dialog window, Tripo error and shutdown leaks (2,245 ObjectDB instances, 7 resources and RIDs). Editor scene path checked at capture. These diagnostics remain unresolved.

## Reproduce from repository root

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/blender/export_meridian_nexus_stage6_1.py
godot --headless --path . --import
godot --headless --path . --script res://tools/serialize_meridian_nexus_stage6_1.gd
godot --headless --path . --script res://tools/check_meridian_nexus_stage6_1.gd
godot --path . --resolution 1920x1080 --script res://tools/capture_meridian_nexus_stage6_1.gd
godot --editor --path . --script res://tools/capture_meridian_nexus_stage6_1.gd
python3 tools/compose_meridian_nexus_stage6_1.py
```

Regression commands head their respective logs. Status and review index updated in [production status](../../docs/production_status.md) and [Nexus review](../../docs/reviews/meridian_nexus/README.md). Stop for human review before commit or merge.
