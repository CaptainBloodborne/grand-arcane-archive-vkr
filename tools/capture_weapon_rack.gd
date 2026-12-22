@tool
extends SceneTree
## Reproducible Editor + Runtime capture suite for Weapon Rack Art Stage 2.
## Editor capture:
##   godot --editor --path . --script tools/capture_weapon_rack.gd
## Runtime captures (requires display / Xvfb):
##   godot --path . --windowed --resolution 1920x1080 --script tools/capture_weapon_rack.gd

const HALL_REVIEW := "res://staging/containers/weapon_rack/weapon_rack_hall_review.tscn"
const ART_DEMO := "res://staging/containers/weapon_rack/weapon_rack_art_demo.tscn"
const OUT := "res://docs/reviews/containers/weapon_rack/"

var cam: Camera3D
var room: Node3D
var failed := false


func _initialize() -> void:
	run.call_deferred()


func shot(id: String, anchor: Node3D, eye_local: Vector3, target_local: Vector3, vfov: float) -> void:
	cam.fov = vfov
	cam.global_position = anchor.to_global(eye_local)
	cam.look_at(anchor.to_global(target_local))
	for _f in 12:
		await RenderingServer.frame_post_draw
	var image := cam.get_viewport().get_texture().get_image()
	var path := OUT + id + ".png"
	if image.get_size() != Vector2i(1920, 1080) or image.save_png(path) != OK:
		failed = true
		push_error("Failed saving " + path + " size=" + str(image.get_size()))
	print("SHOT ", id, " ", image.get_size())


func frames(n: int) -> void:
	for _i in n:
		await physics_frame


func run() -> void:
	var is_editor := Engine.is_editor_hint()
	cam = Camera3D.new()
	cam.near = 0.05
	cam.far = 120.0

	if is_editor:
		OS.low_processor_usage_mode = false
		for _f in 120:
			await process_frame
		EditorInterface.open_scene_from_path(HALL_REVIEW)
		for _f in 600:
			await process_frame
			room = EditorInterface.get_edited_scene_root() as Node3D
			if room and room.scene_file_path == HALL_REVIEW:
				break
		if not room or room.scene_file_path != HALL_REVIEW:
			push_error("Editor failed to open " + HALL_REVIEW)
			quit(1)
			return
		var view := SubViewport.new()
		view.size = Vector2i(1920, 1080)
		view.world_3d = room.get_world_3d()
		view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(view)
		view.add_child(cam)
		cam.make_current()
		var r2 := room.get_node("ArmoryZone/ShelfWeapon2") as Node3D
		await shot("01_editor_hall", r2, Vector3(0.25, 1.72, 3.82), Vector3(0.0, 1.02, 0.0), 68.0)
		view.free()
		quit(int(failed))
		return

	# --- RUNTIME PART A: Playable Hall Copy (weapon_rack_hall_review.tscn) ---
	change_scene_to_file(HALL_REVIEW)
	await scene_changed
	room = current_scene as Node3D
	await frames(8)
	var hud := room.get_node("HUD") as CanvasLayer
	hud.hide()
	room.add_child(cam)
	cam.make_current()

	var r1 := room.get_node("ArmoryZone/ShelfWeapon1") as Node3D
	var r2 := room.get_node("ArmoryZone/ShelfWeapon2") as Node3D
	var r3 := room.get_node("ArmoryZone/ShelfWeapon3") as Node3D

	await shot("02_runtime_three_racks_playable", r2, Vector3(0.25, 1.72, 3.82), Vector3(0.0, 1.02, 0.0), 68.0)
	await shot("04_empty_front_playable", r1, Vector3(0.0, 1.04, 3.15), Vector3(0.0, 1.02, 0.0), 42.0)
	# Player views: exact 1.5 m & 3.0 m from front envelope (Z = +0.225), eye Y = 1.70 m, 75 deg vFOV
	await shot("09_player_1p5m_playable", r1, Vector3(0.0, 1.70, 0.225 + 1.50), Vector3(0.0, 1.08, 0.10), 75.0)
	await shot("10_player_3p0m_playable", r1, Vector3(0.0, 1.70, 0.225 + 3.00), Vector3(0.0, 1.08, 0.10), 75.0)

	# Stock live items into real playable slots (Rack 1: weapon_fire_0..2, Rack 2: weapon_frost_0..2)
	for ti in 3:
		var wf := room.get_node("Items/weapon_fire_%d" % ti) as Item
		r1.slots[ti].place(wf)
		var wfr := room.get_node("Items/weapon_frost_%d" % ti) as Item
		r2.slots[ti].place(wfr)
	await frames(24)
	hud.show()
	await shot("05_stocked_playable_live", r1, Vector3(1.55, 1.38, 2.75), Vector3(0.35, 1.00, 0.08), 52.0)
	hud.hide()
	await shot("08_contact_detail_live_stock", r1, Vector3(-0.56, 0.96, 0.78), Vector3(-0.14, 0.87, 0.11), 42.0)

	# --- RUNTIME PART B: Art Demonstration (weapon_rack_art_demo.tscn) ---
	change_scene_to_file(ART_DEMO)
	await scene_changed
	room = current_scene as Node3D
	await frames(8)
	room.get_node("HUD").hide()
	cam = Camera3D.new()
	cam.near = 0.05
	cam.far = 120.0
	room.add_child(cam)
	cam.make_current()

	var dr1 := room.get_node("ArmoryZone/ShelfWeapon1") as Node3D
	var dr2 := room.get_node("ArmoryZone/ShelfWeapon2") as Node3D

	await shot("03_runtime_three_racks_art_demo", dr2, Vector3(0.25, 1.72, 3.82), Vector3(0.0, 1.02, 0.0), 68.0)
	# Exact matched Blender Cam_ThreeQuarter: Blender (2.65, -4.35, 1.32) -> Godot (2.65, 1.32, 4.35), target (0, 1.00, 0.05), vfov=23.83 deg
	await shot("06_stocked_art_demo_3q", dr1, Vector3(2.65, 1.32, 4.35), Vector3(0.0, 1.00, 0.05), 23.83)
	# Side/oblique cradle contact detail on Art Demo EmberBlade_T2
	await shot("07_contact_detail_ember_blade", dr1, Vector3(-0.54, 0.95, 0.72), Vector3(-0.16, 0.88, 0.11), 38.0)
	# 1.5 m player view on Art Demo Rack 1
	await shot("11_player_1p5m_art_demo", dr1, Vector3(0.0, 1.70, 0.225 + 1.50), Vector3(0.0, 1.08, 0.10), 75.0)

	# All 4 plaque choices at 3.0 m (1.70 m eye, 75 deg vFOV) under identical real hall lighting on Rack 1
	var dr1_sign := dr1.get_node("Sign")
	var schools := [
		["fire", "res://staging/containers/weapon_rack/models/emblem_element_fire.glb"],
		["frost", "res://staging/containers/weapon_rack/models/emblem_element_frost.glb"],
		["nature", "res://staging/containers/weapon_rack/models/emblem_element_nature.glb"],
		["arcane", "res://staging/containers/weapon_rack/models/emblem_element_arcane.glb"],
	]
	for sc in schools:
		dr1_sign.right_icon_scene = load(sc[1])
		await frames(4)
		await shot("12_%s_3p0m" % sc[0], dr1, Vector3(0.0, 1.70, 0.225 + 3.00), Vector3(0.0, 1.15, 0.10), 75.0)
		if sc[0] == "frost":
			await shot("13_plaque_closeup_frost", dr1, Vector3(0.0, 1.74, 0.92), Vector3(0.0, 1.73, 0.16), 34.0)
		elif sc[0] == "fire":
			await shot("14_plaque_closeup_fire", dr1, Vector3(0.0, 1.74, 0.92), Vector3(0.0, 1.73, 0.16), 34.0)

	print("CAPTURE_DONE failed=", failed)
	quit(int(failed))
