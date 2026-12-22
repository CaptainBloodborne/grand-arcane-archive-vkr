extends SceneTree
## godot --headless --fixed-fps 60 --path . --script res://tools/check_meridian_wall.gd

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	change_scene_to_file("res://staging/environment/receiving_hall/level_sandbox.tscn")
	await scene_changed
	var wall := current_scene.get_node("GrandHall/WestWallPrototype")
	var bays := []
	var posts := []
	var ok := true
	for mesh: MeshInstance3D in wall.find_children("*", "MeshInstance3D", true, false):
		var body := "/MeridianBody" in str(mesh.get_path())
		if not body and not "/OakPier" in str(mesh.get_path()):
			continue # Decorative inserts are independent of imported geometry.
		var bounds := mesh.global_transform * mesh.get_aabb()
		var expected := Vector3(0.25, 9.5, 4) if body else Vector3(0.215, 9.2, 0.32)
		ok = ok and bounds.size.distance_to(expected) < 0.001 and absf(bounds.position.x + 13.998) < 0.001 and absf(bounds.position.y) < 0.001
		(bays if body else posts).append(roundi(bounds.get_center().z))
	bays.sort()
	posts.sort()
	ok = ok and bays == [2, 6, 10] and posts == [0, 4, 8, 12]
	ok = ok and wall.find_children("*", "CollisionShape3D", true, false).size() == 1 and get_nodes_in_group("shelf").size() == 6
	print("MERIDIAN WALL ", "PASS" if ok else "FAIL", ": bay centers ", bays, ", pilaster centers ", posts)
	quit(0 if ok else 1)
