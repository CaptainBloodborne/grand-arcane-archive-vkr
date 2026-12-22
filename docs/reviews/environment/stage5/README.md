# Meridian Nexus — Stage 5 armillary mechanism and elemental bodies

> **Historical baseline:** Human review (2026-12-13) approved the monument and armillary mechanism in this file and rejected the four mineral bodies. The current body revision is [Stage 5 revision 1](../stage5_revision1/README.md); the acceptance checklist below is retained as history.

**Status: HISTORICAL BASELINE — monument and armillary APPROVED; four mineral bodies REJECTED; production promotion NOT AUTHORIZED.**

Stage 5 replaces the temporary armillary rings, spindle, supports and four elemental spheres with production geometry on a new versioned Blender source. The approved foundation, brass bands, bronze keys, pedestal panels and emblem, Stage 2 Variant C celestial globe, globe UVs and five maps, polar fittings, monument origin and temporary 7.0 m mosaic are preserved. The three measured ring planes keep their composition; the rings are nested at different radii so they no longer intersect, and a new bearing/spindle/guide system closes the documented 0.410 m unsupported gap.

## Review this package

| Item | Path |
| --- | --- |
| Editable Blender source | [`assets/source/architecture/meridian_nexus/meridian_nexus_stage5.blend`](../../assets/source/architecture/meridian_nexus/meridian_nexus_stage5.blend) |
| Build source of truth | [`build_meridian_nexus_stage5.py`](../../assets/source/architecture/meridian_nexus/build_meridian_nexus_stage5.py) |
| Mineral PBR maps and manifest | [`textures/stage5/`](../../assets/source/architecture/meridian_nexus/textures/stage5/) |
| 25 review renders | [`renders/`](renders/) |
| Contact sheets | [`contact_sheets/`](contact_sheets/) |
| Measured geometry and clearances | [`measurements.json`](measurements.json) |
| Component hierarchy and pivots | [`component_manifest.json`](component_manifest.json) |
| Technical report | [`TECHNICAL_REPORT.md`](TECHNICAL_REPORT.md) |
| Checker, build and render evidence | [`qa/`](qa/) |

Open the Blender file and inspect collection `03 | Armillary mechanism (Stage 5)` in scene `Meridian Nexus | Review`. The review cameras and lighting convention are unchanged from the approved Stage 2 source; the file renders with Cycles CPU at 1200 × 1200, 48 samples.

Reproduce the build (the approved Stage 2 source is opened read-only and never saved):

```bash
blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage2_refinement_pass2_c_maximum.blend \
  --python assets/source/architecture/meridian_nexus/build_meridian_nexus_stage5.py
```

Reproduce the technical checks:

```bash
blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5.blend \
  --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage5.py
blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5.blend \
  --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage5_motion.py
```

Reproduce all renders and contact sheets:

```bash
blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5.blend \
  --python assets/source/architecture/meridian_nexus/render_stage5_review.py
blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage2_refinement_pass2_c_maximum.blend \
  --python assets/source/architecture/meridian_nexus/render_stage5_review.py -- --before
python3 assets/source/architecture/meridian_nexus/compose_stage5_review.py
```

## What changed

- **Three production ring assemblies.** Prime band `1.325–1.415 m` radius × `0.0856 m` axial; ecliptic `1.206–1.284 × 0.070 m`; oblique `1.086–1.154 × 0.062 m`. Measured plane normals and the three-ring silhouette are preserved. Nested radii remove the plane-crossing intersection that equal radii would create.
- **Prime ring fixed, two rings movable.** The prime ring is seated in the bearing yoke at the bottom and clamped by the crown hanger at the top. The ecliptic and oblique pivots are prepared for `360°` rotation about their local normals.
- **Support and bearing stack.** Pedestal adapter at `2.710–2.728 m`, octagonal tapered column `2.728–3.000 m`, yoke with ring shoes, lower polar bearing `2.960–3.042 m`, south polar seat `3.060–3.118 m`, south trunnion `3.000–3.136 m`, north trunnion `5.024–5.410 m`, north seat `5.042–5.100 m`, and a compact crown hanger `5.314–5.489 m`.
- **Documented bearing gap resolved.** The `0.055 m` radius trunnions run inside the preserved polar-fitting bores (`0.0602 m`) with `0.0052 m` radial clearance. The south trunnion stops below the globe body; neither trunnion overlaps the globe or its fittings.
- **Four guide rollers.** Forked idler brackets clamp to the prime band inner face at the measured plane-intersection lines and carry two guide wheels per moving ring. Wheel clearances are `0.0016 m` (oblique) and `0.0018 m` (ecliptic).
- **Four mineral bodies on one mounting family.** Fire carnelian, Frost quartz, Nature jade and Arcane fluorite replace the temporary spheres at the measured centres and approximate `0.38 m` diameters. Each uses the same bronze shoe, tapered brass arm and four-claw brass setting; only the mineral material and faceted body differ.
- **PBR mineral materials.** Three `512 × 512` maps per mineral (sRGB base colour, Non-Color roughness, OpenGL +Y tangent normal), metallic constant `0.0`, coat weight `0.54–0.68`, no emission. Antique brass and aged bronze reuse the approved materials.
- **Preserved context.** Foundation, pedestal, globe body, five globe maps, equatorial band, polar fittings, mosaic and monument placement are unchanged; `94/94` preserved objects pass fingerprint comparison.

Build checks pass **8/8**, the independent geometry/package checker passes **28/28**, and the render package covers **25/25** views. Motion is prepared but not animated. A `15°` sweep of the oblique ring, ecliptic ring and globe (24 sampled positions each) reports **0 triangle overlaps** and minimum nearest-surface clearances of `0.030922 m` (oblique ring to minerals), `0.011909 m` (oblique ring to mount parts), `0.306209 m` (ecliptic ring to minerals), `0.196520 m` (ecliptic ring to mount parts) and `0.004 m` (globe to trunnions). This is sampled evidence, not continuous-motion certification or runtime animation.

Measured positions, bboxes, support stack, clearances and motion data are in [`measurements.json`](measurements.json). Object names, origins, parents, pivots and materials are in [`component_manifest.json`](component_manifest.json).

## Review materials

- [Technical report](TECHNICAL_REPORT.md) — design, measured interfaces, validation, render set, PBR export strategy and limits.
- [Renders](renders/) — 5 full monument views, 7 armillary views, 6 elemental views, 4 spatial-readability views and 3 before/after comparisons.
- [Contact sheets](contact_sheets/) — full monument, armillary, elements, spatial readability, before/after and the 25-view master sheet.
- [QA evidence](qa/) — build report, preservation baseline, independent check summary, motion study, render metadata and raw after/before plates.

Key frames:

- [Full monument, front](renders/01_full_monument_front.png)
- [Armillary, three-quarter](renders/06_armillary_three_quarter.png)
- [South bearing and column](renders/10_armillary_bearing_detail.png)
- [Crown hanger](renders/11_armillary_crown_detail.png)
- [Ecliptic guide roller](renders/12_armillary_guide_detail.png)
- [Fire](renders/13_element_fire.png), [Frost](renders/14_element_frost.png), [Nature](renders/15_element_nature.png), [Arcane](renders/16_element_arcane.png)
- [Before/after, front](renders/23_compare_full_front.png)
- [Master contact sheet](contact_sheets/00_stage5_master_contact_sheet.png)

## Acceptance checklist

- [ ] The three nested ring assemblies preserve the measured composition and read as one armillary rather than three separate hoops.
- [ ] The bearing stack, trunnions, crown hanger and guide rollers resolve the unsupported gap coherently.
- [ ] The four mineral bodies read as Fire, Frost, Nature and Arcane through material and colour, not through unrelated mechanisms.
- [ ] The shoe–arm–claw mounting family is visually consistent across all four elements.
- [ ] The atlas remains visible between the rings; the rings do not dominate or hide the globe.
- [ ] The preserved foundation, pedestal, globe, mosaic and monument placement are unchanged and acceptable.
- [ ] The `360°` rotation preparation and documented clearances are adequate for future motion.
- [ ] Stage 5 may proceed to production export/integration, or the mechanism should be revised first.

## Explicitly out of scope

Production promotion; Godot GLB export or scene integration; animation, gameplay, collision or interaction changes; global lighting, bloom, particles, emission or custom shaders; redesign of the foundation, pedestal, globe, atlas, equatorial band, polar fittings, mosaic, stairs or hall; overwriting earlier revisions; and any commit without explicit authorization. These require separate human authorization.

Human visual acceptance of Stage 5 remains pending. Technical checks and renders cannot substitute for the owner’s review.
