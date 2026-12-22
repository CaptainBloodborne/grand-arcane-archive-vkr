# Meridian Nexus — Stage 6 runtime materials

Scope: Stage 5 revision 1, isolated review. No production promotion. Runtime checks passed. Human visual approval pending.

## Why Stage 3 metals looked dark

- [Stage 3 report §4](../stage3/TECHNICAL_REPORT.md) labels RGB values **linear**. The [Stage 3 binder](../../scripts/meridian_nexus_stage3_materials.gd) overrides glTF with explicit resources. Those resources put the same numbers directly in `StandardMaterial3D.albedo_color`, an sRGB color input. In a linear render path that decodes already-linear values again: brass red 0.467784 becomes approximately 0.185, bronze red 0.119716 becomes 0.0134. This affects stone and enamel too. Not a reason to raise atlas exposure. The exporter’s minor patina branch is not the runtime bronze: Stage 3 already used a 90/10 bronze/patina blend.
- [Sandbox hall](../../scenes/level_sandbox.tscn) has color ambient `(0.85, 0.83, 0.78)` at 0.55 and warm `HallLight` at `(0, 7.6, 1)`, energy 4.5, range 24. No local reflection probe or assigned radiance sky in that scene. A high overhead light produces angle-dependent highlights, not broad frontal reflections. Stage 3 brass (metallic 1, roughness 0.28, anisotropy 0.35) has no diffuse fallback; bronze (0.807, 0.461) has little. Flat materials also dropped procedural variation. These are source-based diagnoses, not a measured separation of lighting and color effects.

## Mapping and controls

[Root binder](../../scripts/meridian_nexus_stage6_materials.gd) resolves exact `mesh.surface_get_material(i).resource_name` under `Model`, not mesh names, slot order or placeholder colors. One material per identity shared across matching surfaces per root. Unknown/null source reports path and index. Overrides leave imported meshes, UVs, pivots and hierarchy untouched.

`FINISHES` supplies raw linear RGB directly to `finish.gdshader` (no color decode), effective metallic, roughness, variation amplitude and local frequency. Partial metallic is an artistic approximation of worn surfaces in this hall, not an alloy measurement. Broader isotropic brass highlights replace Stage 3 anisotropy. Two scales of filtered object-space noise modulate albedo and roughness without changing geometry. No metal emission.

| Blender key after `MN \| ` | Metallic | Roughness | Variation | Frequency |
|---|---:|---:|---:|---:|
| Limestone | 0 | 0.82 | 0.085 | 7 |
| Limestone recess | 0 | 0.90 | 0.085 | 7 |
| Antique brass | 0.56 | 0.34 | 0.08 | 16 |
| Aged bronze | 0.42 | 0.461 | 0.24 | 12 |
| Bearing race | 0.48 | 0.36 | 0.10 | 16 |

- `MN | Meridian teal`: `teal.tres` encodes the source linear enamel `(0.008568, 0.043735, 0.051269)` once to sRGB, retaining roughness 0.34 and coat 0.30/0.16.
- `MAT | Globe | Meridian Celestial Atlas | P2 C Maximum`: reuse `mn_globe_atlas.tres` unchanged. Original UV0, white multiplier, 4096×2048 sRGB base and dormant emission mask (strength 0), 2048×1024 linear red-channel metallic/roughness and tangent normal. All five existing imports have mipmaps and no size cap. No texture edits.
- `MN5R | Containment glass`: one `glass.tres` for four thin shells. `glass.gdshader` approximates transmission via front-face alpha blending, normal depth testing, no depth writes or refraction. Center/edge alpha 0.045/0.52, edge exponent 2.4, specular 0.24, roughness 0.26. Check silhouette and occlusion against rings and bright backgrounds.
- `MN5R | Fire`, `Frost`, `Nature`, `Arcane` submaterials: `ENERGY` lists all 5/5/5/4 exact suffixes, linear tints and strengths from [revision builder](../../assets/source/architecture/meridian_nexus/build_meridian_nexus_stage5_revision1.py#L841). Opaque lit flame, snowflake, plant and lightning geometry; no particle systems. `energy.gdshader` uses the actual lit base (0.34 × tint), roughness 0.5, static object noise at 42, ramp positions 0.28–0.74 and clamped RGB endpoints 0.55×/1.18×. Two filtered octaves approximate Blender’s distorted detail-7 noise. Face-to-edge factor 0.78–1.08. Root `energy_gain` (0.8 at startup) scales all strengths together to limit clipping without changing relative order. Not a Cycles ray-visibility simulation. No time input, bloom, new lighting or environment edits.

Static source check: 19/19 names, RGB triples and strengths matched builder, 27 total mappings declared. 26 identities used across 125 surfaces; Frost mist has no assigned faces. Compare [Stage 3 metal overrides](qa/stage3_metals.png) with [Stage 6](renders/matched_07_armillary_three_quarter.png) on identical geometry in unchanged hall lighting. The earlier nearly black ring faces and bearing stack regain visible brass and bronze separation. This comparison tests the combined material change, not individual causal contributions.
