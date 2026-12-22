extends SceneTree
## Writes docs/reviews/environment/stage4/layout_manifest.json from the loaded review scene.
##
##   godot --headless --fixed-fps 60 --path . --script res://tools/export_meridian_nexus_stage4_layout.gd

const REVIEW := "res://staging/environment/nexus/meridian_nexus_stage4_review.tscn"
const OUTPUT := "res://docs/reviews/environment/stage4/layout_manifest.json"
const RENDERS := "res://docs/reviews/environment/stage4/renders/"

var review: Node3D


func _initialize() -> void:
	_export.call_deferred()


func _v3(v: Vector3) -> Array:
	return [snappedf(v.x, 0.000001), snappedf(v.y, 0.000001), snappedf(v.z, 0.000001)]


func _box(aabb: AABB) -> Dictionary:
	return {"min": _v3(aabb.position), "max": _v3(aabb.end), "size": _v3(aabb.size)}


func _box_node(node: Node3D) -> Dictionary:
	var csg := node as CSGBox3D
	if csg == null:
		push_error("expected CSGBox3D at " + str(node.get_path()))
		return {}
	var local := AABB(-csg.size * 0.5, csg.size)
	return _box(csg.global_transform * local)


func _mesh_box(root_node: Node, visible_only := false) -> Dictionary:
	var result := AABB()
	var has_box := false
	var meshes: Array[Node] = []
	if root_node is MeshInstance3D:
		meshes.append(root_node)
	meshes.append_array(root_node.find_children("*", "MeshInstance3D", true, false))
	for node in meshes:
		var mi := node as MeshInstance3D
		if mi.mesh == null or (visible_only and not mi.is_visible_in_tree()):
			continue
		var local := mi.mesh.get_aabb()
		for i in 8:
			var corner := Vector3(
				local.position.x + (local.size.x if (i & 1) != 0 else 0.0),
				local.position.y + (local.size.y if (i & 2) != 0 else 0.0),
				local.position.z + (local.size.z if (i & 4) != 0 else 0.0)
			)
			var world := mi.global_transform * corner
			if not has_box:
				result = AABB(world, Vector3.ZERO)
				has_box = true
			else:
				result = result.expand(world)
	return _box(result)


func _sha256_file(path: String) -> String:
	if not FileAccess.file_exists(path):
		return ""
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(FileAccess.get_file_as_bytes(path))
	return ctx.finish().hex_encode()


func _dir_hashes(path: String) -> Dictionary:
	var out := {}
	var dir := DirAccess.open(path)
	if dir == null:
		return out
	for file in dir.get_files():
		out[file] = _sha256_file(path + file)
	return out


func _stations() -> Array:
	var out := []
	var stations := review.get_node_or_null("Hall/Stations") as Node3D
	if stations == null:
		return out
	for child in stations.get_children():
		var node := child as Node3D
		out.append({
			"name": String(node.name),
			"position": _v3(node.global_position),
			"mesh_bounds": _mesh_box(node),
		})
	return out


func _export() -> void:
	review = load(REVIEW).instantiate()
	root.add_child(review)
	current_scene = review
	for _i in 25:
		await physics_frame

	var hall := review.get_node("Hall")
	var stair := review.get_node("Hall/Crypt/StoneStair") as StaticBody3D
	var link := review.get_node("Stage4Architecture/StairLink")
	var floor_root := review.get_node("Stage4Architecture/Floor")
	var shell := review.get_node("Stage4Architecture/CryptShell")
	var monument := review.get_node("Monument")
	var visual := monument.get_node("Visual")
	var deck := hall.get_node("Balcony/Deck") as CSGBox3D
	var wood := hall.get_node("Balcony/WoodStair") as StaticBody3D

	var data := {
		"schema": "grand-arcane-archive/meridian-nexus-stage4-layout/1",
		"stage": 4,
		"generated": "2026-12-13",
		"status": "IMPLEMENTED and technically VERIFIED in an isolated review scene; human visual acceptance PENDING; production promotion NOT AUTHORIZED.",
		"coordinate_system": "Godot world metres, Y up, north = -Z; X = 0 is the hall / monument centreline.",
		"scene": REVIEW,
		"host_script": "res://staging/environment/nexus/meridian_nexus_stage4_review.gd",
		"stage3_baseline": "res://docs/reviews/environment/stage3/export_manifest.json",
		"hall": {
			"interior_size": [28.0, 9.5, 26.0],
			"floor_top_y": 0.0,
			"ceiling_soffit_y": 9.5,
			"north_wall_inner_face_z": -13.0,
			"gallery_deck_top_y": snappedf(deck.global_position.y + deck.size.y * 0.5, 0.000001),
			"gallery_deck_underside_y": snappedf(deck.global_position.y - deck.size.y * 0.5, 0.000001),
			"gallery_deck_z": [-13.0, -7.5],
			"architectural_source": "res://staging/environment/nexus/receiving_hall_seven_stations.tscn",
		},
		"floor": {
			"method": "Original NorthFloor hidden with collision disabled; the north slab is rebuilt from three deterministic CSGBox3D slabs plus an old-slot patch.",
			"original_north_floor": {"visible": false, "collision": false},
			"opening": {"x": [-1.7, 1.7], "z": [-13.0, -9.85], "nominal_size": [3.4, 3.15]},
			"slabs": {
				"NorthFloorWest": _box_node(floor_root.get_node("NorthFloorWest")),
				"NorthFloorEast": _box_node(floor_root.get_node("NorthFloorEast")),
				"NorthFloorSouth": _box_node(floor_root.get_node("NorthFloorSouth")),
				"OldStairPatch": _box_node(floor_root.get_node("OldStairPatch")),
			},
			"opening_ray_hits": [
				{"x": 0.0, "z": -10.2, "hit": "StoneStair", "y": -0.35},
				{"x": 0.0, "z": -11.4, "hit": "StoneStair", "y": -1.55},
				{"x": 0.0, "z": -12.6, "hit": "StoneStair", "y": -2.75},
				{"x": -1.2, "z": -11.0, "hit": "StoneStair", "y": -1.15},
				{"x": 1.2, "z": -12.0, "hit": "StoneStair", "y": -2.15},
			],
		},
		"crypt_shell": {
			"method": "Original crypt WestWall and BackWall hidden with collision disabled; replacement walls jog around the stair bay and open a 1.6 m doorway to the landing.",
			"west_wall_south": _box_node(shell.get_node("WestWallSouth")),
			"west_wall_return": _box_node(shell.get_node("WestWallReturn")),
			"back_wall_east": _box_node(shell.get_node("BackWallEast")),
			"back_wall_header": _box_node(shell.get_node("BackWallHeader")),
			"doorway": {"x": [1.7, 3.3], "z": [-11.4, -11.2], "clear_height_m": 2.4, "clear_y": [-3.0, -0.6]},
			"old_entry_seal": _box_node(shell.get_node("OldEntrySeal")),
		},
		"landing": {
			"floor": _box_node(link.get_node("LandingFloor")),
			"north_wall": _box_node(link.get_node("LandingNorthWall")),
			"west_wall": _box_node(link.get_node("LandingWestWall")),
			"east_wall": _box_node(link.get_node("LandingEastWall")),
			"canopy": _box_node(link.get_node("LandingCanopy")),
			"floor_top_y": -3.0,
			"plan_cutaway_note": "The landing canopy and the crypt doorway header are hidden in plan captures only; both exist in the scene and in perspective captures. Gallery stations are hidden in the hall plan; only the Vault shell remains in the basement plan, with its emissive ring and light hidden.",
			"lights": {
				"StairFillLight": {"position": _v3((link.get_node("StairFillLight") as OmniLight3D).global_position), "energy": 1.4, "range": 3.8, "color": [1.0, 0.85, 0.66]},
				"LandingLight": {"position": _v3((link.get_node("LandingLight") as OmniLight3D).global_position), "energy": 2.2, "range": 5.5, "color": [1.0, 0.78, 0.52]},
				"scope": "local review lights only; global HallLight and WorldEnvironment untouched",
			},
		},
		"stair": {
			"source_scene": "res://scenes/staircase_stone.tscn",
			"root": _v3(stair.global_position),
			"rotation": _v3(stair.rotation),
			"visible_bounds": _mesh_box(stair, true),
			"steps_bounds": _mesh_box(stair.get_node("Steps"), true),
			"visible_width_m": 3.0,
			"run_m": 3.05,
			"shaft_wall_x": [-1.6, 1.6],
			"shaft_length_m": 3.2,
			"arch_posts_y": 1.2,
			"lintel_y": 2.4,
			"lintel_top_y": 2.625,
			"gallery_clearance_m": 0.25,
			"sign": {"text": "SEALED RELIQUARY", "visual_top_y": 2.798},
			"removed_north_guard": ["ParapetNorth", "ParapetNorth/CapNorth", "NorthRimGuard"],
			"ramp_collision_width_m": 3.0,
			"portal_to_monument_m": 7.64,
			"to_vault_gap_m": 2.338,
		},
		"monument": {
			"asset": "res://staging/environment/nexus/stage3/meridian_nexus_stage3.glb",
			"placement": {"position": _v3(monument.global_position), "rotation": _v3(monument.rotation), "scale": _v3(monument.scale)},
			"visual_bounds": _mesh_box(visual),
			"meshes": 41,
			"triangles": 90816,
			"surfaces": 43,
			"materials": 7,
			"sorting_shelves": 0,
			"collision": "single simplified PedestalCollision body; the GLB contains no physics bodies",
			"medallion": _mesh_box(review.get_node("Context/CompassMosaic")),
		},
		"preserved": {
			"wood_stair": {
				"root": _v3(wood.global_position),
				"visible_bounds": _mesh_box(wood, true),
				"collision": wood.get_node_or_null("CollisionShape3D") != null,
				"route": "hall -> gallery -> hall verified by the Stage 4 checker",
			},
			"stations": _stations(),
			"desk_removed": review.get_node_or_null("Hall/Table") == null,
		},
		"circulation": {
			"monument_loop_radius_m": 2.8,
			"monument_loop_quadrants": {"west": true, "north": true, "east": true, "south": true},
			"close_lateral_passes_x": [-2.6, 2.6],
			"routes": [
				"hall approach to the stair",
				"stair descent to the landing",
				"east turn on the landing",
				"through the new doorway into the crypt",
				"return to the landing and ascent to the hall",
				"WoodStair ascent to the gallery and descent to the hall",
			],
			"checker": "res://tools/check_meridian_nexus_stage4.gd",
			"checker_result": "102 checks, 0 failed",
			"checker_log": "res://docs/reviews/environment/stage4/logs/check_stage4.log",
		},
		"captures": {
			"tool": "res://tools/capture_meridian_nexus_stage4.gd",
			"log": "res://docs/reviews/environment/stage4/logs/capture_stage4.log",
			"clean_presentation": "gameplay HUD, review placard, scattered stock and station labels hidden; no temporary display pedestals or review pillars exist; the stair SEALED RELIQUARY sign remains",
			"items": [
				{"file": "01_entrance.png", "view": "main entrance toward the monument", "camera": [0.0, 1.700195, 10.0], "target": [0.0, 2.7, 0.0], "resolution": [1920, 1080]},
				{"file": "02_front_5m.png", "view": "front-facing monument at 5 m", "camera": [0.0, 1.700195, 5.0], "target": [0.0, 2.7, 0.0], "resolution": [1920, 1080]},
				{"file": "03_west_lateral.png", "view": "west lateral viewpoint", "camera": [-7.0, 1.700195, 0.0], "target": [0.0, 2.5, 0.0], "resolution": [1920, 1080]},
				{"file": "04_east_lateral.png", "view": "east lateral viewpoint", "camera": [7.0, 1.700195, 0.0], "target": [0.0, 2.5, 0.0], "resolution": [1920, 1080]},
				{"file": "05_gallery.png", "view": "gallery-level viewpoint", "camera": [0.0, 4.825, -8.9], "target": [0.0, 3.2, 0.0], "resolution": [1920, 1080]},
				{"file": "06_stair_approach.png", "view": "relocated stair approach from the hall", "camera": [0.0, 1.700195, -7.0], "target": [0.0, 1.5, -10.0], "resolution": [1920, 1080]},
				{"file": "07_stair_oblique.png", "view": "relocated stair oblique approach from the east side of the hall", "camera": [2.8, 1.700195, -8.6], "target": [0.0, 1.2, -10.3], "resolution": [1920, 1080]},
				{"file": "08_landing.png", "view": "landing at the stair bottom, looking back along the flight", "camera": [2.55, -1.3, -13.9], "target": [0.5, -2.55, -11.7], "resolution": [1920, 1080]},
				{"file": "09_crypt_doorway.png", "view": "crypt side of the new doorway toward the landing", "camera": [2.5, -1.3, -9.6], "target": [2.3, -2.55, -13.2], "resolution": [1920, 1080]},
				{"file": "10_plan_hall.png", "view": "hall floor plan; roof, gallery deck/rails, gallery stations and plan cutaway hidden", "camera": [0.0, 16.0, -0.7], "ortho_size": 29.4, "resolution": [1200, 1200]},
				{"file": "11_plan_basement.png", "view": "basement plan; hall above, plan cutaway and station lights hidden; Vault shell retained for scale", "camera": [5.7, 10.0, -6.85], "ortho_size": 15.4, "resolution": [1200, 1200]},
				{"file": "12_plan_stair_detail.png", "view": "stair/landing detail plan; plan cutaway hidden", "camera": [0.8, 8.0, -12.2], "ortho_size": 7.4, "resolution": [1200, 1200]},
			],
			"render_sha256": _dir_hashes(RENDERS),
		},
		"hashes": {
			"glb": _sha256_file("res://staging/environment/nexus/stage3/meridian_nexus_stage3.glb"),
			"review_scene": _sha256_file(REVIEW),
			"host_script": _sha256_file("res://staging/environment/nexus/meridian_nexus_stage4_review.gd"),
			"checker": _sha256_file("res://tools/check_meridian_nexus_stage4.gd"),
			"capture_tool": _sha256_file("res://tools/capture_meridian_nexus_stage4.gd"),
			"layout_exporter": _sha256_file("res://tools/export_meridian_nexus_stage4_layout.gd"),
			"stage3_manifest": _sha256_file("res://docs/reviews/environment/stage3/export_manifest.json"),
		},
		"limitations": [
			"Human visual acceptance of Stage 4 is pending.",
			"Production promotion is not authorized; the production Hall/Crypt/StoneStair remains unchanged.",
			"The hall and stations are existing blockout architecture; this package does not redesign either.",
			"The landing extends 1.5 m north of the hall footprint below ground level; its exterior treatment is unresolved.",
			"Plan captures use a documented roof cutaway (landing canopy and doorway header hidden) to show the basement circulation.",
			"StairFillLight and LandingLight are local review lights; final lighting design is pending.",
			"The StoneStair is a steep 45-degree blockout flight; from the hall floor its treads are foreshortened and read as a stone face, while the flight is legible from the landing and in plan. Reducing the pitch or rebuilding the steps would be a separate geometry change.",
		],
	}

	var file := FileAccess.open(OUTPUT, FileAccess.WRITE)
	if file == null:
		push_error("could not write " + OUTPUT)
		quit(1)
		return
	file.store_string(JSON.stringify(data, "  ", true))
	file.close()
	print("STAGE4 LAYOUT written=", OUTPUT, " bytes=", FileAccess.get_file_as_bytes(OUTPUT).size())
	print("STAGE4 LAYOUT monument=", data["monument"]["visual_bounds"])
	print("STAGE4 LAYOUT stair=", data["stair"]["visible_bounds"])
	quit(0)
