@tool
extends Label3D
## Presentation only. The shelf's rule remains authoritative for acceptance and HUD.
@export var display_item: ItemData:
	set(value):
		display_item = value
		if is_node_ready():
			_update_labels()

const INK := Color("391b10")

func _ready() -> void:
	if not Engine.is_editor_hint() and get_parent().has_signal("completion_changed"):
		# Shelf initializes Sign.text with the rule label after its children are ready.
		get_parent().ready.connect(_update_labels, CONNECT_ONE_SHOT)
		get_parent().completion_changed.connect(_set_ink)
	else:
		_update_labels()

func _update_labels() -> void:
	var caption := display_item.display_name if display_item else text
	for label: Label3D in [self, $"../BottomLegend", $"../TopLegend"]:
		label.text = caption
	_set_ink(false)

func _set_ink(complete: bool) -> void:
	for label: Label3D in [self, $"../BottomLegend", $"../TopLegend"]:
		label.modulate = Color("126136") if complete else INK
