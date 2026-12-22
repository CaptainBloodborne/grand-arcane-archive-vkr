# Meridian Nexus Stage 1.1 — Geometry Verification

Blender 5.3.1 · source `meridian_nexus_stage1_1.blend` · checked 2026-12-11

**Verdict: technical checks PASS. Final Stage 1 visual acceptance remains PENDING human review.** This report verifies the approved pedestal panel correction and the repeated Stage 1 geometry, attachment, material, UV, normal and export-readiness checks. It does not approve appearance, production integration or Stage 2.

## Decision state

- Pedestal panel arrangement: **APPROVED** — four decorated and four plain faces in strict alternation, decorated faces 90° apart.
- Stage 1.1 correction: **IMPLEMENTED** in a new versioned source. The original Stage 1 source and review artifacts are preserved.
- Final Stage 1 visual acceptance: **PENDING human review** of the Stage 1.1 render set.

## Method

`check_meridian_nexus_stage1_1.py` was run read-only against the saved `.blend`:

```bash
blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage1_1.blend \
    --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage1_1.py
```

The script repeats the Stage 1 checks, then compares the result against `review/stage1_1/stage1_baseline_geometry.json`, an immutable fingerprint captured from the untouched Stage 1 source before any correction. Machine-readable output: [`qa_meridian_nexus_stage1_1.json`](qa_meridian_nexus_stage1_1.json). The run printed `QA_PASS True` and exited 0.

## Verification commands and results

| Command | Result |
| --- | --- |
| `blender --background …/meridian_nexus_stage1_1.blend --python …/check_meridian_nexus_stage1_1.py` | Exit 0. 47/47 checks pass; `QA_PASS True`; 0 failed assertions. |
| `blender --background …/meridian_nexus_stage1_1.blend --python …/render_review_stage1_1.py` | Exit 0. 14 renders written: six review views, eight face elevations; contact sheet and comparison composed with ImageMagick. |
| `git diff --check` | Exit 0; no whitespace errors in the tracked diff. The Stage 1.1 files are untracked in this working tree, so a separate trailing-whitespace scan of every new/modified file was also run; it found none. |
| `git status --short` | Shows the Stage 1.1 files and pre-existing unrelated workspace changes; no unrelated file was reset, restored or overwritten. |

No Godot scene, script, gameplay rule or rendering setting was changed, so no Godot smoke test was run for this correction. The Blender checks and renders are the verification evidence; they do not establish visual quality or in-game appearance.

## Face indexing convention

Plan view, looking down +Z: +X is right, +Y is back/up, −Y is front. The eight vertical faces are centred at azimuths `22.5° + 45°k`, numbered counter-clockwise from Face 1. Structural bronze ribs sit on the `0°/45°/90°…` divisions between faces. The front direction (−Y, 270°) is therefore a rib between Face 6 and Face 7, not a face centre.

| Face | Outward normal azimuth | Treatment | Components present |
| --- | --- | --- | --- |
| 1 | 22.5° | Decorated | 1 teal field, 4 brass border islands, 1 bronze bezel, 1 brass emblem |
| 2 | 67.5° | Plain | 1 stone recess, 4 brass border islands, 1 raised limestone tablet |
| 3 | 112.5° | Decorated | Teal field, borders, bezel and emblem |
| 4 | 157.5° | Plain | Stone recess, borders, raised tablet |
| 5 | 202.5° | Decorated | Teal field, borders, bezel and emblem |
| 6 | 247.5° | Plain | Stone recess, borders, raised tablet |
| 7 | 292.5° | Decorated | Teal field, borders, bezel and emblem |
| 8 | 337.5° | Plain | Stone recess, borders, raised tablet |

The ordered sequence is **D-P-D-P-D-P-D-P**. Faces 1, 3, 5 and 7 are decorated; Faces 2, 4, 6 and 8 are plain. The Face 8–Face 1 closing seam is plain-to-decorated, so no decorated faces touch.

## Dimensions

| Assembly | Measured X × Y × Z (m) | Elevation Z (m) | Target | Result |
| --- | --- | --- | --- | --- |
| Foundation | 3.500031 × 3.500031 × 0.720 | 0.000–0.720 | 3.500 × 3.500 × 0.720; 0.720 high | Pass, +0.031 mm on the horizontal span |
| Pedestal | 2.959947 × 2.959947 × 1.990 | 0.720–2.710 | 2.960 × 2.960 × 1.990; base at 0.720, top at 2.710 | Pass, −0.053 mm on the horizontal span |
| Total monument | 5.500 highest point | 0.000–5.500 | 5.500 high | Pass, measured through the temporary armillary |
| Temporary globe | 1.880 × 1.880 × 1.880 | 3.140–5.020 | centre Z 4.080, diameter 1.880 | Pass, centre `(0, 0, 4.080)` |
| Temporary mosaic | 7.000 × 7.000 | 0.002–0.017 | 7.000 diameter | Pass |
| Human reference | 0.727 × 0.293 × 1.800 | 0.000–1.800 | 1.800 high | Pass |

The horizontal differences are edge-bevel results and remain well inside the 2 mm review tolerance. Stage 1.1 retained the Stage 1 bounds exactly; the correction rotated panel islands inside the existing octagonal envelope and did not alter the silhouette.

## Counts and material accounting

| Metric | Stage 1 baseline | Stage 1.1 | Delta |
| --- | --- | --- | --- |
| Total objects in file | 117 | 117 | 0 |
| Asset mesh objects | 46 | 46 | 0 |
| Foundation asset meshes | 13 | 13 | 0 |
| Pedestal asset meshes | 33 | 33 | 0 |
| Asset vertices | 40,088 | 40,088 | 0 |
| Asset triangles | 77,376 | 77,376 | 0 |
| Foundation triangles | 22,220 | 22,220 | 0 |
| Pedestal triangles | 55,156 | 55,156 | 0 |
| Asset materials | 6 | 6 | 0 |

The `.blend` contains **117 objects overall**, not 46. The 46 figure is the asset mesh count: 13 foundation meshes and 33 pedestal meshes. The remaining objects are the two origin empties, temporary armillary/globe/mosaic context, review cameras and lights, reference human, material board and hidden source collection. The file contains 17 material datablocks including review/context materials; **six** are used by the delivered asset.

## Panel correction checks

| Check | Result | Evidence |
| --- | --- | --- |
| Exactly eight indexed vertical faces | Pass | Teal, recessed and raised fields each cover four of the eight centres; all eight angles `22.5° + 45°k` are represented; 32 brass border islands group as 4 per face. |
| Exactly four decorated / four plain faces | Pass | Teal islands at 22.5°, 112.5°, 202.5°, 292.5°; plain recess + tablet pairs at 67.5°, 157.5°, 247.5°, 337.5°. |
| Full alternation, including closing seam | Pass | Sequence `D-P-D-P-D-P-D-P`; adjacent pairs 1-2, 2-3, 3-4, 4-5, 5-6, 6-7, 7-8 and 8-1 all alternate. |
| Decorated faces exactly 90° apart | Pass | Decorated face numbers 1, 3, 5, 7. |
| Emblems and bezels on correct faces | Pass | One emblem and one bezel on each of Faces 1, 3, 5 and 7; none on plain faces. |
| Plain faces carry no emblems or added symbols | Pass | Plain faces contain only the limestone recess, raised tablet and their fixed brass borders. |
| All eight ribs retained | Pass | 8 vertical ribs at 45°, 90°, …, 360°; 8 foot gussets. |
| Panel geometry preserved | Pass | Teal/recess islands: 0.452 × 0.006 m, radial 0.732972–0.738972 m, Z 1.245–2.095 m, 108 triangles / 56 vertices each. Raised tablets: 0.390 × 0.014 m, radial 0.738972–0.752972 m, Z 1.320–2.020 m, 108 triangles / 56 vertices each. All four copies of each template remain. |
| No duplicate or overlapping panel geometry | Pass | 0 exact duplicate world-space triangles across panel/emblem surfaces; 0 triangle-pair overlaps for teal↔recess, teal↔tablet and recess↔tablet. |
| No artifact-prone coplanar decorative front surfaces | Pass | 0 coplanar front-facing overlapping triangle pairs across the decorative objects, using world-space BVH pair tests plus plane and 2D-overlap filtering. |
| Foundation unchanged | Pass | All 13 foundation meshes match the Stage 1 mesh and world fingerprints; foundation bounds unchanged. |
| Non-panel pedestal unchanged | Pass | Frames, ribs, mouldings, bearing, core and all other non-panel pedestal meshes match Stage 1 fingerprints. |
| Emblem/bezel geometry unchanged | Pass | All 8 emblem/bezel meshes match their Stage 1 mesh fingerprints; only their world transforms moved to the decorated faces. |
| Counts, dimensions and bounds unchanged | Pass | Zero deltas for the counts above; foundation and pedestal bounds agree within 1e-6 m. |

The four teal islands were moved from the old 67.5°/112.5°/247.5°/292.5° positions to 22.5°/112.5°/202.5°/292.5°. The recessed and raised stone fields moved from 22.5°/157.5°/202.5°/337.5° to 67.5°/157.5°/247.5°/337.5°. The four emblem/bezel pairs moved with their teal fields. Frames and ribs were not moved.

## Mesh health

| Metric | Result |
| --- | --- |
| Asset meshes | 46 (13 foundation, 33 pedestal) |
| Triangles | 77,376 (22,220 foundation, 55,156 pedestal) |
| Vertices | 40,088 |
| Closed connected islands | 714 |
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

The 714 islands include the joined trim, ribs, bolts, emblems and bearing components. Closed, outward-facing islands and zero boundary/non-manifold edges make the meshes suitable for normal glTF export. UVs are packed inside 0–1 with non-zero area; they are suitable for future baking, although no textures are authored at this stage.

## Origins and attachments

| Item | Measured | Expected | Result |
| --- | --- | --- | --- |
| Foundation origin | `(0, 0, 0)` | `(0, 0, 0)` | Pass |
| Pedestal origin | `(0, 0, 0.720)` | `(0, 0, 0.720)` | Pass |
| Armillary context origin | `(0, 0, 2.650)` | `(0, 0, 2.650)` | Pass |
| Pedestal base − foundation top | 0.000000 m | 0.000 m seated | Pass |
| Bearing top − spindle base | 0.060000 m | 0.060 m recessed seat | Pass |
| Asset mesh parenting | 46/46 meshes on their origin empties | all | Pass |

No origin or attachment moved during the correction. The emblem objects were re-seated on the decorated faces with unchanged local mesh geometry and unchanged radial/Z attachment dimensions.

## Materials

Six asset materials, all using Principled shaders:

| Material | Palette role | Object users |
| --- | --- | --- |
| Limestone | warm limestone `#B7AD96` | 12 |
| Limestone recess | recessed limestone `#948B77` | 4 |
| Antique brass | accent `#B69A5D` | 30 |
| Aged bronze | structure `#63513B` | 26 |
| Meridian teal | accent `#173B40` | 2 |
| Bearing race | dark bearing surface `#24231F` | 2 |

Lapis `#193951` is confined to the temporary globe; basalt is confined to the temporary mosaic. No emission, rune, particle or magical-effect material is present. The shaders are procedural Blender materials; they have no baked texture set for runtime.

## Intersection checks

World-space BVH overlap counts are triangle-pair counts, not object counts.

| Pair | Triangle pairs | Interpretation |
| --- | --- | --- |
| Foundation ↔ pedestal | 176 | Intended coplanar seating contact at Z = 0.720 m. Both assemblies meet at the same plane; no geometry extends below the foundation top or above the pedestal base. |
| Pedestal ↔ armillary | 248 | Intended central spindle socket. The temporary spindle begins 0.060 m below the bearing top and occupies the hub bore; the visible collar sits above the hub. |
| Foundation ↔ mosaic | 0 | The mosaic’s octagonal opening clears the foundation; no intersection. |
| Pedestal ↔ mosaic | 0 | The pedestal is entirely above the mosaic. |
| Armillary ↔ mosaic | 0 | No contact. |

No unintended asset-to-context intersection was found. The foundation/pedestal contact is a seating condition, not a hidden overlap; the armillary socket is the blockout’s fixed attachment and remains temporary. The panel-field and coplanar-surface checks are reported separately above.

## Export readiness

- The `Meridian Nexus | Asset` scene contains only `01 | Foundation` and `02 | Pedestal`; review cameras, lights, board, human and temporary context are not in that scene.
- The asset scene is metric with unit scale 1.0.
- All asset objects have applied scale and no modifiers.
- All 46 meshes have UV0 inside 0–1 and at least one resolved material.
- The source contains no external image dependencies; the review materials are procedural.
- The compass medallion source collection is hidden and excluded from the asset scene.

### Temporary GLB export check (Stage 1, 2026-12-10)

A test export of the Stage 1 asset scene was inspected in a temporary `/tmp` file. It is **not** a delivered runtime asset. Geometry, normals and UV0 were clean; 46 meshes, 6 materials and 77,376 triangles exported. Appearance was not runtime-ready: flat base colors survived for Meridian teal and the bearing race, while limestone, limestone recess and antique brass fell back to white because their colors are node-driven. No GLB is delivered at Stage 1.1, and no baking or optimization was performed.

## Stage 1.1 review artifacts

- `review/stage1_1/01_full_monument.png` — full monument, original Stage 1 camera and lighting.
- `review/stage1_1/02_pedestal_close.png` — pedestal close-up, original Stage 1 camera and lighting.
- `review/stage1_1/03_orthographic_front.png` … `06_orthographic_left.png` — four orthographic elevations at 90° intervals.
- `review/stage1_1/07_face_contact_sheet.png` — eight labelled face elevations, 2496 × 1992.
- `review/stage1_1/08_before_after_pedestal.png` — Stage 1 / Stage 1.1 close-up, 2432 × 1306, identical camera, lighting and render settings.
- `review/stage1_1/faces/face_01.png` … `face_08.png` — individual 600 × 900 face renders.

All renders used Cycles CPU at 64 samples with OIDN denoising and AgX Medium High Contrast. The full and close views use the saved Stage 1 review cameras and lights; the comparison pairs Stage 1 `review/05_pedestal_close.png` with the Stage 1.1 close-up. The orthographic cameras and face cameras were temporary render-session objects; the `.blend` was not saved by the render script.

## Revision hashes

| Revision | SHA-256 of `.blend` | Size |
| --- | --- | --- |
| Stage 1, preserved | `bfd78b30134c61b81e06ecd1bc452e99f08b48bf993d82602e749625937fa8fb` | 1,670,089 bytes |
| Stage 1.1 | `50a8c46a0314b2e2dcb9356db511ae3f553f9ca66dbac058dbef72fee71da0b6` | 1,667,550 bytes |

The Stage 1 file was not saved or overwritten during Stage 1.1. Its hash and review artifacts identify the preserved baseline.

## Limits and open items

- Human visual acceptance of the corrected panel order, silhouette, ornament density and material response is pending. The renders are review lighting, not final hall lighting. Headless checks do not establish visual quality.
- The owner supplied an octagonal panel diagram and a “Final Concept” board in the review conversation; those review inputs are not stored in the repository. This report verifies the stated arrangement and implementation, not the full concept board.
- The temporary globe, rings, elemental bodies and mosaic are preserved for context only. Stage 2 is not started.
- The shaders are procedural and unbaked; runtime export appearance is not approved.
- Triangles are counted after applied bevels on the reusable compass medallions. The eight small medallions are the densest repeated element and can be decimated or swapped for a lower-LOD version if the final runtime budget requires it; no change was made at Stage 1.1.
- The BVH intersection check is a triangle-level test. It does not prove watertightness of the union of separate trim pieces or validate collision; those are separate concerns.

Stop at this point for human review. Preserve both source revisions and their render evidence.

## Created / modified files for Stage 1.1

Created:

- `assets/source/architecture/meridian_nexus/meridian_nexus_stage1_1.blend`
- `assets/source/architecture/meridian_nexus/check_meridian_nexus_stage1_1.py`
- `assets/source/architecture/meridian_nexus/render_review_stage1_1.py`
- `assets/source/architecture/meridian_nexus/review/stage1_1/stage1_baseline_geometry.json`
- `assets/source/architecture/meridian_nexus/review/stage1_1/qa_meridian_nexus_stage1_1.json`
- `assets/source/architecture/meridian_nexus/review/stage1_1/verification.md`
- `assets/source/architecture/meridian_nexus/review/stage1_1/01_full_monument.png`
- `assets/source/architecture/meridian_nexus/review/stage1_1/02_pedestal_close.png`
- `assets/source/architecture/meridian_nexus/review/stage1_1/03_orthographic_front.png`
- `assets/source/architecture/meridian_nexus/review/stage1_1/04_orthographic_right.png`
- `assets/source/architecture/meridian_nexus/review/stage1_1/05_orthographic_back.png`
- `assets/source/architecture/meridian_nexus/review/stage1_1/06_orthographic_left.png`
- `assets/source/architecture/meridian_nexus/review/stage1_1/07_face_contact_sheet.png`
- `assets/source/architecture/meridian_nexus/review/stage1_1/08_before_after_pedestal.png`
- `assets/source/architecture/meridian_nexus/review/stage1_1/faces/face_01.png` … `face_08.png`

Modified:

- `assets/source/architecture/meridian_nexus/README.md`
- `assets/source/architecture/README.md`
- `docs/production_status.md`
- `docs/art_direction.md`
- `docs/reviews/meridian_nexus/README.md`

Preserved unchanged:

- `assets/source/architecture/meridian_nexus/meridian_nexus_stage1.blend`
- `assets/source/architecture/meridian_nexus/check_meridian_nexus_stage1.py`
- `assets/source/architecture/meridian_nexus/render_review_stage1.py`
- `assets/source/architecture/meridian_nexus/review/verification.md`
- `assets/source/architecture/meridian_nexus/review/qa_meridian_nexus_stage1.json`
- `assets/source/architecture/meridian_nexus/review/01_full_monument.png` … `08_human_scale.png`
