extends SceneTree

var failures := 0
var player: CharacterBody3D

func _initialize() -> void:
	_run.call_deferred()

func _walk(action: String, frames: int) -> void:
	Input.action_press(action)
	for i in frames:
		await physics_frame
	Input.action_release(action)
	for i in 12:
		await physics_frame

func _check(label: String, condition: bool) -> void:
	print("STAIR_CHECK: ", label, " position=", player.position, " pass=", condition)
	if not condition:
		failures += 1

func _run() -> void:
	var scene = load("res://scenes/main.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	player = scene.get_node("Player")
	for i in 30:
		await physics_frame
	player.position = Vector3(9, 1.05, -2.5)
	player.rotation = Vector3.ZERO
	player.velocity = Vector3.ZERO
	await _walk("move_forward", 118)
	_check("upstairs ascent", player.position.y > 4.0 and player.position.z < -8.5)
	await _walk("move_left", 32)
	_check("onto archive walkway", player.position.x < 7 and player.position.y > 4.0)
	await _walk("move_right", 32)
	await _walk("move_back", 125)
	_check("upstairs descent", player.position.y < 1.15 and player.position.z > -3.5)
	player.position = Vector3(-2.8, 1.05, -6.5)
	player.velocity = Vector3.ZERO
	await _walk("move_right", 42)
	_check("basement approach", absf(player.position.x) < 0.1)
	await _walk("move_forward", 126)
	_check("basement descent", player.position.y < -1.9 and player.position.z < -12.85)
	await _walk("move_back", 135)
	_check("basement ascent", player.position.y > 0.95 and player.position.z > -9.65)
	print("STAIR_CHECK: failures=", failures)
	quit(1 if failures else 0)
