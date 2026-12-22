extends "res://tools/check_meridian_nexus_stage4.gd"
## Inherit Stage 4's input-driven route helpers, not its old GLB expectations.

const STAGE6 := "res://staging/environment/nexus/meridian_nexus_stage6_review.tscn"
const FROZEN := "139b89f87968f150e3166fe5e296664c89051354dd0ef04a57c57c4e9ea6f658"

func _v(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])

func _hall_state() -> Dictionary:
	var state := {}
	for group in ["item", "slot", "shelf"]:
		state[group] = get_nodes_in_group(group).size()
	for shelf in get_nodes_in_group("shelf"):
		for item in get_nodes_in_group("item"):
			state[str(review.get_path_to(shelf), "/", item.name)] = shelf.rule.accepts(item.data)
	for label in ["ItemsLabel", "ContainersLabel"]:
		state[label] = hall.get_node("HUD/Progress/" + label).text
	for node in review.find_children("*", "Light3D", true, false):
		state[review.get_path_to(node)] = [node.global_transform, node.light_color, node.light_energy]
	for node in review.find_children("*", "WorldEnvironment", true, false):
		state[review.get_path_to(node)] = node.environment
	for path in ["Context/Foundation", "PedestalCollision"]:
		for node in review.get_node(path).find_children("*", "CollisionShape3D", true, false):
			state[review.get_path_to(node)] = [node.global_transform, node.shape, node.disabled]
	return state

func _geometry() -> void:
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://docs/reviews/environment/stage6/export.json"))
	_check(_sha256_file("res://" + manifest.source) == FROZEN and manifest.source_sha256 == FROZEN, "approved Revision 1 SHA-256")
	_check(_sha256_file("res://" + manifest.export.path) == manifest.export.sha256, "GLB SHA-256")
	var atlas: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(STAGE3_MANIFEST))
	for tex in atlas.textures:
		var path: String = "res://" + tex.runtime_copy
		var width := 4096 if tex.name in ["globe_basecolor.png", "globe_emission_mask.png"] else 2048
		var texture := load(path) as Texture2D
		_check(_sha256_file(path) == tex.source_sha256 and texture.get_size() == Vector2(width, width / 2), tex.name + " approved hash and resolution")
	var meshes := 0
	var surfaces := 0
	var triangles := 0
	var materials := {}
	var bounds := {}
	var axes := 0
	_check(visual.find_children("*", "", true, false).size() == 97 and manifest.objects.size() == 97, "exact exported node count")
	for obj in manifest.objects:
		var n := visual.find_child(obj.name.replace(".", "_"), true, false) as Node3D
		if not _check(n != null, obj.name):
			continue
		var basis := Basis(_v(obj.basis[0]), _v(obj.basis[1]), _v(obj.basis[2]))
		var parent_name: String = obj.parent if obj.parent != null else "Model"
		var valid := n.get_parent().name == parent_name and _approx(n.global_position, _v(obj.origin), 0.00001)
		for i in 3:
			valid = valid and _approx(n.global_basis[i], basis[i], 0.00001)
		if obj.has("axis"):
			axes += 1
			valid = valid and _approx(n.global_basis.y.normalized(), _v(obj.axis), 0.00001)
		if obj.triangles == 0:
			_check(valid and not n is MeshInstance3D, "pivot transform " + obj.name)
			continue
		var mi := n as MeshInstance3D
		if mi == null or mi.mesh == null:
			_check(false, "missing mesh " + obj.name)
			continue
		meshes += 1
		var count := 0
		var slots := []
		var box := AABB()
		for s in mi.mesh.get_surface_count():
			surfaces += 1
			var key := mi.mesh.surface_get_material(s).resource_name
			slots.append(key)
			var mat := mi.get_surface_override_material(s)
			var expected := "MN | Globe atlas" if key.begins_with("MAT | Globe") else key
			valid = valid and mat != null and mat.resource_name == expected and materials.get(key, mat) == mat
			materials[key] = mat
			var arrays := mi.mesh.surface_get_arrays(s)
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
			var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
			count += arrays[Mesh.ARRAY_INDEX].size() / 3
			if s == 0:
				box.position = mi.global_transform * points[0]
			if normals.size() != points.size() or uv.size() != points.size():
				valid = false
				continue
			for i in points.size():
				box = box.expand(mi.global_transform * points[i])
				valid = valid and points[i].is_finite() and uv[i].is_finite() and absf(normals[i].length() - 1.0) < 0.001
		triangles += count
		_check(valid and count == obj.triangles and slots == obj.materials, "transform, attributes, slots, triangles: %s (%d)" % [obj.name, count])
		for group in ["All", String(obj.name).get_slice(" | ", 0)]:
			bounds[group] = bounds[group].merge(box) if bounds.has(group) else box
		if obj.name.ends_with("containment shell") or obj.name == "Globe | Celestial atlas body":
			var globe: bool = obj.name.begins_with("Globe")
			var center := Vector3(0, 4.08, 0) if globe else _v(obj.origin)
			_check(_approx(box.size, Vector3.ONE * (1.88 if globe else 0.38)) and _approx(box.get_center(), center), "%s %s" % [obj.name, box])
	print("STAGE6 bounds ", bounds)
	print("STAGE6 meshes=%d triangles=%d surfaces=%d materials=%d axes=%d" % [meshes, triangles, surfaces, materials.size(), axes])
	_check(meshes == 86 and triangles == 192256 and surfaces == 125 and materials.size() == 26 and axes == 15, "runtime totals and axes")
	_check(_approx(bounds.Foundation.size, Vector3(3.50, 0.72, 3.50)) and absf(bounds.Pedestal.end.y - 2.710) < 0.001, "foundation and pedestal")
	_check(_approx(bounds.All.size, Vector3(3.5, 5.495, 3.5)) and absf(bounds.All.position.y) < 0.001, "assembly at floor")

func _run() -> void:
	var baseline := {}
	for path in [REVIEW_SCENE, STAGE6]:
		seed(5331)
		review = load(path).instantiate()
		root.add_child(review)
		current_scene = review
		hall = review.get_node("Hall")
		player = hall.get_node("Player")
		for i in 25:
			await physics_frame
		if path == REVIEW_SCENE:
			baseline = _hall_state()
			review.free()
		else:
			_check(baseline.get("shelf") == 7 and baseline.get("slot") == 9 and baseline.get("item") == 8 and _hall_state() == baseline, "Stage 4 collision, lighting, environment, groups, HUD and classification matrix")
	print("STAGE6 groups ", baseline.shelf, "/", baseline.slot, "/", baseline.item, " ", baseline.ItemsLabel, " ", baseline.ContainersLabel)
	monument = review.get_node("MeridianNexusStage6")
	visual = monument.get_node("Model")
	_check(monument.global_transform.is_equal_approx(Transform3D.IDENTITY), "central placement")
	_check(not review.has_node("Monument") and not review.has_node("Context/Armillary") and not review.has_node("Displays") and review.get_node("Context/CompassMosaic").is_visible_in_tree(), "no legacy assembly or displays; mosaic preserved")
	_check(review.get_stair().global_position.is_equal_approx(Vector3(0, 0, -9.65)), "north stair")
	_geometry()
	await _place_player(Vector3(0, 1.01, 2.8))
	for p in [Vector2(-2.8, 0), Vector2(0, -2.8), Vector2(2.8, 0), Vector2(0, 2.8)]:
		var leg := await _walk_to(p, 0.0)
		_check(leg.arrived and leg.on_floor, "walk to " + str(p))
	_check(player.aimed_slot == null and player.aimed_item == null, "no sorting target")
	await _place_player(Vector3(0, 1.01, -5))
	for p in [Vector2(0, -8.6), Vector2(0, -13.3), Vector2(2.7, -13.3), Vector2(2.7, -8.5), Vector2(2.7, -13.3), Vector2(0, -13.3), Vector2(0, -8.6)]:
		var floor_y := 0.0 if p.x == 0 and p.y > -9 else -3.0
		var leg := await _walk_to(p, floor_y)
		_check(leg.arrived and leg.on_floor and absf(player.position.y - floor_y - 1) < 0.12, "crypt route " + str(p))
	await _place_player(Vector3(9, 1.01, -2.4))
	var up := await _walk_to(Vector2(9, -9.1), 3.125)
	var down := await _walk_to(Vector2(9, -2.4), 0.0)
	_check(up.arrived and up.max_y > 4 and down.arrived and down.on_floor, "gallery round trip")
	print("STAGE6 ", "FAIL" if failures else "PASS", " checks=", checks, " failed=", failures)
	quit(1 if failures else 0)
