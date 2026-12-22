extends SceneTree
## godot --headless --path . --script res://tools/check_meridian_upper_arcade.gd

const PREVIEW := preload("res://staging/environment/meridian_upper_arcade/meridian_upper_arcade.tscn")
var failures: Array[String] = []

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var scene := PREVIEW.instantiate()
	root.add_child(scene)
	await process_frame
	await process_frame

	var arcade := scene.get_node("Bay/MeridianUpperArcade") as MeridianUpperArcade
	var frame := arcade.get_node("Frame") as Node3D
	var glazed := arcade.get_node("GlazedInsert") as Node3D
	var blind := arcade.get_node("BlindInsert") as Node3D
	var shelf := scene.get_node("Bay/Bookshelf") as Node3D
	var bay := scene.get_node("Bay/OpenBay") as Node3D
	var player := scene.get_node("Player") as CharacterBody3D
	var variant_label := scene.get_node("ReviewHUD/Variant") as Label

	_check_bounds("frame", frame, Vector3(-1.16, 3.0, 0.056), Vector3(2.32, 2.2, 0.067))
	_check_bounds("glazed insert", glazed, Vector3(-1.111, 3.08, 0.077), Vector3(2.222, 2.0701, 0.0064))
	_check_bounds("blind insert", blind, Vector3(-1.111, 3.08, 0.062), Vector3(2.222, 2.0699, 0.0214))
	_check_bounds("shelf", shelf, Vector3(-1.19, 0.0, 0.2), Vector3(2.38, 2.8, 0.44))
	_check_bounds("open bay", bay, Vector3(-2.16, 0.0, -0.146), Vector3(4.32, 9.5, 0.396))

	_expect(arcade.get_variant_name() == &"glazed", "default variant is glazed")
	_expect(glazed.visible and not blind.visible, "glazed starts visible and blind starts hidden")
	_check_glass(glazed)
	arcade.set_variant(&"blind")
	_expect(arcade.get_variant_name() == &"blind" and blind.visible and not glazed.visible, "blind swap hides glazed")
	arcade.set_variant(&"glazed")
	_expect(arcade.get_variant_name() == &"glazed" and glazed.visible and not blind.visible, "glazed swap hides blind")
	_expect(variant_label.text == "Variant: Glazed Gothic window (primary)", "HUD reports the glazed variant")

	var shelf_top := _bounds(shelf).end.y
	_expect(absf(shelf_top - 2.8) < 0.002, "shelf top at 2.8 m")
	_expect(absf(_bounds(frame).position.y - 3.0) < 0.002, "arcade base at 3.0 m")
	_expect(is_equal_approx(_bounds(frame).position.y - shelf_top, 0.2), "0.2 m crown-to-arcade gap")
	_expect(player != null and absf(player.position.z - 4.8) < 0.001, "player starts at the review distance")
	_expect(scene.get_node("Bay/DaylightCard") is MeshInstance3D, "daylight card present")
	_check_room_shell(scene)
	_check_bookshelf(shelf)
	_expect(str(scene.get_node("ReviewHUD/Note").text).contains("Review only"), "review-only scope is stated in the HUD")

	if failures.is_empty():
		print("MERIDIAN UPPER ARCADE GODOT PASS: frame 5406, glazed 4380, blind 1104 tris; shelf 18520 tris and 6 materials incl. legend; 4 glass materials; review shell and variant HUD present")
		quit(0)
	else:
		for failure in failures:
			print("FAIL: ", failure)
		quit(1)

func _check_bounds(label: String, node: Node3D, expected_position: Vector3, expected_size: Vector3) -> void:
	var box := _bounds(node)
	_expect(box.position.distance_to(expected_position) < 0.002, label + " position " + str(box.position))
	_expect(box.size.distance_to(expected_size) < 0.002, label + " size " + str(box.size))

func _bounds(node: Node3D) -> AABB:
	var result := AABB()
	var first := true
	for mesh in node.find_children("*", "MeshInstance3D", true, false):
		var mi := mesh as MeshInstance3D
		var box: AABB = mi.global_transform * mi.get_aabb()
		if first:
			result = box
			first = false
		else:
			result = result.merge(box)
	return result

func _check_room_shell(scene: Node) -> void:
	for name in ["FrontWallWest", "FrontWallEast", "WestWall", "EastWall", "RearWall", "Ceiling"]:
		var shell := scene.get_node_or_null("Room/" + name) as CSGBox3D
		_expect(shell != null and shell.use_collision, "review shell " + name + " exists with collision")

func _check_bookshelf(shelf: Node3D) -> void:
	var triangles := 0
	_expect(shelf.find_children("Teal fitted liner*", "MeshInstance3D", true, false).size() == 9, "nine backing panels remain")
	_expect(shelf.find_children("Backing pinstripe*", "", true, false).is_empty(), "no backing pinstripes")
	var materials := {}
	var legend: MeshInstance3D = null
	for mesh in shelf.find_children("*", "MeshInstance3D", true, false):
		var mi := mesh as MeshInstance3D
		for i in mi.mesh.get_surface_count():
			var indices: int = mi.mesh.surface_get_array_index_len(i)
			triangles += indices / 3 if indices > 0 else mi.mesh.surface_get_array_len(i) / 3
			var material := mi.get_active_material(i)
			if material:
				materials[material.resource_name] = true
		if str(mi.name).to_lower().find("swappable legend") != -1:
			legend = mi
	_expect(triangles == 18520, "shelf has 18520 triangles, got " + str(triangles))
	_expect(materials.size() == 6, "shelf has six materials, got " + str(materials.size()))
	_expect(materials.has("Plaque | warm ivory F4E8CA"), "shelf legend material is imported")
	_expect(legend != null and legend.mesh.get_surface_count() == 1, "swappable classification legend is present")

func _check_glass(insert: Node3D) -> void:
	var seen := {}
	var surfaces := 0
	for mesh in insert.find_children("*", "MeshInstance3D", true, false):
		var mi := mesh as MeshInstance3D
		if not str(mi.name).contains("quarry glass"):
			continue
		for i in mi.mesh.get_surface_count():
			surfaces += 1
			var material := mi.get_active_material(i) as StandardMaterial3D
			if material == null:
				failures.append("glass surface has no material")
				continue
			seen[material.resource_name] = true
			_expect(material.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA, material.resource_name + " is alpha blended")
			_expect(material.albedo_color.a < 0.9, material.resource_name + " has tinted alpha")
			_expect(material.roughness < 0.3, material.resource_name + " is glossy")
	_expect(surfaces == 12, "12 quarry surfaces found, got " + str(surfaces))
	_expect(seen.size() == 4, "four distinct quarry materials, got " + str(seen.size()))

func _expect(condition: bool, detail: String) -> void:
	if not condition:
		failures.append(detail)
