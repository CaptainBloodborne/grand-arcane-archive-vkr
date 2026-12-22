extends SceneTree
## Focused gameplay & visual-geometry check for the Dragonfire Elixir playable review.
## Run from the Items role root:
##   godot --headless --path . --fixed-fps 60 --script staging/items/dragonfire_elixir/check_dragonfire_review.gd

const REVIEW_SCENE := "res://staging/items/dragonfire_elixir/grand_hall_dragonfire_review.tscn"
const FIRE_BOTTLE_SCRIPT := preload("res://scripts/fire_bottle.gd")
const IDS := [&"potion_fire", &"potion_ember", &"potion_live_lava"]
const NEUTRAL_COLOR := Color(0.92, 0.97, 1.0, 0.35)
const TOL := 0.001

var checks := 0
var failures := 0
var player: CharacterBody3D
var cabinet: Node3D


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error("FAIL: " + message)


func ticks(count: int) -> void:
	for _i in count:
		await physics_frame


func aim_slot(slot: Area3D) -> void:
	player.global_position = cabinet.to_global(Vector3(slot.position.x, 1.0, 1.85))
	player.velocity = Vector3.ZERO
	await ticks(3)
	player.camera.look_at(slot.shape.global_position)
	await ticks(3)
	player.ray.force_raycast_update()


func aim_loose(item: Item) -> void:
	var item_pos := item.global_position
	player.global_position = Vector3(item_pos.x, 1.0, item_pos.z + 1.1)
	player.velocity = Vector3.ZERO
	await ticks(3)
	player.camera.look_at(item.global_position)
	await ticks(3)
	player.ray.force_raycast_update()


func progress(items_sorted: int, containers_done: int) -> void:
	check(
		current_scene.get_node("HUD/Progress/ItemsLabel").text == "Items sorted: %d / 45" % items_sorted,
		"Items HUD expected %d, got %s" % [items_sorted, current_scene.get_node("HUD/Progress/ItemsLabel").text]
	)
	check(
		current_scene.get_node("HUD/Progress/ContainersLabel").text == "Containers completed: %d / 15" % containers_done,
		"Containers HUD expected %d, got %s" % [containers_done, current_scene.get_node("HUD/Progress/ContainersLabel").text]
	)


func hold(item: Item) -> void:
	player.held_item = item
	item.pick_up(player.hold_point)


func drop_held() -> void:
	if player.held_item != null:
		var it: Item = player.held_item
		it.drop()
		it.freeze = true
		player.held_item = null


func combined_mesh_aabb_in(root_node: Node3D, ref_space: Node3D) -> AABB:
	var box := AABB()
	var first := true
	for n in root_node.find_children("*", "MeshInstance3D", true, false):
		var m := n as MeshInstance3D
		if m == null or m.mesh == null or not m.is_visible_in_tree():
			continue
		var xf := ref_space.global_transform.affine_inverse() * m.global_transform
		var part_box := xf * m.get_aabb()
		box = part_box if first else box.merge(part_box)
		first = false
	return box


func _run() -> void:
	create_timer(60).timeout.connect(func():
		push_error("Dragonfire review timeout")
		quit(1)
	)
	check(change_scene_to_file(REVIEW_SCENE) == OK, "Load review scene")
	await scene_changed
	await ticks(4)

	player = current_scene.get_node("Player")
	cabinet = current_scene.get_node("ApothecaryZone/ShelfPotion1")
	var nature_cabinet: Node3D = current_scene.get_node("ApothecaryZone/ShelfPotion2")
	var stock := get_nodes_in_group("item")
	check(stock.size() == 45, "45 items spawned (got %d)" % stock.size())
	check(get_node_count_in_group("shelf") == 15, "15 containers")
	check(get_node_count_in_group("slot") == 45, "45 slots")
	check(cabinet.slots.size() == 15 and cabinet.rows.size() == 3, "Fire cabinet 3x5 slots")

	for item in stock:
		item.freeze = true
		item.land_sound.stream = null

	var bottles: Array[Array] = []
	for id in IDS:
		var group := stock.filter(func(it): return it.data.id == id)
		check(group.size() == 5, "Five instances of %s (got %d)" % [str(id), group.size()])
		bottles.append(group)
	if not bottles.all(func(g): return g.size() == 5):
		quit(1)
		return

	# 1. Verify Dragonfire visuals (5x dragon-emblem model, 0 duplicate procedural geometry)
	for d_item: Item in bottles[0]:
		check(d_item.get_script() == FIRE_BOTTLE_SCRIPT, "Dragonfire keeps fire_bottle.gd root script")
		check(d_item.data.category == ItemData.Category.POTION and d_item.data.element == ItemData.Element.FIRE and d_item.data.rarity == 1 and d_item.data.size_class == ItemData.SizeClass.SMALL, "Dragonfire metadata preserved")
		check(d_item.mesh.mesh == null and d_item.mesh.material_override == null, "No duplicate procedural body on Dragonfire")
		var dmodel := d_item.mesh.get_node_or_null("DragonfireModel")
		check(dmodel != null, "DragonfireModel present")
		var parts := dmodel.find_children("*", "MeshInstance3D", true, false)
		var part_names := parts.map(func(p): return p.name)
		check(parts.size() == 13, "13 visible meshes in DragonfireModel (got %d)" % parts.size())
		check("Label_Dragon_Emblem" in part_names, "Label_Dragon_Emblem present")
		check(not ("Label_FIRE_Text" in part_names), "Label_FIRE_Text absent")
		check("Label_Flame_Main" in part_names and "Label_Flame_Secondary" in part_names, "Split amber flame preserved")
		check(d_item._model_meshes.size() == 13, "All 13 meshes registered for highlight")
		var box := combined_mesh_aabb_in(d_item, d_item)
		check(absf(box.size.x - 0.120011) <= TOL and absf(box.size.y - 0.160000) <= TOL and absf(box.size.z - 0.121471) <= TOL, "Authored proportions preserved: %s" % str(box.size))
		check(absf(box.position.y + d_item.size.y / 2.0) <= TOL, "Bottom-centre aligned to -size.y/2: min_y=%.6f" % box.position.y)
		var cyl := d_item.collision.shape as CylinderShape3D
		check(cyl != null and absf(cyl.height - 0.160000) <= TOL and absf(cyl.radius - 0.060736) <= TOL, "Per-instance cylinder collider matches model: r=%.5f h=%.5f" % [cyl.radius if cyl else -1.0, cyl.height if cyl else -1.0])
		var emblem := dmodel.find_child("Label_Dragon_Emblem", true, false) as MeshInstance3D
		var emblem_box := (d_item.global_transform.affine_inverse() * emblem.global_transform) * emblem.get_aabb()
		check(emblem_box.get_center().z > 0.05, "Dragon emblem faces +Z front (z=%.4f)" % emblem_box.get_center().z)
		var vessel := dmodel.find_child("Vessel_Body_OpaqueCeramic", true, false) as MeshInstance3D
		var vmat := vessel.get_surface_override_material(0) as StandardMaterial3D
		check(vmat != null and vmat.clearcoat_enabled and is_equal_approx(vmat.clearcoat, 0.26), "Vessel satin glaze clearcoat restored")

	# 2. Verify remaining 10 Fire bottles stay procedural
	for idx in [1, 2]:
		for p_item: Item in bottles[idx]:
			check(p_item.mesh.mesh != null and p_item.mesh.get_node_or_null("DragonfireModel") == null, "Non-Dragonfire Fire bottle remains procedural: %s" % p_item.name)
			check(p_item._model_meshes.size() == 1, "Procedural Fire bottle has 1 flame child")

	# 3. Verify pickup highlight, held inspection orientation & zero hint leak
	var sample: Item = bottles[0][0]
	sample.global_position = Vector3(11.5, 1.0, -5.0)
	sample.global_rotation = Vector3.ZERO
	await aim_loose(sample)
	check(player.aimed_item == sample, "Can target loose Dragonfire bottle")
	check(sample._model_meshes.all(func(m): return m.material_overlay != null), "Aim highlight overlays all 13 dragon meshes")
	check(player._describe(sample) == "", "No answer hint leaked for Dragonfire")
	player._on_interact()
	await ticks(20)
	check(player.held_item == sample, "Picked up Dragonfire via interact")
	var cam_pos: Vector3 = player.camera.global_position
	var cam_back: Vector3 = player.camera.global_transform.basis.z.normalized()
	var to_cam: Vector3 = (cam_pos - sample.global_position).normalized()
	var front_z := sample.global_transform.basis.z.normalized()
	var cam_dist: float = cam_pos.distance_to(sample.global_position)
	check(front_z.dot(cam_back) > 0.99 and front_z.dot(to_cam) > 0.80, "Held dragon label faces player camera (cam_dot=%.3f eye_dot=%.3f)" % [front_z.dot(cam_back), front_z.dot(to_cam)])
	check(cam_dist > 0.50, "Held clearance from camera (%.3f m)" % cam_dist)
	print("MEASURED_HELD dist_to_cam=%.4f m front_dot_cam_z=%.4f front_dot_eye=%.4f hold_local=%s" % [cam_dist, front_z.dot(cam_back), front_z.dot(to_cam), str(player.hold_point.position)])
	drop_held()

	# 4. Neutral preview across all 9 recipe/row pairs
	progress(0, 0)
	var changes := [0]
	for slot in cabinet.slots:
		slot.contents_changed.connect(func(): changes[0] += 1)
	for i in 3:
		var item: Item = bottles[i][0]
		hold(item)
		for j in 3:
			var slot: Area3D = cabinet.rows[j].slots[2]
			await aim_slot(slot)
			check(cabinet.accepts_at(slot, item.data) == (i == j), "Exact row rule %d/%d" % [i, j])
			check(player.is_on_floor() and player.aimed_slot == slot and player.placement_ghost != null and player.placement_ghost.visible, "Neutral preview visible %d/%d" % [i, j])
			if player.placement_ghost:
				check(player.placement_ghost.global_transform.is_equal_approx(slot.global_transform * item.snap_transform(slot)), "Ghost transform matches snap %d/%d" % [i, j])
				check(player.placement_ghost.get_children().all(func(part): return part is MeshInstance3D and part.material_override.albedo_color.is_equal_approx(NEUTRAL_COLOR)), "Neutral tint identical %d/%d" % [i, j])
				if i == 0:
					var ghost_children: Array = player.placement_ghost.get_children()
					var ghost_non_null := ghost_children.filter(func(p): return p.mesh != null)
					check(ghost_non_null.size() == 13, "Dragonfire ghost has all 13 meshes (got %d)" % ghost_non_null.size())
			check(slot.mesh.material_overlay == null, "No slot box overlay")
			progress(0, 0)
		drop_held()
	check(changes[0] == 0, "Previewing never alters slot contents")

	# 5. Wrong placements (both Ember in Top and Dragonfire in Middle) + reversible error clear
	var wrong_ember: Item = bottles[1][0]
	hold(wrong_ember)
	var top0: Area3D = cabinet.rows[0].slots[0]
	await aim_slot(top0)
	player._on_interact()
	await ticks(16)
	check(top0.occupant == wrong_ember and cabinet.rows[0].state == 1 and cabinet.rows[1].state == 0, "Ember in Top triggers isolated row 0 error")
	progress(0, 0)
	await aim_slot(top0)
	player._on_interact()
	check(player.held_item == wrong_ember and top0.is_empty() and cabinet.rows[0].state == 0, "Retrieving wrong Ember clears row 0 error")
	drop_held()

	var wrong_dragon: Item = bottles[0][0]
	hold(wrong_dragon)
	var mid0: Area3D = cabinet.rows[1].slots[0]
	await aim_slot(mid0)
	player._on_interact()
	await ticks(16)
	check(mid0.occupant == wrong_dragon and cabinet.rows[1].state == 1 and cabinet.rows[0].state == 0, "Dragonfire in Middle triggers isolated row 1 error")
	progress(0, 0)
	await aim_slot(mid0)
	player._on_interact()
	check(player.held_item == wrong_dragon and mid0.is_empty() and cabinet.rows[1].state == 0, "Retrieving wrong Dragonfire clears row 1 error")
	drop_held()

	# 6. Fill all 15 slots (all 5 Dragonfire top-row + 10 procedural middle/bottom)
	var count := 0
	var max_deck_err := 0.0
	for i in 3:
		for j in 5:
			var item: Item = bottles[i][j]
			var slot: Area3D = cabinet.rows[i].slots[j]
			hold(item)
			await aim_slot(slot)
			check(player.aimed_slot == slot and player.placement_ghost != null and player.placement_ghost.visible, "Preview before place %s" % slot.name)
			var before: Array = []
			for part in player.placement_ghost.get_children():
				before.append([part.mesh, part.global_transform])
			player._on_interact()
			await ticks(16)
			check(slot.occupant == item and player.held_item == null and not player.placement_ghost.visible, "Placed %s" % slot.name)
			check(item.mesh.scale.is_equal_approx(Vector3.ONE), "Settle tween finished at scale 1 on %s" % slot.name)
			var geometry := item.find_children("*", "MeshInstance3D", true, false).filter(func(p): return p.is_visible_in_tree())
			check(geometry.size() == before.size(), "All visible meshes previewed on %s" % slot.name)
			for k in mini(geometry.size(), before.size()):
				check(geometry[k].mesh == before[k][0] and geometry[k].global_transform.is_equal_approx(before[k][1]), "Ghost matches settled mesh %d on %s" % [k, slot.name])
			if i == 0:
				var slot_box := combined_mesh_aabb_in(item, slot)
				max_deck_err = maxf(max_deck_err, absf(slot_box.position.y))
				check(absf(slot_box.position.y) <= TOL, "Dragonfire base rests on shelf deck on %s (y=%.6f)" % [slot.name, slot_box.position.y])
				var cab_front := cabinet.global_transform.basis.z.normalized()
				check(item.global_transform.basis.z.normalized().dot(cab_front) > 0.999, "Dragonfire faces out of cabinet on %s" % slot.name)
			count += 1
			progress(count, int(count == 15))
		check(cabinet.rows[i].state == 2, "Row %d restored" % i)
	check(cabinet.is_complete and not paused, "Fire cabinet complete, no premature hall win")

	# Measure top-row neighbor spacing, sidewall & lintel clearances in cabinet space
	var top_boxes: Array[AABB] = []
	for j in 5:
		top_boxes.append(combined_mesh_aabb_in(bottles[0][j], cabinet))
	var min_neighbor_gap := 999.0
	for j in 4:
		min_neighbor_gap = minf(min_neighbor_gap, top_boxes[j + 1].position.x - top_boxes[j].end.x)
	var left_wall_gap := top_boxes[0].position.x - (-0.525)
	var right_wall_gap := 0.525 - top_boxes[4].end.x
	var lintel_headroom := (1.603 - 0.028) - top_boxes[0].end.y
	var back_gap := top_boxes[0].position.z - (-0.173 + 0.015)
	check(min_neighbor_gap > 0.08, "Neighbor gap > 80 mm (%.4f m)" % min_neighbor_gap)
	check(left_wall_gap > 0.04 and right_wall_gap > 0.04, "Sidewall gaps > 40 mm (L=%.4f R=%.4f)" % [left_wall_gap, right_wall_gap])
	check(lintel_headroom > 0.12, "Lintel headroom > 120 mm (%.4f m)" % lintel_headroom)
	check(back_gap > 0.15, "Back clearance > 150 mm (%.4f m)" % back_gap)
	print("MEASURED_SHELF max_deck_err=%.6f m neighbor_gap=%.4f m side_L=%.4f m side_R=%.4f m headroom=%.4f m back_gap=%.4f m" % [max_deck_err, min_neighbor_gap, left_wall_gap, right_wall_gap, lintel_headroom, back_gap])

	# 7. Removal & replacement (15 -> 14 -> 15) + rapid mid-tween retrieval on top row with occupied neighbors
	var top_mid: Area3D = cabinet.rows[0].slots[2]
	var dragon_mid: Item = bottles[0][2]
	await aim_slot(top_mid)
	player._on_interact()
	check(top_mid.is_empty() and player.held_item == dragon_mid and not cabinet.is_complete and cabinet.rows[0].state == 0 and cabinet.rows[1].state == 2 and cabinet.rows[2].state == 2, "Retrieve Top3 between occupied neighbors (15 -> 14)")
	progress(14, 0)

	# Re-place and immediately retrieve after 3 ticks (mid-0.16s settle tween)
	await aim_slot(top_mid)
	player._on_interact()
	await ticks(3)
	await aim_slot(top_mid)
	player._on_interact()
	check(top_mid.is_empty() and player.held_item == dragon_mid and dragon_mid.mesh.scale.is_equal_approx(Vector3.ONE), "Rapid mid-tween retrieval cancels tween and resets scale to 1.0")
	progress(14, 0)

	# Re-place and settle (14 -> 15)
	await aim_slot(top_mid)
	player._on_interact()
	await ticks(16)
	check(top_mid.occupant == dragon_mid and cabinet.is_complete and cabinet.rows[0].state == 2, "Replaced Top3 restores completion (14 -> 15)")
	progress(15, 1)

	# 8. Occupied target & oversized target checks
	var tome: Item = stock.filter(func(it): return it.data.category == ItemData.Category.TOME)[0]
	hold(tome)
	await aim_slot(top_mid)
	player._on_interact()
	check(player.held_item == tome and top_mid.occupant == dragon_mid, "Occupied Dragonfire slot refuses replacement")
	drop_held()

	await aim_slot(top_mid)
	player._on_interact()
	var pulled: Item = player.held_item
	drop_held()
	pulled.global_position = Vector3(11.0, 1.0, -5.0)
	hold(tome)
	await aim_slot(top_mid)
	check(not player.placement_ghost.visible, "Oversized Tome shows no ghost on Fire slot")
	player._on_interact()
	check(player.held_item == tome and top_mid.is_empty(), "Oversized Tome refused on empty Fire slot")
	drop_held()
	hold(pulled)
	await aim_slot(top_mid)
	player._on_interact()
	await ticks(16)
	progress(15, 1)

	# 9. Ordinary interaction intact (Nature potion + Verdant Tonic cabinet)
	var nature_potion: Item = stock.filter(func(it): return it.data.id == &"potion_nature")[0]
	check(player._describe(nature_potion).begins_with("Verdant Tonic"), "Ordinary potion HUD hint intact")
	var nat_slot: Area3D = nature_cabinet.slots[0]
	hold(nature_potion)
	player.global_position = nature_cabinet.to_global(Vector3(nat_slot.position.x, 1.0, 1.85))
	player.velocity = Vector3.ZERO
	await ticks(3)
	player.camera.look_at(nat_slot.shape.global_position)
	await ticks(3)
	player.ray.force_raycast_update()
	player._on_interact()
	await ticks(16)
	check(nat_slot.occupant == nature_potion, "Ordinary Nature potion placed on Verdant Tonic shelf")
	progress(16, 1)
	player._on_interact()
	await ticks(3)
	check(player.held_item == nature_potion and nat_slot.is_empty(), "Ordinary Nature potion retrieved")
	drop_held()
	progress(15, 1)

	print("DRAGONFIRE REVIEW %s (%d checks, %d failed)" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(int(failures > 0))
