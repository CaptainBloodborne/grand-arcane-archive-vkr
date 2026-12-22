extends SceneTree
## godot --headless --path . --script tests/check_shop_preview.gd
var failed := false
func check(condition: bool, message: String) -> void:
	if not condition:
		push_error(message)
		failed = true
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var packed := load("res://staging/environment/shop/magic_shop_corner.tscn") as PackedScene
	if packed == null:
		quit(1)
		return
	var scene := packed.instantiate()
	root.add_child(scene)
	current_scene = scene
	var player := scene.get_node("Player") as CharacterBody3D
	check(player.get_node("Camera3D").current, "Player camera must be current")
	check(scene.get_node("Lighting/WorldEnvironment").environment != null, "Missing environment")
	var globe := scene.get_node("Furniture/GlobeTable/OriginalCelestialGlobe/Model") as Node3D
	check(globe.scene_file_path == "res://staging/environment/shop/tripo/celestial_globe/ornate celestial globe 3d model.glb", "Must use original globe, not cleaned variant")
	var bb := AABB()
	var first := true
	for node in globe.find_children("*", "MeshInstance3D", true, false):
		var part: AABB = node.global_transform * node.get_aabb()
		bb = part if first else bb.merge(part)
		first = false
		check(node.material_override == null, "Original globe must retain materials")
	check(not first and abs(bb.size.y - .45) < .001, "Globe must be 45 cm tall")
	check(abs(bb.position.y - .88) < .002, "Globe must rest on tabletop")
	for frame in range(90):
		await physics_frame
	check(player.is_on_floor(), "Player must land on preview floor")
	check(abs(player.position.y - 1.0) < .1, "Unexpected player resting height")
	# Simple ray proves solid furniture exists ahead of player-height approaches.
	var physics := player.get_world_3d().direct_space_state
	var ray := PhysicsRayQueryParameters3D.create(Vector3(-1.35,1.3,0), Vector3(-1.35,1.3,-3.4),1)
	check(not physics.intersect_ray(ray).is_empty(), "Cabinet collision missing")
	print("Shop preview checks: ", "FAIL" if failed else "PASS")
	quit(1 if failed else 0)
