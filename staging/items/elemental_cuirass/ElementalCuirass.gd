@tool
extends Node3D

enum Element { FIRE, WATER, EARTH, AIR }

const MODELS := [
    preload("Fire_Cuirass.glb"),
    preload("Water_Cuirass.glb"),
    preload("Earth_Cuirass.glb"),
    preload("Air_Cuirass.glb"),
]

@export var element: Element = Element.FIRE:
    set(value):
        element = value
        if is_node_ready():
            _show_element()

var displayed_model: Node3D

func _ready() -> void:
    _show_element()

func _show_element() -> void:
    if is_instance_valid(displayed_model):
        remove_child(displayed_model)
        displayed_model.queue_free()
    displayed_model = MODELS[element].instantiate()
    add_child(displayed_model)
