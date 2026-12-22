# Meridian Nexus Stage 2 — Created and Modified Inventory

Date: 2026-12-12

All work is uncommitted. This list records the Stage 2 revision and its evidence; it does not authorize production integration, GLB export, material conversion or Stage 3.

## Revision hashes

| Revision | SHA-256 | State |
| --- | --- | --- |
| `meridian_nexus_stage1.blend` | `bfd78b30134c61b81e06ecd1bc452e99f08b48bf993d82602e749625937fa8fb` | Preserved unchanged |
| `meridian_nexus_stage1_1.blend` | `50a8c46a0314b2e2dcb9356db511ae3f553f9ca66dbac058dbef72fee71da0b6` | Preserved unchanged |
| `meridian_nexus_stage1_2.blend` | `5ddc181126341e2ccca27f46f2773cc40a8be8f3b0c7a6c088bbf4da6df315bd` | Approved baseline; preserved unchanged |
| `meridian_nexus_stage2.blend` | `d61f12b5379e0b91aebec4a4933c6026c46125bd566f9f009edebdf29023a17d` | New Stage 2 candidate; 1,785,660 bytes |

## Added — source and tooling

- `meridian_nexus_stage2.blend`
- `build_meridian_nexus_stage2.py`
- `author_constellations_stage2.py`
- `build_celestial_atlas_stage2.py`
- `check_meridian_nexus_stage2.py`
- `capture_meridian_nexus_stage2_accounting.py`
- `render_review_stage2.py`

## Added — textures

- `textures/stage2/globe_basecolor.png` — 4096 × 2048, sRGB
- `textures/stage2/globe_emission_mask.png` — 4096 × 2048, sRGB
- `textures/stage2/globe_roughness.png` — 2048 × 1024, Non-Color
- `textures/stage2/globe_metallic.png` — 2048 × 1024, Non-Color
- `textures/stage2/globe_normal.png` — 2048 × 1024, Non-Color

## Added — review data

- `review/stage2/constellations.json` — editable eight-group source
- `review/stage2/texture_accounting.json` — atlas hashes, coverage, seams, palette and texel density
- `review/stage2/stage2_build.json` — build evidence and 37 checks
- `review/stage2/qa_meridian_nexus_stage2.json` — 56-check read-only QA
- `review/stage2/stage2_accounting.json` — per-object geometry, materials and texture memory
- `review/stage2/stage1_2_fingerprint.json` — immutable Stage 1.2 preservation fingerprint
- `review/stage2/stage1_2_inspection.json` — preserved camera, light and render inspection
- `review/stage2/pre_modelling_report.md` — historical pre-modelling report
- `review/stage2/verification.md` — technical verification and render inspection
- `review/stage2/created_modified.md` — this inventory

## Added — review images

- `review/stage2/renders/01_full_monument.png` … `30_atlas_annotated.png`, including `12b` and `15b` lighting diagnostics
- `review/stage2/renders/pivot/pivot_000.png` … `pivot_315.png` — eight-frame pivot study
- `review/stage2/reference/stage1_2_full_monument.png`
- `review/stage2/reference/stage1_2_isolated_globe.png`
- `review/stage2/contact_sheets/contact_sheet_globe.png`
- `review/stage2/contact_sheets/contact_sheet_details.png`
- `review/stage2/contact_sheets/contact_sheet_distance.png`
- `review/stage2/contact_sheets/contact_sheet_overview.png`
- `review/stage2/contact_sheets/contact_sheet_south_diagnostic.png`
- `review/stage2/contact_sheets/contact_sheet_pivot.png`
- `review/stage2/contact_sheets/stage1_2_vs_stage2_comparison.png`
- `review/stage2/contact_sheets/comparison_full_monument.png` and `comparison_isolated_globe.png` — intermediate comparison compositions
- `review/stage2/contact_sheets/pivot_study_360.gif`
- `review/stage2/atlas_annotated.png`
- `review/stage2/flattened_atlas.png`
- `review/stage2/flattened_emission_mask.png`

## Modified documentation

- `assets/source/architecture/meridian_nexus/README.md`
- `assets/source/architecture/README.md`
- `docs/production_status.md`
- `docs/reviews/meridian_nexus/README.md`

## Removed from the Stage 1.2 review scene

- `Armillary | Celestial globe (temporary)` — 1,986 vertices / 3,968 triangles
- `Armillary | Globe equator` — 512 vertices / 1,024 triangles
- `Armillary | Pole cap` — 192 vertices / 380 triangles
- `Armillary | Pole cap.001` — 192 vertices / 380 triangles

These four placeholders are replaced by the four Stage 2 globe meshes under `GlobePivot`. No other object was removed.

## Preserved unchanged

- All 104 non-placeholder Stage 1.2 objects, including the entire foundation, pedestal, spindle, collars, armillary rings, ecliptic, elemental bodies and sockets, mosaic, review cameras, review lights, material board, human reference and hidden source collection.
- All 17 pre-existing material definitions, including `MN | Antique brass`, `MN | Aged bronze`, `CTX | Lapis` and the six shared asset materials.
- The 39-object / 37-mesh Stage 1.2 asset scene, its 59,104 triangles and 30,368 vertices.
- The monument envelope, foundation and pedestal dimensions, 0.060 m spindle seat and the review render settings (`1200 × 1200`, 48 samples, Cycles CPU, AgX Medium High Contrast).
- The Stage 1, Stage 1.1 and Stage 1.2 `.blend` files and their review evidence.

## Not created or changed

- No Godot scene, script, gameplay rule, classification, collision or global lighting change.
- No GLB, texture bake, material conversion, LOD or production integration.
- No Stage 3 work.
