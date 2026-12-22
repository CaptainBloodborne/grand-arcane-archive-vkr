extends "res://scripts/player.gd"

func _try_place() -> void:
	# A broad bottle can intercept the ray before its narrower slot.
	var hit := ray.get_collider()
	if hit is Item and hit.get_parent().is_in_group("slot"):
		_warn("That spot is taken")
		return
	super._try_place()

func _describe(_item: Item) -> String:
	return ""
