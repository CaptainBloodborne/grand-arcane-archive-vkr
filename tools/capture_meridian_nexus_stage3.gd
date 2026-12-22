extends SceneTree
## Run windowed, not headless:
##   godot --path . --resolution 1920x1080 --script res://tools/capture_meridian_nexus_stage3.gd
## Writes review-stage renders and prints measured frame statistics.

const REVIEW := "res://staging/environment/nexus/meridian_nexus_stage3_review.tscn"
const OUTPUT := "res://docs/reviews/environment/stage3/renders/"

var review: Node3D
var player: CharacterBody3D
var camera: Camera3D


func _initialize() -> void:
	capture.call_deferred()


func capture() -> void:
	seed(5331)
	review = load(REVIEW).instantiate()
	root.add_child(review)
	current_scene = review
	root.size = Vector2i(1920, 1080)
	Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)
	player = review.get_node("Hall/Player")
	camera = player.get_node("Camera3D")
	review.get_node("Hall/HUD").hide()
	review.get_node("ReviewHUD").hide()
	for _i in 20:
		await physics_frame

	var shots := [
		["01_stage3_5m", Vector3(0, 1.05, 5), Vector3(0, 2.70, 0)],
		["02_stage3_10m", Vector3(0, 1.05, 10), Vector3(0, 2.70, 0)],
		["04_stage3_oblique_5m", Vector3(-4.6, 1.05, 4.6), Vector3(0, 2.55, 0)],
		["05_stage3_globe_10m", Vector3(0, 1.05, 10), Vector3(0, 4.08, 0)],
	]
	for shot in shots:
		player.position = shot[1]
		player.velocity = Vector3.ZERO
		for _i in 12:
			await physics_frame
		var target: Vector3 = shot[2]
		player.look_at(Vector3(target.x, player.position.y, target.z))
		camera.look_at(target)
		if not await save_frame(shot[0], camera):
			quit(1)
			return

	# Review-only A/B: same 10 m view without the temporary armillary context.
	review.set_armillary_enabled(false)
	player.position = Vector3(0, 1.05, 10)
	player.velocity = Vector3.ZERO
	for _i in 12:
		await physics_frame
	player.look_at(Vector3(0, player.position.y, 0))
	camera.look_at(Vector3(0, 2.70, 0))
	if not await save_frame("06_stage3_10m_no_armillary", camera):
		quit(1)
		return
	review.set_armillary_enabled(true)

	# Review-only close-ups from the first-person eye height.
	for shot in [
		["08_stage3_pedestal_3m", Vector3(0, 1.05, 3.0), Vector3(0, 2.45, 0)],
		["09_stage3_foundation_3m", Vector3(0, 1.05, 3.4), Vector3(0, 0.55, 0)],
	]:
		player.position = shot[1]
		player.velocity = Vector3.ZERO
		for _i in 12:
			await physics_frame
		player.look_at(Vector3(shot[2].x, player.position.y, shot[2].z))
		camera.look_at(shot[2])
		if not await save_frame(shot[0], camera):
			quit(1)
			return

	# Placard evidence: same 10 m view with the review HUD visible.
	review.get_node("ReviewHUD").show()
	player.position = Vector3(0, 1.05, 10)
	player.velocity = Vector3.ZERO
	for _i in 12:
		await physics_frame
	player.look_at(Vector3(0, player.position.y, 0))
	camera.look_at(Vector3(0, 2.70, 0))
	if not await save_frame("10_stage3_hud_10m", camera):
		quit(1)
		return
	review.get_node("ReviewHUD").hide()

	# Clean asset view: no temporary armillary or display proxies.
	review.set_armillary_enabled(false)
	review.set_displays_enabled(false)
	player.position = Vector3(0, 1.05, 10)
	player.velocity = Vector3.ZERO
	for _i in 12:
		await physics_frame
	player.look_at(Vector3(0, player.position.y, 0))
	camera.look_at(Vector3(0, 2.70, 0))
	if not await save_frame("11_stage3_10m_clean", camera):
		quit(1)
		return
	review.set_armillary_enabled(true)
	review.set_displays_enabled(true)

	# The hall is 26 m deep, so a 15 m ground view is outside the south wall.
	# This capture-only camera hides that wall and extends the floor visually;
	# no review scene, production scene or collision is modified.
	var south_wall := review.get_node("Hall/GrandHall/SouthWall") as CSGBox3D
	var south_floor := review.get_node("Hall/GrandHall/SouthFloor") as CSGBox3D
	south_wall.hide()
	var floor_extension := CSGBox3D.new()
	floor_extension.size = Vector3(28, 0.2, 3.5)
	floor_extension.position = Vector3(0, -0.1, 14.75)
	floor_extension.material = south_floor.material
	floor_extension.use_collision = false
	review.add_child(floor_extension)
	var distance_camera := Camera3D.new()
	distance_camera.fov = camera.fov
	review.add_child(distance_camera)
	distance_camera.position = Vector3(0, 1.7, 15)
	distance_camera.look_at(Vector3(0, 2.70, 0))
	distance_camera.make_current()
	if not await save_frame("03_stage3_15m", distance_camera):
		quit(1)
		return
	floor_extension.queue_free()
	south_wall.show()
	camera.make_current()

	# Roof-off plan in the capture only; geometry and collision are unchanged.
	review.get_node("Hall/GrandHall/Ceiling").hide()
	root.size = Vector2i(1120, 1000)
	var plan := Camera3D.new()
	review.add_child(plan)
	plan.position = Vector3(0, 15, 0)
	plan.rotation_degrees.x = -90
	plan.set_orthogonal(27.2, 0.05, 25.0)
	plan.make_current()
	if not await save_frame("07_stage3_plan", plan):
		quit(1)
		return
	quit(0)


func save_frame(stem: String, shot_camera: Camera3D) -> bool:
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if image == null or image.is_empty():
		push_error("No rendered frame for " + stem)
		return false
	var path := OUTPUT + stem + ".png"
	var result := image.save_png(path)
	print("%s camera=%s target_forward=%s image=%s draw_calls=%d primitives=%d video_mem_mb=%.1f save=%s" % [
		stem,
		shot_camera.global_position,
		-shot_camera.global_transform.basis.z,
		image.get_size(),
		int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
		int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
		Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0,
		error_string(result),
	])
	return result == OK
