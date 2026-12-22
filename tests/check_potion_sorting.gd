extends SceneTree
var failed := false
func check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failed = true
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var scene: Node3D = load("res://staging/items/potions/potion_sorting_corner.tscn").instantiate()
	scene.spawn_seed = 42
	root.add_child(scene)
	current_scene = scene
	# Dummy headless audio does not drain playbacks; test sorting without starting sounds.
	for item in scene.items:
		item.get_node("LandSound").stream = null
		var visual: Node3D = item.get_node("PotionVisual")
		check(not item.get_node("MeshInstance3D").visible, "Placeholder mesh must be hidden")
		var body: ArrayMesh = visual.get_node("Bottle").mesh
		var arrays := body.surface_get_arrays(0)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		for i in range(vertices.size()):
			var radial := Vector3(vertices[i].x, 0, vertices[i].z)
			if radial.length() > .04 and abs(normals[i].y) < .5:
				check(radial.dot(normals[i]) > 0, "Bottle normals must face outward")
		check(visual.get_node("ElementLabel").text == ItemData.Element.keys()[item.data.element], "Element label must match sorting data")
	check(scene.items.size() == 9 and scene.slots.size() == 9,"Expected nine items and slots")
	var positions: Array[Vector3] = []
	for item in scene.items:
		for pos in positions:
			check(pos.distance_to(item.global_position) > .25,"Spawns overlap")
		positions.append(item.global_position)
	check(scene.sorted_count == 0 and not scene.complete,"Round must start incomplete")
	var first: Item = scene.items[0]
	var wrong: Node = null
	for slot in scene.slots:
		if not slot.rule.accepts(first.data):
			wrong = slot
			break
	check(wrong.accepts(first),"Wrong element must be allowed in a free fitting slot")
	check(wrong.rejection_reason(first).is_empty(),"Wrong element must not be rejected")
	wrong.place(first)
	check(wrong.occupant == first,"Wrong placement must stay in the slot")
	check(scene.sorted_count == 0 and not scene.complete,"Wrong placement must not increment progress")
	first.pick_up(scene.get_node("Player/Camera3D/HoldPoint"))
	check(wrong.is_empty(),"Wrong placement must remain reversible")
	first.drop()
	# Fill each compatible vacancy; total capacity must match the generated item mix.
	for item in scene.items:
		var destination: Node = null
		for slot in scene.slots:
			if slot.accepts(item):
				destination = slot
				break
		check(destination != null,"No compatible free slot")
		if destination != null:
			destination.place(item)
	await create_timer(.3).timeout
	check(scene.complete and scene.sorted_count == 9,"Completion must track all nine placements")
	var occupied: Node = scene.slots[0]
	check(not occupied.accepts(first),"Occupied slot must refuse items")
	var removed: Item = occupied.occupant
	removed.pick_up(scene.get_node("Player/Camera3D/HoldPoint"))
	check(occupied.is_empty() and scene.sorted_count == 8 and not scene.complete,"Retrieval must undo progress")
	removed.drop()
	removed.global_position = Vector3(0,-10,0)
	scene.recover_loose_items()
	check(removed.global_position.distance_to(scene.homes[removed].origin) < .001,"Recovery must restore loose potion")
	check(scene.sorted_count == 8,"Recovery must not clear placed potions")
	# Occlusion and standing-position reach for every target.
	await physics_frame
	var world: World3D = scene.get_world_3d()
	for slot in scene.slots:
		var eye := Vector3(slot.global_position.x,1.7,-1.65)
		var target: Vector3 = slot.global_position + Vector3(0,.16,0)
		check(eye.distance_to(target) < 2.5,"Slot beyond interaction reach")
		var query := PhysicsRayQueryParameters3D.create(eye,target,1)
		check(world.direct_space_state.intersect_ray(query).is_empty(),"Furniture occludes shelf target")
	print("Potion sorting checks: ","FAIL" if failed else "PASS")
	scene.queue_free()
	await process_frame
	await process_frame
	quit(1 if failed else 0)
