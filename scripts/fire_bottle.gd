extends Item

# Radius and height in mm. The plaque uses the same outline as the physical bottle.
const PROFILES := [
	[[0,0],[42,0],[42,7],[32,10],[61,32],[61,86],[58,111],[48,132],[32,145],[19,150],[19,157]],
	[[0,0],[32,0],[36,8],[37,62],[30,84],[15,105],[13,178]],
	[[0,0],[54,0],[76,22],[76,78],[40,114],[20,114],[20,129]],
]
const COLORS := ["c64220", "f59018", "93203a"]
const BRASS := Color("ffbd50")
var profile: int
var snap: Tween

static func point(radius: float, height: float, angle: float) -> Vector3:
	return Vector3(radius * sin(angle), height, radius * cos(angle)) * 0.001

static func silhouette(index: int) -> ArrayMesh:
	var rings: Array = PROFILES[index].duplicate()
	var neck: int = rings.back()[1]
	rings.append_array([[23,neck],[23,neck+9],[17,neck+9],[19,neck+25],[0,neck+25]])
	var sides := 8 if index == 2 else 32
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(1, rings.size()):
		var lower: Array = rings[i-1]
		var upper: Array = rings[i]
		var color := Color(COLORS[index])
		if i <= 2 or i >= rings.size()-5:
			color = BRASS if i < rings.size()-2 else Color("ae6838")
		surface.set_color(color)
		for j in sides:
			var a := TAU * j / sides
			var b := TAU * (j+1) / sides
			var p := point(lower[0], lower[1], a)
			var q := point(upper[0], upper[1], a)
			var r := point(upper[0], upper[1], b)
			var s := point(lower[0], lower[1], b)
			if upper[0] > 0:
				for v in [p,q,r]: surface.add_vertex(v)
			if lower[0] > 0:
				for v in [p,r,s]: surface.add_vertex(v)
	surface.generate_normals()
	return surface.commit()

func _apply_data() -> void:
	profile = [&"potion_fire", &"potion_ember", &"potion_live_lava"].find(data.id)
	if profile < 0:
		push_error("Unknown Fire bottle: " + str(data.id))
		return
	# One measured mesh, no randomized scale. Enclose it with a centered cylinder.
	mesh.mesh = silhouette(profile)
	size = mesh.mesh.get_aabb().size
	mesh.position.y = -size.y / 2
	var glaze := StandardMaterial3D.new()
	glaze.vertex_color_use_as_albedo = true
	glaze.vertex_color_is_srgb = true
	glaze.roughness = 0.32
	mesh.material_override = glaze
	var shape := CylinderShape3D.new()
	shape.radius = size.x / 2
	shape.height = size.y
	collision.position = Vector3.ZERO
	collision.shape = shape
	# A common gold flame on the front of each vessel.
	var flame := MeshInstance3D.new()
	var gem := SphereMesh.new()
	gem.radius = 0.012
	gem.height = 0.042
	flame.mesh = gem
	var gold := StandardMaterial3D.new()
	gold.albedo_color = BRASS
	flame.material_override = gold
	flame.position = Vector3(0, [0.075, 0.043, 0.05][profile], shape.radius - 0.005)
	mesh.add_child(flame)
	_model_meshes.append(flame)

func pick_up(hold_point: Node3D) -> void:
	if snap:
		snap.kill()
		scale_bottle(1.0)
	super.pick_up(hold_point)

func snap_to(slot: Node3D) -> void:
	# Keep the collider at the destination even during the short visual settle.
	is_held = false
	freeze = true
	collision_layer = _default_layer
	reparent(slot)
	transform = snap_transform(slot)
	scale_bottle(0.85)
	snap = create_tween()
	snap.tween_method(scale_bottle, 0.85, 1.0, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	snap.tween_callback(_on_snapped)

func scale_bottle(factor: float) -> void:
	mesh.scale = Vector3.ONE * factor
