# Meridian Nexus Stage 2 — Pre-modelling inspection and proposal

Date: 2026-12-12
Source inspected: `meridian_nexus_stage1_2.blend`
Blender: 5.3.1
Source SHA-256: `5ddc181126341e2ccca27f46f2773cc40a8be8f3b0c7a6c088bbf4da6df315bd`

**Decision state at time of writing:** Stage 1.2 lower assembly **APPROVED**. Celestial globe
direction and Meridian-blue palette **APPROVED**. Stage 2 implementation was not started at the
time of this report. Final Stage 2 visual acceptance was **PENDING human review** at the time of writing.

**Historical note:** Stage 2 has since been implemented in `meridian_nexus_stage2.blend`. See
[`verification.md`](verification.md), [`stage2_build.json`](stage2_build.json) and
[`qa_meridian_nexus_stage2.json`](qa_meridian_nexus_stage2.json) for the delivered result. The final celestial atlas was subsequently approved as Pass 2 Variant C (2026-12-13); see the [Pass 2 approval record](../stage2_refinement_pass2/TECHNICAL_REPORT.md).

## Existing globe geometry

| Item | Measurement |
| --- | --- |
| Placeholder object | `Armillary \| Celestial globe (temporary)` |
| Topology | UV sphere, 1,986 vertices, 2,048 polygons, 3,968 triangles, smooth shaded |
| World bounds | 1.880 × 1.880 × 1.880 m |
| World centre | (0, 0, 4.080) m |
| Elevations | Z 3.140–5.020 m |
| Local mesh extents | X/Y ±0.940; Z 0.490–2.370 (object origin is `Armillary \| origin`) |
| Parent | `Armillary \| origin` at (0, 0, 2.650), no rotation or scale |
| Material | `CTX \| Lapis` (temporary context material) |
| UV | One `UVMap` layer |
| Pole fittings | `Armillary \| Pole cap` and `.001`: 0.170 × 0.170 × 0.040 m at Z 3.140 / 5.020, 0.060 m spindle clearance, antique brass |
| Equatorial placeholder | 64 × 8 torus, inner radius 0.910 m, outer radius 0.960 m, 512 vertices, 1,024 triangles, aged bronze |
| Equator orientation | Tilted approximately 10.3° from horizontal; fitted plane normal approximately (-0.060, -0.169, -0.984) |
| Spindle | 0.120 m diameter, Z 2.650–5.500 m, aged bronze |
| Spindle collars | Lower Z 2.650–2.710 m; upper Z 5.415–5.482 m, antique brass |

The temporary globe is centred correctly and is dimensionally suitable as a reference, but it is a
plain context sphere with no authored cartography. The tibia of the armillary are separate objects.

## Hierarchy and origins

```
Armillary | origin                      (0, 0, 2.650)
├── Armillary | Celestial globe (temporary)   world centre (0, 0, 4.080)
├── Armillary | Globe equator                 tilted placeholder torus
├── Armillary | Pole cap / Pole cap.001       Z 3.140 / 5.020
├── Armillary | Spindle + lower/upper collars
├── Armillary | Prime meridian
├── Armillary | Oblique meridian
├── Armillary | Ecliptic plane          (local Z 1.430; rotated 29.79°, 6.88°)
│   ├── Armillary | Ecliptic
│   ├── Fire / Nature / Frost / Arcane bodies and sockets
└── (other armillary context objects)
```

The foundation origin is (0, 0, 0); the pedestal origin is (0, 0, 0.720). The temporary armillary
origin is (0, 0, 2.650). The foundation/pedestal asset scene contains 39 objects: four foundation
meshes plus its origin, and 33 pedestal meshes plus its origin.

## Existing materials

The file has six shared asset materials plus review/context materials. The Stage 2 globe must not
alter the shared definitions.

| Material | Role | Principled values | Users |
| --- | --- | --- | ---: |
| `MN | Limestone` | foundation/pedestal stone | base `#B7AD96`, rough 0.82 | 11 |
| `MN | Limestone recess` | recessed stone | base `#948B77`, rough 0.90 | 2 |
| `MN | Antique brass` | brass accents | base `#B69A5D`, metallic 1.0, rough 0.28 | 25 |
| `MN | Aged bronze` | structural bronze | base `#63513B`, metallic 0.88, rough 0.43 | 25 |
| `MN | Meridian teal` | teal enamel | base `#173B40`, rough 0.34 | 2 |
| `MN | Bearing race` | bearing | base `#24231F`, metallic 0.78, rough 0.36 | 2 |

The placeholder globe uses `CTX | Lapis`, not an approved final material. Stage 2 will add a new
globe-only material and reuse `MN | Antique brass` for the new fittings without editing it.

## Proposed modelling and texture approach

- Preserve the foundation, pedestal, spindle, collars, armillary rings, ecliptic, elemental bodies,
  mosaic, review setup, cameras and lights.
- Replace only the in-scope globe body, equatorial torus and two pole caps. Their world envelopes
  and the spindle/bearing interfaces are preserved.
- Create `GlobePivot` at (0, 0, 4.080) with no rotation and unit scale. The globe body, equatorial
  band and pole caps are independent children. The spindle, rings and elemental bodies remain
  stationary. The globe is not joined to the monument.
- Globe body: 160 × 80 UV sphere, radius 0.940 m, equirectangular UV, seam at +Y (back), pole
  singularity hidden under the polar caps. Target approximately 25,300 triangles.
- Equatorial band: horizontal beveled brass band, outer radius approximately 0.960 m, height
  0.050 m, 72 restrained graduations. The in-scope placeholder is tilted 10.3°; the new band is
  aligned to the globe's polar axis and atlas equator. This is a deliberate refinement, flagged for
  review. The preserved armillary rings and spindle are not altered.
- Pole caps: 0.170 m diameter, 0.040 m maximum envelope, 0.0602 m spindle clearance, beveled rims
  and 24 subtle graduations. North and south caps rotate with the globe.
- New material `MAT | Globe | Meridian Celestial Atlas`: 4096 × 2048 base colour and emission mask,
  2048 × 1024 roughness, metallic and normal maps. Base colour and emission are sRGB; supporting
  maps are Non-Color. Emission mask is connected but the static Emission Strength is fixed at 0.0.
- Atlas: eight original constellation groups across both hemispheres, 56 connected stars,
  approximately 42 sparse isolated stars, restrained pale-gold connections, ivory/gold accents,
  a subordinate meridian/parallel graticule and selected graduations. No names, text, runes,
  real-world zodiac or permanent lore are baked into the asset.
- Editable source: a constellation JSON with longitudes, latitudes, sizes, tones and connections;
  an embedded text datablock; a reproducible atlas generator; flattened atlas and mask review
  images. Seam continuity and polar distortion are checked.
- Review set: full monument, front orthographic, isolated globe, 0/90/180/270°, north/south polar,
  flattened atlas, constellation close-up, equator/polar close-up, Meridian-blue material study,
  5/10/15 m ground-level, gallery, ring-obscured, identical-camera Stage 1.2/2 comparison,
  emission-mask technical preview and an eight-frame 360° pivot study. The saved static orientation
  remains 0°.

## Missing reference materials

The approved concept board and external celestial-globe/Meridian-blue references were supplied in
the review conversation and are not stored in this repository. There is no approved constellation
artwork, in-world naming, typography or final hall-lighting reference. Stage 2 therefore proceeds
from the written Arcane Celestial Atlas direction, the approved palette, the Stage 1.2 placeholder
composition and the existing review lighting. The atlas uses descriptive group IDs only and no
baked names. These are documented as review limitations, not approved lore.

## Scope boundary

No foundation/pedestal modification, no monument dimensional change, no orbital mechanism redesign,
no final elemental body or mosaic development, no Godot scene/gameplay/classification change, no
global lighting change, no production GLB export, no material conversion and no Stage 3 work.
Stage 1, Stage 1.1 and Stage 1.2 sources and review artifacts remain preserved.
