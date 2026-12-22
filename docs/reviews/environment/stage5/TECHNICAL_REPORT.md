# Meridian Nexus — Stage 5 armillary mechanism technical report

**Date:** 2026-12-13<br>
**Scope:** Replace the temporary armillary rings, spindle, supports and four elemental spheres with production geometry, materials and rotation-ready pivots on a new versioned Blender source. Preserve the approved foundation, pedestal, Stage 2 Variant C celestial globe, mosaic and monument placement.<br>
**Status:** **HISTORICAL BASELINE.** Human review (2026-12-13) approved the monument and armillary mechanism and rejected the four mineral bodies; the contained-body revision is [`review/stage5_revision1`](../stage5_revision1/README.md). Production promotion, Godot export/integration and animation **remain unauthorized**.

The approved Stage 2 Pass 2 Variant C source (SHA-256 `f417ca09cf7a9154f1da3585d34e1ec748f268f544e226232d51de4f812cc343`) is the immutable base. The Stage 5 build opens it, fingerprints 94 preserved objects and their materials/images, replaces only the temporary armillary collection and saves `meridian_nexus_stage5.blend` beside it. The approved source is never saved or overwritten. All repository work remains uncommitted.

## 1. Frozen baseline and authority

Stage 5 treats the measured temporary armillary as the geometry authority, not the illustrative concept boards. The measured assembly envelope is `1.558735 m` maximum radial extent and `Z 2.665973–5.500 m`. The new mechanism occupies `X ±1.415`, `Y ±1.1315`, `Z 2.710–5.495 m`; all production rings and supports stay inside that envelope, and the elemental bodies preserve the measured outer extent.

Frozen values re-verified in the Stage 5 checker:

| Element | Frozen value |
| --- | --- |
| Foundation | `3.500031 × 3.500031 × 0.720 m`, flat-to-flat octagon, origin at floor centre |
| Pedestal top / armillary seat | `Z = 2.710 m`; bearing hub cap interface preserved |
| Globe body | `1.880 m` diameter, radius `0.940 m`, centre `(0, 0, 4.080)` Blender / `(0, 4.080, 0)` Godot |
| Globe body Z range | `3.140–5.020 m` |
| Equatorial band | `1.920 × 0.050 m`, `Z 4.055–4.105 m` |
| Polar fittings | `0.170 × 0.170 × 0.040 m`, bore radius `0.0602 m`; south `Z 3.120–3.160`, north `Z 5.000–5.040` |
| Mosaic | `7.000 m` diameter, `Z 0.002–0.017 m`, temporary context preserved |
| Temporary armillary authority | radius `1.558735 m`, `Z 2.665973–5.500 m` |
| Hall ceiling | `9.500 m`; monument remains `4.005 m` below it |

Preserved evidence includes the 19 constellation groups, their annotations and the five atlas maps (base colour, roughness, metallic, normal, emission mask). The checker re-hashes all five maps at their original resolutions and colour spaces and confirms the globe body and fittings are byte-identical to the approved source. No globe UV, palette, material, texture or geometry was edited.

The measured ring plane normals are preserved exactly:

- Prime: `(0, -1, 0)` — the fixed vertical ring.
- Oblique: `(-0.419857, -0.874620, -0.242405)`, normalized.
- Ecliptic: `(-0.103889, 0.496880, -0.861578)`, normalized.

## 2. Deliverables

| Deliverable | Path |
| --- | --- |
| Versioned Stage 5 Blender source | `assets/source/architecture/meridian_nexus/meridian_nexus_stage5.blend` |
| Build and internal validation script | `assets/source/architecture/meridian_nexus/build_meridian_nexus_stage5.py` |
| Read-only geometry/package checker | `assets/source/architecture/meridian_nexus/check_meridian_nexus_stage5.py` |
| 15° motion sweep | `assets/source/architecture/meridian_nexus/check_meridian_nexus_stage5_motion.py` |
| PBR map generator and manifest | `assets/source/architecture/meridian_nexus/generate_stage5_textures.py`, `textures/stage5/` |
| Render and composition scripts | `render_stage5_review.py`, `compose_stage5_review.py` |
| Measured geometry and clearances | `review/stage5/measurements.json` |
| Component hierarchy, origins and pivots | `review/stage5/component_manifest.json` |
| 25 review renders | `review/stage5/renders/` |
| Contact sheets | `review/stage5/contact_sheets/` |
| QA evidence | `review/stage5/qa/` |
| This report | `review/stage5/TECHNICAL_REPORT.md` |
| Review entry point and checklist | `review/stage5/README.md` |

The Stage 5 collection contains **49 objects: 41 meshes and 8 empties**, totalling **52,664 triangles / 27,778 vertices**. The eight empties are the armillary origin, three ring pivots and four fixed element pivots. Fifteen temporary armillary objects and four temporary materials were removed; the temporary collection name is gone.

## 3. Implemented mechanism

### 3.1 Nested ring assemblies

Equal-radius rings intersect at their four plane crossings. Inspection of the measured temporary geometry confirmed that conflict, so Stage 5 keeps the measured planes and three-ring silhouette but nests the rings radially. The Prime ring retains the measured radial band; the ecliptic takes the middle shell and the oblique the inner shell. This is the minimum geometric correction needed to give each ring a continuous, physically buildable band.

| Ring | Inner radius | Outer radius | Axial thickness | Segments | Pivot / motion |
| --- | --- | --- | --- | --- | --- |
| Prime | `1.325 m` | `1.415 m` | `0.0856 m` (`±0.0428`) | 192 | `MN5 | Pivot | Prime ring (fixed)`, fixed |
| Ecliptic | `1.206 m` | `1.284 m` | `0.0700 m` (`±0.0350`) | 160 | `MN5 | Pivot | Ecliptic ring`, `360°` local Z |
| Oblique | `1.086 m` | `1.154 m` | `0.0620 m` (`±0.0310`) | 160 | `MN5 | Pivot | Oblique ring`, `360°` local Z |

All three bands share the same centre `(0, 0, 4.080)` and use a stepped brass/bronze profile with bronze edge rails. The Prime band carries inlaid outer keys at 0°, 180° and 270°, face keys and graduations; the inner rings carry 96 graduations and 12 face keys around their circumference. The Prime band is trimmed horizontally at `Z = 2.780 m` so both ring ends sit inside the bearing-yoke shoes rather than passing through the yoke. Its crown remains at `Z = 5.495 m` and is clamped by the upper hanger.

Measured pairwise band clearance:

| Pair | Minimum distance |
| --- | --- |
| Prime ↔ oblique | `0.170414 m` |
| Prime ↔ ecliptic | `0.040369 m` |
| Oblique ↔ ecliptic | `0.051434 m` |

The three-ring composition is unchanged: the Prime ring stays vertical, and the oblique/ecliptic planes keep their measured orientations. The atlas remains visible between the rings; no ring is widened into a drum or closed with a solid web.

### 3.2 Bearing, spindle and support stack

The Stage 3 report left a `0.410 m` unsupported bearing-to-globe gap: the temporary spindle was excluded from the approved 41-mesh export, and nothing carried the globe. Stage 5 closes that gap with a continuous, serviceable stack that uses the existing pedestal hub cap and the preserved polar fittings as real interfaces.

| Part | Measured Z range | Interface / role |
| --- | --- | --- |
| Pedestal bearing adapter | `2.710–2.728 m`, radius `0.185 m` | Flat seat on `Pedestal | Bearing hub cap` |
| Central tapered column | `2.728–3.000 m` | Octagonal bronze column, taper radius `0.170 → 0.096 m`; brass lower and upper collars |
| Bearing yoke | `2.720–2.860 m` | Clamp collar, two tapered arms to ±`0.455 m` shoes; cups the trimmed Prime ring ends at `Z = 2.780 m` |
| Lower polar bearing | `2.960–3.042 m` | Bronze bearing around the south trunnion |
| South polar seat | `3.060–3.118 m` | Bearing seat below the preserved south fitting, `0.002 m` gap |
| South trunnion | `3.000–3.136 m`, radius `0.055 m` | Runs in the `0.0602 m` fitting bore; stops `0.004 m` below the globe body |
| North trunnion | `5.024–5.410 m`, radius `0.055 m` | Runs through the fitting bore to the crown hanger; brass collar at `5.390–5.410 m` |
| North polar seat | `5.042–5.100 m` | Seat above the preserved north fitting |
| Upper bearing bridge | `5.314–5.489 m` | Compact saddle hanger over the Prime crown, two straps around the north trunnion, bearing collar |

The south trunnion has **no top collar**: a collar would enter the preserved globe body. Both trunnions keep `0.0052 m` radial clearance inside the fitting bores. Triangle-overlap checks report **0** intersections between any support/trunnion and the globe body, equatorial band or polar fittings. The globe body ends at `Z = 5.020 m`; the north trunnion starts `0.004 m` above it at `5.024 m`, and the south trunnion stops `0.004 m` below the `3.140 m` body start at `3.136 m`.

The crown hanger is deliberately compact rather than a long crossbar. Its saddle spans `0.280 m` across the narrow top of the Prime band, with two straps at ±`0.072 m` and a bearing collar around the fixed north trunnion. It carries the top of the fixed ring without obscuring the atlas.

### 3.3 Ring guide rollers

Each moving ring is supported at its two measured plane-intersection lines by a forked idler bracket clamped to the inner face of the Prime band. The fork plates straddle the moving band on its own normal axis, so the guide wheel can spin clear of both band faces and the Prime ring.

| Guide | Wheel centres (radius from globe centre) | Wheel size | Wheel-to-band clearance | Fork-to-band clearance |
| --- | --- | --- | --- | --- |
| Oblique | `1.1695 m` (2 wheels) | radius `0.014 m`, width `0.030 m` | `0.001622 m` | `0.002 m` |
| Ecliptic | `1.2995 m` (2 wheels) | radius `0.014 m`, width `0.030 m` | `0.001771 m` | `0.002 m` |

The brackets are fixed to the Prime pivot and touch the Prime band at the clamp (`0.000 m` oblique, `0.000192 m` ecliptic). That contact is intentional seating, not a clearance failure. Each wheel is tagged `rotation_axis = LOCAL_Z`, `allowed_rotation_deg = 360`, `axle_clearance_m = 0.0005`.

### 3.4 Elemental bodies and one mounting family

The four measured centres are preserved exactly (error `0.0 m`). Each body is a faceted icosphere with a flattened crown, `0.380 m` nominal diameter, scaled `0.97–1.02` per axis and rotated about its outward axis. All four centres lie on the measured great circle at radius `1.370157 m` from the globe centre.

| Element | Centre (Blender) | Measured bbox diameter | Material |
| --- | --- | --- | --- |
| Fire | `(-1.202458, -0.260365, 4.683022)` | `0.370 × 0.370 × 0.352 m` | `MN5 | Fire carnelian` |
| Frost | `(1.202458, 0.260365, 3.476977)` | `0.366 × 0.370 × 0.363 m` | `MN5 | Frost quartz` |
| Nature | `(-0.651755, 0.629050, 3.051971)` | `0.370 × 0.377 × 0.352 m` | `MN5 | Nature jade` |
| Arcane | `(0.651755, -0.629050, 5.108029)` | `0.370 × 0.377 × 0.352 m` | `MN5 | Arcane fluorite` |

The four bodies share one design family, named `shoe_tapered_arm_claw_setting` in the component manifest:

1. a bronze **mount shoe** clamped to the near face of the fixed Prime band at a `1.345 m` radial line (the same shoe radius for all four; Nature/Arcane use a longer arm because their centres project at `1.217 m`);
2. a tapered brass **mount arm** running from the shoe toward the mineral body (`0.287765 m` for Fire/Frost, `0.354979 m` for Nature/Arcane);
3. a brass **four-claw setting** with three radial struts, a hub and a collar ring; the collar plane is parallel to the Prime band so the setting stays clear of the oblique band;
4. the faceted **mineral body**, held at the measured centre.

Identity comes from the mineral material and body colour, not from four unrelated mechanisms. The measured mount-to-band and gem-to-band clearances are:

| Element | Gem → Prime | Gem → oblique | Claw setting → oblique |
| --- | --- | --- | --- |
| Fire | `0.033516 m` | `0.378843 m` | `0.329482 m` |
| Frost | `0.035538 m` | `0.379390 m` | `0.329482 m` |
| Nature | `0.410907 m` | `0.036666 m` | `0.012012 m` |
| Arcane | `0.411239 m` | `0.031117 m` | `0.012012 m` |

### 3.5 Hierarchy, origins and pivots

- `Armillary | origin` at `(0, 0, 2.650)` is the preserved reference empty and collection root; it is not a mechanism pivot. The mechanism is carried by the Prime pivot at `(0, 0, 4.080)`.
- All three ring pivots are at `(0, 0, 4.080)`; each pivot’s local Z is its ring-plane normal. Prime is fixed; oblique and ecliptic are rotation-ready.
- Ring bands, graduations and face keys are direct children of their pivot with identity local transform. The band mesh is modelled around the local origin, so a pivot rotation spins the ring without translation.
- All supports, trunnions, guide brackets and element mounts are children of the fixed Prime pivot, preserving their world positions when the moving rings turn.
- `GlobePivot` remains at `(0, 0, 4.080)` with the preserved four globe children and identity rotation; Stage 5 only tags it `globe_spin`, `allowed_rotation_deg = 360`, documented clearance `0.126 m`.
- The four element `| Fixed pivot` empties are children of the Prime pivot at the measured centres; the mineral bodies and settings are parented to them.

Documented motion:

| Assembly | Axis | Allowed rotation | Basis |
| --- | --- | --- | --- |
| Globe | local Z (vertical polar axis) | `360°` | Globe band outer radius `0.960 m`; oblique inner radius `1.086 m`; `0.126 m` radial clearance |
| Prime ring | local Z (normal) | `0°` fixed | Seated in yoke and crown hanger |
| Oblique ring | local Z (normal) | `360°` | Nested inside Prime and outside globe; guide rollers |
| Ecliptic ring | local Z (normal) | `360°` | Nested between Prime and oblique; guide rollers |
| Guide wheels | local Z | `360°` | `0.0005 m` axle clearance |

The 15° motion sweep is recorded in `review/stage5/qa/motion_study.json`. It rotates each moving pivot through 24 positions, rebuilds the evaluated moving geometry and tests triangle overlap against every static Stage 5 mesh and the preserved globe, plus bidirectional nearest-surface distances to the gems, claw settings and trunnions.

**Result: PASS.** The sweep rotates each pivot about its authored local Z while preserving the quaternion that orients the ring plane; it does not overwrite the pivot basis. Across 24 positions per pivot there are **0 triangle overlaps** against every static Stage 5 mesh and the preserved globe. Minimum nearest-surface clearances are: oblique ring to minerals `0.030922 m` and to mount parts `0.011909 m`; ecliptic ring to minerals `0.306209 m` and to mount parts `0.196520 m`; globe to trunnions `0.004 m`. The clearance criteria are `0.010 m` (minerals), `0.005 m` (mounts) and `0.0035 m` (trunnions, a tolerance around the nominal `0.004 m` axle gap).

## 4. Materials and PBR export strategy

### 4.1 Material hierarchy

The new mechanism uses only the two approved metals plus four mineral materials:

| Family | Material | Source | Notes |
| --- | --- | --- | --- |
| Antique brass | `MN | Antique brass` | Preserved | Ring rails, trunnions, collars, keys, claw settings, wheel bodies |
| Aged bronze | `MN | Aged bronze` | Preserved | Ring edge bands, column, yoke arms/shoes, brackets, seats |
| Fire mineral | `MN5 | Fire carnelian` | New | sRGB base colour + roughness + tangent normal; metallic `0.0`; coat `0.58` |
| Frost mineral | `MN5 | Frost quartz` | New | As above; coat `0.66` |
| Nature mineral | `MN5 | Nature jade` | New | As above; coat `0.54` |
| Arcane mineral | `MN5 | Arcane fluorite` | New | As above; coat `0.68` |

No active emission, bloom, particles, animated material values or custom shaders were introduced. The preserved globe material keeps its emission mask linked with **Emission Strength 0.0**. The global lights, world environment, colour management and review camera convention are unchanged. The review scene uses Cycles CPU, `1200 × 1200`, 48 samples, AgX Medium High Contrast, denoising on.

### 4.2 Mineral map set

`textures/stage5/` contains 12 PNG maps (`RGB8`, `512 × 512`) and `manifest.json`:

| Role | Encoding | Colour space | Notes |
| --- | --- | --- | --- |
| Base colour | PNG RGB | `sRGB` | Dark/mid/light mineral ramp with grain and vein structure |
| Roughness | PNG RGB (grayscale) | `Non-Color` | Fire `0.10–0.20`, Frost `0.06–0.15`, Nature `0.12–0.22`, Arcane `0.08–0.16` |
| Normal | PNG RGB | `Non-Color` | OpenGL tangent space, +Y up, strength `1.0` |

Metallic is a constant `0.0`, so no metallic map is baked. Each material uses one Principled BSDF with UV-driven image nodes, a tangent-space Normal Map node at strength `1.0`, specular IOR `1.55`, coat roughness `0.045`, emission strength `0.0` and alpha `1.0`. The maps are tileable; the UV layout is a box projection on each part, sufficient for mineral grain at review scale.

### 4.3 Export strategy

The Stage 5 export path is documented, not executed (Godot export/integration is out of scope). It follows the approved Stage 3 convention: the GLB carries geometry, hierarchy, material slots, UVs, normals and tangents, while maps are copied byte-for-byte beside the model and referenced by the runtime material resources. No images are embedded, so there is one compressed texture set and no duplicate payload.

For the four minerals:

1. Keep the Principled BSDF graph because it is the glTF exporter’s supported path.
2. Export the base-colour PNG as `baseColorTexture` in sRGB. Do not bake lighting into it.
3. Export the grayscale roughness PNG as the roughness input. The glTF exporter writes the standard metallic-roughness texture with roughness in the green channel and metallic in the blue channel; metallic remains factor `0.0`, so the blue channel is neutral. If a pre-packed map is supplied instead, preserve that channel order and the `0.0` metallic factor.
4. Export the normal PNG as `normalTexture` with OpenGL +Y convention, scale `1.0`. Do not flip green for Godot/glTF.
5. Keep double-sided off; the meshes are closed and outward-oriented.
6. Leave coat weight and coat roughness as Blender-only review values; glTF has no clear-coat slot in the core material. For runtime, use the mineral roughness map and the `0.0` metallic value, and accept the loss of the thin coat highlight unless a separate extension is authorized.
7. Keep emission off; no emissive texture is exported for Stage 5.
8. Brass and bronze remain the existing approved flat/rough material approximations; do not introduce new procedural textures for them in the Stage 5 export.

This strategy is forward-compatible with the Stage 3 material conversion, but the actual GLB export, runtime material conversion and Godot scene integration remain a separate authorization.

## 5. Validation

### 5.1 Build validation

```bash
blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage2_refinement_pass2_c_maximum.blend \
  --python assets/source/architecture/meridian_nexus/build_meridian_nexus_stage5.py
```

Result: **8/8 build checks PASS**. The build verifies `41` new meshes, watertight/outward topology, the six-material set, four mineral centres, three ring pivots, the `94/94` preservation fingerprint and the presence of the three band objects. Report: `review/stage5/qa/build_summary.json`.

### 5.2 Independent geometry and package checker

```bash
blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5.blend \
  --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage5.py
```

The checker is read-only and never saves the `.blend`. It re-hashes the approved source, rebuilds the measured manifests and writes `qa/check_summary.json`. It checks:

- collection counts and absence of the 15 temporary objects and four temporary materials;
- `94/94` preserved objects, their parents, collection membership, world matrices, mesh hashes and materials, plus all preserved material definitions and image metadata;
- three band radii, pivots at the globe centre, preserved plane normals and `LOCAL_Z` rotation tags;
- ring clearances, support stack Z ranges, crown hanger and yoke interfaces;
- four mineral centres, diameters, materials and mount tags;
- gem/mount/guide clearances and zero triangle overlap between supports/trunnions and the preserved globe;
- watertight topology, non-manifold/boundary/degenerate counts, outward normals (positive signed volume), UV0 coverage in `0–1`, and allowed materials on every mesh;
- four mineral materials with exactly three maps each, correct colour spaces, metallic `0.0`, emission `0.0`, Normal Map node and texture file hashes/sizes;
- the five preserved globe maps at their original resolutions, colour spaces and SHA-256 hashes;
- pivot motion metadata and the render/contact-sheet/document package.

The final full-run result is **28/28 PASS** in `qa/check_summary.json`, including the five package checks for files, 25 renders, motion study, six contact sheets and documents. The geometry-only intermediate run passed 23/23 checks.

### 5.3 Motion study

```bash
blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5.blend \
  --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage5_motion.py
```

Result: **PASS**; details in `qa/motion_study.json` and summarized in §3.5. The sweep is a sampled proof at 15° steps, not a continuous-motion certification.

### 5.4 Render package

The 22 single-view Stage 5 renders and the three raw after frames for views 23–25 are `1200 × 1200`, 48 samples, Cycles CPU; the three identical-camera before views are also `1200 × 1200`. The final before/after plates in `renders/23–25` are `2420 × 1350`, with raw after frames preserved in `qa/after/`. Hash and camera metadata are in `qa/render_stage5.json` and `qa/render_before.json`. The package check verifies all 25 view IDs and hashes, the three before hashes, the three plates and the six contact sheets.

### 5.5 Regression evidence

Stage 5 changes no Godot scene, script, shader or project setting. The repository-level regressions recorded for Stage 4 are therefore expected to be unchanged; they are re-run for this package and recorded with the final evidence:

| Check | Command | Result |
| --- | --- | --- |
| MVP smoke | `godot --headless --path . res://tests/smoke.tscn` | `SMOKE PASS`, exit 0; shutdown diagnostics remain 68 leaked ObjectDB instances and 2 resources in use |
| Sandbox routes | `godot --headless --fixed-fps 60 --path . --script res://tools/check_sandbox_routes.gd` | `SANDBOX ROUTES PASS`, exit 0 |
| Sandbox gameplay capacity | `godot --headless --fixed-fps 60 --path . --script res://tests/check_level_sandbox.gd` | Pre-existing failure, unchanged: 7 shelves / 9 slots / 8 items vs expected 6 / 8 |
| Whitespace | `git diff --check` | Exit 0 |

Pre-existing shutdown diagnostics remain **68 leaked ObjectDB instances** and **2 resources still in use**.

## 6. Render set

| Group | Files | Views |
| --- | --- | --- |
| Full monument | `01–05` | Front, three-quarter, rear three-quarter, west lateral, east lateral |
| Armillary | `06–12` | Three-quarter, front, rear, top three-quarter, south bearing/column, crown hanger, ecliptic guide roller |
| Elements | `13–18` | Fire, Frost, Nature, Arcane, south-east group, north-west group |
| Spatial readability | `19–22` | 5 m eye-level approach, hall context, high three-quarter with mosaic, 5 m east eye-level |
| Before/after | `23–25` | Front, three-quarter and south bearing; identical cameras and lighting between the approved Stage 2 source and Stage 5 |

Contact sheets: `00_stage5_master_contact_sheet.png`, `01_full_monument_contact_sheet.png`, `02_armillary_contact_sheet.png`, `03_elements_contact_sheet.png`, `04_spatial_readability_contact_sheet.png`, `05_before_after_contact_sheet.png`.

## 7. Visual observations

These are observations from the rendered images, not human acceptance:

- **Full monument and armillary views.** The three nested bands read as one armillary rather than three separate hoops. The Prime ring holds the vertical silhouette, the ecliptic and oblique rings cross it at the measured planes, and the atlas remains visible between the bands. The crown hanger and bearing yoke stay compact enough that the globe remains the dominant mass.
- **South bearing and column.** The adapter, octagonal tapered column, yoke shoes and lower polar bearing read as a continuous load path from the pedestal top to the globe. The trimmed Prime band ends sit inside the shoes instead of passing through the yoke. The south trunnion and seat are visible as a machined bearing rather than a floating spindle.
- **Crown hanger.** The saddle clamp and two straps read as a compression fitting over the Prime crown, with the north trunnion collar above the preserved fitting. There is no long crossbar across the atlas.
- **Guide roller.** The forked bracket, axle and wheel read as a small idler assembly. The wheel is tangent to the band and the fork straddles it; graduations and face keys remain legible around the guide.
- **Minerals.** Fire is a deep red faceted carnelian with dark vein webbing; Frost is a pale blue quartz with strong wavy banding; Nature is a dark green jade with white facet highlights; Arcane is a near-black violet fluorite with bright veins. The claw settings are visible around each body, and the same shoe/arm/claw vocabulary is recognisable across all four.
- **Group views.** The south-east view shows Fire, Frost and Arcane, with Nature behind the globe; the north-west view shows all four, although Arcane is partly occluded by the crown hanger. These are framing limitations of the fixed measured positions and camera azimuths, not missing bodies. Nature and Arcane read darker than Fire and Frost at distance under the unchanged review lighting.
- **Spatial views.** At 5 m eye level the monument silhouette and the Fire, Frost and Arcane accents read; Nature is hidden behind the globe at this azimuth, and individual mineral colour and atlas linework are subdued. The “hall context” frames show the dark Blender review floor, not the final Godot hall architecture or lighting; hall integration remains Stage 4 evidence and the global lighting is intentionally unchanged.
- **Before/after plates.** The Stage 2 before frames show equal-radius rings crossing each other, pastel spheres and a spindle that stops below the globe. The Stage 5 frames show nested rings, a continuous bearing stack, guide rollers and saturated faceted minerals. The pedestal, foundation, globe body, atlas artwork, equatorial band and mosaic are visually unchanged.

## 8. Human acceptance checkpoint

Review the 25 renders and the editable source, then decide:

- Does the nested three-ring assembly preserve the intended armillary composition and keep the atlas readable?
- Is the bearing/column/trunnion/crown-hanger system coherent, and does it convincingly close the old unsupported gap?
- Do the guide rollers and seating shoes read as believable mechanical supports rather than decoration?
- Do the four mineral bodies read as Fire, Frost, Nature and Arcane with a consistent mounting family?
- Are the brass/bronze balance, mineral colours and polished-material response acceptable under the existing review lighting?
- Are the documented rotation ranges and clearances sufficient for the future animation pass?
- Should Stage 5 proceed to a separately authorized export/integration step, or be revised first?

**Production promotion is not part of this checkpoint.** No Godot scene, GLB, gameplay rule, lighting setting or animation was changed.

## 9. Unresolved issues and limits

1. **Human visual acceptance is pending.** No owner approval of Stage 5 exists.
2. **No production promotion.** The mechanism exists only in the Stage 5 Blender review file.
3. **No export executed.** The PBR strategy is documented; the GLB and Godot material conversion are not produced or validated.
4. **No animation.** Pivots and tags are prepared, and the 15° sweep proves sampled clearance, but no keyframes, drivers, easing, speed limits or runtime motion were authored.
5. **Discrete motion proof.** The sweep samples 24 positions per pivot. Rotational symmetry makes the bands representative, but graduation/key geometry is only sampled at those steps.
6. **Guide contact is nominal.** Wheel-to-band clearance is `1.6–1.8 mm`; in a real mechanism this would be a preloaded contact or a running fit, not a zero-load review approximation. Bearing friction, wear, tolerances and material strength were not engineered.
7. **Coat is Blender-only.** The thin clear coat on the minerals has no core glTF slot; runtime appearance will differ slightly.
8. **Review lighting is not final.** Global lighting and environment were intentionally untouched. The dark hall response and atlas readability at distance remain the same open questions recorded in Stages 3 and 4.
9. **Texture resolution.** The mineral maps are `512 × 512` and tileable; close-up grain is intentionally restrained. Higher-resolution maps would be a separate art decision.
10. **Evidence limits.** Headless checks establish geometry, hashes, topology, materials and sampled clearances, not visual quality or human preference. The renders were inspected as images; no human playtest or target-hardware certification was performed.
11. **Git scope.** The Stage 5 source, textures and review package are untracked. `git diff --check` covers tracked modifications only, and no commit was made.
