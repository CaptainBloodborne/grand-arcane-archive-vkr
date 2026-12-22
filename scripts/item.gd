class_name Item
extends RigidBody3D

signal picked_up

const MIN_LAND_SPEED := 0.6

@export var data: ItemData
@export var highlight_material: Material
@export var hold_speed := 12.0

var is_held := false
var home_parent: Node = null
var size: Vector3

var _default_layer := 0
var _model_meshes: Array[MeshInstance3D] = []
var _last_speed := 0.0

@onready var collision: CollisionShape3D = $CollisionShape3D
@onready var land_sound: AudioStreamPlayer3D = $LandSound
@onready var mesh: MeshInstance3D = $MeshInstance3D


func _ready() -> void:
	add_to_group("item")
	_default_layer = collision_layer
	if data == null:
		push_error("Item '%s' has no ItemData" % name)
		return
	_apply_data()


func _apply_data() -> void:
	size = data.size * randf_range(0.95, 1.05)
	var mat := StandardMaterial3D.new()
	var c := data.color
	c.v *= randf_range(0.8, 1.0)
	mat.albedo_color = c

	match data.shape:
		ItemData.Shape.CYLINDER:
			var cyl := CylinderMesh.new()
			cyl.top_radius = size.x / 2.0
			cyl.bottom_radius = size.x / 2.0
			cyl.height = size.y
			mesh.mesh = cyl
			var cshape := CylinderShape3D.new()
			cshape.radius = size.x / 2.0
			cshape.height = size.y
			collision.shape = cshape
		ItemData.Shape.SPHERE:
			var sph := SphereMesh.new()
			sph.radius = size.x / 2.0
			sph.height = size.x
			mesh.mesh = sph
			var sshape := SphereShape3D.new()
			sshape.radius = size.x / 2.0
			collision.shape = sshape
		_:
			var box := BoxMesh.new()
			box.size = size
			mesh.mesh = box
			var bshape := BoxShape3D.new()
			bshape.size = size
			collision.shape = bshape
	mesh.set_surface_override_material(0, mat)

	if data.model != null:
		mesh.visible = false
		var m_inst := data.model.instantiate()
		add_child(m_inst)
		for child in m_inst.find_children("*", "MeshInstance3D", true, false):
			_model_meshes.append(child as MeshInstance3D)


func pick_up(hold_point: Node3D) -> void:
	picked_up.emit()
	# Remember where to drop: the last non-slot parent (world / table).
	if not get_parent().is_in_group("slot"):
		home_parent = get_parent()
	is_held = true
	freeze = true
	collision_layer = 0 # held item must not block the interact ray
	reparent(hold_point)


func drop() -> void:
	is_held = false
	collision_layer = _default_layer
	if not is_instance_valid(home_parent):
		home_parent = get_tree().current_scene
	reparent(home_parent)
	freeze = false


func _physics_process(delta: float) -> void:
	_last_speed = linear_velocity.length()
	if is_held:
		position = position.lerp(Vector3.ZERO, delta * hold_speed)
		quaternion = quaternion.slerp(Quaternion.IDENTITY, delta * hold_speed)


func snap_transform(slot: Node3D) -> Transform3D:
	var snap_rot := Vector3.ZERO
	var snap_off := Vector3(0, size.y / 2.0, 0)
	if "snap_rotation_degrees" in slot:
		snap_rot = slot.snap_rotation_degrees
	if "snap_offset" in slot and slot.snap_offset != Vector3.ZERO:
		snap_off = slot.snap_offset
	elif snap_rot.z != 0 or snap_rot.x != 0:
		# Resting horizontally: height is along the floor
		snap_off = Vector3(0, size.x / 2.0, 0)

	var rad := Vector3(deg_to_rad(snap_rot.x), deg_to_rad(snap_rot.y), deg_to_rad(snap_rot.z))
	return Transform3D(Basis.from_euler(rad), snap_off)

func snap_to(slot: Node3D) -> void:
	is_held = false
	freeze = true
	collision_layer = _default_layer
	reparent(slot)
	var target := snap_transform(slot)
	var t := create_tween().set_parallel()
	t.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_property(self, "position", target.origin, 0.2)
	t.tween_property(self, "quaternion", target.basis.get_rotation_quaternion(), 0.2)
	t.chain().tween_callback(_on_snapped)


func _on_snapped() -> void:
	land_sound.pitch_scale = randf_range(0.9, 1.1)
	land_sound.play()


func set_highlighted(on: bool) -> void:
	mesh.material_overlay = highlight_material if on else null
	for m in _model_meshes:
		m.material_overlay = highlight_material if on else null


func _on_body_entered(_body: Node) -> void:
	if is_held or freeze or _last_speed < MIN_LAND_SPEED:
		return
	land_sound.pitch_scale = randf_range(0.9, 1.1)
	land_sound.play()
