extends Node3D

func set_review_hud_enabled(enabled: bool) -> void:
	$ReviewHUD.visible = enabled

func set_clean_presentation(enabled: bool) -> void:
	$Hall/HUD.visible = not enabled
	$ReviewHUD.visible = not enabled
	$Hall/Items.visible = not enabled
	for label in $Hall/Stations.find_children("*", "Label3D", true, false):
		(label as Label3D).visible = not enabled

func get_stair() -> StaticBody3D:
	return $Hall/Crypt/StoneStair

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_H:
		set_review_hud_enabled(not $ReviewHUD.visible)
		get_viewport().set_input_as_handled()
