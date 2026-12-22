# Meridian Nexus Stage 1.2 — Foundation Refinement Verification

Blender 5.3.1 · source `meridian_nexus_stage1_2.blend` · checked 2026-12-12

**Verdict: technical checks PASS. Final Stage 1 visual acceptance remains PENDING human review.** This report verifies removal of the foundation’s applied compass reliefs, plaques, decorative borders and panel fields; closure of the eight built-in plinth recesses with flush limestone; preservation of the structural plinth, brass bands, bronze keys and entire Stage 1.1 pedestal; and the repeated geometry, attachment, material, UV, normal and export-readiness checks. It does not approve appearance, production integration or Stage 2.

## Decision state

- Foundation ornament refinement: **APPROVED** — remove the applied foundation ornament and let continuous warm limestone, stepped mouldings, the two brass bands and the structural bronze keys carry the base.
- Stage 1.2 refinement: **IMPLEMENTED** in a new versioned source. The Stage 1 and Stage 1.1 sources and review artifacts are preserved byte-for-byte.
- Final Stage 1 visual acceptance: **PENDING human review** of the Stage 1.2 render set.

## Method

`build_meridian_nexus_stage1_2.py` read the approved Stage 1.1 source, asserted its SHA-256, removed the nine applied ornament objects, performed targeted mesh surgery on the octagonal plinth, validated the result and saved `meridian_nexus_stage1_2.blend` without overwriting an earlier revision. It completed with 13/13 build checks and `BUILD_PASS True`; evidence is in [`stage1_2_build.json`](stage1_2_build.json).

`check_meridian_nexus_stage1_2.py` was then run read-only against the saved `.blend`:

```bash
blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage1_2.blend \
    --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage1_2.py \
    --python-exit-code 1
```

The script repeats the applicable Stage 1 / Stage 1.1 checks, compares every preserved object against [`stage1_1_baseline_geometry.json`](stage1_1_baseline_geometry.json), an immutable fingerprint captured from the untouched Stage 1.1 source by `capture_meridian_nexus_stage1_2_baseline.py` before any editing, and verifies the refined foundation surface. Machine-readable output: [`qa_meridian_nexus_stage1_2.json`](qa_meridian_nexus_stage1_2.json). Per-object mesh and material accounting: [`stage1_2_accounting.json`](stage1_2_accounting.json). The run printed `QA_PASS True` and exited 0.

## Verification commands and results

| Command | Result |
| --- | --- |
| `blender --background …/meridian_nexus_stage1_2.blend --python …/check_meridian_nexus_stage1_2.py --python-exit-code 1` | Exit 0. 66/66 checks pass; `QA_PASS True`; 0 failed assertions. |
| Stage 1.2 build script run before QA | `BUILD_PASS True`; 13/13 build checks; target SHA-256 recorded. |
| `blender --background …/meridian_nexus_stage1_1.blend --python …/render_review_stage1_2.py -- --stage1-1-reference` | Exit 0. Four identical-camera Stage 1.1 reference renders written. |
| `blender --background …/meridian_nexus_stage1_2.blend --python …/render_review_stage1_2.py` | Exit 0. 13 review images plus eight individual face renders written; contact sheet and four comparison sheets composed with ImageMagick. |
| `git diff --check` | Exit 0; no whitespace errors in the tracked diff. |
| Trailing-whitespace scan of new/modified text files | No matches. |
| `git status --short` | Shows the Stage 1.2 files and pre-existing unrelated workspace changes; no unrelated file was reset, restored or overwritten. |

No Godot scene, script, gameplay rule, collision or rendering setting was changed, so no Godot smoke test was run for this refinement. The Blender checks and renders are the verification evidence; they do not establish visual quality or in-game appearance.

## Foundation refinement scope

Nine separate applied ornament objects were removed from `01 | Foundation`:

| Removed object | Material | Vertices | Triangles |
| --- | --- | ---: | ---: |
| `Foundation | Compass relief` | Antique brass | 1,632 | 3,004 |
| `Foundation | Compass relief.001` | Antique brass | 1,632 | 3,004 |
| `Foundation | Compass relief.002` | Antique brass | 1,632 | 3,004 |
| `Foundation | Compass relief.003` | Antique brass | 1,632 | 3,004 |
| `Foundation | Compass recess backings` | Limestone recess | 768 | 1,520 |
| `Foundation | Bronze plaques` | Aged bronze | 224 | 432 |
| `Foundation | Brass panel borders` | Antique brass | 896 | 1,728 |
| `Foundation | Raised panel tablets` | Limestone | 224 | 432 |
| `Foundation | Recessed panels` | Limestone recess | 224 | 432 |
| **Total removed** | | **8,864** | **16,560** |

The four compass reliefs account for 12,016 triangles. The other five applied objects account for 4,544 triangles, and closing the eight built-in plinth recesses removed a further 1,712 triangles. **Actual total reduction: 18,272 triangles and 9,720 vertices.** No replacement symbol, inscription, rune, elemental motif, enamel field, plaque or new decorative panel was added.

The plinth’s eight recesses were part of its closed mesh, not openings created by the overlays. Removing only the applied objects would have exposed eight unfinished cavities. Targeted surgery removed the cavity and bevel faces inside each opening, then filled each opening with a smooth triangle fan at the existing face plane:

- four small former openings use 4 cap triangles each; four large openings use 34 each;
- cap planes are flush at radial `A = 1.515162 m`; 99 ray samples per face report a maximum radial error of `5.9 × 10⁻⁷ m` and minimum face-normal alignment of `0.99999982`;
- all 1,086 plinth polygons use the single `MN | Limestone` slot;
- 0 residual cavity faces remain; 0 boundary, non-manifold, degenerate or duplicate faces; one closed, outward-facing island;
- all faces are smooth and the plinth has 0 sharp edges. The Stage 1.1 plinth’s 424 sharp edges were all inside the cavity/panel band (`Z ≈ 0.239–0.542 m`), so no outer-edge sharpness was lost by the fill;
- the outer silhouette differs from Stage 1.1 by at most `5 × 10⁻⁷ m`; sampled surface away from the former panel centres differs by at most `9 × 10⁻⁷ m`, far inside the 2 mm review tolerance.

The resulting foundation contains only four meshes: `Foundation | Octagonal plinth`, `Foundation | Brass cornice band`, `Foundation | Brass lower band` and `Foundation | Top bronze keys`, plus the `Foundation | origin` empty. Both brass bands remain continuous through 360° at three sampled heights each. All eight bronze keys remain at 45° intervals, `Z 0.7125–0.7185 m`, 108 triangles each, with unchanged mesh and world fingerprints.

## Dimensions

| Assembly | Measured X × Y × Z (m) | Elevation Z (m) | Target | Result |
| --- | --- | --- | --- | --- |
| Foundation | 3.500031 × 3.500031 × 0.720 | 0.000–0.720 | 3.500 × 3.500 × 0.720; 0.720 high | Pass, +0.031 mm on the horizontal span; flat-to-flat 3.233607 m |
| Pedestal | 2.959947 × 2.959947 × 1.990 | 0.720–2.710 | 2.960 × 2.960 × 1.990; base at 0.720, top at 2.710 | Pass, −0.053 mm on the horizontal span |
| Total monument | 5.500 highest point | 0.000–5.500 | 5.500 high | Pass, measured through the temporary armillary |
| Temporary globe | 1.880 × 1.880 × 1.880 | 3.140–5.020 | centre Z 4.080, diameter 1.880 | Pass, centre `(0, 0, 4.080)` |
| Temporary mosaic | 7.000 × 7.000 | 0.002–0.017 | 7.000 diameter | Pass |
| Human reference | 0.727 × 0.293 × 1.800 | 0.000–1.800 | 1.800 high | Pass |

The horizontal differences are inherited edge-bevel results and remain well inside the 2 mm review tolerance. Foundation and pedestal bounds agree with Stage 1.1 within `1 × 10⁻⁶ m`; the refinement did not alter the octagonal envelope, height, seating plane or flat-to-flat width.

## Counts and material accounting

| Metric | Stage 1.1 baseline | Stage 1.2 | Delta |
| --- | ---: | ---: | ---: |
| Total objects in file | 117 | 108 | −9 |
| Asset mesh objects | 46 | 37 | −9 |
| Foundation asset meshes | 13 | 4 | −9 |
| Pedestal asset meshes | 33 | 33 | 0 |
| Asset vertices | 40,088 | 30,368 | −9,720 |
| Asset triangles | 77,376 | 59,104 | −18,272 |
| Foundation vertices | 11,712 | 1,992 | −9,720 |
| Foundation triangles | 22,220 | 3,948 | −18,272 |
| Pedestal vertices | 28,376 | 28,376 | 0 |
| Pedestal triangles | 55,156 | 55,156 | 0 |
| Asset materials | 6 | 6 | 0 |

The `.blend` contains **108 objects overall**, not 37. The 37 figure is the asset mesh count: four foundation meshes and 33 pedestal meshes. The remaining objects are temporary context and reference meshes, six empties (including the assembly origins), review cameras and lights, material-board text and the hidden source collection. The file contains 17 material datablocks including review/context materials; **six** are used by the delivered asset.

The 18,272-triangle reduction is fully accounted for by 16,560 triangles in the nine removed ornaments and 1,712 triangles removed from the plinth cavities while fitting the flush caps. The pedestal contributes zero change.

## Mesh health

| Metric | Result |
| --- | --- |
| Asset meshes | 37 (4 foundation, 33 pedestal) |
| Triangles | 59,104 (3,948 foundation, 55,156 pedestal) |
| Vertices | 30,368 |
| Closed connected islands | 422 |
| Inward-facing islands | 0 |
| Boundary edges | 0 |
| Non-manifold edges | 0 |
| Degenerate faces | 0 |
| Duplicate faces | 0 |
| Unapplied modifiers | 0 |
| Non-unit object scales | 0 |
| Empty material slots | 0 |
| Missing UV layers | 0 |
| UVs outside 0–1 | 0 |
| Zero-area UV objects | 0 |

The 422 islands include the joined trim, ribs, bolts, emblems and bearing components. Closed, outward-facing islands and zero boundary/non-manifold edges make the meshes suitable for normal glTF export. The plinth specifically has 1,096 vertices, 1,086 polygons, 2,188 triangles and one closed outward island; its UVs span U `0.003601–0.992352` and V `0.003601–0.996399` with UV area `0.243322` and zero zero-area faces. UVs are packed inside 0–1 with non-zero area; they are suitable for future baking, although no textures are authored at this stage. The procedural foundation shading does not depend on these UVs; the mapping was retained for QA and export readiness.

## Foundation surface checks

| Check | Result | Evidence |
| --- | --- | --- |
| Exactly four structural foundation meshes | Pass | Plinth, two brass bands and top bronze keys remain; no ornament or replacement object is present. |
| All nine applied ornaments absent | Pass | Zero matching object or mesh names remain. |
| No replacement motif or panel | Pass | Foundation object names contain no compass, plaque, relief, backing, border, tablet, recess or panel terminology. |
| Eight faces continuous flush limestone | Pass | 99 rays per face; maximum radial error `5.9 × 10⁻⁷ m`; minimum normal alignment `0.99999982`. |
| No unfinished recess or cavity | Pass | 0 residual cavity faces on all eight faces. |
| Former openings capped flush | Pass | Cap triangle counts match 4 small / 34 large per face; face-plane areas `0.38819082 m²` (small) and `0.38910827–0.38910837 m²` (large). |
| Plinth closed and outward | Pass | 0 boundary, non-manifold, degenerate or duplicate faces; one island; volume positive. |
| Plinth continuous shading | Pass | All 1,086 polygons smooth; 0 sharp edges. |
| Plinth dimensions and seat unchanged | Pass | Bounds identical to Stage 1.1 within `1 × 10⁻⁶ m`; height 0.720 m. |
| Outer silhouette unchanged | Pass | Maximum sampled delta `5 × 10⁻⁷ m`; outside-panel surface delta `9 × 10⁻⁷ m`. |
| Brass bands preserved | Pass | Both meshes match Stage 1.1 mesh and world fingerprints; 360° continuity at three heights per band. |
| Bronze keys preserved | Pass | Eight islands at 45° intervals; `Z 0.7125–0.7185 m`; mesh and world fingerprints match. |

## Preservation of the Stage 1.1 pedestal and review setup

| Check | Result | Evidence |
| --- | --- | --- |
| Pedestal geometry unchanged | Pass | All 33 pedestal meshes match Stage 1.1 mesh and world fingerprints, vertex counts and triangle counts. |
| Four decorated / four plain faces | Pass | Sequence `D-P-D-P-D-P-D-P`; Faces 1/3/5/7 decorated, 2/4/6/8 plain. |
| Emblems and bezels | Pass | One emblem and one bezel on each decorated face; none on plain faces. |
| Brass borders | Pass | 32 islands, exactly four per face. |
| Ribs and foot gussets | Pass | Eight vertical ribs and eight foot gussets retained. |
| No duplicate panel geometry | Pass | 0 exact duplicate world-space panel/emblem triangles. |
| No panel-field overlap | Pass | 0 triangle-pair overlaps between teal, recessed and raised fields. |
| No artifact-prone coplanar fronts | Pass | 0 coplanar front-facing overlapping decorative triangle pairs. |
| Other objects unchanged | Pass | All non-plinth objects, including pedestal, context, cameras, lights, empties and review geometry, match the baseline transforms and data. |
| Collections and scenes unchanged | Pass | Only `01 | Foundation` has a changed object list; collection visibility, child links, scene cameras, engines, resolutions, samples and color management match Stage 1.1. |
| No temporary build objects | Pass | No `TMP…` objects remain in the saved file. |

## Origins and attachments

| Item | Measured | Expected | Result |
| --- | --- | --- | --- |
| Foundation origin | `(0, 0, 0)` | `(0, 0, 0)` | Pass |
| Pedestal origin | `(0, 0, 0.720)` | `(0, 0, 0.720)` | Pass |
| Armillary context origin | `(0, 0, 2.650)` | `(0, 0, 2.650)` | Pass |
| Pedestal base − foundation top | 0.000000 m | 0.000 m seated | Pass |
| Bearing top − spindle base | 0.060000 m | 0.060 m recessed seat | Pass |
| Asset mesh parenting | 37/37 meshes on their origin empties | all | Pass |

No origin, seating interface, collision envelope or attachment moved during the refinement.

## Materials

Six asset materials, all using Principled shaders with unchanged node graphs and properties:

| Material | Palette role | Datablock users Stage 1.1 → 1.2 |
| --- | --- | ---: |
| Limestone | warm limestone `#B7AD96` | 12 → 11 |
| Limestone recess | recessed limestone `#948B77` | 4 → 2 |
| Antique brass | accent `#B69A5D` | 30 → 25 |
| Aged bronze | structure `#63513B` | 26 → 25 |
| Meridian teal | accent `#173B40` | 2 → 2 |
| Bearing race | dark bearing surface `#24231F` | 2 → 2 |

The reduced user counts reflect only the deleted foundation objects. Every remaining asset mesh resolves a material; 0 empty slots. `MN | Limestone recess` remains in the file with two users and was not removed. Lapis `#193951` is confined to the temporary globe; basalt is confined to the temporary mosaic. No emission, rune, particle or magical-effect material is present. The shaders are procedural Blender materials; they have no baked texture set for runtime.

## Intersection checks

World-space BVH overlap counts are triangle-pair counts, not object counts.

| Pair | Triangle pairs | Interpretation |
| --- | ---: | --- |
| Foundation ↔ pedestal | 176 | Intended coplanar seating contact at Z = 0.720 m. |
| Pedestal ↔ armillary | 248 | Intended central spindle socket; 0.060 m recessed seat. |
| Foundation ↔ mosaic | 0 | The mosaic’s octagonal opening clears the foundation. |
| Pedestal ↔ mosaic | 0 | The pedestal is entirely above the mosaic. |
| Armillary ↔ mosaic | 0 | No contact. |

Removing the foundation ornaments introduced no new intersection. The foundation/pedestal contact remains a seating condition, not a hidden overlap; the armillary socket is the blockout’s fixed temporary attachment.

## Export readiness

- The `Meridian Nexus | Asset` scene contains only `01 | Foundation` and `02 | Pedestal`; review cameras, lights, board, human and temporary context are not in that scene.
- The asset scene is metric with unit scale 1.0.
- All 37 asset objects have applied scale and no modifiers.
- All 37 meshes have UV0 inside 0–1 with non-zero area and one resolved material.
- The source contains no external image dependencies; the review materials are procedural.
- The compass medallion source collection remains hidden and excluded from the asset scene.
- A temporary GLB export was not rerun for Stage 1.2. The Stage 1 export evidence remains indicative: geometry, normals and UV0 were clean, while node-driven limestone, limestone recess and antique brass base colours fell back to white. No GLB is delivered, and no baking or optimization was performed.

### Procedural-material limitation

The procedural materials require baking or runtime-compatible replacements before a production glTF export can preserve the intended limestone, recess and brass appearance. This limitation is unchanged from Stage 1 and Stage 1.1 and is not resolved by Stage 1.2.

## Stage 1.2 review artifacts

- [`01_full_monument.png`](01_full_monument.png) — full monument, 1500 × 1500, Stage 1 review camera and lighting.
- [`02_foundation_close.png`](02_foundation_close.png) — foundation close-up, 1500 × 1500, original review camera.
- [`03_foundation_to_pedestal.png`](03_foundation_to_pedestal.png) — foundation-to-pedestal transition close-up, 1400 × 1400.
- [`04_orthographic_front.png`](04_orthographic_front.png) … [`07_orthographic_left.png`](07_orthographic_left.png) — four orthographic elevations at 90° intervals, 1300 × 1300.
- [`08_foundation_face_contact_sheet.png`](08_foundation_face_contact_sheet.png) — eight labelled foundation faces, 3296 × 1376.
- [`09_human_scale.png`](09_human_scale.png) — 1.8 m human-scale comparison, 1500 × 1500.
- [`10_before_after_foundation.png`](10_before_after_foundation.png) — identical-camera Stage 1.1 / Stage 1.2 foundation close-up, 2432 × 1296.
- [`11_before_after_human_scale.png`](11_before_after_human_scale.png) — identical-camera human-scale comparison, 2432 × 1296.
- [`12_before_after_full_monument.png`](12_before_after_full_monument.png) — identical-camera full-monument comparison, 2432 × 1296.
- [`13_before_after_transition.png`](13_before_after_transition.png) — identical-camera foundation-to-pedestal comparison, 2432 × 1296.
- [`faces/face_01.png`](faces/face_01.png) … [`face_08.png`](faces/face_08.png) — individual 800 × 600 face renders used for the contact sheet.
- [`stage1_1_reference/`](stage1_1_reference/) — four Stage 1.1 renders made from the preserved source with the same cameras, lighting, exposure and render settings.

All renders used Cycles CPU at 64 samples with OIDN denoising and AgX Medium High Contrast. The full monument, foundation close-up and human-scale views use the saved Stage 1 review cameras and lights; the Stage 1.1 references were rendered from the preserved Stage 1.1 source with the identical camera definitions. The orthographic, transition and face cameras were temporary render-session objects; the render script did not save either `.blend`.

## Revision hashes

| Revision | SHA-256 of `.blend` | Size |
| --- | --- | ---: |
| Stage 1, preserved | `bfd78b30134c61b81e06ecd1bc452e99f08b48bf993d82602e749625937fa8fb` | 1,670,089 bytes |
| Stage 1.1, approved baseline, preserved | `50a8c46a0314b2e2dcb9356db511ae3f553f9ca66dbac058dbef72fee71da0b6` | 1,667,550 bytes |
| Stage 1.2 | `5ddc181126341e2ccca27f46f2773cc40a8be8f3b0c7a6c088bbf4da6df315bd` | 1,402,220 bytes |

The Stage 1 and Stage 1.1 files were not saved or overwritten during Stage 1.2. Their hashes and review artifacts identify the preserved baselines.

## Limits and open items

- Human visual acceptance of the foundation refinement is pending. Review the flush limestone faces, the continuous brass bands, the preserved bronze keys, the foundation-to-pedestal transition and the eight-face consistency in the render set. Headless checks do not establish visual quality.
- The renders use review lighting, not final hall lighting.
- The temporary globe, rings, elemental bodies and mosaic are preserved for context only. Stage 2 is not started.
- The shaders are procedural and unbaked; runtime export appearance is not approved.
- The Stage 1.2 asset still carries 59,104 triangles, including the approved 55,156-triangle pedestal. Remaining budget work, LODs, texture baking and collision are separate future tasks.
- The BVH intersection check is a triangle-level test. It does not prove watertightness of the union of separate trim pieces or validate collision.
- The plinth mesh surgery changes internal topology where the recesses were closed. The outer silhouette, dimensions, seating plane and UV envelope were verified; appearance still requires human review.

Stop at this point for human review. Preserve all three source revisions and their render evidence.

## Created / modified files for Stage 1.2

Created:

- `assets/source/architecture/meridian_nexus/meridian_nexus_stage1_2.blend`
- `assets/source/architecture/meridian_nexus/capture_meridian_nexus_stage1_2_baseline.py`
- `assets/source/architecture/meridian_nexus/build_meridian_nexus_stage1_2.py`
- `assets/source/architecture/meridian_nexus/check_meridian_nexus_stage1_2.py`
- `assets/source/architecture/meridian_nexus/render_review_stage1_2.py`
- `assets/source/architecture/meridian_nexus/review/stage1_2/stage1_1_baseline_geometry.json`
- `assets/source/architecture/meridian_nexus/review/stage1_2/stage1_2_build.json`
- `assets/source/architecture/meridian_nexus/review/stage1_2/qa_meridian_nexus_stage1_2.json`
- `assets/source/architecture/meridian_nexus/review/stage1_2/stage1_2_accounting.json`
- `assets/source/architecture/meridian_nexus/review/stage1_2/verification.md`
- `assets/source/architecture/meridian_nexus/review/stage1_2/01_full_monument.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/02_foundation_close.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/03_foundation_to_pedestal.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/04_orthographic_front.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/05_orthographic_right.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/06_orthographic_back.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/07_orthographic_left.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/08_foundation_face_contact_sheet.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/09_human_scale.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/10_before_after_foundation.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/11_before_after_human_scale.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/12_before_after_full_monument.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/13_before_after_transition.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/faces/face_01.png` … `face_08.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/stage1_1_reference/01_full_monument.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/stage1_1_reference/02_foundation_close.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/stage1_1_reference/03_foundation_to_pedestal.png`
- `assets/source/architecture/meridian_nexus/review/stage1_2/stage1_1_reference/04_human_scale.png`

Modified:

- `assets/source/architecture/meridian_nexus/README.md`
- `assets/source/architecture/README.md`
- `docs/production_status.md`
- `docs/art_direction.md`
- `docs/reviews/meridian_nexus/README.md`

Preserved unchanged:

- `assets/source/architecture/meridian_nexus/meridian_nexus_stage1.blend`
- `assets/source/architecture/meridian_nexus/meridian_nexus_stage1_1.blend`
- `assets/source/architecture/meridian_nexus/check_meridian_nexus_stage1.py`
- `assets/source/architecture/meridian_nexus/check_meridian_nexus_stage1_1.py`
- `assets/source/architecture/meridian_nexus/render_review_stage1.py`
- `assets/source/architecture/meridian_nexus/render_review_stage1_1.py`
- `assets/source/architecture/meridian_nexus/review/stage1_1/`
- `assets/source/architecture/meridian_nexus/review/verification.md`
- `assets/source/architecture/meridian_nexus/review/qa_meridian_nexus_stage1.json`
- `assets/source/architecture/meridian_nexus/review/01_full_monument.png` … `08_human_scale.png`
