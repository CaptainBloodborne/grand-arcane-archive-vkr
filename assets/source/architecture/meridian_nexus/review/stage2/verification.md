# Meridian Nexus Stage 2 — Celestial Globe Verification

Blender 5.3.1 · source `meridian_nexus_stage2.blend` · checked 2026-12-12

**Verdict: technical checks PASS. Final Stage 2 globe artwork APPROVED via Pass 2 Variant C (human, 2026-12-13); this report's Stage 2 render set remains the technical baseline.** This report verifies the Stage 2 globe build, atlas and material, preservation of the approved Stage 1.2 lower assembly and context, repeated dimensional/attachment/material/UV/seam checks, and the render review set. It does not approve production integration, export or Stage 3.

## Decision state

- Stage 1.2 lower assembly: **APPROVED** and preserved as the accepted baseline.
- Celestial-globe artistic direction and palette: **APPROVED** — an original Arcane Celestial Atlas; Meridian blue is approved for this globe only and supersedes lapis there.
- Stage 2: **IMPLEMENTED** in a new versioned source. Stage 1, 1.1 and 1.2 are preserved byte-for-byte.
- Emission mask: authored and linked for future runtime control; static material emission remains **0.0**.
- Final Stage 2 globe artwork: **APPROVED** via [Pass 2 Variant C](../stage2_refinement_pass2/TECHNICAL_REPORT.md) (2026-12-13); the Stage 2 render set and source remain the technical baseline.
- Stage 3, production integration, GLB export and material conversion: **not started and not authorized**.

## Method

`build_meridian_nexus_stage2.py` read the approved Stage 1.2 source, asserted its SHA-256 (`5ddc181126341e2ccca27f46f2773cc40a8be8f3b0c7a6c088bbf4da6df315bd`), captured 104 preserved objects and all 17 material definitions, removed only the four in-scope globe placeholders, built the body, band, polar fittings and `GlobePivot`, embedded the editable constellation and atlas manifest texts, validated the result and saved `meridian_nexus_stage2.blend` without overwriting an earlier revision. It completed with **37/37 build checks** and `BUILD_PASS True`; evidence is in [`stage2_build.json`](stage2_build.json). The saved target is 1,785,660 bytes with SHA-256 `d61f12b5379e0b91aebec4a4933c6026c46125bd566f9f009edebdf29023a17d`.

`check_meridian_nexus_stage2.py` was then run read-only against the saved `.blend`:

```bash
blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage2.blend \
    --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage2.py \
    --python-exit-code 1
```

It repeats the applicable Stage 1.2 checks, compares every preserved object against the immutable [`stage1_2_fingerprint.json`](stage1_2_fingerprint.json) captured before editing, and verifies the globe and atlas. Machine-readable output: [`qa_meridian_nexus_stage2.json`](qa_meridian_nexus_stage2.json). The run printed `QA_PASS True`, **56/56 checks passed**, 0 failures, and exited 0. Per-object accounting: [`stage2_accounting.json`](stage2_accounting.json); atlas accounting: [`texture_accounting.json`](texture_accounting.json); file inventory: [`created_modified.md`](created_modified.md).

## Verification commands and results

| Command | Result |
| --- | --- |
| `python3 assets/source/architecture/meridian_nexus/build_celestial_atlas_stage2.py` | `ATLAS_PASS True`; five maps written; coverage, seam metrics and 88.0 MiB RGBA8 accounting recorded. |
| Stage 2 build script | `BUILD_PASS True`; 37/37 checks; target SHA-256 recorded. |
| `blender --background …/meridian_nexus_stage2.blend --python …/check_meridian_nexus_stage2.py --python-exit-code 1` | Exit 0; 56/56 checks; `QA_PASS True`; 0 failures. |
| `blender --background …/meridian_nexus_stage2.blend --python …/capture_meridian_nexus_stage2_accounting.py --python-exit-code 1` | `ACCOUNTING_WRITTEN`; 41 delivered meshes; 90,816 triangles; source hash matches. |
| `blender --background …/meridian_nexus_stage1_2.blend --python …/render_review_stage2.py -- --stage1-2-reference` | Exit 0; two identical-camera Stage 1.2 reference renders. |
| `blender --background …/meridian_nexus_stage2.blend --python …/render_review_stage2.py` | Exit 0; 32 review renders, eight pivot frames, six labeled contact sheets, comparison compositions and an eight-frame GIF written; `RENDER_DONE`; no `Error` or `Traceback`. |
| `git diff --check` | Exit 0; no whitespace errors in the tracked diff. |
| Trailing-whitespace scan of new/modified text files | No matches. |
| `git status --short` | Shows the Stage 2 files and pre-existing unrelated workspace changes; no unrelated file was reset, restored or overwritten. |

No Godot scene, script, gameplay rule, collision or global lighting setting was changed, so no Godot smoke test was run for Stage 2. The Blender checks and renders are the verification evidence; they do not establish production appearance or in-game performance.

## Scope and preserved baseline

Stage 2 replaces exactly four placeholders in `03 | Context | Armillary (temporary)`:

| Removed placeholder | Vertices | Triangles |
| --- | ---: | ---: |
| `Armillary | Celestial globe (temporary)` | 1,986 | 3,968 |
| `Armillary | Globe equator` | 512 | 1,024 |
| `Armillary | Pole cap` | 192 | 380 |
| `Armillary | Pole cap.001` | 192 | 380 |
| **Total removed** | **2,882** | **5,752** |

The preserved foundation, pedestal, spindle, collars, armillary rings, ecliptic, elemental bodies and sockets, mosaic, review cameras, review lights, material board, human reference, hidden source collection and temporary cutters were not modified. All **104** Stage 1.2 objects match the captured fingerprint, all **17** pre-existing material definitions are unchanged, the 39-object/37-mesh Stage 1.2 asset scene is unchanged, and the review cameras, lights and saved `1200 × 1200`, 48-sample render settings match the Stage 1.2 inspection within the documented `1e-5` camera tolerance.

The four new meshes are independent, single-user datablocks parented to `GlobePivot`, which is at `(0, 0, 4.080)` with identity rotation and scale and is parented to `Armillary | origin`. Rotating the pivot therefore rotates the globe body, band and both fittings together without moving the preserved spindle, rings or elemental bodies. The saved static orientation is **0°**.

## Dimensions and hierarchy

| Item | Measured | Target | Result |
| --- | --- | --- | --- |
| Globe body | 1.880 × 1.880 × 1.880 m; centre `(0, 0, 4.080)`; Z 3.140–5.020 | 1.880 m diameter; 0.940 m radius; centre `(0, 0, 4.080)` | Pass; maximum vertex radius error `5.1 × 10⁻⁸ m` |
| Equatorial band | 1.920 × 1.920 × 0.050 m; centre Z 4.080 | 0.960 m outer radius; 0.050 m height; horizontal | Pass |
| North fitting | 0.170 × 0.170 × 0.040 m; centre Z 5.020 | 0.170 × 0.170 × 0.040 m at Z 5.020 | Pass |
| South fitting | 0.170 × 0.170 × 0.040 m; centre Z 3.140 | 0.170 × 0.170 × 0.040 m at Z 3.140 | Pass |
| Spindle hole | 0.0602 m radius | 0.060 m spindle; preserved interface | Pass; 0.0002 m radial clearance |
| Globe assembly | 1.920 × 1.920 × 1.920 m; Z 3.120–5.040 | Envelope of band and fittings | Pass |
| Monument height | 5.500 m highest point | 5.500 m | Pass, measured through the preserved armillary |
| Foundation / pedestal | 3.500031 × 3.500031 × 0.720 m; 2.959947 × 2.959947 × 1.990 m | Preserved | Pass |
| Mosaic | 7.000 × 7.000 m | Preserved | Pass |
| `GlobePivot` | `(0, 0, 4.080)`; rotation 0; scale 1 | Sphere centre; no world-placement change | Pass |

The body is a 160 × 80 UV sphere: 12,642 vertices, 12,800 polygons and 25,280 triangles. It uses one full equirectangular UV layer with u and v spanning 0–1, 316 seam loops at +Y, and no face spanning more than half the atlas in u. The band has 72 raised dark-bronze graduations on its outer face, 12 longer at 30° intervals, and a machined brass face at 0.958 m radius; its outer envelope is 0.960 m. Each fitting has 24 shallow inlaid ticks inside the 0.040 m cap envelope.

## Counts, topology and materials

| Metric | Stage 1.2 | Stage 2 | Change |
| --- | ---: | ---: | ---: |
| Objects in file | 108 | 109 | +1 |
| Meshes in file | 79 | 79 | 0 |
| Materials | 17 | 18 | +1 |
| Images | 2 | 7 | +5 |
| Text datablocks | 0 | 2 | +2 |
| Asset-scene objects | 39 | 39 | 0 |
| Asset-scene meshes | 37 | 37 | 0 |
| Asset-scene triangles | 59,104 | 59,104 | 0 |
| Globe assembly meshes | 0 | 4 | +4 |
| Globe assembly triangles | 0 | 31,712 | +31,712 |
| Delivered lower + globe meshes | 37 | 41 | +4 |
| Delivered lower + globe triangles | 59,104 | 90,816 | +31,712 |
| Review-scene triangles | 83,054 | 109,014 | +25,960 |

The review scene contains **109 objects**: 79 meshes, 7 empties, 10 font objects, 8 cameras and 5 lights. The lower asset scene remains the preserved 39 objects / 37 meshes / 59,104 triangles / 30,368 vertices. The four globe meshes contribute 16,098 vertices and 31,712 triangles. The scene total of 109,014 triangles includes preserved context and reference meshes; it is not the delivery budget by itself.

New globe mesh accounting:

| Mesh | Vertices | Triangles | Materials | Volume |
| --- | ---: | ---: | --- | ---: |
| `Globe | Celestial atlas body` | 12,642 | 25,280 | `MAT | Globe | Meridian Celestial Atlas` | 3.4769076047 m³ |
| `Globe | Equatorial band` | 1,536 | 2,784 | `MN | Antique brass`, `MN | Aged bronze` | 0.0081886616 m³ |
| `Globe | North polar fitting` | 960 | 1,824 | `MN | Antique brass`, `MN | Aged bronze` | 0.0004322635 m³ |
| `Globe | South polar fitting` | 960 | 1,824 | `MN | Antique brass`, `MN | Aged bronze` | 0.0004322611 m³ |
| **Total** | **16,098** | **31,712** | **3 materials** | |

All four new meshes are watertight, outward-facing, non-manifold-free, loose-edge-free and degenerate-face-free. The globe material has exactly one user, the body. `MN | Antique brass` and `MN | Aged bronze` are reused unchanged; their definitions match the Stage 1.2 fingerprints. The new globe-only material is the 18th material; the historic `CTX | Lapis` material remains only on the review material board swatch and is not used by the Stage 2 globe.

## Atlas and material verification

The atlas is generated from the editable eight-group source:

| Source metric | Value |
| --- | ---: |
| Constellation groups | 8 |
| Connected constellation stars | 56 |
| Connections | 59 |
| Isolated stars | 42 |
| Minimum group-centre separation | 45.861° |
| Random seed | 271828 |
| Source SHA-256 | `e770488f8738b4d39f1a10e09fb5aa87894e09ad66707944ea26e9f770f0e705` |

The same JSON is embedded as `STAGE2_CONSTELLATIONS`; the `STAGE2_ATLAS_MANIFEST` text records the texture hashes, dimensions, palette and mapping convention. No names, text, runes or real-world zodiac figures are baked into the maps. Constellation line widths at source are 3.45–4.6 px after the final boost; constellation stars are 8–19.5 px and isolated stars 3–12 px.

| Map | Size | Colour space | PNG bytes | SHA-256 |
| --- | --- | --- | ---: | --- |
| `textures/stage2/globe_basecolor.png` | 4096 × 2048 | sRGB | 4,293,337 | `abb19244a798d57cf3860f5080ba320566f3c31773f08b1319e1aec18dfde5ea` |
| `textures/stage2/globe_emission_mask.png` | 4096 × 2048 | sRGB | 256,823 | `c4169270cd69f2b780a5592ee92138fe2233955dc50d26553d17383f296392c1` |
| `textures/stage2/globe_roughness.png` | 2048 × 1024 | Non-Color | 373,816 | `9db6f98f7d54aa582c727553f69c140d5daf6d5cb7f8c28f414f3762ecc76d07` |
| `textures/stage2/globe_metallic.png` | 2048 × 1024 | Non-Color | 30,941 | `f19fd31518fce0048a759425315889a1b69473867f4d8ffb0031777816b854a2` |
| `textures/stage2/globe_normal.png` | 2048 × 1024 | Non-Color | 440,355 | `69c66ef38e0137bd3a4d96f8073c9ad466e81715ba54fa86063d6a0ed948fcb5` |

The five PNGs total 5,395,272 bytes (about 5.15 MiB). Uncompressed RGBA8 texture memory is **88.0 MiB**. The 4096-wide atlas gives 693.5 px/m (1.4419 mm/px) at the equator; horizontal resolution halves at 60° latitude (about 2.89 mm/px). The 2048 × 1024 supporting maps carry broad roughness, metallic and normal variation; the high-frequency grain in all three maps fades above 58° latitude, and the polar caps cover the top/bottom 5.2° where horizontal stretch exceeds 10.9×.

The base colour uses the approved palette: Meridian blue `#365B70`, deep slate `#233E50`, muted azure `#648594`, antique brass `#B69A5D`, pale gold `#D4BC85` and starlight ivory `#E8DFC7`. Coverage preserves negative space: coordinate mask `0.017745`, constellation lines `0.005719`, constellation stars `0.002652`, rings `0.000402`, emission `0.012573` and scratch detail `0.00109` of the atlas. The graticule is thinner and lower contrast than the constellation linework.

Seam continuity uses adjacent-texel finite differences, so the thresholds are `< 0.5` for emission/metallic and larger but bounded values for the other maps. Current RMS values are base `1.1896`, emission `0.1557`, roughness `2.1808`, metallic `0.1332` and normal `10.6108`. Direct first-to-last-column 8-bit differences are at most 4 (base), 2 (emission), 4 (roughness), 2 (metallic) and 20 (normal). The seam is at +Y, the back of the globe. No visible seam or polar pinch is apparent in the inspected back and polar frames.

The globe material links Base Color, Roughness, Metallic, Normal and Emission. All five image nodes use Linear interpolation with REPEAT extension, and the images load from relative paths with the colour spaces above. Static **Emission Strength is 0.0**; the separate mask can be enabled deliberately at runtime. The material uses `Specular IOR Level 0.2`, IOR 1.5, no coat, and remains satin under the preserved bright review key. Emission diagnostic renders use a temporary duplicated material at strength 2.5; the saved material is never changed.

## Intersections and attachment scope

The build reports **0** overlaps between the new band or caps and the preserved spindle, collars, rings, ecliptic, elemental bodies and sockets. The only reported overlaps are intentional:

- `Armillary | Spindle` through the solid globe body: 720 triangle pairs. The rod is hidden inside the opaque sphere between the polar fittings and emerges through the 0.0602 m holes; this is the preserved spindle interface, not a visible penetration.
- North fitting on the globe body: 1,120 triangle pairs; south fitting on the body: 1,114 triangle pairs. These are the covers seating on the sphere at the poles.

The preserved foundation, pedestal and spindle envelopes are unchanged; the monument remains 5.500 m high. The mosaic remains 7.000 m across. The Stage 1.2 lower assembly and armillary mechanism are not redesigned.

## Temporary 360° pivot study

The build and QA both rotate `GlobePivot` through 0°, 45°, 90°, 135°, 180°, 225°, 270° and 315° and sample a surface point and the assembly bounds. At every angle the pivot centre remains `(0, 0, 4.080)`, the sampled surface radius remains 0.940 m, the sampled surface Z remains 4.080 m, and the assembly bounding-box centre remains `(0, 0, 4.080)`. The saved file is restored to rotation zero after the study. The eight renders in `renders/pivot/` and the animated GIF in `contact_sheets/pivot_study_360.gif` are the visual companion; they are temporary review evidence, not a saved animated orientation.

## Render review set

The Stage 2 set uses the saved Cycles CPU settings: **1200 × 1200, 100%, 48 samples**, denoising, AgX Medium High Contrast, exposure 0, and the preserved review lights. The Stage 1.2 reference pass uses the same camera, lighting and settings for an identical-camera comparison. Temporary cameras are created inside the render session and removed; the `.blend` is never saved by the render script.

The set contains the full monument, front orthographic, three-quarter, isolated globe front/three-quarter/orthographic, 0/90/180/270° orientations, north and south polar views, band and fitting close-ups, constellation and material details, the preserved mechanism, gallery and ring-obscured views, 5/10/15 m ground and isolated-globe studies, an emission diagnostic, the flattened base and emission atlases, an annotated atlas, labeled contact sheets, the Stage 1.2 comparison and the eight-frame pivot study. South pole and fitting frames are provided twice: under the preserved key (12/15) and with a temporary fill (12b/15b, 200 W) so the shadowed fitting can be inspected. The fill and the diagnostic emission material are removed after rendering; saved lighting and materials are unchanged.

**Preliminary render inspection.** The full monument reads as a celestial atlas globe rather than a generic orb; the Meridian blue stays muted and mineral, the band reads as a horizontal brass ring aligned to the atlas equator, and the constellation groups remain sparse enough to preserve negative space. Broad, low-contrast pale mottling is visible in the albedo at raking angles and in the 1.85 m material close-up; it is authored as mineral irregularity rather than cloud cover, but the owner should judge whether it stays clear of a cloudy or planetary read. The 5 m close study shows individual constellation lines and the graticule; the 10 m and 15 m studies retain the constellation groups as readable clusters without the graticule becoming noise, and at 15 m the graticule and isolated stars effectively disappear while the cluster shapes remain faintly legible. Both polar views are free of the earlier radial micro-streak artifact after the high-latitude roughness/normal fade. The back view shows no visible texture seam. The band's vertical face reads dark under the preserved key, but its bevel, ticks and brass top face read in close-up; the two south frames show the fitting clearly only with the fill diagnostic. The emission diagnostic confirms the mask contains only the cartography and stars, while the saved render remains non-emissive.

These are preliminary observations, not human visual acceptance. The review should judge the overall artistic result, constellation legibility at the intended viewing distances, the balance of the graticule, the mineral mottling versus a cloudy or planetary read, the band's dark face under the preserved key and the fitting refinements.

## Limitations and export/runtime notes

- No GLB, production material conversion, texture baking, LOD, collision or Godot integration is part of Stage 2.
- The PNG atlas is review-ready, not a runtime-optimized texture set. The 88.0 MiB RGBA8 estimate assumes uncompressed upload; a mobile runtime would downscale to 2048 × 1024 (about 22 MiB RGBA8) or use KTX2.
- The emission mask is intentionally separate and static emission is disabled. Runtime magical illumination must enable it deliberately.
- The globe assembly is 31,712 triangles in four meshes. The review scene is 109,014 triangles; the lower asset scene remains 59,104 triangles. These counts include review/context geometry where noted and are not a final in-game budget.
- Human visual acceptance, material behaviour under the final hall lighting, production export, collision and performance remain open. No Stage 3 work is authorized.

## Created and modified files

New Stage 2 source and reproducible tooling:

- `meridian_nexus_stage2.blend`
- `build_meridian_nexus_stage2.py`
- `author_constellations_stage2.py`
- `build_celestial_atlas_stage2.py`
- `check_meridian_nexus_stage2.py`
- `capture_meridian_nexus_stage2_accounting.py`
- `render_review_stage2.py`

New Stage 2 assets and evidence under `review/stage2/` and `textures/stage2/`:

- `review/stage2/constellations.json`
- `review/stage2/texture_accounting.json`
- `review/stage2/stage2_build.json`
- `review/stage2/qa_meridian_nexus_stage2.json`
- `review/stage2/stage2_accounting.json`
- `review/stage2/stage1_2_inspection.json` and `stage1_2_fingerprint.json`
- `review/stage2/verification.md`, `created_modified.md`, `pre_modelling_report.md`, `atlas_annotated.png`, `flattened_atlas.png` and `flattened_emission_mask.png`
- `review/stage2/renders/`, `review/stage2/reference/` and `review/stage2/contact_sheets/`
- `textures/stage2/globe_basecolor.png`, `globe_emission_mask.png`, `globe_roughness.png`, `globe_metallic.png` and `globe_normal.png`

Modified documentation:

- `assets/source/architecture/meridian_nexus/README.md`
- `assets/source/architecture/README.md`
- `docs/production_status.md`
- `docs/reviews/meridian_nexus/README.md`

Preserved unchanged: `meridian_nexus_stage1.blend`, `meridian_nexus_stage1_1.blend`, `meridian_nexus_stage1_2.blend` and their review evidence. All work remains uncommitted; no unrelated workspace change was reset or overwritten.

## Reproduce

```bash
# Author the editable constellation source, then rebuild the atlas.
python3 assets/source/architecture/meridian_nexus/author_constellations_stage2.py
python3 assets/source/architecture/meridian_nexus/build_celestial_atlas_stage2.py

# Build Stage 2 from the preserved Stage 1.2 source.
blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage1_2.blend \
    --python assets/source/architecture/meridian_nexus/build_meridian_nexus_stage2.py

# Check and account for the saved target.
blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage2.blend \
    --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage2.py \
    --python-exit-code 1
blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage2.blend \
    --python assets/source/architecture/meridian_nexus/capture_meridian_nexus_stage2_accounting.py \
    --python-exit-code 1

# Render the Stage 1.2 reference, then the Stage 2 set.
blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage1_2.blend \
    --python assets/source/architecture/meridian_nexus/render_review_stage2.py -- --stage1-2-reference
blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage2.blend \
    --python assets/source/architecture/meridian_nexus/render_review_stage2.py
```

The build refuses to overwrite an existing target. The checks and renders are read-only with respect to the saved `.blend`; the render script removes its temporary cameras, fill and diagnostic material before exiting. ImageMagick (`magick`) is required for the contact sheets, comparison and GIF.
