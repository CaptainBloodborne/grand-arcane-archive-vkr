extends "res://scripts/slot.gd"
## Preview-specific rule; existing shelves keep their current behavior.
@export var rule: ShelfRule

func rejection_reason(item: Item) -> String:
	if not is_empty():
		return "That spot is taken"
	if not super.accepts(item):
		return "Too big for this shelf"
	# Wrong elements remain placed; only matching rows count toward completion.
	return ""

func accepts(item: Item) -> bool:
	return rejection_reason(item).is_empty()

func place(item: Item) -> void:
	if accepts(item):
		super.place(item)
