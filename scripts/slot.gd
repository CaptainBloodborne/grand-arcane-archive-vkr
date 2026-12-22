extends Area3D

signal contents_changed

## Slot box per size class (x = width, y = height, z = depth), in meters.
const BOXES := {
	ItemData.SizeClass.SMALL: Vector3(0.10, 0.22, 0.10),
	ItemData.SizeClass.MEDIUM: Vector3(0.12, 0.28, 0.22),
	ItemData.SizeClass.LONG: Vector3(0.10, 0.62, 0.14),
	ItemData.SizeClass.LARGE: Vector3(0.35, 0.50, 0.35),
}

@export var highlight_material: Material
@export var snap_rotation_degrees := Vector3.ZERO
@export var snap_offset := Vector3.ZERO
@export var neutral_preview := false
@export var size_class: ItemData.SizeClass = ItemData.SizeClass.MEDIUM:
	set(value):
		size_class = value
		if is_node_ready():
			_apply_size()

@onready var mesh: MeshInstance3D = $MeshInstance3D
@onready var shape: CollisionShape3D = $CollisionShape3D

var occupant: Item = null


func _ready() -> void:
	add_to_group("slot")
	_apply_size()


func _apply_size() -> void:
	var box: Vector3 = BOXES[size_class]
	if snap_rotation_degrees.z != 0:
		box = Vector3(box.y, box.x, box.z)
	var bshape := BoxShape3D.new()
	bshape.size = box
	shape.shape = bshape
	var bmesh := BoxMesh.new()
	bmesh.size = box
	mesh.mesh = bmesh
	shape.position.y = box.y / 2.0
	mesh.position.y = box.y / 2.0


func is_empty() -> bool:
	return occupant == null


func accepts(item: Item) -> bool:
	return item != null and item.data != null and item.data.size_class <= size_class


func place(item: Item) -> void:
	occupant = item
	item.picked_up.connect(_on_item_picked_up, CONNECT_ONE_SHOT)
	item.snap_to(self)
	contents_changed.emit()


func _on_item_picked_up() -> void:
	occupant = null
	contents_changed.emit()


func set_highlighted(on: bool) -> void:
	mesh.material_overlay = highlight_material if on else null
