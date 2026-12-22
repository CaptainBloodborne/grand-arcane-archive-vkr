extends SceneTree
## Stage 4 Grand Hall integration verification.
##
##   godot --headless --fixed-fps 60 --path . --script res://tools/check_meridian_nexus_stage4.gd
##
## Isolated review only. The approved Stage 3.1 GLB, production scenes, sorting
## gameplay and global lighting are not modified by this check.

const REVIEW_SCENE := "res://staging/environment/nexus/meridian_nexus_stage4_review.tscn"
const STAGE3_MANIFEST := "res://docs/reviews/environment/stage3/export_manifest.json"
const GLB_PATH := "res://staging/environment/nexus/stage3/meridian_nexus_stage3.glb"

const EXPECTED_TRIANGLES := 90_816
const EXPECTED_SURFACES := 43
const EXPECTED_MESHES := 41
const EXPECTED_MONUMENT_SIZE := Vector3(3.500031, 5.04, 3.500031)
const DECK_UNDERSIDE := 2.875
const PORTAL_HEADROOM := 0.25
const SHAFT_CENTER_Z := -11.25
const SHAFT_HALF_WIDTH := 1.7
const SHAFT_LENGTH := 3.2

var review: Node3D
var hall: Node3D
var monument: Node3D
var visual: Node3D
var context: Node3D
var player: CharacterBody3D
var failures := 0
var checks := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, msg: String) -> bool:
	checks += 1
	print(("ok   " if ok else "FAIL "), msg)
	if not ok:
		failures += 1
	return ok


func _stop() -> void:
	for action in [&"move_forward", &"move_back", &"move_left", &"move_right"]:
		Input.action_release(action)


func _place_player(pos: Vector3, yaw_rad := 0.0) -> void:
	_stop()
	player.global_position = pos
	player.velocity = Vector3.ZERO
	player.rotation = Vector3(0.0, yaw_rad, 0.0)
	player.get_node("Camera3D").rotation = Vector3.ZERO
	for _i in 10:
		await physics_frame


func _walk_to(target: Vector2, floor_y: float, max_ticks := 360) -> Dictionary:
	var min_y := INF
	var max_y := -INF
	var arrived := false
	for _tick in max_ticks:
		var delta := target - Vector2(player.global_position.x, player.global_position.z)
		_stop()
		if delta.length() < 0.12:
			arrived = true
			break
		if absf(delta.x) > 0.04:
			Input.action_press(&"move_right" if delta.x > 0.0 else &"move_left")
		if absf(delta.y) > 0.04:
			Input.action_press(&"move_back" if delta.y > 0.0 else &"move_forward")
		await physics_frame
		min_y = minf(min_y, player.global_position.y)
		max_y = maxf(max_y, player.global_position.y)
	_stop()
	for _i in 4:
		await physics_frame
	var dist := Vector2(player.global_position.x, player.global_position.z).distance_to(target)
	return {
		"arrived": arrived or (dist < 0.18 and absf(player.global_position.y - (floor_y + 1.0)) < 0.12),
		"pos": player.global_position,
		"dist": dist,
		"min_y": min_y,
		"max_y": max_y,
		"on_floor": player.is_on_floor(),
	}


func _mesh_aabb(root_node: Node, visible_only := false) -> AABB:
	var result := AABB()
	var has_box := false
	var meshes: Array[Node] = []
	if root_node is MeshInstance3D:
		meshes.append(root_node)
	meshes.append_array(root_node.find_children("*", "MeshInstance3D", true, false))
	for node in meshes:
		var mi := node as MeshInstance3D
		if mi.mesh == null:
			continue
		if visible_only and not mi.is_visible_in_tree():
			continue
		var local_box := mi.mesh.get_aabb()
		var xf := mi.global_transform
		for corner_idx in 8:
			var c := Vector3(
				local_box.position.x + (local_box.size.x if (corner_idx & 1) != 0 else 0.0),
				local_box.position.y + (local_box.size.y if (corner_idx & 2) != 0 else 0.0),
				local_box.position.z + (local_box.size.z if (corner_idx & 4) != 0 else 0.0)
			)
			var wc := xf * c
			if not has_box:
				result = AABB(wc, Vector3.ZERO)
				has_box = true
			else:
				result = result.expand(wc)
	return result


func _box_aabb(box: CSGBox3D) -> AABB:
	return AABB(box.global_position - box.size * 0.5, box.size)


func _overlap_volume(a: AABB, b: AABB) -> float:
	var lo := Vector3(maxf(a.position.x, b.position.x), maxf(a.position.y, b.position.y), maxf(a.position.z, b.position.z))
	var hi := Vector3(minf(a.end.x, b.end.x), minf(a.end.y, b.end.y), minf(a.end.z, b.end.z))
	var d := hi - lo
	if d.x <= 0.0001 or d.y <= 0.0001 or d.z <= 0.0001:
		return 0.0
	return d.x * d.y * d.z


func _rect_gap_xz(a: AABB, b: AABB) -> float:
	var dx := maxf(0.0, maxf(a.position.x - b.end.x, b.position.x - a.end.x))
	var dz := maxf(0.0, maxf(a.position.z - b.end.z, b.position.z - a.end.z))
	return Vector2(dx, dz).length()


func _ray(from: Vector3, to: Vector3) -> Dictionary:
	var q := PhysicsRayQueryParameters3D.create(from, to)
	q.exclude = [player.get_rid()]
	return player.get_world_3d().direct_space_state.intersect_ray(q)


func _ray_down(x: float, z: float, from_y := 2.5, to_y := -4.0) -> Dictionary:
	return _ray(Vector3(x, from_y, z), Vector3(x, to_y, z))


func _sha256_file(path: String) -> String:
	if not FileAccess.file_exists(path):
		return ""
	var data := FileAccess.get_file_as_bytes(path)
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(data)
	return ctx.finish().hex_encode()


func _approx(a: Vector3, b: Vector3, eps := 0.001) -> bool:
	return absf(a.x - b.x) <= eps and absf(a.y - b.y) <= eps and absf(a.z - b.z) <= eps


func _run() -> void:
	seed(5331)
	review = load(REVIEW_SCENE).instantiate()
	root.add_child(review)
	current_scene = review
	hall = review.get_node("Hall")
	monument = review.get_node("Monument")
	visual = monument.get_node("Visual")
	context = review.get_node("Context")
	player = hall.get_node("Player")
	for _i in 25:
		await physics_frame

	# 1. Isolation and approved-asset preservation.
	_check(String(review.name) == "MeridianNexusStage4Review", "review root is the isolated Stage 4 scene")
	_check(review.get_node_or_null("Hall/Table") == null, "receiving desk removed before startup")
	_check(review.get_node_or_null("Displays") == null, "no temporary Stage 3 display group is instanced")
	_check(review.get_node_or_null("Stage3Pillars") == null and review.get_node_or_null("Pillars") == null, "no temporary review pillars are present")
	_check(review.get_node_or_null("Monument") != null and review.get_node_or_null("Context") != null, "approved monument and preserved floor context are present")
	_check(monument.global_position.is_zero_approx() and monument.rotation.is_zero_approx() and monument.scale.is_equal_approx(Vector3.ONE), "monument stays at the authored hall origin with identity rotation")
	_check(review.get_node_or_null("PedestalCollision") is StaticBody3D, "simplified monument collision body is present")

	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(STAGE3_MANIFEST))
	_check(not manifest.is_empty(), "Stage 3 baseline manifest is readable")
	if not manifest.is_empty():
		_check(_sha256_file(GLB_PATH) == manifest["export"]["sha256"], "approved Stage 3.1 GLB hash is byte-identical to the baseline manifest")
		_check(manifest["export"]["triangle_count"] == EXPECTED_TRIANGLES and manifest["export"]["primitive_count"] == EXPECTED_SURFACES, "baseline manifest still records 90,816 triangles / 43 surfaces")

	var meshes: Array[Node] = visual.find_children("*", "MeshInstance3D", true, false)
	var triangles := 0
	var surfaces := 0
	var missing_overrides := 0
	var materials := {}
	for n in meshes:
		var mi := n as MeshInstance3D
		triangles += mi.mesh.get_faces().size() / 3
		for s in mi.mesh.get_surface_count():
			surfaces += 1
			var m := mi.get_surface_override_material(s)
			if m == null:
				missing_overrides += 1
			else:
				materials[m.resource_name] = true
	_check(meshes.size() == EXPECTED_MESHES, "GLB still contains exactly 41 meshes")
	_check(triangles == EXPECTED_TRIANGLES, "GLB triangle count is still 90,816 (got %d)" % triangles)
	_check(surfaces == EXPECTED_SURFACES and missing_overrides == 0, "all 43 surfaces still receive explicit material overrides")
	_check(materials.size() == 7, "GLB still resolves seven Stage 3 materials")
	var visual_box := _mesh_aabb(visual)
	print("STAGE4 MONUMENT bounds=%s" % visual_box)
	_check(_approx(visual_box.size, EXPECTED_MONUMENT_SIZE, 0.0001), "production envelope is still 3.500031 x 5.040 x 3.500031 m")
	_check(is_zero_approx(visual_box.position.y), "production envelope still starts on the hall floor")
	_check(visual.find_children("*", "CollisionObject3D", true, false).is_empty(), "the GLB visual hierarchy still contains no physics bodies")
	_check(visual.find_children("*", "Camera3D", true, false).is_empty() and visual.find_children("*", "Light3D", true, false).is_empty(), "the GLB still contains no cameras or lights")
	var monument_shelves := 0
	for n in get_nodes_in_group("shelf"):
		if monument.is_ancestor_of(n):
			monument_shelves += 1
	_check(monument_shelves == 0, "monument still adds zero sorting shelves")

	# 2. Hall baseline and preserved wooden stair.
	var west_wall := hall.get_node("GrandHall/WestWall") as CSGBox3D
	var east_wall := hall.get_node("GrandHall/EastWall") as CSGBox3D
	var south_wall := hall.get_node("GrandHall/SouthWall") as CSGBox3D
	var north_wall := hall.get_node("GrandHall/NorthWall") as CSGBox3D
	var ceiling := hall.get_node("GrandHall/Ceiling") as CSGBox3D
	var deck := hall.get_node("Balcony/Deck") as CSGBox3D
	var hall_w := (east_wall.global_position.x - east_wall.size.x * 0.5) - (west_wall.global_position.x + west_wall.size.x * 0.5)
	var hall_d := (south_wall.global_position.z - south_wall.size.z * 0.5) - (north_wall.global_position.z + north_wall.size.z * 0.5)
	var gallery_top := deck.global_position.y + deck.size.y * 0.5
	var deck_underside := deck.global_position.y - deck.size.y * 0.5
	print("STAGE4 HALL %.3f x %.3f x %.3f; gallery_top=%.3f underside=%.3f" % [hall_w, hall_d, ceiling.global_position.y - ceiling.size.y * 0.5, gallery_top, deck_underside])
	_check(is_equal_approx(hall_w, 28.0) and is_equal_approx(hall_d, 26.0), "hall interior remains 28 x 26 m")
	_check(is_equal_approx(ceiling.global_position.y - ceiling.size.y * 0.5, 9.5), "ceiling soffit remains 9.5 m")
	_check(is_equal_approx(gallery_top, 3.125), "gallery deck top remains +3.125 m")
	_check(is_equal_approx(deck_underside, DECK_UNDERSIDE), "gallery deck underside remains +2.875 m")
	var wood_stair := hall.get_node_or_null("Balcony/WoodStair") as StaticBody3D
	_check(wood_stair != null, "WoodStair is preserved")
	if wood_stair != null:
		_check(_approx(wood_stair.global_position, Vector3(9.0, 0.0, -3.5)), "WoodStair root remains (9, 0, -3.5)")
		_check(wood_stair.get_node_or_null("CollisionShape3D") != null, "WoodStair keeps its ramp collision")
		var wood_steps := wood_stair.get_node_or_null("Steps") as Node3D
		_check(wood_steps != null and is_equal_approx(wood_steps.scale.x, 2.142857), "WoodStair keeps its 3.0 m visible flight width")

	# 3. Replaced floor and intact old entry.
	var north_floor := hall.get_node("GrandHall/NorthFloor") as CSGBox3D
	_check(not north_floor.visible and not north_floor.use_collision, "original NorthFloor is hidden with collision disabled")
	var floor_root := review.get_node("Stage4Architecture/Floor")
	var floor_west := floor_root.get_node("NorthFloorWest") as CSGBox3D
	var floor_east := floor_root.get_node("NorthFloorEast") as CSGBox3D
	var floor_south := floor_root.get_node("NorthFloorSouth") as CSGBox3D
	var old_patch := floor_root.get_node("OldStairPatch") as CSGBox3D
	var fw := _box_aabb(floor_west)
	var fe := _box_aabb(floor_east)
	var fs := _box_aabb(floor_south)
	var op := _box_aabb(old_patch)
	print("STAGE4 FLOOR west=%s east=%s south=%s patch=%s" % [fw, fe, fs, op])
	_check(is_equal_approx(fw.position.x, -14.0) and is_equal_approx(fw.end.x, -1.7) and is_equal_approx(fw.position.z, -13.0) and is_equal_approx(fw.end.z, 0.8), "west floor slab covers X -14..-1.7, Z -13.0..0.8")
	_check(is_equal_approx(fe.position.x, 1.7) and is_equal_approx(fe.end.x, 14.0) and is_equal_approx(fe.position.z, -13.0) and is_equal_approx(fe.end.z, 0.8), "east floor slab covers X 1.7..14, Z -13.0..0.8")
	_check(is_equal_approx(fs.position.x, -1.7) and is_equal_approx(fs.end.x, 1.7) and is_equal_approx(fs.position.z, -9.85) and is_equal_approx(fs.end.z, 0.8), "south floor strip leaves the stair void at Z -9.85..-13.0")
	_check(is_equal_approx(op.position.x, 4.187794) and is_equal_approx(op.end.x, 7.590136) and is_equal_approx(op.position.z, 0.8) and is_equal_approx(op.end.z, 4.0), "old StoneStair floor slot is patched to the original edge coordinates")
	_check(floor_west.use_collision and floor_east.use_collision and floor_south.use_collision and old_patch.use_collision, "all replacement floor slabs carry collision")

	# Floor samples in the clear opening must not hit the hall floor.
	var opening_hits := 0
	for p in [Vector2(0.0, -10.2), Vector2(0.0, -11.4), Vector2(0.0, -12.6), Vector2(-1.2, -11.0), Vector2(1.2, -12.0)]:
		var hit := _ray_down(p.x, p.y)
		if not hit.is_empty() and hit.position.y > -0.02:
			opening_hits += 1
		print("STAGE4 OPENING ray (%.2f, %.2f) -> %s" % [p.x, p.y, "none" if hit.is_empty() else "y=%.3f %s" % [hit.position.y, hit.collider.name]])
	_check(opening_hits == 0, "no hall-floor collision remains inside the 3.4 x 3.15 m stair opening")
	for p in [Vector2(-4.0, -6.0), Vector2(4.0, -6.0), Vector2(0.0, -5.0), Vector2(0.0, -8.5), Vector2(0.0, 2.0), Vector2(5.9, 2.4)]:
		var hit := _ray_down(p.x, p.y)
		_check(not hit.is_empty() and absf(hit.position.y) < 0.03, "hall floor collision remains at (%.1f, %.1f), hit=%s" % [p.x, p.y, "none" if hit.is_empty() else "%.3f %s" % [hit.position.y, hit.collider.name]])

	var entry_seal := review.get_node("Stage4Architecture/CryptShell/OldEntrySeal") as CSGBox3D
	var seal_aabb := _box_aabb(entry_seal)
	_check(is_equal_approx(seal_aabb.position.x, 4.1940435) and is_equal_approx(seal_aabb.end.x, 7.6022105), "old crypt entry seal spans the exact former doorway X range")
	var seal_hit := _ray(Vector3(5.9, -2.0, 1.5), Vector3(5.9, -2.0, 0.3))
	_check(not seal_hit.is_empty() and String(seal_hit.collider.name) == "OldEntrySeal", "old crypt entry is physically sealed at Z 0.8..1.0")

	# 4. Crypt west-wall jog and rebuilt north wall with doorway.
	var crypt_west := hall.get_node("Crypt/WestWall") as CSGBox3D
	var crypt_back := hall.get_node("Crypt/BackWall") as CSGBox3D
	_check(not crypt_west.visible and not crypt_west.use_collision, "original crypt WestWall is hidden with collision disabled")
	_check(not crypt_back.visible and not crypt_back.use_collision, "original crypt BackWall is hidden with collision disabled")
	var shell := review.get_node("Stage4Architecture/CryptShell")
	var west_south := _box_aabb(shell.get_node("WestWallSouth") as CSGBox3D)
	var west_return := _box_aabb(shell.get_node("WestWallReturn") as CSGBox3D)
	var back_east := _box_aabb(shell.get_node("BackWallEast") as CSGBox3D)
	var back_header := _box_aabb(shell.get_node("BackWallHeader") as CSGBox3D)
	print("STAGE4 CRYPT west_south=%s west_return=%s back_east=%s header=%s" % [west_south, west_return, back_east, back_header])
	_check(is_equal_approx(west_south.position.x, -1.3) and is_equal_approx(west_south.end.x, -1.1) and is_equal_approx(west_south.position.z, -9.65) and is_equal_approx(west_south.end.z, 0.8), "crypt west wall keeps its original line south of Z -9.65")
	_check(is_equal_approx(west_return.position.x, -1.6) and is_equal_approx(west_return.end.x, -1.1) and is_equal_approx(west_return.position.z, -9.75) and is_equal_approx(west_return.end.z, -9.55), "west wall returns to the stair shaft at Z -9.65")
	_check(is_equal_approx(back_east.position.x, 3.3) and is_equal_approx(back_east.end.x, 13.1) and is_equal_approx(back_east.position.z, -11.4) and is_equal_approx(back_east.end.z, -11.2), "east crypt back wall spans X 3.3..13.1 at Z -11.3")
	_check(is_equal_approx(back_header.position.x, 1.7) and is_equal_approx(back_header.end.x, 3.3) and is_equal_approx(back_header.position.y, -0.6) and is_equal_approx(back_header.end.y, -0.2), "doorway header spans X 1.7..3.3 with a 2.4 m clear opening")
	_check((shell.get_node("BackWallEast") as CSGBox3D).use_collision and (shell.get_node("BackWallHeader") as CSGBox3D).use_collision and (shell.get_node("WestWallSouth") as CSGBox3D).use_collision and (shell.get_node("WestWallReturn") as CSGBox3D).use_collision, "replacement crypt shell carries collision")

	var doorway_clear := _ray(Vector3(2.5, -2.0, -10.5), Vector3(2.5, -2.0, -13.0))
	_check(doorway_clear.is_empty(), "1.6 m crypt doorway is clear between landing and chamber")
	var back_hit := _ray(Vector3(5.0, -2.0, -10.5), Vector3(5.0, -2.0, -12.0))
	_check(not back_hit.is_empty() and String(back_hit.collider.name) == "BackWallEast", "rebuilt back wall closes the crypt east of the doorway")
	var jog_hit := _ray(Vector3(-0.5, -2.0, -9.0), Vector3(-2.0, -2.0, -9.0))
	_check(not jog_hit.is_empty() and String(jog_hit.collider.name) == "WestWallSouth", "jogged west wall closes the crypt south of the stair bay")
	var shaft_west_hit := _ray(Vector3(-0.5, -2.0, -10.0), Vector3(-2.0, -2.0, -10.0))
	_check(not shaft_west_hit.is_empty() and absf(shaft_west_hit.position.x - (-1.5)) < 0.03, "stair west shaft wall becomes the local crypt boundary north of Z -9.65")

	# 5. L-shaped basement landing.
	var link := review.get_node("Stage4Architecture/StairLink")
	var landing := _box_aabb(link.get_node("LandingFloor") as CSGBox3D)
	var link_north := _box_aabb(link.get_node("LandingNorthWall") as CSGBox3D)
	var link_west := _box_aabb(link.get_node("LandingWestWall") as CSGBox3D)
	var link_east := _box_aabb(link.get_node("LandingEastWall") as CSGBox3D)
	var canopy := _box_aabb(link.get_node("LandingCanopy") as CSGBox3D)
	print("STAGE4 LANDING floor=%s north=%s west=%s east=%s canopy=%s" % [landing, link_north, link_west, link_east, canopy])
	_check(is_equal_approx(landing.position.x, -1.7) and is_equal_approx(landing.end.x, 3.5) and is_equal_approx(landing.position.z, -14.5) and is_equal_approx(landing.end.z, -11.2), "landing floor is 5.2 x 3.3 m at X -1.7..3.5, Z -14.5..-11.2")
	_check(is_equal_approx(landing.position.y, -3.2) and is_equal_approx(landing.end.y, -3.0), "landing floor top is flush with the crypt floor at Y -3.0")
	_check(is_equal_approx(link_north.position.z, -14.6) and is_equal_approx(link_north.end.z, -14.4), "landing north wall closes the shaft at Z -14.5")
	_check(is_equal_approx(link_east.position.x, 3.3) and is_equal_approx(link_east.end.x, 3.5), "landing east wall forms the outside of the turn")
	_check((link.get_node("LandingNorthWall") as CSGBox3D).use_collision and (link.get_node("LandingWestWall") as CSGBox3D).use_collision and (link.get_node("LandingEastWall") as CSGBox3D).use_collision, "landing walls carry collision")
	_check(is_equal_approx(canopy.position.y, -0.2) and is_equal_approx(canopy.end.y, 0.0), "landing canopy sits below the hall floor at Y -0.2..0")
	var landing_floor_hit := _ray_down(1.0, -13.5, -1.0, -3.5)
	_check(not landing_floor_hit.is_empty() and absf(landing_floor_hit.position.y - (-3.0)) < 0.03, "landing floor collision is at Y -3.0")
	var canopy_hit := _ray(Vector3(1.0, -1.5, -13.7), Vector3(1.0, 0.5, -13.7))
	_check(not canopy_hit.is_empty() and absf(canopy_hit.position.y - (-0.2)) < 0.03, "landing canopy closes the shaft below the hall")
	var landing_light := link.get_node_or_null("LandingLight") as OmniLight3D
	_check(landing_light != null and landing_light.light_color.r > landing_light.light_color.b and landing_light.light_energy > 0.0, "one local warm landing light keeps the basement route readable")
	var stair_fill := link.get_node_or_null("StairFillLight") as OmniLight3D
	_check(stair_fill != null and stair_fill.light_color.r > stair_fill.light_color.b and stair_fill.light_energy > 0.0 and stair_fill.omni_range <= 5.0, "one local warm stair fill light keeps the flight readable without changing global lighting")

	# 6. Relocated stair geometry and gallery clearance.
	var stair := hall.get_node("Crypt/StoneStair") as StaticBody3D
	_check(stair != null, "StoneStair remains the production stair assembly")
	_check(_approx(stair.global_position, Vector3(0.0, 0.0, -9.65)) and stair.rotation.is_zero_approx(), "StoneStair root is exactly (0, 0, -9.65) with no rotation")
	var stair_box := _mesh_aabb(stair, true)
	var steps_box := _mesh_aabb(stair.get_node("Steps"), true)
	print("STAGE4 STAIR bounds=%s steps=%s" % [stair_box, steps_box])
	_check(_approx(steps_box.size, Vector3(3.0, 2.98, 3.05), 0.02), "visible steps keep the full 3.0 m width and 3.05 m run")
	_check(is_equal_approx(stair_box.end.y, 2.625), "lowered stair lintel top is Y 2.625 m")
	_check(is_equal_approx(DECK_UNDERSIDE - stair_box.end.y, PORTAL_HEADROOM), "stair portal clears the gallery underside by exactly 0.25 m")
	var shaft_l := stair.get_node("ShaftWallL") as MeshInstance3D
	var shaft_r := stair.get_node("ShaftWallR") as MeshInstance3D
	_check(absf(shaft_l.global_position.z - SHAFT_CENTER_Z) < 0.001 and absf(shaft_l.global_position.x + shaft_r.global_position.x) < 0.001, "shaft walls stay centred on the X 0 / Z -11.25 target")
	_check(absf((stair_box.position.x + stair_box.end.x) * 0.5) < 0.01, "visible stair assembly stays centred on X = 0")
	var shaft_walls_ok := true
	for path in ["ShaftWallL", "ShaftWallR"]:
		var wall := stair.get_node(path) as MeshInstance3D
		var wall_box := _mesh_aabb(wall)
		if not is_equal_approx(absf(wall.position.x), 1.6) or not is_equal_approx(wall_box.size.z, 3.2):
			shaft_walls_ok = false
	_check(shaft_walls_ok, "both 3.2 m shaft walls keep their X +/-1.6 positions")
	_check(stair.get_node("ParapetNorth") != null and not (stair.get_node("ParapetNorth") as Node3D).visible, "north parapet is hidden where the landing occupies the edge")
	var cap_north := stair.get_node("ParapetNorth/CapNorth") as Node3D
	_check(cap_north != null and not cap_north.is_visible_in_tree(), "north cap is hidden with the parapet")
	var north_guard := stair.get_node("NorthRimGuard") as CollisionShape3D
	_check(north_guard != null and north_guard.disabled, "north rim guard is disabled so the stair exits into the landing")
	var lintel := stair.get_node("ArchLintel") as MeshInstance3D
	var lintel_guard := stair.get_node("LintelGuard") as CollisionShape3D
	var post_l := stair.get_node("ArchPostL") as MeshInstance3D
	var post_guard_l := stair.get_node("ArchPostGuardL") as CollisionShape3D
	_check(is_equal_approx(lintel.position.y, 2.4) and is_equal_approx(lintel_guard.position.y, 2.4), "visual lintel and guard are lowered together to Y 2.4")
	_check(is_equal_approx(post_l.position.y, 1.2) and is_equal_approx(post_guard_l.position.y, 1.2), "visual arch posts and guards are lowered together to Y 1.2")
	var sign := stair.get_node("ArchLintel/Sign") as Label3D
	_check(sign != null and sign.text == "SEALED RELIQUARY", "stair sign still reads SEALED RELIQUARY")
	var station_labels := hall.get_node("Stations").find_children("*", "Label3D", true, false)
	review.set_clean_presentation(true)
	var labels_hidden := not station_labels.is_empty()
	for node in station_labels:
		labels_hidden = labels_hidden and not (node as Label3D).is_visible_in_tree()
	_check(labels_hidden, "clean presentation hides the gameplay station labels")
	_check(sign != null and sign.is_visible_in_tree(), "clean presentation keeps the stair sign visible")
	review.set_clean_presentation(false)
	var labels_restored := true
	for node in station_labels:
		labels_restored = labels_restored and (node as Label3D).is_visible_in_tree()
	_check(labels_restored, "clean presentation restores the gameplay station labels")
	if sign != null:
		var sign_top := (sign.global_transform * sign.get_aabb()).end.y
		_check(sign_top < DECK_UNDERSIDE, "stair sign stays below the gallery underside (top %.3f < %.3f)" % [sign_top, DECK_UNDERSIDE])
	var ramp := stair.get_node("CollisionShape3D") as CollisionShape3D
	var ramp_shape := ramp.shape as ConvexPolygonShape3D
	var ramp_width := 0.0
	for p in ramp_shape.points:
		ramp_width = maxf(ramp_width, absf(p.x))
	_check(is_equal_approx(ramp_width, 1.5), "stair ramp collision keeps the full 3.0 m width")

	var stair_vs_deck := _overlap_volume(stair_box, _box_aabb(deck))
	_check(stair_vs_deck == 0.0, "stair assembly does not intersect the gallery deck")
	var portal_gap := -stair_box.end.z + (-1.75)
	_check(portal_gap > 5.0, "stair portal stays %.2f m clear of the monument envelope" % portal_gap)
	var monument_rect := AABB(Vector3(-1.75, 0.0, -1.75), Vector3(3.5, 5.04, 3.5))
	var floor_overlap := 0.0
	for b in [fw, fe, fs, op]:
		floor_overlap = maxf(floor_overlap, _overlap_volume(b, monument_rect))
	_check(floor_overlap == 0.0, "replacement floor slabs do not cut into the monument envelope")
	var landing_to_vault := 2.4
	var vault := hall.get_node("Stations/Vault") as Node3D
	if vault != null:
		var vault_box := _mesh_aabb(vault)
		landing_to_vault = _rect_gap_xz(landing, vault_box)
		print("STAGE4 CLEARANCE landing_to_vault=%.3f m portal_to_monument=%.3f m" % [landing_to_vault, portal_gap])
		_check(landing_to_vault > 1.0, "landing east wall keeps more than 1 m clear of the Vault station")
	var wood_box := _mesh_aabb(wood_stair, true)
	_check(_overlap_volume(stair_box, wood_box) == 0.0, "relocated stone stair does not intersect the preserved wooden stair")

	# 7. Actual player routes: approach, descent, east turn, crypt doorway, return and ascent.
	await _place_player(Vector3(0.0, 1.01, -5.0), 0.0)
	var approach := await _walk_to(Vector2(0.0, -8.6), 0.0)
	print("STAGE4 ROUTE approach=%s pos=%s" % [approach.arrived, approach.pos])
	_check(approach.arrived and approach.on_floor and absf(approach.max_y - 1.0) < 0.08, "stair approach from the hall is unobstructed")

	await _place_player(Vector3(0.0, 1.01, -8.6), 0.0)
	var descent := await _walk_to(Vector2(0.0, -13.3), -3.0)
	print("STAGE4 ROUTE descent=%s pos=%s y=[%.3f, %.3f]" % [descent.arrived, descent.pos, descent.min_y, descent.max_y])
	_check(descent.arrived and descent.on_floor and descent.min_y < -1.9, "player descends the relocated stair to the landing")

	var turn_east := await _walk_to(Vector2(2.7, -13.3), -3.0)
	print("STAGE4 ROUTE east_turn=%s pos=%s" % [turn_east.arrived, turn_east.pos])
	_check(turn_east.arrived and turn_east.on_floor, "player turns east on the 3.3 m landing without a pinch")

	var into_crypt := await _walk_to(Vector2(2.7, -8.5), -3.0)
	print("STAGE4 ROUTE crypt=%s pos=%s" % [into_crypt.arrived, into_crypt.pos])
	_check(into_crypt.arrived and into_crypt.on_floor and into_crypt.min_y < -1.9, "player passes the new doorway into the crypt")

	var back_to_landing := await _walk_to(Vector2(2.7, -13.3), -3.0)
	_check(back_to_landing.arrived and back_to_landing.on_floor, "player returns from the crypt to the landing")
	var line_up := await _walk_to(Vector2(0.0, -13.3), -3.0)
	_check(line_up.arrived and line_up.on_floor, "player lines up with the stair bottom")
	var ascent := await _walk_to(Vector2(0.0, -8.6), 0.0)
	print("STAGE4 ROUTE ascent=%s pos=%s y=[%.3f, %.3f]" % [ascent.arrived, ascent.pos, ascent.min_y, ascent.max_y])
	_check(ascent.arrived and ascent.on_floor and ascent.max_y > 0.9, "player climbs the relocated stair back into the hall")

	# 8. 360-degree monument circulation and side clearances.
	await _place_player(Vector3(0.0, 1.01, 2.8), 0.0)
	var loop_w := await _walk_to(Vector2(-2.8, 0.0), 0.0)
	var loop_n := await _walk_to(Vector2(0.0, -2.8), 0.0)
	var loop_e := await _walk_to(Vector2(2.8, 0.0), 0.0)
	var loop_s := await _walk_to(Vector2(0.0, 2.8), 0.0)
	print("STAGE4 CIRCULATION loop=(%s,%s,%s,%s)" % [loop_w.arrived, loop_n.arrived, loop_e.arrived, loop_s.arrived])
	_check(loop_w.arrived and loop_n.arrived and loop_e.arrived and loop_s.arrived, "unobstructed 360-degree circulation around the monument at 2.8 m")
	for side in [-2.6, 2.6]:
		await _place_player(Vector3(side, 1.01, 2.5), 0.0)
		var close_pass := await _walk_to(Vector2(side, -2.5), 0.0)
		_check(close_pass.arrived and close_pass.on_floor, "close %.1f m lateral pass beside the monument is clear" % side)

	# 9. Preserved wooden stair functionality.
	await _place_player(Vector3(9.0, 1.01, -2.4), 0.0)
	var wood_up_ramp := await _walk_to(Vector2(9.0, -5.5), 1.5625)
	var wood_up := await _walk_to(Vector2(9.0, -9.1), 3.125)
	print("STAGE4 WOOD up_ramp=%s up=%s pos=%s" % [wood_up_ramp.arrived, wood_up.arrived, wood_up.pos])
	_check(wood_up_ramp.arrived and wood_up.arrived and wood_up.on_floor and wood_up.max_y > 4.0, "WoodStair still carries the player from hall to gallery")
	var wood_down := await _walk_to(Vector2(9.0, -2.4), 0.0)
	_check(wood_down.arrived and wood_down.on_floor and wood_down.min_y < 1.1, "WoodStair still carries the player back to the hall")

	# 10. Interaction isolation and final aggregate.
	await _place_player(Vector3(0.0, 1.01, 2.6), 0.0)
	player.get_node("Camera3D/InteractRay").force_raycast_update()
	await physics_frame
	_check(player.aimed_item == null and player.aimed_slot == null, "monument still does not trigger item or slot interaction")
	_check(player.get_node_or_null("Camera3D/InteractRay") is RayCast3D, "production interaction ray is preserved")

	_check(failures == 0, "all Stage 4 hall-integration assertions passed")
	print("MERIDIAN NEXUS STAGE 4 ", "PASS" if failures == 0 else "FAIL", " (", checks, " checks, ", failures, " failed)")
	quit(1 if failures else 0)
