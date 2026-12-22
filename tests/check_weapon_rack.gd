extends SceneTree
## Headless verification for Weapon Rack Art Stage 2 (isolated review scenes).
## Run:
##   godot --headless --path . --fixed-fps 60 --script tests/check_weapon_rack.gd

const HALL_REVIEW := "res://staging/containers/weapon_rack/weapon_rack_hall_review.tscn"
const ART_DEMO := "res://staging/containers/weapon_rack/weapon_rack_art_demo.tscn"
const TIER_YS := [0.47, 0.87, 1.27]
const SADDLE_Z := 0.111
const CRADLE_X := 0.200

var checks := 0
var failed := false
var room: Node3D
var player: CharacterBody3D


func _initialize() -> void:
	run.call_deferred()


func check(ok: bool, msg: String) -> void:
	checks += 1
	if not ok:
		failed = true
		push_error("FAIL: " + msg)


func frames(n: int) -> void:
	for _i in n:
		await physics_frame


func aim_at(world_pt: Vector3) -> void:
	player.look_at(Vector3(world_pt.x, player.global_position.y, world_pt.z))
	player.camera.look_at(world_pt)
	player.ray.force_raycast_update()
	await frames(3)


func press(action: String) -> void:
	var ev := InputEventAction.new()
	ev.action = action
	ev.pressed = true
	Input.parse_input_event(ev)
	await process_frame
	var rel := InputEventAction.new()
	rel.action = action
	rel.pressed = false
	Input.parse_input_event(rel)
	await frames(4)


func measure_node(node: Node3D) -> Dictionary:
	var box := AABB()
	var first := true
	var tris := 0
	var meshes := 0
	var mats := {}
	var missing_uv := 0
	var missing_nor := 0
	var emissive := 0
	for m: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		if not m.visible:
			continue
		meshes += 1
		var lb := node.global_transform.affine_inverse() * m.global_transform * m.get_aabb()
		box = lb if first else box.merge(lb)
		first = false
		for s in m.mesh.get_surface_count():
			var arr := m.mesh.surface_get_arrays(s)
			var idx = arr[Mesh.ARRAY_INDEX]
			var verts: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
			tris += (idx.size() / 3) if idx != null else (verts.size() / 3)
			if arr[Mesh.ARRAY_TEX_UV] == null:
				missing_uv += 1
			if arr[Mesh.ARRAY_NORMAL] == null:
				missing_nor += 1
			var mat := m.get_active_material(s)
			check(mat != null, "Missing material on %s surface %d" % [m.name, s])
			if mat != null:
				mats[mat.resource_name] = mat
				if mat is StandardMaterial3D and mat.emission_enabled:
					emissive += 1
	return {
		"box": box,
		"meshes": meshes,
		"tris": tris,
		"mats": mats.size(),
		"missing_uv": missing_uv,
		"missing_nor": missing_nor,
		"emissive": emissive,
	}


func vertex_profile_in_rack(rack: Node3D, node: Node3D) -> Dictionary:
	var mn := Vector3(1e9, 1e9, 1e9)
	var mx := Vector3(-1e9, -1e9, -1e9)
	var l_ymin := 1e9
	var r_ymin := 1e9
	var rack_inv := rack.global_transform.affine_inverse()
	for m: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		if not m.visible:
			continue
		var xf := rack_inv * m.global_transform
		var faces := m.mesh.get_faces()
		for i in range(0, faces.size(), 3):
			var a := xf * faces[i]
			var b := xf * faces[i + 1]
			var c := xf * faces[i + 2]
			for p in [a, b, c]:
				mn = mn.min(p)
				mx = mx.max(p)
				if absf(p.x - (-CRADLE_X)) <= 0.015:
					l_ymin = minf(l_ymin, p.y)
				if absf(p.x - (+CRADLE_X)) <= 0.015:
					r_ymin = minf(r_ymin, p.y)
			# Also sample exact triangle intersection along vertical line at X = +-CRADLE_X (handles coarse boxes)
			for side in [-1, 1]:
				var cx: float = side * CRADLE_X
				if minf(minf(a.x, b.x), c.x) <= cx and maxf(maxf(a.x, b.x), c.x) >= cx:
					var hit = Geometry3D.ray_intersects_triangle(Vector3(cx, -10.0, SADDLE_Z), Vector3.UP, a, b, c)
					if hit == null:
						hit = Geometry3D.ray_intersects_triangle(Vector3(cx, 10.0, SADDLE_Z), Vector3.DOWN, a, b, c)
					if hit != null:
						if side < 0:
							l_ymin = minf(l_ymin, hit.y)
						else:
							r_ymin = minf(r_ymin, hit.y)
	return {"min": mn, "max": mx, "l_ymin": l_ymin, "r_ymin": r_ymin}


func audit_weapon_metadata() -> void:
	print("--- GAMEPLAY HANDOFF METADATA AUDIT ---")
	var rule: ShelfRule = load("res://data/rules/rule_weapon.tres")
	print("rule_weapon.tres: property=%s value=%d label='%s'" % [
		ShelfRule.Property.keys()[rule.property], rule.value, rule.label()
	])
	for f in ["weapon_fire.tres", "weapon_frost.tres", "weapon_nature.tres"]:
		var d: ItemData = load("res://data/items/" + f)
		print("  %s: id=%s name='%s' cat=%s elem=%s rarity=%d size_class=%s size=%s model=%s" % [
			f, d.id, d.display_name,
			ItemData.Category.keys()[d.category],
			ItemData.Element.keys()[d.element],
			d.rarity,
			ItemData.SizeClass.keys()[d.size_class],
			str(d.size),
			d.model.resource_path if d.model != null else "NONE (box placeholder)",
		])


func run() -> void:
	audit_weapon_metadata()

	# 1. Playable Hall Review Scene
	change_scene_to_file(HALL_REVIEW)
	await scene_changed
	room = current_scene as Node3D
	player = room.get_node("Player") as CharacterBody3D
	await frames(6)

	var shelves := get_nodes_in_group("shelf")
	var slots := get_nodes_in_group("slot")
	var items := get_nodes_in_group("item")
	check(shelves.size() == 15 and slots.size() == 33 and items.size() == 33,
		"Baseline room counts preserved (got shelves=%d slots=%d items=%d)" % [shelves.size(), slots.size(), items.size()])

	var racks: Array[Node3D] = [
		room.get_node("ArmoryZone/ShelfWeapon1") as Node3D,
		room.get_node("ArmoryZone/ShelfWeapon2") as Node3D,
		room.get_node("ArmoryZone/ShelfWeapon3") as Node3D,
	]
	var expected_pos := [Vector3(-10.0, 0, -12), Vector3(-7.5, 0, -12), Vector3(-5.0, 0, -12)]
	var rule_w: ShelfRule = load("res://data/rules/rule_weapon.tres")

	for i in 3:
		var r := racks[i]
		check(r.position.is_equal_approx(expected_pos[i]), "Rack %d position %s" % [i + 1, r.position])
		check(r.basis.is_equal_approx(Basis.IDENTITY), "Rack %d identity rotation (+Z front)" % (i + 1))
		check(r.scale.is_equal_approx(Vector3.ONE), "Rack %d unit scale" % (i + 1))
		check(r.rule == rule_w, "Rack %d retains rule_weapon.tres" % (i + 1))
		check(r.slots.size() == 3, "Rack %d has 3 slots" % (i + 1))
		var sign_lbl := r.get_node("Sign") as Label3D
		check(sign_lbl.visible and sign_lbl.text == "Weapons", "Rack %d neutral Weapons label" % (i + 1))
		check(r.get_node("PlaqueMount/LeftIconMount").get_child_count() == 0, "Rack %d no duplicate left icon in playable copy" % (i + 1))
		check(r.get_node("PlaqueMount/RightIconMount").get_child_count() == 0, "Rack %d no duplicate right icon in playable copy" % (i + 1))

		for t in 3:
			var sl = r.slots[t]
			check(sl.size_class == ItemData.SizeClass.LONG, "Rack %d Slot %d LONG" % [i + 1, t + 1])
			check(sl.position.is_equal_approx(Vector3(0, TIER_YS[t], SADDLE_Z)),
				"Rack %d Slot %d local pos %s" % [i + 1, t + 1, sl.position])
			check(sl.snap_rotation_degrees.is_equal_approx(Vector3(0, 0, -90)),
				"Rack %d Slot %d Z=-90 deg" % [i + 1, t + 1])

	# Measure RackModel geometry/materials
	var stats := measure_node(racks[0].get_node("RackModel") as Node3D)
	print("RACK_GLB: meshes=%d tris=%d mats=%d uv_miss=%d nor_miss=%d emissive=%d box=%s..%s size=%s" % [
		stats.meshes, stats.tris, stats.mats, stats.missing_uv, stats.missing_nor, stats.emissive,
		stats.box.position, stats.box.end, stats.box.size
	])
	check(stats.meshes == 78 and stats.tris == 27900 and stats.mats == 7, "Empty rack GLB counts")
	check(stats.missing_uv == 0 and stats.missing_nor == 0 and stats.emissive == 0, "UV/normal/zero-emission check")
	check(stats.box.position.distance_to(Vector3(-0.9, 0.0, -0.225)) < 0.001, "Rack floor-centred min")
	check(stats.box.size.distance_to(Vector3(1.8, 1.9996, 0.45)) < 0.001, "Rack 1.80 x 2.00 x 0.45 envelope")

	# Measure clearances in actual hall
	var r1_min_x := racks[0].global_position.x - 0.900
	var r1_max_x := racks[0].global_position.x + 0.900
	var r2_min_x := racks[1].global_position.x - 0.900
	var r3_max_x := racks[2].global_position.x + 0.900
	var inter_rack := r2_min_x - r1_max_x
	var armor1 := room.get_node("ArmoryZone/ArmorStand1") as Node3D
	var anvil := room.get_node("ArmoryZone/AnvilBase") as MeshInstance3D
	var armor1_max_x := armor1.global_position.x + 0.550 # Base width 1.10
	var anvil_min_x := anvil.global_position.x - 0.400   # AnvilBase width 0.80
	var gap_armor1 := r1_min_x - armor1_max_x
	var gap_anvil := anvil_min_x - r3_max_x
	print("CLEARANCES: inter_rack=%.3fm armor1=%.3fm anvil=%.3fm" % [inter_rack, gap_armor1, gap_anvil])
	check(absf(inter_rack - 0.700) < 0.005, "Inter-rack clearance 0.70 m")
	check(gap_armor1 > 0.50 and gap_anvil > 0.65, "Adjacent armory furniture clearances positive")

	# Physical blocker test: walk straight toward Rack 1 front
	player.position = racks[0].to_global(Vector3(0, 1.01, 2.2))
	await aim_at(racks[0].to_global(Vector3(0, 1.0, 0)))
	Input.action_press("move_forward")
	await frames(70)
	Input.action_release("move_forward")
	var blocked_z := racks[0].to_local(player.position).z
	print("PLAYER_BLOCKED_Z_LOCAL=%.3fm (expected ~0.676m = plinth 0.225 + capsule slice at y=0.285)" % blocked_z)
	check(blocked_z > 0.65 and blocked_z < 0.76, "Player stopped cleanly at plinth front")

	# Ray access check across all 9 slots (front + lateral offsets)
	for ri in 3:
		var r := racks[ri]
		for x_off in [0.0, -0.65, 0.65]:
			player.position = r.to_global(Vector3(x_off, 1.001, 1.75))
			for ti in 3:
				var sl = r.slots[ti]
				await aim_at(sl.global_position + Vector3(0, 0.05, 0))
				check(player.ray.get_collider() == sl,
					"Ray hits Rack %d Slot %d from x=%.2f (got %s)" % [ri + 1, ti + 1, x_off, str(player.ray.get_collider())])

	# Test oversized rejection (armor_frost_0 is LARGE) on Rack 1 Slot 1
	var armor_item := room.get_node("Items/armor_frost_0") as Item
	armor_item.freeze = true
	player.position = racks[0].to_global(Vector3(0, 1.001, 1.75))
	armor_item.global_position = racks[0].to_global(Vector3(0.7, 0.95, 1.15))
	await frames(2)
	await aim_at(armor_item.global_position)
	await press("interact")
	check(player.held_item == armor_item, "Picked up armor_frost_0")
	await aim_at(racks[0].slots[0].global_position + Vector3(0, 0.05, 0))
	await press("interact")
	check(player.held_item == armor_item and racks[0].slots[0].is_empty(), "LARGE armor rejected by LONG slot")
	check(room.get_node("HUD/HintLabel").text == "Too big for this shelf", "Oversize rejection hint")
	# Drop armor back out of the way (verifies drop pose/physics restoration)
	await aim_at(racks[0].to_global(Vector3(0, 1.0, 3.0)))
	await press("interact")
	check(player.held_item == null and not armor_item.freeze, "Dropped item unfrozen and released")

	# Test wrong-category fitting item (tome_fire_0 is MEDIUM -> physically fits LONG slot, does NOT count)
	var tome_item := room.get_node("Items/tome_fire_0") as Item
	tome_item.freeze = true
	tome_item.global_position = racks[0].to_global(Vector3(0.7, 0.95, 1.15))
	await frames(2)
	await aim_at(tome_item.global_position)
	await press("interact")
	check(player.held_item == tome_item, "Picked up tome_fire_0")
	await aim_at(racks[0].slots[0].global_position + Vector3(0, 0.05, 0))
	await press("interact")
	check(player.held_item == null and racks[0].slots[0].occupant == tome_item, "Fitting wrong-category tome physically placed")
	check(room.get_node("HUD/Progress/ItemsLabel").text == "Items sorted: 0 / 33", "Wrong-category item does not increment sorted count")
	await frames(16)
	# Pick it back up via slot ray
	await aim_at(racks[0].slots[0].global_position + Vector3(0, 0.05, 0))
	await press("interact")
	check(player.held_item == tome_item and racks[0].slots[0].is_empty(), "Retrieved wrong-category tome via slot ray")
	await aim_at(racks[0].to_global(Vector3(0, 1.0, 3.0)))
	await press("interact")
	tome_item.freeze = true
	tome_item.global_position = Vector3(0, 0.5, 8)

	# Full 9-slot exercise with all 9 live weapons:
	# Rack 1 <- weapon_fire_0..2 (sword_tripo.tscn custom mesh)
	# Rack 2 <- weapon_frost_0..2 (box placeholder)
	# Rack 3 <- weapon_nature_0..2 (box placeholder)
	var groups := [
		["weapon_fire_0", "weapon_fire_1", "weapon_fire_2"],
		["weapon_frost_0", "weapon_frost_1", "weapon_frost_2"],
		["weapon_nature_0", "weapon_nature_1", "weapon_nature_2"],
	]
	var sorted_expected := 0
	var completed_expected := 0
	for ri in 3:
		var r := racks[ri]
		player.position = r.to_global(Vector3(0, 1.001, 1.75))
		for ti in 3:
			var it := room.get_node("Items/" + groups[ri][ti]) as Item
			it.freeze = true
			it.global_position = r.to_global(Vector3(0.72, 0.95, 1.15))
			await frames(2)
			await aim_at(it.global_position)
			await press("interact")
			check(player.held_item == it, "Picked up " + it.name)

			var sl = r.slots[ti]
			await aim_at(sl.global_position + Vector3(0, 0.05, 0))
			check(player.aimed_slot == sl and sl.mesh.material_overlay != null, "Empty slot highlighted: %s/%s" % [r.name, sl.name])
			await press("interact")
			check(player.held_item == null and sl.occupant == it, "Placed %s in %s/%s" % [it.name, r.name, sl.name])
			sorted_expected += 1
			if ti == 2:
				completed_expected += 1
			await frames(18) # allow 0.2s snap tween to settle

			check(room.get_node("HUD/Progress/ItemsLabel").text == "Items sorted: %d / 33" % sorted_expected,
				"HUD sorted count == %d" % sorted_expected)
			check(room.get_node("HUD/Progress/ContainersLabel").text == "Containers completed: %d / 15" % completed_expected,
				"HUD containers count == %d" % completed_expected)

			# Measure seated item mesh + collision bounds vs rack cradles
			var prof := vertex_profile_in_rack(r, it)
			var saddle_y: float = TIER_YS[ti]
			var gap_l: float = prof.l_ymin - saddle_y
			var gap_r: float = prof.r_ymin - saddle_y
			var col_box := (it.collision.shape as BoxShape3D).size
			print("SEATED %s in %s/%s: mesh_x=[%.4f..%.4f] mesh_y=[%.4f..%.4f] mesh_z=[%.4f..%.4f] col_size=%s | cradle_gap_L=%+.1fmm cradle_gap_R=%+.1fmm" % [
				it.name, r.name, sl.name,
				prof.min.x, prof.max.x, prof.min.y, prof.max.y, prof.min.z, prof.max.z,
				str(col_box), gap_l * 1000.0, gap_r * 1000.0,
			])
			# Option A X clearance check: must stay well within [-0.690, +0.690]
			check(prof.min.x >= -0.690 and prof.max.x <= 0.690, "Option A X bounds for " + it.name)
			# Cradle throat Z check: backplate front 0.067 .. inner lip 0.155
			check(prof.min.z >= 0.066 and prof.max.z <= 0.156, "Cradle throat Z clearance for " + it.name)
			# Placeholder boxes must touch BOTH cradles within 0.5 mm
			if it.data.model == null:
				check(absf(gap_l) < 0.0005 and absf(gap_r) < 0.0005,
					"Placeholder box exact contact on both cradles (%s)" % it.name)

			# Check directional orientation on weapon_fire (sword_tripo): crossguard (wider Y span) on LEFT (X<0), tip on RIGHT (X>0)
			if ri == 0:
				var left_span := Vector2(1e9, -1e9)
				var right_span := Vector2(1e9, -1e9)
				var rinv := r.global_transform.affine_inverse()
				for m: MeshInstance3D in it.find_children("*", "MeshInstance3D", true, false):
					if not m.visible:
						continue
					var xf := rinv * m.global_transform
					for v in m.mesh.get_faces():
						var p := xf * v
						if p.x < -0.05:
							left_span.x = minf(left_span.x, p.y); left_span.y = maxf(left_span.y, p.y)
						elif p.x > 0.05:
							right_span.x = minf(right_span.x, p.y); right_span.y = maxf(right_span.y, p.y)
				check((left_span.y - left_span.x) > (right_span.y - right_span.x) * 2.0,
					"Directional sword hilt LEFT / tip RIGHT on Tier %d (L=%.3f R=%.3f)" % [ti + 1, left_span.y - left_span.x, right_span.y - right_span.x])

		check(r.is_complete, "Rack %d completed" % (ri + 1))
		check(r.get_node("Sign").modulate.is_equal_approx(Color("126136")), "Rack %d sign completion ink" % (ri + 1))

	# Test occupied-slot refusal on Rack 1 Slot 2 + retrieval + replacement reversibility
	player.position = racks[0].to_global(Vector3(0, 1.001, 1.75))
	await aim_at(racks[0].slots[0].global_position + Vector3(0, 0.05, 0))
	await press("interact")
	var removed: Item = player.held_item
	check(removed != null and racks[0].slots[0].is_empty(), "Retrieved weapon from completed Rack 1 Slot 1")
	check(not racks[0].is_complete, "Rack 1 completion reversed on pickup")
	check(room.get_node("HUD/Progress/ContainersLabel").text == "Containers completed: 2 / 15", "Containers HUD decremented to 2")
	# Try placing into occupied Slot 2 -> refused
	await aim_at(racks[0].slots[1].global_position + Vector3(0, 0.05, 0))
	await press("interact")
	check(player.held_item == removed, "Occupied Slot 2 refused placement")
	check(room.get_node("HUD/HintLabel").text == "That spot is taken", "Occupied slot refusal hint")
	# Replace back into Slot 1 -> re-completes Rack 1
	await aim_at(racks[0].slots[0].global_position + Vector3(0, 0.05, 0))
	await press("interact")
	await frames(16)
	check(player.held_item == null and racks[0].is_complete, "Replacement re-completed Rack 1")
	check(room.get_node("HUD/Progress/ContainersLabel").text == "Containers completed: 3 / 15", "Containers HUD restored to 3")

	# 2. Art Demonstration Scene checks
	change_scene_to_file(ART_DEMO)
	await scene_changed
	room = current_scene as Node3D
	await frames(5)
	check(get_nodes_in_group("item").size() == 33 and get_nodes_in_group("shelf").size() == 15 and get_nodes_in_group("slot").size() == 33,
		"Art demo preserves baseline gameplay group counts (DemoStock outside item group)")

	var dr1 := room.get_node("ArmoryZone/ShelfWeapon1") as Node3D
	var dr2 := room.get_node("ArmoryZone/ShelfWeapon2") as Node3D
	var dr3 := room.get_node("ArmoryZone/ShelfWeapon3") as Node3D
	for dr in [dr1, dr2, dr3]:
		check(not (dr.get_node("Sign") as Label3D).visible, "Art demo hides text label on " + dr.name)
		check(dr.get_node("PlaqueMount/LeftIconMount").get_child_count() == 1, "Left icon mounted on " + dr.name)
		check(dr.get_node("PlaqueMount/RightIconMount").get_child_count() == 1, "Right icon mounted on " + dr.name)
	# Verify removable DemoStock Ember Blades (3 blades, authored 1.0 scale, right-facing, flush contact on both cradles)
	var stock := room.get_node("ArmoryZone/DemoStock") as Node3D
	check(stock.get_child_count() == 3, "DemoStock has 3 removable Ember Blades")
	for ti in 3:
		var eb := stock.get_child(ti) as Node3D
		check(eb.scale.is_equal_approx(Vector3.ONE), "EmberBlade_T%d authored 1.0 scale" % (ti + 1))
		var prof := vertex_profile_in_rack(dr1, eb)
		var gap_l: float = prof.l_ymin - TIER_YS[ti]
		var gap_r: float = prof.r_ymin - TIER_YS[ti]
		print("DEMO EmberBlade_T%d: x=[%.4f..%.4f] y=[%.4f..%.4f] z=[%.4f..%.4f] gap_L=%+.2fmm gap_R=%+.2fmm" % [
			ti + 1, prof.min.x, prof.max.x, prof.min.y, prof.max.y, prof.min.z, prof.max.z, gap_l * 1000.0, gap_r * 1000.0
		])
		check(absf(gap_l) < 0.001 and absf(gap_r) < 0.001, "Demo EmberBlade_T%d flush on both cradles" % (ti + 1))
		check(prof.min.x >= -0.690 and prof.max.x <= 0.690, "Demo EmberBlade_T%d within Option A X bounds" % (ti + 1))
		check(prof.min.z >= 0.067 and prof.max.z <= 0.155, "Demo EmberBlade_T%d clear inside cradle throat" % (ti + 1))

	# Verify Arcane 4th plaque swap works independently on Rack 2
	var dr2_sign := dr2.get_node("Sign")
	dr2_sign.right_icon_scene = load("res://staging/containers/weapon_rack/models/emblem_element_arcane.glb")
	check(dr2.get_node("PlaqueMount/RightIconMount").get_child_count() == 1, "Arcane emblem swapped cleanly")
	check(dr2.get_node("PlaqueMount/LeftIconMount").get_child_count() == 1, "Left sword icon preserved across right swap")

	print(("WEAPON_RACK_STAGE2_FAIL" if failed else "WEAPON_RACK_STAGE2_PASS") + " (%d checks)" % checks)
	quit(1 if failed else 0)
