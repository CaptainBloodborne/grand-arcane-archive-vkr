# Stage 6.1 final — static mount checks

Four instances of each linked mesh in Blender. Antique brass and aged bronze, same dimensions throughout (mm): Prime radius 1370, normal offset ±314, plate 80 × 116 × 14 seated 1 into rail, arm 42 including cuff, taper Ø52–32, collar Ø210 centreline / Ø24 section, four continuous claws Ø18–9 with inward grip, shell Ø380. Each core translates with its shell; Prime and moving pivots unchanged.

| Element | GLB centre XYZ (Y up, m) | Shell–structure min bound (mm) | Core–glass min bound (mm) | Verified joints |
|---|---|---:|---:|---:|
| Fire | -1.224634, 4.694143, 0.314000 | 82.25 | 40.14 | 23 |
| Frost | 1.224633, 3.465856, -0.314000 | 82.25 | 36.24 | 23 |
| Nature | -0.733559, 2.922939, -0.314000 | 82.25 | 29.54 | 23 |
| Arcane | 0.733559, 5.237062, 0.314000 | 82.25 | 38.15 | 23 |

Blender: all component pairs checked for triangle crossings. Only listed joints meet, including each spoke at both ends and each claw at collar and glass. GLB: all four node interfaces per mount connected, no non-chain crossings against exported scene. Bounds subtract enclosing sphere radius from nearest triangle distance. Static pose only; see mounts.json for individual witnesses.
