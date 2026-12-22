extends SceneTree
## godot --headless --path . --fixed-fps 60 --script tests/check_production_fire.gd
const IDS := [&"potion_fire", &"potion_ember", &"potion_live_lava"]
var checks := 0
var failures := 0
var player: CharacterBody3D
var cabinet: Node3D

func _initialize() -> void:
	_run.call_deferred()

func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error(message)

func ticks(count: int) -> void:
	for i in count:
		await physics_frame

func aim(slot: Area3D) -> void:
	player.global_position = cabinet.to_global(Vector3(slot.position.x, 1, 1.85))
	player.velocity = Vector3.ZERO
	await ticks(3)
	player.camera.look_at(slot.shape.global_position)
	await ticks(3)
	player.ray.force_raycast_update()

func progress(count: int, completed: int) -> void:
	check(current_scene.get_node("HUD/Progress/ItemsLabel").text == "Items sorted: %d / 45" % count, "Items HUD %d" % count)
	check(current_scene.get_node("HUD/Progress/ContainersLabel").text == "Containers completed: %d / 15" % completed, "Container HUD %d" % completed)

func hold(item: Item) -> void:
	player.held_item = item
	item.pick_up(player.hold_point)

func _run() -> void:
	create_timer(45).timeout.connect(func(): push_error("Fire timeout"); quit(1))
	change_scene_to_file("res://scenes/main.tscn")
	await scene_changed
	await ticks(3)
	player = current_scene.get_node("Player")
	cabinet = current_scene.get_node("ApothecaryZone/ShelfPotion1")
	var stock := get_nodes_in_group("item")
	check(stock.size() == 45 and get_node_count_in_group("shelf") == 15 and get_node_count_in_group("slot") == 45, "Production totals")
	for item in stock:
		item.freeze = true
		item.land_sound.stream = null
	var bottles: Array[Array] = []
	for id in IDS:
		var group := stock.filter(func(item): return item.data.id == id)
		check(group.size() == 5, "Exactly five " + str(id))
		bottles.append(group)
	if not bottles.all(func(group): return group.size() == 5) or cabinet.slots.size() != 15:
		quit(1)
		return
	progress(0, 0)
	var changes := [0]
	for slot in cabinet.slots:
		slot.contents_changed.connect(func(): changes[0] += 1)
	# All nine recipe/held pairs present the same neutral visual material, even wrong fits.
	for i in 3:
		var item: Item = bottles[i][0]
		hold(item)
		for j in 3:
			var slot: Area3D = cabinet.rows[j].slots[2]
			await aim(slot)
			check(cabinet.accepts_at(slot, item.data) == (i == j), "Exact row identity")
			check(player.is_on_floor() and player.aimed_slot == slot and player.placement_ghost != null and player.placement_ghost.visible, "Neutral ray preview %d/%d" % [i, j])
			if player.placement_ghost:
				check(player.placement_ghost.global_transform.is_equal_approx(slot.global_transform * item.snap_transform(slot)), "Settled preview transform")
				check(player.placement_ghost.get_children().all(func(part): return part is MeshInstance3D and part.material_override.albedo_color.is_equal_approx(Color(0.92, 0.97, 1.0, 0.35))), "Neutral material")
			check(slot.mesh.material_overlay == null, "No box overlay")
			progress(0, 0)
		item.drop()
		player.held_item = null
		item.freeze = true
	check(changes[0] == 0, "Aiming never changes contents")
	# Wrong but fitting bottle counts only after correct placement, with local row error.
	var wrong: Item = bottles[1][0]
	hold(wrong)
	var top: Area3D = cabinet.rows[0].slots[0]
	await aim(top)
	player._on_interact()
	await ticks(15)
	check(top.occupant == wrong and cabinet.rows[0].state == 1 and cabinet.rows[1].state == 0, "Wrong fit accepted, isolated red row")
	progress(0, 0)
	await aim(top)
	player._on_interact()
	check(player.held_item == wrong and top.is_empty() and cabinet.rows[0].state == 0, "Retrieve wrong bottle")
	wrong.drop()
	wrong.freeze = true
	player.held_item = null
	# Use all 15 real slots, including corners and populated neighbors; compare preview to settled geometry.
	var count := 0
	for i in 3:
		for j in 5:
			var item: Item = bottles[i][j]
			var slot: Area3D = cabinet.rows[i].slots[j]
			hold(item)
			await aim(slot)
			check(player.aimed_slot == slot and player.placement_ghost != null and player.placement_ghost.visible, "Preview " + str(slot.name))
			var before: Array = []
			if player.placement_ghost:
				for part in player.placement_ghost.get_children():
					before.append([part.mesh, part.global_transform])
			player._on_interact()
			await ticks(15)
			check(slot.occupant == item and player.held_item == null and not player.placement_ghost.visible, "Place " + str(slot.name))
			var geometry := item.find_children("*", "MeshInstance3D", true, false).filter(func(part): return part.is_visible_in_tree())
			check(geometry.size() == before.size(), "All visible mesh parts previewed")
			for k in mini(geometry.size(), before.size()):
				check(geometry[k].mesh == before[k][0] and geometry[k].global_transform.is_equal_approx(before[k][1]), "Preview equals settled actual mesh")
			count += 1
			progress(count, int(count == 15))
		check(cabinet.rows[i].state == 2, "Row restored")
	check(cabinet.is_complete and not paused, "One cabinet completed, no hall win")
	var middle: Area3D = cabinet.rows[1].slots[2]
	await aim(middle)
	player._on_interact()
	check(middle.is_empty() and not cabinet.is_complete and cabinet.rows[0].state == 2 and cabinet.rows[1].state == 0 and cabinet.rows[2].state == 2, "Reversible isolated completion")
	progress(14, 0)
	await aim(middle)
	player._on_interact()
	progress(15, 1)
	# Occupied and physically incompatible targets refuse the held object.
	var tome: Item = stock.filter(func(item): return item.data.category == ItemData.Category.TOME)[0]
	hold(tome)
	await aim(middle)
	player._on_interact()
	check(player.held_item == tome and middle.occupant == bottles[1][2], "Occupied target refuses replacement")
	tome.drop()
	tome.freeze = true
	player.held_item = null
	await aim(middle)
	player._on_interact()
	var removed: Item = player.held_item
	removed.drop()
	removed.freeze = true
	player.held_item = null
	hold(tome)
	await aim(middle)
	check(not player.placement_ghost.visible, "Oversized item has no preview")
	player._on_interact()
	check(player.held_item == tome and middle.is_empty(), "Oversized item refused")
	tome.drop()
	tome.freeze = true
	player.held_item = null
	hold(removed)
	await aim(middle)
	player._on_interact()
	progress(15, 1)
	print("PRODUCTION FIRE ", "PASS" if failures == 0 else "FAIL", " (", checks, " checks, ", failures, " failed)")
	quit(int(failures > 0))
