class_name ShelfRule
extends Resource
## Rules for validating items placed on shelves, pedestals, or display cases.

enum Property { CATEGORY, ELEMENT, RARITY, MIN_RARITY, COMPOSITE }

@export var property: Property = Property.ELEMENT
## Enum index for CATEGORY / ELEMENT, or exact value for RARITY / MIN_RARITY.
@export var value := 0
## Optional custom label override shown on signs/HUD (e.g. "Fire Altar", "Legendary Vault").
@export var custom_label := ""

## For composite/compound rules (e.g., Category AND Element, or Rarity threshold).
@export var required_category: ItemData.Category = ItemData.Category.TOME
@export var check_category := false

@export var required_element: ItemData.Element = ItemData.Element.NONE
@export var check_element := false

@export var min_rarity := 1
@export var check_min_rarity := false


func accepts(data: ItemData) -> bool:
	if data == null:
		return false
	match property:
		Property.CATEGORY:
			return data.category == value
		Property.ELEMENT:
			return data.element == value
		Property.RARITY:
			return data.rarity == value
		Property.MIN_RARITY:
			return data.rarity >= value
		Property.COMPOSITE:
			if check_category and data.category != required_category:
				return false
			if check_element and data.element != required_element:
				return false
			if check_min_rarity and data.rarity < min_rarity:
				return false
			return true
	return false


func label() -> String:
	if not custom_label.is_empty():
		return custom_label
	match property:
		Property.CATEGORY:
			return ItemData.Category.keys()[value].capitalize()
		Property.ELEMENT:
			return "%s Items" % ItemData.Element.keys()[value].capitalize()
		Property.RARITY:
			return "Rarity %d" % value
		Property.MIN_RARITY:
			return "Rarity %d+" % value
		Property.COMPOSITE:
			var parts: Array[String] = []
			if check_category:
				parts.append(ItemData.Category.keys()[required_category].capitalize())
			if check_element:
				parts.append(ItemData.Element.keys()[required_element].capitalize())
			if check_min_rarity:
				parts.append("★%d+" % min_rarity)
			return " ".join(parts) if not parts.is_empty() else "Any"
	return "?"
