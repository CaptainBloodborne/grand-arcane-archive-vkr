# Grand Arcane Archive | Receiving hall

The armillary, animated atlas and receiving desk are integrated into the gameplay sandbox. `assets/source/environment/receiving_hall/ReceivingHall.blend` is the editable Blender 4.3.2 master with both textures packed. The game-ready export and scenes are in `staging/environment/receiving_hall/`.

## Test the sandbox

From project root:

```bash
godot --headless --recovery-mode --editor --path . --import
godot --headless --fixed-fps 60 --path . --script res://tests/check_level_sandbox.gd
godot --headless --fixed-fps 60 --path . --script res://tools/check_sandbox_routes.gd
godot --headless --path . res://tests/smoke.tscn
godot --path . res://staging/environment/receiving_hall/level_sandbox.tscn
```

## Edit in Blender

Open ReceivingHall.blend for further art direction in Blender. The three collections contain the desk, armillary and suspension. The packed atlas is an original fictional map. Blender Z is height. The desktop meets the physics surface at approximately 0.978 m, the globe center is 4.55 m above the floor, and the ceiling rose meets the soffit at 9.50 m. The outer meridian spans approximately 3.34 m. Keep the model origin at the desk center on the floor. Keep the animated mesh named AtlasSphere and retain its origin at the globe center. In Godot, `staging/environment/receiving_hall/receiving_hall_desk.tscn` owns the collision, reading light and 144-second atlas rotation. The GLB batches the static meshes by assembly and material.

## Review evidence

The four preview images on the included sheet are Blender renders. The two architectural views use meshes exported from the running sandbox and staged lighting. First-person mouse-look and the final materials and lighting on the target GPU need a local Godot playtest.

On the supplied archive with Godot 4.7.2, the post-change sandbox gameplay suite passed 61 checks and the MVP reported SMOKE PASS. The route checker hit its existing gallery waypoint failure at the tome shelf, at the same position before and after the art change. The MVP emitted its existing shutdown diagnostics about 68 leaked ObjectDB instances and two resources still in use.

Start at the entrance and look straight ahead, then take the staff to the gallery. Look back at the desk from the rail and check whether the item colors still read clearly against the leather while sorting.
