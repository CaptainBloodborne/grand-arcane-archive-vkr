extends Node3D
## First-person review of the approved Meridian upper arcade. Review only:
## no sorting slots, no production wall change, no gameplay integration.

const VARIANTS := {
	&"glazed": "Glazed Gothic window (primary)",
	&"blind": "Blind Gothic arcade (secondary)",
}

@onready var arcade: MeridianUpperArcade = $Bay/MeridianUpperArcade
@onready var variant_label: Label = $ReviewHUD/Variant


func _ready() -> void:
	# Start cursor-visible so captured-pointer motion cannot swing the review
	# camera before the first frame; a click captures it for free look.
	Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)
	# Look slightly up from eye height so the full arcade and shelf fit together.
	$Player/Camera3D.rotation.x = deg_to_rad(8.0)
	arcade.variant_changed.connect(_on_variant_changed)
	arcade.set_variant(&"glazed")
	_on_variant_changed(arcade.get_variant_name())
	_settle_review_camera.call_deferred()


func _settle_review_camera() -> void:
	Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)
	$Player/Camera3D.rotation.x = deg_to_rad(8.0)


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey) or not event.pressed or event.echo:
		return
	match (event as InputEventKey).physical_keycode:
		KEY_G:
			arcade.set_variant(&"glazed")
		KEY_B:
			arcade.set_variant(&"blind")
		KEY_H:
			$ReviewHUD.visible = not $ReviewHUD.visible


func _on_variant_changed(variant: StringName) -> void:
	variant_label.text = "Variant: " + VARIANTS.get(variant, "unknown")
