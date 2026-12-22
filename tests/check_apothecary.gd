extends SceneTree

const ROOM := "res://staging/containers/apothecary/apothecary_review.tscn"
const FIXTURE := "res://staging/containers/apothecary/apothecary_full_display.tscn"
const OUT := "res://docs/reviews/containers/apothecary/"
const HEIGHTS := [.64, .96, 1.28]
var room: Node
var player: CharacterBody3D
var cabinet: Node3D
var failed := false
var checks := 0
var capture := "--capture" in OS.get_cmdline_user_args()

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failed = true
		push_error(message)

func bounds(model: Node3D, report := false) -> AABB:
	var box := AABB()
	var materials := {}
	var triangles := 0
	var surfaces := 0
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var local := model.global_transform.affine_inverse() * part.global_transform * part.get_aabb()
		box = local if surfaces == 0 else box.merge(local)
		for i in part.mesh.get_surface_count():
			var material := part.get_active_material(i)
			check(material != null, part.name)
			materials[material] = true
			if report:
				triangles += part.mesh.surface_get_array_index_len(i) / 3
			surfaces += 1
			if report:
				var arrays := part.mesh.surface_get_arrays(i)
				check(arrays[Mesh.ARRAY_NORMAL] != null, "Normals: " + part.name)
				if material.resource_name.begins_with("Walnut"):
					check(arrays[Mesh.ARRAY_TEX_UV] != null and material.albedo_texture != null and material.normal_enabled and material.roughness_texture != null, "Wood maps: " + part.name)
	if report:
		print("CABINET ",box," triangles=",triangles," surfaces=",surfaces," materials=",materials.size())
		for mat in materials:
			print(mat.resource_name," metal=",mat.metallic," roughness=",mat.roughness)
	return box

func inspect() -> bool:
	var model := cabinet.get_node("Cabinet") as Node3D
	var box := bounds(model,true)
	check(box.position.distance_to(Vector3(-.625,0,-.2)) < .0001 and box.size.distance_to(Vector3(1.25,1.90,.4)) < .0001,"Envelope")
	check(get_nodes_in_group("slot").size()==33 and get_nodes_in_group("shelf").size()==15 and get_nodes_in_group("item").size()==33,"Room counts")
	for i in 3:
		var sh = room.get_node("ApothecaryZone/ShelfPotion%d" % (i+1))
		check(sh.scale.is_equal_approx(Vector3.ONE) and sh.rule == load("res://data/rules/rule_potion.tres") and sh.slots.size()==3,"Shelf contract")
		check(sh.get_node("PlacementMarkers").get_child_count()==15 and sh.find_children("*","Label3D",true,false).size()==3,"Markers and legends")
		for label in sh.find_children("*","Label3D",true,false):
			check(label.text == ["Dragonfire Elixir","Verdant Tonic","Winter Draught"][i],"Independent labels")
			check(label.font.get_string_size(label.text,0,-1,label.font_size).x * label.pixel_size * 1.15 < .284,"Legend width")
		for row in 3:
			var slot = sh.slots[row]
			check(slot.size_class == ItemData.SizeClass.SMALL and slot.position.is_equal_approx(Vector3(0,HEIGHTS[row],.08)),"Active centre")
			var deck = sh.find_child("Deck %d" % roundi(HEIGHTS[row]*1000),true,false)
			var faces: PackedVector3Array = deck.mesh.get_faces()
			for col in 5:
				var marker = sh.get_node("PlacementMarkers").get_child(5*row+col)
				check(marker is Marker3D and not marker.is_in_group("slot") and marker.position.is_equal_approx(Vector3((col-2)*.21,HEIGHTS[row],.08)),"Passive marker")
				var origin: Vector3 = deck.to_local(marker.global_position + Vector3.UP*.01)
				var hit := false
				for j in range(0,faces.size(),3):
					var point = Geometry3D.ray_intersects_triangle(origin,Vector3.DOWN,faces[j],faces[j+1],faces[j+2])
					if point != null and deck.to_global(point).distance_to(marker.global_position)<.0001:
						hit = true
						break
				check(hit,"No actual wood under " + marker.name)
	var fixture = load(FIXTURE).instantiate()
	root.add_child(fixture)
	check(fixture.get_node("Stock").get_child_count()==15 and get_nodes_in_group("slot").size()==33 and get_nodes_in_group("item").size()==33 and get_nodes_in_group("shelf").size()==15,"Visual fixture isolation")
	for bottle in fixture.get_node("Stock").get_children():
		var flask := bounds(bottle)
		var marker = cabinet.get_node("PlacementMarkers").get_node(NodePath(bottle.name))
		check(bottle.position.is_equal_approx(marker.position + Vector3.UP*.08) and absf(flask.position.y+.08)<.0001 and flask.size.distance_to(Vector3(.120011,.16,.121625))<.0001,"Dragonfire fit")
		check(bottle.find_child("Label_FIRE_Text",true,false).global_position.z > bottle.global_position.z,"Outward FIRE")
	fixture.free()
	for variant in ["fire", "nature", "frost"]:
		var visual := load("res://staging/items/potions/potion_%s.tscn" % variant).instantiate() as Node3D
		root.add_child(visual)
		var maximum := bounds(visual).size * 1.05
		print(variant, " maximum W/H/D (mesh) ", maximum, " headroom ", .295-maximum.y, " adjacent ", .21-maximum.x)
		check(absf(maximum.y-.273)<.00001 and absf(maximum.x-.1365)<.00001, "Maximum preview bottle")
		visual.free()
	return true

func frames(count: int) -> void:
	for i in count:
		await physics_frame

func aim(point: Vector3) -> void:
	player.look_at(Vector3(point.x,player.global_position.y,point.z))
	player.camera.look_at(point)
	await frames(4)

func press(action: String) -> void:
	var event := InputEventAction.new()
	event.action = action
	event.pressed = true
	Input.parse_input_event(event)
	await process_frame
	var release := InputEventAction.new()
	release.action = action
	Input.parse_input_event(release)
	await frames(3)

func save(id: String) -> void:
	if capture:
		await RenderingServer.frame_post_draw
		check(root.get_texture().get_image().save_png(OUT+id+".png")==OK,"Capture "+id)

func run() -> void:
	change_scene_to_file(ROOM)
	await scene_changed
	room = current_scene
	player = room.get_node("Player")
	cabinet = room.get_node("ApothecaryZone/ShelfPotion1")
	await frames(5)
	check(inspect(), "Inspection completed")
	player.position = cabinet.to_global(Vector3(0,1.01,3.2))
	await aim(cabinet.global_position+Vector3.UP)
	Input.action_press("move_forward")
	await frames(48)
	Input.action_release("move_forward")
	check(cabinet.to_local(player.position).z < 1.7,"Walk up")
	Input.action_press("move_forward")
	await frames(40)
	Input.action_release("move_forward")
	var stop := cabinet.to_local(player.position).z
	print("Player blocked at ",stop)
	check(stop>.67 and stop<.76,"Base collision")
	for x in [0,.75,-.75]:
		player.position = cabinet.to_global(Vector3(x,1.001,1.7))
		await aim(cabinet.to_global(Vector3(0,.35,.16)))
		check(not player.ray.is_colliding(),"Decorative cupboard")
		for slot in cabinet.slots:
			await aim(slot.global_position+Vector3.UP*.11)
			check(player.ray.get_collider()==slot,"Ray at %s, x=%s" % [slot.name,x])
	player.position = cabinet.to_global(Vector3(0,1.001,1.7))
	for i in 3:
		# Stage an existing spawned cylinder beside the player, not in an active slot.
		var item: Item = room.get_node("Items/potion_fire_%d" % i)
		item.freeze = true
		item.global_position = cabinet.to_global(Vector3(.8,.85,1.15))
		await aim(item.global_position)
		await press("interact")
		check(player.held_item==item,"Pick up")
		var slot = cabinet.slots[i]
		await aim(slot.global_position+Vector3.UP*.11)
		check(player.aimed_slot==slot and slot.mesh.material_overlay!=null,"Highlight")
		if i==2:
			await save("interaction")
		await press("interact")
		if i==2:
			await frames(5)
			check(cabinet.get_node("Sign").scale.x>1 and room.get_node("HUD/CompletionLabel").visible,"Sign pulse and HUD")
			await save("pulse")
		await frames(28)
		check(slot.occupant==item and absf(item.position.y+item.mesh.get_aabb().position.y)<.0001,"Snapped mesh base")
	check(cabinet.is_complete and room.get_node("HUD/Progress/ContainersLabel").text=="Containers completed: 1 / 15","Complete")
	room.get_node("HUD").hide()
	await aim(cabinet.to_global(Vector3(0,.92,0)))
	await save("three")
	room.get_node("HUD").show()
	var mid = cabinet.slots[1]
	await aim(mid.global_position+Vector3.UP*.08)
	await press("interact")
	check(not cabinet.is_complete and player.held_item!=null and mid.is_empty(),"Retrieval")
	await press("interact")
	await frames(28)
	check(cabinet.is_complete and mid.occupant!=null and absf(mid.occupant.position.y+mid.occupant.mesh.get_aabb().position.y)<.0001,"Replacement")
	var old := room.get_instance_id()
	await press("reload")
	await frames(10)
	check(current_scene!=null and current_scene.get_instance_id()!=old and current_scene.scene_file_path==ROOM and get_nodes_in_group("item").size()==33 and get_nodes_in_group("slot").all(func(s):return s.is_empty()),"Restart")
	print("APOTHECARY ",checks," checks ","FAIL" if failed else "PASS")
	quit(int(failed))
