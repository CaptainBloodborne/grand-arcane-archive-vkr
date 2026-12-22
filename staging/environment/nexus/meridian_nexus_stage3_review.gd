extends Node3D
## Isolated Stage 3 review host. Production scenes, lighting, the receiving desk
## and the sorting gameplay are intentionally untouched.

## Blockout parts superseded by the approved Stage 3 GLB. The blockout foundation
## collision body is preserved; only its visual shell is hidden.
const HIDDEN_CONTEXT := [
	"Foundation/OctagonalPlinth",
	"Pedestal",
	"Armillary/CelestialGlobe",
	"Armillary/GlobeEquator",
	"Armillary/PolarSpindle",
]


func _enter_tree() -> void:
	# The sandbox packages its desk, overhead instrument, lamp and collider together.
	# Remove this instance before child scripts, animation or physics start.
	var table := get_node_or_null("Hall/Table")
	if table != null:
		table.free()
	for path in HIDDEN_CONTEXT:
		var node := get_node_or_null("Context/" + path)
		if node != null:
			node.visible = false


func set_displays_enabled(enabled: bool) -> void:
	for display: CSGBox3D in $Displays.get_children():
		display.use_collision = enabled
	$Displays.visible = enabled


func set_armillary_enabled(enabled: bool) -> void:
	$Context/Armillary.visible = enabled


func _unhandled_key_input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	match event.keycode:
		KEY_P:
			# Don't restore a solid around the player during a walk-through.
			var p: Vector3 = $Hall/Player.global_position
			if not $Displays.visible and absf(absf(p.x) - 3.0) < 1.2 and absf(p.z - 0.25) < 1.2:
				return
			set_displays_enabled(not $Displays.visible)
			get_viewport().set_input_as_handled()
		KEY_A:
			set_armillary_enabled(not $Context/Armillary.visible)
			get_viewport().set_input_as_handled()
		KEY_H:
			$ReviewHUD.visible = not $ReviewHUD.visible
			get_viewport().set_input_as_handled()
