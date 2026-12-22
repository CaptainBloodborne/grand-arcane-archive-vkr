# Grand Arcane Archive

## Start the game

Use Godot 4.8 (Forward Plus). This is a source-code repository; 3D models, Blender masters, textures and review media are stored separately and ignored by Git. Existing local copies already contain these files. A fresh GitHub clone is not playable until the assets have been restored.

Restore files listed in [`local-assets.txt`](local-assets.txt) from a complete asset collection into the same relative paths. Keep at least `assets/production/` for the main game; preview scenes and their tests also need assets under `staging/`. For example, from a clone's root on Linux, copy the full collection without overwriting tracked source files:

```sh
rsync -a --files-from=local-assets.txt /path/to/complete/project/ ./
```

Keep a separate backup of these files; GitHub does not store them. Update `local-assets.txt` when adding or removing ignored assets required by the project. After restoring the assets, run:

```sh
godot --headless --recovery-mode --editor --path . --import
godot --path .
```

Press Play at `scenes/title.tscn`. `scenes/main.tscn` is the accepted hall; `scenes/end.tscn` offers replay and return. No review replaces this route.

## Find a model

[Asset index and verification](docs/asset-index.md) · [original paths](docs/path-map.tsv) · [production decisions](docs/production_status.md). Look under `assets/production/` for shipping resources, `assets/source/` for masters. Browse masters on disk: `.gdignore` hides this folder from Godot and direct Blender import is disabled. `staging/` stays visible in Godot but outside both export presets.

## Open a review

Open any scene below in Godot and press F6, or run individually:

```sh
godot --path . res://staging/gameplay/sorting/apothecary_sorting.tscn
godot --path . res://staging/gameplay/fire/fire_apothecary.tscn
godot --path . res://staging/gameplay/preview/fire_apothecary_preview.tscn
godot --path . res://staging/containers/weapon_rack/weapon_rack_hall_review.tscn
godot --path . res://staging/containers/weapon_rack/weapon_rack_art_demo.tscn
godot --path . res://staging/items/potions/potion_sorting_corner.tscn
```

## Run tests

After import, from repository root:

```sh
python3 tests/check_paths.py
python3 tools/art/check_shop_exports.py
godot --headless --path . res://tests/smoke.tscn
for test in tests/check_{grand_hall,production_fire,level_sandbox,apothecary,apothecary_sorting,fire_apothecary,placement_preview,potion_sorting,shop_preview,weapon_rack}.gd tools/check_{expanded_layout,stair_routes,meridian_wall,sandbox_routes}.gd tools/godot/validate_arcane_cuirass.gd; do
  godot --headless --path . --fixed-fps 60 --script "$test" || exit 1
done
godot --headless --path . --fixed-fps 60 --script tools/check_meridian_nexus_stage6_1.gd -- --compact
```

Use Bash for brace expansion. Check printed assertions, not exit status alone.
