extends SceneTree
## Stage 4 Grand Hall integration captures.
##
## Run windowed, not headless:
##   godot --path . --resolution 1920x1080 --script res://tools/capture_meridian_nexus_stage4.gd
##
## Writes the Stage 4 review render set to docs/reviews/environment/stage4/renders/.
## Gameplay HUD, review placard and scattered stock are hidden. The plan views
## additionally use a roof cutaway (landing canopy and doorway header hidden in
## the capture only) so the basement circulation is readable; scene geometry and
## collision are not modified.

const REVIEW := "res://staging/environment/nexus/meridian_nexus_stage4_review.tscn"
const OUTPUT := "res://docs/reviews/environment/stage4/renders/"

var review: Node3D
var player: CharacterBody3D
var camera: Camera3D
var failures := 0


func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUTPUT))
	capture.call_deferred()


func _fail(message: String) -> void:
	failures += 1
	push_error(message)
	printerr("CAPTURE FAIL ", message)


func _save(stem: String, shot_camera: Camera3D) -> bool:
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if image == null or image.is_empty():
		_fail("no rendered frame for " + stem)
		return false
	var path := OUTPUT + stem + ".png"
	var result := image.save_png(path)
	print("%s image=%s camera=%s forward=%s draw_calls=%d primitives=%d save=%s" % [
		stem,
		image.get_size(),
		shot_camera.global_position,
		-shot_camera.global_transform.basis.z,
		int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
		int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
		error_string(result),
	])
	if result != OK:
		_fail("could not save " + path)
		return false
	return true


func _shot(stem: String, pos: Vector3, target: Vector3) -> bool:
	player.global_position = pos
	player.velocity = Vector3.ZERO
	for _i in 12:
		await physics_frame
	player.look_at(Vector3(target.x, player.global_position.y, target.z))
	camera.look_at(target)
	return await _save(stem, camera)


func _hide(path: String) -> void:
	var node := review.get_node_or_null(path) as Node3D
	if node == null:
		_fail("missing node " + path)
		return
	node.hide()


func capture() -> void:
	seed(5331)
	review = load(REVIEW).instantiate()
	if review == null:
		_fail("could not load " + REVIEW)
		quit(1)
		return
	root.add_child(review)
	current_scene = review
	root.size = Vector2i(1920, 1080)
	Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)
	player = review.get_node_or_null("Hall/Player") as CharacterBody3D
	if player == null:
		_fail("Hall/Player is missing")
		quit(1)
		return
	camera = player.get_node_or_null("Camera3D") as Camera3D
	if camera == null:
		_fail("player camera is missing")
		quit(1)
		return
	review.set_clean_presentation(true)
	for _i in 30:
		await physics_frame

	# Required review viewpoints: entrance, front, both laterals, gallery and the
	# relocated staircase approach, then the basement connection.
	var shots := [
		["01_entrance", Vector3(0, 1.05, 10), Vector3(0, 2.70, 0)],
		["02_front_5m", Vector3(0, 1.05, 5), Vector3(0, 2.70, 0)],
		["03_west_lateral", Vector3(-7, 1.05, 0), Vector3(0, 2.50, 0)],
		["04_east_lateral", Vector3(7, 1.05, 0), Vector3(0, 2.50, 0)],
		["05_gallery", Vector3(0, 4.125, -8.9), Vector3(0, 3.20, 0)],
		["06_stair_approach", Vector3(0, 1.05, -7.0), Vector3(0, 1.50, -10.0)],
		["07_stair_oblique", Vector3(2.8, 1.05, -8.6), Vector3(0, 1.20, -10.3)],
		["08_landing", Vector3(2.55, -2.0, -13.9), Vector3(0.5, -2.55, -11.7)],
		["09_crypt_doorway", Vector3(2.5, -2.0, -9.6), Vector3(2.3, -2.55, -13.2)],
	]
	for shot in shots:
		if not await _shot(shot[0], shot[1], shot[2]):
			quit(1)
			return

	# Hall plan: roof, gallery deck, rails and supports removed in the capture
	# only. The landing canopy and doorway header are cut away so the basement
	# landing reads as a floor plate rather than a roof.
	_hide("Hall/GrandHall/Ceiling")
	_hide("Hall/Balcony/Deck")
	_hide("Hall/Balcony/WestRail")
	_hide("Hall/Balcony/EastRail")
	_hide("Hall/Balcony/Supports")
	_hide("Stage4Architecture/StairLink/LandingCanopy")
	_hide("Stage4Architecture/CryptShell/BackWallHeader")
	# Gallery stations would float once the deck is cut away in plan.
	_hide("Hall/Stations/TomeShelf")
	_hide("Hall/Stations/StaffExhibit")
	root.size = Vector2i(1200, 1200)
	var plan := Camera3D.new()
	review.add_child(plan)
	plan.position = Vector3(0, 16, -0.7)
	plan.rotation_degrees.x = -90
	plan.set_orthogonal(29.4, 0.05, 26.4)
	plan.make_current()
	if not await _save("10_plan_hall", plan):
		quit(1)
		return

	# Basement plan: remove the hall above so the crypt, relocated shaft, landing
	# and new doorway are all visible in one plate.
	_hide("Hall/GrandHall")
	_hide("Hall/Balcony")
	_hide("Hall/HallLight")
	_hide("Monument")
	_hide("Context")
	_hide("Stage4Architecture/Floor")
	var stations := review.get_node_or_null("Hall/Stations") as Node3D
	if stations == null:
		_fail("Hall/Stations is missing")
	else:
		for child in stations.get_children():
			(child as Node3D).visible = String(child.name) == "Vault"
		var vault := stations.get_node_or_null("Vault") as Node3D
		if vault != null:
			(vault.get_node("Structure/RuneRing") as Node3D).hide()
			(vault.get_node("VaultGlow") as OmniLight3D).hide()
	plan.position = Vector3(5.7, 10, -6.85)
	plan.set_orthogonal(15.4, 0.05, 16.2)
	if not await _save("11_plan_basement", plan):
		quit(1)
		return

	# Stair/landing detail plan.
	var detail := Camera3D.new()
	review.add_child(detail)
	detail.position = Vector3(0.8, 8, -12.2)
	detail.rotation_degrees.x = -90
	detail.set_orthogonal(7.4, 0.05, 20.0)
	detail.make_current()
	if not await _save("12_plan_stair_detail", detail):
		quit(1)
		return

	print("STAGE 4 CAPTURES ", "PASS" if failures == 0 else "FAIL")
	quit(1 if failures else 0)
