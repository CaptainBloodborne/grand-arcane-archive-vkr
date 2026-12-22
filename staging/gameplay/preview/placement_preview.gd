extends "res://staging/gameplay/fire/fire_player.gd"

var projection := MeshInstance3D.new()
var emblem := MeshInstance3D.new()
var _source: Item

func _ready() -> void:
	super._ready()
	var ghost := StandardMaterial3D.new()
	ghost.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ghost.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ghost.albedo_color = Color(0.92, 0.97, 1.0, 0.35)
	ghost.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_ALWAYS
	for part in [projection, emblem]:
		part.material_override = ghost
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	projection.name = "PlacementProjection"
	projection.top_level = true
	projection.hide()
	projection.add_child(emblem)
	add_child(projection)

func _update_aim_slot() -> void:
	# Replace only the slot overlay; pickup highlights still use the base player.
	var hit := ray.get_collider() if held_item else null
	aimed_slot = hit if hit is Area3D and hit.is_in_group("slot") and hit.is_empty() else null
	if not aimed_slot or not aimed_slot.accepts(held_item):
		projection.hide()
		return
	if held_item != _source:
		_source = held_item
		projection.mesh = held_item.mesh.mesh
		var flame := held_item.mesh.get_child(0) as MeshInstance3D
		emblem.mesh = flame.mesh
		emblem.transform = flame.transform
	# FireBottle.snap_to centers the body half a height above the deck. The
	# mesh origin is the foot; ignore hand rotation and the settle tween scale.
	var center := Vector3.UP * held_item.size.y / 2
	projection.global_transform = aimed_slot.global_transform.translated_local(center + held_item.mesh.position)
	projection.show()

func _try_place() -> void:
	projection.hide()
	super._try_place()
