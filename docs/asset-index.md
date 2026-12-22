# Integration · 2026-12-20

[Exact path crosswalk](path-map.tsv) (repository-relative paths, including sidecars). Reports under `docs/reviews/` retain historical paths, not commands for the current tree. `archive/` holds unused variants. `assets/source/architecture/` retains its linked Blender hierarchy. Production material library: `assets/production/shared/materials/`. Common furniture atlas stays beside GLBs under `assets/production/props/furniture/Textures/`. Audio and startup routes unchanged.

## Object map

Paths below use P = `assets/production/`, S = `assets/source/`, R = `staging/`, T = `tests/`. Dash means no corresponding artifact established. Scope is not new approval.

|ID · domain / scope|Runtime or staged model|Editable source|Review scene|Check|
|---|---|---|---|---|
|Meridian bookshelf · live container|P `containers/meridian_bookshelf/meridian_bookshelf.glb`, `scenes/meridian_tome.tscn`|S `architecture/functional_bookshelf_v2/clean_backing/Bookshelf.blend`|`scenes/main.tscn`|T `check_grand_hall.gd`|
|Apothecary 190 · live cabinet|P `containers/apothecary_190/cabinet.glb`, `scenes/apothecary_190.tscn`|S `containers/apothecary_190/Apothecary_190.blend`|R `containers/apothecary/apothecary_review.tscn`|T `check_apothecary.gd`|
|Bay / compact Nexus · live static architecture|P `architecture/meridian_bay/`, `architecture/meridian_nexus/final/`|S `architecture/meridian_bay.blend`, `architecture/meridian_nexus/meridian_nexus_stage6_1_final.blend`|R `environment/nexus/meridian_nexus_stage6_1_final_review.tscn`|`tools/check_meridian_nexus_stage6_1.gd -- --compact`|
|Weapon rack · approved Stage 2 review only|R `containers/weapon_rack/weapon_rack_review.tscn` incl. plaque|S `containers/weapon_rack_stage1/WeaponRack.blend`|same folder `weapon_rack_hall_review.tscn` empty; `weapon_rack_art_demo.tscn` only for three display swords|T `check_weapon_rack.gd`|
|Armor stand · live wrapper; new design is concept only|`scenes/shelf_armor.tscn`|—|`scenes/main.tscn`|T `smoke.tscn`|
|weapon_fire / tome_frost · live items|P `items/tripo_sword/sword_tripo.tscn`, `items/tripo_book/tome_tripo.tscn`|Tripo FBX packages alongside; no equivalent Blender master verified|`scenes/main.tscn`|T `check_grand_hall.gd`|
|Ember / Astral Weave · studies, not replacements|R `items/ember_blade/ember_blade.tscn`; no Astral runtime|S `items/ember_blade/ember_blade_shape.blend`, `items/astral_weave_tome/astral_weave_tome.blend`|rack demo above; Astral renders only|T `check_weapon_rack.gd` (demo only)|
|Dragonfire FIRE-lettered display / potion proxies · reviews|R `containers/apothecary/dragonfire_display.glb`, `items/potions/`|S `items/dragonfire_elixir/dragonfire_elixir_dragon_label.blend` (selected design, not the display GLB)|R `containers/apothecary/apothecary_full_display.tscn`, `items/potions/potion_lineup.tscn`|T `check_apothecary.gd`|
|Fire · approved live cabinet and procedural bottles|`scenes/fire_cabinet.tscn`, `scenes/fire_bottle.tscn`|`scripts/fire_bottle.gd`|R `gameplay/fire/` and `gameplay/preview/` (separate trials)|T `check_production_fire.gd`, `check_fire_apothecary.gd`, `check_placement_preview.gd`|
|Arcane / elemental cuirass · static props, unapproved as stock|R `items/arcane_cuirass/arcane_cuirass.tscn`, `items/elemental_cuirass/ElementalCuirass.tscn`|S `items/arcane_cuirass/arcane_cuirass.blend`; elemental GLBs only|inspect wrappers in editor|`tools/godot/validate_arcane_cuirass.gd` (Arcane only)|
|Receiving desk · sandbox only|R `environment/receiving_hall/receiving_hall_desk.tscn`|S `environment/receiving_hall/ReceivingHall.blend`|same folder `level_sandbox.tscn`|T `check_level_sandbox.gd`|

`scenes/main.tscn` spawns ten stock IDs three times each, plus five each of potion_fire, potion_ember and potion_live_lava via FireStock (45 items, 45 slots, 15 containers). Eight stock IDs use `scenes/item.tscn` fallback geometry: tome_fire, tome_nature, potion_frost, potion_nature, weapon_frost, weapon_nature, armor_frost, artifact_arcane. Catalog only in this hall: armor_fire, armor_nature, artifact_fire, artifact_nature. See `data/items/<id>.tres`, `scripts/item.gd` and `scripts/slot.gd` for model, collision and fit. Elemental sword PNGs are references only. No substituted models or demo stock.

## Provenance and verification

Historical integration included the approved Weapon Rack review, Nexus comparison inputs and sandbox. Earlier Apothecary sorting scene and test were superseded by synchronized versions, with the same end scene and exact rule. Eleven inherited hashes match Fire before relocation; common rule and UID identical. Historic manifests describe pre-move inputs. Stage 1.3 extended the isolated Fire player and test; Fire gameplay and neutral previews were subsequently integrated into production. See [gameplay reports](reviews/gameplay/).

Godot 4.8.stable.arch_linux.6b1d9928d headless. Clean db73912 baseline: smoke passes with 68 leaked instances and two resources still in use; rack missing demo model (timeout), compact checker missing comparison inputs (exit 1). Assembled and relocated: smoke same diagnostics; hall 327, layout 3798, stairs zero failures, cabinet 480, trials 508/514/493, rack 282, compact 67 pass. Fire tests cover three rows of five, incorrect IDs, retrieval, 15/14/15, neutral comparison. Shop, potion, Nexus 3/4/6, arcade and Arcane wrapper checks pass. Path checker rejected injected forbidden missing path. No export templates found; packaging, visuals, manual play and recipe execution unverified.

## Recovery decision · 2026-12-20

Owner chose six stations for Receiving Hall. Recovered scene had seven, and randomized placement overrode authored desktop transforms. Preserved original d50ebef scene byte-for-byte in `staging/environment/nexus/receiving_hall_seven_stations.tscn` (original UID retained for Nexus Stages 3/4/6; six-station sandbox has a separate UID). Active sandbox uses one armor stand and eight items on desk. Unchanged sandbox gameplay test passed 61 checks; wall check passed. No production changes. Blender 5.3.1 opened all 41 masters with auto-execution off: no missing IDs, all non-packed file dependencies after subtracting weak provenance references resolved inside checkout. Old brush, emblem and bookshelf paths were weak references, not active libraries. No binary edits.

Cold 4.8 imports could add defaults to icon and Tripo logo sidecars. Cuirass validator writes a timestamp. Intermittent Jolt job-limit warnings observed; smoke diagnostics match baseline. No template-based package inspection or manual visual acceptance. Historical review paths are not current integration sources. Promote only with scoped approval: move runtime subset and sidecars, update consumers, keep demos in staging and rerun dependency, cold, interaction and visual checks.
