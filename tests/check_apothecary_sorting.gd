extends SceneTree

const MAIN := "res://scenes/main.tscn"
const REVIEW := "res://staging/gameplay/sorting/apothecary_sorting.tscn"
const RESULTS := "res://staging/gameplay/sorting/apothecary_sorting_end.tscn"
const IDS := [&"potion_fire", &"potion_nature", &"potion_frost"]
const SIGNS := ["Dragonfire Elixir", "Verdant Tonic", "Winter Draught"]
const VAULT := preload("res://data/rules/rule_legendary_vault.tres")
var checks := 0
var failures := 0
var other_rules := {}
var player: CharacterBody3D
var total := 33

func _initialize() -> void:
	call_deferred("_run")

func _check(ok: bool, message: String) -> bool:
	checks += 1
	if not ok:
		failures += 1
		push_error(message)
	return ok

func _run() -> void:
	create_timer(30).timeout.connect(func():
		push_error("Apothecary test timed out")
		quit(1))
	var done = await _play()
	var passed: bool = done == true and failures == 0
	print("APOTHECARY SORTING ", "PASS" if passed else "FAIL", " (", checks, " checks, ", failures, " failed)")
	quit(0 if passed else 1)

func _action(action: StringName) -> void:
	var event := InputEventAction.new()
	event.action = action
	event.pressed = true
	root.push_input(event)
	var release := InputEventAction.new()
	release.action = action
	release.pressed = false
	root.push_input(release)

func _wait_for(path: String, previous: int) -> bool:
	for frame in 180:
		await process_frame
		if current_scene != null and current_scene.get_instance_id() != previous and current_scene.scene_file_path == path:
			return _check(not paused, "Paused after loading " + path)
	return _check(false, "Did not transition to " + path)

func _progress(items: int, containers: int) -> void:
	var hud := current_scene.get_node("HUD")
	var a: String = hud.get_node("Progress/ItemsLabel").text
	var b: String = hud.get_node("Progress/ContainersLabel").text
	_check(a == "Items sorted: %d / %d" % [items, total] and b == "Containers completed: %d / 15" % containers,
		"Expected %d items, %d containers; got %s, %s" % [items, containers, a, b])
	_check(paused == (items == total) and hud.get_node("WinLabel").visible == paused, "Win state at %d" % items)

func _cabinet(index: int) -> Node:
	return current_scene.get_node("ApothecaryZone/ShelfPotion%d" % (index + 1))

func _stock(id: StringName) -> Array:
	return get_nodes_in_group("item").filter(func(item): return item.data.id == id)

func _identity(rule: ShelfRule, data: ItemData) -> void:
	var copy := data.duplicate() as ItemData
	copy.id = &"other"
	_check(not rule.accepts(copy), "Same attributes, different ID: " + data.display_name)
	copy.id = data.id
	copy.display_name = "Renamed"
	_check(rule.accepts(copy), "Renamed duplicate: " + data.display_name)
	copy.id = &""
	_check(not rule.accepts(copy) and not rule.accepts(null), "Empty/null candidate")
	var invalid = rule.duplicate()
	invalid.expected = null
	_check(not invalid.accepts(data) and invalid.label() == "?", "Missing definition")
	invalid.expected = copy
	_check(not invalid.accepts(data) and not invalid.accepts(copy) and invalid.label() == "?", "Empty expected ID")

func _plaques(i: int, complete: bool) -> void:
	var shelf := _cabinet(i)
	var ink := Color("126136") if complete else Color("391b10")
	_check(shelf.is_complete == complete and shelf.get_node("Sign").display_item == null, SIGNS[i] + " rule-driven state")
	for label in ["Sign", "BottomLegend", "TopLegend"]:
		var plaque: Label3D = shelf.get_node(label)
		_check(plaque.text == SIGNS[i] and plaque.modulate == ink, "%s %s complete=%s" % [SIGNS[i], label, complete])

func _inspect(production: bool) -> bool:
	player = current_scene.get_node("Player")
	total = 45 if production else 33
	_progress(0, 0)
	_check(get_nodes_in_group("slot").size() == total and player.held_item == null, "Empty start, expected slots")
	# Keep random spawns still and avoid dummy audio playback during accelerated tests.
	for item in get_nodes_in_group("item"):
		item.freeze = true
		item.land_sound.stream = null
	var recipes: Array[ItemData] = []
	for id in IDS:
		var data: ItemData = load("res://data/items/%s.tres" % id)
		if not _check(data != null and data.id == id and _stock(id).size() == (5 if production and id == IDS[0] else 3), "Catalog ID and stock: " + str(id)):
			return false
		recipes.append(data)
	_check(VAULT.accepts(recipes[2]), "Winter Draught remains vault eligible")
	for i in 3:
		var shelf := _cabinet(i)
		var rule: ShelfRule = shelf.rule
		if production and i == 0:
			_check(shelf.slots.size() == 15 and shelf.rows.size() == 3, "Production Fire capacity")
			for row in shelf.rows:
				_check(row.slots.size() == 5 and row.slots.all(func(slot): return slot.is_empty()), "Empty Fire row")
			continue
		if not _check(shelf.slots.size() == 3 and rule != null, str(shelf.name) + " capacity/rule"):
			return false
		_plaques(i, false)
		_check(rule.label() == SIGNS[i], SIGNS[i])
		var markers := shelf.get_node("PlacementMarkers").get_children()
		_check(markers.size() == 15 and markers.all(func(m): return m is Marker3D and not m.is_in_group("slot") and m.get_child_count() == 0), SIGNS[i] + " passive markers")
		for j in 3:
			var slot: Node = shelf.slots[j]
			var deck := Vector3(0, 0.64 + 0.32 * j, 0.08)
			_check(slot.is_in_group("slot") and slot.is_empty() and slot.size_class == ItemData.SizeClass.SMALL and slot.position.is_equal_approx(deck), str(slot.get_path()))
			_check(rule.accepts(recipes[j]) == (i == j), "%s vs %s" % [shelf.name, IDS[j]])
		if production:
			# Accepted Grand Hall already pairs category and element; only the generic resource is broad.
			var alternate := recipes[i].duplicate() as ItemData
			alternate.id = &"other"
			_check(rule.accepts(alternate), "Production still uses metadata: " + SIGNS[i])
			_check(preload("res://data/rules/rule_potion.tres").accepts(recipes[i]), "Generic potion rule: " + SIGNS[i])
		else:
			_identity(rule, recipes[i])
	for shelf in get_nodes_in_group("shelf"):
		if shelf.get_parent() == current_scene.get_node("ApothecaryZone"):
			continue
		var path := current_scene.get_path_to(shelf)
		if production:
			other_rules[path] = shelf.rule
		else:
			_check(other_rules.get(path) == shelf.rule, "Changed rule: " + str(path))
	return _check(other_rules.size() == 12, "Twelve other stations")

func _interact(shelf: Node3D, target: Node3D) -> bool:
	player.global_position = shelf.to_global(Vector3(0, 1, 1.85))
	player.velocity = Vector3.ZERO
	for tick in 3:
		await physics_frame
	var aim := target.get_node("CollisionShape3D").global_position as Vector3
	player.camera.look_at(aim)
	player.ray.force_raycast_update()
	await physics_frame
	if target.is_in_group("slot") and target.is_empty() and player.held_item != null:
		_check(player.aimed_slot == target, "Highlight " + str(target.get_path()))
	var hit = player.ray.get_collider()
	if not _check(player.is_on_floor() and hit == target and player.camera.global_position.distance_to(aim) <= 2.5,
		"Aimed at %s, hit %s" % [target.get_path(), hit]):
		return false
	_action(&"interact")
	return true

func _take(shelf: Node3D, item: Item) -> bool:
	# Stage one loose body at a time, off the cabinet sightline.
	item.global_position = shelf.to_global(Vector3(0.8, 1, 0.75))
	return await _interact(shelf, item) and _check(player.held_item == item, "Pick up " + str(item.name))

func _place(shelf: Node3D, slot: Node) -> bool:
	var item: Item = player.held_item
	if not await _interact(shelf, slot):
		return false
	for tick in 16:
		await physics_frame
	var base := item.mesh.global_transform * item.mesh.get_aabb().position
	_check(is_equal_approx(base.y, slot.global_position.y) and item.position.is_equal_approx(Vector3.UP * item.size.y / 2), "Deck alignment " + str(slot.get_path()))
	return _check(item != null and slot.occupant == item and item.get_parent() == slot and player.held_item == null,
		"Snap to " + str(slot.get_path()))

func _retrieve(shelf: Node3D, slot: Node) -> bool:
	var item: Item = slot.occupant
	# An occupied slot may intercept the ray before the bottle itself.
	return await _interact(shelf, slot) and _check(slot.is_empty() and player.held_item == item, "Retrieve " + str(slot.get_path()))

func _mistake() -> bool:
	var shelf := _cabinet(0)
	var middle: Node = shelf.slots[1]
	var wrong: Item = _stock(IDS[1]).front()
	if not await _take(shelf, wrong) or not await _place(shelf, middle):
		return false
	_progress(0, 0)
	var fire := _stock(IDS[0])
	for i in [0, 2]:
		if not await _take(shelf, fire[i]):
			return false
		if i == 0:
			if not await _interact(shelf, middle):
				return false
			_check(player.held_item == fire[i] and middle.occupant == wrong, "Occupied slot refuses replacement")
		if not await _place(shelf, shelf.slots[i]):
			return false
	_progress(2, 0)
	_check(not shelf.is_complete and middle.occupant == wrong, "Wrong middle blocks completion")
	if not await _retrieve(shelf, middle) or not await _place(_cabinet(1), _cabinet(1).slots[1]):
		return false
	_progress(3, 0)
	if not await _take(shelf, fire[1]) or not await _place(shelf, middle):
		return false
	_progress(4, 1)
	_check(current_scene.get_node("HUD/CompletionLabel").visible and shelf._pulse_tween.is_running(), "Notification and sign pulse")
	var tomes := _stock(&"tome_fire")
	if not _check(not tomes.is_empty(), "Need a tome for fit rejection"):
		return false
	var tome: Item = tomes.front()
	if not await _take(shelf, tome) or not await _interact(_cabinet(1), _cabinet(1).slots[0]):
		return false
	return _check(player.held_item == tome and _cabinet(1).slots[0].is_empty(), "Small slot refuses tome")

func _round() -> bool:
	for i in 3:
		var shelf := _cabinet(i)
		var bottles := _stock(IDS[i])
		if not _check(bottles.size() == 3, "Three bottles for " + SIGNS[i]):
			return false
		for j in [1, 0, 2]:
			if not await _take(shelf, bottles[j]) or not await _place(shelf, shelf.slots[j]):
				return false
			if not await _retrieve(shelf, shelf.slots[j]) or not await _place(shelf, shelf.slots[j]):
				return false
		_plaques(i, true)
	_progress(9, 3)
	var cabinet := _cabinet(2)
	var slots: Array = cabinet.slots
	var before := slots.map(func(slot): return slot.occupant)
	if not await _retrieve(cabinet, slots[1]):
		return false
	_progress(8, 2)
	_plaques(2, false)
	if not await _place(cabinet, slots[1]):
		return false
	_progress(9, 3)
	_plaques(2, true)
	_check(before == slots.map(func(slot): return slot.occupant), "Same neighbors and restored bottle")
	# Direct fill only outside apothecary. Consume each free object once.
	var unused := get_nodes_in_group("item").filter(func(item): return not item.get_parent().is_in_group("slot"))
	for shelf in get_nodes_in_group("shelf"):
		if shelf.get_parent() == current_scene.get_node("ApothecaryZone"):
			continue
		for slot in shelf.slots:
			var match_item: Item = null
			for item in unused:
				if (shelf.rule == VAULT) != (item.data.id == &"artifact_arcane"):
					continue
				if slot.accepts(item) and shelf.rule.accepts(item.data):
					match_item = item
					break
			if not _check(slot.is_empty() and match_item != null and unused.has(match_item), "Safe fill " + str(slot.get_path())):
				return false
			unused.erase(match_item)
			slot.place(match_item)
	_progress(33, 15)
	return _check(unused.is_empty(), "All stock used")

func _play() -> bool:
	for path in [MAIN, REVIEW, RESULTS]:
		var uid := ResourceLoader.get_resource_uid(path)
		_check(uid != -1 and ResourceUID.get_id_path(uid) == path, "UID lookup " + path)
	var end = load("res://scenes/end.tscn").instantiate()
	_check(ResourceUID.get_id_path(ResourceUID.text_to_id(end.game_scene)) == MAIN, "Production replay")
	var title: String = end.title_scene
	end.free()
	for path in [MAIN, REVIEW]:
		if not _check(change_scene_to_file(path) == OK, "Load " + path) or not await _wait_for(path, 0):
			return false
		if not _inspect(path == MAIN):
			return false
	if not await _mistake():
		return false
	var previous := current_scene.get_instance_id()
	_action(&"reload")
	if not await _wait_for(REVIEW, previous) or not _inspect(false) or not await _round():
		return false
	if not await _wait_for(RESULTS, 0):
		return false
	_check(current_scene.title_scene == title, "Same title destination")
	current_scene.get_node("%PlayAgainButton").pressed.emit()
	if not await _wait_for(REVIEW, 0) or not _inspect(false):
		return false
	# Exercise the alternate results button without repeating the full round.
	if change_scene_to_file(RESULTS) != OK or not await _wait_for(RESULTS, 0):
		return false
	current_scene.find_child("TitleButton").pressed.emit()
	return await _wait_for("res://scenes/title.tscn", 0)
