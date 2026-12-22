# Meridian Nexus — Stage 2 globe refinement comparison

**Status: SUPERSEDED — the later Pass 2 Variant C was approved as the final celestial atlas (human, 2026-12-13). No C1/C2/C3 candidate is separately approved; this candidate set remains historical review evidence.**
**Date:** 2026-12-12
**Blender:** 5.3.1, Cycles CPU
**Approved source preserved:** `meridian_nexus_stage2.blend` at SHA-256 `d61f12b5379e0b91aebec4a4933c6026c46125bd566f9f009edebdf29023a17d` (unchanged)
**Approved lower source preserved:** `meridian_nexus_stage1_2.blend` at SHA-256 `5ddc181126341e2ccca27f46f2773cc40a8be8f3b0c7a6c088bbf4da6df315bd` (unchanged)

## 1. Scope

This pass refines only the Arcane Celestial Atlas on the globe body: the Meridian-blue mineral surface, the pale-gold constellation linework, the small stars, the subordinate graticule and the restrained secondary markings. It does not modify the approved Stage 2 geometry, origins, parenting, dimensions, brass band, polar fittings, armillary mechanism, lower assembly, review cameras, review lights or render settings. No Stage 3, GLB export, Godot integration, collision or production lighting work was performed.

The comparison isolates two variables by design:

- All three candidates share one refined surface (base colour field, roughness, metallic, normal, graticule).
- C1 preserves the approved Stage 2 artwork exactly. C2 and C3 replace the artwork only.

## 2. Candidates

| | C1 Smooth Surface | C2 Balanced Celestial Atlas | C3 Rich Celestial Atlas |
| --- | --- | --- | --- |
| Material | `MAT \| Globe \| Meridian Celestial Atlas \| C1 Smooth` | `... \| C2 Balanced` | `... \| C3 Rich` |
| Working copy | `meridian_nexus_stage2_refinement_c1_smooth.blend` | `meridian_nexus_stage2_refinement_c2_balanced.blend` | `meridian_nexus_stage2_refinement_c3_rich.blend` |
| Constellation source | `review/stage2_refinement/candidate_01_smooth/constellations.json` | `.../candidate_02_balanced/constellations.json` | `.../candidate_03_rich/constellations.json` |
| Groups | 8 (approved Stage 2 artwork) | 9 | 13 |
| Constellation stars | 56 | 62 | 79 |
| Connections | 59 | 57 | 70 |
| Isolated stars | 42 | 48 | 60 |
| Secondary markings | 0 | 7 | 11 |
| Groups within 70° of front | 2 (approved layout) | 5 | 5 |
| Minimum group-centre separation | 45.861° | 26.766° | 26.766° |
| Graticule strength | 0.30 | 0.24 | 0.23 |
| Line / star scale | 1.00 / 1.00 | 1.22 / 1.34 | 1.18 / 1.26 |
| Legacy Stage 2 artwork | Preserved | Replaced | Replaced |

C1 is the neutral baseline: same approved geometry and the same constellation/graticule mask as Stage 2, rendered on the refined surface. C2 adds five readable front groups plus four restrained side/back groups and seven small secondary markings. C3 keeps the C2 front composition and adds four small groups and four further markings, mostly on the sides and rear.

## 3. Shared refined surface

The same surface build was used for all three candidates (seed `161803`), so surface differences in the renders are only artwork differences.

| Measurement | Value |
| --- | --- |
| Palette | Deep meridian `#122737`, meridian blue `#224056`, muted azure `#446478`; line accents pale gold `#D6BE88` and starlight ivory `#E9E1CC` |
| Base-colour mean (sRGB 0–255) | C1 `[32.91, 63.95, 81.26]`, C2 `[32.63, 63.73, 81.19]`, C3 `[32.63, 63.75, 81.20]` |
| Base-colour standard deviation | C1 `[9.91, 7.19, 3.60]`, C2 `[8.51, 6.26, 3.12]`, C3 `[8.73, 6.40, 3.13]` |
| Body roughness | Mean 0.5361, range 0.527–0.545 |
| Normal strength | 9.0, low amplitude mineral detail only |
| Specular IOR Level | 0.13 |
| Coat | 0.0 |
| Static Emission Strength | 0.0 on every candidate |

The surface is a smooth polished mineral, not a painted planet: there are no cloud bands, broad mottling, hairline vein networks or plastic coat. The satin read comes from the 0.52–0.57 roughness band and low-amplitude normal detail. Tonal variation is deliberately only a few RGB counts at 4096 × 2048, so the sphere reads as deep blue with a soft satin falloff rather than a cloudy or noisy surface.

## 4. Artwork design

The atlas is fictional. Working shape labels in the authoring script are review notes only and are never baked as names, text or runes; no zodiac figures are used.

- **C1 — Smooth Surface:** the approved Stage 2 atlas copied unchanged. Eight groups, 56 stars, 59 connections, 42 isolated stars, no secondary markings, 45.861° minimum separation. Two groups sit in the front hemisphere; the rest read around the sides and rear. This preserves the Stage 2 constellation mask to an 8-bit mean absolute difference below 0.1.
- **C2 — Balanced Celestial Atlas:** five front groups (horned crown, winged vessel with raised wing, long-sweep vessel, hollow lyre, northern circlet) plus four smaller side/back groups (sundered sail, watcher's key, drowned bell, quiet anchor). Seven restrained secondary markings. Slightly thinner graticule and slightly larger lines/stars than C1 keep the figures legible at 5–15 m without filling the negative space.
- **C3 — Rich Celestial Atlas:** the C2 front composition plus four small groups (ember seed, north spire, little sickle, pilgrim's step) and four additional markings. The extra groups are distributed mostly to the sides and rear. Line and star scale sit between C1 and C2; graticule is the faintest of the three.

Coverage stays subordinate in all candidates:

| | C1 | C2 | C3 |
| --- | --- | --- | --- |
| Coordinate mask fraction | 0.017745 | 0.017745 | 0.017745 |
| Constellation line fraction | 0.005719 | 0.003459 | 0.003796 |
| Constellation star fraction | 0.002652 | 0.001571 | 0.001620 |
| Secondary marking fraction | 0.0 | 0.000446 | 0.000635 |
| Emission-mask fraction | 0.012586 | 0.007867 | 0.008507 |

C1 therefore carries slightly more total line coverage than C2/C3 because the approved Stage 2 figures are drawn with a narrower but more numerous line set; the rendered read remains delicate.

## 5. Texture delivery

Each candidate has five maps under `textures/stage2_refinement/<candidate_id>/`:

| Map | Resolution | Colour space |
| --- | --- | --- |
| `globe_basecolor.png` | 4096 × 2048 | sRGB |
| `globe_emission_mask.png` | 4096 × 2048 | sRGB |
| `globe_roughness.png` | 2048 × 1024 | Non-Color |
| `globe_metallic.png` | 2048 × 1024 | Non-Color |
| `globe_normal.png` | 2048 × 1024 | Non-Color |

Estimated uncompressed RGBA8 memory is 88.0 MiB per candidate. The emission mask is editable preparation only; every candidate material keeps static Emission Strength 0.0 and a linked Emission Color. PNG bytes per candidate: C1 1,442,949; C2 1,285,248; C3 1,351,096.

Seam RMS (adjacent-texel finite difference, 8-bit scale) and the package thresholds:

| Map | Threshold | C1 | C2 | C3 |
| --- | --- | --- | --- | --- |
| Base colour | < 3.0 | 0.6627 | 0.5318 | 0.5097 |
| Emission | < 0.5 | 0.1575 | 0.0000 | 0.0000 |
| Roughness | < 4.0 | 0.2989 | 0.2936 | 0.2936 |
| Metallic | < 0.5 | 0.0761 | 0.0000 | 0.0000 |
| Normal | < 15.0 | 5.9968 | 5.9947 | 5.9947 |

The seam is at +Y (the rear), inside the rear review frame, and no candidate shows a visible seam or UV stretch in the rendered views.

## 6. Review render method

All 30 images use the same saved review scene, lights and view transform, with only the globe body material switched between candidates.

- **Engine:** Cycles CPU, denoising, 48 samples, 1600 × 1600, 8-bit RGB PNG.
- **Colour:** AgX view transform, `AgX - Medium High Contrast`, exposure 0, gamma 1.
- **Cameras:** preserved `CAM | Three-quarter` and `CAM | Front orthographic` for the monument views; temporary review cameras for the isolated globe and distance views, removed after rendering. `GlobePivot` and all source geometry stay untouched.
- **Globe front / three-quarter / rear:** (0, −3.4, 4.08), (2.0, −2.8, 4.55) and (0, 3.4, 4.08), 55 mm, aimed at the sphere centre.
- **Constellation close-up:** 70 mm at 2.6 m from the surface, front-left (−8° longitude, 18° latitude).
- **Surface detail:** 95 mm at 1.65 m, upper-right (22°, 27°), no artwork in frame to isolate the mineral response.
- **Ground readability:** 16 mm at 5 m, 35 mm at 10 m and 50 mm at 15 m, vertical sensor fit, camera height 1.7 m. The 10 m and 15 m cameras aim at Z 3.25 m; the 5 m camera aims at Z 2.30 m so the near front bottom corner of the 3.5 m-wide plinth stays inside the 73.7° vertical field of view. The 5 m frames were re-rendered after the first full pass, then again after a Z 2.85 m aim still clipped that corner; the final Z 2.30 m set shows the complete foundation, both brass bands and the mosaic with margin.

Views delivered per candidate: full monument three-quarter, full monument front orthographic, isolated globe front/three-quarter/rear, constellation close-up, full monument at 5/10/15 m, and surface detail. Contact sheets: one 5 × 2 per candidate (700 px tiles), one large 5 × 2 per candidate (620 px tiles), one three-up comparison per view, one 3 × 10 all-candidate overview, and one flattened-atlas comparison.

The final 1600 × 1600 pass took 273.5 s for C1, 269.1 s for C2 and 268.7 s for C3 (ten frames each; slowest single frame 29.3 s) on CPU. These totals include the final 5 m re-renders.

## 7. Preservation and QA evidence

The refinement was built as separate working copies from the approved Stage 2 source; the source `.blend` files were never saved over.

`check_stage2_refinement.py` ran read-only against the master and all three standalone candidates: **34/34 checks each, 136/136 total, 0 failures** (`review/stage2_refinement/qa_stage2_refinement.json`).

`validate_stage2_refinement_package.py` re-ran against the final 1600 px set: **10/10 checks passed**, covering the 30 renders, 15 texture maps, 18 contact sheets, C1 artwork mask, approved-source hash, QA reports and final-render/source timestamps (`review/stage2_refinement/package_validation.json`).

Preservation evidence in every file:

- Approved Stage 2 and Stage 1.2 sources byte-for-byte unchanged at the hashes above.
- Review scene keeps 109 objects / 79 meshes; asset scene keeps 39 objects / 37 meshes / 59,104 triangles / 30,368 vertices.
- All four globe mesh hashes, vertex/polygon/triangle counts and UV layers match the approved Stage 2 QA baseline exactly.
- Globe body remains a 1.880 m diameter sphere on the 0.940 m radius at centre (0, 0, 4.080); band and polar fitting envelopes unchanged.
- `GlobePivot` remains at the sphere centre, parented to `Armillary | origin`, at rest rotation; an eight-angle temporary pivot study keeps the centre, surface radius and equator fixed and restores rotation to zero.
- Globe, band and both caps remain independent children of `GlobePivot` with unit scale and four unique mesh datablocks.
- All 104 preserved Stage 1.2 objects match the captured fingerprint (type, transform, parent, collections, materials, mesh hashes).
- All 17 approved Stage 1.2 material node-tree hashes match.
- Review cameras, lights and the saved render settings match the Stage 1.2 inspection record.
- All four globe meshes remain closed, outward-facing, non-manifold-free and free of degenerate faces.
- UV coverage remains full 0–1 with the +Y seam, no half-atlas faces and 316 seam loops.
- Band and caps intersect none of the preserved armillary parts. The only body overlaps are the historic spindle (720 triangle pairs) and the two polar covers (1120 / 1114 pairs), both intentional.
- The refined material is assigned only to the globe body; the other 78 meshes keep their approved materials.

Material checks on all three candidates: five linked texture maps with the correct relative path, resolution and colour space; `Specular IOR Level` 0.13; `Coat Weight` 0.0; `Emission Strength` 0.0; distinct image datablocks per candidate; stable `refinement_candidate_id` and fake users.

## 8. Intersections, seams, normals and artifacts

- **Intersections:** no new geometry was created, so the Stage 2 intersection result carries over: only the intentional spindle and polar-cover contacts; zero unintended mechanism overlaps.
- **UV seams / stretching:** full equirectangular coverage and maximum seam RMS 5.9968 (normal), below the 15.0 threshold; the seam is at the rear. No visible seam, stretch, pinching or text distortion in the front, three-quarter, rear or close-up renders.
- **Z-fighting:** none observed on the band, caps, fittings or surface at 1600 px. A 3× crop of the band edge shows a clean silhouette; the fine hammered texture reads as texture, not coplanarity.
- **Normals:** watertight outward meshes; no inverted shading or dark facets in any view.
- **Material artifacts:** no fireflies, no texture blur at the poles, no plastic coat highlight, no emission leak. The highlighted stars are pale-gold base colour plus lighting, not emission.
- **Lighting consistency:** identical lights, exposure and view transform across all 30 frames; differences between candidates are limited to artwork and the tiny base-colour mean shift caused by it.

## 9. Candidate differences

- **C1** is the most restrained and the only candidate that preserves the approved Stage 2 atlas exactly. The front reads quiet: two groups, extensive negative space, and the strongest graticule of the three. It answers "keep the approved artwork, fix the surface" without introducing a new composition.
- **C2** gives the front a deliberate five-group composition with clear separation and a balanced spread across the hemisphere. The larger stars and lines improve legibility at 5–15 m, and the seven small markings add astronomical texture without approaching a dense pattern. It reads as a finished atlas rather than a sparse diagram.
- **C3** keeps C2's front and adds four small groups and four more markings, mostly at the sides and rear. At full-monument distance the front is nearly identical to C2; the richer read appears mainly in the rear and three-quarter isolated views and in the close-up. It is the most varied around the sphere, at the cost of slightly more visual business and the faintest graticule.

## 10. Recommendation (not a selection)

**C2 Balanced Celestial Atlas is the strongest candidate for the intended 5–15 m first-person read.** It fixes the two weaknesses of the approved Stage 2 atlas — only two front groups and fine linework that thins at distance — while keeping generous negative space and a subordinate graticule. C1 remains the correct choice if the approved Stage 2 composition is considered final and only the surface refinement is wanted. C3 is a credible richer alternative, but most of its additional content sits away from the primary view, so it adds cost and visual noise without changing the front read as much as C2 changes it.

The later Pass 2 Variant C approval (2026-12-13) superseded this candidate selection; the recommendation and candidate set remain historical review evidence.

## 11. Limits and not established

- Human visual acceptance of the surface, artwork and candidate choice.
- Appearance under final hall lighting, in Godot, or on target GPU; all images use the preserved review lighting.
- Production export, texture baking, KTX2/downscale strategy, LOD, collision or animation.
- The 88.0 MiB figure assumes uncompressed RGBA8; runtime memory will differ.
- The five secondary-marking types were reviewed only at 1600 px; finer judgement needs the editor at full resolution.
- No GLB, Godot scene, gameplay, collision or global-lighting file was produced or changed.

## 12. Package contents

- `meridian_nexus_stage2_refinement.blend` — master working copy with all three candidate materials; C1 assigned by default.
- `meridian_nexus_stage2_refinement_c1_smooth.blend`, `..._c2_balanced.blend`, `..._c3_rich.blend` — standalone candidates.
- `textures/stage2_refinement/<candidate_id>/` — five maps per candidate.
- `review/stage2_refinement/<candidate_id>/` — constellation source, flattened atlas, flattened emission mask, annotated atlas, texture accounting.
- `review/stage2_refinement/renders/<candidate_id>/` — ten 1600 × 1600 renders per candidate.
- `review/stage2_refinement/contact_sheets/` — candidate sheets, per-view comparisons, overview and atlas comparison.
- `review/stage2_refinement/render_manifest.json`, `refinement_texture_summary.json`, `qa_stage2_refinement.json`, `package_validation.json`, `file_manifest.json`, `created_modified.md`.
- Build, authoring, render and QA scripts: `author_stage2_refinement_constellations.py`, `build_celestial_atlas_stage2_refinement.py`, `build_stage2_refinement_blend.py`, `render_review_stage2_refinement.py`, `check_stage2_refinement.py`, `validate_stage2_refinement_package.py`.

**Approval checkpoint:** select C1, C2 or C3, or request targeted revisions. Do not start Stage 3, export, integration or lighting work before that decision.
