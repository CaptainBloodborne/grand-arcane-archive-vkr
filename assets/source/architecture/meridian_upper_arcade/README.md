# Meridian upper arcade — Blender approved; Godot review preview implemented

Human direction (2026-12-06): finish the approved three-arch blockout as one reusable architectural module with two interchangeable panel sets. **Glazed Gothic window is the primary variant; blind Gothic arcade is secondary.** The frame, origins and attachment positions are shared. The glazed variant is intended for a bay where a real opening and backlight can be built; the blind variant keeps the wall solid and gives the same silhouette a quieter, opaque treatment. The Blender render of both variants was approved on 2026-12-06; the module is now assembled in an isolated first-person Godot preview for runtime review. No production wall, collision, sandbox, main scene or gameplay file has been changed.

## Sources

| Purpose | Path |
| --- | --- |
| Editable shared frame and both inserts | `Arcade.blend` — scenes `Meridian arcade | glazed` and `Meridian arcade | blind` |
| Glazed-bearing preview of the Meridian bay | `review/Window_bay_shell.blend` — collection `Preview | open Meridian shell` |
| Installed review scenes with relative links | `review/Bay_review.blend` |
| Review images | `review/` — see the list below |
| Production wall, unchanged | `../meridian_bay.blend` |
| Approved bookshelf with high-contrast plaque | `../functional_bookshelf_v2/plaque_and_arcade_checkpoint/Bookshelf.blend` |

`Arcade.blend` contains one `01 | Common frame` collection and one insert collection per variant. The two scenes each contain exactly their frame plus one insert, so the panel sets are mutually exclusive. All object transforms are identity; the collection origin is the structural wall plane at walking floor (Blender X across, Z up, −Y into room).

Review images: [01 glazed front](review/01_Glazed.png) · [02 glazed three-quarter](review/02_Perspective.png) · [03 neutral backlit](review/03_Backlit.png) · [04 blind front](review/04_Blind.png) · [05 identical-camera comparison](review/05_Comparison.png) · [06 frame detail](review/06_Detail.png) · [07 installed glazed bay](review/07_Bay_glazed.png) · [08 installed blind bay](review/08_Bay_blind.png) · [09 first-person height](review/09_Eye_height.png). No concept illustration was supplied; the approved blockout, Meridian materials and the written brief were the references.

Godot review frames, 1152 × 648: [01 start with review placard](review/godot/01_Start_HUD.png) · [02 glazed front](review/godot/02_Glazed_front.png) · [03 blind front](review/godot/03_Blind_front.png) · [04 glazed close](review/godot/04_Glazed_close.png) · [05 blind close](review/godot/05_Blind_close.png) · [06 glazed angle](review/godot/06_Glazed_angle.png) · [07 glass detail](review/godot/07_Glass_detail.png).

## Measured geometry

| Component | Width × height × depth | Triangles | Materials |
| --- | --- | --- | --- |
| Common frame | 2.320 × 2.200 × 0.067 m | 5,406 | Fumed oak, old brass |
| Glazed insert | 2.222 × 2.070 × 0.0064 m | 4,380 | Four grey-blue/teal/amber glasses, oxidized lead |
| Blind insert | 2.222 × 2.070 × 0.0214 m | 1,104 | Limewash |
| Glazed assembly | 2.320 × 2.200 × 0.067 m | 9,786 | 7 total |
| Blind assembly | 2.320 × 2.200 × 0.067 m | 6,510 | 3 total |

Frame subdivisions are independently editable: `Center | moulded arch`, `Sides | moulded arches`, `Continuous sill moulding`, `Tracery | oak diamond and shaft`, and `Old brass | fine borders`. Sill and tracery are part of the shared frame. The inserts contain no structural trim.

Installed extents: X = ±1.160 m; Z = 3.000–5.200 m; rear/front from the structural wall plane = 0.056/0.123 m. The rear is held 2 mm clear of the visible plaster at 0.054 m. Geometry does not touch the wall or bookshelf.

## Proportions and fit

- Bookshelf width 2.380 m; insert width 2.320 m = **97.5%**, centered on X = 0.
- Bookshelf crown 2.800 m; insert base 3.000 m; clear air gap **0.200 m**.
- Wall arch inner apex 5.360 m; insert central apex 5.200 m; **0.160 m** clearance.
- Available height above crown 2.560 m; insert height 2.200 m = **85.9%** occupied.
- Central height above shared base 2.200 m; side heights 1.865 m; center is **18.0% taller**.
- Straight arch opening between jamb faces 2.790 m; insert width is **83.2%** of that opening.

## Glazed window and preview opening

The glazing is a closed lead matrix with individual 6.4 mm pale glass quarries, diamond geometry, a central and two side lights, and restrained pale amber accents. Transmission is 0.82 with tinted base colors; there is no emission, rune, narrative scene or magical effect. The neutral card in `03_Backlit.png` is review lighting only; it is not part of the asset.

`review/Window_bay_shell.blend` is a **separate review-only copy** of the Meridian kit. It keeps all 180 sourced objects, both posts and adjacent ornament, and through-cuts only the middle lime plaster field behind the three glazing panes. Opening dimensions and depth:

| Aperture | Width | Clear height from 3.086 m | Head tip |
| --- | --- | --- | --- |
| Center | 0.698 m | 2.054 m | 5.140 m |
| West / East | 0.680 m | 1.719 m | 4.805 m |

Reveals are 0.200 m deep. QA sampled 21,114 clearance rays and 729 border rays across the three apertures; all passed, and the edited plaster is manifold. The production wall file was hash-checked unchanged.

## Godot review preview

Godot 4.7.2 imports the approved frame and both inserts as separate GLBs sharing one origin. The runtime wrapper [meridian_upper_arcade.tscn](../../../../staging/environment/meridian_upper_arcade/models/meridian_upper_arcade.tscn) instances them as `Frame`, `GlazedInsert` and `BlindInsert`; [the controller](../../../../staging/environment/meridian_upper_arcade/meridian_upper_arcade.gd) keeps the inserts mutually exclusive and defaults to glazed. The isolated first-person scene [meridian_upper_arcade.tscn](../../../../staging/environment/meridian_upper_arcade/meridian_upper_arcade.tscn) adds a review-only open Meridian bay, the approved static bookshelf, a plain room shell and neutral lighting.

| Imported model | Role | Meshes | Triangles | File size |
| --- | --- | --- | --- | --- |
| `frame.glb` | Shared frame | 29 | 5,406 | 3,080,764 B |
| `glazed_insert.glb` | Primary insert | 6 | 4,380 | 495,004 B |
| `blind_insert.glb` | Secondary insert | 3 | 1,104 | 1,546,948 B |
| `meridian_bay_open.glb` | Review-only open bay | 180 | 28,748 | 9,573,908 B |
| `meridian_bookshelf.glb` | Review-only static shelf, [clean backing revision](../functional_bookshelf_v2/clean_backing/Bookshelf.blend) | 100 | 18,520 | 3,685,208 B |

The bookshelf source keeps its classification legend as the live Blender FONT `Swappable legend`. [The export script](../../../../tools/blender/export_meridian_review_assets.py) converts that object to mesh in memory so the static review plaque reads `ARCANE TOMES`; the legend contributes 1,940 of the clean-backed shelf’s 18,520 triangles. All six materials are retained. The source stays editable and swappable; production sign mapping is still open. Imports use no LOD generation, no animation, internal embedded images and texture-map mode disabled; extracted texture sidecars were removed.

The glTF carries `KHR_materials_transmission` at 0.82. Godot imports those four quarry surfaces as opaque, so the wrapper replaces only the named glass surfaces with alpha-blended `StandardMaterial3D` resources in [the arcade preview directory](../../../../staging/environment/meridian_upper_arcade/) (alpha 0.42). Oxidized lead and timber keep their imported materials. There is no emission, rune or pictorial effect. The review room shell, open bay, bookshelf and lighting are preview context only; none is production architecture.

The preview starts cursor-visible at the player's 1.75 m eye height, z = 4.8 m, camera pitch 8°, with the glazed variant and review placard. Click captures the mouse; WASD walks, G/B select glazed/blind, H hides the placard and Esc releases the cursor. Close and angle review frames move the same player and camera; they do not edit the scene.

Run the isolated check and the project regression from the repository root:

```bash
godot --headless --path . --script res://tools/check_meridian_upper_arcade.gd
godot --headless --path . res://tests/smoke.tscn
```

## Verification and limits

`check_module.py` passed in Blender 5.3: identical extents and origins, identity transforms, no non-manifold edges, no inward shells, no degenerate triangles, no collapsed UV triangles and no near-coplanar front surfaces. A temporary glTF export contained indexed triangles, normals, UV0 and tangents, three embedded oak maps, the standard oak factor (0.32, 0.26, 0.20), and four tinted `KHR_materials_transmission` materials (0.82) in the glazed variant. The separate `check_intersections.py` reports **0** overlapping triangle pairs between the glazed assembly and the production Meridian wall, and **0** against the approved bookshelf. Run both read-only checks as:

```bash
blender -b Arcade.blend --python-exit-code 1 -P check_module.py
blender -b --factory-startup --python-exit-code 1 -P check_intersections.py
```

All Blender review lighting is built per render scene and saved only in `review/Bay_review.blend`; `Arcade.blend` contains no cameras or lights. The Godot preview adds local review lighting only; no shared environment or production lighting was changed.

The Blender and Cycles checks do not establish Godot appearance. In Godot 4.7.2, `tools/check_meridian_upper_arcade.gd` verifies the wrapper bounds (frame, both inserts and shelf), glazed/blind exclusivity and HUD text, the review shell, four glass overrides and the 18,520-triangle / six-material shelf with nine liners, no pinstripes and its legend. It prints `MERIDIAN UPPER ARCADE GODOT PASS` and exits 0. Captured frames were inspected for framing, plaque legibility, glass tint/leading, lighting and variant parity. Still not established: human acceptance, target-GPU cost, transparency sorting from all viewing angles, production wall collision/reveals and gameplay interaction. The preview view at 1152 × 648 reported 262 draw calls, 43,940 primitives and 686 objects with all context visible; that is one desktop sample, not a benchmark.

The gameplay regression on the unchanged production scenes passes **55 checks** with `SMOKE PASS` and exit 0. Shutdown warnings match the pre-task baseline: 68 leaked ObjectDB instances and 2 resources still in use. The production wall SHA-256 remains `101e811061f79885e850a94cb450292abdc8334b67bc67dc170925d99fbc0d01`.

## Production integration — not performed

The Godot preview does not authorize production use. Remaining work:

1. Author a production Meridian bay variant with the three openings and 200 mm reveals; the current body is not cut. Preserve adjacent posts, cornice, paired blind lancets and other ornament.
2. Modify the structural wall and collision behind that bay, or provide a shallow exterior light shaft/closure. An open hole into unbuilt space is not shippable.
3. Add and test exterior lighting or a sky backdrop. No global lighting change is part of this task.
4. Decide whether production uses two prefab variants or a runtime insert swap; keep the glazed/blind inserts mutually exclusive. The preview validates the shared-origin assembly only.
5. Revalidate the four glass overrides in production lighting and on the target renderer, including transparency sorting and culling along the player route. One preview frame cannot establish this.
6. Replace the baked review plaque with the production swappable sign/predicate mapping. The review shelf has no slots or interaction.
7. Test first-person readability and reflections at the installed Z = 3.000–5.200 m position with the actual player, collision and adjacent stocked slots.

The existing upper blind lancets were not converted to windows. No hall-wide replacement is proposed.
