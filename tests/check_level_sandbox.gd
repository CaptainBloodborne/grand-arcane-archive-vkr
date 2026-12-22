extends SceneTree
## godot --headless --fixed-fps 60 --path . --script res://tests/check_level_sandbox.gd
## Routes are walked separately by tools/check_sandbox_routes.gd. This test
## moves the player to interaction stances, never moves items or calls Slot.place().

const SANDBOX := "res://staging/environment/receiving_hall/level_sandbox.tscn"
var player: CharacterBody3D
var checks := 0
var failures := 0

func _initialize() -> void:
	_run.call_deferred()

func _check(ok: bool, message: String) -> bool:
	checks += 1
	if not ok:
		failures += 1
		print("FAIL ", message)
	return ok

func _ticks(count: int) -> void:
	for i in count:
		await physics_frame

func _interact(stance: Vector3, target: Vector3) -> void:
	player.global_position = stance
	player.velocity = Vector3.ZERO
	await _ticks(3)
	var camera: Camera3D = player.get_node("Camera3D")
	camera.look_at(target)
	player.get_node("Camera3D/InteractRay").force_raycast_update()
	var event := InputEventAction.new()
	event.action = &"interact"
	event.pressed = true
	root.push_input(event)

func _run() -> void:
	var success = await _play()
	var passed: bool = success == true and failures == 0
	print("SANDBOX GAMEPLAY ", "PASS" if passed else "FAIL", " (", checks, " checks, ", failures, " failed)")
	quit(0 if passed else 1)

func _play() -> bool:
	change_scene_to_file(SANDBOX)
	await scene_changed
	var level := current_scene
	player = level.get_node("Player")
	await _ticks(100) # Settle all eight authored rigid bodies on the desk.
	var stock := get_nodes_in_group("item")
	var shelves := get_nodes_in_group("shelf")
	if not _check(stock.size() == 8 and shelves.size() == 6 and get_nodes_in_group("slot").size() == 8, "sandbox inventory and capacity"):
		return false
	var floors := [0, 0, 0] # basement, ground, gallery
	for shelf in shelves:
		floors[1 + int(signf(shelf.global_position.y))] += 1
	_check(floors == [1, 3, 2], "container distribution")
	var items_hud: Label = level.get_node("HUD/Progress/ItemsLabel")
	var shelves_hud: Label = level.get_node("HUD/Progress/ContainersLabel")
	_check(items_hud.text == "Items sorted: 0 / 8" and shelves_hud.text == "Containers completed: 0 / 6", "initial progress")
	var sorted := 0
	var completed := 0
	var tested_pickup := false
	for item: Item in stock:
		var p := item.global_position
		if not _check(absf(p.x) < 1.31 and absf(p.z) < 0.98 and p.y > 0.96 and p.y < 1.3 and not item.freeze and item.linear_velocity.length() < 0.05, "%s stable on tabletop" % item.name):
			return false
		var matching := shelves.filter(func(s): return s.rule.accepts(item.data) and s.slots[0].accepts(item))
		if not _check(matching.size() == 1, "%s has one fitting destination" % item.name):
			return false
		var shelf = matching[0]
		var free_slots: Array = shelf.slots.filter(func(s): return s.is_empty())
		if not _check(not free_slots.is_empty(), "%s has capacity" % shelf.name):
			return false
		var slot = free_slots[0]
		await _interact(Vector3(p.x, 1.01, signf(p.z) * 1.65), p)
		if not _check(player.held_item == item, "%s picked up from table" % item.name):
			return false
		var stance: Vector3 = shelf.global_position + Vector3(0, 1.01, 1.55)
		var aim: Vector3 = slot.get_node("CollisionShape3D").global_position
		await _interact(stance, aim)
		if not _check(slot.occupant == item and item.get_parent() == slot and item.freeze and player.held_item == null, "%s placed by player ray" % item.name):
			return false
		sorted += 1
		if shelf.is_complete:
			completed += 1
			_check(level.get_node("HUD/CompletionLabel").visible, "completion notification")
		if not tested_pickup and shelf.is_complete and sorted < stock.size():
			tested_pickup = true
			await _ticks(20)
			await _interact(stance, item.global_position)
			_check(player.held_item == item and not shelf.is_complete and shelves_hud.text == "Containers completed: 0 / 6", "pickup reverses completion")
			await _interact(stance, aim)
		_check(items_hud.text == "Items sorted: %d / 8" % sorted and shelves_hud.text == "Containers completed: %d / 6" % completed, "live HUD after %s" % item.name)
	_check(paused and level.get_node("HUD/WinLabel").visible, "full sorting triggers win")
	await _ticks(120)
	if not _check(current_scene != null and current_scene.scene_file_path == "res://staging/environment/receiving_hall/level_sandbox_end.tscn" and not paused, "results scene loaded"):
		return false
	current_scene.get_node("%PlayAgainButton").pressed.emit()
	await scene_changed
	_check(current_scene.scene_file_path == SANDBOX and current_scene.get_node("HUD/Progress/ItemsLabel").text == "Items sorted: 0 / 8", "play again resets sandbox")
	return true
