# Dragonfire Elixir — Shape-Stage Silhouette Study

Editable, **untextured** Blender shape study for the Dragonfire Elixir potion
item, built in Blender 5.3.1.

> Shape approved by owner in finish brief, 2026-12-16. Original blank and shape measurements preserved. [Editable finish](dragonfire_elixir_finish.blend) **approved by owner, 2026-12-16**: “The blender model is approved”. Scope: Blender display asset only. This decision supersedes pending-review metadata inside the unchanged file.
>
> Approved finish SHA-256: `b88b7f524216b7d2b1c3f22b49eba3d437c25975e806cac2c7729c41e0a37b8e`.

**Selected study:** [dragon-emblem master](dragonfire_elixir_dragon_label.blend). The earlier [display GLB](../../../../staging/containers/apothecary/dragonfire_display.glb) shows the approved `FIRE` lettering, not the dragon emblem. A matching emblem export is still needed. [Live Fire bottles](../../../../scripts/fire_bottle.gd) remain procedural.

## Display finish

[Hero](finish/hero.png) · [Front](finish/front.png) · [Side](finish/side.png) · [Back](finish/back.png) · [128 px](finish/thumbnail.png) · [Front grid](finish/grid_front.png) · [Back grid](finish/grid_back.png)

Fresh Blender 5.3.1 reopen passed: unchanged evaluated bounds, packed PT Serif Bold `FIRE` and four packed 1024² grain maps. Amber paint follows the original split outline, lowered to near-flush relief. Satin glaze stays opaque. Wear uses subtle grain and roughness variation. Rear longitudinal cuts, concealed rib cuts and separate caps keep seams off the main face. Grid squares shrink toward the neck; repeated frieze modules reuse UV space. Not a unique bake atlas.

To reproduce, Save As a fresh `dragonfire_elixir_finish.blend` in a separate folder from the approved blank, run `finish.py`, save, then run `review_finish.py`. Remaining notes cover the blank only.

| Identity | |
| --- | --- |
| Item | Dragonfire Elixir |
| Category / element / rarity | Apothecary potion / Fire / Common |
| Concept | Round amber-red flask, opaque glazed ceramic body, cork and brass collar |
| Label | Curved parchment plate with exactly `FIRE` in Archive serif (PT Serif Bold) |
| Motifs | Raised Gothic arch mouldings framing the front, 16-module Gothic lancet frieze around the lower skirt |
| Stage | Shape silhouette study; flat preview swatches only; no liquid surface |

## Files

| Path | Role |
| --- | --- |
| `dragonfire_elixir_shape.blend` | Self-contained editable shape study, packed font, review studio and cameras |
| `build_dragonfire_elixir.py` | Builds the asset collections, geometry, materials and metadata in Blender |
| `de_shape_common.py` | Geometry helpers (profiles, lathe/revolve, ribbons, curved relief shapes, bounds) |
| `de_shape_studio.py` | Review studio, verification checks, `measurements.json` writer and `.blend` save step |
| `render_shape_review.py` | Renders the final front/side/back orthographic and three-quarter previews |
| `fonts/PT_Serif_Bold.ttf` | Archive serif face extracted from the embedded `rubric` `@font-face` in `Grand_Arcane_Shop_Studio.html`; packed into the `.blend` |
| `measurements.json` | Machine-readable evaluated bounds, object inventory, materials, integrity and checks |
| `renders/front.png`, `side.png`, `back.png` | 900 × 1100 orthographic review previews |
| `renders/three_quarter.png` | 1000 × 1100 perspective review preview |
| `renders/contact_sheet.png` | 1944 × 863 front/side/back review sheet |

## Scope and preserved decisions

- **Inventory envelope is placement metadata only.** The brief gives a game
  inventory envelope of **7 × 16 × 7 cm** (width × height × depth). It is
  stored on the asset root as metadata and is **not** used to squash the
  approved round-flask proportions. The visual height is 0.160 m; the bulb
  measures 0.120 m wide, matching the accepted three-view sheet. The final
  depth is slightly larger than the width because of the front arch mouldings,
  curved label plate, lettering and flame relief.
- **Centred origin.** All asset objects are centred on their evaluated bounds
  at `(0, 0, 0)`; the root empty `DE_Root` sits at the origin. Mesh centring is
  baked into mesh data so every mesh object keeps a clean identity transform.
- **Units and axes.** Metric metres (`scale_length = 1.0`), Z up; the front
  faces `-Y`; X is width, Y is depth, Z is height.
- **Separate editable layers.** The asset collection `Dragonfire_Elixir`
  contains `DE_Root` plus three child collections:
  - `DE_Vessel` — `Vessel_Body_OpaqueCeramic`, `Vessel_FriezeBand`,
    `Vessel_FootRing`, `Vessel_GothicArch_Outer`, `Vessel_GothicArch_Inner`,
    `Vessel_GothicFriezeArcade`.
  - `DE_Closure` — `Closure_BrassCollar`, `Closure_Cork`.
  - `DE_Label` — `Label_ParchmentPlate` (Solidify + Bevel), `Label_InsetBorder`,
    `Label_FIRE_Text` (editable `FONT` object, body `FIRE`, with a live
    Shrinkwrap modifier conforming it to the curved plate),
    `Label_Flame_Main`, `Label_Flame_Secondary` (two separate curved relief
    meshes with Solidify).
- **No liquid surface.** The vessel is opaque glazed ceramic; a liquid surface
  is only required for glass. No liquid or interior mesh exists.
- **Untextured shape stage.** Only flat preview swatches are assigned:
  vessel `#B43A25`, cork `#B98B60`, brass `#B5873B`, parchment `#E6D0A2`,
  ink `#3E2819`, flame `#E7A12C`. There are no image/procedural textures and no
  final satin/glaze/brass finish. The painted mark and restrained wear from the
  brief belong to the later finish stage.
- **Review-only studio.** `DE_PreviewStudio` holds the cyclorama floor/wall,
  four area lights and four cameras (`DE_Cam_Front`, `DE_Cam_Side`,
  `DE_Cam_Back`, `DE_Cam_ThreeQuarter`). It is outside the asset collections,
  is excluded from bounds, and is marked review-only.

## Measured visual bounds

Evaluated in Blender 5.3.1 after modifiers and Shrinkwrap; full precision is in
`measurements.json`.

| Axis | Placement metadata | Measured visual extent | Ratio to height |
| --- | ---: | ---: | ---: |
| X — width | 0.070 m | **0.120011 m** | 0.7501 |
| Y — depth | 0.070 m | **0.121625 m** | 0.7602 |
| Z — height | 0.160 m | **0.160000 m** | 1.0000 |

- Bounds min: `(-0.060006, -0.060812, -0.080000)` m
- Bounds max: `(0.060006, 0.060812, 0.080000)` m
- Bounds centre: `(0, 0, 0)` m (origin-centred check within 0.1 mm; measured error < 0.000001 mm)
- Evaluated asset: **13 objects** (12 meshes + 1 `FONT`), **129,126
  triangles**, **65,105 vertices** (includes non-destructive modifiers).
- Placement metadata on `DE_Root`: `inventory_envelope_width_m = 0.07`,
  `inventory_envelope_height_m = 0.16`, `inventory_envelope_depth_m = 0.07`;
  role recorded as placement metadata only.

## Construction notes

1. `Vessel_Body_OpaqueCeramic` is a 128-segment lathe of a smooth outer profile
   from the flared foot through the bulb and shoulder to the neck, closed at the
   bottom and top with no interior shell.
2. `Vessel_FootRing` and `Vessel_FriezeBand` are revolved beads at the foot and
   above the lower skirt. `Vessel_GothicFriezeArcade` sweeps rounded ribs along
   16 pointed lancet paths wrapped fully around the lower skirt.
3. `Vessel_GothicArch_Outer` and `Vessel_GothicArch_Inner` are surface-conforming
   ribbon sweeps following pointed-arch paths on the front of the bulb, framing
   the flame and label.
4. `Closure_Cork` is a tapered lathed cork; `Closure_BrassCollar` is a revolved
   brass ferrule profile seated over the neck.
5. `Label_ParchmentPlate` is a curved bracket-corner grid mapped onto the front
   surface, given thickness with non-destructive Solidify and Bevel modifiers.
   `Label_InsetBorder` is a closed rounded ribbon following the bracket outline.
   `Label_FIRE_Text` is real editable text using packed PT Serif Bold, scaled to
   50.5 mm wide, rotated onto the front and projected onto the plate with
   Shrinkwrap. `Label_Flame_Main` and `Label_Flame_Secondary` are two separate
   closed cubic-Bezier relief shapes mapped to the vessel surface, forming the
   split amber flame above the label.
6. Flat preview swatches are node-based Principled materials with only base
   colour, roughness and specular values; no textures are referenced.

## Verification evidence

Built and saved in **Blender 5.3.1**.

- **Fresh reopen check:** the saved `.blend` was reopened in a new headless
  Blender 5.3.1 process and verified independently (exit 0,
  `FRESH_VERIFY_PASS`): metric metres, 13 asset objects in `DE_Vessel`,
  `DE_Closure` and `DE_Label`, evaluated bounds centre `(0, 0, 0)` and size
  `0.120011 × 0.121625 × 0.160000 m`, one `FONT` object with body `FIRE`, font
  `ArchiveSerif_PTSerifBold` with packed file, zero image texture nodes, zero
  external images, no liquid object, all mesh origins at zero, `DE_Root`
  metadata present.
- **`measurements.json` checks:** all 15 checks `true`, including collection
  tree, single `FIRE` text, packed font, no textures/images, no liquid,
  origin-centred within 0.1 mm, height 16 cm, metadata envelope, conforming
  text Shrinkwrap, no destructive modifiers, clean mesh-object origins, and
  evaluated meshes closed.
- **Mesh integrity:** every asset mesh evaluates to a closed manifold solid
  with **0 non-manifold edges** and **0 zero-area faces**. The curved plate
  (156 source boundary edges) and two flame reliefs (672 / 784 source boundary
  edges) are authored as open relief shells and closed by their live Solidify
  modifiers; the `FONT` object is an intentionally open 2D text outline.
- **Preview renders:** CPU Cycles, 64 samples, adaptive sampling threshold
  0.012, denoising, AgX - Punchy at exposure -0.5. The orthographic front,
  side and back views use a flat camera-ray warm neutral background
  (calibrated render background ≈ sRGB 206, 197, 186) with the physical
  backdrop hidden; `three_quarter.png` keeps the seamless review studio floor
  and backdrop. Raw files: `renders/front.png`, `renders/side.png`,
  `renders/back.png`, `renders/three_quarter.png`.
- **Not checked / out of scope:** human visual acceptance, finish-stage
  materials/glaze/wear, Godot import or first-person gameplay readability,
  collision, export/GLB and any gameplay or sorting rule. No Godot project
  files were modified, so the Godot smoke suite was not run for this asset
  stage.

### Reproduce

```bash
# Shape only (not the finish or dragon emblem). From repository root, in a dedicated Blender 5.3.1 session:
# run build_dragonfire_elixir.py, then de_shape_studio.py, then render_shape_review.py
# (paths relative to assets/source/items/dragonfire_elixir/).

# Re-render previews from the saved blend in a fresh headless process:
blender -b assets/source/items/dragonfire_elixir/dragonfire_elixir_shape.blend \
  -P assets/source/items/dragonfire_elixir/render_shape_review.py
```

## Approval checkpoint

Shape and finish approved. No export or Godot integration.
