# Classification — rules, signs and visual hints

## IMPLEMENTED — gameplay metadata is authoritative

[ItemData](../../scripts/item_data.gd) defines category (`TOME`, `POTION`, `WEAPON`, `ARMOR`, `ARTIFACT`), element (`NONE`, `FIRE`, `NATURE`, `FROST`, `ARCANE`) and rarity (1–5). [Item resources](../../data/items/) assign values. Shape, size class, display name, model and color are separate fields. Neither a purple cover nor a compass mesh sets `element`; for example the ornate [Frostbound Tome](../../data/items/tome_frost.tres) is `FROST`.

| Predicate in [ShelfRule.accepts](../../scripts/shelf_rule.gd) | Example in [data/rules](../../data/rules/) |
| --- | --- |
| `CATEGORY`: exact category | Tome, Potion and Weapon rules; Armor rule displays “Armor Stand”. |
| `ELEMENT`: exact element, across categories | `rule_element_fire.tres`: “Flame Altar”. |
| `RARITY`: exact value; `MIN_RARITY`: inclusive lower bound | `rule_legendary_vault.tres` uses minimum 3, not exact 3. |
| `COMPOSITE`: AND of enabled category, element and minimum-rarity checks | `rule_arcane_relics.tres`: “Arcane Curiosities” requires ARTIFACT and ARCANE; no rarity check. |

[Standard shelves](../../scripts/shelf.gd) evaluate the rule on contents changes. A wrong classification can occupy a physically compatible spot without completing it. The [potion playtest slot](../../staging/items/potions/potion_sorting_slot.gd) likewise allows a fitting potion in the wrong row; its [preview progress counter](../../staging/items/potions/potion_sorting_corner.gd) counts only matching placements.

## Signs the player actually sees

- Standard containers set `Sign.text` from `rule.label()` (`?` if missing). A nonempty `custom_label` overrides generated text, not the predicate. Generated labels name the category, element + “Items”, exact rarity or rarity with `+`; compound labels join enabled parts, using `★` for a minimum. Green and a pulse mark completion; white marks return to incomplete. Neither color encodes item rarity.
- The [player hint](../../scripts/player.gd) shows the aimed or held item's display name, category, element and numeric rarity. [Potion preview rows](../../staging/items/potions/potion_sorting_corner.tscn) instead display explicit “FIRE POTIONS”, “FROST POTIONS”, “NATURE POTIONS” labels and placement pads. The [bottle family](../../staging/items/potions/README.md) pairs red/blue/green with distinct silhouettes and readable element text; these are examples, not a universal color key.

## IMPLEMENTED — reusable review symbols, not rule bindings

The [Meridian classification panel](../../assets/source/architecture/functional_bookshelf_v2/finished/review/Classification.png) reads left to right: open-book **Tome** category relief, ringed compass-and-jewel **Arcane** element relief, then the **“ARCANE TOMES”** rule plaque. The [furniture source](../../assets/source/architecture/functional_bookshelf_v2/finished/README.md) keeps those parts and an optional rarity socket independent. The roundel on the crown is not evidence of a particular rarity. Likewise, the decorative [archive banner](../../scenes/architecture/archive_banner.tscn) carries a book motif but has no sorting rule.

[arcane_emblem_source.blend](../../assets/source/items/astral_weave_tome/reference/arcane_emblem_source.blend) contains the shelf emblem's two rings, compass and jewel; the [prototype tome](tomes.md) reuses the same geometry on cover and spine. This is a concrete match between item and shelf art, not an implemented Arcane tome resource. The [sandbox tome shelf](../../staging/environment/receiving_hall/level_sandbox.tscn) uses `rule_tome.tres`: any tome, **not** only Arcane tomes. Do not put the prototype plaque on that station unchanged.

[Weapon Rack Stage 2](../../docs/reviews/containers/weapon_rack/README.md) splits crown plaque presentation into two independently replaceable mounts (`PlaqueMount/LeftIconMount` for weapon type, `PlaqueMount/RightIconMount` for elemental school) via [weapon_rack_plaque.gd](../../staging/containers/weapon_rack/weapon_rack_plaque.gd), keeping sorting rules owned by `ShelfRule`. Five review GLBs exist (`emblem_weapon_sword.glb`, `emblem_element_{fire,frost,nature,arcane}.glb`); playable hall copies display neutral `"Weapons"` text in the same frame with zero icon meshes because `rule_weapon.tres` accepts any `WEAPON` and `ItemData` has no weapon subtype field. Spear/staff emblems and an Arcane weapon resource remain unauthored.

**Awaiting input:** no complete approved symbol set for the other categories/elements, rarity marks or automatic mapping from metadata to reliefs was identified. Before extending the set, agree on meanings, compound-rule layout and who supplies label text. Keep unconfirmed marks decorative or absent; never derive predicates from a badge, material, glow or asset name.
