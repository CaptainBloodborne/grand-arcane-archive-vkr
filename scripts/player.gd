extends CharacterBody3D

const SPEED := 4.0
const GRAVITY := 20.0
const MOUSE_SENS := 0.003

## Text for the HUD: what the player is looking at / holding.
signal hint_changed(text: String)

var _hint := ""
var _warn_until := 0

@onready var camera: Camera3D = $Camera3D
@onready var ray: RayCast3D = $Camera3D/InteractRay
@onready var hold_point: Marker3D = $Camera3D/HoldPoint
#@onready var step_sound: AudioStreamPlayer3D = $StepSound

var held_item: Item = null
var aimed_item: Item = null
var aimed_slot: Area3D = null

var placement_ghost: Node3D
var _ghost_item: Item
var _ghost_material: StandardMaterial3D

func _ready() -> void:
	Input.set_mouse_mode(Input.MOUSE_MODE_CAPTURED)
	ray.collide_with_areas = true
	floor_constant_speed = true
	floor_snap_length = 0.3
	floor_max_angle = deg_to_rad(46.0)
	
func _on_interact() -> void:
	if held_item == null:
		_try_pick_up()
	else:
		_try_place()

func _try_pick_up() -> void:
	if not ray.is_colliding():
		return
	var target = ray.get_collider()
	if target != null and target.is_in_group("slot") and not target.is_empty():
		
		target = target.occupant
	if target != null and target.is_in_group("item"):
		held_item = target

		target.pick_up(hold_point)

func _try_place() -> void:
	if placement_ghost:
		placement_ghost.hide()
	if ray.is_colliding():
		var target = ray.get_collider()
		if target is Item and target.get_parent().is_in_group("slot") and target.get_parent().neutral_preview:
			_warn("That spot is taken")
			return
		if target != null and target.is_in_group("slot"):
			if not target.is_empty():
				_warn("That spot is taken")
			elif not target.accepts(held_item):
				_warn(target.rejection_reason(held_item) if target.has_method("rejection_reason") else "Too big for this shelf")
			else:
				target.place(held_item)
				held_item = null
			return # refused: keep holding
	
	held_item.drop()
	held_item = null

func _warn(text: String) -> void:
	_warn_until = Time.get_ticks_msec() + 1500
	_set_hint(text)


func _set_hint(text: String) -> void:
	if text != _hint:
		_hint = text
		hint_changed.emit(text)


func _describe(item: Item) -> String:
	if item.get_script() == preload("res://scripts/fire_bottle.gd"):
		return ""
	var d := item.data
	return "%s\n%s · %s · rarity %d" % [d.display_name,
		ItemData.Category.keys()[d.category].capitalize(),
		ItemData.Element.keys()[d.element].capitalize(), d.rarity]


func _update_hint() -> void:
	if Time.get_ticks_msec() < _warn_until:
		return
	if held_item != null:
		_set_hint(_describe(held_item))
	elif aimed_item != null:
		_set_hint(_describe(aimed_item))
	else:
		_set_hint("")


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.get_mouse_mode() == Input.MOUSE_MODE_CAPTURED:
		rotate_y(-event.relative.x * MOUSE_SENS)
		camera.rotate_x(-event.relative.y * MOUSE_SENS)
		camera.rotation.x = clampf(camera.rotation.x, -1.4, 1.4)
	
	if event.is_action_pressed("ui_cancel"):
		Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)
		
	if event.is_action_pressed("interact"):
		_on_interact()
		
	if event is InputEventMouseButton and event.pressed \
			and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		get_viewport().set_input_as_handled()

func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= GRAVITY * delta
	else:
		velocity.y = 0.0

	var input_dir := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var dir := (transform.basis * Vector3(input_dir.x, 0.0, input_dir.y)).normalized()
	velocity.x = dir.x * SPEED
	velocity.z = dir.z * SPEED
	
	move_and_slide()
	
	_update_aim()
	_update_aim_slot()
	_update_hint()
	
func _update_aim() -> void:
	var target = null
	if held_item == null and ray.is_colliding():
		target = ray.get_collider()
		if target != null and target.is_in_group("slot") and not target.is_empty():
			target = target.occupant
		if target == null or not target.is_in_group("item"):
			target = null
			
	if target == aimed_item:
		return
		
	if aimed_item != null:
		aimed_item.set_highlighted(false)
	aimed_item = target
	if aimed_item != null:
		aimed_item.set_highlighted(true)
		
func _update_aim_slot() -> void:
	var target = null
	
	if held_item != null and ray.is_colliding():
		
		target = ray.get_collider()

		if target == null or not target.is_in_group("slot") or not target.is_empty():
			target = null
			
	if target != aimed_slot:
		if aimed_slot != null:
			aimed_slot.set_highlighted(false)
		aimed_slot = target
		if aimed_slot != null and not aimed_slot.neutral_preview:
			aimed_slot.set_highlighted(true)
	_update_placement_ghost()

func _update_placement_ghost() -> void:
	if aimed_slot == null or not aimed_slot.neutral_preview or not aimed_slot.accepts(held_item):
		if placement_ghost:
			placement_ghost.hide()
		return
	if placement_ghost == null:
		placement_ghost = Node3D.new()
		placement_ghost.name = "PlacementGhost"
		placement_ghost.top_level = true
		add_child(placement_ghost)
		_ghost_material = StandardMaterial3D.new()
		_ghost_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_ghost_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_ghost_material.albedo_color = Color(0.92, 0.97, 1.0, 0.35)
		_ghost_material.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_ALWAYS
	if _ghost_item != held_item:
		_ghost_item = held_item
		for child in placement_ghost.get_children():
			placement_ghost.remove_child(child)
			child.queue_free()
		for part in held_item.find_children("*", "MeshInstance3D", true, false):
			if not part.is_visible_in_tree():
				continue
			var copy := MeshInstance3D.new()
			copy.mesh = part.mesh
			copy.transform = held_item.global_transform.affine_inverse() * part.global_transform
			copy.material_override = _ghost_material
			copy.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			placement_ghost.add_child(copy)
	placement_ghost.global_transform = aimed_slot.global_transform * held_item.snap_transform(aimed_slot)
	placement_ghost.show()
