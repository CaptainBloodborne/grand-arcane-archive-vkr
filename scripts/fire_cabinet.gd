extends "res://scripts/shelf.gd"

const Bottle := preload("res://scripts/fire_bottle.gd")
const RECIPES := [preload("res://data/items/potion_fire.tres"), preload("res://data/items/potion_ember.tres"), preload("res://data/items/potion_live_lava.tres")]
const INKS := [Color("391b10"), Color("c10d13"), Color("00602b")]
enum State { NORMAL, ERROR, RESTORED }

class Row:
	var slots: Array[Node] = []
	var plaque: Label3D
	var border := StandardMaterial3D.new()
	var pulse: Tween
	var state := State.NORMAL

var rows: Array[Row] = []

func _ready() -> void:
	super._ready()
	for i in 3:
		var row := Row.new()
		row.plaque = get_node(["TopLegend", "Sign", "BottomLegend"][i])
		row.slots = slots.slice(i * 5, (i + 1) * 5)
		_style(row, i)
		rows.append(row)

func accepts_at(slot: Area3D, data: ItemData) -> bool:
	var index := slots.find(slot)
	if index < 0 or data == null or data.id.is_empty():
		return false
	return data.category == ItemData.Category.POTION and data.element == ItemData.Element.FIRE and data.id == RECIPES[index / 5].id

func _check_completion() -> void:
	for row in rows:
		var correct := 0
		var wrong := 0
		for slot in row.slots:
			if not slot.is_empty():
				if accepts_at(slot, slot.occupant.data):
					correct += 1
				else:
					wrong += 1
		var state := State.ERROR if wrong > 0 else (State.RESTORED if correct == 5 else State.NORMAL)
		if state != row.state:
			row.state = state
			if row.pulse:
				row.pulse.kill()
			row.plaque.scale = Vector3.ONE
			row.plaque.modulate = INKS[state]
			row.border.albedo_color = INKS[state]
			if state != State.NORMAL:
				row.pulse = row.plaque.create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
				row.pulse.tween_property(row.plaque, "scale", Vector3.ONE * 1.16, 0.12)
				row.pulse.tween_property(row.plaque, "scale", Vector3.ONE, 0.22)
	var complete := rows.all(func(row): return row.state == State.RESTORED)
	if complete != is_complete:
		is_complete = complete
		completion_changed.emit(complete)

func _style(row: Row, i: int) -> void:
	var label := row.plaque
	label.text = RECIPES[i].display_name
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
