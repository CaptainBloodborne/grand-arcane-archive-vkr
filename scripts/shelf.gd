extends Node3D

signal completion_changed(complete: bool)

@export var rule: ShelfRule
@export var slot_size: ItemData.SizeClass = ItemData.SizeClass.MEDIUM

var is_complete := false
var _pulse_tween: Tween

@onready var _sign_scale: Vector3 = $Sign.scale
@onready var slots: Array[Node] = $Slots.get_children()


func _ready() -> void:
	add_to_group("shelf")
	$Sign.text = rule.label() if rule != null else "?"
	for slot in slots:
		slot.size_class = slot_size
		slot.contents_changed.connect(_check_completion)


func accepts_at(_slot: Area3D, data: ItemData) -> bool:
	return rule != null and rule.accepts(data)

func _check_completion() -> void:
	var shelf_complete := slots.all(
		func(s): return not s.is_empty() and accepts_at(s, s.occupant.data))
	if shelf_complete == is_complete:
		return
	is_complete = shelf_complete
	$Sign.modulate = Color.GREEN if is_complete else Color.WHITE
	if _pulse_tween:
		_pulse_tween.kill()
	$Sign.scale = _sign_scale
	if is_complete:
		_pulse_tween = create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
		_pulse_tween.tween_property($Sign, "scale", _sign_scale * 1.15, 0.15)
		_pulse_tween.tween_property($Sign, "scale", _sign_scale, 0.25)
	completion_changed.emit(is_complete)
