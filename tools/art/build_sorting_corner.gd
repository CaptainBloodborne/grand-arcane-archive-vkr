extends SceneTree
const OUTPUT := "res://staging/items/potions/potion_sorting_corner.tscn"
var scene: Node3D
func _initialize() -> void:
	call_deferred("build")
func add(node: Node, parent: Node, title: String) -> Node:
	node.name = title
	parent.add_child(node,true)
	node.owner = scene
	return node
func solid(parent: Node, title: String, at: Vector3, size: Vector3) -> void:
	var body := add(StaticBody3D.new(),parent,title) as StaticBody3D
	body.position = at
	var shape := BoxShape3D.new()
	shape.size = size
	var collider := add(CollisionShape3D.new(),body,"Shape") as CollisionShape3D
	collider.shape = shape
func build() -> void:
	if FileAccess.file_exists(OUTPUT):
		push_error("Scene already exists; do not overwrite player edits")
		quit(1)
		return
	scene = load("res://staging/environment/shop/magic_shop_corner.tscn").instantiate()
	scene.name = "PotionSortingCorner"
	root.add_child(scene)
	scene.get_node("PreviewInstructions").free()
	scene.get_node("Furniture/CabinetCollision").free()
	var physics := add(Node3D.new(),scene.get_node("Furniture"),"CabinetPhysics") as Node3D
	physics.position = Vector3(-1.35,0,-2.95)
	solid(physics,"LowerDrawers",Vector3(0,.45,0),Vector3(2.4,.9,.68))
	solid(physics,"Back",Vector3(0,1.8,-.27),Vector3(2.2,1.8,.07))
	for x in [-1.1,1.1]:
		solid(physics,"Side",Vector3(x,1.7,0),Vector3(.18,1.6,.6))
	for y in [.915,1.415,1.915]:
		solid(physics,"Shelf",Vector3(0,y,.005),Vector3(2.06,.05,.48))
	# Stops interaction rays at walls and shelves; other preview/player scenes are unaffected.
	scene.get_node("Player/Camera3D/InteractRay").collision_mask = 13
	var rows := add(Node3D.new(),scene,"SortingRows")
	var types := [ItemData.Element.FIRE,ItemData.Element.FROST,ItemData.Element.NATURE]
	var names := ["Fire","Frost","Nature"]
	var colors := [Color(.95,.42,.22),Color(.45,.8,1),Color(.45,.9,.5)]
	for r in range(3):
		var row := add(Node3D.new(),rows,names[r]) as Node3D
		row.position = Vector3(-1.35,.94+.5*r,-2.77)
		var slots := add(Node3D.new(),row,"Slots")
		var rule := ShelfRule.new()
		rule.property = ShelfRule.Property.COMPOSITE
		rule.check_category = true
		rule.required_category = ItemData.Category.POTION
		rule.check_element = true
		rule.required_element = types[r]
		rule.custom_label = names[r] + " potions"
		for x in [-.6,0,.6]:
			var slot := load("res://scenes/slot.tscn").instantiate() as Area3D
			slot.set_script(load("res://staging/items/potions/potion_sorting_slot.gd"))
			slot.rule = rule
			slot.size_class = ItemData.SizeClass.LARGE
			slot.position.x = x
			# Larger aiming boxes are intentional; actual potions stay smaller than shelf gaps.
			add(slot,slots,"Slot")
			var marker := add(MeshInstance3D.new(),row,"PlacementPad") as MeshInstance3D
			var mesh := CylinderMesh.new()
			mesh.top_radius = .095
			mesh.bottom_radius = .095
			mesh.height = .006
			var mat := StandardMaterial3D.new()
			mat.albedo_color = colors[r]
			mat.metallic = .5
			mesh.material = mat
			marker.mesh = mesh
			marker.position = Vector3(x,.004,0)
		var sign := add(Label3D.new(),row,"RowLabel") as Label3D
		sign.text = names[r].to_upper() + " POTIONS"
		sign.position = Vector3(0,-.065,.25)
		sign.font_size = 48
		sign.pixel_size = .0027
		sign.modulate = colors[r]
	add(Node3D.new(),scene,"Items")
	var points := add(Node3D.new(),scene,"SpawnPoints")
	var locations := [Vector3(.65,.88,-1.2),Vector3(1.45,.88,-1.15),Vector3(2.2,.88,-1.35),Vector3(2.55,.48,-.8),Vector3(-2.8,0,-1.5),Vector3(-2.8,0,.6),Vector3(-1.4,.038,.9),Vector3(.2,.038,.4),Vector3(2.8,0,1.2),Vector3(-2.7,0,2.5),Vector3(1.5,0,2.6),Vector3(-.9,.038,-.6)]
	for p in locations:
		var marker := add(Marker3D.new(),points,"Spawn") as Marker3D
		marker.position = p
	solid(scene.get_node("Architecture"),"RugCollision",Vector3(-.5,.019,0),Vector3(3.46,.038,3.26))
	var hud := add(CanvasLayer.new(),scene,"SortingHUD")
	var controls := add(Label.new(),hud,"Controls") as Label
	controls.position = Vector2(20,20)
	controls.text = "APOTHECARY / SORTING PLAYTEST\nWASD: walk · Mouse: look · E: pick up / place / drop\nR: reshuffle · H: recover loose potions · Esc: release cursor"
	var progress := add(Label.new(),hud,"Progress") as Label
	progress.position = Vector2(20,104)
	var hint := add(Label.new(),hud,"Hint") as Label
	hint.anchor_left = .5
	hint.anchor_right = .5
	hint.anchor_top = 1
	hint.anchor_bottom = 1
	hint.offset_left = -320
	hint.offset_right = 320
	hint.offset_top = -110
	hint.offset_bottom = -20
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	for label in [controls,progress,hint]:
		label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		label.add_theme_font_size_override("font_size",20)
		label.add_theme_color_override("font_color",Color(1,.94,.78))
		label.add_theme_color_override("font_outline_color",Color(.03,.02,.03))
		label.add_theme_constant_override("outline_size",6)
	var crosshair := add(Label.new(),hud,"Crosshair") as Label
	crosshair.text = "+"
	crosshair.anchor_left = .5
	crosshair.anchor_top = .5
	crosshair.anchor_right = .5
	crosshair.anchor_bottom = .5
	crosshair.offset_left = -5
	crosshair.offset_top = -12
	crosshair.offset_right = 5
	crosshair.offset_bottom = 12
	crosshair.mouse_filter = Control.MOUSE_FILTER_IGNORE
	scene.set_script(load("res://staging/items/potions/potion_sorting_corner.gd"))
	var packed := PackedScene.new()
	assert(packed.pack(scene) == OK)
	assert(ResourceSaver.save(packed,OUTPUT) == OK)
	print("SAVED ",OUTPUT)
	quit()
