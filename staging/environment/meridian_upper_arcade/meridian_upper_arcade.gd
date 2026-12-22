extends Node3D
class_name MeridianUpperArcade
## Shared-frame Meridian upper arcade. The frame and both inserts are separate
## imports with the same origin; only one insert is visible at a time.

signal variant_changed(variant: StringName)

const GLASS_MATERIALS := {
	"Quarry | mist blue": preload("res://staging/environment/meridian_upper_arcade/meridian_quarry_mist_blue.tres"),
	"Quarry | reed teal": preload("res://staging/environment/meridian_upper_arcade/meridian_quarry_reed_teal.tres"),
	"Quarry | silver blue": preload("res://staging/environment/meridian_upper_arcade/meridian_quarry_silver_blue.tres"),
	"Quarry | straw amber": preload("res://staging/environment/meridian_upper_arcade/meridian_quarry_straw_amber.tres"),
}

var _variant := 0
@export_enum("Glazed", "Blind") var variant: int:
	get:
		return _variant
	set(value):
		_variant = clampi(value, 0, 1)
		_apply_variant()

@onready var glazed_insert: Node3D = $GlazedInsert
@onready var blind_insert: Node3D = $BlindInsert


func _ready() -> void:
	_apply_glass_overrides()
	_apply_variant()


func set_variant(variant_name: StringName) -> void:
	variant = 0 if variant_name == &"glazed" else 1


func get_variant_name() -> StringName:
	return &"glazed" if _variant == 0 else &"blind"


func _apply_variant() -> void:
	if not is_node_ready():
		return
	glazed_insert.visible = _variant == 0
	blind_insert.visible = _variant == 1
	variant_changed.emit(get_variant_name())


func _apply_glass_overrides() -> void:
	# KHR_materials_transmission is not imported as Godot transparency.
	# Replace only the named quarry surfaces; lead and timber stay as imported.
	for child in glazed_insert.find_children("*", "MeshInstance3D", true, false):
		var mesh_instance := child as MeshInstance3D
		if mesh_instance == null or mesh_instance.mesh == null:
			continue
		for surface in mesh_instance.mesh.get_surface_count():
			var material := mesh_instance.get_active_material(surface)
			if material and GLASS_MATERIALS.has(material.resource_name):
				mesh_instance.set_surface_override_material(surface, GLASS_MATERIALS[material.resource_name])
