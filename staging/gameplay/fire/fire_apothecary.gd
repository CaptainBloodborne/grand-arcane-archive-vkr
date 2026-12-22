extends Node3D

const Bottle := preload("fire_bottle.gd")
const ITEM := preload("res://scenes/item.tscn")
const SLOT := preload("res://scenes/slot.tscn")
const FIRE := preload("res://data/items/potion_fire.tres")
const INKS := [Color("391b10"), Color("c10d13"), Color("00602b")]

enum State { NORMAL, ERROR, RESTORED }
signal completion_changed(complete: bool)

class FireRule extends "res://staging/gameplay/shared/apothecary_rule.gd":
	static func valid(data: ItemData) -> bool:
		return data != null and not data.id.is_empty() and data.category == ItemData.Category.POTION and data.element == ItemData.Element.FIRE

	func accepts(data: ItemData) -> bool:
		return valid(expected) and valid(data) and super.accepts(data)

class Row:
	var rule := FireRule.new()
	var slots: Array[Node] = []
	var plaque: Label3D
	var border := StandardMaterial3D.new()
	var pulse: Tween
	var correct := 0
	var wrong := 0
	var state := State.NORMAL

var rows: Array[Row] = []
var complete := false
var cue: Tween
@onready var cabinet := $ApothecaryZone/ShelfPotion3
@onready var supply := $ApothecaryZone/Supply

func _ready() -> void:
	$Player.hint_changed.connect(func(text: String): $HUD/HintLabel.text = text)
	$Player.camera.rotation.x = -0.3
	var ids := {}
	for i in 3:
		var row := Row.new()
		var data := FIRE.duplicate() as ItemData
		data.id = [&"potion_fire", &"potion_ember", &"potion_live_lava"][i]
		data.display_name = [FIRE.display_name, "Ember Potion", "Live Lava"][i]
		data.rarity = i + 1
		if not FireRule.valid(data) or ids.has(data.id):
			push_error("Invalid Fire Apothecary definition: " + str(data.id))
			return
		ids[data.id] = true
		row.rule.expected = data
		row.plaque = cabinet.get_node(["TopLegend", "Sign", "BottomLegend"][i])
		_style(row, i)
		rows.append(row)
		for col in 5:
			var marker: Marker3D = cabinet.get_node("PlacementMarkers/%s%d" % [["Top", "Middle", "Bottom"][i], col+1])
			var slot: Area3D
			if col == 2:
				slot = cabinet.get_node("Slots/Slot%d" % (3-i))
			else:
				slot = SLOT.instantiate()
				slot.name = marker.name
				slot.size_class = ItemData.SizeClass.SMALL
				cabinet.get_node("Slots").add_child(slot)
			slot.transform = marker.transform
			row.slots.append(slot)
			slot.contents_changed.connect(_evaluate.bind(row))
			var item := ITEM.instantiate() as Item
			item.set_script(Bottle)
			item.highlight_material = preload("res://assets/production/shared/materials/highlight_material.tres")
			item.profile = i
			item.data = data
			item.name = "%s_%d" % [data.id, col]
			add_child(item)
			item.rotation.y = -PI / 2
			item.global_position = supply.global_position + Vector3(((i+col)%3-1)*0.27, 0.45 + item.size.y/2 + 0.002, (col-2)*0.30)
	completion_changed.connect(_feedback)
	_update_progress()

func _style(row: Row, i: int) -> void:
	var label := row.plaque
	label.text = row.rule.label()
	label.pixel_size = 0.0006
	label.position.z = 0.218
	label.rotation.x = -0.15 - i * 0.14
	label.modulate = INKS[State.NORMAL]
	var panel := MeshInstance3D.new()
	var face := BoxMesh.new()
	face.size = Vector3(0.58, 0.068, 0.006)
	panel.mesh = face
	panel.position.z = -0.005
	var parchment := StandardMaterial3D.new()
	parchment.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	parchment.albedo_color = Color("ffe1a3")
	panel.material_override = parchment
	label.add_child(panel)
	var rim := MeshInstance3D.new()
	var border := BoxMesh.new()
	border.size = Vector3(0.594, 0.078, 0.006)
	rim.mesh = border
	rim.position.z = -0.01
	row.border.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	row.border.albedo_color = INKS[State.NORMAL]
	rim.material_override = row.border
	label.add_child(rim)
	var icon := MeshInstance3D.new()
	icon.mesh = Bottle.silhouette(i)
	icon.scale = Vector3(1, 1, 0.04) * (0.056 / icon.mesh.get_aabb().size.y)
	icon.position = Vector3(-0.245, -0.028, 0.001)
	var ink := StandardMaterial3D.new()
	ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ink.albedo_color = INKS[State.NORMAL]
	icon.material_override = ink
	label.add_child(icon)

func _evaluate(row: Row) -> void:
	row.correct = 0
	row.wrong = 0
	for slot in row.slots:
		if not slot.is_empty():
			if row.rule.accepts(slot.occupant.data):
				row.correct += 1
			else:
				row.wrong += 1
	var state := State.NORMAL
	if row.wrong > 0:
		state = State.ERROR
	elif row.correct == 5:
		state = State.RESTORED
	if state != row.state:
		row.state = state
		if row.pulse:
			row.pulse.kill()
		row.plaque.scale = Vector3.ONE
		row.plaque.modulate = INKS[state]
		row.border.albedo_color = INKS[state]
		if state != State.NORMAL:
			row.pulse = row.plaque.create_tween()
			row.pulse.tween_property(row.plaque, "scale", Vector3.ONE * 1.16, 0.12)
			row.pulse.tween_property(row.plaque, "scale", Vector3.ONE, 0.22)
	_update_progress()

func _update_progress() -> void:
	var count := 0
	for row in rows:
		count += row.correct
	$HUD/Progress/ItemsLabel.text = "Items sorted: %d / 15" % count
	$HUD/Progress/ContainersLabel.text = "Containers completed: %d / 1" % int(count == 15)
	if complete != (count == 15):
		complete = count == 15
		completion_changed.emit(complete)

func _feedback(restored: bool) -> void:
	if cue:
		cue.kill()
	var banner := $HUD/CompletionLabel
	banner.visible = restored
	if restored:
		banner.text = "Cabinet Restored!"
		cue = create_tween()
		cue.tween_interval(1.5)
		cue.tween_callback(banner.hide)

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("reload"):
		get_tree().reload_current_scene()
