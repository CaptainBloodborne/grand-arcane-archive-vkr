extends "res://tests/check_fire_apothecary.gd"

const PREVIEW := "res://staging/gameplay/preview/fire_apothecary_preview.tscn"
const TOLERANCE := 0.001
var worst := 0.0
var changes := 0
var ghost: MeshInstance3D
var shots := false

func _run() -> void:
	create_timer(90).timeout.connect(func():
		push_error("Placement preview timeout")
		quit(1))
	shots = "--shots" in OS.get_cmdline_user_args()
	var done = await play()
	var passed: bool = done == true and failed == 0
	print("Worst slot-space deviation: %.9f m" % worst)
	print("PLACEMENT PREVIEW ", "PASS" if passed else "FAIL", " (", checks, " checks, ", failed, " failed)")
	quit(0 if passed else 1)

func capture(label: String) -> void:
	if not shots: return
	await ticks(20)
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	check(image.save_png("res://docs/reviews/gameplay/placement_preview/views/%s.png" % label) == OK, "Capture " + label)

func load_trial(path: String, reload := false) -> bool:
	var old := current_scene.get_instance_id() if current_scene else 0
	var previous : WeakRef = weakref(ghost) if ghost else null
	if reload:
		press(&"reload")
	elif change_scene_to_file(path) != OK:
		return check(false, "Cannot load " + path)
	for frame in 120:
		await process_frame
		if current_scene and current_scene.get_instance_id() != old: break
	if not check(current_scene != null and current_scene.scene_file_path == path and current_scene.get_instance_id() != old, "Transition to " + path): return false
	level = current_scene
	player = level.get_node("Player")
	stock = get_nodes_in_group("item")
	await ticks(32)
	if previous: check(previous.get_ref() == null, "Old projection freed")
	progress(0)
	if path == PREVIEW:
		ghost = player.projection
		check(not ghost.visible and ghost.get_child_count() == 1, "One hidden projection on load")
		for part in [ghost, player.emblem]:
			check(part is MeshInstance3D and part.get_script() == null and not part.is_in_group("item") and not part.is_in_group("slot") and part.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "Visual-only node")
		for slot in get_nodes_in_group("slot"):
			slot.contents_changed.connect(func(): changes += 1)
		level.completion_changed.connect(func(value): transitions.append(value))
	return check(stock.size() == 15 and get_node_count_in_group("slot") == 15, "Unchanged stock and slots")

func aim(target: Node3D, loose := false, offset := Vector3.ZERO) -> bool:
	player.global_position = Vector3(11.94,1,4.48) if loose else level.cabinet.to_global(Vector3(0,1,1.85))
	player.velocity = Vector3.ZERO
	await ticks(3)
	var point: Vector3 = target.get_node("CollisionShape3D").global_position + offset
	player.camera.look_at(point)
	await ticks(2)
	var hit = player.ray.get_collider()
	return check(player.is_on_floor() and player.camera.global_position.distance_to(point) <= 2.5 and (hit == target or (not loose and hit == target.occupant)), "Ray aimed at %s hit %s" % [target.get_path(), hit])

func use(target: Node3D, loose := false) -> bool:
	if not await aim(target, loose): return false
	if loose:
		check(player.aimed_item == target and target.mesh.material_overlay != null, "Pickup highlight")
	if ghost: check(not ghost.visible, "No ghost before pickup")
	press(&"interact")
	return true

func geometry(body: MeshInstance3D, slot: Node3D) -> Array:
	var result := []
	for part: MeshInstance3D in [body, body.get_child(0)]:
		var pose := slot.global_transform.affine_inverse() * part.global_transform
		result.append([part.mesh, pose, pose * part.get_aabb()])
		check(part.is_visible_in_tree(), "Visible geometry " + str(part.get_path()))
	return result

func compare(before: Array, after: Array) -> void:
	for i in 2:
		var a: Transform3D = before[i][1]
		var b: Transform3D = after[i][1]
		var box: AABB = before[i][2]
		var actual: AABB = after[i][2]
		check(before[i][0] == after[i][0] and a.basis.is_equal_approx(b.basis), "Mesh and orientation %d" % i)
		worst = maxf(worst, a.origin.distance_to(b.origin))
		worst = maxf(worst, box.position.distance_to(actual.position))
		worst = maxf(worst, box.end.distance_to(actual.end))
	check(absf(before[0][2].position.y) <= TOLERANCE and worst <= TOLERANCE, "Deck contact and settled alignment: %s m" % worst)

func projected(slot: Node) -> bool:
	return check(ghost.visible and player.aimed_slot == slot and player.held_item.mesh.is_visible_in_tree() and ghost.mesh == player.held_item.mesh.mesh and ghost.global_position.distance_to(slot.global_position) < TOLERANCE and slot.mesh.material_overlay == null, "Projection at " + str(slot.name))

func commit(slot: Node, label := "") -> bool:
	if not await aim(slot) or not projected(slot): return false
	var item: Item = player.held_item
	var before := geometry(ghost, slot)
	if label: await capture(label)
	press(&"interact")
	if not check(not ghost.visible and slot.occupant == item and player.held_item == null, "Immediate hide and exact placement"): return false
	await ticks(16)
	compare(before, geometry(item.mesh, slot))
	return true

func neutral(i: int) -> bool:
	var first := []
	var material: StandardMaterial3D = ghost.material_override
	var initial := changes
	var count: int = player.get_child_count()
	for j in [1,2,0]:
		var slot = level.rows[j].slots[0]
		if not await aim(slot) or not projected(slot): return false
		var shape := geometry(ghost, slot)
		if first.is_empty(): first = shape
		else: compare(first, shape)
		check(ghost.material_override == material and player.emblem.material_override == material and is_equal_approx(material.albedo_color.a, 0.35) and not material.no_depth_test, "Neutral material")
		if i == 1 and j != 0: await capture("matching" if j == 1 else "mismatching")
	for step in 18:
		var target = level.rows[step%3].slots[step%5]
		player.camera.look_at(target.shape.global_position)
		await ticks(2)
		if not projected(target): return false
	check(player.get_child_count() == count and player.projection == ghost and ghost.get_child_count() == 1, "Stable projection count")
	check(changes == initial and transitions.is_empty() and get_node_count_in_group("item") == 15 and get_nodes_in_group("slot").all(func(s): return s.is_empty() and s.mesh.material_overlay == null), "No filing or rectangles")
	check(stock.all(func(it): return not it.land_sound.playing) and player._hint.is_empty() and level.get_node("HUD/Crosshair/ColorRect").is_visible_in_tree(), "No landing audio or description")
	for j in 3:
		ink(j,0)
		check(level.rows[j].pulse == null, "No aiming pulse")
	progress(0)
	return true

func edge_cases() -> bool:
	var bottom = level.rows[2].slots[0]
	if not await take(1) or not await neutral(1): return false
	if not await commit(bottom, "before"): return false
	await capture("after")
	ink(2,1)
	progress(0)
	if not await retrieve(bottom): return false
	ink(2,0)
	if not await aim(bottom) or not projected(bottom): return false
	var held: Item = player.held_item
	# Change only the held reference for one fixture; keep the ray on this slot.
	var alternate: Item = stock.filter(func(it): return it.data.id == IDS[0]).front()
	player.held_item = alternate
	await ticks(2)
	check(ghost.visible and ghost.mesh == alternate.mesh.mesh, "Same target, changed held mesh")
	player.held_item = held
	await ticks(2)
	if not projected(bottom): return false
	var original := held.data
	held.data = original.duplicate()
	held.data.size_class = ItemData.SizeClass.LARGE
	await ticks(2)
	check(not ghost.visible, "Same slot no longer fits")
	press(&"interact")
	check(player.held_item == held and bottom.is_empty() and player._hint == "Too big for this shelf", "Size refusal")
	held.data = original
	await ticks(2)
	if not projected(bottom): return false
	player.global_position = level.cabinet.to_global(Vector3(0,1,3.2))
	await ticks(3)
	check(not ghost.visible and player.is_on_floor(), "Out of reach")
	if not await aim(bottom): return false
	player.camera.look_at(player.camera.global_position + Vector3.LEFT)
	await ticks(2)
	check(not ghost.visible, "Aim lost")
	press(&"interact")
	check(not ghost.visible and not held.is_held and player.held_item == null, "Drop")
	if not await load_trial(PREVIEW,true): return false
	for i in [0,2]:
		if not await take(i) or not await neutral(i) or not await load_trial(PREVIEW,true): return false
	return true

func play() -> bool:
	for path in [TRIAL, PREVIEW]:
		var uid := ResourceLoader.get_resource_uid(path)
		check(uid != -1 and ResourceUID.get_id_path(uid) == path, "UID " + path)
	if not await load_trial(TRIAL) or not await take(1): return false
	var original = level.rows[1].slots[0]
	if not await aim(original): return false
	check(original.mesh.material_overlay != null, "Original rectangle")
	await capture("rectangle")
	if not await load_trial(PREVIEW) or not await edge_cases(): return false
	# Aim-only audio checks above use live streams. Avoid dummy-driver Ogg buildup on fill.
	if not shots:
		for item in stock: item.land_sound.stream = null
	for i in 3:
		for j in [0,4,1,3,2]:
			var slot = level.rows[i].slots[j]
			if not await take(i): return false
			if i == 0 and j == 4:
				var occupied = level.rows[0].slots[0]
				var held: Item = player.held_item
				for height in [0.09,-0.05]:
					if not await aim(occupied,false,Vector3.UP*height): return false
					check(player.ray.get_collider() == (occupied if height > 0 else occupied.occupant) and not ghost.visible, "Occupied hit at %s" % height)
					press(&"interact")
					check(player.held_item == held and player._hint == "That spot is taken", "Occupied refusal")
				# Expire the two fixture warnings before recording the remaining views.
				player._warn_until = 0
			var label := ""
			if i == 2 and j == 4: label = "corner"
			if i == 2 and j == 2: label = "gap"
			if not await commit(slot,label): return false
			if label == "gap": await capture("restored")
		ink(i,2)
	progress(15)
	check(level.get_node("HUD/CompletionLabel").visible, "Cabinet banner")
	var middle = level.rows[1].slots[2]
	if not await retrieve(middle): return false
	progress(14)
	ink(0,2)
	ink(2,2)
	await ticks(2)
	if not projected(middle): return false
	press(&"interact")
	if not await retrieve(middle): return false
	await ticks(2)
	check(not player.held_item.snap.is_valid() and ghost.scale.is_equal_approx(Vector3.ONE), "Interrupted settle at full scale")
	if not await commit(middle): return false
	progress(15)
	check(transitions == [true,false,true,false,true], "Only real completions")
	await ticks(110)
	check(not level.get_node("HUD/CompletionLabel").visible and not ghost.visible, "Banner expired")
	var old : WeakRef = weakref(ghost)
	unload_current_scene()
	await process_frame
	await process_frame
	return check(old.get_ref() == null, "Projection freed on teardown")
