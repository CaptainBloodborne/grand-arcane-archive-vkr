extends ShelfRule

@export var expected: ItemData

func accepts(data: ItemData) -> bool:
	return expected != null and data != null and not expected.id.is_empty() and data.id == expected.id

func label() -> String:
	if expected == null or expected.id.is_empty() or expected.display_name.is_empty():
		return "?"
	return expected.display_name
