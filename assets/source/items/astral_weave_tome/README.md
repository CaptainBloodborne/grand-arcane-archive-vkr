# THE ASTRAL WEAVE — Enlarged Prototype Tome

A single reusable, enlarged fantasy tome built in Blender for the Grand Arcane
Archive. The prototype is complete as an editable asset and a set of measured
renders. **It has not been integrated into Godot**, and no Godot scene,
resource, script, shelf asset, or sorting rule has been modified.

| Identity | |
| --- | --- |
| Collection heading | THE GRAND ARCANE ARCHIVE |
| Title | THE ASTRAL WEAVE |
| Author | Elarion Voss |
| Volume | III |
| Element | Arcane |
| Display type | Noto Serif Display Bold |
| Body type | Noto Serif Regular / Bold |
| Palette | Muted violet leather, antique gold ornament, warm ivory type, verdigris jewel |

## Deliverable renders

All renders are CPU Cycles with adaptive sampling and denoising. The studio
deliverables use `AgX - Punchy` at exposure `0.30`. The in-shelf preview uses
the Meridian bookshelf's authored lighting and colour management.

| File | View | Size |
| --- | --- | --- |
| `renders/01_front_orthographic.png` | Front, orthographic | 1200 × 1500 |
| `renders/02_spine_orthographic.png` | Spine, orthographic | 600 × 1500 |
| `renders/03_three_quarter.png` | Hero three-quarter | 1400 × 1600 |
| `renders/04_typography_badge.png` | Full-cover typography and badge close-up | 1200 × 1500 |
| `renders/05_badge_detail.png` | Arcane badge detail | 1100 × 1100 |
| `renders/06_comparison_front.png` | Original vs enlarged, front, identical camera/lighting | 1400 × 1050 |
| `renders/07_comparison_three_quarter.png` | Original vs enlarged, three-quarter, identical camera/lighting | 1400 × 1000 |
| `renders/08_upright_copies.png` | Four upright preview copies | 1600 × 850 |
| `renders/09_in_shelf_preview.png` | Middle-centre bookshelf bay, face-out, with 0.25 m books for scale | 1400 × 1272 |

The comparison uses the existing 0.250 m Tripo tome
(`assets/production/items/tripo_book/tome_tripo.glb`) bottom-aligned with the new
0.340 m tome. The Tripo book is an existing asset and is used only as a scale
reference; it is not a new variant. The four copies in `08` are collection
instances in an in-memory preview scene, not saved named variants. The source
contains one tome.

## Measured dimensions

Measured from the final source bounds, including every badge and ornament:

| Axis (Blender) | Nominal case | Measured overall | Delta |
| --- | ---: | ---: | ---: |
| X — cover width | 0.245000 m | 0.247357 m | +2.357 mm |
| Y — spine thickness | 0.090000 m | 0.095329 m | +5.329 mm |
| Z — height | 0.340000 m | 0.340000 m | 0.000 mm |

Bounds: `(-0.124857, -0.050129, 0.000000)` to
`(0.122500, 0.045200, 0.340000)` m.

- The X increase is the domed spine emblem standing 2.36 mm proud of the spine.
- The measured Y increase is 5.329 mm, dominated by the 5.13 mm domed cover
  jewel; the back cover also sits 0.2 mm beyond the nominal envelope. The badge
  ring is 1.57 mm proud and the compass 2.39 mm proud; the jewel is the deepest
  point.
- The nominal cover face is 0.245 × 0.340 m = 0.0833 m².
- The cover badge measures 0.09207 × 0.09207 m in the silhouette mask
  (nominal 0.092 m). The spine emblem is 0.044 m.
- Badge footprint: `0.092² = 0.008464 m²`, or **10.161%** of the nominal cover
  face. This is the sizing metric against the 10% target and the 15% ceiling.
- The badge is an openwork ring, compass star and jewel. Its actual metal
  silhouette is 0.001743 m², or **2.093%** of the cover face. The 10.16% figure
  is the optical footprint of the 0.092 m badge, not the ink area; both are
  reported in `measurements.json`.
- Using the overall 0.247357 m width rather than the nominal 0.245 m width,
  the footprint is 10.06%, still below 15%.

## Bookshelf fit

Measured against the finished Meridian bookshelf source. The middle row is the
0.70 m wide, 0.46 m high opening; the top row is 0.48 m high. Clear depth is
0.28 m (front frame plane `y=-0.42` to rear liner front `y=-0.14`).

| Measurement | Middle row (0.46 m) | Top row (0.48 m) |
| --- | ---: | ---: |
| Tome height / compartment height | **73.91%** | **70.83%** |
| Vertical clearance | 0.120 m | 0.140 m |
| Existing 0.25 m Tripo tome ratio | 54.35% | 52.08% |

Clearances with the tome inside the 0.70 × 0.28 m opening:

| Orientation | Width total / per side | Depth total |
| --- | ---: | ---: |
| Face-out (front cover toward the room) | 0.4526 m / 0.2263 m | 0.1847 m |
| Spine-out (spine toward the room) | 0.6047 m / 0.3023 m | 0.0326 m |

Face-out depth uses the measured 0.095329 m thickness, including the cover
jewel. Spine-out depth uses the measured 0.247357 m width, including the spine
emblem; its critical depth margin is 32.6 mm. All clearances are positive.

The in-shelf preview is a visual placement, not a gameplay slot. The tome is
face-out in the middle-centre bay at deck height `z=0.94`, `x=0`, with its
bottom-centre at `y=-0.262`. It therefore has 108 mm clear to the front opening
and 77 mm clear to the rear liner. Two existing 0.25 m Tripo books at
`x = ±0.235` provide scale. The bookshelf source is read-only; the preview was
assembled in memory and was not saved into it.

## Construction

```text
AstralWeave_Tome (root empty, bottom-centre origin)
├── Base (empty)
│   └── BASE | Shared tome geometry
│       Base_Cover_Front / Back
│       Base_Spine
│       Base_PageBlock
│       Base_PageLines_ForeEdge
└── TheAstralWeave_Identity (empty)
    └── BOOK | The Astral Weave
        Type_Cover_Title / Author / Collection / Volume / VolumeLabel
        Type_Spine_Title / Author / Volume
        Decor_Border_Outer / Inner
        Decor_Diamond_Top / Bottom / Divider_Diamond / Divider_Rule
        Decor_Spine_Band_Upper / Lower + gold rules
        Badge_Cover_Arcane (empty + ring outer, ring inner, compass, jewel)
        Badge_Spine_Arcane (empty + ring outer, ring inner, compass, jewel)
```

- The shared base and the book identity are separate. Future books can reuse
  the BASE collection and replace only the BOOK identity objects.
- Text remains editable FONT objects. The two Noto fonts are packed into the
  `.blend`; Blender's built-in `Bfont Regular` default data-block is internal
  and is not used by any tome text object.
- Borders remain editable curves. Badges remain four separate objects each;
  neither typography nor emblems are merged into the base mesh.
- The cover and spine Arcane emblems are duplicates of the exact four-object
  central emblem from the finished Meridian bookshelf, scaled to 0.092 m and
  0.044 m. Their materials are the bookshelf's `Meridian | Old brass` and
  `Meridian | Verdigris enamel`.
- Leather is a deterministic PBR texture set (1024 albedo/normal/roughness)
  tuned to a dark muted violet with a fine pore-led grain. Paper uses a 512
  albedo/normal/roughness set. Gold is a solid PBR material matched to the
  bookshelf brass; 512 gold normal/roughness maps are generated in `textures/`
  for future use but are not wired into the current gold material. Wear is
  restrained: softened corners, page-edge variation and low-level leather
  mottling, with no tears or heavy distress.
- No emission, runes, particles, glow or magic effects are implemented.

### Counts

| Metric | Value |
| --- | ---: |
| Triangles | 21,398 |
| Vertices | 18,846 |
| Objects | 33 |
| Materials | 7 |
| Tome bounds | 0.247357 × 0.095329 × 0.340000 m |

Text remains the largest triangle contributor (title 3,416 tris per face,
collection heading 3,768, authors 1,944/1,048). The count is acceptable for a
hero prop. For distant instances or LODs, bake the type to a texture or use a
reduced-tessellation type set; do not decimate the editable source.

## Materials and export

| Material | Role | Notes |
| --- | --- | --- |
| <code>Tome &#124; Violet leather</code> | `cover_leather` | Textured PBR; covers, spine, raised bands |
| <code>Tome &#124; Aged paper</code> | `page_block` | Textured paper block |
| <code>Tome &#124; Page shadow</code> | `page_edge_detail` | Solid colour; open page-edge strips |
| <code>Tome &#124; Antique gold</code> | `ornament_metal` | Borders, spine rules, diamonds, collection heading |
| <code>Tome &#124; Ivory gilt</code> | `typography` | Title, author, volume numerals |
| <code>Meridian &#124; Old brass</code> | `emblem_metal` | Shared bookshelf material; both Arcane emblems |
| <code>Meridian &#124; Verdigris enamel</code> | `emblem_jewel` | Shared bookshelf material; badge jewels |

The five tome-local materials and the two shared Meridian materials carry an
`asset_role` custom property. If emissive masks are added later, give the rune
or emissive geometry its own tome-local material rather than editing the shared
Meridian materials, which are still used by the bookshelf. No emission node is
present now.

### UVs and normals

- Covers, spine, page block, spine bands and the straight gold rules have UV
  maps; the leather and paper texture sets use them.
- Text, the gold border curves and the small solid-colour diamond meshes do not
  carry UVs. Their materials are solid colours, so UVs are not needed. The
  borders are bevel curves and the diamonds are material-coloured meshes.
- All closed base, badge and decoration meshes are manifold with zero
  degenerate polygons. The badge rings, compass and jewel are clean closed
  meshes.
- `Base_PageLines_ForeEdge` is an intentional open, solid-colour set of page
  edge strips: 190 triangles, no UV map and 380 boundary edges. It is not a
  watertight mesh because it is only a surface detail. If a downstream pipeline
  requires watertight geometry, replace it with thin closed boxes or bake the
  page lines into the page-block texture.
- The model was test-exported to glTF 2.0 and re-imported. The round trip
  preserved 33 meshes, 7 materials, 21,398 triangles, all text/curves (converted
  to meshes by the exporter), the six embedded PNG texture images, and the
  measured bounds. The test GLB is not part of the deliverable; the editable
  `.blend` is the source.

## Coordinate conventions

Blender source:

- Origin: bottom-centre of the closed book, `(0, 0, 0)`.
- `+Z` up, `+X` toward the fore-edge, `-X` at the spine.
- Cover width along X, thickness along Y, front cover faces `-Y`.

glTF export (confirmed by inspecting the exported node translations and a
round-trip import):

- `+Y` up, `+X` cover width, `+Z` thickness, front cover faces `+Z`.

Godot integration notes (not implemented):

1. **Centre the origin.** `Item` reparents to the hold point and lerps its
   position to `Vector3.ZERO`; `Item.snap_to()` places it at
   `(0, size.y / 2, 0)`. A bottom-centre model would hang 0.17 m low in the hand
   and float 0.17 m above a slot floor. The source bounds centre is
   `(-0.00118, -0.00246, +0.17000)` m in Blender, so offset the exported model
   by `(+0.00118, -0.17000, -0.00246)` m in glTF/Godot axes (the 170 mm term is
   the important one). Apply this centring offset before any yaw wrapper.
2. **Axes.** If matching the existing tome's local convention
   (`X = thickness`, `Y = height`, `Z = cover width`, cover facing `+X`), rotate
   the new model `+90°` about Y inside the item scene. This maps the new
   `+Z` front to `+X` and the new X width to Z. Verify the front-cover sign
   visually in the Godot editor; if the existing book faces `-X`, use `-90°`.
3. **Collision size.** `Item._apply_data()` builds the `BoxShape3D` and hidden
   placeholder mesh from `ItemData.size`. With the `+90°` yaw convention, set
   `size = (0.0953, 0.3400, 0.2474)` m (thickness, height, cover width). With
   the unrotated glTF axes, use `(0.2474, 0.3400, 0.0953)` instead. The model is
   instantiated at native scale; `data.size` does not scale it.
4. **Existing ±5% collider variation.** `Item._apply_data()` multiplies
   `data.size` by a random 0.95–1.05. This changes the collider and placeholder
   mesh but not the instantiated model. The existing system accepts this
   tolerance; if the hero tome must match exactly, use an exact-size path or
   account for the tolerance rather than scaling the mesh.
5. **Size class / slot fit.** `Slot.accepts()` is a size-class gate
   (`item.data.size_class <= slot.size_class`), not a geometric fit test. The
   `MEDIUM` slot box is 0.12 × 0.28 × 0.22 m and cannot hold a 0.34 m tall,
   0.247 m wide book. `LARGE` is 0.35 × 0.50 × 0.35 m and can contain the
   0.0953 × 0.34 × 0.2474 m book with margin. Set `size_class = LARGE` if this
   asset is wired up. Note that the current LARGE slots belong to armor, vault
   and pedestal content; there is no dedicated large bookcase slot. Reusing or
   adding one is a gameplay/level-design decision and was not made here.
6. **Snapping.** `Item.snap_to()` reparents to the slot, freezes the body,
   tweens to `(0, size.y / 2, 0)` and applies the slot's
   `snap_rotation_degrees` / `snap_offset`. With a centred origin the book's
   bottom lands on the slot floor. Set face-out or spine-out presentation on
   the slot, not by baking a rotation into the mesh. The current bidirectional
   `contents_changed` / `completion_changed` flow is untouched.
7. **Held transform.** `HoldPoint` is camera-local `(0.25, -0.309, -0.6)`; the
   item is reparented there and slerped to the identity quaternion. A 0.34 m
   book centred at the hold point extends 0.17 m above and below it, versus
   0.125 m for the existing 0.25 m tome. Check first-person camera clipping and
   body intersection in play. An item-specific hold offset or a slightly
   farther hold point may be needed; no hold/gameplay changes were made.
8. **Held facing.** Because held items slerp to identity, the model's local
   front axis determines what the player sees. The source front is `+Z` in
   glTF. Test the hold pose after choosing the yaw; add an item-scene yaw if the
   cover should face the camera. Do not change the shared `Item` code for one
   prop without approval.
9. **Wiring.** Add the model under the `Item`'s existing `MeshInstance3D`
   placeholder/model path (the placeholder is hidden automatically when
   `data.model` is set), keep the existing collision layer, and do not add
   separate interaction colliders. No `ItemData`, scene or slot resource was
   created here.

## Reproducing the asset

Requirements: Blender 5.3 or compatible, Python with Pillow/NumPy for texture
generation, and CPU Cycles. GPU HIP rendering was unstable on this workstation
(`Memory access fault by GPU node-2`), so all delivered renders are CPU.

```bash
# Regenerate the deterministic 1024/512 texture maps (Pillow + NumPy)
python3 assets/source/items/astral_weave_tome/make_textures.py

# Rebuild the editable source, cameras, lights and base measurements
blender --background --factory-startup --python assets/source/items/astral_weave_tome/build_tome.py

# Re-append the two measured sections that the build script does not generate
blender --background --factory-startup --python assets/source/items/astral_weave_tome/measure_badge.py
blender --background --factory-startup --python assets/source/items/astral_weave_tome/measure_context.py

# Studio deliverables 01–05
blender --background --factory-startup --python assets/source/items/astral_weave_tome/render_final.py

# Context deliverables 06–09
blender --background --factory-startup --python assets/source/items/astral_weave_tome/render_context.py
```

`render_context.py -- --quick` renders the same four context views at 24 samples
into `/tmp/grand-arcane-archive/context_quick` for framing checks. The final invocation
renders at 96 samples into `renders/`. The build script overwrites
`measurements.json` with the base dimensions; run the two measurement scripts
after it to restore `badge_silhouette` and `context`.

Files:

| File | Purpose |
| --- | --- |
| `astral_weave_tome.blend` | Editable source; packed fonts and textures |
| `build_tome.py` | Rebuilds geometry, materials, typography, badges, studio and cameras |
| `make_textures.py` | Deterministic leather/paper/gold texture generator |
| `reference/arcane_emblem_source.blend` | Compact four-object Arcane emblem reference extracted from the bookshelf; loaded by `build_tome.py` |
| `measure_badge.py` | Renders the cover-badge alpha mask and measures silhouette coverage |
| `measure_context.py` | Measures bookshelf ratios and clearances |
| `measurements.json` | Dimensions, per-object counts, silhouette and context measurements |
| `render_final.py` | Renders 01–05 |
| `render_context.py` | Renders 06–09 |
| `textures/` | Generated PBR maps |
| `renders/` | Delivered views |
| `analysis/badge_cover_mask.png` | 1200 × 1500 alpha mask used for the 2.093% silhouette measurement |

## Verification and open items

Verified:

- Source bounds and per-object counts; height 0.340 m.
- 73.91% / 70.83% height ratios and positive width/depth clearances.
- Badge footprint 10.161% (under the 15% cap); openwork silhouette 2.093%.
- Manifold, zero-degenerate closed base/badge meshes. Page-edge strips are the
  documented non-manifold surface-detail exception.
- glTF test export/re-import: 33 meshes, 7 materials, 21,398 triangles, six
  embedded textures, same bounds; all typography survived.
- Studio renders and context renders completed on CPU; all nine PNGs present.

Not verified / deliberately not done:

- No Godot import, scene, resource, script, slot, sorting or runtime test.
  `tests/smoke.tscn` was not run because no Godot asset or scene was changed.
- No Godot collision, snap, hold-pose or first-person clipping test. Those are
  integration tasks and this request stops before integration.
- No in-engine visual approval yet; the renders in `renders/` are the approval
  material.
- No emission, runes, particles or magic effects, per the brief.
- No new slot, LARGE bookcase bay, item resource, or sorting rule was authored.

The asset is ready for visual review. Do not integrate it into Godot until the
renders and the badge/size decisions are approved.
