extends SceneTree
var failures := 0
var checks := 0
var scene: Node3D
var player: CharacterBody3D

func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		print("LAYOUT_FAIL: ", message)

func walk_to(target: Vector3, frames := 600) -> bool:
	for i in frames:
		var delta = target - player.position
		delta.y = 0
		if delta.length() < 0.12:
			for action in ["move_left","move_right","move_forward","move_back"]:
				Input.action_release(action)
			return true
		Input.action_press("move_right", maxf(delta.normalized().x,0))
		Input.action_press("move_left", maxf(-delta.normalized().x,0))
		Input.action_press("move_back", maxf(delta.normalized().z,0))
		Input.action_press("move_forward", maxf(-delta.normalized().z,0))
		await physics_frame
	for action in ["move_left","move_right","move_forward","move_back"]:
		Input.action_release(action)
	return false

func bounds(node: Node3D) -> AABB:
	var result = AABB()
	var started = false
	var meshes = node.find_children("*","MeshInstance3D",true,false)
	if node is MeshInstance3D:
		meshes.append(node)
	for mesh in meshes:
		if "Slots" in str(mesh.get_path()):
			continue
		var b = mesh.global_transform * mesh.get_aabb()
		result = result.merge(b) if started else b
		started = true
	return result

func _initialize() -> void:
	run.call_deferred()

func run() -> void:
	scene = load("res://scenes/main.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	player = scene.get_node("Player")
	for i in 40:
		await physics_frame
	check(scene.get_node("GrandHall/SouthFloor").size == Vector3(28,0.2,9),"Grand Hall south slab")
	check(scene.find_children("StoneStair", "StaticBody3D", true, false).size() == 1, "single crypt stair")
	check(not scene.has_node("Architecture/Mezzanine/StairsToMezzanine"),"User stair deletion preserved")
	var space = scene.get_world_3d().direct_space_state
	# Sample every half metre of the floor. Only the deliberate crypt opening is excluded.
	for xi in range(-27,28):
		for zi in range(-25,26):
			# Offset from exact CSG triangle seams (notably SouthFloor centre).
			var x = xi * 0.5 + 0.001
			var z = zi * 0.5
			var opening = absf(x) < 1.7 and z <= -10
			var hit = space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(x,.04,z),Vector3(x,-.05,z),1))
			check(hit.is_empty() == opening,"floor mismatch at %s,%s" % [x,z])
	# Sample the full outer enclosure at player height and above mezzanine height.
	for normal in [Vector3.LEFT, Vector3.RIGHT, Vector3.FORWARD, Vector3.BACK]:
		var extent := 14 if normal.x else 13
		var span := (27 - extent) * 2
		for i in range(1 - span, span):
			for y in [1.0,4.5,6.9]:
				var wall: Vector3 = normal * extent + normal.cross(Vector3.UP) * i * .5 + Vector3.UP * y
				var ray := PhysicsRayQueryParameters3D.create(wall - normal * .1, wall + normal * .1, 1)
				check(not space.intersect_ray(ray).is_empty(),"outer wall gap %s" % wall)
	var props: Array[Node3D] = []
	for zone in ["FoyerZone","ArmoryZone","ApothecaryZone","UpperArchiveZone","BasementVaultZone"]:
		for child in scene.get_node(zone).get_children():
			if child is Node3D and not child is Light3D:
				props.append(child)
	if scene.has_node("SortingTable"):
		props.append(scene.get_node("SortingTable"))
	for i in props.size():
		var b = bounds(props[i])
		for j in range(i+1,props.size()):
			check(not b.grow(-.025).intersects(bounds(props[j]).grow(-.025)),"furniture overlap: %s / %s" % [props[i].name,props[j].name])
		check(b.position.x > -14 and b.end.x < 14 and b.position.z > -13 and b.end.z < 13,"furniture inside walls: "+str(props[i].name))
	# All shelf fronts must fit the actual player capsule.
	for shelf in get_nodes_in_group("shelf"):
		var query = PhysicsShapeQueryParameters3D.new()
		query.shape = player.get_node("CollisionShape3D").shape
		query.transform = Transform3D(Basis.IDENTITY, shelf.global_position + shelf.global_basis.z * 1.7 + Vector3(0,1.05,0))
		query.collision_mask = 1
		query.exclude = [player.get_rid()]
		check(space.intersect_shape(query).is_empty(),"shelf approach blocked: "+str(shelf.name))
	player.rotation = Vector3.ZERO
	# Connected routes through all four ground-floor quadrants, not teleported legs.
	for point in [Vector3(-3,0,8),Vector3(-11,0,8),Vector3(-11,0,-6),Vector3(5,0,-6),Vector3(6,0,-2),Vector3(12,0,-2),Vector3(12,0,9),Vector3(5,0,5),Vector3(5,0,-5),Vector3(0,0,-8.6)]:
		check(await walk_to(point),"route blocked toward %s at %s" % [point,player.position])
	check(await walk_to(Vector3(0,0,-13.4)),"basement descent route")
	check(player.position.y < -1.9,"reached basement floor")
	check(await walk_to(Vector3(0,0,-8.6)),"basement return route")
	check(player.position.y > .95,"returned to ground floor")
	print("LAYOUT_CHECK: checks=%s failures=%s" % [checks,failures])
	quit(1 if failures else 0)
