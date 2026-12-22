extends SceneTree
## Windowed Stage 3 performance sample. Not a pass/fail benchmark: it records
## measured frame times and renderer counters for the review composition.
##
##   godot --path . --resolution 1920x1080 --script res://tools/benchmark_meridian_nexus_stage3.gd
##
## No production scene, lighting, environment or project setting is modified.

const REVIEW := "res://staging/environment/nexus/meridian_nexus_stage3_review.tscn"
const OUTPUT := "res://docs/reviews/environment/stage3/performance.json"
const WARMUP_FRAMES := 45
const SAMPLE_FRAMES := 1200

var review: Node3D
var camera: Camera3D


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	seed(5331)
	review = load(REVIEW).instantiate()
	root.add_child(review)
	current_scene = review
	root.size = Vector2i(1920, 1080)
	Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)
	review.get_node("Hall/HUD").hide()
	review.get_node("ReviewHUD").hide()
	# This is a capture-only window setting; it does not touch project.godot.
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	camera = Camera3D.new()
	camera.fov = 75.0
	review.add_child(camera)
	camera.make_current()
	for _i in 20:
		await process_frame

	# Match the 15 m capture: the hall is 26 m deep, so the review camera sits
	# outside the south wall. The capture-only hide/floor extension is visual
	# only and does not touch the review scene, collision or project settings.
	var south_wall := review.get_node("Hall/GrandHall/SouthWall") as CSGBox3D
	var south_floor := review.get_node("Hall/GrandHall/SouthFloor") as CSGBox3D
	var floor_extension := CSGBox3D.new()
	floor_extension.size = Vector3(28, 0.2, 3.5)
	floor_extension.position = Vector3(0, -0.1, 14.75)
	floor_extension.material = south_floor.material
	floor_extension.use_collision = false
	review.add_child(floor_extension)

	var cases := [
		{"name": "5m", "position": Vector3(0, 1.7, 5), "target": Vector3(0, 2.70, 0), "armillary": true, "displays": true},
		{"name": "10m", "position": Vector3(0, 1.7, 10), "target": Vector3(0, 2.70, 0), "armillary": true, "displays": true},
		{"name": "15m", "position": Vector3(0, 1.7, 15), "target": Vector3(0, 2.70, 0), "armillary": true, "displays": true},
		{"name": "10m_no_temp_context", "position": Vector3(0, 1.7, 10), "target": Vector3(0, 2.70, 0), "armillary": false, "displays": false},
	]
	var results := []
	for case in cases:
		review.set_armillary_enabled(case["armillary"])
		review.set_displays_enabled(case["displays"])
		var distance_view: bool = case["name"] == "15m"
		south_wall.visible = not distance_view
		floor_extension.visible = distance_view
		camera.position = case["position"]
		camera.look_at(case["target"])
		for _i in WARMUP_FRAMES:
			await RenderingServer.frame_post_draw
		var deltas := PackedFloat64Array()
		var draw_calls := 0
		var primitives := 0
		var video_mem := 0.0
		var last := Time.get_ticks_usec()
		for _i in SAMPLE_FRAMES:
			await RenderingServer.frame_post_draw
			var now := Time.get_ticks_usec()
			deltas.append(float(now - last) / 1000.0)
			last = now
			draw_calls += int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
			primitives += int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
			video_mem = Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED)
		var sorted := Array(deltas)
		sorted.sort()
		var total := 0.0
		for d in deltas:
			total += d
		var avg := total / deltas.size()
		var result := {
			"case": case["name"],
			"armillary_context": case["armillary"],
			"display_proxies": case["displays"],
			"camera_position": [case["position"].x, case["position"].y, case["position"].z],
			"camera_target": [case["target"].x, case["target"].y, case["target"].z],
			"frames": SAMPLE_FRAMES,
			"avg_frame_ms": avg,
			"median_frame_ms": sorted[sorted.size() / 2],
			"p95_frame_ms": sorted[int(sorted.size() * 0.95)],
			"p99_frame_ms": sorted[int(sorted.size() * 0.99)],
			"avg_fps": 1000.0 / avg,
			"min_frame_ms": sorted[0],
			"max_frame_ms": sorted[-1],
			"avg_draw_calls": float(draw_calls) / SAMPLE_FRAMES,
			"avg_primitives": float(primitives) / SAMPLE_FRAMES,
			"video_mem_mb": video_mem / 1048576.0,
		}
		results.append(result)
		print("STAGE3 PERF %-10s avg=%.3f ms (%.1f fps) median=%.3f p95=%.3f p99=%.3f min=%.3f max=%.3f draw=%.0f prim=%.0f vram=%.1f MB" % [
			result["case"], result["avg_frame_ms"], result["avg_fps"], result["median_frame_ms"],
			result["p95_frame_ms"], result["p99_frame_ms"], result["min_frame_ms"], result["max_frame_ms"],
			result["avg_draw_calls"], result["avg_primitives"], result["video_mem_mb"],
		])

	var payload := {
		"generated": Time.get_datetime_string_from_system(true),
		"engine": Engine.get_version_info()["string"],
		"scene": REVIEW,
		"viewport": [1920, 1080],
		"camera_fov": 75.0,
		"vsync": "disabled for capture only",
		"renderer": ProjectSettings.get_setting("rendering/renderer/rendering_method"),
		"adapter": RenderingServer.get_video_adapter_name(),
		"adapter_vendor": RenderingServer.get_video_adapter_vendor(),
		"api": RenderingServer.get_video_adapter_api_version(),
		"warmup_frames": WARMUP_FRAMES,
		"sample_frames": SAMPLE_FRAMES,
		"results": results,
		"note": "Measured on the current desktop GPU in a windowed run. Values are evidence, not a pass threshold.",
	}
	var file := FileAccess.open(OUTPUT, FileAccess.WRITE)
	if file == null:
		push_error("Cannot write " + OUTPUT)
		quit(1)
		return
	file.store_string(JSON.stringify(payload, "  "))
	file.close()
	review.set_armillary_enabled(true)
	review.set_displays_enabled(true)
	south_wall.show()
	floor_extension.queue_free()
	print("STAGE3 PERF written=" + OUTPUT)
	quit(0)
