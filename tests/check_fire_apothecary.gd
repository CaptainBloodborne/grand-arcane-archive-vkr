extends SceneTree

const TRIAL := "res://staging/gameplay/fire/fire_apothecary.tscn"
const IDS := [&"potion_fire", &"potion_ember", &"potion_live_lava"]
const NAMES := ["Dragonfire Elixir", "Ember Potion", "Live Lava"]
var checks := 0
var failed := 0
var level
var player
var stock: Array
var transitions: Array[bool] = []

func _initialize() -> void:
	_run.call_deferred()

func check(ok: bool, message: String) -> bool:
	checks += 1
	if not ok:
		failed += 1
		push_error(message)
	return ok

func _run() -> void:
	create_timer(60).timeout.connect(func():
		push_error("Fire trial timeout")
		quit(1))
	var done = await play()
	var passed: bool = done == true and failed == 0
	print("FIRE APOTHECARY ", "PASS" if passed else "FAIL", " (", checks, " checks, ", failed, " failed)")
	quit(0 if passed else 1)

func ticks(n: int) -> void:
	for i in n:
		await physics_frame

func press(action: StringName) -> void:
	for down in [true, false]:
		var event := InputEventAction.new()
		event.action = action
		event.pressed = down
		root.push_input(event)

func progress(n: int) -> void:
	var hud := current_scene.get_node("HUD/Progress")
	check(hud.get_node("ItemsLabel").text == "Items sorted: %d / 15" % n, "Item count %d" % n)
	check(hud.get_node("ContainersLabel").text == "Containers completed: %d / 1" % int(n == 15), "Cabinet count at %d" % n)
	check(not paused and level.complete == (n == 15), "Active at %d" % n)

func ink(index: int, state: int) -> void:
	var row = level.rows[index]
	check(row.state == state and row.plaque.modulate == [Color("391b10"), Color("c10d13"), Color("00602b")][state] and row.plaque.text == NAMES[index], "Row %d ink %d" % [index, state])

func start(previous := 0) -> bool:
	for frame in 120:
		await process_frame
		if current_scene and current_scene.get_instance_id() != previous:
			break
	if not check(current_scene != null and current_scene.scene_file_path == TRIAL and current_scene.get_instance_id() != previous, "Load/reload trial"):
		return false
	level = current_scene
	player = level.get_node("Player")
	stock = get_nodes_in_group("item")
	for item in stock:
		item.land_sound.stream = null
	await ticks(32)
	if not check(stock.size() == 15 and get_node_count_in_group("slot") == 15 and level.rows.size() == 3, "15 stock, 15 targets, 3 rows"):
		return false
	progress(0)
	check(player.held_item == null and level.get_node("HUD/Crosshair/ColorRect").is_visible_in_tree(), "Crosshair and empty hand")
	var seen := []
	for i in 3:
		var row = level.rows[i]
		ink(i, 0)
		check(row.plaque.name == ["TopLegend", "Sign", "BottomLegend"][i] and row.rule.expected.id == IDS[i], "Row binding %d" % i)
		check(stock.filter(func(item): return item.data.id == IDS[i] and item.data.rarity == i+1).size() == 5, "Stock " + NAMES[i])
		if not check(row.slots.size() == 5, "Row capacity"):
			return false
		for j in 5:
			var slot = row.slots[j]
			check(slot.is_empty() and slot.is_in_group("slot") and slot.size_class == ItemData.SizeClass.SMALL and not seen.has(slot) and slot.position.is_equal_approx(Vector3((j-2)*0.21,1.28-0.32*i,0.08)), "Deck %d:%d" % [i,j])
			seen.append(slot)
	return true

func identities() -> void:
	for i in 3:
		var rule = level.rows[i].rule
		for j in 3:
			check(rule.accepts(level.rows[j].rule.expected) == (i == j), "Recipe %d:%d" % [i,j])
		var copy: ItemData = rule.expected.duplicate()
		copy.id = &"other"
		check(not rule.accepts(copy), "Same metadata, different ID")
		copy.id = IDS[i]
		copy.display_name = "Renamed"
		check(rule.accepts(copy), "Same ID on separate resource")
		copy.element = ItemData.Element.NATURE
		check(not rule.accepts(copy), "Non-Fire")
		copy.element = ItemData.Element.FIRE
		copy.category = ItemData.Category.TOME
		check(not rule.accepts(copy), "Wrong category")
		copy.category = ItemData.Category.POTION
		copy.id = &""
		check(not rule.accepts(copy) and not rule.accepts(null), "Empty or null")
		var invalid = rule.duplicate()
		invalid.expected = copy
		check(not invalid.accepts(copy), "Empty expected ID")
		invalid.expected = null
		check(not invalid.accepts(rule.expected), "Missing definition")

func use(target: Node3D, loose := false) -> bool:
	# Move only the player. Collect real rigid bodies from the original mixed bench.
	player.global_position = Vector3(11.94, 1, 4.48) if loose else level.cabinet.to_global(Vector3(0,1,1.85))
	player.velocity = Vector3.ZERO
	await ticks(3)
	var aim: Vector3 = target.get_node("CollisionShape3D").global_position
	player.camera.look_at(aim)
	await ticks(2)
	player.ray.force_raycast_update()
	var hit = player.ray.get_collider()
	var occupied: bool = not loose and not target.is_empty()
	if not check(player.is_on_floor() and player.camera.global_position.distance_to(aim) <= 2.5 and (hit == target or (occupied and hit == target.occupant)), "Ray at %s hit %s" % [target.get_path(),hit]):
		return false
	if loose:
		check(player.aimed_item == target and target.mesh.material_overlay != null, "Bottle highlight " + str(target.name))
	elif not occupied:
		check(player.aimed_slot == target and target.mesh.material_overlay != null, "Slot highlight " + str(target.name))
	if Time.get_ticks_msec() >= player._warn_until + 50:
		check(level.get_node("HUD/HintLabel").text.is_empty(), "No descriptions")
	press(&"interact")
	return true

func take(i: int) -> bool:
	for item in stock:
		if item.data.id == IDS[i] and item.get_parent() == level:
			return await use(item, true) and check(player.held_item == item, "Take " + NAMES[i])
	return check(false, "No loose " + NAMES[i])

func retrieve(slot: Node) -> bool:
	var item: Item = slot.occupant
	return await use(slot) and check(item != null and slot.is_empty() and player.held_item == item, "Retrieve " + str(slot.get_path()))

func place(slot: Node, settle := true) -> bool:
	var item: Item = player.held_item
	if not await use(slot) or not check(item != null and player.held_item == null and slot.occupant == item, "Place " + str(slot.get_path())):
		return false
	if settle:
		await ticks(15)
		var bounds := AABB()
		for part: MeshInstance3D in item.find_children("*", "MeshInstance3D", true, false):
			if part.is_visible_in_tree():
				var local: AABB = (slot.global_transform.affine_inverse() * part.global_transform) * part.get_aabb()
				bounds = bounds.merge(local) if bounds.has_volume() else local
		if slot.name == "Top1" or slot.name == "Middle1" or slot.name == "Bottom1":
			print(item.data.id, " visible bounds in deck space ", bounds)
		check(bounds.has_volume() and absf(bounds.position.y) < 0.0001 and bounds.end.y < 0.295 and bounds.size.x < 0.21 and item.collision.global_position.is_equal_approx(slot.global_position + Vector3.UP * item.size.y / 2), "Visible base and collider " + str(slot.get_path()))
	return true

func mistakes() -> bool:
	var top: Array = level.rows[0].slots
	var first_error: Tween
	for col in [4,0]:
		if not await take(2) or not await place(top[col], false): return false
		ink(0,1)
		progress(0 if col == 4 else 1)
		if col == 4:
			first_error = level.rows[0].pulse
			check(first_error.is_running(), "Error pulse on entry")
			if not await take(1): return false
			var held: Item = player.held_item
			var original: Item = top[4].occupant
			if not await use(top[4]): return false
			check(player.held_item == held and top[4].occupant == original and player._hint == "That spot is taken", "Occupied refusal")
			player._warn_until = Time.get_ticks_msec() - 1
			await ticks(2)
			check(level.get_node("HUD/HintLabel").text.is_empty(), "Warning expired without description")
			var oversized: ItemData = held.data.duplicate()
			oversized.size_class = ItemData.SizeClass.LARGE
			var normal := held.data
			held.data = oversized
			if not await use(top[1]): return false
			check(player.held_item == held and top[1].is_empty() and player._hint == "Too big for this shelf", "Fit refusal")
			held.data = normal
			if not await place(level.rows[1].slots[0]): return false
			check(level.rows[0].pulse == first_error, "Unrelated plaque not restarted")
	check(first_error == level.rows[0].pulse, "No second error pulse")
	var error_pulse: Tween = level.rows[0].pulse
	check(level.rows[0].wrong == 2, "Two mistakes")
	if not await retrieve(top[0]): return false
	ink(0,1)
	check(level.rows[0].pulse == error_pulse and level.rows[0].wrong == 1, "Persistent red, no second pulse")
	if not await place(level.rows[2].slots[0]): return false
	for j in range(1,5):
		if not await take(1) or not await place(level.rows[1].slots[j]): return false
	ink(1,2)
	ink(0,1)
	for j in 4:
		if not await take(0) or not await place(top[j]): return false
	progress(10)
	check(level.rows[0].correct == 4 and level.rows[0].wrong == 1, "Four correct plus one wrong")
	ink(0,1)
	if not await retrieve(top[4]) or not await place(level.rows[2].slots[1]): return false
	ink(0,0)
	if not await take(0) or not await place(top[4], false): return false
	ink(0,2)
	var pulse: Tween = level.rows[0].pulse
	if not await retrieve(top[4]): return false
	check(not pulse.is_valid() and level.rows[0].plaque.scale == Vector3.ONE and not player.held_item.snap.is_valid(), "Rapid interruption cancels pulse and snap")
	if not await place(top[4], false): return false
	progress(12)
	return true

func play() -> bool:
	var uid := ResourceLoader.get_resource_uid(TRIAL)
	check(uid != -1 and ResourceUID.get_id_path(uid) == TRIAL and ResourceUID.get_id_path(ResourceUID.text_to_id("uid://b8ou7xlx8da2t")) == "res://scenes/main.tscn", "Unique trial and main UIDs")
	if change_scene_to_file(TRIAL) != OK or not await start(): return false
	identities()
	if not await mistakes(): return false
	var previous := current_scene.get_instance_id()
	press(&"reload")
	if not await start(previous): return false
	level.completion_changed.connect(func(value): transitions.append(value))
	for i in 3:
		for j in [0,4,1,3,2]:
			var slot = level.rows[i].slots[j]
			if not await take(i) or not await place(slot) or not await retrieve(slot) or not await place(slot): return false
		ink(i,2)
	progress(15)
	check(transitions == [true,false,true] and level.get_node("HUD/CompletionLabel").visible, "Cabinet transitions and cue")
	var cue: Tween = level.cue
	var middle = level.rows[1].slots[2]
	middle.contents_changed.emit()
	check(level.cue == cue and transitions.size() == 3, "No repeated completion")
	await ticks(120)
	check(not level.get_node("HUD/CompletionLabel").visible and current_scene == level, "Inspection after completion")
	if not await retrieve(middle): return false
	progress(14)
	ink(0,2)
	ink(1,0)
	ink(2,2)
	if not await place(middle): return false
	progress(15)
	return check(transitions == [true,false,true,false,true], "Reversible completion")
