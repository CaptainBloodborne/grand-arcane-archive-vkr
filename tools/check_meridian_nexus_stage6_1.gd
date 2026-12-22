extends "res://tools/check_meridian_nexus_stage6.gd"
## Compare instantiated, pre-tree scene against live Stage 6 and Stage 6.1.
const CURRENT := "res://staging/environment/nexus/meridian_nexus_stage6_1_review.tscn"
const NEXUS := "MeridianNexusStage6_1"

func _progress_cycle() -> bool:
	var stand := hall.get_node("Stations/ArmorStand")
	var slot = stand.slots[0]
	for item in hall.get_node("Items").get_children():
		if slot.is_empty() and slot.accepts(item) and stand.rule.accepts(item.data):
			item.pick_up(player.hold_point)
			slot.place(item)
			for i in 40:
				await physics_frame
			var placed := _hall_state()
			item.pick_up(player.hold_point)
			item.drop()
			await create_timer(1.6).timeout
			var cleared := _hall_state()
			return placed.ItemsLabel == "Items sorted: 1 / 8" and placed.ContainersLabel == "Containers completed: 1 / 7" and cleared.ItemsLabel == "Items sorted: 0 / 8" and cleared.ContainersLabel == "Containers completed: 0 / 7"
	return false

func _static_state(scene: Node, nexus_name: String) -> Dictionary:
	var state := {}
	for node in scene.find_children("*", "Node3D", true, false):
		var path := str(scene.get_path_to(node)).replace("WestWallPrototype", "WestWallBays")
		if path.begins_with("Hall/Items/") or path.begins_with("Hall/Player") or node is Label3D:
			continue
		if path.begins_with(nexus_name):
			path = path.replace(nexus_name, "Nexus")
		var row := [node.transform, node.visible]
		if node is MeshInstance3D and node.mesh:
			row.append(node.mesh.get_aabb())
			for s in node.mesh.get_surface_count():
				var mat: Material = node.get_active_material(s)
				row.append(mat.resource_name if mat else "")
				if mat is ShaderMaterial:
					row.append(mat.shader.resource_path)
					for prop in mat.shader.get_shader_uniform_list():
						row.append(mat.get_shader_parameter(prop.name))
		elif node is CollisionShape3D and node.shape:
			row.append_array([node.disabled, node.shape.get_debug_mesh().get_aabb()])
		elif node is CSGBox3D:
			row.append_array([node.size, node.use_collision])
		elif node is Light3D:
			row.append_array([node.light_energy, node.light_color])
		state[path] = row
	return state

func _hits(a: PackedVector3Array, b: PackedVector3Array) -> Variant:
	# Work in millimetres so small glass/setting triangles survive intersection tolerances.
	var mm := Transform3D.IDENTITY.scaled(Vector3.ONE * 1000)
	a = mm * a
	b = mm * b
	var tree := TriangleMesh.new()
	tree.create_from_faces(b)
	for i in range(0, a.size(), 3):
		for j in 3:
			var p := a[i+j]
			var q := a[i+(j+1)%3]
			var margin := (q-p).normalized() * 0.0001
			var hit := tree.intersect_segment(p-margin, q+margin)
			if not hit.is_empty():
				return hit.position / 1000.0
	return null

func _contacts(model: Node, corrected: bool) -> void:
	var ring := model.find_child("MN5 | Ring | Prime band", true, false) as MeshInstance3D
	var band: PackedVector3Array = ring.global_transform * ring.mesh.get_faces()
	for element in ["Fire", "Frost", "Nature", "Arcane"]:
		var last := band
		for part in ["mount shoe", "mount arm", "claw setting", "containment shell"]:
			var mesh := model.find_child("* | " + element + " " + part, true, false) as MeshInstance3D
			var faces: PackedVector3Array = mesh.global_transform * mesh.mesh.get_faces()
			var hit: Variant = _hits(faces, last)
			if hit == null:
				hit = _hits(last, faces)
			print("CONTACT ", "after " if corrected else "before ", element, " to ", part, " ", hit, " local=", mesh.transform, " parent=", mesh.get_parent().global_transform)
			if corrected:
				_check(hit != null, element + " contact to " + part)
			last = faces

func _check_compact(before: Dictionary, live: Dictionary) -> void:
	var reference := {}
	var centers := {}
	var prime := visual.find_child("* | Prime ring (fixed)", true, false)
	for element in ["Fire", "Frost", "Nature", "Arcane"]:
		var pivot := prime.find_child("* | " + element + " | Fixed pivot", false, false) as Node3D
		_check(pivot.get_child_count() == 5, element + " independent assembly under Prime")
		var shoe := pivot.find_child("* mount shoe", false, false) as MeshInstance3D
		var shell := pivot.find_child("* containment shell", false, false) as MeshInstance3D
		centers[element] = shell.global_position - Vector3(0, 4.08, 0)
		var offset: Vector3 = shoe.to_local(shell.global_position)
		_check(offset.distance_to(Vector3(0, 0.2712, 0)) < 0.00001 and shell.mesh.get_aabb().size.distance_to(Vector3.ONE * 0.38) < 0.001, element + " shell diameter and axial seat")
		for part in ["mount shoe", "mount arm", "claw setting"]:
			var node := pivot.find_child("* " + part, false, false) as MeshInstance3D
			var local := shoe.global_transform.affine_inverse() * node.global_transform
			var faces := node.mesh.get_faces()
			var materials := []
			for s in node.mesh.get_surface_count():
				materials.append(node.get_active_material(s))
			if not reference.has(part):
				reference[part] = [local, faces, materials]
			var ref: Array = reference[part]
			_check(node.global_basis.get_scale().is_equal_approx(Vector3.ONE) and local.is_equal_approx(ref[0]) and faces == ref[1] and materials == ref[2], element + " identical " + part)
	_check((centers.Fire + centers.Frost).length() < 0.00001 and (centers.Nature + centers.Arcane).length() < 0.00001, "opposing pairs balanced about globe")
	var preserved := true
	for path in before:
		if not path.contains("| Element |") or path.ends_with(" containment shell") or path.ends_with(" elemental core"):
			if before[path] != live.get(path):
				print("UNEXPECTED CHANGE ", path)
				preserved = false
	_check(preserved and before.size() == live.size(), "hall, mechanism, shell and core local states preserved")

func _run() -> void:
	var compact := "--compact" in OS.get_cmdline_user_args()
	seed(5331)
	review = load(CURRENT if compact else STAGE6).instantiate()
	root.add_child(review)
	current_scene = review
	hall = review.get_node("Hall")
	for i in 25:
		await physics_frame
	var old_name := NEXUS if compact else "MeridianNexusStage6"
	var before := _static_state(review, old_name)
	var gameplay := _hall_state()
	gameplay.erase(NodePath("Hall/WorldEnvironment"))
	for key in gameplay.keys():
		if gameplay[key] is Array and gameplay[key].size() > 1 and gameplay[key][1] is Shape3D:
			gameplay.erase(key)
	_contacts(review.get_node(old_name + "/Model"), false)
	review.free()
	seed(5331)
	review = load(CURRENT.replace("_review", "_final_review") if compact else CURRENT).instantiate()
	var saved := _static_state(review, NEXUS)
	monument = review.get_node(NEXUS)
	visual = monument.get_node("Model")
	var assigned := 0
	for mi in visual.find_children("*", "MeshInstance3D", true, false):
		for s in mi.mesh.get_surface_count():
			if mi.get_surface_override_material(s) != null:
				assigned += 1
	_check(assigned == 125 and monument.get_script() == null, "all surface overrides saved before tree entry")
	root.add_child(review)
	current_scene = review
	hall = review.get_node("Hall")
	player = hall.get_node("Player")
	for i in 25:
		await physics_frame
	var live := _static_state(review, NEXUS)
	var now := _hall_state()
	_check(gameplay.size() > 60 and gameplay.keys().all(func(k): return now.get(k) == gameplay[k]), "same group counts, HUD, light settings and classification results")
	print("COUNTERS ", now.shelf, " ", now.slot, " ", now.item, " ", now.ItemsLabel, " ", now.ContainersLabel)
	for path in saved:
		if live.get(path) != saved[path]:
			print("STATIC CHANGE ", path)
	_check(live == saved, "pre-tree vs running static snapshot (%d nodes)" % saved.size())
	var removed := []
	var changed := []
	for path in before:
		if not live.has(path):
			removed.append(path)
		elif before[path] != live[path]:
			changed.append(path)
	print("REMOVED ", removed)
	print("CHANGED ", changed)
	if compact:
		_check_compact(before, live)
	else:
		_check(removed.size() == 14 and before.size() == live.size() + removed.size(), "only superseded nodes removed; no additions")
		_check(changed.size() == 8 and changed.all(func(p): return p.begins_with("Nexus/") and (p.ends_with(" mount arm") or p.ends_with(" mount shoe")) and before[p].slice(0, 2) == live[p].slice(0, 2) and before[p].slice(3) == live[p].slice(3)), "only eight mount bounds differ; transforms and materials preserved")
	_check(review.find_children("MeridianNexus*", "Node3D", true, false).size() == 1 and review.find_children("StoneStair", "", true, false).size() == 1, "single Nexus and north stair")
	for path in ["Monument", "Context/Armillary", "Context/Pedestal", "Context/Foundation/OctagonalPlinth", "Displays", "Hall/Table", "Hall/GrandHall/NorthFloor", "Hall/Crypt/WestWall", "Hall/Crypt/BackWall", "Hall/Crypt/StoneStair/NorthRimGuard", "Hall/Crypt/StoneStair/ParapetNorth"]:
		_check(not review.has_node(path), "absent " + path)
	_contacts(visual, true)
	await _place_player(Vector3(0, 1.01, 2.8))
	for p in [Vector2(-2.8, 0), Vector2(0, -2.8), Vector2(2.8, 0), Vector2(0, 2.8)]:
		var leg := await _walk_to(p, 0.0)
		_check(leg.arrived and leg.on_floor, "circulation " + str(p))
	_check(player.aimed_slot == null and player.aimed_item == null, "no interaction")
	await _place_player(Vector3(0, 1.01, -5))
	for p in [Vector2(0, -8.6), Vector2(0, -13.3), Vector2(2.7, -13.3), Vector2(2.7, -8.5), Vector2(2.7, -13.3), Vector2(0, -13.3), Vector2(0, -8.6)]:
		var y := 0.0 if p.x == 0 and p.y > -9 else -3.0
		var leg := await _walk_to(p, y)
		_check(leg.arrived and leg.on_floor and absf(player.position.y-y-1)<0.12, "crypt " + str(p))
	await _place_player(Vector3(9, 1.01, -2.4))
	var up := await _walk_to(Vector2(9, -9.1), 3.125)
	var down := await _walk_to(Vector2(9, -2.4), 0.0)
	_check(up.arrived and up.max_y > 4 and down.arrived and down.on_floor, "gallery round trip")
	_check(await _progress_cycle(), "matching placement and pickup reverse both HUD counters")
	print("STAGE6.1 ", "FAIL" if failures else "PASS", " checks=", checks, " failed=", failures)
	quit(1 if failures else 0)
