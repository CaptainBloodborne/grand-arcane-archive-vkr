# Meridian Nexus Stage 1 — Geometry Verification

Blender 5.3.1 · source `meridian_nexus_stage1.blend` · checked 2026-12-10

**Verdict: technical checks PASS. Final visual acceptance remains PENDING human review.** This report verifies geometry, attachment alignment, materials, UVs, normals and export readiness of the Blender source. It does not approve appearance, production integration or Stage 2.

## Method

`check_meridian_nexus_stage1.py` was run read-only against the saved `.blend`:

```bash
blender --background assets/source/architecture/meridian_nexus/meridian_nexus_stage1.blend \
    --python assets/source/architecture/meridian_nexus/check_meridian_nexus_stage1.py
```

It inspects the two deliverable collections, measures world-space mesh bounds against the fixed blockout, checks origins and attachment planes, validates every asset mesh with `bmesh`, and builds world-space BVH trees for the temporary context. Machine-readable output: [`qa_meridian_nexus_stage1.json`](qa_meridian_nexus_stage1.json).

## Dimensions

| Assembly | Measured X × Y × Z (m) | Elevation Z (m) | Target | Result |
| --- | --- | --- | --- | --- |
| Foundation | 3.500031 × 3.500031 × 0.720 | 0.000–0.720 | 3.500 × 3.500 × 0.720; 0.720 high | Pass, +0.031 mm on the horizontal span |
| Pedestal | 2.959947 × 2.959947 × 1.990 | 0.720–2.710 | 2.960 × 2.960 × 1.990; base at 0.720, top at 2.710 | Pass, −0.053 mm on the horizontal span |
| Total monument | 5.500 highest point | 0.000–5.500 | 5.500 high | Pass, measured through the temporary armillary |
| Temporary globe | 1.880 × 1.880 × 1.880 | 3.140–5.020 | centre Z 4.080, diameter 1.880 | Pass, centre `(0, 0, 4.080)` |
| Temporary mosaic | 7.000 × 7.000 | 0.002–0.017 | 7.000 diameter | Pass |
| Human reference | 0.727 × 0.293 × 1.800 | 0.000–1.800 | 1.800 high | Pass |

The tiny horizontal differences are the result of edge bevels and are well inside the 2 mm review tolerance. The foundation still has vertices on ±X/±Z and keeps the blockout’s 3.500 m vertex-to-vertex footprint.

## Origins and attachment alignment

| Item | Measured | Expected | Result |
| --- | --- | --- | --- |
| Foundation origin | `(0, 0, 0)` | `(0, 0, 0)` | Pass |
| Pedestal origin | `(0, 0, 0.720)` | `(0, 0, 0.720)` | Pass |
| Armillary context origin | `(0, 0, 2.650)` | `(0, 0, 2.650)` | Pass |
| Pedestal base − foundation top | 0.000000 m | 0.000 m seated | Pass |
| Bearing top − spindle base | 0.060000 m | 0.060 m recessed seat | Pass |
| Asset mesh parenting | 46/46 meshes on their origin empties | all | Pass |

## Mesh health

| Metric | Result |
| --- | --- |
| Asset meshes | 46 (13 foundation, 33 pedestal) |
| Triangles | 77,376 (22,220 foundation, 55,156 pedestal) |
| Vertices | 40,088 |
| Closed connected islands | 714 |
| Inward-facing islands | 0 |
| Boundary edges | 0 |
| Non-manifold edges | 0 |
| Degenerate faces | 0 |
| Duplicate faces | 0 |
| Unapplied modifiers | 0 |
| Non-unit object scales | 0 |
| Empty material slots | 0 |
| Missing UV layers | 0 |
| UVs outside 0–1 | 0 |
| Zero-area UV objects | 0 |

The 714 islands include the joined trim, ribs, bolts, emblems and bearing components. Closed, outward-facing islands and zero boundary/non-manifold edges make the meshes suitable for normal glTF export. UVs are packed inside 0–1 with non-zero area; they are suitable for future baking, although no textures are authored at this stage.

## Materials

Six asset materials, all using Principled shaders:

| Material | Palette role | Object users |
| --- | --- | --- |
| Limestone | warm limestone `#B7AD96` | 12 |
| Limestone recess | recessed limestone `#948B77` | 4 |
| Antique brass | accent `#B69A5D` | 30 |
| Aged bronze | structure `#63513B` | 26 |
| Meridian teal | accent `#173B40` | 2 |
| Bearing race | dark bearing surface `#24231F` | 2 |

Lapis `#193951` is confined to the temporary globe; basalt is confined to the temporary mosaic. No emission, rune, particle or magical-effect material is present. The shaders are procedural Blender materials; they have no baked texture set for runtime.

## Intersection checks

World-space BVH overlap counts are triangle-pair counts, not object counts.

| Pair | Triangle pairs | Interpretation |
| --- | --- | --- |
| Foundation ↔ pedestal | 176 | Intended coplanar seating contact at Z = 0.720 m. Both assemblies meet exactly at the same plane; no geometry extends below the foundation top or above the pedestal base. |
| Pedestal ↔ armillary | 248 | Intended central spindle socket. The temporary spindle begins 0.060 m below the bearing top and occupies the hub bore; the visible collar sits above the hub. |
| Foundation ↔ mosaic | 0 | The mosaic’s octagonal opening clears the foundation; no intersection. |
| Pedestal ↔ mosaic | 0 | The pedestal is entirely above the mosaic. |
| Armillary ↔ mosaic | 0 | No contact. |

No unintended asset-to-context intersection was found. The foundation/pedestal contact is a seating condition, not a hidden overlap; the armillary socket is the blockout’s fixed attachment and remains temporary.

## Export readiness

- The `Meridian Nexus | Asset` scene contains only `01 | Foundation` and `02 | Pedestal`; review cameras, lights, board, human and temporary context are not in that scene.
- The asset scene is metric with unit scale 1.0.
- All asset objects have applied scale and no modifiers.
- All 46 meshes have UV0 inside 0–1 and at least one resolved material.
- The source contains no external image dependencies; the review materials are procedural.
- The compass medallion source collection is hidden and excluded from the asset scene.

### Temporary GLB export check (2026-12-10)

A test export of the asset scene was inspected in a temporary `/tmp` file. It is **not** a delivered runtime asset.

- 46 meshes, 6 materials, 77,376 triangles, 3.53 MB; no cameras, lights, animations or skins.
- All 46 primitives contain `POSITION`, `NORMAL`, `TEXCOORD_0` and triangle indices. The glTF Y-up bounds are 3.500 × 2.710 × 3.500 m for the foundation + pedestal, matching the Blender measurements.
- Flat PBR base colors survive for Meridian teal and the bearing race, and aged bronze exports one branch of its patina mix. Limestone, limestone recess and antique brass export without a `baseColorFactor` and fall back to white because their base colors are node-driven.

**Conclusion:** geometry, UV and normal export are clean; appearance is not yet runtime-ready. The review shaders need baking or dedicated flat runtime materials before production integration. No GLB is delivered at Stage 1.

**Not yet done:** a production glTF export, texture baking/atlas, tangent generation, LOD, runtime collision, Godot import, target-GPU cost. Those belong to integration, which is not authorized.

## Limits and open items

- Human visual acceptance of silhouette, ornament density, material response and lighting is pending. The renders are review lighting, not hall lighting.
- No concept board was located. The approved direction is the owner’s written brief plus the existing Meridian material and architectural language; this interpretation needs human confirmation.
- The temporary globe, rings, elemental bodies and mosaic are preserved for context only. Stage 2 is not started.
- Triangles are counted after applied bevels on the reusable compass medallions. The eight small medallions are the densest repeated element and can be decimated or swapped for a lower-LOD version if the final runtime budget requires it; no change was made at Stage 1.
- The BVH intersection check is a triangle-level test. It does not prove watertightness of the union of separate trim pieces or validate collision; those are separate concerns.

Stop at this point for review. Preserve this source revision and its render evidence.
