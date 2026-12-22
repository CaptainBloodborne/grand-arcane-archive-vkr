extends SceneTree
## One-shot authoring tool: godot --headless --path . --script tools/art/build_shop_preview.gd
## Generates an editable scene; no runtime generation or changes to the main shop.

const OUTPUT := "res://staging/environment/shop/magic_shop_corner.tscn"
const ORIGINAL_GLOBE := "res://staging/environment/shop/tripo/celestial_globe/ornate celestial globe 3d model.glb"
var level := Node3D.new()

func _initialize() -> void:
	call_deferred("build")

func attach(node: Node, parent: Node, node_name: String) -> Node:
	node.name = node_name
	parent.add_child(node, true)
	node.owner = level
	return node

func group(node_name: String, parent: Node = level) -> Node3D:
	return attach(Node3D.new(), parent, node_name) as Node3D

func surface(color: Color, roughness: float = 0.8) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = roughness
	return mat

func collision(parent: Node, center: Vector3, size: Vector3, node_name: String) -> void:
	var body := attach(StaticBody3D.new(), parent, node_name) as StaticBody3D
	body.position = center
	var shape := BoxShape3D.new()
	shape.size = size
	var collider := attach(CollisionShape3D.new(), body, "Shape") as CollisionShape3D
	collider.shape = shape

func box(parent: Node, node_name: String, center: Vector3, size: Vector3, mat: Material, solid: bool = false) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = mat
	var visual := attach(MeshInstance3D.new(), parent, node_name) as MeshInstance3D
	visual.mesh = mesh
	visual.position = center
	if solid:
		collision(parent, center, size, node_name + "Collision")
	return visual

func model(parent: Node, node_name: String, path: String) -> Node3D:
	var packed := load(path) as PackedScene
	assert(packed != null, "Cannot load " + path)
	return attach(packed.instantiate(), parent, node_name) as Node3D

func bounds(node: Node3D) -> AABB:
	var result := AABB()
	var first := true
	for child in node.find_children("*", "MeshInstance3D", true, false):
		var mesh := child as MeshInstance3D
		if mesh.mesh == null:
			continue
		var relative := node.global_transform.affine_inverse() * mesh.global_transform
		var bb: AABB = relative * mesh.get_aabb()
		result = bb if first else result.merge(bb)
		first = false
	assert(not first, "No mesh bounds for " + node.name)
	return result

func sized_model(parent: Node, node_name: String, path: String, height: float, at: Vector3) -> Node3D:
	var wrapper := group(node_name, parent)
	wrapper.position = at
	var visual := model(wrapper, "Model", path)
	var bb := bounds(visual)
	assert(bb.size.y > 0)
	var factor := height / bb.size.y
	visual.scale = Vector3.ONE * factor
	visual.position = Vector3(-bb.get_center().x, -bb.position.y, -bb.get_center().z) * factor
	print(node_name, " source bounds=", bb, " display scale=", factor)
	return wrapper

func light(parent: Node, node_name: String, pos: Vector3, color: Color, energy: float, radius: float, shadows: bool) -> void:
	var lamp := attach(OmniLight3D.new(), parent, node_name) as OmniLight3D
	lamp.position = pos
	lamp.light_color = color
	lamp.light_energy = energy
	lamp.omni_range = radius
	lamp.omni_attenuation = 1.3
	lamp.shadow_enabled = shadows
	lamp.light_size = 0.35

func build() -> void:
	if FileAccess.file_exists(OUTPUT):
		push_error("Preview already exists; edit it rather than overwrite")
		quit(1)
		return
	level.name = "MagicShopCorner"
	root.add_child(level)
	var architecture := group("Architecture")
	var furniture := group("Furniture")
	var lighting := group("Lighting")
	var floor_mat := load("res://assets/production/shared/materials/floor_stone_tiles.tres") as Material
	var wall_mat := load("res://assets/production/shared/materials/wall_warm_plaster.tres") as Material
	var wood_mat := load("res://assets/production/shared/materials/timber_beam.tres") as Material
	var carpet := load("res://assets/production/shared/materials/carpet_arcane.tres") as Material
	var brass := surface(Color(0.36, 0.22, 0.08), 0.48)
	brass.metallic = 0.65
	var plum := surface(Color(0.085, 0.038, 0.064))
	box(architecture, "StoneFloor", Vector3(0,-0.12,0), Vector3(7.6,0.24,8), floor_mat, true)
	box(architecture, "BackWall", Vector3(0,1.9,-3.6), Vector3(7.6,3.8,0.2), wall_mat, true)
	box(architecture, "LeftWall", Vector3(-3.7,1.9,0), Vector3(0.2,3.8,7.2), wall_mat, true)
	box(architecture, "RightWall", Vector3(3.7,1.9,0), Vector3(0.2,3.8,7.2), wall_mat, true)
	box(architecture, "FrontWall", Vector3(0,1.9,3.9), Vector3(7.6,3.8,0.2), wall_mat, true)
	box(architecture, "Ceiling", Vector3(0,3.85,0), Vector3(7.6,0.15,8), wood_mat)
	box(architecture, "BackWainscot", Vector3(0,0.45,-3.46), Vector3(7.3,0.9,0.08), wood_mat)
	box(architecture, "BackChairRail", Vector3(0,0.92,-3.38), Vector3(7.3,0.08,0.12), wood_mat)
	for x in [-3.5, 0.35, 3.5]:
		box(architecture, "BackPost", Vector3(x,1.85,-3.38), Vector3(0.16,3.7,0.18), wood_mat)
	for z in [-3.35, -0.3, 3.3]:
		box(architecture, "CeilingBeam", Vector3(0,3.65,z), Vector3(7.3,0.22,0.2), wood_mat)
	box(architecture, "RugBorder", Vector3(-0.5,0.012,0), Vector3(3.6,0.024,3.4), brass)
	box(architecture, "Rug", Vector3(-0.5,0.026,0), Vector3(3.46,0.02,3.26), carpet)
	var cabinet := model(furniture, "ApothecaryCabinet", "res://staging/containers/shared/apothecary_cabinet/apothecary_cabinet.glb")
	cabinet.position = Vector3(-1.35,0,-2.95)
	var cb := bounds(cabinet)
	assert(cb.size.y > 2.9 and cb.size.y < 3.0)
	collision(furniture, cabinet.position + cb.get_center(), cb.size, "CabinetCollision")
	# Broad collision is deliberate for this walkable visual review; shelf physics comes with sorting integration.
	var table := sized_model(furniture, "GlobeTable", "res://assets/production/props/furniture/table.glb", 0.88, Vector3(1.45,0,-1.8))
	var tb := bounds(table)
	collision(table, Vector3(tb.get_center().x,0.83,tb.get_center().z), Vector3(tb.size.x,0.1,tb.size.z), "TabletopCollision")
	for x in [-1,1]:
		for z in [-1,1]:
			collision(table, Vector3(x*tb.size.x*.38,0.4,z*tb.size.z*.38),Vector3(.12,.8,.12),"LegCollision")
	var globe := sized_model(table, "OriginalCelestialGlobe", ORIGINAL_GLOBE, 0.45, Vector3(0,0.88,0))
	# Tripo front faces +Z after glTF conversion, toward the viewing area.
	assert(abs(bounds(globe).size.y - 0.45) < 0.001)
	var stool := sized_model(furniture,"Stool","res://assets/production/props/wooden_stool/wooden_stool.glb",.48,Vector3(2.55,0,-.8))
	var sb := bounds(stool)
	collision(stool, sb.get_center(), sb.size, "StoolCollision")
	var sign := attach(Label3D.new(), furniture, "ApothecarySign") as Label3D
	sign.position = Vector3(-1.35,3.25,-3.32)
	sign.text = "APOTHECARY"
	sign.font_size = 64
	sign.pixel_size = .0045
	sign.modulate = Color(.82,.63,.32)
	box(furniture,"SignBacking",Vector3(-1.35,3.25,-3.4),Vector3(2.25,.4,.07),plum)
	for x in [-2.95,0.25,2.95]:
		var sconce := model(lighting,"WallLantern","res://scenes/wall_sconce.tscn")
		sconce.position = Vector3(x,2.2,-3.36)
		var lamp := sconce.get_node("OmniLight3D") as OmniLight3D
		lamp.light_energy = 1.1
		lamp.omni_range = 4.5
	light(lighting,"WarmRoomFill",Vector3(-.5,3.1,.8),Color(1,.78,.57),1.5,7,false)
	light(lighting,"GlobeSoftKey",Vector3(2.2,2.7,-.3),Color(1,.88,.72),1.1,4,true)
	light(lighting,"CoolBounce",Vector3(-2,2.5,2.5),Color(.58,.69,1),.55,6,false)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(.055,.043,.06)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(.57,.58,.68)
	env.ambient_light_energy = .45
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.ssao_enabled = true
	env.glow_enabled = true
	env.glow_intensity = .35
	var world := attach(WorldEnvironment.new(),lighting,"WorldEnvironment") as WorldEnvironment
	world.environment = env
	var player := model(level,"Player","res://scenes/player.tscn")
	player.position = Vector3(.3,1.02,2.75)
	var camera := player.get_node("Camera3D") as Camera3D
	camera.current = true
	camera.fov = 65
	camera.rotation_degrees.x = -3
	var ui := attach(CanvasLayer.new(),level,"PreviewInstructions")
	var label := attach(Label.new(),ui,"Controls") as Label
	label.position = Vector2(24,20)
	label.text = "MAGIC SHOP  /  MATERIAL & SCALE PREVIEW\nWASD: walk   Mouse: look   Esc: release cursor   Click: capture\nOriginal globe · Fixed cabinet · Sorting not enabled yet"
	label.add_theme_font_size_override("font_size",18)
	label.add_theme_color_override("font_color",Color(.96,.88,.72))
	label.add_theme_color_override("font_outline_color",Color(.05,.03,.05))
	label.add_theme_constant_override("outline_size",6)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var directory := ProjectSettings.globalize_path(OUTPUT.get_base_dir())
	var err := DirAccess.make_dir_recursive_absolute(directory)
	if err != OK or not DirAccess.dir_exists_absolute(directory):
		push_error("Cannot create shop preview directory: %s" % directory)
		level.queue_free()
		quit(1)
		return
	var packed := PackedScene.new()
	assert(packed.pack(level) == OK)
	assert(ResourceSaver.save(packed, OUTPUT) == OK)
	print("SAVED ", OUTPUT, " — original globe, cabinet, lighting, walkable room")
	level.queue_free()
	quit()
