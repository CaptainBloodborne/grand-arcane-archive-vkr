# Meridian Nexus — Stage 2 globe refinement Pass 2: celestial atlas density

**Status: APPROVED — Variant C — Maximum Acceptable Density (human decision, 2026-12-13) as the final celestial atlas. Variants A and B remain review evidence only. The globe refinement task is closed; no further density increase or variant generation is authorized.**
**Date:** 2026-12-13
**Blender:** 5.3.1, Cycles CPU
**Base:** Pass 1 Candidate C2 — Balanced Celestial Atlas, `review/stage2_refinement/candidate_02_balanced/constellations.json`
**Approved source preserved:** `meridian_nexus_stage2.blend` at SHA-256 `d61f12b5379e0b91aebec4a4933c6026c46125bd566f9f009edebdf29023a17d` (unchanged)
**Approved lower source preserved:** `meridian_nexus_stage1_2.blend` at SHA-256 `5ddc181126341e2ccca27f46f2773cc40a8be8f3b0c7a6c088bbf4da6df315bd` (unchanged)
**Approved artwork:** `meridian_nexus_stage2_refinement_pass2_c_maximum.blend` at SHA-256 `f417ca09cf7a9154f1da3585d34e1ec748f268f544e226232d51de4f812cc343`, 1,849,935 bytes, with the five maps under `textures/stage2_refinement_pass2/variant_c_maximum/` and the constellation source under `review/stage2_refinement_pass2/variant_c_maximum/constellations.json`.

## 1. Scope

Pass 2 refines only the constellation artwork on the approved globe body. Starting from Pass 1 Candidate C2, it adds small and medium constellation groups, an explicit three-level star hierarchy, restrained halos on the brightest stars, and supporting atlas marks (small asterisms, tiny clusters, short dotted or graduated arcs and circular markers).

It does not modify the approved Stage 2 geometry, origins, parenting, dimensions, brass band, polar fittings, armillary mechanism, pedestal, lower assembly, review cameras, review lights or render settings. It also preserves the Pass 1 C2 mineral surface: the same seed `161803`, palette, roughness band, metallic and normal maps and a subordinate graticule. The three variants render through one identical surface build, so the visible differences are artwork only.

Pass 2 built on C2 because it was the Pass 1 recommendation. The human approval of Variant C (2026-12-13) selects the final atlas and closes the pending A/B/C choice; the Pass 1 C1–C3 and Pass 2 A/B packages remain historical review evidence. The approval does not authorize Stage 3, export, Godot integration, collision or lighting work.

## 2. Variant series

The variants are deliberately nested: A's groups and marks are a subset of B, and B's of C. The design target was a legible atlas with 4–7 groups at every major viewing angle, measured by group centres within 70° of the view direction, without turning the globe into a crowded star chart.

| Measurement | Variant A — Moderate Enrichment | Variant B — Recommended Balance | Variant C — Maximum Acceptable Density |
| --- | ---: | ---: | ---: |
| Constellation groups | 15 (9 C2 + 6 new) | 17 (9 C2 + 8 new) | 19 (9 C2 + 10 new) |
| Constellation stars | 96 | 107 | 117 |
| Connections | 91 | 102 | 112 |
| Isolated stars | 48 | 52 | 56 |
| Annotations | 10 | 14 | 18 |
| Supporting detail marks | 5 | 9 | 13 |
| Front groups | 5 | 6 | 7 |
| Minimum group-centre separation | 26.766° | 26.766° | 26.414° |

Every new group contains 5–6 stars, one ringed primary star and a single connected figure. Groups are spread across both hemispheres rather than concentrated in front, and generated lone stars were excluded within 6° of the ±180° texture seam. A and B share the largest separation; C tightens only slightly to 26.414°, still well above the 25° limit.

Groups per major viewing angle, computed from group centres within 70°:

| View | A | B | C |
| --- | ---: | ---: | ---: |
| Front | 5 | 6 | 7 |
| Right three-quarter | 5 | 6 | 7 |
| Right | 5 | 5 | 6 |
| Rear | 6 | 6 | 6 |
| Left | 5 | 6 | 6 |
| Left three-quarter | 5 | 7 | 7 |

The 5 m comparison (`comparison_5m_with_c2.png`) shows the practical effect of the hierarchy change against Pass 1 C2: star points and the three leading figures stay resolved at gameplay distance, while the composition remains sparse enough to read as a monument rather than a chart.

## 3. Star hierarchy and readability

Pass 2 introduces an explicit `class` field on every star, with optional `glow` on primaries. Pass 1 C2 star sizes are multiplied by 1.44 in the atlas build so that lone stars survive the 5–15 m viewing distances; the C2 group positions, sizes, tones, rings and connections themselves are preserved exactly.

| Class | Group star count A / B / C | Size range (px) | Role |
| --- | ---: | ---: | --- |
| Primary | 13 / 15 / 17 | 9.0–11.0 | Ringed group anchor with a restrained halo |
| Secondary | 41 / 44 / 47 | 6.0–8.5 | Figure joints and bright members |
| Background | 42 / 48 / 53 | 3.0–5.5 | Faint members and field texture |

All primaries carry the halo; no secondary or background star does. Isolated stars are predominantly background (29 / 32 / 38) with a small secondary set and one or two primaries; at most two isolated stars per variant carry a glow. The three `halo` annotations are separate, low-opacity atlas marks on additional selected stars and are not baked into the star sprite. This is the only glow in the material; base-colour stars remain lit by scene light and the emission mask is not used for static glow.

## 4. Supporting detail

| Annotation type | A | B | C |
| --- | ---: | ---: | ---: |
| Halo marks | 3 | 3 | 3 |
| Dotted arcs | 3 | 4 | 5 |
| Graduated arcs | 2 | 2 | 2 |
| Pairs | 0 | 1 | 2 |
| Clusters | 1 | 2 | 3 |
| Circles | 1 | 2 | 3 |

All support marks are drawn at or below 0.5 opacity and remain subordinate to constellations. The small asterisms and clusters sit in the negative space between groups; circles and arcs act as atlas notation rather than readable text. No names, lore or zodiac figures are baked.

## 5. Surface and texture delivery

The Pass 1 C2 surface is reused unchanged: mineral seed `161803`, deep meridian `#122737`, meridian blue `#224056`, muted azure `#446478`, pale gold `#D6BE88`, starlight ivory `#E9E1CC`; roughness mean 0.5361 (range 0.527–0.545), normal strength 9.0, specular IOR level 0.13, coat 0.0, static emission strength 0.0.

Coverage remains subordinate; the growth from A to C is visible in the line, star, glow and emission fractions but stays far from a dense chart:

| Metric | A | B | C |
| --- | ---: | ---: | ---: |
| Coordinate mask fraction | 0.017745 | 0.017745 | 0.017745 |
| Constellation line fraction | 0.005500 | 0.006208 | 0.006830 |
| Constellation star fraction | 0.006975 | 0.007792 | 0.008820 |
| Ring fraction | 0.000640 | 0.000720 | 0.000810 |
| Glow fraction | 0.014120 | 0.015930 | 0.018320 |
| Annotation fraction | 0.000550 | 0.000640 | 0.000730 |
| Emission fraction | 0.023610 | 0.026250 | 0.029206 |

Each variant ships five maps under `textures/stage2_refinement_pass2/<variant_id>/`:

| Map | Resolution | Colour space |
| --- | --- | --- |
| `globe_basecolor.png` | 4096 × 2048 | sRGB |
| `globe_emission_mask.png` | 4096 × 2048 | sRGB |
| `globe_roughness.png` | 2048 × 1024 | Non-Color |
| `globe_metallic.png` | 2048 × 1024 | Non-Color |
| `globe_normal.png` | 2048 × 1024 | Non-Color |

Estimated uncompressed RGBA8 memory is 88.0 MiB per variant. PNG bytes per variant: A 1,624,895; B 1,707,097; C 1,802,333.

Seam RMS (adjacent-texel finite difference, 8-bit scale) stays inside the Pass 1 thresholds:

| Map | Threshold | A | B | C |
| --- | ---: | ---: | ---: | ---: |
| Base colour | < 3.0 | 0.5318 | 0.5208 | 0.5097 |
| Emission | < 0.5 | 0.0000 | 0.0000 | 0.0000 |
| Roughness | < 4.0 | 0.2936 | 0.2936 | 0.2936 |
| Metallic | < 0.5 | 0.0000 | 0.0000 | 0.0000 |
| Normal | < 15.0 | 5.9947 | 5.9947 | 5.9947 |

The seam sits at the rear and shows no visible discontinuity in the rear renders.

## 6. Review render method

All 24 square images use the same saved review scene, lights, exposure and view transform, with only the globe body material switched between variants.

- **Engine:** Cycles CPU, denoising, 48 samples, 1600 × 1600, 8-bit RGB PNG.
- **Colour:** AgX view transform, `AgX - Medium High Contrast`, exposure 0, gamma 1.
- **Views:** full monument three-quarter, full monument front orthographic, isolated globe front, three-quarter, rear, atlas-detail close-up, full monument at 5 m, and isolated globe left three-quarter.
- **Atlas detail:** 60 mm at 2.5 m from the surface at longitude −25°, latitude +25°, chosen after a 700 px framing test.
- **Flattened atlas:** 4096 × 2048 copy of each variant's authored map, one per variant.
- **Contact sheets:** one 4 × 2 sheet and one large 4 × 2 sheet per variant, one three-variant comparison per view, an all-variant overview, an atlas comparison and a 5 m comparison against Pass 1 C2.

The final pass rendered all 24 square frames in one run from the master working copy. Totals were 212.9 s for A, 209.0 s for B and 207.2 s for C (eight frames each); the slowest single frame was 27.75 s on CPU.

## 7. QA and package verification

`check_stage2_refinement_pass2.py` ran read-only against the master and all three standalone variants: **36/36 checks each, 144/144 total, 0 failures**. It verifies the approved Stage 2 and Stage 1.2 source hashes, the 109-object review scene and 37-mesh asset scene, all four globe mesh hashes, the 1.880 m diameter and sphere radius, band and fitting envelopes, `GlobePivot`, the 104 preserved Stage 1.2 objects and 17 material node trees, cameras, lights and render settings, the construction manifest, texture accounting, seam RMS, coverage limits, the C2 base groups, the nested A → B → C series, 4–7 groups per view, the star hierarchy, support-mark limits and zero static emission.

`validate_stage2_refinement_pass2_package.py` re-ran against the final set: **11/11 checks passed**, covering the render manifest, 24 square renders plus three flattened atlas copies, 15 texture maps, 17 contact sheets, the three variant sources and C2 preservation, the approved-source hash, final-render timestamps and the four QA reports (`review/stage2_refinement_pass2/package_validation.json`, `file_manifest.json`, `created_modified.md`). The package inventory contains 92 files.

Preservation evidence carried through every Pass 2 file:

- Approved Stage 2 and Stage 1.2 sources byte-for-byte unchanged at the hashes above.
- Review scene keeps 109 objects / 79 meshes; asset scene keeps 39 objects / 37 meshes / 59,104 triangles / 30,368 vertices.
- All four globe mesh hashes, counts and UV layers match the approved Stage 2 baseline.
- Globe body remains 1.880 m diameter on the 0.940 m radius at centre `(0, 0, 4.080)`; band and polar envelopes unchanged.
- `GlobePivot` remains at the sphere centre, parented to `Armillary | origin`, at rest rotation.
- All 104 preserved Stage 1.2 objects match the captured fingerprint; all 17 approved material node trees match.
- The refined material is assigned only to the globe body; the other 78 meshes keep their approved materials.
- Band and caps intersect none of the preserved armillary parts beyond the historic intentional spindle and polar-cover contacts.
- The three Pass 2 materials keep `Emission Strength` 0.0, specular IOR 0.13, coat 0.0, five linked maps at the authored resolutions and stable variant ids.

## 8. Variant differences

- **Variant A — Moderate Enrichment** adds the six smallest new groups and five support marks mostly distributed to the sides and rear. The front composition remains C2's five groups; the improvement over C2 is star visibility, halo hierarchy and a little extra atlas texture. It is the safest option for preserving the approved C2 read.
- **Variant B — Recommended Balance** adds two more groups and four marks: a small western seal in the left equatorial field and a compact polar crown, bringing the front to six groups and the left three-quarter to seven. At 5 m the extra figures are just audible without competing with the monument silhouette. It is the intended balance between "no longer empty" and "still elegant".
- **Variant C — Maximum Acceptable Density** adds two more groups and four marks: an eastern helm near the right equator, a low southern lamp and a brighter isolated primary in the left-rear field, plus small markings near the lower edge. It reaches seven front groups and seven at both three-quarter angles. It is still airy by star-chart standards, but it is the most content-rich and the one where support marks begin to be noticeable at distance.

Different angles reveal different compositions in all three variants: the front is dominated by the C2 crown and vessel figures, the left three-quarter by the new bow and kite forms, the rear by the older sail/anchor figures plus the new small groups, and the right by a separate set. No single angle shows the whole atlas.

## 9. Decision

**Variant C — Maximum Acceptable Density was selected and approved by the human on 2026-12-13 as the final celestial atlas.** The package's earlier recommendation of Variant B is retained as historical review input only. The approval resolves the A/B/C choice in favour of the densest variant: 19 groups, 117 constellation stars, 112 connections, 56 isolated stars, 18 annotations and 13 supporting marks, with seven front groups and 4–7 group centres at every cardinal/three-quarter view. Variant C is frozen; no further density increase or variant generation is authorized. Variants A and B remain preserved review evidence.

## 10. Limits and not established

- Human visual acceptance of the density, star hierarchy and variant choice is resolved by the 2026-12-13 Variant C approval; no further Blender globe experiment is authorized.
- Appearance under final hall lighting, in Godot, or on target GPU; all images use the preserved review lighting.
- Production export, texture baking, KTX2/downscale strategy, LOD, collision or animation.
- The 88.0 MiB figure assumes uncompressed RGBA8; runtime memory will differ.
- The 5 m frames are a framing test of the monument view, not a first-person gameplay capture.
- The 4–7 groups-per-view figure is a composition measure (group centres within 70°), not a guarantee that every figure reads fully at the silhouette. Groups near the limb are foreshortened; the rear view shows fewer fully drawn figures than its cap count.
- No GLB, Godot scene, gameplay, collision or global-lighting file was produced or changed.

## 11. Package contents

- `meridian_nexus_stage2_refinement_pass2.blend` — master working copy with all three variant materials; Variant B is assigned by default only for review convenience. The approved artwork is the standalone `meridian_nexus_stage2_refinement_pass2_c_maximum.blend` with the C texture set.
- `meridian_nexus_stage2_refinement_pass2_a_moderate.blend`, `..._b_balanced.blend`, `..._c_maximum.blend` — standalone variants.
- `textures/stage2_refinement_pass2/<variant_id>/` — five maps per variant.
- `review/stage2_refinement_pass2/<variant_id>/` — constellation source, flattened atlas, flattened emission mask, annotated atlas, texture accounting.
- `review/stage2_refinement_pass2/renders/<variant_id>/` — eight 1600 × 1600 renders and one flattened atlas per variant.
- `review/stage2_refinement_pass2/contact_sheets/` — variant sheets, per-view comparisons, overview, atlas comparison and 5 m C2 comparison.
- `review/stage2_refinement_pass2/render_manifest.json`, `refinement_pass2_texture_summary.json`, `qa/*.json`, `package_validation.json`, `file_manifest.json`, `created_modified.md`.
- Authoring, build, render, QA and validation scripts: `author_stage2_refinement_pass2_constellations.py`, `build_celestial_atlas_stage2_refinement_pass2.py`, `build_stage2_refinement_pass2_blend.py`, `render_review_stage2_refinement_pass2.py`, `check_stage2_refinement_pass2.py`, `validate_stage2_refinement_pass2_package.py`.

**Approval checkpoint:** closed — Variant C approved as the final celestial atlas on 2026-12-13. Preserve the C blend, C texture set and review evidence; no further density, variant, material, emission, lighting or texture experiment is authorized. Stage 3 production integration (GLB export, material conversion, Godot import, hall placement, collision and lighting/readability validation) has not started and requires an explicit human brief and authorization.
