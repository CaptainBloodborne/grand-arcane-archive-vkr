# Meridian Nexus — Stage 6 static runtime, 2026-12-14

**IMPLEMENTED and technically VERIFIED in isolated Godot review. Human visual approval PENDING.** Owner's Stage 6 brief accepts the Stage 4 Grand Hall layout and the complete [Stage 5 Revision 1 source](../../assets/source/architecture/meridian_nexus/meridian_nexus_stage5_revision1.blend), superseding pending labels in the archived packages. Frozen SHA-256: `139b89f87968f150e3166fe5e296664c89051354dd0ef04a57c57c4e9ea6f658`. Original Stage 5 minerals remain rejected. No production promotion, Stage 7, animation, particles, bloom, new lights or architectural changes.

## Review

[Master sheet](contact_sheets/master.png) · [all frames](renders/) · [matched comparisons](comparisons/) · [camera and renderer data](qa/capture.json)

Run `godot --path . scenes/previews/meridian_nexus_stage6_review.tscn`. Walk with WASD, mouse look, Esc releases pointer, click recaptures, H toggles placard. [Review scene](../../scenes/previews/meridian_nexus_stage6_review.tscn) inherits Stage 4. [Host](../../scripts/meridian_nexus_stage6_review.gd) removes the earlier visual instance and temporary armillary before startup; original collision proxies and temporary mosaic stay in the host. Use the running scene, not the inherited editor tree, to evaluate runtime overrides. No production scene changed.

- Eye height 1.70 m, horizontal distances from origin: [3 m](renders/01_eye_3m.png), [5 m](renders/02_eye_5m.png), [10 m](renders/03_eye_10m.png), [15 m](renders/04_eye_15m.png). Last position `(9,1.7,12)` keeps camera inside the south wall. At 3 m the base falls outside the player frame. These are positioned player-camera views, not a recorded walk.
- [Front](renders/05_front.png), [rear](renders/06_rear.png), [west](renders/07_west.png), [east](renders/08_east.png), [three-quarter](renders/09_three_quarter.png), [Scholars' Gallery](renders/10_gallery.png). Gallery rail crosses the lower pedestal. Stage 4 clean presentation hides HUD, stock and station labels for captures only.
- Blender left, Godot right: [Fire](comparisons/01_element_fire.png), [Frost](comparisons/02_element_frost.png), [Nature](comparisons/03_element_nature.png), [Arcane](comparisons/04_element_arcane.png), [armillary](comparisons/07_armillary_three_quarter.png), [monument](comparisons/12_monument_three_quarter.png). Square 1200 px frames use Revision 1 camera poses and lens with 36 mm sensor. Composer checks reference hashes. Lighting, background, mosaic and tone response deliberately differ.

## Export and controls

[Exporter](../../tools/blender/export_meridian_nexus_stage6.py) checks the source before and after export. It selects the three origin trees, triangulates in memory and exports [GLB](../../assets/models/architecture/meridian_nexus_stage6/meridian_nexus_stage6.glb) with named placeholders, not baked Blender graphs. No source save. [Manifest](export.json) records source slots, used materials, counts, parents, converted origins, basis columns and axes. GLB SHA-256 `d6b73b3d57e31b071dd9a482d116a2498f4ffaf617c6acc84b78a2d04e9f9fc6`. Two unused slots (Frost mist and south fitting bronze) have no faces. No cameras, lights, animations or embedded maps. MeshOptimizer compression disabled; optional library unavailable.

Instance [reusable visual](../../scenes/architecture/meridian_nexus_stage6.tscn), not bare GLB. Under `Model/Armillary | origin`, `GlobePivot` and `MN5 | Pivot | Prime ring (fixed)` are siblings. Prime holds both tilted ring pivots, four separate roller wheel meshes with their own origins, and four fixed element pivots. Each fixed pivot holds the claw, containment shell and core separately; shoes and arms stay on Prime. Supports and bearings retain source parents. Blender `(x,y,z)` becomes `(x,z,-y)`; local +Z spin direction becomes local +Y. World directions: globe `(0,1,0)`, Prime `(0,0,1)`, oblique `(-0.419857,-0.242405,0.874620)`, ecliptic `(-0.103889,-0.861578,-0.496880)`; wheel pairs share their ring direction. Godot converts numbered `.001` suffixes to `_001`. No motion tested or certified.

[Material diagnosis and controls](materials.md) · [energy values](energy.json) · [binder](../../scripts/meridian_nexus_stage6_materials.gd) · [static shaders](../../materials/meridian_nexus/stage6/). Reuse the five Variant C maps and [19-group atlas](../../assets/source/architecture/meridian_nexus/review/stage2_refinement_pass2/TECHNICAL_REPORT.md). No brightened textures or emissive metal. Same-camera [old metals](qa/stage3_metals.png) versus [new](renders/matched_07_armillary_three_quarter.png) shows improved ring, bearing and graduation separation. Frontal metal remains flatter than studio reflections. Warm hall lighting pushes stone towards beige and atlas towards teal; star hierarchy is clearest at close range.

Oblique [Fire](renders/glass_fire.png), [Frost](renders/glass_frost.png), [Nature](renders/glass_nature.png), [Arcane](renders/glass_arcane.png) and matched views show transparent rims with orange flames, crystalline branches, green leaves/roots and violet arcs visible. Foreground rings mask parts of the cores as expected; no obvious sorting inversion in sampled frames. Shells are less refractive and more softly outlined than Cycles. At 10–15 m individual motifs become hard to resolve; colors and positions carry identity. Not exhaustive camera-path or hardware coverage. Please review in motion on foot, especially glass against railings, distant atlas contrast and bronze detail.

## Evidence

- [Runtime check](qa/check.log): exit 0, **227/227**. 97 nodes, 86 meshes, 192,256 base triangles, 125 surfaces, 26 used materials, 15 axis records including origin empties. Source and GLB fingerprints, world bases and positions, parents, per-mesh triangle counts, finite UVs and normalized normals, slot order and overrides checked. GLB checker verifies attribute presence including tangents. Five runtime maps match approved source hashes and dimensions. Not a bitwise comparison of every imported vertex or compressed texture sample.
- World vertex bounds `3.500031 × 5.495 × 3.500031 m`, floor Y 0; foundation height 0.720, pedestal top 2.710, atlas body diameter 1.880 at `(0,4.080,0)` (1.920 envelope including fittings), shells 0.380. Identity placement. No adjacent displays. North stair `(0,0,-9.65)`; player completes loop, crypt descent/return and gallery round trip. Stage 4 and 6 share collision shapes/transforms, light positions/colors/energies, environment resource, 7 shelves / 9 slots / 8 items, initial 0/8 items and 0/7 containers and identical rule results for each item/container pair.
- [Before](qa/mn6-before/) and [after](qa/mn6-after/): smoke **55 checks, SMOKE PASS**, routes PASS, Stage 3 **86/86**, Stage 4 **102/102**, all exit 0. Smoke shutdown: 52 then 30 leaked ObjectDB instances, 2 resources still in use both times; counts vary, no new diagnostic category. Sandbox gameplay exits 1 both times at inventory/capacity (expects 6 shelves and 8 slots); later sandbox assertions not reached. No gameplay edits.
- [Import](qa/import.log) exit 0. Existing Tripo Bridge port 60650 startup error as in Stage 3, no asset import errors observed. [Windowed capture](qa/capture.log) exit 0; no shader or resource errors. RADV reports non-conformant Vulkan implementation. Godot 4.7.2 Forward+, RX 9070 XT, Vulkan 1.4.363, V-Sync disabled for capture. 1920×1080 distance views: 191/197/209/238 draw calls, 128728/117620/116488/162772 rendered primitives, 208603396 renderer texture bytes. Square frames: 38–183 calls, 198711556 texture bytes. Whole scene with visibility and LOD, **not** isolated GPU cost. Camera data gives mean wall interval over 30 frames after 12 warm-up frames; no performance certification.

## Reproduce from repository root

```bash
blender -b --factory-startup --python-exit-code 1 -P tools/blender/export_meridian_nexus_stage6.py
godot --headless --path . --import
godot --headless --fixed-fps 60 --path . --script res://tools/check_meridian_nexus_stage6.gd
godot --path . --resolution 1920x1080 --disable-vsync --script res://tools/capture_meridian_nexus_stage6.gd
python3 tools/compose_meridian_nexus_stage6.py
godot --headless --path . res://tests/smoke.tscn
godot --headless --fixed-fps 60 --path . --script res://tools/check_sandbox_routes.gd
godot --headless --fixed-fps 60 --path . --script res://tools/check_meridian_nexus_stage3.gd
godot --headless --fixed-fps 60 --path . --script res://tools/check_meridian_nexus_stage4.gd
godot --headless --fixed-fps 60 --path . --script res://tests/check_level_sandbox.gd
```
