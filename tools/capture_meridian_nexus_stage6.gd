extends SceneTree
## Run windowed: godot --path . --resolution 1920x1080 --script res://tools/capture_meridian_nexus_stage6.gd

const REVIEW := "res://staging/environment/nexus/meridian_nexus_stage6_review.tscn"
const SOURCE := "res://docs/reviews/environment/stage5_revision1/qa/render_revision1.json"
const OUT := "res://docs/reviews/environment/stage6/"
const MATCH_IDS := ["01", "02", "03", "04", "07", "12"]
const SAMPLE_FRAMES := 30

var camera: Camera3D
var records: Array[Dictionary] = []


func _initialize() -> void:
	_capture.call_deferred()


func _fail(message: String) -> void:
	push_error("STAGE 6 CAPTURE FAIL: " + message)
	quit(1)


func _xyz(v: Vector3) -> Array:
	return [v.x, v.y, v.z]


func _save(stem: String, label: String, reference := "") -> bool:
	for _i in 12:
		await RenderingServer.frame_post_draw
	var start := Time.get_ticks_usec()
	for _i in SAMPLE_FRAMES:
		await RenderingServer.frame_post_draw
	var frame_ms := (Time.get_ticks_usec() - start) / (1000.0 * SAMPLE_FRAMES)
	var calls := int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
	var primitives := int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
	var texture_bytes := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED)
	var image := root.get_texture().get_image()
	if image == null or image.is_empty() or image.get_size() != root.size or calls <= 0 or primitives <= 0:
		_fail("missing frame or render statistics: " + stem)
		return false
	var file := "renders/" + stem + ".png"
	var err := image.save_png(OUT + file)
	if err != OK:
		_fail(file + ": " + error_string(err))
		return false
	var pos := camera.global_position
	records.append({
		"file": file, "label": label, "reference": reference,
		"resolution": [image.get_width(), image.get_height()],
		"position_m": _xyz(pos), "horizontal_distance_m": Vector2(pos.x, pos.z).length(),
		"forward": _xyz(-camera.global_basis.z), "up": _xyz(camera.global_basis.y),
		"vertical_fov_deg": camera.fov, "near_m": camera.near, "far_m": camera.far,
		"avg_frame_ms": frame_ms, "draw_calls": calls, "primitives": primitives,
		"texture_memory_bytes": texture_bytes,
	})
	print(stem, " ", image.get_size(), " draws=", calls, " primitives=", primitives, " texture_bytes=", texture_bytes)
	return true


func _capture() -> void:
	if DisplayServer.get_name() == "headless":
		_fail("windowed renderer required")
		return
	for folder in ["renders", "qa"]:
		if DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT + folder)) != OK:
			_fail("cannot create " + folder)
			return
	var source: Variant = JSON.parse_string(FileAccess.get_file_as_string(SOURCE))
	if not source is Dictionary or not source.has("records"):
		_fail(SOURCE)
		return
	seed(5331)
	var scene := load(REVIEW) as PackedScene
	if not scene:
		_fail(REVIEW)
		return
	var review := scene.instantiate()
	root.add_child(review)
	current_scene = review
	review.set_clean_presentation(true)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var player := review.get_node("Hall/Player") as CharacterBody3D
	camera = player.get_node("Camera3D") as Camera3D
	player.set_physics_process(false)
	player.set_process(false)
	camera.make_current()
	camera.keep_aspect = Camera3D.KEEP_HEIGHT
	root.size = Vector2i(1920, 1080)
	for _i in 30:
		await physics_frame
	# South wall at +13 m. Use 9-12-15 diagonal instead of cutting away hall.
	var shots := [
		["01_eye_3m", "Eye  |  3 m", Vector3(0, 1.7, 3)],
		["02_eye_5m", "Eye  |  5 m", Vector3(0, 1.7, 5)],
		["03_eye_10m", "Eye  |  10 m", Vector3(0, 1.7, 10)],
		["04_eye_15m", "Eye  |  15 m diagonal", Vector3(9, 1.7, 12)],
		["05_front", "Front", Vector3(0, 2.7, 7)],
		["06_rear", "Rear", Vector3(0, 2.7, -7)],
		["07_west", "West lateral", Vector3(-7, 2.7, 0)],
		["08_east", "East lateral", Vector3(7, 2.7, 0)],
		["09_three_quarter", "Three-quarter", Vector3(-5, 2.7, 5)],
		["10_gallery", "Scholars' Gallery", Vector3(0, 4.825, -8.9)],
	]
	for shot in shots:
		camera.global_position = shot[2]
		camera.look_at(Vector3(0, 2.7, 0))
		if not await _save(shot[0], shot[1]):
			return

	# Blender XYZ Euler, Z-up to Godot Y-up. Both cameras look down local -Z.
	var convert := Basis(Vector3.RIGHT, -PI / 2.0)
	var control_pose: Transform3D
	var control_fov: float
	for record in source.records:
		if record.id not in MATCH_IDS:
			continue
		var p: Array = record.camera_location
		var r: Array = record.camera_rotation_euler
		root.size = Vector2i(record.resolution[0], record.resolution[1])
		var rotation := Basis(Vector3.BACK, r[2]) * Basis(Vector3.UP, r[1]) * Basis(Vector3.RIGHT, r[0])
		camera.global_transform = Transform3D(convert * rotation, convert * Vector3(p[0], p[1], p[2]))
		camera.fov = rad_to_deg(2.0 * atan(18.0 / record.lens_mm)) # 36 mm sensor, square frame.
		if record.id == "07":
			control_pose = camera.global_transform
			control_fov = camera.fov
		var stem := "matched_" + String(record.file).get_file().get_basename()
		if not await _save(stem, record.label, record.file):
			return
	if records.size() != shots.size() + MATCH_IDS.size():
		_fail("incomplete reference set")
		return

	# Revision 1 body centres, converted to Godot. Cross each shell against surrounding metalwork.
	var centers := {
		"fire": Vector3(-1.202458, 4.683022, 0.260365),
		"frost": Vector3(1.202458, 3.476977, -0.260365),
		"nature": Vector3(-0.651755, 3.051971, -0.629050),
		"arcane": Vector3(0.651755, 5.108029, 0.629050),
	}
	camera.fov = 30.0
	for element in centers:
		var center: Vector3 = centers[element]
		var radial := (center - Vector3(0, 4.08, 0)).normalized()
		camera.global_position = center + radial * 0.8 + radial.cross(Vector3.UP).normalized() * 1.45
		camera.look_at(center)
		if not await _save("glass_" + element, "Oblique glass  |  " + element.capitalize()):
			return
	# Material-only control: same geometry, camera and lights as matched view 07.
	# Run last so no control overrides can leak into review frames.
	var old_finishes := preload("res://staging/environment/nexus/meridian_nexus_stage3_materials.gd").MATERIALS
	for mesh: MeshInstance3D in review.get_node("MeridianNexusStage6/Model").find_children("*", "MeshInstance3D", true, false):
		for s in mesh.mesh.get_surface_count():
			var key := mesh.mesh.surface_get_material(s).resource_name
			if key in ["MN | Antique brass", "MN | Aged bronze", "MN | Bearing race"]:
				mesh.set_surface_override_material(s, old_finishes[key])
	camera.global_transform = control_pose
	camera.fov = control_fov
	for _i in 12:
		await RenderingServer.frame_post_draw
	if root.get_texture().get_image().save_png(OUT + "qa/stage3_metals.png") != OK:
		_fail("metal control")
		return
	var report := {
		"scene": REVIEW, "reference_manifest": SOURCE, "sensor_width_mm": 36,
		"renderer": RenderingServer.get_current_rendering_method(),
		"driver": RenderingServer.get_current_rendering_driver_name(),
		"adapter": RenderingServer.get_video_adapter_name(), "api": RenderingServer.get_video_adapter_api_version(),
		"vsync_mode": DisplayServer.window_get_vsync_mode(), "sample_frames": SAMPLE_FRAMES,
		"scope": "Whole review scene. Mean wall frame interval before readback; counters from final rendered frame. Texture memory is renderer-wide.",
		"records": records,
	}
	var manifest := FileAccess.open(OUT + "qa/capture.json", FileAccess.WRITE)
	if not manifest or not manifest.store_string(JSON.stringify(report, "\t") + "\n"):
		_fail("cannot write capture.json")
		return
	manifest.close()
	print("STAGE 6 CAPTURES PASS: ", records.size())
	quit()
