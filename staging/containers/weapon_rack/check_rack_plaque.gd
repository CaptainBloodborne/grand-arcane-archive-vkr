extends "res://staging/containers/weapon_rack/check_playable_fit.gd"
## Run headless at 60 fixed FPS, or windowed with -- --capture for matched pairs.
const REVIEW := "res://staging/containers/weapon_rack/weapon_rack_plaque_review.tscn"
const STUDY := "res://staging/containers/weapon_rack/weapon_rack_plaque_comparison.tscn"
const OUT := "res://docs/reviews/containers/weapon_rack/plaque/"
var prefix := ""
var hardware := {}

func shot(label: String) -> void:
	if not capture:
		return
	await RenderingServer.frame_post_draw
	check(root.get_texture().get_image().save_jpg(OUT + prefix + label + ".jpg", 0.97) == OK, label)

func open_hall(path: String) -> void:
	seed(421)
	racks.clear()
	slots.clear()
	weapons.clear()
	hardware.clear()
	change_scene_to_file(path)
	await scene_changed
	player = current_scene.get_node("Player")
	var stock := get_nodes_in_group("item")
	check(stock.size() == 45 and get_node_count_in_group("slot") == 45 and get_node_count_in_group("shelf") == 15, "hall totals")
	for item in stock:
		item.freeze = true
		item.land_sound.stream = null
	for i in 3:
		var rack = current_scene.get_node("ArmoryZone/ShelfWeapon%d" % (i+1))
		racks.append(rack)
		check(rack.rule == RULE and rack.position == Vector3(-10 + 2.5*i, 0, -12), "identity")
		for slot in rack.slots:
			slots.append(slot)
			check(slot.neutral_preview and slot.size_class == ItemData.SizeClass.LONG and slot.snap_rotation_degrees.z == -90, "pose and preview")
		weapons.append_array(stock.filter(func(it): return it.data.id == IDS[i]))
	await ticks(6)
	progress(0,0)

func front_z(part: MeshInstance3D, rack: Node3D, xy: Vector2) -> float:
	var faces := rack.global_transform.affine_inverse() * part.global_transform * part.mesh.get_faces()
	var front := -INF
	for i in range(0,faces.size(),3):
		var hit = Geometry3D.ray_intersects_triangle(Vector3(xy.x, xy.y, 0.4), Vector3.FORWARD, faces[i], faces[i+1], faces[i+2])
		if hit != null:
			front = maxf(front, hit.z)
	return front

func geometry(rack: Node3D) -> void:
	var face: Label3D = rack.get_node("Sign")
	check(rack.find_children("*", "Label3D", true, false).size() == 1 and face.visible and face.billboard == 0 and not face.no_depth_test, "one rigid name")
	var mount: Node3D = rack.get_node("PlaqueMount")
	check(mount.get_child_count() == 2 and mount.get_child(0).get_child_count() == 0 and mount.get_child(1).get_child_count() == 0, "original mounts intact")
	for node in rack.find_children("Plaque*", "Node3D", true, false):
		if not hardware.has(node):
			hardware[node] = node.global_transform
		check(node.global_transform.is_equal_approx(hardware[node]), "fixed " + node.name)
	var parchment: MeshInstance3D = rack.find_child("Plaque_Parchment", true, false)
	var wood: MeshInstance3D = rack.find_child("Crown_CentralTympanum", true, false)
	check(rack.find_children("Plaque_Parchment", "MeshInstance3D", true, false).size() == 1 and rack.find_children("Plaque_Frame", "MeshInstance3D", true, false).size() == 1, "single plate")
	var rear: float = (rack.global_transform.affine_inverse() * parchment.global_transform * parchment.get_aabb()).position.z
	for xy in [Vector2.ZERO,Vector2(-0.21,0),Vector2(0.21,0),Vector2(0,0.07),Vector2(0,-0.07)]:
		var sample: Vector2 = xy + Vector2(0,1.732)
		var insert := front_z(parchment,rack,sample)
		var support := front_z(wood,rack,sample)
		check(absf(insert-0.156) < 0.0001 and absf(support-0.130) < 0.0001 and absf(rear-0.128) < 0.0001, "insert and backing contact " + str([xy,insert,support,rear]))
		check(absf(face.position.z-insert-0.0005) < 0.0001, "ink separation")
	var frame: MeshInstance3D = rack.find_child("Plaque_Frame", true, false)
	var frame_rear: float = (rack.global_transform.affine_inverse() * frame.global_transform * frame.get_aabb()).position.z
	for x in [-0.243,0.243]:
		var support := front_z(wood, rack, Vector2(x,1.732))
		check(absf(support-frame_rear-0.006) < 0.0001, "brass into crown")
	var extent := face.font.get_string_size(face.text, HORIZONTAL_ALIGNMENT_LEFT, -1, face.font_size) * face.pixel_size * 0.5
	var center := face.offset.x * face.pixel_size
	check((absf(center)+extent.x)*1.15 < 0.201 and extent.y*1.15 < 0.077, "caption peak " + face.text)
	check(face.offset == Vector2.ZERO, "centred caption")
	for part in face.get_children():
		for i in part.mesh.get_surface_count():
			check(not part.mesh.surface_get_material(i).no_depth_test, "depth testing")
		var box: AABB = part.transform * part.mesh.get_aabb()
		check(box.end.x < center-extent.x or box.position.x > center+extent.x, "type safe area " + face.text)
		check(maxf(absf(box.position.x), absf(box.end.x))*1.15 < 0.222 and maxf(absf(box.position.y),absf(box.end.y))*1.15 < 0.063, "icon margins")
		check(box.position.z >= -0.00001 and box.end.z * 1.15 <= 0.00015, "flat icon depth")
		var clearance := INF
		for vertex in part.mesh.get_faces():
			var p: Vector3 = part.transform * vertex
			var xy := Vector2(absf(p.x),absf(p.y)) * 1.15
			clearance = minf(clearance, xy.distance_to(Vector2(0.230,0.078)) - 0.036)
		check(clearance > 0.002, "peak clearance from concave corners: %f" % clearance)
	print("FACE ",face.text," half extents mm=", extent*1000, " parts=",face.get_child_count()," pulse=",face.scale.x)

func views() -> void:
	var rack := racks[1]
	for view in [[0,1.5,"front"],[0,3.0,"far"],[-1.35,1.1,"left"],[1.35,1.1,"right"]]:
		await stand(rack,view[0],view[1])
		await aim(rack.get_node("PlaqueMount").global_position)
		await shot(view[2])
	await stand(rack,-1.2,1.5)
	player.rotation = Vector3.ZERO
	player.camera.rotation = Vector3.ZERO
	Input.action_press("move_right")
	for i in 36:
		await physics_frame
		if i in [3,18,33]:
			await shot("walk%d" % i)
	Input.action_release("move_right")
	check(rack.to_local(player.position).x > 1.0, "walk past")
	current_scene.get_node("HUD").hide()
	var pose: Transform3D = player.camera.transform
	player.camera.global_position = rack.to_global(Vector3(0.61,1.75,0.316))
	player.camera.look_at(rack.get_node("PlaqueMount").global_position)
	player.camera.fov = 29
	await ticks(4)
	await shot("profile")
	player.camera.fov = 75
	player.camera.transform = pose
	current_scene.get_node("HUD").show()

func layout(face: Label3D, i: int) -> void:
	var label: String = ["Fire Swords", "Frost Spears", "Nature Staves"][i]
	var mark: int = [face.Mark.SWORD, face.Mark.SPEAR, face.Mark.STAFF][i]
	var school: int = [ItemData.Element.FIRE, ItemData.Element.FROST, ItemData.Element.NATURE][i]
	check(face.text == label and face.get_child_count() == 2, "two symbols and " + label)
	var left = face.get_node("WeaponSymbol")
	var right = face.get_node("ElementSymbol")
	check(left.position.x < 0 and left.get_meta("mark") == mark and left.mesh.get_surface_count() == 1, "one weapon on left")
	check(right.position.x > 0 and right.get_meta("mark") == school and right.mesh.get_surface_count() == [2,1,2][i], "school on right")

func comparison() -> void:
	change_scene_to_file(STUDY)
	await scene_changed
	current_scene.get_node("Swap").stop()
	var face = current_scene.get_node("Sword/Sign")
	var spear = current_scene.get_node("Spear/Sign")
	var staff = current_scene.get_node("Staff/Sign")
	var fixed := [spear.get_children(), staff.get_children()]
	var camera: Camera3D = current_scene.get_node("Camera3D")
	await ticks(4)
	prefix = "study_"
	await shot("overview")
	for rack in get_nodes_in_group("shelf"):
		geometry(rack)
		camera.position = rack.position + Vector3(0,1.732,4)
		camera.size = 0.46
		await ticks(2)
		await shot(rack.name)
	for i in 3:
		layout([face,spear,staff][i], i)
	camera.position.x = -1.9
	var sword = face.get_node("WeaponSymbol")
	for i in 12:
		current_scene.next_school()
		var which := i % 4
		check(face.text == ["Frost Swords","Nature Swords","Arcane Swords","Fire Swords"][which] and face.get_child_count() == 2 and face.get_node("WeaponSymbol") == sword, "school swap keeps one sword")
		check(face.get_node("ElementSymbol").get_meta("mark") == [ItemData.Element.FROST,ItemData.Element.NATURE,ItemData.Element.ARCANE,ItemData.Element.FIRE][which], "matching school")
		if i < 3:
			geometry(face.get_parent())
			await ticks(2)
			await shot(face.text.replace(" ", "_"))
	var flame = face.get_node("ElementSymbol")
	for mark in [face.Mark.STAFF, face.Mark.SPEAR, face.Mark.SWORD]:
		face.type_mark = mark
		check(face.get_child_count() == 2 and face.get_node("WeaponSymbol").get_meta("mark") == mark, "replace, never stack")
		check(face.get_node("ElementSymbol") == flame and face.text == "Fire Swords", "type swap isolated")
	face.school = 99
	check(face.text == "Fire Swords" and not face.has_node("ElementSymbol") and face.has_node("WeaponSymbol"), "unsupported school")
	face.school = ItemData.Element.NONE
	check(not face.has_node("ElementSymbol"), "no school")
	face.type_mark = face.Mark.NONE
	check(face.text == "Fire Swords" and not face.get_child_count(), "missing type")
	face.display_label = ""
	check(face.text == RULE.label(), "empty fallback")
	face.display_label = "Ancient Ceremonial Greatswords"
	geometry(face.get_parent())
	check(fixed == [spear.get_children(), staff.get_children()] and spear.text == "Frost Spears" and staff.text == "Nature Staves", "independent studies")

func run() -> void:
	create_timer(200).timeout.connect(func(): push_error("plaque timeout"); quit(1))
	if capture:
		prefix = "before_"
		await open_hall(HALL)
		await views()
		await fill()
	prefix = "after_"
	await open_hall(REVIEW)
	for rack in racks:
		geometry(rack)
		var face = rack.get_node("Sign")
		layout(face, racks.find(rack))
		check(face.modulate == Color("391b10"), "normal ink")
		if capture:
			await stand(rack, 0, 1.5)
			await aim(rack.get_node("PlaqueMount").global_position)
			await shot(rack.name)
	await views()
	await fill()
	await pulse()
	if not capture:
		await exercise()
		if not failures:
			await matrix()
		check(contacts == 180, "complete fit matrix")
	if player.placement_ghost:
		player.placement_ghost.queue_free()
		await ticks(2)
	reload_current_scene()
	await scene_changed
	await ticks(4)
	progress(0,0)
	check(current_scene.scene_file_path == REVIEW, "reload")
	for i in 3:
		layout(current_scene.get_node("ArmoryZone/ShelfWeapon%d/Sign" % (i+1)), i)
	await comparison()
	print("PLAQUE checks=", checks, " failures=", failures," contacts=",contacts," outside_1mm=",misses)
	quit(int(failures > 0))

func pulse() -> void:
	var rack := racks[1]
	var face = rack.get_node("Sign")
	var other = racks[0].get_node("Sign")
	var other_parts: Array = other.get_children()
	var slot := slots[5]
	await aim(slot.shape.global_position)
	await interact()
	progress(8,2)
	check(face.modulate == face.INK and other.modulate == face.COMPLETE, "independent ink")
	await interact()
	await ticks(4)
	check(face.scale.x > 1.1 and rack.is_complete, "pulse rising")
	var parts: Array = face.get_children()
	face.display_label = "All Weapons"
	check(face.text == "All Weapons" and face.get_children() == parts, "caption swap isolated")
	face.display_label = "Frost Spears"
	layout(face, 1)
	check(face.modulate == face.COMPLETE, "refresh preserves completion")
	for part in parts:
		check(part.mesh.surface_get_material(0).albedo_color == face.COMPLETE, "green silhouette")
	geometry(rack)
	await shot("pulse")
	await interact()
	check(face.scale.is_equal_approx(Vector3.ONE) and face.modulate == face.INK and slot.is_empty(), "interrupt pulse")
	for part in parts:
		var ink: StandardMaterial3D = part.mesh.surface_get_material(0)
		check(ink.albedo_color == ink.get_meta("pigment"), "restore normal pigment")
	await interact()
	await ticks(30)
	check(face.scale.is_equal_approx(Vector3.ONE) and face.modulate == face.COMPLETE and rack.is_complete, "recover pulse")
	check(other_parts == other.get_children() and other.modulate == face.COMPLETE, "neighbour unchanged")
	geometry(rack)
	progress(9,3)

func fill() -> void:
	for i in 9:
		var item := weapons[(i%3)*3 + i/3]
		await stand(racks[i/3], 0)
		await present(item)
		await ticks(45)
		await place(item, slots[i], "spawn")
		progress(i+1,(i+1)/3)
	await stand(racks[1],0,2.35)
	await aim(racks[1].to_global(Vector3(0,1.02,0)))
	await shot("full")
	await stand(racks[1],0,1.5)
	await aim(racks[1].get_node("PlaqueMount").global_position)
	await shot("complete")
