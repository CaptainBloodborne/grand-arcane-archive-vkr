extends SceneTree

# Headless acceptance checks for the Godot wrapper plus the Blender build
# report.  Writes staging/items/arcane_cuirass/godot_validation.json.
#
# Run:
#   godot --headless --path . --script res://tools/godot/validate_arcane_cuirass.gd

const ASSET_DIR := "res://staging/items/arcane_cuirass/"
const SCENE_PATH := ASSET_DIR + "arcane_cuirass.tscn"
const REPORT_PATH := ASSET_DIR + "build_report.json"
const OUT_PATH := ASSET_DIR + "godot_validation.json"

const EXPECTED_MATS := [
	"M_BlackenedSteel", "M_BrassTrim", "M_Amethyst", "M_RuneEmissive",
]

var checks: Dictionary = {}
var details: Dictionary = {}
var failures: Array[String] = []


func _init() -> void:
	var ok := _run()
	_write_report(ok)
	print("WRAPPER VALIDATION ", "PASS" if ok else "FAIL")
	quit(0 if ok else 1)


func _run() -> bool:
	var packed := load(SCENE_PATH) as PackedScene
	if not _check("scene_loads", packed != null, SCENE_PATH):
		return false
	var root := packed.instantiate()
	var root3 := root as Node3D
	_check("root_node3d", root3 != null and root.name == "ArcaneCuirass", root.name)
	if root3 == null:
		root.free()
		return false

	var visual := root.get_node_or_null("Visual") as MeshInstance3D
	_check("visual_mesh_instance", visual != null)
	if visual == null:
		root.free()
		return false
	var mesh := visual.mesh
	_check("mesh_four_surfaces", mesh != null and mesh.get_surface_count() == 4,
		mesh.get_surface_count() if mesh != null else -1)
	if mesh == null:
		root.free()
		return false

	var aabb := mesh.get_aabb()
	_check("mesh_dimensions_0_74_x_0_86_x_0_34",
		absf(aabb.size.x - 0.74) <= 0.002
		and absf(aabb.size.y - 0.86) <= 0.002
		and absf(aabb.size.z - 0.34) <= 0.002, aabb)
	_check("mesh_origin_lowest_front_spike",
		absf(aabb.position.x + 0.37) <= 0.003
		and absf(aabb.position.y) <= 0.002
		and absf(aabb.position.z) <= 0.003, aabb.position)
	var tris := _triangle_count(mesh)
	_check("lod0_triangles_le_45k", tris <= 45000, tris)
	_check("mesh_material_free", _mesh_has_no_materials(mesh))

	var mats: Array[ORMMaterial3D] = []
	for i in 4:
		var mat := visual.get_surface_override_material(i)
		var ok: bool = mat is ORMMaterial3D and mat.resource_name == EXPECTED_MATS[i]
		_check("surface_%d_orm_material" % i, ok,
			mat.resource_name if mat != null else "<null>")
		if ok:
			mats.append(mat as ORMMaterial3D)
	_check("four_orm_materials", mats.size() == 4)
	for i in mats.size():
		_check_material(mats[i], i)

	var body := root.get_node_or_null("Collision") as StaticBody3D
	_check("collision_static_body", body != null)
	var hull_node := root.get_node_or_null("Collision/Hull") as CollisionShape3D
	_check("collision_shape_node", hull_node != null)
	var hull: ConvexPolygonShape3D = null
	if hull_node != null:
		hull = hull_node.shape as ConvexPolygonShape3D
	_check("collision_convex_polygon", hull != null)
	if hull != null:
		var points := hull.points
		_check("collision_hull_4_to_32_points",
			points.size() >= 4 and points.size() <= 32, points.size())
		var lo := Vector3(INF, INF, INF)
		var hi := Vector3(-INF, -INF, -INF)
		for p in points:
			lo = lo.min(p)
			hi = hi.max(p)
		var dims := hi - lo
		_check("collision_hull_dimensions_within_2cm",
			absf(dims.x - 0.74) <= 0.02
			and absf(dims.y - 0.86) <= 0.02
			and absf(dims.z - 0.34) <= 0.02, dims)
		_details("collision_bbox_godot", {"min": lo, "max": hi, "dimensions": dims})

	_check("visual_has_no_physics", _find_physics(visual) == null)

	var marker := root.get_node_or_null("ATTACH_wall") as Marker3D
	_check("attach_wall_marker", marker != null)
	if marker != null:
		var want := Vector3(0.0, 0.842, 0.336)
		_check("attach_wall_top_centre_back",
			marker.position.distance_to(want) <= 0.001, marker.position)
		var forward := marker.transform.basis * Vector3(0.0, 0.0, -1.0)
		_check("attach_wall_local_minus_z_points_back",
			forward.dot(Vector3(0.0, 0.0, 1.0)) >= 0.999, forward)
		_check("attach_wall_metadata", marker.get_meta("points_into_wall", false) == true)

	_check("front_axis_metadata_minus_z",
		root.get_meta("front_axis_godot", "") == "-Z")
	var lod_paths = root.get_meta("lod_paths", PackedStringArray())
	var lod_exist: bool = lod_paths.size() == 3
	for path in lod_paths:
		lod_exist = lod_exist and FileAccess.file_exists(path)
	_check("three_lod_files_exist", lod_exist, lod_paths)

	_check_report()

	root.free()
	return failures.is_empty()


func _check_material(mat: ORMMaterial3D, index: int) -> void:
	var name := mat.resource_name
	var size := 512 if name == "M_Amethyst" else 2048
	_check("%s_albedo_texture" % name,
		mat.albedo_texture != null and Vector2i(mat.albedo_texture.get_size()) == Vector2i(size, size),
		mat.albedo_texture.get_size() if mat.albedo_texture != null else null)
	_check("%s_orm_texture" % name,
		mat.orm_texture != null and Vector2i(mat.orm_texture.get_size()) == Vector2i(size, size),
		mat.orm_texture.get_size() if mat.orm_texture != null else null)
	_check("%s_normal_texture" % name,
		mat.normal_enabled and mat.normal_texture != null
		and Vector2i(mat.normal_texture.get_size()) == Vector2i(size, size),
		mat.normal_texture.get_size() if mat.normal_texture != null else null)
	_check("%s_ao_enabled" % name, mat.ao_enabled)
	_check("%s_single_sided" % name, mat.cull_mode == BaseMaterial3D.CULL_BACK, mat.cull_mode)
	_check("%s_external_resource" % name, not mat.resource_path.is_empty(), mat.resource_path)
	if name == "M_RuneEmissive":
		_check("rune_emission_texture",
			mat.emission_enabled and mat.emission_texture != null,
			mat.emission_texture.get_size() if mat.emission_texture != null else null)
		_check("rune_emission_strength_5", is_equal_approx(mat.emission_energy_multiplier, 5.0),
			mat.emission_energy_multiplier)
	else:
		_check("%s_no_emission" % name, not mat.emission_enabled)


func _check_report() -> void:
	var text := FileAccess.get_file_as_string(REPORT_PATH)
	var report = JSON.parse_string(text) if not text.is_empty() else null
	if not _check("build_report_loads", report is Dictionary, REPORT_PATH):
		return
	var r: Dictionary = report
	var bchecks: Dictionary = r["checks"]
	var all_ok := true
	var failed: Array[String] = []
	for key in bchecks:
		if bchecks[key] != true:
			all_ok = false
			failed.append(str(key))
	_check("blender_report_all_checks", all_ok, failed)
	_details("blender_checks", bchecks)

	var tri: Dictionary = r["triangles"]
	_check("lod_triangle_limits",
		int(tri["lod0"]) <= 45000 and int(tri["lod1"]) <= 18000 and int(tri["lod2"]) <= 5000, tri)

	var glb: Dictionary = r["glb"]
	_check("glb_four_primitives", int(glb["primitives"]) == 4, glb["primitives"])
	var gmats: Array = glb["materials"]
	var rune: Dictionary = {}
	var all_single := true
	for m in gmats:
		if m["name"] == "M_RuneEmissive":
			rune = m
		all_single = all_single and m["double_sided"] == false
	_check("glb_four_materials", gmats.size() == 4)
	_check("glb_materials_single_sided", all_single)
	_check("glb_emissive_strength_5",
		not rune.is_empty() and int(rune["emissive_strength"]) == 5, rune)

	var tex_ok := true
	var tex_info := []
	for img in glb["images"]:
		var w := int(img["width"])
		var h := int(img["height"])
		tex_info.append([img["name"], w, h])
		tex_ok = tex_ok and ((w == 2048 and h == 2048) or (w == 512 and h == 512))
	_check("glb_texture_sizes_2k_512", tex_ok, tex_info)

	var uv: Dictionary = r["uv"]
	var ov: Dictionary = uv["overlap"]
	_check("uv_non_overlap",
		float(ov["armour"]["overlap_ratio"]) <= 0.0005
		and float(ov["crystal"]["overlap_ratio"]) <= 0.0005,
		{"armour": ov["armour"]["overlap_ratio"], "crystal": ov["crystal"]["overlap_ratio"]})
	var bounds_ok := true
	for key in ["armour", "crystal"]:
		var b: Array = ov[key]["uv_bounds"]
		bounds_ok = bounds_ok and b[0] >= -1e-5 and b[1] >= -1e-5 and b[2] <= 1.0 + 1e-5 and b[3] <= 1.0 + 1e-5
	_check("uv_bounds_0_1", bounds_ok)
	_check("uv_backplate_mirror_confined",
		float(ov["backplate_mirror"]["overlap_ratio"]) <= 0.02,
		ov["backplate_mirror"]["overlap_ratio"])
	var density: Dictionary = uv["density_after"]
	var density_ok := absf(float(density["Cuirass_Breastplate"]) - 1024.0) / 1024.0 <= 0.05
	density_ok = density_ok and absf(float(r["uv_density_medallion_px_m"]) - 1024.0) / 1024.0 <= 0.15
	for key in density:
		if str(key).begins_with("Fauld_") or str(key).begins_with("Pauldron_"):
			density_ok = density_ok and absf(float(density[key]) - 512.0) / 512.0 <= 0.05
	_check("uv_density_targets", density_ok,
		{"breastplate": density["Cuirass_Breastplate"], "medallion": r["uv_density_medallion_px_m"]})

	var design: Dictionary = r["design"]
	var thick_ok := true
	for t in design["plate_thickness_mm_measured"]:
		thick_ok = thick_ok and float(t) >= 2.0 and float(t) <= 3.0
	_check("plate_thickness_2_3mm", thick_ok, design["plate_thickness_mm_measured"])
	var chamfer_ok := true
	for c in design["chamfer_mm_measured"]:
		chamfer_ok = chamfer_ok and float(c) >= 0.8 and float(c) <= 1.5
	_check("chamfer_0_8_1_5mm_2segments",
		chamfer_ok and int(design["chamfer_segments"]) == 2, design["chamfer_mm_measured"])
	_check("lame_gaps_nominal",
		is_equal_approx(float(design["fauld_lame_radial_gap_mm_nominal"]), 5.0)
		and is_equal_approx(float(design["pauldron_lame_radial_gap_mm_nominal"]), 5.4))
	_check("spike_tip_2mm", is_equal_approx(float(design["spike_tip_diameter_mm"]), 2.0))
	_check("asymmetry_present",
		(design["asymmetry"] as Array).size() == 2, design["asymmetry"])

	var hierarchy: Dictionary = r["source_hierarchy"]
	_check("source_hierarchy_under_root",
		hierarchy["all_meshes_under_root"] == true and int(hierarchy["mesh_count"]) >= 77,
		hierarchy["mesh_count"])
	_check("orientation_front_minus_z", r["orientation"]["front_godot"] == "-Z")
	var col: Dictionary = r["collision"]
	_check("report_collision_hull_le_32", int(col["vertex_count"]) <= 32, col["vertex_count"])
	_check("silhouette_iou_5m",
		float(r["silhouette_5m"]["iou"]) >= 0.975, r["silhouette_5m"]["iou"])


func _mesh_has_no_materials(mesh: Mesh) -> bool:
	for i in mesh.get_surface_count():
		if mesh.surface_get_material(i) != null:
			return false
	return true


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


func _find_physics(node: Node) -> Node:
	if node is CollisionObject3D or node is CollisionShape3D or node is Area3D:
		return node
	for child in node.get_children():
		var found := _find_physics(child)
		if found != null:
			return found
	return null


func _check(name: String, ok: bool, detail = null) -> bool:
	checks[name] = ok
	if detail != null:
		details[name] = detail
	if not ok:
		failures.append(name)
	print(("PASS " if ok else "FAIL ") + name + ("" if detail == null else " :: " + str(detail)))
	return ok


func _details(name: String, value) -> void:
	details[name] = value


func _write_report(ok: bool) -> void:
	var report := {
		"asset": "Cuirass of the Ninth Vigil",
		"scene": SCENE_PATH,
		"generated_at": Time.get_datetime_string_from_system(true),
		"result": "PASS" if ok else "FAIL",
		"checks": checks,
		"failures": failures,
		"details": details,
	}
	var f := FileAccess.open(OUT_PATH, FileAccess.WRITE)
	if f == null:
		push_error("Cannot write %s" % OUT_PATH)
		return
	f.store_string(JSON.stringify(report, "\t"))
	f.close()
	print("WROTE ", OUT_PATH)
