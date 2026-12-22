extends SceneTree
## godot --headless --path . --fixed-fps 60 --script staging/containers/weapon_rack/check_playable_fit.gd
const HALL := "res://staging/containers/weapon_rack/weapon_rack_playable_fit.tscn"
const APPROVED := preload("res://staging/containers/weapon_rack/weapon_rack_review.tscn")
const RULE := preload("res://data/rules/rule_weapon.tres")
const IDS := [&"weapon_fire", &"weapon_frost", &"weapon_nature"]
var baseline := "--baseline" in OS.get_cmdline_user_args()
var capture := "--capture" in OS.get_cmdline_user_args()
var player: CharacterBody3D
var racks: Array[Node3D] = []
var slots: Array[Area3D] = []
var weapons: Array[Item] = []
var checks := 0
var failures := 0
var contacts := 0
var misses := 0

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error(message)

func ticks(n: int) -> void:
	for i in n:
		await physics_frame

func shot(label: String) -> void:
	if not capture:
		return
	await RenderingServer.frame_post_draw
	var path := HALL.get_base_dir() + "/playable_views/" + label + ".jpg"
	check(root.get_texture().get_image().save_jpg(path, 0.96) == OK, path)

func parts(item: Item) -> Array:
	return item.find_children("*", "MeshInstance3D", true, false).filter(func(p): return p.is_visible_in_tree())

# Triangle extrema in a slab occur at vertices or clipped edges. Boxes have no vertices over the hooks.
func slab(faces: PackedVector3Array, axis: int, low: float, high: float) -> Vector2:
	var span := Vector2(INF, -INF)
	for i in faces.size():
		var a := faces[i]
		var b := faces[i - 2 if i % 3 == 2 else i + 1]
		if a[axis] >= low and a[axis] <= high:
			span.x = minf(span.x, a.y)
			span.y = maxf(span.y, a.y)
		if a[axis] == b[axis]:
			continue
		for edge in [low, high]:
			var t := inverse_lerp(a[axis], b[axis], edge)
			if t >= 0 and t <= 1:
				var y := lerpf(a.y, b.y, t)
				span.x = minf(span.x, y)
				span.y = maxf(span.y, y)
	return span

func measure(item: Item, slot: Area3D, sample: String) -> void:
	check(item.size.is_equal_approx(item.collision.shape.size) and item.scale.is_equal_approx(Vector3.ONE), "collision matches size; unscaled root")
	check(is_equal_approx(item.position.y, item.size.x / 2) and item.transform.basis.y.is_equal_approx(Vector3.RIGHT), "half-width lift and right-facing axis")
	var faces := PackedVector3Array()
	for part in parts(item):
		var local: Transform3D = slot.global_transform.affine_inverse() * part.global_transform
		faces.append_array(local * part.mesh.get_faces())
	var bounds := AABB(faces[0], Vector3.ZERO)
	for p in faces:
		bounds = bounds.expand(p)
	check(bounds.position.x >= -0.69 and bounds.end.x <= 0.69 and bounds.position.z > -0.044 and bounds.end.z < 0.044, "post/throat envelope")
	check(bounds.position.y > -0.18 and bounds.end.y < 0.18, "separate tiers")
	var rack := slot.get_parent().get_parent()
	var flat := Vector2.ZERO
	var surface := Vector2.ZERO
	for k in 2:
		var side: float = [-0.2, 0.2][k]
		var mount: MeshInstance3D = rack.find_child("Mount_T%d_%s" % [slot.get_index() + 1, ["L", "R"][k]], true, false)
		var xf := slot.global_transform.affine_inverse() * mount.global_transform
		check(xf.origin.distance_to(Vector3(side, 0, 0)) < 0.00001, "brass saddle origin")
		var brass := xf * mount.mesh.get_faces()
		var top := slab(brass, 2, 0, 0).y
		check(absf(top) < 0.0001, "saddle plane")
		# Flat bearing is 22 mm wide. Sword stays inside flat Z; boxes span the heel and lip.
		var bottom := slab(faces, 0, side - 0.011, side + 0.011).x
		flat[k] = (bottom - top) * 1000
		surface[k] = flat[k]
		if item.data.model == null:
			# Exclude upper backplate rivet above the box. Clip the actual hook to box depth.
			var hook := PackedVector3Array()
			for i in range(0, brass.size(), 3):
				if minf(brass[i].y, minf(brass[i+1].y, brass[i+2].y)) < bounds.end.y:
					hook.append_array(brass.slice(i, i+3))
			surface[k] = (bottom - slab(hook, 2, bounds.position.z, bounds.end.z).y) * 1000
		else:
			check(bounds.position.z >= -0.034 and bounds.end.z <= 0.038, "model inside saddle depth")
			check(is_finite(flat[k]) and absf(flat[k]) < 15, "sword crosses bearing")
		contacts += 1
		misses += int(absf(surface[k]) > 1.0)
	print("FIT ", slots.find(slot)+1, " ", item.name, " ", sample, " lift=", item.position.y*1000, " flat=", flat, " surface=", surface, " bounds=", bounds)

func aim(point: Vector3) -> void:
	player.look_at(Vector3(point.x, player.position.y, point.z))
	player.camera.look_at(point)
	await ticks(3)
	player.ray.force_raycast_update()

func stand(rack: Node3D, x: float, z := 1.8) -> void:
	player.position = rack.to_global(Vector3(x, 1.01, z))
	player.velocity = Vector3.ZERO
	await ticks(5)
	check(player.is_on_floor() and absf(rack.to_local(player.position).x - x) < 0.02, "standing position")

func interact() -> void:
	for pressed in [true, false]:
		var event := InputEventAction.new()
		event.action = "interact"
		event.pressed = pressed
		Input.parse_input_event(event)
		await process_frame
	await ticks(3)

func progress(n: int, done: int) -> void:
	check(current_scene.get_node("HUD/Progress/ItemsLabel").text == "Items sorted: %d / 45" % n, "sorted %d" % n)
	check(current_scene.get_node("HUD/Progress/ContainersLabel").text == "Containers completed: %d / 15" % done, "completed %d" % done)

func present(item: Item) -> void:
	item.global_transform = Transform3D(Basis.IDENTITY, player.position - Vector3(0, 0, 0.8))
	await aim(item.global_position)
	check(player.aimed_item == item, "pickup ray " + item.name)
	await interact()
	check(player.held_item == item and item.collision_layer == 0, "pickup " + item.name)

func place(item: Item, slot: Area3D, sample: String) -> void:
	await aim(slot.shape.global_position)
	check(player.ray.get_collider() == slot and player.aimed_slot == slot, "empty ray " + str(slot.get_path()))
	var ghost: Node3D = player.placement_ghost
	var before := []
	var target := slot.global_transform * item.snap_transform(slot)
	if baseline:
		check(slot.mesh.material_overlay != null and ghost == null, "approved box highlight")
	else:
		check(ghost != null and ghost.visible and slot.mesh.material_overlay == null, "neutral preview")
		if ghost:
			check(ghost.global_transform.is_equal_approx(target), "ghost root")
			for part in ghost.get_children():
				before.append([part.mesh, part.global_transform])
	if capture and sample == "spawn" and slots.find(slot) == 0:
		await shot("preview")
	await interact()
	for frame in 15:
		if sample.is_empty() and item.data.category == ItemData.Category.WEAPON:
			for part in parts(item):
				var box: AABB = (slot.global_transform.affine_inverse() * part.global_transform) * part.get_aabb()
				check(box.position.x > -0.72 and box.end.x < 0.72 or box.position.z > 0.12, "snap clears posts")
		await physics_frame
	check(slot.occupant == item and player.held_item == null and item.global_transform.is_equal_approx(target), "settled snap " + item.name)
	if not baseline:
		var actual := parts(item)
		check(ghost != null and not ghost.visible and actual.size() == before.size(), "ghost hidden and complete")
		for i in mini(before.size(), actual.size()):
			check(actual[i].mesh == before[i][0] and actual[i].global_transform.is_equal_approx(before[i][1]), "settled mesh matches ghost")
	if not sample.is_empty():
		measure(item, slot, sample)

func setup() -> void:
	var hall := load(HALL).instantiate() as Node3D
	for i in 3:
		var rack := hall.get_node("ArmoryZone/ShelfWeapon%d" % (i+1)) as Node3D
		if baseline:
			var original := APPROVED.instantiate() as Node3D
			original.transform = rack.transform
			original.rule = rack.rule
			var parent := rack.get_parent()
			var index := rack.get_index()
			parent.remove_child(rack)
			original.name = rack.name
			rack.free()
			parent.add_child(original)
			parent.move_child(original, index)
			rack = original
		racks.append(rack)
	root.add_child(hall)
	current_scene = hall
	player = hall.get_node("Player")
	var stock := get_nodes_in_group("item")
	check(stock.size() == 45 and get_node_count_in_group("slot") == 45 and get_node_count_in_group("shelf") == 15, "hall totals")
	for item in stock:
		item.freeze = true
		item.land_sound.stream = null
	for i in 3:
		var rack := racks[i]
		var sign_node = rack.get_node("Sign")
		check(rack.position == Vector3(-10 + 2.5*i, 0, -12) and rack.slots.size() == 3 and rack.rule == RULE, "rack mapping")
		if i == 0:
			var materials := {}
			var textures := {}
			var meshes := rack.get_node("RackModel").find_children("*", "MeshInstance3D", true, false)
			for part in meshes:
				for index in part.mesh.get_surface_count():
					var mat: StandardMaterial3D = part.get_active_material(index)
					materials[mat.resource_name] = true
					for texture in [mat.albedo_texture, mat.roughness_texture, mat.normal_texture]:
						if texture:
							textures[texture.resource_path.get_file()] = true
			print("Rack materials: ", materials.keys(), " textures: ", textures.keys())
			check(meshes.size() == 78 and materials.size() == 7 and textures.size() == 14, "rack dependency counts")
		check(rack.find_children("*", "Label3D", true, false).size() == 1 and sign_node.visible and sign_node.text == "Weapons" and not sign_node.icon_mode, "one neutral plaque")
		for mount in rack.get_node("PlaqueMount").get_children():
			check(mount.get_child_count() == 0, "no icons")
		check(rack.get_node("Structure").get_child_count() == 5 and rack.get_node("Structure").collision_layer & player.ray.collision_mask == 0, "blocker bypassed by ray")
		var group := stock.filter(func(it): return it.data.id == IDS[i])
		check(group.size() == 3, "three " + IDS[i])
		weapons.append_array(group)
		for j in 3:
			var slot: Area3D = rack.slots[j]
			slots.append(slot)
			check(slot.is_empty() and slot.size_class == ItemData.SizeClass.LONG and slot.neutral_preview != baseline, "LONG slot")
			check(slot.position.is_equal_approx(Vector3(0, 0.47 + 0.4*j, 0.111)) and slot.snap_rotation_degrees.is_equal_approx(Vector3(0,0,-90)) and slot.snap_offset == Vector3.ZERO, "pose")
			check(slot.shape.shape.size.is_equal_approx(Vector3(0.62,0.1,0.14)) and slot.shape.position == Vector3(0,0.05,0), "interaction box")
	progress(0,0)

func inspect_views() -> void:
	await stand(racks[1], 0, 3.0)
	await aim(racks[1].to_global(Vector3(0, 1.05, 0)))
	await shot("stocked")
	await stand(racks[1], -0.65, 1.8)
	await aim(slots[4].shape.global_position)
	await shot("side")
	await stand(racks[1], 0.65)
	await aim(slots[5].shape.global_position)
	await shot("right")
	# Diagnostic close-ups only: no player movement or reach claim for these views.
	current_scene.get_node("HUD").hide()
	player.ray.enabled = false
	player.camera.fov = 42
	for k in 2:
		var slot := slots[k]
		player.camera.global_position = slot.to_global(Vector3(0, -0.08, 0.47))
		player.camera.look_at(slot.global_position + Vector3(0, 0.015, 0))
		await ticks(4)
		await shot(["sword", "box"][k])

func exercise() -> void:
	for i in 9:
		var rack := racks[i/3]
		var slot := slots[i]
		var item: Item = slot.occupant
		var label := "%s/%s" % [rack.name, slot.name]
		for x in [0.0, -0.65, 0.65]:
			await stand(rack, x)
			await aim(slot.shape.global_position)
			check(player.aimed_item == item and parts(item)[0].material_overlay != null, "occupied ray " + label)
			await interact()
			check(player.held_item == item and slot.is_empty() and not rack.is_complete and rack.get_node("Sign").modulate == Color("391b10"), "reversed " + label)
			progress(8, 2)
			if x == 0.0:
				await aim(player.position + Vector3(0, 0.7, 2))
				await ticks(45)
				await interact()
				check(not item.freeze and player.held_item == null and item.collision_layer == 4, "free drop " + label)
				await ticks(90)
				await aim(item.global_position)
				await interact()
				check(player.held_item == item, "re-pick " + label)
			await place(item, slot, "")
			check(rack.is_complete and rack.get_node("Sign").modulate == Color("126136") and current_scene.get_node("HUD/CompletionLabel").visible, "restored " + label)
			progress(9, 3)
			if failures:
				return
	for rack in racks:
		await stand(rack, 0)
		await aim(rack.to_global(Vector3(0,1,0)))
		Input.action_press("move_forward")
		await ticks(38)
		Input.action_release("move_forward")
		var z := rack.to_local(player.position).z
		print("STOP ", rack.name, " z=", z)
		check(z > 0.62 and z < 0.75, "front blocker")
		# At the stop, a level gaze puts HoldPoint just in front of the recessed backing.
		var close_slot: Area3D = rack.slots[racks.find(rack)]
		var held: Item = close_slot.occupant
		await aim(close_slot.shape.global_position)
		await interact()
		check(player.held_item == held, "close pickup")
		await aim(player.camera.global_position + Vector3.FORWARD)
		await ticks(45)
		var visual: MeshInstance3D = parts(held)[0]
		var points: PackedVector3Array = rack.global_transform.affine_inverse() * visual.global_transform * visual.mesh.get_faces()
		var held_box := AABB(points[0], Vector3.ZERO)
		var backing_z := INF
		for p in points:
			held_box = held_box.expand(p)
			if p.y < 1.55:
				backing_z = minf(backing_z, p.z)
		print("HELD at stop ", held.name, " rack-local ", held_box, " backing mm=", (backing_z - 0.055)*1000)
		await stand(rack, 0)
		await place(held, close_slot, "")
	await stand(racks[0], 0, 1.55)
	player.rotation = Vector3.ZERO
	Input.action_press("move_right")
	await ticks(76)
	Input.action_release("move_right")
	check(player.position.distance_to(racks[2].to_global(Vector3(0, 1, 1.55))) < 0.15, "walk stocked frontage")
	var armor: Item = get_nodes_in_group("item").filter(func(it): return it.data.size_class == ItemData.SizeClass.LARGE)[0]
	await present(armor)
	await aim(slots[7].shape.global_position)
	await interact()
	check(player.held_item == armor and current_scene.get_node("HUD/HintLabel").text == "That spot is taken", "occupied refusal")
	var removed: Item = slots[7].occupant
	removed.pick_up(player.hold_point)
	removed.drop()
	removed.freeze = true
	removed.global_position = Vector3(0, 4, 0)
	await aim(slots[7].shape.global_position)
	check(player.aimed_slot == slots[7] and (not player.placement_ghost or not player.placement_ghost.visible), "no oversized ghost")
	await interact()
	check(player.held_item == armor and slots[7].is_empty() and current_scene.get_node("HUD/HintLabel").text == "Too big for this shelf", "LARGE rejection")
	armor.drop()
	armor.freeze = true
	armor.global_position = Vector3(0, 5, 0)
	player.held_item = null
	var tome: Item = get_nodes_in_group("item").filter(func(it): return it.data.category == ItemData.Category.TOME)[0]
	await present(tome)
	await place(tome, slots[7], "")
	progress(8, 2)
	await interact()
	check(player.held_item == tome, "wrong category retrievable")
	tome.drop()
	tome.freeze = true
	tome.global_position = Vector3(0, 6, 0)
	player.held_item = null

func matrix() -> void:
	# Rotate all nine hall instances through each tier. Resize only instance-local boxes, never ItemData.
	for factor in [0.95, 1.0, 1.05]:
		for shift in 3:
			for slot in slots:
				if not slot.is_empty():
					var old: Item = slot.occupant
					old.pick_up(player.hold_point)
					old.drop()
					old.freeze = true
			for i in 9:
				var item := weapons[((i+shift)%3)*3 + i/3]
				item.size = item.data.size * factor
				item.collision.shape.size = item.size
				item.mesh.mesh.size = item.size
				item.global_position = Vector3(i, 4, 0)
			for i in 9:
				var item := weapons[((i+shift)%3)*3 + i/3]
				await stand(racks[i/3], 0)
				await present(item)
				await place(item, slots[i], str(factor))
				if failures:
					return
			progress(9,3)

func finish_hall() -> void:
	var pool := get_nodes_in_group("item").filter(func(it): return not it.get_parent().is_in_group("slot"))
	var fire = current_scene.get_node("ApothecaryZone/ShelfPotion1")
	check(fire.rows.size() == 3 and fire.slots.size() == 15, "Fire rows")
	for row in 3:
		var id: StringName = [&"potion_fire", &"potion_ember", &"potion_live_lava"][row]
		var bottles := pool.filter(func(it): return it.data.id == id)
		check(bottles.size() == 5, "Fire stock")
		for slot in fire.slots:
			check(slot.neutral_preview and fire.accepts_at(slot, bottles[0].data) == (slot.get_index()/5 == row), "Fire identity")
	for shelf in get_nodes_in_group("shelf"):
		for slot in shelf.slots:
			if not slot.is_empty():
				continue
			var index := pool.find_custom(func(it): return slot.accepts(it) and shelf.accepts_at(slot, it.data))
			check(index >= 0, "remaining stock")
			if index < 0:
				return
			slot.place(pool.pop_at(index))
	progress(45, 15)
	check(pool.is_empty() and fire.is_complete and paused and current_scene.get_node("HUD/WinLabel").visible, "win pause")
	await scene_changed
	check(current_scene.scene_file_path == "res://scenes/end.tscn", "end route")

func run() -> void:
	create_timer(180).timeout.connect(func(): push_error("Rack timeout"); quit(1))
	seed(421)
	setup()
	await ticks(6)
	for i in 9:
		var item := weapons[(i%3)*3 + i/3]
		await stand(racks[i/3], 0)
		await present(item)
		await ticks(45)
		check(item.get_parent() == player.hold_point and item.position.length() < 0.001 and item.quaternion.angle_to(Quaternion.IDENTITY) < 0.002, "held pose")
		check(current_scene.get_node("HUD/HintLabel").text.contains(item.data.display_name), "held label")
		await place(item, slots[i], "spawn")
		progress(i+1, (i+1)/3)
	if capture:
		await inspect_views()
	else:
		await exercise()
		if not failures:
			await matrix()
		check(contacts == 180, "complete matrix")
		if "--require-fit" in OS.get_cmdline_user_args():
			check(misses == 0, "Support contact exceeds 1 mm")
	if player.placement_ghost:
		player.placement_ghost.queue_free()
		await ticks(2)
	if not capture and failures == 0:
		await finish_hall()
	print("RACK baseline=",baseline," checks=",checks," failures=", failures," contacts=",contacts," outside_1mm=",misses)
	current_scene.queue_free()
	await ticks(3)
	quit(int(failures > 0))
