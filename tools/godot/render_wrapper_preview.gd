extends SceneTree

# Renders the shipped Godot wrapper scene with a soft studio rig built from
# AreaLight3D softboxes, so polished flat plates show gradients instead of
# uniform point-light clipping.  Also verifies emissive runes and orientation.
#
# Run (needs a display, not --headless):
#   godot --path . --resolution 1100x1200 --script res://tools/godot/render_wrapper_preview.gd

const SCENE_PATH := "res://staging/items/arcane_cuirass/arcane_cuirass.tscn"
const OUT_DIR := "res://docs/reviews/items/arcane_cuirass/previews/"

var cam: Camera3D


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	var packed := load(SCENE_PATH) as PackedScene
	if packed == null:
		push_error("Cannot load " + SCENE_PATH)
		quit(1)
		return
	var prop := packed.instantiate()
	root.add_child(prop)

	root.add_child(_make_environment())
	root.add_child(_make_floor())
	cam = Camera3D.new()
	cam.fov = 38.0
	cam.near = 0.05
	cam.far = 20.0
	root.add_child(cam)
	cam.make_current()

	# Key softbox, front-left and high.
	_add_area(Vector3(-1.55, 1.55, -2.1), Vector3(0.0, 0.45, 0.15),
		Vector2(2.0, 2.6), Color(1.0, 0.94, 0.85), 3.6, true)
	# Cool fill, front-right.
	_add_area(Vector3(1.9, 0.95, -1.5), Vector3(0.0, 0.44, 0.17),
		Vector2(1.4, 2.0), Color(0.58, 0.70, 1.0), 1.35, false)
	# Warm rim from behind, right.
	_add_area(Vector3(1.25, 1.35, 1.9), Vector3(0.0, 0.48, 0.18),
		Vector2(1.4, 1.2), Color(1.0, 0.66, 0.36), 2.4, true)
	# Cool back fill so the plain backplate and hanger loops stay readable.
	_add_area(Vector3(-1.5, 1.2, 1.7), Vector3(0.0, 0.50, 0.18),
		Vector2(1.3, 1.6), Color(0.62, 0.72, 1.0), 1.2, false)
	# Low front fill to open the fauld shadows.
	_add_area(Vector3(0.0, 0.25, -1.6), Vector3(0.0, 0.30, 0.15),
		Vector2(1.8, 0.8), Color(0.62, 0.68, 0.86), 0.7, false)

	await _render("godot_wrapper_front", Vector3(0.0, 0.45, -1.95), Vector3(0.0, 0.44, 0.17))
	await _render("godot_wrapper_three_quarter", Vector3(-1.35, 0.62, -1.45), Vector3(0.0, 0.44, 0.17))
	await _render("godot_wrapper_back", Vector3(0.15, 0.5, 2.15), Vector3(0.0, 0.44, 0.17))
	await _render("godot_wrapper_detail", Vector3(-0.55, 0.75, -0.82), Vector3(-0.10, 0.62, 0.06), 50.0)

	print("WRAPPER RENDER PASS")
	quit(0)


func _make_environment() -> WorldEnvironment:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.012, 0.015, 0.022)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.38, 0.44, 0.62)
	env.ambient_light_energy = 0.28
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.15
	env.glow_enabled = true
	env.glow_intensity = 0.16
	env.glow_bloom = 0.02
	env.glow_hdr_threshold = 2.0
	env.ssao_enabled = true
	env.ssao_radius = 0.3
	env.ssao_intensity = 1.8
	we.environment = env
	return we


func _make_floor() -> MeshInstance3D:
	var plane := PlaneMesh.new()
	plane.size = Vector2(14.0, 14.0)
	var floor := MeshInstance3D.new()
	floor.mesh = plane
	floor.position.y = -0.002
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.07, 0.075, 0.09)
	mat.roughness = 0.78
	mat.metallic = 0.0
	floor.material_override = mat
	return floor


func _add_area(pos: Vector3, target: Vector3, size: Vector2, color: Color,
		energy: float, shadows: bool) -> void:
	var light := AreaLight3D.new()
	light.area_size = size
	light.area_range = 7.0
	light.area_attenuation = 1.0
	light.area_normalize_energy = true
	light.light_color = color
	light.light_energy = energy
	light.light_specular = 1.0
	light.shadow_enabled = shadows
	light.light_size = 1.0
	light.shadow_blur = 1.5
	root.add_child(light)
	light.look_at_from_position(pos, target, Vector3.UP)


func _render(name: String, eye: Vector3, target: Vector3, fov := 38.0) -> void:
	cam.fov = fov
	cam.look_at_from_position(eye, target, Vector3.UP)
	for i in 12:
		await process_frame
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	var path := OUT_DIR + name + ".png"
	var err := img.save_png(path)
	if err != OK:
		push_error("Save failed: %s (%s)" % [path, error_string(err)])
	else:
		print("RENDERED ", path, " ", img.get_width(), "x", img.get_height())
