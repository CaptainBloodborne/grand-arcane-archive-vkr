@tool
extends SceneTree

const ROOM := "res://staging/containers/apothecary/apothecary_review.tscn"
const OUT := "res://docs/reviews/containers/apothecary/"
var cam: Camera3D
var room: Node3D
var failed := false

func _initialize() -> void:
	run.call_deferred()

func shot(id: String, cabinet: Node3D, eye: Vector3, target: Vector3, fov: float) -> void:
	cam.fov = fov
	cam.global_position = cabinet.to_global(eye)
	cam.look_at(cabinet.to_global(target))
	for frame in 12:
		await RenderingServer.frame_post_draw
	var image := cam.get_viewport().get_texture().get_image()
	if image.get_size() != Vector2i(1920,1080) or image.save_png(OUT + id + ".png") != OK:
		failed = true
	print(id, " ", image.get_size())

func run() -> void:
	var editor := Engine.is_editor_hint()
	cam = Camera3D.new()
	if editor:
		OS.low_processor_usage_mode = false
		for frame in 120:
			await process_frame
		EditorInterface.open_scene_from_path(ROOM)
		for frame in 600:
			await process_frame
			room = EditorInterface.get_edited_scene_root() as Node3D
			if room and room.scene_file_path == ROOM:
				break
		if not room or room.scene_file_path != ROOM:
			quit(1)
			return
		var view := SubViewport.new()
		view.size = Vector2i(1920,1080)
		view.world_3d = room.get_world_3d()
		view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(view)
		view.add_child(cam)
	else:
		change_scene_to_file(ROOM)
		await scene_changed
		room = current_scene
		room.get_node("HUD").hide()
		room.add_child(cam)
	cam.make_current()
	var cabinet := room.get_node("ApothecaryZone/ShelfPotion1") as Node3D
	await shot("editor" if editor else "runtime", cabinet, Vector3(-1.15,1.6,2.85),Vector3(0,.94,0),42)
	if editor:
		cam.get_parent().free()
		quit(int(failed))
		return
	for i in range(1,4):
		var shelf := room.get_node("ApothecaryZone/ShelfPotion%d" % i) as Node3D
		for distance in [1.5,3.0]:
			await shot("eye_%d_%.1fm" % [i,distance],shelf,Vector3(0,1.7,distance+.2),Vector3(0,.92,0),75)
	await shot("empty",cabinet,Vector3(0,.95,2.5),Vector3(0,.95,0),47)
	var book := load("res://assets/production/containers/meridian_bookshelf/meridian_bookshelf.glb").instantiate() as Node3D
	room.add_child(book)
	book.global_transform = cabinet.global_transform.translated_local(Vector3(2,0,-.24))
	await shot("meridian",cabinet,Vector3(1.28,1.4,4.4),Vector3(1.28,1.4,0),39)
	book.free()
	# Only replace the visual in this temporary capture tree; no stock in the saved room.
	var fixture := load("res://staging/containers/apothecary/apothecary_full_display.tscn").instantiate() as Node3D
	var pose := cabinet.global_transform
	cabinet.free()
	room.add_child(fixture)
	fixture.global_transform = pose
	await shot("full",fixture,Vector3(-2.08,2.02,4.35),Vector3(0,.94,0),rad_to_deg(2*atan(.25)))
	quit(int(failed))
