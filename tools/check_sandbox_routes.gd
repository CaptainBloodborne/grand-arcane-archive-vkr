extends SceneTree
## godot --headless --fixed-fps 60 --path . --script res://tools/check_sandbox_routes.gd
## Walk from spawn using player.gd and real input actions; never teleport.

var player: CharacterBody3D
var failures := 0
var peak_angle := 0.0
var camera_clearance := INF

func _initialize() -> void:
	_run.call_deferred()

func _stop() -> void:
	for action in [&"move_forward", &"move_back", &"move_left", &"move_right"]:
		Input.action_release(action)

func _check(ok: bool, message: String) -> void:
	print("ok   " if ok else "FAIL ", message, " at ", player.position)
	if not ok:
		failures += 1

func _walk(target: Vector2, floor_y: float, label: String, tolerance := 0.15) -> void:
	for tick in 300:
		var delta := target - Vector2(player.position.x, player.position.z)
		_stop()
		if delta.length() < 0.08:
			break
		if absf(delta.x) > 0.04:
			Input.action_press("move_right" if delta.x > 0 else "move_left")
		if absf(delta.y) > 0.04:
			Input.action_press("move_back" if delta.y > 0 else "move_forward")
		await physics_frame
		if player.is_on_floor():
			peak_angle = maxf(peak_angle, rad_to_deg(player.get_floor_angle()))
		var eye := (player.get_node("Camera3D") as Camera3D).global_position
		var query := PhysicsRayQueryParameters3D.create(eye, eye + Vector3.UP * 12, 1)
		var hit := player.get_world_3d().direct_space_state.intersect_ray(query)
		if not hit.is_empty():
			camera_clearance = minf(camera_clearance, eye.distance_to(hit.position))
	_stop()
	for tick in 4:
		await physics_frame
	var expected := Vector3(target.x, floor_y + 1.0, target.y)
	_check(player.is_on_floor() and player.position.distance_to(expected) < tolerance, label)

func _push_side(right_edge: float, label: String) -> void:
	var start := player.position
	Input.action_press("move_right")
	for tick in 35:
		await physics_frame
	_stop()
	var radius: float = player.get_node("CollisionShape3D").shape.radius
	_check(player.is_on_floor() and absf(player.position.x + radius - right_edge) < 0.08 and absf(player.position.y - start.y) < 0.1, label)

## Walk a near-wall hall lane as well as the stair centerlines. This catches
## regressions where new guard geometry pinches the bypass east of the stairs.
func _check_east_aisle() -> void:
	await _walk(Vector2(12.8, 8), 0, "enter east aisle")
	await _walk(Vector2(12.8, -6), 0, "walk past stairs on east aisle")
	await _walk(Vector2(12.8, 8), 0, "approach potion exhibit from south")
	await _walk(Vector2(10, 8), 0, "clear potion exhibit")

func _run() -> void:
	var scene: Node = load("res://staging/environment/receiving_hall/level_sandbox.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	player = scene.get_node("Player")
	for tick in 30:
		await physics_frame
	_check(player.is_on_floor(), "land at spawn")
	await _walk(Vector2(-11.5, 5.5), 0, "approach flame altar")
	await _walk(Vector2(-9.9, 5.5), 0, "clear altar")
	await _walk(Vector2(-9.9, -5), 0, "approach armor stand")
	await _walk(Vector2(-9.9, 6.5), 0, "return to receiving aisle")
	await _walk(Vector2(2.6, 6.5), 0, "approach receiving desk")
	await _walk(Vector2(2.6, -5), 0, "walk between receiving desk and stair court")
	await _walk(Vector2(2.6, 6.5), 0, "return through central aisle")
	await _check_east_aisle()
	await _walk(Vector2(9, 6.5), 0, "cross hall")
	await _walk(Vector2(9, -2.7), 0, "approach wooden stair")
	await _walk(Vector2(9, -5.5), 1.5625, "walk onto wooden ramp", 0.3)
	await _push_side(10.5, "wooden stair side guard stops player")
	await _walk(Vector2(9, -9.1), 3.125, "climb onto gallery")
	await _walk(Vector2(0, -9.1), 3.125, "cross gallery")
	Input.action_press("move_back")
	for tick in 55:
		await physics_frame
	_stop()
	_check(player.position.z < -7.5 and player.position.z > -8.9 and player.is_on_floor() and player.position.y > 4, "balcony guard stops player")
	await _walk(Vector2(2, -9.9), 3.125, "approach staff exhibit")
	await _walk(Vector2(-9, -9.9), 3.125, "approach tome shelf")
	await _walk(Vector2(-7, -9.9), 3.125, "clear bookcase before turning")
	await _walk(Vector2(-7, -11.9), 3.125, "walk full depth of extended gallery")
	await _walk(Vector2(9, -9.1), 3.125, "return to landing")
	print("Upper route peak slope: ", peak_angle)
	_check(peak_angle > 36 and peak_angle <= rad_to_deg(player.floor_max_angle), "wooden slope within controller limit")
	await _walk(Vector2(9, 6.5), 0, "descend to hall")
	await _walk(Vector2(5.9, 6.5), 0, "approach open reliquary")
	peak_angle = 0.0
	await _walk(Vector2(5.9, 2.3), -1.5, "walk onto stone ramp", 0.32)
	await _push_side(7.4, "stone shaft side stops player")
	await _walk(Vector2(5.9, -0.4), -3, "descend stone stair into chamber")
	await _walk(Vector2(5.9, -7.45), -3, "approach vault pedestal without unlocking")
	await _walk(Vector2(1.0, -7.45), -3, "cross extended chamber floor")
	await _walk(Vector2(5.9, -0.4), -3, "line up on lower landing")
	await _walk(Vector2(5.9, 6.5), 0, "return from chamber to hall")
	print("Lower route peak slope: ", peak_angle, "; minimum eye-to-overhead collision: ", camera_clearance)
	_check(peak_angle > 43 and peak_angle <= rad_to_deg(player.floor_max_angle), "stone slope within controller limit")
	_check(camera_clearance > 0.25 and camera_clearance < INF, "camera headroom along walked routes")
	print("SANDBOX ROUTES ", "PASS" if failures == 0 else "FAIL")
	quit(1 if failures else 0)
