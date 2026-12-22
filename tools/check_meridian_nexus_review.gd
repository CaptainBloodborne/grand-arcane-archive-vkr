extends SceneTree
## godot --headless --fixed-fps 60 --path . --script res://tools/check_meridian_nexus_review.gd
## Measures hall dimensions, monument bounds, clearances, and first-person A/B circulation
## (with and without the ±3 m display pedestals) using the existing Player controller.

const REVIEW_SCENE := "res://staging/environment/nexus/meridian_nexus_review.tscn"

var review: Node3D
var hall: Node3D
var nexus: Node3D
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


func _walk_to(target: Vector2, floor_y: float, max_ticks := 300) -> Dictionary:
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


func _mesh_aabb(root_node: Node) -> AABB:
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


func _csg_world_aabb(box: CSGBox3D) -> AABB:
	var half := box.size * 0.5
	return AABB(box.global_position - half, box.size)


func _rect_gap_xz(a: AABB, b: AABB) -> float:
	var dx := maxf(0.0, maxf(a.position.x - (b.position.x + b.size.x), b.position.x - (a.position.x + a.size.x)))
	var dz := maxf(0.0, maxf(a.position.z - (b.position.z + b.size.z), b.position.z - (a.position.z + a.size.z)))
	return Vector2(dx, dz).length()


func _octagon_to_rect_gap_xz(radius_v: float, rect: AABB) -> float:
	# Exact minimum distance in XZ between regular vertex-aligned octagon (radius_v) and axis-aligned rect.
	var verts := PackedVector2Array()
	for i in 8:
		var ang := i * PI * 0.25
		verts.append(Vector2(cos(ang), sin(ang)) * radius_v)
	var min_d := INF
	var rmin := Vector2(rect.position.x, rect.position.z)
	var rmax := Vector2(rect.position.x + rect.size.x, rect.position.z + rect.size.z)
	for i in 8:
		var a := verts[i]
		var b := verts[(i + 1) % 8]
		for s in 101:
			var p := a.lerp(b, float(s) / 100.0)
			var clamped := Vector2(clampf(p.x, rmin.x, rmax.x), clampf(p.y, rmin.y, rmax.y))
			min_d = minf(min_d, p.distance_to(clamped))
	return min_d


func _circle_to_rect_gap_xz(radius: float, rect: AABB) -> float:
	var rmin := Vector2(rect.position.x, rect.position.z)
	var rmax := Vector2(rect.position.x + rect.size.x, rect.position.z + rect.size.z)
	var clamped := Vector2(clampf(0.0, rmin.x, rmax.x), clampf(0.0, rmin.y, rmax.y))
	return maxf(0.0, clamped.length() - radius)


func _ray_clear(from: Vector3, to: Vector3, exclude: Array[RID] = []) -> Dictionary:
	var q := PhysicsRayQueryParameters3D.create(from, to)
	q.exclude = exclude
	var hit := player.get_world_3d().direct_space_state.intersect_ray(q)
	return hit


func _run() -> void:
	seed(5331)
	review = load(REVIEW_SCENE).instantiate()
	root.add_child(review)
	current_scene = review
	hall = review.get_node("Hall")
	nexus = review.get_node("MeridianNexus")
	player = hall.get_node("Player")
	for _i in 20:
		await physics_frame

	# 1. Verify production sandbox hall dimensions and table removal
	_check(hall.get_node_or_null("Table") == null, "sandbox receiving desk and armillary removed in review")
	var west_wall := hall.get_node("GrandHall/WestWall") as CSGBox3D
	var east_wall := hall.get_node("GrandHall/EastWall") as CSGBox3D
	var north_wall := hall.get_node("GrandHall/NorthWall") as CSGBox3D
	var south_wall := hall.get_node("GrandHall/SouthWall") as CSGBox3D
	var ceiling := hall.get_node("GrandHall/Ceiling") as CSGBox3D
	var deck := hall.get_node("Balcony/Deck") as CSGBox3D

	var hall_w := (east_wall.global_position.x - east_wall.size.x * 0.5) - (west_wall.global_position.x + west_wall.size.x * 0.5)
	var hall_d := (south_wall.global_position.z - south_wall.size.z * 0.5) - (north_wall.global_position.z + north_wall.size.z * 0.5)
	var ceiling_y := ceiling.global_position.y - ceiling.size.y * 0.5
	var gallery_y := deck.global_position.y + deck.size.y * 0.5
	print("HALL interior W=%.3f m, D=%.3f m, ceiling=%.3f m, gallery=%.3f m" % [hall_w, hall_d, ceiling_y, gallery_y])
	_check(is_equal_approx(hall_w, 28.0) and is_equal_approx(hall_d, 26.0), "hall interior matches 28 x 26 m")
	_check(is_equal_approx(ceiling_y, 9.5), "ceiling soffit matches 9.5 m")
	_check(is_equal_approx(gallery_y, 3.125), "gallery deck top matches +3.125 m")

	# 2. Monument dimensions, ceiling clearance, mosaic non-collision, gameplay isolation
	var nexus_box := _mesh_aabb(nexus)
	var found_box := _mesh_aabb(nexus.get_node("Foundation"))
	var ped_box := _mesh_aabb(nexus.get_node("Pedestal"))
	var arm_box := _mesh_aabb(nexus.get_node("Armillary"))
	var globe_box := _mesh_aabb(nexus.get_node("Armillary/CelestialGlobe"))
	var mosaic_box := _mesh_aabb(nexus.get_node("CompassMosaic"))
	var ceiling_gap := ceiling_y - (nexus_box.position.y + nexus_box.size.y)
	print("NEXUS total=%s min=%s max=%s ceiling_clearance=%.3f m" % [nexus_box.size, nexus_box.position, nexus_box.position + nexus_box.size, ceiling_gap])
	print("NEXUS parts foundation=%s pedestal=%s armillary=%s globe=%s mosaic=%s" % [found_box.size, ped_box.size, arm_box.size, globe_box.size, mosaic_box.size])
	_check(is_equal_approx(nexus_box.size.y, 5.5), "monument total height = 5.500 m")
	_check(is_equal_approx(ceiling_gap, 4.0), "ceiling clearance = 4.000 m")
	_check(is_equal_approx(found_box.size.x, 3.5) and is_equal_approx(found_box.size.z, 3.5), "foundation max diameter = 3.500 m")
	_check(is_equal_approx(mosaic_box.size.x, 7.0) and is_equal_approx(mosaic_box.size.z, 7.0), "mosaic diameter = 7.000 m")
	_check(nexus.get_node("CompassMosaic").find_children("*", "CollisionObject3D", true, false).is_empty(), "mosaic has zero physics bodies")
	var shelf_count := get_nodes_in_group("shelf").size()
	var slot_count := get_nodes_in_group("slot").size()
	var item_count := get_nodes_in_group("item").size()
	var nexus_shelves := 0
	var nexus_slots := 0
	var nexus_items := 0
	for n in get_nodes_in_group("shelf"):
		if nexus.is_ancestor_of(n):
			nexus_shelves += 1
	for n in get_nodes_in_group("slot"):
		if nexus.is_ancestor_of(n):
			nexus_slots += 1
	for n in get_nodes_in_group("item"):
		if nexus.is_ancestor_of(n):
			nexus_items += 1
	print("GROUPS review=(shelves=%d, slots=%d, items=%d) nexus_added=(%d, %d, %d)" % [
		shelf_count, slot_count, item_count, nexus_shelves, nexus_slots, nexus_items
	])
	_check(nexus_shelves == 0 and nexus_slots == 0 and nexus_items == 0, "monument adds zero shelves, slots, or items")

	# 3. Measured clearances (XZ) to pillars, display pedestals, stairs, and stations
	var pillar_rects := {}
	for p in review.get_node("Pillars").get_children():
		pillar_rects[p.name] = _csg_world_aabb(p as CSGBox3D)
	var display_rects := {}
	for d in review.get_node("Displays").get_children():
		display_rects[d.name] = _csg_world_aabb(d as CSGBox3D)
	var stone_stair_box := _mesh_aabb(hall.get_node("Crypt/StoneStair"))
	var wood_stair_box := _mesh_aabb(hall.get_node("Balcony/WoodStair"))
	var flame_box := _mesh_aabb(hall.get_node("Stations/FlameAltar"))
	var armor_box := _mesh_aabb(hall.get_node("Stations/ArmorStand"))
	var potion_box := _mesh_aabb(hall.get_node("Stations/PotionExhibit"))
	var balcony_rail_z := -7.55

	print("STONE_STAIR AABB pos=%s size=%s" % [stone_stair_box.position, stone_stair_box.size])
	print("WOOD_STAIR  AABB pos=%s size=%s" % [wood_stair_box.position, wood_stair_box.size])

	for pname in pillar_rects:
		var r: AABB = pillar_rects[pname]
		print("CLEARANCE foundation -> Pillar/%s: %.3f m | mosaic -> Pillar/%s: %.3f m" % [
			pname, _octagon_to_rect_gap_xz(1.75, r), pname, _circle_to_rect_gap_xz(3.5, r)
		])
	for dname in display_rects:
		var r: AABB = display_rects[dname]
		print("CLEARANCE foundation -> Display/%s: %.3f m | mosaic overlap/gap: %.3f m" % [
			dname, _octagon_to_rect_gap_xz(1.75, r), _circle_to_rect_gap_xz(3.5, r)
		])

	var east_disp_to_stair := _rect_gap_xz(display_rects["East"], stone_stair_box)
	var found_to_stair := _octagon_to_rect_gap_xz(1.75, stone_stair_box)
	var mosaic_to_stair := _circle_to_rect_gap_xz(3.5, stone_stair_box)
	var stair_to_east_pillar := _rect_gap_xz(stone_stair_box, pillar_rects["East"])
	var stair_to_se_pillar := _rect_gap_xz(stone_stair_box, pillar_rects["Southeast"])
	var stair_to_wood_stair := _rect_gap_xz(stone_stair_box, wood_stair_box)
	var wood_stair_to_east_wall := 14.0 - (wood_stair_box.position.x + wood_stair_box.size.x)
	var found_to_flame := _octagon_to_rect_gap_xz(1.75, flame_box)
	var found_to_armor := _octagon_to_rect_gap_xz(1.75, armor_box)
	var found_to_potion := _octagon_to_rect_gap_xz(1.75, potion_box)
	var found_to_balcony := absf(balcony_rail_z) - 1.75

	print("CLEARANCE foundation -> StoneStair(Reliquary): %.3f m | mosaic -> StoneStair: %.3f m" % [found_to_stair, mosaic_to_stair])
	print("CLEARANCE Display/East -> StoneStair(Reliquary): %.3f m (X gap %.3f m)" % [east_disp_to_stair, stone_stair_box.position.x - (display_rects["East"].position.x + display_rects["East"].size.x)])
	print("CLEARANCE StoneStair -> Pillar/East: %.3f m | StoneStair -> Pillar/Southeast: %.3f m" % [stair_to_east_pillar, stair_to_se_pillar])
	print("CLEARANCE StoneStair -> WoodStair: %.3f m | WoodStair -> EastWall: %.3f m" % [stair_to_wood_stair, wood_stair_to_east_wall])
	print("CLEARANCE foundation -> FlameAltar: %.3f m | ArmorStand: %.3f m | PotionExhibit: %.3f m | BalconyRailZ: %.3f m" % [found_to_flame, found_to_armor, found_to_potion, found_to_balcony])

	# 4. Physics walk & collision tests
	var cap_radius: float = (player.get_node("CollisionShape3D").shape as CapsuleShape3D).radius
	var cap_height: float = (player.get_node("CollisionShape3D").shape as CapsuleShape3D).height
	print("PLAYER capsule radius=%.3f m (diameter=%.3f m), height=%.3f m, camera_y=%.3f m, ray_reach=%.3f m" % [
		cap_radius, cap_radius * 2.0, cap_height, player.get_node("Camera3D").position.y,
		absf((player.get_node("Camera3D/InteractRay") as RayCast3D).target_position.z)
	])

	# 4a. Mosaic walkability (no bump)
	await _place_player(Vector3(-3.8, 1.01, 2.6))
	var mosaic_walk := await _walk_to(Vector2(3.8, 2.6), 0.0)
	print("WALK mosaic_traverse: arrived=%s y_range=[%.4f, %.4f]" % [mosaic_walk.arrived, mosaic_walk.min_y, mosaic_walk.max_y])
	_check(mosaic_walk.arrived and mosaic_walk.max_y < 1.015 and mosaic_walk.min_y > 0.99, "flat compass mosaic causes zero vertical collision bump")

	# 4b. SolidOctagon collision & camera clip check
	await _place_player(Vector3(0.0, 1.01, 4.0))
	Input.action_press(&"move_forward")
	for _i in 90:
		await physics_frame
	_stop()
	var stop_z := player.global_position.z
	var cam := player.get_node("Camera3D") as Camera3D
	var cam_clip_hits := 0
	for pitch in [-0.9, -0.3, 0.0, 0.5, 1.0]:
		cam.rotation.x = pitch
		var fwd := -cam.global_transform.basis.z
		var hit := _ray_clear(cam.global_position, cam.global_position + fwd * 0.25, [player.get_rid()])
		if not hit.is_empty():
			cam_clip_hits += 1
	cam.rotation.x = 0.0
	print("COLLISION SolidOctagon stop_z=%.3f (expected ~%.3f) cam_clip_hits=%d" % [stop_z, 1.75 + cap_radius, cam_clip_hits])
	_check(absf(stop_z - (1.75 + cap_radius)) < 0.08, "player capsule stops at SolidOctagon vertex radius 1.75 + 0.50 m")
	_check(cam_clip_hits == 0, "camera near-field (0.25 m) does not clip monument at closest contact")

	# 4c. Interact ray isolation check
	await _place_player(Vector3(0.0, 1.01, 2.6), 0.0)
	player.get_node("Camera3D/InteractRay").force_raycast_update()
	await physics_frame
	_check(player.aimed_item == null and player.aimed_slot == null, "monument does not trigger item/slot interaction")

	# 4d. A/B WITH Display pedestals ON
	review.set_displays_enabled(true)
	await _place_player(Vector3(-2.0, 1.01, 2.0))
	var ab_west_inner := await _walk_to(Vector2(-2.0, -1.6), 0.0, 180)
	await _place_player(Vector3(2.0, 1.01, 2.0))
	var ab_east_inner := await _walk_to(Vector2(2.0, -1.6), 0.0, 180)
	await _place_player(Vector3(3.9, 1.01, 2.2))
	var ab_east_pinch := await _walk_to(Vector2(3.9, -1.2), 0.0, 180)
	# Outer circulation WITH displays ON
	await _place_player(Vector3(-5.0, 1.01, 3.0))
	var ab_west_outer := await _walk_to(Vector2(-5.0, -3.0), 0.0)
	await _place_player(Vector3(11.8, 1.01, 5.0))
	var ab_east_wall_bypass := await _walk_to(Vector2(11.8, -2.5), 0.0)
	print("A/B WITH DISPLAYS: west_inner=%s (stop=%s), east_inner=%s (stop=%s), east_display_to_stair_pinch=%s (stop=%s), west_outer=%s, east_wall_bypass=%s" % [
		ab_west_inner.arrived, ab_west_inner.pos,
		ab_east_inner.arrived, ab_east_inner.pos,
		ab_east_pinch.arrived, ab_east_pinch.pos,
		ab_west_outer.arrived, ab_east_wall_bypass.arrived,
	])
	_check(not ab_west_inner.arrived, "with West Display ON, gap between monument and pedestal (<1.0 m) blocks player")
	_check(not ab_east_inner.arrived, "with East Display ON, gap between monument and pedestal (<1.0 m) blocks player")
	_check(not ab_east_pinch.arrived, "with East Display ON, gap between East Display and StoneStair (<1.0 m) blocks player")
	_check(ab_west_outer.arrived, "with West Display ON, outer west circulation (-5.0) passes")

	# 4e. A/B WITHOUT Display pedestals
	review.set_displays_enabled(false)
	await _place_player(Vector3(-2.6, 1.01, 2.5))
	var no_disp_west_close := await _walk_to(Vector2(-2.6, -2.5), 0.0)
	await _place_player(Vector3(2.8, 1.01, 2.5))
	var no_disp_east_close := await _walk_to(Vector2(2.8, -2.5), 0.0)
	await _place_player(Vector3(-5.0, 1.01, 3.0))
	var no_disp_west_outer := await _walk_to(Vector2(-5.0, -3.0), 0.0)
	# Loop around monument on compass perimeter (radius ~2.75) without displays
	await _place_player(Vector3(0.0, 1.01, 2.8))
	var loop_w := await _walk_to(Vector2(-2.8, 0.0), 0.0)
	var loop_n := await _walk_to(Vector2(0.0, -2.8), 0.0)
	var loop_e := await _walk_to(Vector2(2.8, 0.0), 0.0)
	var loop_s := await _walk_to(Vector2(0.0, 2.8), 0.0)
	print("A/B WITHOUT DISPLAYS: west_close=%s, east_close=%s, west_outer=%s, loop=(%s,%s,%s,%s)" % [
		no_disp_west_close.arrived, no_disp_east_close.arrived, no_disp_west_outer.arrived,
		loop_w.arrived, loop_n.arrived, loop_e.arrived, loop_s.arrived
	])
	_check(no_disp_west_close.arrived and no_disp_east_close.arrived, "without displays, both sides of monument allow close circulation")
	_check(loop_w.arrived and loop_n.arrived and loop_e.arrived and loop_s.arrived, "without displays, continuous 360-degree loop around monument succeeds")

	# 5. Sightlines and navigation cue checks
	review.set_displays_enabled(true)
	var player_rid := [player.get_rid()] as Array[RID]
	var sight_checks := [
		["entrance_to_monument_globe", Vector3(0.0, 1.70, 10.0), Vector3(0.0, 4.08, 0.0)],
		["entrance_to_monument_pedestal", Vector3(0.0, 1.70, 10.0), Vector3(0.0, 1.80, 0.0)],
		["entrance_to_wood_stair", Vector3(0.0, 1.70, 10.0), Vector3(9.0, 1.50, -3.5)],
		["entrance_to_stone_stair", Vector3(0.0, 1.70, 10.0), Vector3(5.9, 2.60, 4.0)],
		["entrance_to_flame_altar", Vector3(0.0, 1.70, 10.0), Vector3(-11.5, 0.90, 4.0)],
		["entrance_to_potion_exhibit", Vector3(0.0, 1.70, 10.0), Vector3(11.5, 0.90, 6.5)],
		["entrance_to_west_wall", Vector3(0.0, 1.70, 10.0), Vector3(-13.8, 3.00, 6.0)],
		["gallery_center_to_globe", Vector3(0.0, 4.825, -8.3), Vector3(0.0, 4.08, 0.0)],
		["gallery_east_to_globe", Vector3(3.8, 4.825, -8.3), Vector3(0.0, 4.08, 0.0)],
		["gallery_west_to_globe", Vector3(-6.0, 4.825, -8.3), Vector3(0.0, 4.08, 0.0)],
		["center_west_to_potion_east", Vector3(-4.5, 1.70, 0.0), Vector3(11.5, 0.90, 6.5)],
		["center_south_to_tome_gallery", Vector3(0.0, 1.70, 5.0), Vector3(-9.0, 4.50, -11.5)],
		["center_west_to_wood_stair", Vector3(-4.5, 1.70, 0.0), Vector3(9.0, 1.50, -3.5)],
	]
	for sc in sight_checks:
		var hit := _ray_clear(sc[1], sc[2], player_rid)
		var blocker := "(clear)"
		if not hit.is_empty():
			blocker = "%s at %s" % [hit.collider.name, hit.position]
		print("SIGHT %-32s -> %s" % [sc[0], blocker])

	_check(failures == 0, "all spatial & circulation assertions passed")
	print("MERIDIAN NEXUS REVIEW ", "PASS" if failures == 0 else "FAIL", " (", checks, " checks, ", failures, " failed)")
	quit(1 if failures else 0)
