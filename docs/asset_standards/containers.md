# Containers — what the player can use

An empty sorting compartment promises a place to put something. Keep its opening, deck, item clearance and selectable target usable together. Fill unused architectural space with solid ornament, not identical empty mouths. Keep the visual frame independent of the level’s slot count and rule; changing a sign must not change what completes a container. See [classification](classification.md) for sign content.

## IMPLEMENTED — playable containers

The live [Meridian bookcase](../../scenes/meridian_tome.tscn) has three MEDIUM targets, one per tier at local Y = 0.44, 0.94, 1.44 m, all at X = 0, Z = 0.32 m. The [earlier shelf](../../scenes/shelf_tome.tscn) used Y = 0.13, 0.56, 0.99 m at X = 0, Z = −0.19 m.

The [Fire cabinet](../../scenes/fire_cabinet.tscn) has three rows of five SMALL slots. The [Nature and Frost cabinets](../../scenes/apothecary_190.tscn) each have three SMALL slots. The [weapon shelf](../../scenes/shelf_weapon.tscn) has three LONG slots; the armor stand, altar and vault have one slot each. A level can override slot size, snap pose and rule.

[Slot geometry](../../scripts/slot.gd) is an interaction box above a slot origin, not the dimensions of a compartment or the item collider. [Slot placement](../../scripts/item.gd) uses that origin and snap offset/rotation; align upright origins with the supporting deck. Keep trim, dividers, backing and adjacent items clear of the insertion path. The [player](../../scripts/player.gd) highlights an empty aimed slot while holding an item; that highlight means a target exists, not that the held item satisfies the rule. Occupied slots support pickup; a taken or too-small target refuses placement. The sign and HUD indicate completion, which can reverse after pickup.

## IMPLEMENTED — Meridian furniture for Blender and isolated Godot review

Dimensions and datums below come from the [finished source record](../../assets/source/architecture/functional_bookshelf_v2/finished/README.md). The [review elevation](../../assets/source/architecture/functional_bookshelf_v2/finished/review/Front.png) shows appearance; use the source record rather than scaling a picture.

| Part | Measured geometry (metres) |
| --- | --- |
| Outer frame | 2.38 W × 2.80 H × 0.44 D. Rear-centre origin on walking floor, 0.200 m forward of the structural wall. This clears the projecting sill by 0.018 m. Do **not** put this case on the sill. |
| Elevation from floor | Plinth 0–0.280; functional insert 0.280–1.960; classification panel 1.960–2.464; crown 2.464–2.800. |
| Removable cassette | Three columns × three rows. Each mouth 0.70 W, clear height 0.46 / 0.46 / 0.48 bottom to top, nominal depth 0.28. Teal backing is uninterrupted. Decks at 0.44 / 0.94 / 1.44. |
| Suggested targets (**PROPOSED**, not slot nodes) | X = −0.75 / 0 / +0.75, height = 0.58 / 1.08 / 1.58, depth = 0.32 toward room from furniture origin. Do not use target-centre heights as deck heights. |

The [wall-kit notes](../../assets/source/architecture/README.md) separately propose a sill-mounted rack with 0.24 W × 0.30 H × 0.22 D **clear per three-book compartment**, at 0.08 m book pitch. That rack was not implemented; the existing MEDIUM target is wider than its pitch. Do not apply that spec to the floor-standing case or treat the decorative folio insert as a container. See [architecture](architecture.md) for wall clearances and [tomes](tomes.md) for actual item bounds.

The later [plaque revision](../../assets/source/architecture/functional_bookshelf_v2/plaque_and_arcade_checkpoint/Bookshelf.blend) keeps the same case, compartments and floor placement but replaces the sign lettering with the approved 20%-larger warm-ivory treatment on dark teal. `meridian_bookshelf.blend` remains the earlier source and is not the current plaque reference. The three-arch upper module in [architecture](architecture.md) is solid ornament or glazing above the case, **not a container**: it has no slot, target or storage mouth, in either the glazed or blind variant. In the static Godot review context, the `ARCANE TOMES` legend is baked from the source FONT to a 1,940-triangle mesh so the plaque reads correctly; the source object remains editable and the production sign/rule mapping is still open.

### Clean backing revision

The [corrected editable shelf](../../assets/source/architecture/functional_bookshelf_v2/clean_backing/Bookshelf.blend) supersedes the plaque checkpoint **for Godot review export only**. The checkpoint remains unchanged. Blender inspection found two separate midnight-enamel `Backing pinstripe` meshes per liner: 2 mm wide, with their rear faces touching the teal front at Y = −0.140 m and their visible faces 0.6 mm farther into the room. The narrow strips account for the broken dark lines; this does not establish Z-fighting. Only those 18 objects were removed. Each evaluated liner is closed with 54 distinct faces and one flat front. No second overlapping backing was found.

Old/new GLBs match on retained vertex positions, indices, transforms, material assignments and embedded images. All nine liner meshes, including their UVs, match exactly. The static review shelf now has 100 meshes, 18,520 triangles and six materials. Case size, compartment dimensions, floor placement and `ARCANE TOMES` plaque are unchanged.

**Godot visual check:** in both glazed and blind modes, all nine backings appeared uninterrupted up close, at normal interaction distance, across the room, from both sides and during the sampled lateral camera sweep. No visible backing flicker, hole or material shift. [Matched before/after, full shelf, nine-panel sheets and motion clips](../../assets/source/architecture/functional_bookshelf_v2/clean_backing/review/). Results apply to this preview and hardware, not all renderers or gameplay. **Visually approved — clean backing in all nine compartments.** User review: “Result is approved. Back panels look good now.”

## Playable Grand Hall mapping

Owner's shared-hall brief authorizes both masters in `scenes/main.tscn`. [Meridian case](../../scenes/meridian_tome.tscn): three centred MEDIUM targets on real decks, six closed ornamental inserts, generic rule sign instead of baked Arcane classification. [Nature and Frost](../../scenes/apothecary_190.tscn): three centred SMALL targets at 0.64/0.96/1.28 m, local Z +0.08 m; 15 passive markers outside `Slots`. Owner approved matching potion names and rules for merge. `ShelfPotion2` and `ShelfPotion3` use potion category plus Nature (Verdant Tonic) and Frost (Winter Draught), respectively. `ShelfPotion1` requires a Fire potion matching the [recipe ID for its row](../../scripts/fire_cabinet.gd): Dragonfire Elixir, Ember Potion or Live Lava, top to bottom. Wrong items may physically fit but do not count. [First-person regression and review limits](../../docs/reviews/environment/grand_hall/README.md).

## IMPLEMENTED — Weapon Rack for isolated Godot Stage 2 review

[Weapon Rack review scene](../../staging/containers/weapon_rack/weapon_rack_review.tscn) (`1.800 × 0.450 × 2.000 m`, floor-centred origin, `+Z` front, exported from frozen [Stage 1 master](../../assets/source/containers/weapon_rack_stage1/WeaponRack.blend)) is verified in isolated [playable](../../staging/containers/weapon_rack/weapon_rack_hall_review.tscn) and [art demonstration](../../staging/containers/weapon_rack/weapon_rack_art_demo.tscn) Grand Hall copies, **not** yet promoted to `scenes/main.tscn`. Three horizontal `LONG` slots sit at `X = 0`, `Y = 0.47 / 0.87 / 1.27 m`, `Z = +0.111 m` (`snap_rotation_degrees = (0, 0, -90)` placing `+Y` blade tips right and hilts left) over brass cradles at `X = ±0.200 m`. Option A rack-only clearance constraint: keep centered stock within `local X ∈ [-0.690, +0.690] m` (`1.38 m` max span, `30 mm/end` clear of inner post faces at `±0.720 m`). Five structure colliders match the plinth, posts, recessed backing, and crown without blocking `InteractRay`. See [Stage 2 report and gameplay compatibility audit](../../docs/reviews/containers/weapon_rack/README.md).

## Approval and accessibility checkpoint

Before placing the review furniture, agree which compartments are active, what occupies the others, and how many matching items the level supplies. The sandbox currently has three tomes, not nine. Keep category/element reliefs and rule plaque separate from the frame. A sign above closed ornament must not invite placement.

For any authorized integration, approach every active opening **in first person** with the actual [player scene](../../scenes/player.tscn) (camera-local forward ray: 2.5 m). From a standable position, read the sign, aim at each empty slot, place a fitting item, check deck contact and neighbour clearance, then target it again to remove it. Confirm the intended target highlights, not its neighbour; check outer columns and both extreme rows with adjacent slots occupied. Verify player blocking, held-item clipping and reversible completion. The Blender [fit check](../../assets/source/architecture/functional_bookshelf_v2/finished/check_fit.py) samples nine sightlines and insertion paths; it does not establish these runtime results.

## 2026-12-20 · Integration scope, not promotion

[Asset index, path map and verification](../asset-index.md). Accepted hall unchanged. Gameplay 1.1–1.3, rack demo and legacy sandbox remain isolated in `staging/`. Earlier review paths are historical. Owner selected six-station tabletop sandbox; original seven-station scatter trial preserved in `staging/environment/nexus/receiving_hall_seven_stations.tscn` (Nexus review dependency).
