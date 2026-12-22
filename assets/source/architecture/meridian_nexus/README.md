# Meridian Nexus — Stage 2 celestial globe on the approved Stage 1.2 lower assembly

**Decision state (2026-12-13):**
- **Concept and palette: APPROVED** — a monumental celestial orrery, octagonal limestone foundation, ceremonial stone-and-bronze pedestal and restrained brass and teal. The owner also supplied an octagonal panel diagram and a “Final Concept” board in the review conversation; those review inputs are not stored in this repository.
- **Stage 1.2 lower assembly: APPROVED** — the refined foundation is the accepted lower-assembly baseline, and the strict four-decorated / four-plain pedestal panel alternation is approved. Stage 1.2 is implemented in `meridian_nexus_stage1_2.blend`.
- **Celestial globe direction and palette: APPROVED** — an original Arcane Celestial Atlas rather than a planet, generic orb or reactor; Meridian blue `#365B70` is approved for this globe only and supersedes lapis there. The atlas uses golden constellations, ivory/gold accents, a subordinate graticule and restrained brass fittings, with no permanent names, lore or recognizable zodiac.
- **Stage 2 celestial globe: IMPLEMENTED** in editable Blender source `meridian_nexus_stage2.blend`. All 37 build checks and 56 read-only QA checks pass, and the review render set is complete.
- **Stage 2 globe refinement Pass 2: APPROVED — Variant C — Maximum Acceptable Density** (human, 2026-12-13) as the final celestial atlas, closing the globe refinement task. The approved artwork is the standalone `meridian_nexus_stage2_refinement_pass2_c_maximum.blend` (1,849,935 bytes, SHA-256 `f417ca09cf7a9154f1da3585d34e1ec748f268f544e226232d51de4f812cc343`) with the five-map texture set in `textures/stage2_refinement_pass2/variant_c_maximum/` and the constellation source in `review/stage2_refinement_pass2/variant_c_maximum/constellations.json`. 36/36 read-only QA checks pass on C, 144/144 across the full Pass 2 set and 11/11 package checks pass. Variants A and B remain review evidence only. The 19-group composition is frozen; no further density increase or variant generation is authorized, and star visibility is deferred to evaluation in the actual Godot environment rather than further Blender material, emission, lighting or texture experiments.
- **Final Stage 1 visual acceptance: PENDING human review.** The Stage 2 globe artwork is approved through Pass 2 Variant C. Stage 3 GLB export, material conversion, collision and isolated Godot preview were subsequently implemented and technically verified; final human visual acceptance of that preview is pending, and no production scene, gameplay, global lighting or environment change has been made. See [Stage 3 runtime package](#stage-3-runtime-package-isolated-preview-approved-source-unchanged).

## Sources

| Purpose | Path |
| --- | --- |
| Editable Stage 2 source | `meridian_nexus_stage2.blend` — scenes `Meridian Nexus | Review` and `Meridian Nexus | Asset` |
| Stage 2 reproducible build script | `build_meridian_nexus_stage2.py` |
| Stage 2 editable constellation source | [`review/stage2/constellations.json`](review/stage2/constellations.json) |
| Stage 2 atlas generator | `build_celestial_atlas_stage2.py` |
| Stage 2 constellation authoring script | `author_constellations_stage2.py` |
| Stage 2 geometry and export-readiness check | `check_meridian_nexus_stage2.py` |
| Stage 2 read-only accounting capture | `capture_meridian_nexus_stage2_accounting.py` |
| Stage 2 review render script | `render_review_stage2.py` |
| Stage 2 PBR texture set | `textures/stage2/` — base colour, emission mask, roughness, metallic and normal |
| Stage 2 review images, QA and data | `review/stage2/` — see [Stage 2 review set](#stage-2-review-set) |
| Stage 2 verification report | [`review/stage2/verification.md`](review/stage2/verification.md) |
| Stage 2 created/modified inventory | [`review/stage2/created_modified.md`](review/stage2/created_modified.md) |
| Stage 2 build evidence | [`review/stage2/stage2_build.json`](review/stage2/stage2_build.json) |
| Stage 2 machine-readable QA | [`review/stage2/qa_meridian_nexus_stage2.json`](review/stage2/qa_meridian_nexus_stage2.json) |
| Stage 2 per-object and texture accounting | [`review/stage2/stage2_accounting.json`](review/stage2/stage2_accounting.json) |
| Stage 1.2 preservation fingerprints | [`review/stage2/stage1_2_fingerprint.json`](review/stage2/stage1_2_fingerprint.json) and [`review/stage2/stage1_2_inspection.json`](review/stage2/stage1_2_inspection.json) |
| Stage 2 refinement master working copy | `meridian_nexus_stage2_refinement.blend` |
| Stage 2 refinement candidates | `meridian_nexus_stage2_refinement_c1_smooth.blend`, `meridian_nexus_stage2_refinement_c2_balanced.blend`, `meridian_nexus_stage2_refinement_c3_rich.blend` |
| Refinement constellation authoring | `author_stage2_refinement_constellations.py` |
| Refinement atlas generator | `build_celestial_atlas_stage2_refinement.py` |
| Refinement working-copy builder | `build_stage2_refinement_blend.py` |
| Refinement review render script | `render_review_stage2_refinement.py` |
| Refinement read-only QA | `check_stage2_refinement.py` |
| Refinement package validator | `validate_stage2_refinement_package.py` |
| Refinement PBR texture sets | `textures/stage2_refinement/` — five maps per candidate |
| Refinement review images, QA and data | `review/stage2_refinement/` — see [Stage 2 refinement review set](#stage-2-refinement-review-set-historical-superseded-by-approved-pass-2-variant-c) |
| Refinement technical report | [`review/stage2_refinement/TECHNICAL_REPORT.md`](review/stage2_refinement/TECHNICAL_REPORT.md) |
| Refinement created/modified inventory | [`review/stage2_refinement/created_modified.md`](review/stage2_refinement/created_modified.md) |
| Pass 2 master working copy | `meridian_nexus_stage2_refinement_pass2.blend` |
| Pass 2 variants | `meridian_nexus_stage2_refinement_pass2_a_moderate.blend`, `meridian_nexus_stage2_refinement_pass2_b_balanced.blend`, `meridian_nexus_stage2_refinement_pass2_c_maximum.blend` |
| Pass 2 constellation authoring | `author_stage2_refinement_pass2_constellations.py` |
| Pass 2 atlas generator | `build_celestial_atlas_stage2_refinement_pass2.py` |
| Pass 2 working-copy builder | `build_stage2_refinement_pass2_blend.py` |
| Pass 2 review render script | `render_review_stage2_refinement_pass2.py` |
| Pass 2 read-only QA | `check_stage2_refinement_pass2.py` |
| Pass 2 package validator | `validate_stage2_refinement_pass2_package.py` |
| Pass 2 PBR texture sets | `textures/stage2_refinement_pass2/` — five maps per variant |
| Pass 2 review images, QA and data | `review/stage2_refinement_pass2/` — see [Pass 2 review set](#stage-2-globe-refinement-pass-2-review-set-variant-c-approved) |
| Pass 2 technical report | [`review/stage2_refinement_pass2/TECHNICAL_REPORT.md`](review/stage2_refinement_pass2/TECHNICAL_REPORT.md) |
| Pass 2 created/modified inventory | [`review/stage2_refinement_pass2/created_modified.md`](review/stage2_refinement_pass2/created_modified.md) |
| Editable Stage 1.2 source, preserved | `meridian_nexus_stage1_2.blend` — scenes `Meridian Nexus | Review` and `Meridian Nexus | Asset` |
| Stage 1.1 source, preserved | `meridian_nexus_stage1_1.blend` |
| Original Stage 1 source, preserved | `meridian_nexus_stage1.blend` |
| Stage 1.2 reproducible build script | `build_meridian_nexus_stage1_2.py` |
| Stage 1.2 baseline capture script | `capture_meridian_nexus_stage1_2_baseline.py` |
| Stage 1.2 geometry and export-readiness check | `check_meridian_nexus_stage1_2.py` |
| Stage 1.2 review render script | `render_review_stage1_2.py` |
| Stage 1.2 review images and QA data | `review/stage1_2/` — see [Stage 1.2 review set](#stage-12-review-set) |
| Stage 1.2 geometry verification report | [`review/stage1_2/verification.md`](review/stage1_2/verification.md) |
| Stage 1.1 baseline geometry fingerprint | [`review/stage1_2/stage1_1_baseline_geometry.json`](review/stage1_2/stage1_1_baseline_geometry.json) |
| Stage 1.2 build evidence | [`review/stage1_2/stage1_2_build.json`](review/stage1_2/stage1_2_build.json) |
| Stage 1.2 per-object mesh/material accounting | [`review/stage1_2/stage1_2_accounting.json`](review/stage1_2/stage1_2_accounting.json) |
| Stage 1.1 verification report, preserved | [`review/stage1_1/verification.md`](review/stage1_1/verification.md) |
| Historical Stage 1 verification report | [`review/verification.md`](review/verification.md) |
| Fixed geometry/scale authority | [`staging/environment/nexus/meridian_nexus.tscn`](../../../../staging/environment/nexus/meridian_nexus.tscn) — the Godot blockout remains the authority |
| Stage 0 clearance study | [`docs/reviews/meridian_nexus/README.md`](../../../../docs/reviews/meridian_nexus/README.md) |

The temporary armillary, mosaic and reference geometry are review context carried over from the blockout. For Stage 1.2 they were not deliverables and did not authorize the final celestial globe, rings, elemental bodies, mosaic, animation or effects. Stage 2 now replaces the temporary globe only; the preserved rings, elemental bodies and mosaic remain context and are not Stage 2 deliverables.

## Foundation refinement summary

Nine separate applied ornament objects were removed from `01 | Foundation`: four compass reliefs, the compass recess backings, bronze plaques, brass panel borders, raised panel tablets and recessed panels. The plinth’s eight built-in recesses were part of its closed mesh, so their cavity faces were removed and each opening was capped with a smooth triangle fan flush at the existing face plane. No replacement symbol, inscription, plaque, border, enamel field or decorative panel was added.

The foundation now contains four meshes — octagonal plinth, brass cornice band, brass lower band and top bronze keys — plus its origin empty. All eight faces read as continuous limestone with the existing stepped mouldings; both brass bands remain continuous; all eight bronze keys remain at 45° intervals. The foundation keeps its 3.500 m vertex-to-vertex footprint, 0.720 m height, flat-to-flat width, origin and seating plane.

Actual reduction: **18,272 triangles and 9,720 vertices**. The nine ornaments account for 16,560 triangles; closing the plinth recesses and fitting the flush caps removed a further 1,712. The four compass reliefs alone were 12,016 triangles.

## Pedestal face indexing

Plan view, looking down +Z: +X is right, +Y is back/up, −Y is front. The octagon has eight vertical faces centred at azimuths `22.5° + 45°k`. Structural bronze ribs sit on the `0°/45°/90°…` divisions between faces, so the front (−Y, 270°) is a rib between Face 6 and Face 7, not a face centre.

| Face | Outward normal azimuth | Treatment | Components |
| --- | --- | --- | --- |
| 1 | 22.5° | Decorated | Meridian teal field, brass border, bronze bezel, brass meridian emblem |
| 2 | 67.5° | Plain | Limestone recess and raised limestone tablet |
| 3 | 112.5° | Decorated | Teal field, brass border, bezel and emblem |
| 4 | 157.5° | Plain | Limestone recess and raised tablet |
| 5 | 202.5° | Decorated | Teal field, brass border, bezel and emblem |
| 6 | 247.5° | Plain | Limestone recess and raised tablet |
| 7 | 292.5° | Decorated | Teal field, brass border, bezel and emblem |
| 8 | 337.5° | Plain | Limestone recess and raised tablet |

Faces are numbered counter-clockwise. Decorated faces are 1, 3, 5 and 7; plain faces are 2, 4, 6 and 8. The closing seam between Face 8 and Face 1 remains plain-to-decorated, so no decorated faces are adjacent.

## Measured asset geometry

Blender convention: metres, +X across, +Z up, −Y toward the room front. Godot Y elevation maps to Blender Z.

| Assembly | Width × depth × height (m) | Elevation Z (m) | Asset meshes | Triangles | Materials |
| --- | --- | --- | --- | --- | --- |
| Foundation | 3.500031 × 3.500031 × 0.720 | 0.000–0.720 | 4 | 3,948 | 3 |
| Pedestal | 2.959947 × 2.959947 × 1.990 | 0.720–2.710 | 33 | 55,156 | 6 |
| **Stage 1.2 total** | **3.500031 × 3.500031 footprint; 2.710 high** | **0.000–2.710** | **37** | **59,104** | **6** |

The foundation uses limestone, antique brass and aged bronze. The pedestal additionally uses limestone recess, Meridian teal and bearing race. The `.blend` contains **108 objects overall**: 37 asset meshes plus temporary context and reference meshes, six empties (including the assembly origins), review cameras and lights, material-board text and the hidden source collection. “37” is the asset mesh count, not the total object count. The file contains 17 material datablocks including review and temporary-context materials; **six** are asset materials.

The foundation is 31 µm over the 3.500 m nominal and the pedestal is 53 µm under 2.960 m; both deviations are inside the 2 mm review tolerance and were measured from world-space mesh bounds. Origins: foundation `(0, 0, 0)`, pedestal `(0, 0, 0.720)`, armillary context `(0, 0, 2.650)`.

Temporary context remains at the blockout dimensions: armillary elevation 2.650–5.500 m, globe centre `(0, 0, 4.080)` and diameter 1.880 m, mosaic diameter 7.000 m. The pedestal top is at 2.710 m; the armillary spindle seats 0.060 m into the central bearing, matching the blockout attachment.

## Stage 2 celestial globe

**Scope and hierarchy.** Stage 2 replaces only the four in-scope globe placeholders: the temporary sphere, the tilted equatorial torus and the two simple pole caps. The preserved spindle, armillary rings, elemental bodies and sockets, mosaic, foundation, pedestal, shared materials and review setup are unchanged. The new assembly is parented to `GlobePivot` at `(0, 0, 4.080)`, itself parented to `Armillary | origin`; the pivot has identity rotation and scale. The body, band and both fittings are separate, single-user meshes and can be edited independently. The deliberate change from the Stage 1.2 placeholder's tilted torus to a horizontal band aligned to the polar axis and atlas equator is recorded for review, not silently approved.

### Measured Stage 2 geometry

| Part | World bounds X × Y × Z (m) | Elevation Z (m) | Vertices | Triangles | Materials |
| --- | --- | --- | ---: | ---: | --- |
| `Globe | Celestial atlas body` | 1.880 × 1.880 × 1.880 | 3.140–5.020 | 12,642 | 25,280 | Globe atlas only |
| `Globe | Equatorial band` | 1.920 × 1.920 × 0.050 | 4.055–4.105 | 1,536 | 2,784 | Antique brass, aged bronze |
| `Globe | North polar fitting` | 0.170 × 0.170 × 0.040 | 5.000–5.040 | 960 | 1,824 | Antique brass, aged bronze |
| `Globe | South polar fitting` | 0.170 × 0.170 × 0.040 | 3.120–3.160 | 960 | 1,824 | Antique brass, aged bronze |
| **Globe assembly** | **1.920 × 1.920 × 1.920** | **3.120–5.040** | **16,098** | **31,712** | **3 materials** |

The sphere preserves the required 1.880 m diameter, 0.940 m radius and centre `(0, 0, 4.080)`; the maximum vertex-radius error is `5.1 × 10⁻⁸ m`. The band is horizontal at the globe centre with a 0.960 m outer radius, 0.050 m height and 72 graduations, 12 of them longer. The fittings keep the 0.170 × 0.170 × 0.040 m envelopes and a 0.0602 m spindle hole, leaving 0.0002 m radial clearance on the 0.060 m spindle. The body uses a 160 × 80 UV sphere with 12,642 vertices and 12,800 polygons, triangulating to 25,280 triangles.

### Atlas and material

The atlas is an original fictional Arcane Celestial Atlas with **8 groups, 56 connected constellation stars, 59 connections and 42 isolated stars** across the northern, equatorial and southern sky. The minimum group-centre separation is 45.861°. Constellations use pale-gold connections, varied ivory/gold stars of 8–19.5 px and isolated stars of 3–12 px at source resolution; the graticule is thinner and lower contrast, and negative space is preserved. No names, text, runes or recognizable zodiac figures are baked into the maps.

The editable source is [`review/stage2/constellations.json`](review/stage2/constellations.json) (SHA-256 `e770488f…`), with the same content embedded in the `.blend` as `STAGE2_CONSTELLATIONS` plus a `STAGE2_ATLAS_MANIFEST` text block. The atlas generator writes five relative-path maps:

| Map | Resolution | Colour space | Role |
| --- | --- | --- | --- |
| `textures/stage2/globe_basecolor.png` | 4096 × 2048 | sRGB | Meridian-blue mineral body and cartography |
| `textures/stage2/globe_emission_mask.png` | 4096 × 2048 | sRGB | Editable constellation-only future glow mask |
| `textures/stage2/globe_roughness.png` | 2048 × 1024 | Non-Color | Satin mineral response |
| `textures/stage2/globe_metallic.png` | 2048 × 1024 | Non-Color | Restrained metallic variation |
| `textures/stage2/globe_normal.png` | 2048 × 1024 | Non-Color | Fine mineral relief; high-latitude grain faded above 58° |

Uncompressed RGBA8 texture memory is **88.0 MiB**; the five PNG files total 5,395,272 bytes (about 5.15 MiB). At the equator the 4096-wide atlas gives 693.5 px/m, or 1.4419 mm/px; at 60° latitude the horizontal resolution halves to about 2.89 mm/px. The 2048 × 1024 supporting maps are deliberate: they carry broad roughness/metal/normal variation and fine grain without doubling the memory of every map. The polar fittings cover the top and bottom 5.2° where equirectangular stretch exceeds 10.9×.

The globe-only material `MAT | Globe | Meridian Celestial Atlas` links Base Color, Roughness, Metallic, Normal and the separate Emission mask. Static **Emission Strength is 0.0**, and the material has exactly one user (the globe body). It uses `Specular IOR Level 0.2` under the preserved bright review key to keep the mineral surface satin rather than plastic or mirror-like. The approved palette is Meridian blue `#365B70`, deep slate `#233E50`, muted azure `#648594`, antique brass `#B69A5D`, pale gold `#D4BC85` and starlight ivory `#E8DFC7`.

## Design summary

**Foundation.** A stepped octagonal limestone plinth with a 3.500 m vertex-to-vertex footprint and 0.720 m height. The profile uses a wide lower step, restrained mouldings, continuous lower and upper brass inlays, and eight structural bronze keys at 45° intervals around the top. The eight vertical faces are now uninterrupted limestone, with the former recessed panel fields closed flush. There are no stairs, extra platforms, applied compass reliefs, plaques, borders or replacement symbols. The octagon keeps vertices on ±X/±Z so its collision footprint agrees with the Godot blockout.

**Pedestal.** Unchanged from approved Stage 1.1. A faceted limestone core on a splayed foot, with eight aged-bronze reinforcing ribs, two bronze collars, a shaped capital bell and a wide abacus. Four alternating vertical faces carry meridian-teal enamel fields with brass borders and 0.32 m brass meridian emblems in bronze bezels; the other four faces carry raised limestone tablets. The plain faces have no emblems, bezels or added symbols. The capital supports a readable bronze bearing: a dark race, bronze spokes, hub, outer ring and lip, brass degree ticks and bolts, and a central socket for the temporary armillary spindle.

**Palette in use.** Warm limestone `#B7AD96`, limestone recess `#948B77`, antique brass `#B69A5D`, aged bronze `#63513B`, Meridian teal `#173B40`, bearing race `#24231F`. The Stage 2 globe adds Meridian blue `#365B70`, deep slate `#233E50`, muted azure `#648594`, pale gold `#D4BC85` and starlight ivory `#E8DFC7`; the historic lapis `#193951` remains only as a material-board swatch and is not used on the globe. The Stage 2 refinement working copies deepen the globe field to deep meridian `#122737`, meridian blue `#224056` and muted azure `#446478`, with pale gold `#D6BE88` and starlight ivory `#E9E1CC`; the approved Stage 2 source keeps its original palette. Basalt is context only.

## Stage 2 review set

All Stage 2 images use the saved review render settings — Cycles CPU, 1200 × 1200, 48 samples, denoising, AgX Medium High Contrast, exposure 0 — and the preserved review cameras and lights. The saved `.blend` was not altered by rendering.

**Monument and globe**

- [01 — Full monument](review/stage2/renders/01_full_monument.png)
- [02 — Front orthographic](review/stage2/renders/02_front_orthographic.png)
- [03 — Three-quarter](review/stage2/renders/03_three_quarter.png)
- [04 — Isolated globe, front](review/stage2/renders/04_globe_isolated_front.png)
- [05 — Isolated globe, three-quarter](review/stage2/renders/05_globe_isolated_three_quarter.png)
- [06 — Isolated globe, orthographic](review/stage2/renders/06_globe_isolated_orthographic.png)
- [07–10 — 0°, 90°, 180° and 270° orientations](review/stage2/renders/07_globe_orientation_000.png)
- [11 — North polar view](review/stage2/renders/11_globe_north_pole.png)
- [12 — South polar view, preserved lighting](review/stage2/renders/12_globe_south_pole.png)
- [12b — South polar view, fill-assisted diagnostic](review/stage2/renders/12b_globe_south_pole_fill.png)
- [18 — Globe in the preserved mechanism](review/stage2/renders/18_globe_in_mechanism.png)
- [19 — Gallery view](review/stage2/renders/19_gallery_view.png)
- [20 — Ring-obscured view](review/stage2/renders/20_ring_obscured.png)

**Details and readability**

- [13 — Equatorial band detail](review/stage2/renders/13_equatorial_band_detail.png)
- [14 — North polar fitting](review/stage2/renders/14_north_fitting_detail.png)
- [15 — South polar fitting, preserved lighting](review/stage2/renders/15_south_fitting_detail.png)
- [15b — South polar fitting, fill-assisted diagnostic](review/stage2/renders/15b_south_fitting_detail_fill.png)
- [16 — Constellation detail](review/stage2/renders/16_constellation_detail.png)
- [17 — Satin material detail](review/stage2/renders/17_material_detail.png)
- [21–23 — Ground-level readability at 5, 10 and 15 m](review/stage2/renders/21_ground_05m.png)
- [24–26 — Isolated-globe readability at 5, 10 and 15 m](review/stage2/renders/24_globe_isolated_05m.png)

**Atlas, diagnostics and comparisons**

- [27 — Emission-mask render diagnostic](review/stage2/renders/27_emission_mask_render.png) — a temporary duplicated material at Emission Strength 2.5; the saved material remains 0.0
- [28 — Flattened base-colour atlas](review/stage2/renders/28_flattened_atlas.png)
- [29 — Flattened emission mask](review/stage2/renders/29_emission_mask_flat.png)
- [30 — Annotated working atlas](review/stage2/renders/30_atlas_annotated.png) — labels are review-only and not baked
- [Stage 1.2 vs Stage 2 identical-camera comparison](review/stage2/contact_sheets/stage1_2_vs_stage2_comparison.png)
- [Globe contact sheet](review/stage2/contact_sheets/contact_sheet_globe.png)
- [Detail contact sheet](review/stage2/contact_sheets/contact_sheet_details.png)
- [Distance contact sheet](review/stage2/contact_sheets/contact_sheet_distance.png)
- [Overview contact sheet](review/stage2/contact_sheets/contact_sheet_overview.png)
- [South-lighting diagnostic contact sheet](review/stage2/contact_sheets/contact_sheet_south_diagnostic.png)
- [Pivot contact sheet](review/stage2/contact_sheets/contact_sheet_pivot.png)
- [360° pivot study, animated GIF](review/stage2/contact_sheets/pivot_study_360.gif)
- [Eight pivot frames](review/stage2/renders/pivot/pivot_000.png)

The Stage 1.2 reference renders used for the comparison are in `review/stage2/reference/`: [full monument](review/stage2/reference/stage1_2_full_monument.png) and [isolated globe](review/stage2/reference/stage1_2_isolated_globe.png). They use the same camera, lighting and saved render settings as the Stage 2 frames.

## Stage 2 refinement review set (historical; superseded by approved Pass 2 Variant C)

Three revision candidates refine only the globe surface and celestial atlas over the unchanged approved Stage 2 geometry. The Stage 1.2 lower assembly, brass band, polar fittings, armillary relationship, dimensions, origins, parenting, review cameras, lights and render settings are preserved. C1 keeps the approved Stage 2 artwork exactly; C2 and C3 share the same refined surface so the comparison isolates artwork. **This review set is historical: the later Pass 2 Variant C was approved as the final celestial atlas on 2026-12-13; no C1/C2/C3 candidate is separately approved.**

All refinement images use Cycles CPU at 1600 × 1600, 48 samples, denoising and AgX Medium High Contrast, with the preserved review lights. The 5, 10 and 15 m ground cameras use vertical sensor fit; the 5 m test framing was corrected so the final frames show the full monument and mosaic. Individual renders are in `review/stage2_refinement/renders/<candidate_id>/`.

- [Candidate 1 — Smooth Surface contact sheet](review/stage2_refinement/contact_sheets/contact_sheet_candidate_01_smooth.png)
- [Candidate 2 — Balanced Celestial Atlas contact sheet](review/stage2_refinement/contact_sheets/contact_sheet_candidate_02_balanced.png)
- [Candidate 3 — Rich Celestial Atlas contact sheet](review/stage2_refinement/contact_sheets/contact_sheet_candidate_03_rich.png)
- [All ten views, all three candidates](review/stage2_refinement/contact_sheets/contact_sheet_candidate_comparison.png)
- [Flattened atlas comparison](review/stage2_refinement/contact_sheets/contact_sheet_atlas_comparison.png)
- [Per-view three-candidate comparisons](review/stage2_refinement/contact_sheets/comparison_01_full_monument_three_quarter.png) — one sheet per view, `comparison_01`–`comparison_10`
- [Technical report](review/stage2_refinement/TECHNICAL_REPORT.md)
- [Machine-readable QA](review/stage2_refinement/qa_stage2_refinement.json) — 136/136 checks across the master and three candidates
- [Package validation](review/stage2_refinement/package_validation.json) and [file manifest](review/stage2_refinement/file_manifest.json)

The working copies are `meridian_nexus_stage2_refinement.blend` (master, C1 assigned by default) and `meridian_nexus_stage2_refinement_c1_smooth.blend`, `..._c2_balanced.blend`, `..._c3_rich.blend`. Texture sets are under `textures/stage2_refinement/`. The approved `meridian_nexus_stage2.blend` is unchanged.

## Stage 2 globe refinement Pass 2 review set (Variant C approved)

Pass 2 starts from Candidate C2 of the Pass 1 refinement and changes only the celestial atlas artwork: 6, 8 or 10 additional small constellation groups in Variant A, B and C, a primary/secondary/background star hierarchy with restrained halos on group primaries, and 5/9/13 supporting marks. The approved Stage 2 geometry, the C2 mineral surface, brass band, polar fittings, armillary, pedestal, review cameras, lights and render settings are preserved. **Variant C — Maximum Acceptable Density is APPROVED as the final celestial atlas (human, 2026-12-13); Variants A and B are retained review evidence only.**

**Approval record.** Approved artwork: `meridian_nexus_stage2_refinement_pass2_c_maximum.blend` (1,849,935 bytes, SHA-256 `f417ca09cf7a9154f1da3585d34e1ec748f268f544e226232d51de4f812cc343`). Texture set: `textures/stage2_refinement_pass2/variant_c_maximum/` — `globe_basecolor.png`, `globe_emission_mask.png`, `globe_roughness.png`, `globe_metallic.png` and `globe_normal.png`; hashes are in the [texture accounting](review/stage2_refinement_pass2/refinement_pass2_texture_summary.json). Constellation source: [constellations.json](review/stage2_refinement_pass2/variant_c_maximum/constellations.json). C verification: [36/36 QA](review/stage2_refinement_pass2/qa/meridian_nexus_stage2_refinement_pass2_c_maximum_qa.json), [package validation](review/stage2_refinement_pass2/package_validation.json) 11/11 and [file manifest](review/stage2_refinement_pass2/file_manifest.json). The master working copy keeps Variant B assigned only for review convenience; it is not the approved artwork. The 19-group composition is frozen: no further density increase, variant generation or Blender globe material, emission, lighting or texture experiment is authorized. Star visibility is deferred to evaluation in the actual Godot environment.

All images use Cycles CPU at 1600 × 1600, 48 samples, denoising and AgX Medium High Contrast. Each variant has eight views plus a flattened atlas; the supporting set adds a 5 m gameplay comparison against Pass 1 C2 and a left three-quarter globe view. Individual renders are in `review/stage2_refinement_pass2/renders/<variant_id>/`.

- [Variant A — Moderate Enrichment contact sheet](review/stage2_refinement_pass2/contact_sheets/contact_sheet_variant_a_moderate.png)
- [Variant B — Recommended Balance contact sheet](review/stage2_refinement_pass2/contact_sheets/contact_sheet_variant_b_balanced.png)
- [Variant C — Maximum Acceptable Density contact sheet](review/stage2_refinement_pass2/contact_sheets/contact_sheet_variant_c_maximum.png)
- [All eight views, all three variants](review/stage2_refinement_pass2/contact_sheets/contact_sheet_variant_comparison.png)
- [Flattened atlas comparison](review/stage2_refinement_pass2/contact_sheets/contact_sheet_atlas_comparison.png)
- [5 m monument comparison with Pass 1 C2](review/stage2_refinement_pass2/contact_sheets/comparison_5m_with_c2.png)
- [Per-view three-variant comparisons](review/stage2_refinement_pass2/contact_sheets/comparison_01_full_monument_three_quarter.png) — one sheet per view, `comparison_01`–`comparison_08`
- [Technical report](review/stage2_refinement_pass2/TECHNICAL_REPORT.md)
- [Machine-readable QA](review/stage2_refinement_pass2/qa/meridian_nexus_stage2_refinement_pass2_qa.json) — 144/144 checks across the master and three variants
- [Package validation](review/stage2_refinement_pass2/package_validation.json), [file manifest](review/stage2_refinement_pass2/file_manifest.json) and [created/modified inventory](review/stage2_refinement_pass2/created_modified.md)

The working copies are `meridian_nexus_stage2_refinement_pass2.blend` (master, Variant B assigned by default only for review convenience; the approved artwork is the standalone Variant C blend and its C texture set) and `..._a_moderate.blend`, `..._b_balanced.blend`, `..._c_maximum.blend`. Texture sets are under `textures/stage2_refinement_pass2/`. The approved `meridian_nexus_stage2.blend` and the Pass 1 refinement package are unchanged.

## Stage 3 runtime package (isolated preview; approved source unchanged)

Stage 3.1–3.3 exported the approved Variant C lower assembly and globe, converted its materials in Godot and validated the isolated runtime preview. The approved `.blend` was not modified or saved; its SHA-256 was verified before and after export as `f417ca09cf7a9154f1da3585d34e1ec748f268f544e226232d51de4f812cc343`.

- Stage 3 review GLB: [`meridian_nexus_stage3.glb`](../../../../staging/environment/nexus/stage3/meridian_nexus_stage3.glb) — 41 meshes (37 lower assembly + 4 globe), 43 primitives, 90,816 triangles, 44 nodes, 7 materials, no embedded images, cameras, lights or animations. SHA-256 `d71f819891f8cd5f89be68742ee30a083a8ac0f18a1b05f1477de10617e1f7a0`.
- Runtime maps: [`textures/`](../../../production/architecture/meridian_nexus/textures/) — the five approved Variant C PNGs copied byte-for-byte and imported as VRAM-compressed, mipmapped textures.
- Materials: [shared Nexus materials](../../../production/shared/materials/meridian_nexus/) — seven explicit `StandardMaterial3D` resources, including the globe atlas with emission strength 0.0.
- Isolated preview: [`staging/environment/nexus/meridian_nexus_stage3_review.tscn`](../../../../staging/environment/nexus/meridian_nexus_stage3_review.tscn) — sandbox hall/player context, receiving desk removed before startup, production monument, preserved foundation collision and five-shape pedestal/globe collision, with labelled temporary mosaic/armillary/display context.
- Evidence: [`docs/reviews/environment/stage3/TECHNICAL_REPORT.md`](../../../../docs/reviews/environment/stage3/TECHNICAL_REPORT.md), [`renders/`](../../../../docs/reviews/environment/stage3/renders/), [`performance.json`](../../../../docs/reviews/environment/stage3/performance.json) and [`export_manifest.json`](../../../../docs/reviews/environment/stage3/export_manifest.json).

The export set is frozen to the approved 41 meshes. The temporary spindle is excluded, leaving a **0.410 m unsupported bearing-to-globe gap** in the production GLB; this is an explicit human acceptance point. Under the existing hall lighting, the Meridian-teal panels/emblem relief read nearly black and atlas detail fades at 15 m without emission. No lighting, environment, bloom, new light or production-scene change was made. Stage 3 is **IMPLEMENTED** and technically **VERIFIED**; final human visual acceptance is **PENDING** and production promotion is **NOT AUTHORIZED**.

## Stage 5 armillary mechanism and elemental bodies (Blender review; production unchanged)

Stage 5 replaces the temporary rings, spindle, supports and four elemental spheres on a new versioned source, [`meridian_nexus_stage5.blend`](meridian_nexus_stage5.blend). It is built from the approved Pass 2 Variant C source by [`build_meridian_nexus_stage5.py`](build_meridian_nexus_stage5.py); the approved source is opened read-only and is never saved. The foundation, pedestal, Stage 2 globe, five atlas maps, polar fittings, monument placement and temporary mosaic are preserved.

- **Mechanism:** 49 objects (41 meshes, 8 empties), 52,664 triangles. Prime ring `1.325–1.415 m` radius × `0.0856 m`, fixed; ecliptic `1.206–1.284 × 0.070 m`; oblique `1.086–1.154 × 0.062 m`. The measured planes are unchanged; the rings are nested so equal-radius bands no longer intersect. The Prime band is trimmed at `Z = 2.780 m` into the yoke shoes and clamped at the crown by the upper hanger.
- **Support:** pedestal adapter `2.710–2.728 m`, octagonal tapered column `2.728–3.000 m`, yoke/shoes, lower polar bearing `2.960–3.042 m`, south seat `3.060–3.118 m`, south trunnion `3.000–3.136 m`, north trunnion `5.024–5.410 m`, north seat `5.042–5.100 m`, crown hanger `5.314–5.489 m`. The trunnions run in the preserved `0.0602 m` fitting bores with `0.0052 m` radial clearance and do not intersect the globe.
- **Guides:** two forked idler bracket assemblies on the Prime band carry four guide wheels; wheel-to-band clearances are `0.0016 m` (oblique) and `0.0018 m` (ecliptic).
- **Elements:** Fire, Frost, Nature and Arcane at the measured centres and approximate `0.38 m` diameters, sharing one bronze shoe / tapered brass arm / four-claw setting family. Only the mineral material and faceted body differ.
- **Materials:** four new Principled BSDF mineral materials using 12 maps in [`textures/stage5/`](textures/stage5/) (`512 × 512` base colour sRGB, roughness Non-Color, OpenGL +Y normal; metallic `0.0`; no emission). The approved antique brass and aged bronze are reused; global lighting and the review scene are unchanged.
- **Evidence:** [`docs/reviews/environment/stage5/`](../../../../docs/reviews/environment/stage5/) contains 25 renders, contact sheets, `measurements.json`, `component_manifest.json`, the technical report, build report, preservation baseline, independent check summary and motion study. Build checks pass 8/8, the independent geometry/package checker passes 28/28, and the 15° motion sweep passes with 0 triangle overlaps across 24 sampled positions per pivot; these provide the technical acceptance evidence.

**Stage 5 is IMPLEMENTED and technically VERIFIED in the Blender review file; human visual acceptance is PENDING; production promotion, Godot export/integration and animation are NOT AUTHORIZED.**

## Stage 1.2 review set

- [01 — Full monument preview](review/stage1_2/01_full_monument.png)
- [02 — Foundation close-up](review/stage1_2/02_foundation_close.png)
- [03 — Foundation-to-pedestal transition close-up](review/stage1_2/03_foundation_to_pedestal.png)
- [04 — Orthographic front](review/stage1_2/04_orthographic_front.png)
- [05 — Orthographic right](review/stage1_2/05_orthographic_right.png)
- [06 — Orthographic back](review/stage1_2/06_orthographic_back.png)
- [07 — Orthographic left](review/stage1_2/07_orthographic_left.png)
- [08 — Eight-face foundation contact sheet](review/stage1_2/08_foundation_face_contact_sheet.png)
- [09 — Human-scale comparison, 1.8 m](review/stage1_2/09_human_scale.png)
- [10 — Identical-camera Stage 1.1 / 1.2 foundation comparison](review/stage1_2/10_before_after_foundation.png)
- [11 — Identical-camera human-scale comparison](review/stage1_2/11_before_after_human_scale.png)
- [12 — Identical-camera full-monument comparison](review/stage1_2/12_before_after_full_monument.png)
- [13 — Identical-camera foundation-to-pedestal comparison](review/stage1_2/13_before_after_transition.png)

Individual 800 × 600 face renders are in `review/stage1_2/faces/`. Four Stage 1.1 reference renders made with the same cameras and lighting are in `review/stage1_2/stage1_1_reference/`. The full monument and foundation close-up use the original Stage 1 review cameras and lights.

All review images are Cycles CPU renders from the saved source at 64 samples with OIDN denoising and AgX Medium High Contrast. Square views are 1400–1500 px; the contact sheet is 3296 × 1376; comparisons are 2432 × 1296. The human is a 1.8 m matte reference figure, not part of the asset. Review-only lights, cameras, board and reference geometry live in the `90 | Review setup`, `90b | Material board` and `05 | Reference | 1.8 m human` collections and are excluded from the asset scene.

### Stage 1.1 review set (historical, preserved)

- [01 — Full monument preview](review/stage1_1/01_full_monument.png)
- [02 — Pedestal close-up](review/stage1_1/02_pedestal_close.png)
- [03 — Orthographic front](review/stage1_1/03_orthographic_front.png)
- [04 — Orthographic right](review/stage1_1/04_orthographic_right.png)
- [05 — Orthographic back](review/stage1_1/05_orthographic_back.png)
- [06 — Orthographic left](review/stage1_1/06_orthographic_left.png)
- [07 — Eight-face panel contact sheet](review/stage1_1/07_face_contact_sheet.png)
- [08 — Identical-camera before/after pedestal comparison](review/stage1_1/08_before_after_pedestal.png)

### Stage 1 baseline (historical, preserved)

- [01 — Full monument preview](review/01_full_monument.png)
- [02 — Front orthographic elevation](review/02_front_orthographic.png)
- [03 — Three-quarter view](review/03_three_quarter.png)
- [04 — Foundation close-up](review/04_foundation_close.png)
- [05 — Pedestal close-up](review/05_pedestal_close.png)
- [06 — Bearing close-up](review/06_bearing_close.png)
- [07 — Material and palette board](review/07_materials.png)
- [08 — Human-scale comparison, 1.8 m](review/08_human_scale.png)

These remain the earlier evidence and were not overwritten.

## Stage 2 verification and limits

`build_meridian_nexus_stage2.py` read the approved Stage 1.2 source, asserted its SHA-256, captured 104 preserved objects and 17 material definitions, replaced only the four in-scope placeholders and saved the new revision. It passed **37/37 build checks** (`BUILD_PASS True`) and recorded target SHA-256 `d61f12b5379e0b91aebec4a4933c6026c46125bd566f9f009edebdf29023a17d`. `check_meridian_nexus_stage2.py` then passed **56/56 read-only QA checks** (`QA_PASS True`, 0 failures) against that hash. The accounting capture reports 109,014 triangles in the review scene, 90,816 in the 41 delivered lower-assembly and globe meshes, 31,712 in the four globe meshes, and 88.0 MiB estimated RGBA8 texture memory.

The checks cover the required dimensions, sphere radius, `GlobePivot` centre and rotation, independent parenting, unique mesh datablocks, band and cap envelopes, 0.0602 m spindle clearance, watertight and outward-facing topology, full 0–1 equirectangular UV coverage, the +Y seam, absence of large-u faces, relative texture paths and colour spaces, the approved palette, atlas coverage and seam thresholds, constellation separation, embedded editable source, static zero emission, globe-only material assignment, reuse of the unchanged brass/bronze materials, preservation of all 104 Stage 1.2 objects and 17 prior materials, unchanged review cameras/lights/render settings, 0 unintended mechanism intersections, and the eight-angle pivot study. The only reported mesh overlaps are intentional: the historic spindle passes through the solid globe body (720 triangle pairs), and the two polar covers seat on the sphere. The band and fittings do not intersect the spindle, collars, rings, ecliptic or elemental bodies.

The atlas seam uses adjacent-texel RMS thresholds because the metric is a finite difference, not a direct colour comparison. Current RMS values are base colour `1.1896`, emission `0.1557`, roughness `2.1808`, metallic `0.1332` and normal `10.6108`; direct first-to-last-column 8-bit differences are at most 4 for base colour, 2 for emission, 4 for roughness, 2 for metallic and 20 for the normal map. The seam sits at +Y (the back) and is covered by the back/aspect review frames. The high-frequency albedo, roughness and normal grain fades above 58° latitude; the earlier unfaded normal/roughness maps produced a radial micro-streak starburst under a low raking south fill. The fade removed that artifact without changing the broad mineral body or cartography.

The render set uses the saved `1200 × 1200`, 48-sample Cycles CPU settings. The south pole and south fitting are also rendered under the preserved key alone (12/15); because that key is above the globe, the south cap is in shadow, so 12b/15b repeat those two frames with a temporary 200 W low fill scoped to the diagnostics only. The fill is removed after the frames, and the saved lighting and `.blend` are unchanged. The emission diagnostic likewise uses a temporary duplicated material; the saved material keeps Emission Strength 0.0.

Not established here: human visual acceptance; material behaviour under the final hall lighting; production export, texture baking, LOD or collision; the final rings, elemental bodies, mosaic, animation or effects; and Godot appearance or performance. Stage 3 export and Godot integration are recorded in the isolated Stage 3 section above; they do not establish human visual acceptance or production promotion. The textures are delivered as PNG maps for review, not as a GLB or a production material conversion. A mobile runtime would need to downscale the 4096 × 2048 maps or use KTX2; the 88.0 MiB figure assumes uncompressed RGBA8.

## Verification and limits

`check_meridian_nexus_stage1_2.py` passed 66/66 checks on the saved source, and the build script passed 13/13 checks:

- all nine applied foundation ornaments removed, with zero matching object or mesh names remaining;
- exactly four structural foundation meshes: plinth, brass cornice band, brass lower band and top bronze keys;
- all eight foundation faces continuous flush limestone: 99 rays per face, maximum radial error `5.9 × 10⁻⁷ m`, minimum normal alignment `0.99999982`;
- 0 residual cavity faces; former openings capped with 4 or 34 triangles per face; 0 sharp edges on the plinth;
- plinth one closed, outward-facing, smooth island with 1,096 vertices / 1,086 polygons / 2,188 triangles; UV0 inside 0–1 with non-zero area;
- foundation silhouette within `5 × 10⁻⁷ m` and surface away from the former panels within `9 × 10⁻⁷ m` of Stage 1.1;
- both brass bands match Stage 1.1 fingerprints and remain continuous through 360°; all eight bronze keys preserved at 45° intervals;
- foundation and pedestal bounds, origins, seating plane and 0.060 m armillary seat unchanged;
- all 33 pedestal meshes byte-identical to Stage 1.1, preserving four decorated / four plain faces, four emblems, four bezels, 32 border islands, eight ribs and eight foot gussets;
- 0 duplicate world-space panel/emblem triangles, 0 panel-field overlaps and 0 artifact-prone coplanar decorative front surfaces;
- 0 boundary, non-manifold, degenerate or duplicate asset faces, 422 closed islands with outward normals, no unapplied modifiers, unit scale, six resolvable asset materials, non-zero UVs inside 0–1;
- all non-plinth geometry, collections, scenes, cameras, lights and render settings match the Stage 1.1 baseline.

Foundation↔mosaic, pedestal↔mosaic and armillary↔mosaic intersections are 0. The reported 176 foundation↔pedestal and 248 pedestal↔armillary triangle-pair intersections are the intended coplanar seating contact and the 0.060 m spindle socket; they are not unintended penetrations. Details, interpretation and limits are in [the Stage 1.2 verification report](review/stage1_2/verification.md).

Not established here: human visual acceptance; material behaviour under the final hall lighting; production export, texture baking, LOD or collision; the final globe, rings, elemental bodies, mosaic, animation or effects; Godot appearance or performance. The procedural materials require baking or runtime-compatible replacements before production glTF export can preserve the intended limestone, recess and brass appearance. No GLB is delivered at Stage 1.2.

## File list

| File | Role |
| --- | --- |
| `meridian_nexus_stage5.blend` | Stage 5 review source: 49 objects (41 meshes, 8 empties), 52,664 triangles, three nested ring assemblies, bearing/spindle/crown support stack, four guide rollers and four mineral bodies. Stage 2 foundation, pedestal, globe, atlas maps and mosaic preserved. |
| `build_meridian_nexus_stage5.py` | Reproducible Stage 5 build from the approved Pass 2 Variant C source. Fingerprints 94 preserved objects and their materials/images, replaces only the temporary armillary collection, validates 8/8 build checks and writes `review/stage5/qa/build_summary.json`. The approved source is never saved. |
| `check_meridian_nexus_stage5.py` | Read-only Stage 5 geometry and package checker: preservation, counts, band radii, pivots, supports, clearances, topology, normals, UVs, materials, globe maps, manifests, renders and documents. Writes `review/stage5/qa/check_summary.json`. |
| `check_meridian_nexus_stage5_motion.py` | Read-only 15° motion sweep for the oblique ring, ecliptic ring and globe; verifies sampled overlap and clearance and writes `review/stage5/qa/motion_study.json`. |
| `generate_stage5_textures.py`, `textures/stage5/` | Generates and accounts for the 12 mineral PBR maps (base colour, roughness, OpenGL +Y normal, 512 × 512) and their manifest. |
| `render_stage5_review.py`, `compose_stage5_review.py` | Render the 25 Stage 5 views and three identical-camera before views; compose the three comparison plates and six contact sheets. |
| `meridian_nexus_stage2.blend` | Editable Blender 5.3 Stage 2 source: review scene with the new globe assembly and preserved context, separate asset scene containing the Stage 1.2 lower assembly. 109 objects overall, 79 meshes, 18 materials, 31,712 globe triangles. |
| `build_meridian_nexus_stage2.py` | Reproducible Stage 2 build from the approved Stage 1.2 source: verifies the lower assembly and materials, removes only the four globe placeholders, builds the body/band/fittings and pivot, embeds the editable constellation and manifest texts, validates geometry and writes `review/stage2/stage2_build.json`. Refuses to overwrite an existing target. |
| `author_constellations_stage2.py` | Seeds and authors the editable eight-group constellation source in `review/stage2/constellations.json`. |
| `build_celestial_atlas_stage2.py` | Reproducible equirectangular atlas generator: base colour, emission mask, roughness, metallic and normal maps, seam checks, coverage, palette and `review/stage2/texture_accounting.json`. |
| `check_meridian_nexus_stage2.py` | Read-only 56-check Stage 2 QA against the preserved Stage 1.2 fingerprint; writes `review/stage2/qa_meridian_nexus_stage2.json`. |
| `capture_meridian_nexus_stage2_accounting.py` | Read-only per-object geometry, mesh, material and texture accounting; writes `review/stage2/stage2_accounting.json`. |
| `render_review_stage2.py` | Renders the Stage 1.2 reference and Stage 2 review sets, 360° pivot study and contact sheets. Creates temporary cameras/fill and never saves the `.blend`. |
| `textures/stage2/` | The five delivered PNG atlas maps at 4096 × 2048 and 2048 × 1024. |
| `review/stage2/constellations.json` | Editable constellation source: 8 groups, 56 stars, 59 connections and 42 isolated stars, with coordinates, tones, sizes and links. |
| `review/stage2/texture_accounting.json` | Atlas hashes, dimensions, colour spaces, coverage, seam metrics, texel density, palette and star positions. |
| `review/stage2/stage2_build.json` | Stage 2 build evidence, removed/new object inventory, counts, checks, intersections, pivot study and preservation hashes. |
| `review/stage2/qa_meridian_nexus_stage2.json` | Machine-readable Stage 2 QA output: 56 checks and runtime notes. |
| `review/stage2/stage2_accounting.json` | Per-object accounting for the 37 lower-assembly and four globe meshes, plus scene, material and texture totals. |
| `review/stage2/stage1_2_fingerprint.json` | Immutable Stage 1.2 preservation fingerprint captured before the Stage 2 build. |
| `review/stage2/stage1_2_inspection.json` | Read-only inspection of the preserved cameras, lights, render settings and scene state. |
| `review/stage2/verification.md` | Stage 2 verification report with dimensions, checks, render inspection and limits. |
| `review/stage2/renders/` | 32 review renders, including the 12b/15b lighting diagnostics, plus eight pivot frames. |
| `review/stage2/reference/` | Identical-camera Stage 1.2 full-monument and isolated-globe reference renders. |
| `review/stage2/contact_sheets/` | Labeled globe, detail, distance, overview, south-lighting and pivot sheets; Stage 1.2 comparison and animated 360° GIF. |
| `review/stage2/atlas_annotated.png` | Readable 2048 × 1024 review annotation of the editable atlas. |
| `review/stage2/flattened_atlas.png` and `flattened_emission_mask.png` | Full-resolution flattened base-colour and emission-mask review copies. |
| `meridian_nexus_stage1_2.blend` | Preserved approved Stage 1.2 lower-assembly source: review scene with temporary context, separate asset scene containing only the foundation and pedestal. 108 objects overall, 37 asset meshes, 59,104 asset triangles. |
| `meridian_nexus_stage1_1.blend` | Preserved approved Stage 1.1 source with the corrected pedestal panel arrangement. |
| `meridian_nexus_stage1.blend` | Preserved original Stage 1 source. |
| `build_meridian_nexus_stage1_2.py` | Reproducible Stage 1.2 build: removes the nine ornaments, caps the plinth recesses, validates topology/rays/UVs/bounds/materials and writes `review/stage1_2/stage1_2_build.json`. Refuses to overwrite an existing target. |
| `capture_meridian_nexus_stage1_2_baseline.py` | Read-only baseline capture from the untouched Stage 1.1 source; writes `review/stage1_2/stage1_1_baseline_geometry.json`. |
| `check_meridian_nexus_stage1_2.py` | Read-only Stage 1.2 checks against the Stage 1.1 baseline; writes `review/stage1_2/qa_meridian_nexus_stage1_2.json`. |
| `render_review_stage1_2.py` | Rebuilds the Stage 1.2 render set, Stage 1.1 reference renders, contact sheet and comparisons. Run in reference mode first, then final mode. |
| `review/stage1_2/stage1_1_baseline_geometry.json` | Immutable fingerprint captured from the untouched Stage 1.1 source before refinement. |
| `review/stage1_2/stage1_2_build.json` | Build evidence, removed-object inventory, plinth fill report and counts. |
| `review/stage1_2/qa_meridian_nexus_stage1_2.json` | Machine-readable Stage 1.2 QA output. |
| `review/stage1_2/stage1_2_accounting.json` | Per-object mesh, material, UV and bounds accounting for all 37 asset meshes. |
| `review/stage1_2/verification.md` | Stage 1.2 geometry verification report with measurements, checks and limits. |
| `review/stage1_2/01_full_monument.png` | Full monument at the Stage 1 review camera. |
| `review/stage1_2/02_foundation_close.png` | Foundation close-up at the original review camera. |
| `review/stage1_2/03_foundation_to_pedestal.png` | Foundation-to-pedestal transition close-up. |
| `review/stage1_2/04_orthographic_front.png` … `07_orthographic_left.png` | Four true orthographic elevations at 90° intervals. |
| `review/stage1_2/08_foundation_face_contact_sheet.png` | Eight labelled foundation face elevations. |
| `review/stage1_2/09_human_scale.png` | 1.8 m human-scale comparison. |
| `review/stage1_2/10_before_after_foundation.png` | Identical-camera foundation close-up comparison. |
| `review/stage1_2/11_before_after_human_scale.png` | Identical-camera human-scale comparison. |
| `review/stage1_2/12_before_after_full_monument.png` | Identical-camera full-monument comparison. |
| `review/stage1_2/13_before_after_transition.png` | Identical-camera foundation-to-pedestal comparison. |
| `review/stage1_2/faces/face_01.png` … `face_08.png` | Individual 800 × 600 face renders used for the contact sheet. |
| `review/stage1_2/stage1_1_reference/` | Four Stage 1.1 renders made with identical cameras and lighting. |
| `review/stage1_1/` | Preserved Stage 1.1 QA, verification report, renders and contact sheet. |
| `review/verification.md` | Historical Stage 1 verification report, preserved. |
| `review/qa_meridian_nexus_stage1.json` | Historical Stage 1 machine-readable QA output, preserved. |
| `review/01_full_monument.png` … `08_human_scale.png` | Historical Stage 1 review renders, preserved. |

## Revision history

| Revision | Date | Change | State |
| --- | --- | --- | --- |
| Stage 1 | 2026-12-10 | Foundation, pedestal, temporary context, eight review renders, QA. Panel order later found to be D-D-P-P-D-D-P-P. | Preserved; technical QA pass; visual acceptance pending. |
| Stage 1.1 | 2026-12-11 | Strict four-decorated / four-plain panel alternation; emblems re-seated with teal fields; new versioned source, QA, renders, contact sheet and comparison. Counts and bounds unchanged. | Preserved; technical QA pass; panel arrangement approved. |
| Stage 1.2 | 2026-12-12 | Removed nine applied foundation ornaments; capped eight plinth recesses flush; preserved structural plinth, brass bands, bronze keys and entire Stage 1.1 pedestal. New versioned source, build report, 66-check QA, accounting and 13-image review set with before/after comparisons. −18,272 triangles / −9,720 vertices. | Technical QA pass; lower assembly approved; final Stage 1 visual acceptance pending. |
| Stage 2 | 2026-12-12 | Replaced the four in-scope globe placeholders with a 160 × 80 celestial-atlas body, horizontal band and two beveled polar fittings under `GlobePivot`; added an original eight-group editable atlas and five PBR maps; preserved the Stage 1.2 lower assembly, armillary, mosaic, shared materials, cameras, lights and render settings. 31,712 globe triangles; 37/37 build and 56/56 QA checks. | Technical QA pass; globe direction and palette approved; final Stage 2 visual acceptance pending. |
| Stage 3 | 2026-12-13 | Exported the approved Pass 2 Variant C lower assembly and globe as a 41-mesh GLB (90,816 triangles), copied the five maps, converted seven materials to explicit `StandardMaterial3D` resources, added separated five-shape pedestal/globe collision and an isolated Godot review scene; preserved all production scenes, gameplay, global lighting and the approved `.blend` byte-for-byte. | Technical QA pass (86/86 Stage 3 checks); final human visual acceptance pending; production promotion not authorized. |
| Stage 5 | 2026-12-13 | Replaced the temporary armillary and four elemental spheres with three nested production rings, a continuous bearing/spindle/crown support stack, four guide rollers and four mineral bodies on one mounting family; added 12 mineral PBR maps; preserved the approved foundation, pedestal, Stage 2 globe and mosaic. 41 new meshes, 52,664 triangles. | Technical QA pass (8/8 build; independent geometry/package check and 15° motion sweep); human visual acceptance PENDING; production promotion, export and animation not authorized. |

## Reproduce

```bash
# 1. Author the editable constellation source if it needs regeneration.
python3 assets/source/architecture/meridian_nexus/author_constellations_stage2.py

# 2. Rebuild the five atlas maps and texture accounting.
python3 assets/source/architecture/meridian_nexus/build_celestial_atlas_stage2.py

# 3. Build a new Stage 2 source from the approved Stage 1.2 source.
#    Move an earlier meridian_nexus_stage2.blend aside first; the build refuses to overwrite.
blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage1_2.blend \
    --python assets/source/architecture/meridian_nexus/build_meridian_nexus_stage2.py

# 4. Run the read-only Stage 2 checks and capture accounting.
blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage2.blend \
    --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage2.py \
    --python-exit-code 1
blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage2.blend \
    --python assets/source/architecture/meridian_nexus/capture_meridian_nexus_stage2_accounting.py \
    --python-exit-code 1

# 5. Render the identical-camera Stage 1.2 reference, then the Stage 2 set.
blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage1_2.blend \
    --python assets/source/architecture/meridian_nexus/render_review_stage2.py -- --stage1-2-reference
blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage2.blend \
    --python assets/source/architecture/meridian_nexus/render_review_stage2.py
```

For the older Stage 1.2 review set, the equivalent commands are in the historical section above (`build_meridian_nexus_stage1_2.py`, `check_meridian_nexus_stage1_2.py` and `render_review_stage1_2.py` with `--stage1-1-reference`). The Stage 2 checks and renders are read-only with respect to the saved `.blend`. The render script creates temporary cameras, a temporary low fill for the two south diagnostics and a temporary emission material, then removes them; it never saves the `.blend`. ImageMagick (`magick`) is required for the contact sheets, comparison and GIF composition.

## Stage boundary

The Stage 2 globe refinement task is closed with Variant C approved as the final celestial atlas (2026-12-13). Preserve the approved Variant C source and its five-map texture set byte-for-byte, together with the Stage 1, Stage 1.1, Stage 1.2 and Stage 2 revisions and all Pass 1 and Pass 2 review evidence; Variants A and B and candidates C1–C3 are historical evidence, not approved alternatives. Do not increase atlas density or run further Blender globe material, emission, lighting or texture experiments.

Stage 3 export, material conversion, isolated Godot import, collision and runtime validation were subsequently authorized and implemented. The approved 41-mesh export set and the isolated preview are frozen; the production `.blend` remains unchanged and the 0.410 m bearing gap in that exported set is superseded only for future work by the Stage 5 Blender mechanism, not retroactively edited.

Stage 5 was subsequently authorized to replace the temporary armillary and elemental bodies in a new Blender review revision. The approved Stage 2 sources and five-map atlas remain byte-identical; the Stage 5 source and its 12 mineral maps are separate, versioned review artifacts. The next decision is **human visual acceptance of Stage 5**, followed by a separate explicit decision on export, animation or production promotion. Do not modify global lighting/environment, promote the monument into production scenes, overwrite the preserved revisions or remove `ReceivingDesk` without that approval.
