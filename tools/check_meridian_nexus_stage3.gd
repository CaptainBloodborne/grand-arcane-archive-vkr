extends SceneTree
## Stage 3 structural, collision, readability-proxy and navigation verification.
##
##   godot --headless --fixed-fps 60 --path . --script res://tools/check_meridian_nexus_stage3.gd
##
## This is an isolated preview check. It does not promote the monument into any
## production scene and does not modify the approved .blend or its textures.

const REVIEW_SCENE := "res://staging/environment/nexus/meridian_nexus_stage3_review.tscn"
const MANIFEST_PATH := "res://docs/reviews/environment/stage3/export_manifest.json"
const GLB_PATH := "res://staging/environment/nexus/stage3/meridian_nexus_stage3.glb"
const SOURCE_PATH := "res://assets/source/architecture/meridian_nexus/meridian_nexus_stage2_refinement_pass2_c_maximum.blend"
const TEXTURE_DIR := "res://assets/production/architecture/meridian_nexus/textures/"
const MATERIAL_DIR := "res://assets/production/shared/materials/meridian_nexus/"
const EXPECTED_TRIANGLES := 90_816
const EXPECTED_SURFACES := 43
const EXPECTED_MATERIAL_COUNTS := {
	"MN | Antique brass": 18,
	"MN | Limestone": 6,
	"MN | Aged bronze": 15,
	"MN | Globe atlas": 1,
	"MN | Bearing race": 1,
	"MN | Limestone recess": 1,
	"MN | Meridian teal": 1,
}

var review: Node3D
var hall: Node3D
var monument: Node3D
var visual: Node3D
var context: Node3D
var player: CharacterBody3D
var failures := 0
var checks := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, msg: String) -> bool:
	checks += 1
	print(("ok   " if ok else "FAIL "), msg)
	if not ok:
		failures += 1
	return ok


func _stop() -> void:
	for action in [&"move_forward", &"move_back", &"move_left", &"move_right"]:
		Input.action_release(action)


func _place_player(pos: Vector3, yaw_rad := 0.0) -> void:
	_stop()
	player.global_position = pos
	player.velocity = Vector3.ZERO
	player.rotation = Vector3(0.0, yaw_rad, 0.0)
	player.get_node("Camera3D").rotation = Vector3.ZERO
	for _i in 10:
		await physics_frame


func _walk_to(target: Vector2, floor_y: float, max_ticks := 300) -> Dictionary:
	var min_y := INF
	var max_y := -INF
	var arrived := false
	for _tick in max_ticks:
		var delta := target - Vector2(player.global_position.x, player.global_position.z)
		_stop()
		if delta.length() < 0.12:
			arrived = true
			break
		if absf(delta.x) > 0.04:
			Input.action_press(&"move_right" if delta.x > 0.0 else &"move_left")
		if absf(delta.y) > 0.04:
			Input.action_press(&"move_back" if delta.y > 0.0 else &"move_forward")
		await physics_frame
		min_y = minf(min_y, player.global_position.y)
		max_y = maxf(max_y, player.global_position.y)
	_stop()
	for _i in 4:
		await physics_frame
	var dist := Vector2(player.global_position.x, player.global_position.z).distance_to(target)
	return {
		"arrived": arrived or (dist < 0.18 and absf(player.global_position.y - (floor_y + 1.0)) < 0.12),
		"pos": player.global_position,
		"dist": dist,
		"min_y": min_y,
		"max_y": max_y,
		"on_floor": player.is_on_floor(),
	}


func _mesh_aabb(root_node: Node) -> AABB:
	var result := AABB()
	var has_box := false
	var meshes: Array[Node] = []
	if root_node is MeshInstance3D:
		meshes.append(root_node)
	meshes.append_array(root_node.find_children("*", "MeshInstance3D", true, false))
	for node in meshes:
		var mi := node as MeshInstance3D
		if mi.mesh == null:
			continue
		var local_box := mi.mesh.get_aabb()
		var xf := mi.global_transform
		for corner_idx in 8:
			var c := Vector3(
				local_box.position.x + (local_box.size.x if (corner_idx & 1) != 0 else 0.0),
				local_box.position.y + (local_box.size.y if (corner_idx & 2) != 0 else 0.0),
				local_box.position.z + (local_box.size.z if (corner_idx & 4) != 0 else 0.0)
			)
			var wc := xf * c
			if not has_box:
				result = AABB(wc, Vector3.ZERO)
				has_box = true
			else:
				result = result.expand(wc)
	return result


func _csg_world_aabb(box: CSGBox3D) -> AABB:
	var half := box.size * 0.5
	return AABB(box.global_position - half, box.size)


func _rect_gap_xz(a: AABB, b: AABB) -> float:
	var dx := maxf(0.0, maxf(a.position.x - (b.position.x + b.size.x), b.position.x - (a.position.x + a.size.x)))
	var dz := maxf(0.0, maxf(a.position.z - (b.position.z + b.size.z), b.position.z - (a.position.z + a.size.z)))
	return Vector2(dx, dz).length()


func _octagon_to_rect_gap_xz(radius_v: float, rect: AABB) -> float:
	var verts := PackedVector2Array()
	for i in 8:
		var ang := i * PI * 0.25
		verts.append(Vector2(cos(ang), sin(ang)) * radius_v)
	var min_d := INF
	var rmin := Vector2(rect.position.x, rect.position.z)
	var rmax := Vector2(rect.position.x + rect.size.x, rect.position.z + rect.size.z)
	for i in 8:
		var a := verts[i]
		var b := verts[(i + 1) % 8]
		for s in 101:
			var p := a.lerp(b, float(s) / 100.0)
			var clamped := Vector2(clampf(p.x, rmin.x, rmax.x), clampf(p.y, rmin.y, rmax.y))
			min_d = minf(min_d, p.distance_to(clamped))
	return min_d


func _circle_to_rect_gap_xz(radius: float, rect: AABB) -> float:
	var rmin := Vector2(rect.position.x, rect.position.z)
	var rmax := Vector2(rect.position.x + rect.size.x, rect.position.z + rect.size.z)
	var clamped := Vector2(clampf(0.0, rmin.x, rmax.x), clampf(0.0, rmin.y, rmax.y))
	return maxf(0.0, clamped.length() - radius)


func _ray_clear(from: Vector3, to: Vector3, exclude: Array[RID] = []) -> Dictionary:
	var q := PhysicsRayQueryParameters3D.create(from, to)
	q.exclude = exclude
	return player.get_world_3d().direct_space_state.intersect_ray(q)


func _sha256_file(path: String) -> String:
	if not FileAccess.file_exists(path):
		return ""
	var data := FileAccess.get_file_as_bytes(path)
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(data)
	return ctx.finish().hex_encode()


func _mesh_by_name(root_node: Node, name: String) -> MeshInstance3D:
	for n in root_node.find_children("*", "MeshInstance3D", true, false):
		if String(n.name) == name.replace(".", "_"):
			return n as MeshInstance3D
	return null


func _run() -> void:
	seed(5331)
	review = load(REVIEW_SCENE).instantiate()
	root.add_child(review)
	current_scene = review
	hall = review.get_node("Hall")
	monument = review.get_node("Monument")
	visual = monument.get_node("Visual")
	context = review.get_node("Context")
	player = hall.get_node("Player")
	for _i in 20:
		await physics_frame

	# 1. Scene isolation and the preserved desk-removal contract.
	_check(review.name == "MeridianNexusStage3Review", "review root is the isolated Stage 3 scene")
	_check(review.get_node_or_null("Hall/Table") == null, "sandbox ReceivingDesk and overhead instrument removed in the preview")
	_check(review.get_node_or_null("Monument") != null and review.get_node_or_null("Context") != null, "GLB monument and preserved blockout context are both present")
	_check(review.get_node_or_null("ReviewHUD") != null, "review placard exists")
	_check(review.get_node_or_null("PedestalCollision") is StaticBody3D, "simplified pedestal collision body is present")

	# 2. GLB hierarchy, mesh separation and source pivots.
	var meshes: Array[Node] = visual.find_children("*", "MeshInstance3D", true, false)
	_check(meshes.size() == 41, "GLB contains exactly 41 approved meshes")
	var foundation_origin := visual.get_node_or_null("Foundation | origin")
	var pedestal_origin := visual.get_node_or_null("Pedestal | origin")
	var pivot := visual.get_node_or_null("GlobePivot") as Node3D
	_check(foundation_origin != null and foundation_origin.get_child_count() == 4, "Foundation | origin keeps its 4 approved children")
	_check(pedestal_origin != null and pedestal_origin.get_child_count() == 33, "Pedestal | origin keeps its 33 approved children")
	_check(pivot != null and pivot.get_child_count() == 4, "GlobePivot keeps 4 independent globe children")
	if pivot != null:
		_check(pivot.position.is_equal_approx(Vector3(0, 4.08, 0)), "GlobePivot position is (0, 4.080, 0)")
		_check(pivot.rotation.is_zero_approx() and pivot.scale.is_equal_approx(Vector3.ONE), "GlobePivot has identity rotation and scale")
		_check(pivot.get_parent() == visual, "GlobePivot is re-rooted under the production visual root")
		var globe_names := []
		for child in pivot.get_children():
			globe_names.append(String(child.name))
		_check(globe_names == ["Globe | Celestial atlas body", "Globe | Equatorial band", "Globe | North polar fitting", "Globe | South polar fitting"], "four approved globe meshes remain independent children of GlobePivot")
	_check(pedestal_origin != null and pedestal_origin.position.is_equal_approx(Vector3(0, 0.72, 0)), "Pedestal | origin keeps its authored 0.720 m elevation")
	_check(foundation_origin != null and foundation_origin.position.is_zero_approx(), "Foundation | origin stays at the hall floor")

	var forbidden_prefixes := ["Armillary", "Mosaic", "Human", "Board", "Review", "SRC", "CTX", "MAT |"]
	var forbidden_hits := []
	for n in meshes:
		for prefix in forbidden_prefixes:
			if String(n.name).begins_with(prefix):
				forbidden_hits.append(String(n.name))
	_check(forbidden_hits.is_empty(), "no armillary, mosaic, human, board, review or context mesh is inside the production GLB")
	_check(visual.find_children("*", "CollisionObject3D", true, false).is_empty(), "the GLB visual hierarchy contains no physics bodies")
	_check(visual.find_children("*", "Camera3D", true, false).is_empty() and visual.find_children("*", "Light3D", true, false).is_empty(), "the GLB contains no cameras or lights")
	_check(visual.find_children("*", "AnimationPlayer", true, false).is_empty(), "the GLB contains no animation player")

	# 3. Triangle, surface and explicit material mapping.
	var triangles := 0
	var surfaces := 0
	var material_counts := {}
	var shader_surfaces := 0
	var missing_overrides := 0
	for n in meshes:
		var mi := n as MeshInstance3D
		triangles += mi.mesh.get_faces().size() / 3
		for s in mi.mesh.get_surface_count():
			surfaces += 1
			var m := mi.get_surface_override_material(s)
			if m == null:
				missing_overrides += 1
			else:
				if m is ShaderMaterial:
					shader_surfaces += 1
				material_counts[m.resource_name] = material_counts.get(m.resource_name, 0) + 1
	_check(triangles == EXPECTED_TRIANGLES, "GLB triangle count is exactly 90,816 (got %d)" % triangles)
	_check(surfaces == EXPECTED_SURFACES, "GLB renders 43 material surfaces (got %d)" % surfaces)
	_check(missing_overrides == 0, "every GLB surface receives an explicit Stage 3 material override")
	_check(shader_surfaces == 0, "no custom ShaderMaterial is used")
	_check(material_counts == EXPECTED_MATERIAL_COUNTS, "surface-to-material mapping matches the authored slot inventory: %s" % str(material_counts))

	var band := visual.get_node("GlobePivot/Globe | Equatorial band") as MeshInstance3D
	var north := visual.get_node("GlobePivot/Globe | North polar fitting") as MeshInstance3D
	var south := visual.get_node("GlobePivot/Globe | South polar fitting") as MeshInstance3D
	var body := visual.get_node("GlobePivot/Globe | Celestial atlas body") as MeshInstance3D
	_check(body.mesh.get_surface_count() == 1 and band.mesh.get_surface_count() == 2 and north.mesh.get_surface_count() == 2 and south.mesh.get_surface_count() == 1, "globe body/band/caps keep their authored material-slot counts")

	# 4. Dimensions and the two approved height references.
	var visual_box := _mesh_aabb(visual)
	var foundation_box := _mesh_aabb(foundation_origin)
	var pedestal_box := _mesh_aabb(pedestal_origin)
	var globe_box := _mesh_aabb(pivot)
	var context_box := _mesh_aabb(context)
	print("STAGE3 BOUNDS visual=%s foundation=%s pedestal=%s globe=%s context=%s" % [visual_box, foundation_box, pedestal_box, globe_box, context_box])
	_check(visual_box.size.is_equal_approx(Vector3(3.5, 5.04, 3.5)), "production GLB envelope is 3.500 x 5.040 x 3.500 m")
	_check(is_equal_approx(visual_box.position.y, 0.0), "production GLB sits on the hall floor")
	_check(foundation_box.size.is_equal_approx(Vector3(3.5, 0.72, 3.5)), "foundation visual is 3.500 m wide and 0.720 m tall")
	_check(pedestal_box.size.is_equal_approx(Vector3(2.959947, 1.99, 2.959947)), "pedestal visual envelope including ribs is 2.960 m wide and 1.990 m tall")
	_check(globe_box.size.is_equal_approx(Vector3(1.92, 1.92, 1.92)), "globe assembly envelope is 1.920 m")
	_check(is_equal_approx(globe_box.position.y, 3.12) and is_equal_approx(globe_box.position.y + globe_box.size.y, 5.04), "globe spans 3.120-5.040 m; 0.410 m authored gap above the pedestal remains visible")
	_check(context_box.size.is_equal_approx(Vector3(7.0, 5.5, 7.0)), "preserved armillary + mosaic context restores the 7.000 m x 5.500 m review composition")
	var ceiling_y := 9.5
	print("STAGE3 CEILING production_clearance=%.3f m context_clearance=%.3f m" % [ceiling_y - (visual_box.position.y + visual_box.size.y), ceiling_y - (context_box.position.y + context_box.size.y)])
	_check(is_equal_approx(ceiling_y - (context_box.position.y + context_box.size.y), 4.0), "review composition keeps the 4.000 m ceiling clearance")

	# 5. Manifest hash and per-object bounds comparison (source vs imported GLB).
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST_PATH))
	_check(not manifest.is_empty(), "export manifest is readable")
	if not manifest.is_empty():
		_check(_sha256_file(SOURCE_PATH) == manifest["source"]["sha256"], "approved Variant C .blend hash still matches the manifest")
		_check(_sha256_file(GLB_PATH) == manifest["export"]["sha256"], "exported GLB hash matches the manifest")
		var texture_hashes_ok := true
		for rec in manifest["textures"]:
			var p: String = "res://" + String(rec["source"])
			var q: String = "res://" + String(rec["runtime_copy"])
			if _sha256_file(p) != rec["source_sha256"] or _sha256_file(q) != rec["runtime_sha256"]:
				texture_hashes_ok = false
		_check(texture_hashes_ok, "all five approved texture maps and their runtime copies are byte-identical to the manifest")
		var missing_objects := 0
		var worst := 0.0
		var worst_name := ""
		for rec in manifest["objects"]:
			var mi := _mesh_by_name(visual, rec["name"])
			if mi == null:
				missing_objects += 1
				continue
			var a := _mesh_aabb(mi)
			var bmin: Array = rec["bounds_world_blender"]["min"]
			var bmax: Array = rec["bounds_world_blender"]["max"]
			var expected_min := Vector3(bmin[0], bmin[2], -bmax[1])
			var expected_max := Vector3(bmax[0], bmax[2], -bmin[1])
			var dmin := maxf(maxf(absf(a.position.x - expected_min.x), absf(a.position.y - expected_min.y)), absf(a.position.z - expected_min.z))
			var dmax := maxf(maxf(absf(a.position.x + a.size.x - expected_max.x), absf(a.position.y + a.size.y - expected_max.y)), absf(a.position.z + a.size.z - expected_max.z))
			var d := maxf(dmin, dmax)
			if d > worst:
				worst = d
				worst_name = rec["name"]
		print("STAGE3 MANIFEST objects=%d missing=%d worst_aabb_delta=%.9f (%s)" % [manifest["objects"].size(), missing_objects, worst, worst_name])
		_check(missing_objects == 0, "all 41 manifest objects are present in the imported GLB")
		_check(worst < 0.001, "all 41 imported world bounds match the approved source within 1 mm")

	# 6. Texture packaging and material values.
	for f in ["globe_basecolor", "globe_emission_mask", "globe_metallic", "globe_normal", "globe_roughness"]:
		var sidecar: String = TEXTURE_DIR + String(f) + ".png.import"
		var text := FileAccess.get_file_as_string(sidecar)
		_check(text.contains('"vram_texture": true') and text.contains("mipmaps/generate=true") and text.contains("detect_3d/compress_to=0"), "%s imports as VRAM texture with mipmaps and no auto-detect rewrite" % f)
	var normal_sidecar := FileAccess.get_file_as_string(TEXTURE_DIR + "globe_normal.png.import")
	_check(normal_sidecar.contains("compress/normal_map=1"), "globe_normal.png is imported as a normal map")
	var globe_mat: StandardMaterial3D = load(MATERIAL_DIR + "mn_globe_atlas.tres")
	_check(globe_mat != null and globe_mat is StandardMaterial3D, "globe uses an explicit StandardMaterial3D resource")
	if globe_mat != null:
		_check(globe_mat.albedo_texture != null and globe_mat.albedo_texture.get_width() == 4096 and globe_mat.albedo_texture.get_height() == 2048, "globe base colour texture is 4096 x 2048")
		_check(globe_mat.emission_texture != null and globe_mat.emission_texture.get_width() == 4096 and globe_mat.emission_texture.get_height() == 2048, "globe emission mask is retained at 4096 x 2048")
		_check(globe_mat.emission_enabled and is_zero_approx(globe_mat.emission_energy_multiplier), "globe emission mask is enabled but emission strength is exactly 0.0")
		_check(globe_mat.normal_texture != null and is_equal_approx(globe_mat.normal_scale, 1.0), "globe normal map is retained at scale 1.0")
		_check(globe_mat.roughness_texture != null and globe_mat.metallic_texture != null, "globe roughness and metallic maps are retained")
		_check(is_equal_approx(globe_mat.metallic_specular, 0.26), "globe specular IOR level maps to 0.26")
		_check(globe_mat.roughness_texture_channel == 0 and globe_mat.metallic_texture_channel == 0, "globe roughness and metallic sample the red channel")
	var expected_values := {
		"mn_limestone.tres": [0.82, 0.0],
		"mn_limestone_recess.tres": [0.9, 0.0],
		"mn_antique_brass.tres": [0.28, 1.0],
		"mn_aged_bronze.tres": [0.461, 0.807],
		"mn_meridian_teal.tres": [0.34, 0.0],
		"mn_bearing_race.tres": [0.36, 0.78],
	}
	for file in expected_values:
		var m: StandardMaterial3D = load(MATERIAL_DIR + file)
		var expected: Array = expected_values[file]
		_check(m != null and is_equal_approx(m.roughness, expected[0]) and is_equal_approx(m.metallic, expected[1]), "%s keeps its documented flat PBR values" % file)

	# 7. Collision interface and navigation.
	var foundation_body := context.get_node("Foundation") as StaticBody3D
	var octagon := foundation_body.get_node("SolidOctagon") as CollisionShape3D
	var hull := octagon.shape as ConvexPolygonShape3D
	var vertex_radius := 0.0
	for p in hull.points:
		vertex_radius = maxf(vertex_radius, Vector2(p.x, p.z).length())
	_check(hull.points.size() == 16 and is_equal_approx(vertex_radius, 1.75), "Foundation/SolidOctagon keeps the 16-point, 1.750 m vertex-radius collision interface")
	var pedestal_collision := review.get_node("PedestalCollision") as StaticBody3D
	var collision_children := pedestal_collision.get_children()
	_check(collision_children.size() == 5, "pedestal/globe collision uses five profile shapes")
	var boxes := 0
	for c in collision_children:
		if (c as CollisionShape3D).shape is BoxShape3D:
			boxes += 1
	_check(boxes == 0, "collision does not fall back to one oversized blocking box")
	_check(is_equal_approx((pedestal_collision.get_node("FootLower").shape as CylinderShape3D).radius, 1.4) and is_equal_approx((pedestal_collision.get_node("FootLower").shape as CylinderShape3D).height, 0.12), "foot collision lower flare is 1.400 m radius x 0.120 m")
	_check(is_equal_approx((pedestal_collision.get_node("FootUpper").shape as CylinderShape3D).radius, 1.0) and is_equal_approx((pedestal_collision.get_node("FootUpper").shape as CylinderShape3D).height, 0.265), "foot collision upper taper is 1.000 m radius x 0.265 m")
	_check(is_equal_approx((pedestal_collision.get_node("Core").shape as CylinderShape3D).radius, 0.9) and is_equal_approx((pedestal_collision.get_node("Core").shape as CylinderShape3D).height, 1.115), "pedestal core collision is 0.900 m radius x 1.115 m")
	_check(is_equal_approx((pedestal_collision.get_node("Capital").shape as CylinderShape3D).radius, 1.23) and is_equal_approx((pedestal_collision.get_node("Capital").shape as CylinderShape3D).height, 0.49), "capital/bearing collision approximates 1.230 m radius x 0.490 m")
	_check(is_equal_approx((pedestal_collision.get_node("GlobeHull").shape as SphereShape3D).radius, 0.96), "globe collision is a 0.960 m sphere above head height")
	_check(context.get_node("CompassMosaic").find_children("*", "CollisionObject3D", true, false).is_empty(), "temporary compass mosaic remains non-colliding")
	_check(visual.find_children("*", "CollisionObject3D", true, false).is_empty(), "production visuals remain independent of collision")

	var cap_radius: float = (player.get_node("CollisionShape3D").shape as CapsuleShape3D).radius
	var cap_height: float = (player.get_node("CollisionShape3D").shape as CapsuleShape3D).height
	print("STAGE3 PLAYER capsule_radius=%.3f diameter=%.3f height=%.3f camera_y=%.3f" % [cap_radius, cap_radius * 2.0, cap_height, player.get_node("Camera3D").position.y])

	await _place_player(Vector3(-3.8, 1.01, 2.6))
	var mosaic_walk := await _walk_to(Vector2(3.8, 2.6), 0.0)
	print("STAGE3 WALK mosaic_traverse arrived=%s y_range=[%.4f, %.4f]" % [mosaic_walk.arrived, mosaic_walk.min_y, mosaic_walk.max_y])
	_check(mosaic_walk.arrived and mosaic_walk.max_y < 1.015 and mosaic_walk.min_y > 0.99, "flat compass mosaic remains walkable with no vertical bump")

	await _place_player(Vector3(0.0, 1.01, 4.0))
	Input.action_press(&"move_forward")
	for _i in 90:
		await physics_frame
	_stop()
	var stop_z := player.global_position.z
	var cam := player.get_node("Camera3D") as Camera3D
	var cam_clip_hits := 0
	for pitch in [-0.9, -0.3, 0.0, 0.5, 1.0]:
		cam.rotation.x = pitch
		var fwd := -cam.global_transform.basis.z
		var hit := _ray_clear(cam.global_position, cam.global_position + fwd * 0.25, [player.get_rid()])
		if not hit.is_empty():
			cam_clip_hits += 1
	cam.rotation.x = 0.0
	print("STAGE3 COLLISION stop_z=%.3f expected~%.3f cam_clip_hits=%d" % [stop_z, 1.75 + cap_radius, cam_clip_hits])
	_check(absf(stop_z - (1.75 + cap_radius)) < 0.08, "player capsule stops at the preserved 1.750 m foundation vertex radius")
	_check(cam_clip_hits == 0, "camera near-field does not clip the monument at closest contact")

	await _place_player(Vector3(0.0, 1.01, 2.6), 0.0)
	player.get_node("Camera3D/InteractRay").force_raycast_update()
	await physics_frame
	_check(player.aimed_item == null and player.aimed_slot == null, "monument does not trigger item/slot interaction")

	var display_rects := {}
	for d in review.get_node("Displays").get_children():
		display_rects[d.name] = _csg_world_aabb(d as CSGBox3D)
	review.set_displays_enabled(true)
	await _place_player(Vector3(-2.0, 1.01, 2.0))
	var ab_west_inner := await _walk_to(Vector2(-2.0, -1.6), 0.0, 180)
	await _place_player(Vector3(2.0, 1.01, 2.0))
	var ab_east_inner := await _walk_to(Vector2(2.0, -1.6), 0.0, 180)
	await _place_player(Vector3(3.9, 1.01, 2.2))
	var ab_east_pinch := await _walk_to(Vector2(3.9, -1.2), 0.0, 180)
	await _place_player(Vector3(-5.0, 1.01, 3.0))
	var ab_west_outer := await _walk_to(Vector2(-5.0, -3.0), 0.0)
	print("STAGE3 A/B WITH DISPLAYS west_inner=%s east_inner=%s east_pinch=%s west_outer=%s" % [ab_west_inner.arrived, ab_east_inner.arrived, ab_east_pinch.arrived, ab_west_outer.arrived])
	_check(not ab_west_inner.arrived and not ab_east_inner.arrived, "with display pedestals ON, the <1.0 m inner gaps remain blocked")
	_check(not ab_east_pinch.arrived, "with East Display ON, the StoneStair pinch remains blocked")
	_check(ab_west_outer.arrived, "with display pedestals ON, outer west circulation still passes")

	review.set_displays_enabled(false)
	await _place_player(Vector3(-2.6, 1.01, 2.5))
	var no_disp_west_close := await _walk_to(Vector2(-2.6, -2.5), 0.0)
	await _place_player(Vector3(2.8, 1.01, 2.5))
	var no_disp_east_close := await _walk_to(Vector2(2.8, -2.5), 0.0)
	await _place_player(Vector3(0.0, 1.01, 2.8))
	var loop_w := await _walk_to(Vector2(-2.8, 0.0), 0.0)
	var loop_n := await _walk_to(Vector2(0.0, -2.8), 0.0)
	var loop_e := await _walk_to(Vector2(2.8, 0.0), 0.0)
	var loop_s := await _walk_to(Vector2(0.0, 2.8), 0.0)
	print("STAGE3 A/B WITHOUT DISPLAYS west_close=%s east_close=%s loop=(%s,%s,%s,%s)" % [no_disp_west_close.arrived, no_disp_east_close.arrived, loop_w.arrived, loop_n.arrived, loop_e.arrived, loop_s.arrived])
	_check(no_disp_west_close.arrived and no_disp_east_close.arrived, "without display pedestals, close circulation on both sides passes")
	_check(loop_w.arrived and loop_n.arrived and loop_e.arrived and loop_s.arrived, "without display pedestals, the 360-degree loop around the mosaic passes")

	# 8. Hall dimensions, preserved clearance findings and gameplay isolation.
	var west_wall := hall.get_node("GrandHall/WestWall") as CSGBox3D
	var east_wall := hall.get_node("GrandHall/EastWall") as CSGBox3D
	var north_wall := hall.get_node("GrandHall/NorthWall") as CSGBox3D
	var south_wall := hall.get_node("GrandHall/SouthWall") as CSGBox3D
	var ceiling := hall.get_node("GrandHall/Ceiling") as CSGBox3D
	var deck := hall.get_node("Balcony/Deck") as CSGBox3D
	var hall_w := (east_wall.global_position.x - east_wall.size.x * 0.5) - (west_wall.global_position.x + west_wall.size.x * 0.5)
	var hall_d := (south_wall.global_position.z - south_wall.size.z * 0.5) - (north_wall.global_position.z + north_wall.size.z * 0.5)
	var gallery_y := deck.global_position.y + deck.size.y * 0.5
	_check(is_equal_approx(hall_w, 28.0) and is_equal_approx(hall_d, 26.0), "hall interior remains 28 x 26 m")
	_check(is_equal_approx(ceiling.global_position.y - ceiling.size.y * 0.5, 9.5), "ceiling soffit remains 9.5 m")
	_check(is_equal_approx(gallery_y, 3.125), "gallery deck top remains +3.125 m")

	var pillar_rects := {}
	for p in review.get_node("Pillars").get_children():
		pillar_rects[p.name] = _csg_world_aabb(p as CSGBox3D)
	var stone_stair_box := _mesh_aabb(hall.get_node("Crypt/StoneStair"))
	var east_pillar_stair := _rect_gap_xz(stone_stair_box, pillar_rects["East"])
	var east_display_stair := _rect_gap_xz(display_rects["East"], stone_stair_box)
	var display_foundation := _octagon_to_rect_gap_xz(1.75, display_rects["West"])
	print("STAGE3 PRESERVED_CLEARANCES east_pillar-StoneStair=%.3f m west_display-foundation=%.3f m east_display-StoneStair=%.3f m" % [east_pillar_stair, display_foundation, east_display_stair])
	_check(absf(east_pillar_stair - 0.195) < 0.005, "pre-existing east pillar-StoneStair clearance remains 0.195 m")
	_check(absf(display_foundation - 0.600) < 0.005, "pre-existing display pedestal-foundation clearance remains 0.600 m")
	_check(absf(east_display_stair - 0.400) < 0.005, "pre-existing east display-StoneStair clearance remains 0.400 m")

	var shelf_count := get_nodes_in_group("shelf").size()
	var slot_count := get_nodes_in_group("slot").size()
	var item_count := get_nodes_in_group("item").size()
	var monument_shelves := 0
	var monument_slots := 0
	var monument_items := 0
	for n in get_nodes_in_group("shelf"):
		if monument.is_ancestor_of(n):
			monument_shelves += 1
	for n in get_nodes_in_group("slot"):
		if monument.is_ancestor_of(n):
			monument_slots += 1
	for n in get_nodes_in_group("item"):
		if monument.is_ancestor_of(n):
			monument_items += 1
	print("STAGE3 GROUPS scene=(shelves=%d, slots=%d, items=%d) monument_added=(%d, %d, %d)" % [shelf_count, slot_count, item_count, monument_shelves, monument_slots, monument_items])
	_check(monument_shelves == 0 and monument_slots == 0 and monument_items == 0, "monument adds zero shelves, slots or items")

	# 9. Sightline diagnostics (printed, not asserted: the hall lighting and
	# temporary context are intentionally unchanged).
	review.set_displays_enabled(true)
	var player_rid := [player.get_rid()] as Array[RID]
	# The pedestal proxy encloses the targets being checked, so exclude it from
	# the two monument sightlines; the diagnostics test for hall occluders.
	var monument_rid := [player.get_rid(), (review.get_node("PedestalCollision") as StaticBody3D).get_rid()] as Array[RID]
	for sc in [
		["entrance_to_globe", Vector3(0.0, 1.70, 10.0), Vector3(0.0, 4.08, 0.0), monument_rid],
		["entrance_to_pedestal", Vector3(0.0, 1.70, 10.0), Vector3(0.0, 1.80, 0.0), monument_rid],
		["entrance_to_stone_stair", Vector3(0.0, 1.70, 10.0), Vector3(5.9, 2.60, 4.0), player_rid],
		["gallery_to_globe", Vector3(0.0, 4.825, -8.3), Vector3(0.0, 4.08, 0.0), monument_rid],
	]:
		var hit := _ray_clear(sc[1], sc[2], sc[3])
		var blocker := "(clear)"
		if not hit.is_empty():
			blocker = "%s at %s" % [hit.collider.name, hit.position]
		print("STAGE3 SIGHT %-28s -> %s" % [sc[0], blocker])

	_check(failures == 0, "all Stage 3 spatial, packaging and circulation assertions passed")
	print("MERIDIAN NEXUS STAGE 3 ", "PASS" if failures == 0 else "FAIL", " (", checks, " checks, ", failures, " failed)")
	quit(1 if failures else 0)
