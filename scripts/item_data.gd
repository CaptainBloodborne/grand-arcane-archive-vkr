class_name ItemData
extends Resource
## Describes one kind of shop item. Create instances as .tres files in data/items/.

enum Category { TOME, POTION, WEAPON, ARMOR, ARTIFACT }
enum Element { NONE, FIRE, NATURE, FROST, ARCANE }
enum Shape { BOX, CYLINDER, SPHERE }
enum SizeClass { SMALL, MEDIUM, LONG, LARGE }

@export var id: StringName
@export var display_name := ""
@export var category: Category = Category.TOME
@export var element: Element = Element.NONE
@export_range(1, 5) var rarity := 1
@export var color := Color.WHITE
@export var shape: Shape = Shape.BOX
## Which slots can hold it: a slot takes items of its own class or smaller.
@export var size_class: SizeClass = SizeClass.MEDIUM
## Size in meters. For CYLINDER: x = diameter, y = height. For SPHERE: x = diameter.
@export var size := Vector3(0.05, 0.25, 0.18)
## Optional: replaces the placeholder mesh when art is available.
@export var model: PackedScene


func get_property_value(property: ShelfRule.Property) -> int:
	match property:
		ShelfRule.Property.CATEGORY: return category
		ShelfRule.Property.ELEMENT: return element
		ShelfRule.Property.RARITY: return rarity
		ShelfRule.Property.MIN_RARITY: return rarity
	return -1
