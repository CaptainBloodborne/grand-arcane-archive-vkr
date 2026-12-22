@tool
extends SceneTree
## Windowed: godot --path . --resolution 1920x1080 --script res://tools/capture_meridian_nexus_stage6_1.gd

const BASELINE := "res://staging/environment/nexus/meridian_nexus_stage6_1_review.tscn"
var compact := "--compact" in OS.get_cmdline_user_args()
var before_path := BASELINE if compact else "res://staging/environment/nexus/meridian_nexus_stage6_review.tscn"
var review_path := BASELINE.replace("_review", "_final_review") if compact else BASELINE
var output := "res://docs/reviews/environment/stage6_1/final/" if compact else "res://docs/reviews/environment/stage6_1/"
const HUB := Vector3(0, 4.08, 0)
const CENTERS := {
	"arcane": Vector3(0.651755, 5.108029, 0.629050),
	"nature": Vector3(-0.651755, 3.051971, -0.629050),
	"fire": Vector3(-1.202458, 4.683022, 0.260365),
	"frost": Vector3(1.202458, 3.476977, -0.260365),
}

var camera: Camera3D
var records: Array[Dictionary] = []


func _initialize() -> void:
	_capture.call_deferred()


func _editor_shots() -> bool:
	# Editor low-processor mode can stall frame_post_draw between offscreen shots.
	OS.low_processor_usage_mode = false
	# Let the editor restore open tabs before selecting the current review.
	for _i in 120:
		await process_frame
	EditorInterface.open_scene_from_path(review_path)
	var review: Node3D
	for _i in 600:
		await process_frame
		review = EditorInterface.get_edited_scene_root() as Node3D
		if review and review.scene_file_path == review_path:
			break
	if not review or review.scene_file_path != review_path:
		push_error("Editor failed to open " + review_path)
		return false
	# No editor chrome or 2D canvases in separate viewport. Restore 3D clutter after capture.
	var visible_nodes: Array[Node3D] = []
	var clutter := review.get_node("Hall/Stations").find_children("*", "Label3D", true, false)
	clutter.append(review.get_node("Hall/Items"))
	for node: Node3D in clutter:
		if node.visible:
			visible_nodes.append(node)
			node.hide()
	var viewport := SubViewport.new()
	viewport.size = Vector2i(1920, 1080)
	viewport.world_3d = review.get_world_3d()
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	viewport.add_child(camera)
	camera.make_current()
	var success := true
	for shot in _shots("editor"):
		if not await _save("editor", shot):
			success = false
			break
	for node in visible_nodes:
		node.show()
	viewport.free()
	return success


func _compact_shots(mode: String) -> Array:
	var shots := [
		["front", HUB + Vector3(0, 0, 6), HUB, Vector3.UP, 32.0],
		["rear", HUB + Vector3(0, 0, -6), HUB, Vector3.UP, 32.0],
		["three_quarter", HUB + Vector3(-4.24, 0, 4.24), HUB, Vector3.UP, 32.0],
		["profile", HUB + Vector3(5.6, 0, 2.15), HUB, Vector3.UP, 32.0],
		["player_west", Vector3(-5, 1.7, 2), HUB, Vector3.UP, 36.0],
		["player_east", Vector3(5, 1.7, -2), HUB, Vector3.UP, 36.0],
	]
	if mode == "before":
		return shots
	var scene := EditorInterface.get_edited_scene_root() if mode == "editor" else current_scene
	for element in CENTERS:
		var shell := scene.find_child("* | " + element.capitalize() + " containment shell", true, false) as MeshInstance3D
		var center := shell.global_transform * shell.mesh.get_aabb().get_center()
		var radial := Vector3(center.x, center.y - HUB.y, 0).normalized()
		var axial := Vector3.BACK * signf(center.z)
		var tangent := radial.cross(axial)
		var aim := center - axial * 0.055 - radial * 0.02
		var eye := aim - tangent * 0.65 + radial * 0.22 - axial * 0.17
		shots.append(["mount_" + element, eye, aim, radial, 39.0])
	# Eye height is player origin at 1 m plus Camera3D's 0.7 m offset.
	for distance: int in [3, 5, 10]:
		var lower := atan2(-1.7, distance - 1.75)
		var upper := atan2(5.50 - 1.7, distance)
		var aim_y := 1.7 + distance * tan((upper + lower) / 2.0)
		shots.append(["monument_%dm" % distance, Vector3(0, 1.7, distance), Vector3(0, aim_y, 0), Vector3.UP, rad_to_deg(upper - lower) * 1.1])
	return shots

func _shots(mode: String) -> Array:
	if compact:
		return _compact_shots(mode)
	var shots := []
	if mode != "before":
		shots.append(["hall", Vector3(5, 5.5, 11), Vector3(0, 2.4, -1), Vector3.UP, 62.0])
		shots.append(["basement", Vector3(0, 1.7, -7), Vector3(0, 1.35, -10), Vector3.UP, 67.0])
		# Below ceiling (underside 9.5 m). Gallery stays in place over north shaft.
		shots.append(["layout", Vector3(0, 9.3, 0), Vector3.ZERO, Vector3.FORWARD, 0.0])
	for element in CENTERS:
		var center: Vector3 = CENTERS[element]
		if element in ["arcane", "nature"]:
			# Stage 6 export: shoe at +/-(.720, 1.136, .043) relative to hub.
			# Arm tip at +/-(.596, .940, .341); claw starts near |Z|=.421.
			# Sight along XY ring tangent, slightly outboard, with Z across frame.
			var outward := Vector3(center.x, center.y - HUB.y, 0).normalized()
			var tangent := outward.cross(Vector3.BACK)
			var joint := HUB + outward * 1.21 + Vector3.BACK * signf(center.z) * 0.385
			shots.append(["support_" + element, joint + tangent * 1.3 + outward * 0.36, joint, outward, 25.0])
		if mode == "runtime":
			var radial := (center - HUB).normalized()
			var eye := center + radial * 0.8 + radial.cross(Vector3.UP).normalized() * 1.45
			shots.append(["element_" + element, eye, center, Vector3.UP, 21.0])
	return shots


func _save(mode: String, shot: Array) -> bool:
	camera.global_position = shot[1]
	camera.look_at(shot[2], shot[3])
	if shot[0] == "layout":
		camera.set_orthogonal(28.0, 0.02, 60.0)
	else:
		camera.set_perspective(shot[4], 0.02, 60.0)
	for _i in 12:
		await RenderingServer.frame_post_draw
	if mode == "editor" and EditorInterface.get_edited_scene_root().scene_file_path != review_path:
		push_error("Editor changed scene during capture")
		return false
	var file := "renders/%s_%s.png" % [mode, shot[0]]
	var viewport := camera.get_viewport()
	var image := viewport.get_texture().get_image()
	if viewport.get_camera_3d() != camera or image == null or image.get_size() != Vector2i(1920, 1080):
		push_error("Wrong camera or framebuffer: " + file)
		return false
	var err := image.save_png(output + file)
	if err != OK:
		push_error(file + ": " + error_string(err))
		return false
	var eye := camera.global_position
	var target: Vector3 = shot[2]
	var up := camera.global_basis.y
	records.append({
		"file": file, "mode": mode, "view": shot[0], "resolution": [1920, 1080],
		"position_m": [eye.x, eye.y, eye.z], "target_m": [target.x, target.y, target.z],
		"up": [up.x, up.y, up.z], "vertical_fov_deg": shot[4] if shot[4] else null,
		"orthographic_height_m": camera.size if shot[0] == "layout" else null,
	})
	print(file)
	return true


func _capture() -> void:
	if DisplayServer.get_name() == "headless":
		push_error("Windowed renderer required")
		quit(1)
		return
	for folder in ["renders", "qa"]:
		if DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(output + folder)) != OK:
			push_error("Cannot create " + output + folder)
			quit(1)
			return
	camera = Camera3D.new()
	camera.keep_aspect = Camera3D.KEEP_HEIGHT
	if Engine.is_editor_hint():
		if not await _editor_shots():
			quit(1)
			return
		_finish("editor_capture")
		return
	root.size = Vector2i(1920, 1080)
	root.add_child(camera)
	for mode in ["before", "runtime"]:
		seed(5331)
		var packed := load(before_path if mode == "before" else review_path) as PackedScene
		if not packed:
			quit(1)
			return
		var review := packed.instantiate()
		root.add_child(review)
		current_scene = review
		review.call("set_clean_presentation", true)
		review.get_node("Hall/Player").process_mode = Node.PROCESS_MODE_DISABLED
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		camera.make_current()
		for shot in _shots(mode):
			if not await _save(mode, shot):
				quit(1)
				return
		current_scene = null
		review.free()
		await process_frame
	_finish("capture")


func _finish(stem: String) -> void:
	var report := {
		"scene": review_path, "before_scene": before_path, "records": records,
		"source": "Editor edited scene World3D via SubViewport" if Engine.is_editor_hint() else "Runtime review scenes",
		"excluded": "HUD, review placard, loose items and station labels. No architecture hidden by capture.",
		"renderer": RenderingServer.get_current_rendering_method(),
	}
	var manifest := FileAccess.open(output + "qa/" + stem + ".json", FileAccess.WRITE)
	if not manifest or not manifest.store_string(JSON.stringify(report, "\t") + "\n"):
		push_error("Cannot write capture.json")
		quit(1)
		return
	manifest.close()
	print("STAGE 6.1 CAPTURES PASS: ", records.size())
	quit()
