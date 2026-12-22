extends Node3D

func _enter_tree() -> void:
	# The sandbox packages its desk, overhead instrument, lamp and collider together.
	# Remove this instance before child scripts, animation or physics start.
	$Hall/Table.free()


func set_displays_enabled(enabled: bool) -> void:
	for display: CSGBox3D in $Displays.get_children():
		display.use_collision = enabled
	$Displays.visible = enabled


func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_P:
		# Don't restore a solid around the player during a walk-through.
		var p: Vector3 = $Hall/Player.global_position
		if not $Displays.visible and absf(absf(p.x) - 3.0) < 1.2 and absf(p.z - 0.25) < 1.2:
			return
		set_displays_enabled(not $Displays.visible)
		get_viewport().set_input_as_handled()
