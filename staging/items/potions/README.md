# Apothecary potion family

Three native Godot visual scenes, authored for this project with `tools/art/build_potion_models.gd`. No purchased models, textures, or paid generation used.

- Fire: rounded amber-red flask.
- Frost: eight-sided blue flask.
- Nature: tapered green flask.
- Shared details: brass collars, cork, parchment-colored plate, engine-rendered element text.

26 cm nominal height; centered origin matches Item's collision body. Sorting corner scales each visual to its randomized collision dimensions. Models only replace visuals in the sorting playtest; original ItemData resources and main shop remain unchanged.

Deliberate simplification: opaque glazed material, not transparent glass with simulated liquid. This avoids transparency ordering problems and keeps silhouettes readable. Materials are constant PBR values; no UV-dependent textures. Bottles are low-poly review assets, not finished hero props.

Visual review: checked in the running `staging/items/potions/potion_lineup.tscn` scene after correcting triangle winding. Sorting tests verify outward body normals, correct labels, rule rejection, completion, retrieval and recovery. Final appearance still needs user approval under shop lighting.

Open `staging/items/potions/potion_sorting_corner.tscn` and press F6 to play with these models. Open `staging/items/potions/potion_lineup.tscn` for a close-up comparison. Neither preview supplies the live Fire bottles.
