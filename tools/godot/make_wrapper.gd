extends SceneTree

# Builds the Godot-facing wrapper for the Cuirass of the Ninth Vigil.
#
# The glTF is the portable, self-contained source.  This script extracts its
# LOD0 geometry into a material-free ArrayMesh, authors four ORMMaterial3D
# resources that share the standalone 2K/512 texture sets, and packs the
# scene the level designer uses:
#
#   ArcaneCuirass (Node3D)
#     Visual (MeshInstance3D)          <- no physics below this node
#     Collision (StaticBody3D)
#       Hull (CollisionShape3D)        <- ConvexPolygonShape3D, 25 points
#     ATTACH_wall (Marker3D)           <- local -Z points into the wall (+Z)
#
# Run:
#   godot --headless --path . --script res://tools/godot/make_wrapper.gd

const ASSET_DIR := "res://staging/items/arcane_cuirass/"
const MESH_PATH := ASSET_DIR + "arcane_cuirass_mesh.res"
const SCENE_PATH := ASSET_DIR + "arcane_cuirass.tscn"
const MAT_DIR := ASSET_DIR + "materials/"
const TEX_DIR := ASSET_DIR + "textures/"

const ARMOUR_BASE := TEX_DIR + "T_ArcaneCuirass_Armour_BaseColor.png"
const ARMOUR_ORM := TEX_DIR + "T_ArcaneCuirass_Armour_ORM.png"
const ARMOUR_NORMAL := TEX_DIR + "T_ArcaneCuirass_Armour_Normal.png"
const ARMOUR_EMISSIVE := TEX_DIR + "T_ArcaneCuirass_Armour_Emissive.png"
const CRYSTAL_BASE := TEX_DIR + "T_ArcaneCuirass_Crystal_BaseColor.png"
const CRYSTAL_ORM := TEX_DIR + "T_ArcaneCuirass_Crystal_ORM.png"
const CRYSTAL_NORMAL := TEX_DIR + "T_ArcaneCuirass_Crystal_Normal.png"

# The hull is read from build_report.json (Blender-side 25-point decimated
# convex hull, already in Godot axes) so the wrapper cannot drift from the
# generated source.

func _init() -> void:
	var code := _run()
	quit(code)


func _run() -> int:
	var src_packed := load(ASSET_DIR + "arcane_cuirass.glb") as PackedScene
	if src_packed == null:
		push_error("Cannot load source GLB")
		return 1
	var src_root := src_packed.instantiate()
	var src_mesh_instance := _find_mesh_instance(src_root)
	if src_mesh_instance == null:
		push_error("No MeshInstance3D in source GLB")
		return 1
	var src_mesh := src_mesh_instance.mesh
	print("SOURCE mesh surfaces=", src_mesh.get_surface_count(), " aabb=", src_mesh.get_aabb())

	var mesh := ArrayMesh.new()
	mesh.resource_name = "ArcaneCuirass_LOD0_Mesh"
	for i in src_mesh.get_surface_count():
		var arrays := src_mesh.surface_get_arrays(i)
		mesh.add_surface_from_arrays(src_mesh.surface_get_primitive_type(i), arrays)
	if mesh.get_surface_count() != 4:
		push_error("Expected 4 surfaces, got %d" % mesh.get_surface_count())
		return 1
	print("EXTRACTED surfaces=", mesh.get_surface_count(), " aabb=", mesh.get_aabb(),
		" tris=", _triangle_count(mesh))
	var err := ResourceSaver.save(mesh, MESH_PATH)
	if err != OK:
		push_error("Save mesh failed: %s" % error_string(err))
		return 1
	mesh.take_over_path(MESH_PATH)
	src_root.free()

	var armour_base := _texture(ARMOUR_BASE, Vector2i(2048, 2048))
	var armour_orm := _texture(ARMOUR_ORM, Vector2i(2048, 2048))
	var armour_normal := _texture(ARMOUR_NORMAL, Vector2i(2048, 2048))
	var armour_emissive := _texture(ARMOUR_EMISSIVE, Vector2i(2048, 2048))
	var crystal_base := _texture(CRYSTAL_BASE, Vector2i(512, 512))
	var crystal_orm := _texture(CRYSTAL_ORM, Vector2i(512, 512))
	var crystal_normal := _texture(CRYSTAL_NORMAL, Vector2i(512, 512))
	if armour_base == null or armour_orm == null or armour_normal == null \
			or armour_emissive == null or crystal_base == null or crystal_orm == null \
			or crystal_normal == null:
		return 1

	var mats: Array[ORMMaterial3D] = [
		_orm_material("M_BlackenedSteel", armour_base, armour_orm, armour_normal),
		_orm_material("M_BrassTrim", armour_base, armour_orm, armour_normal),
		_orm_material("M_Amethyst", crystal_base, crystal_orm, crystal_normal),
		_orm_material("M_RuneEmissive", armour_base, armour_orm, armour_normal,
			armour_emissive, 5.0),
	]
	for mat in mats:
		var path := MAT_DIR + mat.resource_name + ".tres"
		err = ResourceSaver.save(mat, path)
		if err != OK:
			push_error("Save material failed: %s" % error_string(err))
			return 1
		mat.take_over_path(path)
		print("MATERIAL ", path, " orm=", mat.orm_texture != null,
			" normal=", mat.normal_texture != null,
			" emission=", mat.emission_enabled, " energy=", mat.emission_energy_multiplier)

	var root := Node3D.new()
	root.name = "ArcaneCuirass"
	root.set_meta("asset_name", "Cuirass of the Ninth Vigil")
	root.set_meta("asset_version", "1.0")
	root.set_meta("front_axis_godot", "-Z")
	root.set_meta("up_axis_godot", "+Y")
	root.set_meta("attach_wall", "top-centre back; marker local -Z points into the wall (+Z)")
	root.set_meta("lod_paths", PackedStringArray([
		ASSET_DIR + "arcane_cuirass.glb",
		ASSET_DIR + "arcane_cuirass_lod1.glb",
		ASSET_DIR + "arcane_cuirass_lod2.glb",
	]))

	var visual := MeshInstance3D.new()
	visual.name = "Visual"
	visual.mesh = mesh
	for i in mats.size():
		visual.set_surface_override_material(i, mats[i])
	root.add_child(visual)
	visual.owner = root

	var body := StaticBody3D.new()
	body.name = "Collision"
	body.collision_layer = 1
	body.collision_mask = 1
	var hull_node := CollisionShape3D.new()
	hull_node.name = "Hull"
	var hull_points := _hull_points()
	if hull_points.size() < 4 or hull_points.size() > 32:
		push_error("Collision hull has %d points; expected 4..32" % hull_points.size())
		return 1
	var hull := ConvexPolygonShape3D.new()
	hull.points = hull_points
	hull_node.shape = hull
	root.add_child(body)
	body.owner = root
	body.add_child(hull_node)
	hull_node.owner = root

	var marker := Marker3D.new()
	marker.name = "ATTACH_wall"
	marker.position = Vector3(0.0, 0.842, 0.336)
	marker.rotation = Vector3(0.0, PI, 0.0)
	marker.set_meta("points_into_wall", true)
	marker.set_meta("forward_axis", "-Z")
	root.add_child(marker)
	marker.owner = root

	var packed := PackedScene.new()
	err = packed.pack(root)
	if err != OK:
		push_error("Pack scene failed: %s" % error_string(err))
		return 1
	err = ResourceSaver.save(packed, SCENE_PATH)
	if err != OK:
		push_error("Save scene failed: %s" % error_string(err))
		return 1

	print("HULL points=", hull_points.size())
	print("WRAPPER ", SCENE_PATH)
	print("MESH_BYTES ", FileAccess.get_file_as_bytes(MESH_PATH).size())
	print("SCENE_BYTES ", FileAccess.get_file_as_bytes(SCENE_PATH).size())
	print("WRAPPER BUILD PASS")
	# The packed scene is saved; free the authoring nodes before the SceneTree
	# shuts down so their renderer/Jolt RIDs do not leak at exit.
	root.free()
	return 0


func _hull_points() -> PackedVector3Array:
	var report_path := ASSET_DIR + "build_report.json"
	var text := FileAccess.get_file_as_string(report_path)
	if text.is_empty():
		push_error("Cannot read %s" % report_path)
		return PackedVector3Array()
	var data = JSON.parse_string(text)
	if data == null or not data.has("collision"):
		push_error("Malformed build report: %s" % report_path)
		return PackedVector3Array()
	var out := PackedVector3Array()
	for point in data["collision"]["points_godot"]:
		out.append(Vector3(float(point[0]), float(point[1]), float(point[2])))
	return out


func _orm_material(name: String, base: Texture2D, orm: Texture2D,
		normal: Texture2D, emission: Texture2D = null,
		emission_energy: float = 0.0) -> ORMMaterial3D:
	var mat := ORMMaterial3D.new()
	mat.resource_name = name
	mat.albedo_color = Color.WHITE
	mat.albedo_texture = base
	mat.orm_texture = orm
	# ORM channels are sampled directly; 1.0 keeps the baked values.
	mat.metallic = 1.0
	mat.roughness = 1.0
	mat.ao_enabled = true
	mat.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	mat.ao_light_affect = 0.0
	mat.normal_enabled = true
	mat.normal_texture = normal
	mat.normal_scale = 1.0
	mat.cull_mode = BaseMaterial3D.CULL_BACK
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
	if emission != null:
		mat.emission_enabled = true
		mat.emission = Color.WHITE
		mat.emission_texture = emission
		mat.emission_energy_multiplier = emission_energy
	return mat


func _texture(path: String, expected: Vector2i) -> Texture2D:
	var tex := load(path) as Texture2D
	if tex == null:
		push_error("Cannot load texture %s" % path)
		return null
	if Vector2i(tex.get_size()) != expected:
		push_error("Texture %s is %s, expected %s" % [path, tex.get_size(), expected])
		return null
	print("TEXTURE ", path.get_file(), " ", tex.get_size(), " ", tex.get_class())
	return tex


func _find_mesh_instance(node: Node) -> MeshInstance3D:
	if node is MeshInstance3D:
		return node
	for child in node.get_children():
		var found := _find_mesh_instance(child)
		if found != null:
			return found
	return null


func _triangle_count(mesh: Mesh) -> int:
	var total := 0
	for i in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(i)
		var indices = arrays[Mesh.ARRAY_INDEX]
		if indices == null or indices.is_empty():
			total += (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() / 3
		else:
			total += (indices as PackedInt32Array).size() / 3
	return total
