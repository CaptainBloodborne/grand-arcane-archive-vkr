# Meridian Nexus — Stage 5 Revision 1: contained elemental bodies

**Status: monument and armillary mechanism APPROVED (human, 2026-12-13). The four Stage 5 mineral bodies are REJECTED. The replacement contained elemental bodies are IMPLEMENTED and technically VERIFIED; human visual acceptance is PENDING. Production promotion, export, Godot integration, animation, bloom, particles and scene-lighting changes are NOT AUTHORIZED.**

> The revision succeeds only if the elemental bodies now read as magical elemental powers contained inside the Meridian Nexus, not decorative stones.

Revision 1 replaces only the four rejected mineral bodies. The approved monument, armillary rings, support/bearing stack, guide rollers, body centres and the existing shoe / tapered-arm / four-claw mounts are preserved byte-for-byte where the checker can fingerprint them. No new cage, equator ring, lighting, bloom, particle system or animation was added.

## Review this package

| Item | Path |
| --- | --- |
| Editable Blender source | [`meridian_nexus_stage5_revision1.blend`](../../assets/source/architecture/meridian_nexus/meridian_nexus_stage5_revision1.blend) |
| Build source of truth | [`build_meridian_nexus_stage5_revision1.py`](../../assets/source/architecture/meridian_nexus/build_meridian_nexus_stage5_revision1.py) |
| Geometry/package checker | [`check_meridian_nexus_stage5_revision1.py`](../../assets/source/architecture/meridian_nexus/check_meridian_nexus_stage5_revision1.py) |
| Motion checker | [`check_meridian_nexus_stage5_revision1_motion.py`](../../assets/source/architecture/meridian_nexus/check_meridian_nexus_stage5_revision1_motion.py) |
| 13 review renders | [`renders/`](renders/) |
| Before/after plate | [`renders/14_before_after_orb_revision.png`](renders/14_before_after_orb_revision.png) |
| Contact sheets | [`contact_sheets/`](contact_sheets/) |
| Measured geometry and clearances | [`qa/measurements_revision1.json`](qa/measurements_revision1.json) |
| Component hierarchy and pivots | [`qa/component_manifest_revision1.json`](qa/component_manifest_revision1.json) |
| Check, motion, build and render evidence | [`qa/`](qa/) |

Open the Blender file and inspect collection `03 | Armillary mechanism (Stage 5)` in scene `Meridian Nexus | Review`. The review scene, cameras and five-light convention are unchanged from the approved Stage 5 source; renders use Cycles CPU at 1200 × 1200, 48 samples, AgX Medium High Contrast, no compositor.

Reproduce the revision (the rejected Stage 5 blend is opened read-only and never saved):

```bash
blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5.blend \
  --python assets/source/architecture/meridian_nexus/build_meridian_nexus_stage5_revision1.py
```

Reproduce the technical checks:

```bash
blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5_revision1.blend \
  --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage5_revision1.py
blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5_revision1.blend \
  --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage5_revision1_motion.py
```

Reproduce the renders and review plates:

```bash
blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5_revision1.blend \
  --python assets/source/architecture/meridian_nexus/render_stage5_revision1_review.py
blender -b assets/source/architecture/meridian_nexus/meridian_nexus_stage5.blend \
  --python assets/source/architecture/meridian_nexus/render_stage5_revision1_review.py -- --before
python3 assets/source/architecture/meridian_nexus/compose_stage5_revision1_review.py
```

## What changed

- **Four bodies only.** The rejected faceted minerals, their four materials and 12 mineral maps are removed. Fire, Frost, Nature and Arcane receive one new glass containment shell and one new static-emission energy core each; the existing bronze shoe, tapered brass arm and four-claw setting are reused unchanged and the body centres, pivots and parent hierarchy are unchanged.
- **One containment family.** Every body is a closed `0.380 m` soda-lime-style glass shell — roughness `0.06`, IOR `1.08`, specular IOR level `0.30`, transmission `1.0`, thin wall — with a bright elemental heart and radiating, element-specific forms that fill most of the interior. Claws seat into the glass by `≈0.0001 m` so the orbs read as mounted, not floating.
- **Fire.** 33 sharp-tipped flame tongues in four crowns (outer, middle, tall, inner) plus five low licks and 45 embers around a yellow-orange molten heart. Emission ramps from deep orange at the base to hot yellow at the tips.
- **Frost.** Two intersecting six-arm snowflake stars with axial spikes, a white-hot centre, crystal shards and cold dust. Blue-white emission with a pale core.
- **Nature.** Five curved branches with twigs, outward leaves, roots and drifting spores around a smaller green heart with a pollen centre. Greener and more organic than the other three, without reading as an inert plant.
- **Arcane.** Three tilted rune rings, eight thick hard-kinked lightning bolts (half forked), glowing plasma nuclei, rune shards and spark nodes around a deep violet core. Saturated electric-violet bolts read against the darker plasma.
- **Static energy shading.** Principled lit base tinted at `0.34 ×` the emission colour, static procedural emission noise, and a grazing-angle rim falloff of `0.78–1.08`. No image textures, bloom, particles or animation. Cores are hidden from diffuse and shadow rays but visible to camera and transmission so the glass reads as containment rather than a lamp.
- **Approved structure untouched.** Prime, oblique and ecliptic bands, bearing/support stack, trunnions, crown hanger, guide rollers, foundation, pedestal, globe, five atlas maps, polar fittings and mosaic are preserved. `138/138` preserved-object fingerprints pass; the Stage 5 source hash is enforced before and during the build.

## Measured containment

| Element | Shell diameter (m) | Core max radius (m) | Core–shell gap (m) | Nearest shell–band (m) | Seating |
| --- | --- | --- | --- | --- | --- |
| Fire | 0.380000 | 0.149399 | 0.040439 | Prime `0.027565` | claw, shoe and arm contact by design |
| Frost | 0.380000 | 0.153307 | 0.036498 | Prime `0.027565` | claw, shoe and arm contact by design |
| Nature | 0.380000 | 0.160000 | 0.029658 | Oblique `0.026282` | claw only |
| Arcane | 0.380000 | 0.151397 | 0.038190 | Oblique `0.026282` | claw only |

The claw settings, shoe and arm are the only permitted intersections; the checker reports no overlaps with rings, globe, fittings or any other Stage 5 mesh at rest.

## Verification evidence

- Build: **9/9 checks pass** (`preservation.fingerprints`, `old_bodies.removed`, `mesh.topology_normals_uvs`, `elements.identity_geometry_clearance`, `orbs.static_emission_policy`, `materials.glass`, `materials.energy`, `materials.identity_palette`, `scene.lighting_unchanged`). Evidence: [`qa/build_summary_revision1.json`](qa/build_summary_revision1.json).
- Independent geometry/package checker: **24/24 checks pass** in full mode, including package renders, matched before renders, comparison plate, contact sheet and review documents. Evidence: [`qa/check_summary_revision1.json`](qa/check_summary_revision1.json).
- Motion: a `15°` sweep of the oblique ring, ecliptic ring and globe (24 sampled positions each) reports **0 triangle overlaps** and a `PASS`. Minimum nearest-surface clearances are `0.026136 m` (oblique ring to shells), `0.127159 m` (oblique ring to mount parts) and `0.004 m` (globe to trunnions). This is sampled evidence, not continuous-motion certification. Evidence: [`qa/motion_study_revision1.json`](qa/motion_study_revision1.json).
- Renders: 13 after views, 2 matched before views, one before/after plate and three contact sheets, listed below, with dimensions, samples and SHA-256 in [`qa/render_revision1.json`](qa/render_revision1.json) and [`qa/render_before_revision1.json`](qa/render_before_revision1.json).

Measured positions, shells, cores, clearances, materials and ray visibility are in [`qa/measurements_revision1.json`](qa/measurements_revision1.json). Object names, parents, pivots and mount inheritance are in [`qa/component_manifest_revision1.json`](qa/component_manifest_revision1.json).

## Review materials

Element close-ups:

- [Fire](renders/01_element_fire.png)
- [Frost](renders/02_element_frost.png)
- [Nature](renders/03_element_nature.png)
- [Arcane](renders/04_element_arcane.png)

Groups and armillary:

- [South-east group](renders/05_elements_group_south_east.png)
- [North-west group](renders/06_elements_group_north_west.png)
- [Armillary three-quarter](renders/07_armillary_three_quarter.png)
- [Armillary front](renders/08_armillary_front.png)
- [Armillary rear](renders/09_armillary_rear.png)
- [Mount integration close-up](renders/10_armillary_mechanical_detail.png)

Monument:

- [Front](renders/11_monument_front.png)
- [Three-quarter](renders/12_monument_three_quarter.png)
- [Hall context](renders/13_hall_context.png)

Comparison and sheets:

- [Before/after orb revision](renders/14_before_after_orb_revision.png) — approved Stage 5 armillary and monument with the rejected mineral body above the revised contained body.
- [Master contact sheet](contact_sheets/00_stage5_revision1_contact_sheet.png)
- [Elemental bodies sheet](contact_sheets/01_elements_contact_sheet.png)
- [Armillary and monument sheet](contact_sheets/02_armillary_monument_contact_sheet.png)

## Limits

- Headless geometry and package checks cannot establish visual quality or human acceptance. The renders are static review images, not an in-engine result.
- The glass shell is a single thin-walled surface, not a modelled wall thickness; transmission and the rim falloff are tuned for this review scene. The armillary front and rear views catch a broad review-light reflection across the glass, which softens the read of the interior from those two angles; the element close-ups and three-quarter views avoid it. It is a presentation trade-off of the chosen polished glass, not bloom or emission overflow.
- Emission is static and hidden from diffuse and shadow rays. This is a review-presentation choice, not exported game lighting, and it is not a licence to add bloom, particles or lighting changes.
- The motion sweep samples 24 discrete positions per pivot rather than continuous rotation.
- The revision was not exported or integrated into Godot, and no production asset was replaced.

## Acceptance checklist

- [ ] The four bodies read as magical Fire, Frost, Nature and Arcane powers contained inside glass, not as decorative stones or gems.
- [ ] The four share a coherent family through shell scale, containment logic, brightness hierarchy and mount seating.
- [ ] Each element is instantly distinguishable at close-up and at group distance; none collapses into an oversized glow ball.
- [ ] The flame, snowflake, plant and lightning forms are legible through the glass and do not look like particles or post effects.
- [ ] The approved monument, armillary, mounts and body positions are unchanged and still read correctly in the three-quarter, front, rear and hall views.
- [ ] The static emission and rim treatment are acceptable for a review revision with no bloom or lighting changes.
- [ ] No further body revision is requested before any production promotion or export decision.

**No production promotion, export, Godot integration, animation or lighting change is authorized until a human records visual acceptance of this revision.**
