extends SceneTree
## godot --headless --path . --fixed-fps 60 --script tests/check_grand_hall.gd
const MAIN := "res://scenes/main.tscn"
var player: CharacterBody3D
var checks := 0
var failures := 0

func _initialize() -> void:
	_run.call_deferred()

func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error(label)

func scene(path: String) -> void:
	await scene_changed
	print(current_scene.scene_file_path)
	check(current_scene.scene_file_path == path, path)
	await physics_frame

func walk(x: float, z: float, floor_y := 0.0) -> void:
	for frame in 360:
		var delta := Vector2(x - player.position.x, z - player.position.z)
		if delta.length() < 0.1:
			break
		var dir := delta.normalized()
		Input.action_press("move_right", maxf(dir.x, 0))
		Input.action_press("move_left", maxf(-dir.x, 0))
		Input.action_press("move_back", maxf(dir.y, 0))
		Input.action_press("move_forward", maxf(-dir.y, 0))
		await physics_frame
	for action in ["move_right", "move_left", "move_back", "move_forward"]:
		Input.action_release(action)
	await physics_frame
	var goal := Vector3(x, floor_y + 1, z)
	check(player.is_on_floor() and player.position.distance_to(goal) < 0.2, "walk %s reached %s" % [goal, player.position])

func interact() -> void:
	player.ray.force_raycast_update()
	player._on_interact()

func exercise(shelf: Node3D, slot: Area3D, item: Item) -> void:
	# Present one real spawned item away from random pile, then use player ray for all four actions.
	player.position = shelf.to_global(Vector3(slot.position.x, 1, 1.85))
	player.velocity = Vector3.ZERO
	item.freeze = true
	item.global_transform = Transform3D(Basis.IDENTITY, player.position - shelf.basis.z * 0.75)
	await physics_frame
	await physics_frame
	player.camera.look_at(item.global_position)
	interact()
	check(player.held_item == item, "pickup " + item.name)
	player.camera.look_at(slot.shape.global_position)
	await create_timer(0.3).timeout
	check(player.is_on_floor() and player.aimed_slot == slot, "target " + str(slot.get_path()))
	var hint: String = current_scene.get_node("HUD/HintLabel").text
	check(hint.is_empty() if slot.neutral_preview else hint.contains(item.data.display_name), "held HUD " + item.name)
	interact()
	await create_timer(0.3).timeout
	check(slot.occupant == item, "place " + item.name)
	if shelf.name.begins_with("ShelfPotion"):
		var bottom := INF
		for part in item.find_children("*", "MeshInstance3D", true, false):
			if part.is_visible_in_tree():
				bottom = minf(bottom, (part.global_transform * part.get_aabb()).position.y)
		check(absf(bottom - slot.global_position.y) < 0.001, "bottle base " + item.name)
	interact()
	check(player.held_item == item and slot.is_empty() and not shelf.is_complete, "retrieve " + item.name)
	interact()
	await create_timer(0.3).timeout
	check(slot.occupant == item, "replace " + item.name)

func finish_round(play: bool) -> void:
	var pool := get_nodes_in_group("item")
	for shelf in get_nodes_in_group("shelf"):
		var fire: bool = shelf.name == &"ShelfPotion1"
		if shelf.name.begins_with("ShelfWeapon"):
			var caption: String = ["Fire Swords", "Frost Spears", "Nature Staves"][shelf.get_index()]
			check(shelf.rule == preload("res://data/rules/rule_weapon.tres") and shelf.get_node("Sign").text == caption, shelf.name)
		elif not fire:
			check(shelf.get_node("Sign").text == shelf.rule.label(), shelf.name)
		var potion: bool = shelf.name.begins_with("ShelfPotion")
		if fire:
			check(shelf.slots.size() == 15 and shelf.rows.size() == 3, "Fire cabinet capacity")
			for i in 3:
				check(shelf.rows[i].plaque.text == ["Dragonfire Elixir", "Ember Potion", "Live Lava"][i], "Fire row caption")
		elif potion:
			check(shelf.get_node("PlacementMarkers").find_children("*", "Marker3D", false, false).size() == 15, "passive markers")
			var expected: String = ["Dragonfire Elixir", "Verdant Tonic", "Winter Draught"][shelf.get_index()]
			check(shelf.slots.size() == 3 and shelf.rule.label() == expected, expected)
			for data in current_scene.get_node("Items").items:
				check(shelf.rule.accepts(data) == (data.display_name == expected), expected + " vs " + data.display_name)
			for label in ["BottomLegend", "TopLegend"]:
				check(shelf.get_node(label).text == shelf.rule.label(), label)
		for slot in shelf.slots:
			if fire:
				var marker: Marker3D = shelf.get_node("PlacementMarkers/" + str(slot.name))
				check(slot.size_class == ItemData.SizeClass.SMALL and slot.position.is_equal_approx(marker.position), "Fire deck")
			elif potion:
				var deck: float = [0.64, 0.96, 1.28][slot.get_index()]
				check(slot.size_class == ItemData.SizeClass.SMALL and slot.position.is_equal_approx(Vector3(0, deck, 0.08)), "deck")
			var i := pool.find_custom(func(it): return slot.accepts(it) and shelf.accepts_at(slot, it.data))
			if i < 0 or not slot.is_empty():
				check(false, "stock mismatch " + shelf.name)
				quit(1)
				return
			var item: Item = pool.pop_at(i)
			if play and (potion or shelf.name.begins_with("ShelfTome")):
				await exercise(shelf, slot, item)
			else:
				slot.place(item)
		check(shelf.is_complete, "complete " + shelf.name)
	check(paused and current_scene.get_node("HUD/WinLabel").visible, "win pause")
	check(current_scene.get_node("HUD/Progress/ItemsLabel").text == "Items sorted: 45 / 45", "item HUD")
	check(current_scene.get_node("HUD/Progress/ContainersLabel").text == "Containers completed: 15 / 15", "container HUD")
	await scene("res://scenes/end.tscn")

func _run() -> void:
	change_scene_to_file(MAIN)
	await scene(MAIN)
	var hall := current_scene
	check(hall.name == "Main" and not hall.has_node("ReviewHUD") and not hall.has_node("Stations"), "production root")
	var lights := hall.find_children("*", "Light3D", true, false).filter(func(light): return light.is_visible_in_tree())
	check(hall.find_children("*", "WorldEnvironment", true, false).size() == 1 and lights.size() == 9, "environment")
	check(hall.find_children("MeridianNexus*", "Node3D", true, false).filter(func(n): return n.scene_file_path.ends_with("meridian_nexus_stage6_1_final.tscn")).size() == 1, "single Nexus")
	check(hall.find_children("*containment shell", "MeshInstance3D", true, false).size() == 4, "four compact orbs")
	check(hall.get_node("MeridianNexusStage6_1").scene_file_path == "res://scenes/architecture/meridian_nexus_stage6_1_final.tscn", "final Nexus")
	check(get_node_count_in_group("item") == 45 and get_node_count_in_group("slot") == 45 and get_node_count_in_group("shelf") == 15, "stock")
	player = hall.get_node("Player")
	for point in [Vector2(-3, 9), Vector2(-3, 0), Vector2(-3, -4), Vector2(3, -4), Vector2(3, 0), Vector2(5.9, 2.4), Vector2(12, 6), Vector2(12, -6), Vector2(12, -2), Vector2(9, -2)]:
		await walk(point.x, point.y)
	await walk(9, -9, 3.125)
	await walk(-6, -10, 3.125)
	await walk(9, -9, 3.125)
	await walk(9, -2)
	await walk(4, -5)
	await walk(0, -8.6)
	await walk(0, -13.3, -3)
	await walk(2.7, -13.3, -3)
	await walk(2.7, -8.5, -3)
	await walk(2.7, -13.3, -3)
	await walk(0, -13.3, -3)
	await walk(0, -8.6)
	change_scene_to_file(ProjectSettings.get_setting("application/run/main_scene"))
	await scene("res://scenes/title.tscn")
	current_scene.get_node("%PlayButton").pressed.emit()
	await scene(MAIN)
	var reload := InputEventAction.new()
	reload.action = "reload"
	reload.pressed = true
	current_scene._unhandled_input(reload)
	await scene(MAIN)
	player = current_scene.get_node("Player")
	await finish_round(true)
	current_scene.get_node("%PlayAgainButton").pressed.emit()
	await scene(MAIN)
	await finish_round(false)
	current_scene.find_child("TitleButton").pressed.emit()
	await scene("res://scenes/title.tscn")
	print("GRAND HALL checks=", checks, " failures=", failures)
	quit(1 if failures else 0)
