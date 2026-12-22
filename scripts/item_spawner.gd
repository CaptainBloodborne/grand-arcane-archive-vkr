extends Node3D

@export var item_scene: PackedScene
@export var items: Array[ItemData] = []
@export var copies_each := 3
@export var area := Vector3(3.0, 0.0, 3.0)


func _ready() -> void:
	var n := 0
	for data in items:
		for i in copies_each:
			var item := item_scene.instantiate() as Item
			item.data = data
			item.name = "%s_%d" % [data.id, i]
			item.position = Vector3(
				randf_range(-area.x / 2, area.x / 2),
				0.5 + n * 0.1,
				randf_range(-area.z / 2, area.z / 2))
			add_child(item)
			n += 1
