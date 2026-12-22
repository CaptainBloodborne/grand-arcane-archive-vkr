@tool
extends Label3D
## Presentation-only plaque controller for WeaponRack review scenes.
## The parent shelf's ShelfRule remains authoritative for sorting and HUD progress.

@export var display_label := "Weapons":
	set(value):
		display_label = value
		if is_node_ready():
			_sync_plaque()

@export var icon_mode := false:
	set(value):
		icon_mode = value
		if is_node_ready():
			_sync_plaque()

@export var left_icon_scene: PackedScene:
	set(value):
		left_icon_scene = value
		if is_node_ready():
			_sync_plaque()

@export var right_icon_scene: PackedScene:
	set(value):
		right_icon_scene = value
		if is_node_ready():
			_sync_plaque()

const INK := Color("391b10")
const INK_COMPLETE := Color("126136")


func _ready() -> void:
	if not Engine.is_editor_hint() and get_parent().has_signal("completion_changed"):
		get_parent().ready.connect(_sync_plaque, CONNECT_ONE_SHOT)
		get_parent().completion_changed.connect(_set_ink)
	else:
		_sync_plaque()


func _sync_plaque() -> void:
	visible = not icon_mode
	if not icon_mode:
		text = display_label if not display_label.is_empty() else text
		_set_ink(false)
	_mount_icon($"../PlaqueMount/LeftIconMount", left_icon_scene if icon_mode else null)
	_mount_icon($"../PlaqueMount/RightIconMount", right_icon_scene if icon_mode else null)


func _mount_icon(mount: Node3D, scene: PackedScene) -> void:
	if mount == null:
		return
	for child in mount.get_children():
		child.free()
	if scene != null:
		mount.add_child(scene.instantiate())


func _set_ink(complete: bool) -> void:
	modulate = INK_COMPLETE if complete else INK
