extends SceneTree
## Run windowed, not headless. Only the last shot uses a non-player camera.

const REVIEW := "res://staging/environment/nexus/meridian_nexus_review.tscn"
const OUTPUT := "res://docs/reviews/meridian_nexus/"

func _initialize() -> void:
	capture.call_deferred()


func capture() -> void:
	seed(5331) # Reproducible placement from sandbox scatter script.
	var review: Node3D = load(REVIEW).instantiate()
	root.add_child(review)
	current_scene = review
	var player: CharacterBody3D = review.get_node("Hall/Player")
	var camera: Camera3D = player.get_node("Camera3D")
	# Keep the photographs free of HUD text, but retain the normal camera lens.
	review.get_node("Hall/HUD").hide()
	for i in 20:
		await physics_frame
	for shot in [
		["01_entrance", Vector3(0, 1.05, 10), Vector3(0, 1.7, 0)],
		["02_close", Vector3(-0.8, 1.05, 4.9), Vector3(0, 2.75, 0)],
		["03_oblique", Vector3(-5.8, 1.05, 5.3), Vector3(0, 2.45, 0)],
		["04_gallery", Vector3(3.8, 4.18, -8.4), Vector3(0, 2.45, 0)],
	]:
		player.position = shot[1]
		player.velocity = Vector3.ZERO
		for i in 12:
			await physics_frame
		var target: Vector3 = shot[2]
		player.look_at(Vector3(target.x, player.position.y, target.z))
		camera.look_at(target)
		if not await save_frame(shot[0], camera):
			quit(1)
			return
	# Roof-off plan in capture only. Photograph from above the column caps.
	review.get_node("Hall/GrandHall/Ceiling").hide()
	root.size = Vector2i(1120, 1000)
	var plan := Camera3D.new()
	review.add_child(plan)
	plan.position = Vector3(0, 15, 0)
	plan.rotation_degrees.x = -90
	plan.set_orthogonal(27.2, 0.05, 25.0)
	plan.make_current()
	if not await save_frame("05_plan", plan):
		quit(1)
		return
	review.set_displays_enabled(false)
	quit(0 if await save_frame("06_plan_without_displays", plan) else 1)


func save_frame(stem: String, camera: Camera3D) -> bool:
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if image == null or image.is_empty():
		push_error("No rendered frame for " + stem)
		return false
	var result := image.save_png(OUTPUT + stem + ".png")
	print("%s eye=%s image=%s save=%s" % [stem, camera.global_position, image.get_size(), error_string(result)])
	return result == OK
