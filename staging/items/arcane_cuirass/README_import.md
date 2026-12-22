# Cuirass of the Ninth Vigil — Godot Import Notes

Wall-trophy cuirass for **Grand Arcane Archive**. Static scenery, not rigged and
not held. Editable source: `assets/source/items/arcane_cuirass/arcane_cuirass.blend`.
The GLB exports and Godot wrapper are in `staging/items/arcane_cuirass/`.

## Files

| Path | Purpose |
| --- | --- |
| `arcane_cuirass.blend` | Editable source; 89 named mesh objects under one root Empty |
| `arcane_cuirass.glb` | LOD0, self-contained glTF 2.0 (4 primitives / 4 materials) |
| `arcane_cuirass_lod1.glb` | LOD1, 17,236 tris |
| `arcane_cuirass_lod2.glb` | LOD2, 4,727 tris |
| `arcane_cuirass.tscn` | Godot wrapper scene (LOD0 visual + collision + wall marker) |
| `arcane_cuirass_mesh.res` | Material-free LOD0 `ArrayMesh` used by the wrapper |
| `materials/*.tres` | Four `ORMMaterial3D` resources referencing the PNG set |
| `textures/` | 2K armour set + 512 crystal set, with `.import` settings |
| `build_report.json` | Blender build, geometry, UV, LOD and GLB measurements |
| `godot_validation.json` | 75 in-engine wrapper/import checks |
| `previews/` | Blender beauty shots and Godot wrapper renders |

## Use in a level

### Recommended: instance the wrapper

Instance `res://staging/items/arcane_cuirass/arcane_cuirass.tscn`.

```
ArcaneCuirass (Node3D)
├── Visual (MeshInstance3D)          # 4 surfaces, no physics below this node
├── Collision (StaticBody3D)
│   └── Hull (CollisionShape3D)      # ConvexPolygonShape3D, 25 points
└── ATTACH_wall (Marker3D)           # top-centre back; local -Z points into the wall
```

- Root origin is the lowest central fauld spike. The asset stands on Y = 0.
- Front faces **−Z**; up is **+Y**. Put the visible face toward the room.
- `Visual` uses `arcane_cuirass_mesh.res` plus the four `.tres` materials. It
  has no `CollisionObject3D`/`CollisionShape3D`/`Area3D` descendants.
- `Collision` is a sibling of `Visual`, not a parent. The single convex hull is
  deliberately coarser than the plate silhouette; it is for wall/prop blocking,
  not per-lame collision.
- Keep `materials/` and `textures/` together with the scene; the `.tres` files
  reference the standalone PNGs by `res://` path.
- Root metadata: `front_axis_godot = "-Z"`, `up_axis_godot = "+Y"`,
  `attach_wall`, and `lod_paths` (three GLB paths) for a host LOD manager.

### Portable: instance the GLB

`arcane_cuirass.glb` is self-contained: one mesh node, four primitives, four
materials, and embedded Basis Universal textures. Use it when you need a single
portable file or want to import the asset into another project. The GLB
materials carry `KHR_materials_emissive_strength = 5` on `M_RuneEmissive`.
Do not place both the wrapper and the GLB in the same scene.

## Coordinates and wall attachment

- Bounding box: **0.740 × 0.860 × 0.340 m** (X × Y × Z in Godot).
- Collar top: `Y = 0.860`; lowest central spike: `(0, 0, 0)`.
- Backplate faces +Z; the chest faces −Z.
- `ATTACH_wall` is at `(0.0, 0.842, 0.336)`, rotation `(0, π, 0)`.
  Its local **−Z** points into the wall (+Z when the root is unrotated). Its
  local **+Z** is the outward normal, and local +Y is up.
- To mount, align the root so the marker sits on the wall and rotate the root
  about Y so the marker's outward normal (+Z) matches the room-facing normal.
  If your mount script uses `-Z` as “forward”, use the marker's `+Z` or add a
  180° Y rotation; do not change the marker's authored rotation in the asset.
- For a shelf/plinth display, ignore `ATTACH_wall` and place the root at the
  plinth's top surface; the lowest spike is the contact point.

## Materials

| Slot | Material | Texture set | Notes |
| --- | --- | --- | --- |
| 0 | `M_BlackenedSteel` | Armour 2K | Blackened steel, polished wear masks |
| 1 | `M_BrassTrim` | Armour 2K | Brass edge trim, same atlas |
| 2 | `M_Amethyst` | Crystal 512 | Flat-shaded cabochons |
| 3 | `M_RuneEmissive` | Armour 2K + emissive | Only emissive material; energy 5 |

All four are `ORMMaterial3D` with:

- `orm_texture` = the matching ORM PNG (R = AO, G = roughness, B = metallic).
  The ORM texture drives metallic/roughness per pixel; keep it assigned.
- `normal_enabled = true`, matching normal map.
- `ao_enabled = true`; AO comes from the ORM red channel.
- `cull_mode = CULL_BACK` (single-sided). Do not enable double-sided: the plates
  are closed solids and double-sided rendering would expose the inner shell.
- `M_RuneEmissive` alone has `emission_enabled = true`,
  `emission_texture = T_ArcaneCuirass_Armour_Emissive.png`, and
  `emission_energy_multiplier = 5.0`. The violet colour is in the texture; the
  material's emission colour is white.

The four surface overrides are assigned in the order above. If you replace the
mesh, preserve that slot order.

### Texture sets

| Set | Size | Maps |
| --- | --- | --- |
| Armour | 2048² | BaseColor, ORM, Normal, Emissive |
| Crystal | 512² | BaseColor, ORM, Normal |

The armour atlas contains disjoint UV regions for steel, brass, and the rune
emissive island. The crystal atlas is separate so the gem facets stay sharp at
512. ORM and normal maps are data textures; do not apply sRGB colour correction
to them. The standalone `.import` files already encode this:

- VRAM compression (`compress/mode=2`), mipmaps on.
- Normals: `compress/normal_map=1`.
- ORM: `roughness/mode=1`, `roughness/src_normal` points at the matching normal
  map. Keep the ORM and normal maps paired if you rename either.
- 3D detection is disabled (`detect_3d/compress_to=0`), so the authored import
  settings are not overridden on a later scan.

The GLB is imported with `gltf/embedded_image_handling=2` (Basis Universal) and
`meshes/ensure_tangents=true`; it therefore stays usable without extracting a
second copy of the PNGs.

## LODs

| LOD | Triangles | File | Use |
| --- | --- | --- | --- |
| LOD0 | 43,574 | `arcane_cuirass.glb` / wrapper | Close / hero |
| LOD1 | 17,236 | `arcane_cuirass_lod1.glb` | Mid distance |
| LOD2 | 4,727 | `arcane_cuirass_lod2.glb` | Far |

LOD2's rendered alpha-mask silhouette against LOD0 at 5 m measures **IoU
0.98448** (21,284 vs 21,049 px), so the far LOD holds the shoulder/fauld
outline. The wrapper ships LOD0 only; the two lower GLBs are separate scenes.
A host LOD manager can read `root.get_meta("lod_paths")` or add three
`MeshInstance3D` siblings with `visibility_range_begin/end`. Godot's automatic
LOD generation is not applied to the wrapper's saved `.res`; do not assume it is.

## Rebuild and verify

From the repository root:

```bash
# Rebuild geometry, textures, LOD GLBs and build_report.json (Blender 5.3)
blender --background --factory-startup --python tools/blender/build_arcane_cuirass.py

# Reimport edited assets
godot --headless --path . --import

# Rebuild the wrapper (reads the 25-point hull from build_report.json)
godot --headless --path . --script res://tools/godot/make_wrapper.gd

# 75 in-engine checks; writes godot_validation.json
godot --headless --path . --script res://tools/godot/validate_arcane_cuirass.gd

# Existing gameplay regression suite
godot --headless --path . res://tests/smoke.tscn
```

Expected markers: `WRAPPER BUILD PASS`, `WRAPPER VALIDATION PASS`, `SMOKE PASS`.
The wrapper generator depends on `build_report.json`; rebuild the Blender asset
before it if the collision hull or mesh changes.

To regenerate the Godot previews (requires a display):

```bash
godot --path . --resolution 1100x1200 \
  --script res://tools/godot/render_wrapper_preview.gd
```

The rig uses `AreaLight3D` softboxes. Point lights are intentionally avoided:
the polished pauldron lames are flat and glossy, so a point light can reflect
uniformly across a whole lame and clip it to white.

## Acceptance summary

All 26 Blender build checks and all 75 Godot wrapper/import checks pass.

| Area | Result | Evidence |
| --- | --- | --- |
| Dimensions, origin, front axis | PASS | 0.740 × 0.860 × 0.340 m; lowest spike at origin; front −Z |
| Source hierarchy and LOD budgets | PASS | 89 named meshes under `ArcaneCuirass`; 43,574 / 17,236 / 4,727 tris |
| Materials and draw calls | PASS | 4 materials, 4 primitives, single-sided, emission strength 5 |
| Plate construction and ornament | PASS | 2.2–2.8 mm plates; 1.0–1.1 mm chamfers, 2 segments; 5.0/5.4 mm lame gaps; 2 mm spike tips; flat gem facets |
| UV layout, overlap, density | PASS | 0–1 bounds; armour overlap 0.0172 %, crystal 0 %; breastplate 1013.9 px/m, medallion 952.5 px/m, fauld/pauldrons 512 px/m |
| Attachment and asymmetry | PASS | `ATTACH_wall` top-centre back; two hanger loops; fauld lame +2°; gem 3 mm deeper |
| Collision and wrapper | PASS | One 25-point convex hull; `Visual` has no physics; marker local −Z → +Z |
| LOD2 silhouette at 5 m | PASS | IoU 0.98448 |

Full data: `build_report.json` (26 checks) and `godot_validation.json`
(75 checks). The Godot wrapper validation exits cleanly with no leak warnings.
The existing smoke suite prints teardown diagnostics after `SMOKE PASS`
(68 ObjectDB instances, 2 resources); the cuirass wrapper validation does not.
No pre-change smoke baseline was measured in this pass, so those diagnostics
are reported as suite output rather than attributed to the asset.

## Deviations and interpretations

- **UV layout:** the brief's “one non-overlapping 0–1 layout” is implemented as
  one layout per texture set: a 2K armour atlas for steel/brass/runes and a
  512 crystal atlas for amethyst. The two sets never share a material, so no
  cross-set overlap exists. Measured armour overlap is 50 px / **0.0172 %**;
  crystal is 0 %. The residual armour overlap is sub-texel quantization at
  shared vertices after UV welding, not a shared island. Mirrored UVs are
  confined to the backplate; no backplate mirror overlap was measured.
- **LOD packaging:** LOD0 is the wrapper; LOD1/LOD2 are separate GLBs. This keeps
  the `.res` small and lets the host choose its own swap policy.
- **Density:** the breastplate is 1013.9 px/m and the medallion 952.5 px/m,
  within ~7 % of the 1024 px/m target; fauld and pauldrons are exactly 512 px/m.
- **Collision:** the wrapper uses one decimated 25-point convex hull, not
  per-plate colliders. It meets the ≤32-vertex budget and keeps the visual free
  of physics nodes.
- **Marker rotation:** `ATTACH_wall` is rotated 180° about Y so its local −Z
  points into the wall (+Z). This matches the Blender `ATTACH_wall` direction
  and is intentional, not an axis error.
- **Static trophy:** no armature, no held-item sockets, no animation. The rune
  emission is static at strength 5.
- **Host wiring:** the asset is **not** wired into any level. `staging/environment/receiving_hall/level_sandbox.tscn`
  is a candidate, but the exact mount node/transform and whether a `Label3D`
  plaque is wanted were not confirmed. Instance the wrapper and align
  `ATTACH_wall` rather than duplicating the mesh into the level.

## Known risk and one improvement

The polished pauldron wear bands reach roughly 0.19–0.23 ORM roughness. Under
soft area lights this reads as polished steel (see `previews/godot_wrapper_*.png`).
Under a hard point light, a flat lame can reflect the light uniformly and clip
to white. A worthwhile improvement is to raise the polished-wear roughness floor
to about **0.28** and slightly narrow the wear coverage; that keeps the
“polished crown” read while preventing white slabs in torch-lit rooms. This is a
texture-authoring change, not a wrapper or gameplay change.
