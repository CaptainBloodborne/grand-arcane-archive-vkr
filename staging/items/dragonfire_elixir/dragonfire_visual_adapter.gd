extends Node
## Staging-only visual adapter for Dragonfire Elixir playable review.
## Replaces only the potion_fire visual inside an inherited FireBottle scene
## while keeping scripts/fire_bottle.gd on the root Item node so HUD hints,
## snap animation, unknown-profile checks and gameplay rules remain identical.

const DRAGONFIRE_MODEL: PackedScene = preload("res://staging/items/dragonfire_elixir/dragonfire_elixir_dragon_label.glb")

# Godot 4.8 glTF import omits KHR_materials_clearcoat and KHR_materials_specular;
# restore exact Blender master satin glaze clearcoat and specular IOR levels.
const SPECULAR_BY_MAT := {
	"DE_Finish_Closure_Brass": 0.45,
	"DE_Finish_Closure_Cork": 0.25,
	"DE_Finish_Label_FlameAmber": 0.35,
	"DE_Finish_Label_Ink": 0.25,
	"DE_Finish_Label_Parchment": 0.28,
	"DE_Finish_Vessel_AmberRed": 0.38,
}

var _materials: Dictionary = {}


func _ready() -> void:
	var parent := get_parent()
	if parent != null:
		parent.ready.connect(_apply_visual, CONNECT_ONE_SHOT)


func _apply_visual() -> void:
	var bottle := get_parent() as Item
	if bottle == null or bottle.data == null or bottle.data.id != &"potion_fire":
		return

	# Remove procedural body and flame so no duplicate geometry remains.
	for child in bottle.mesh.get_children():
		bottle.mesh.remove_child(child)
		child.free()
	bottle._model_meshes.clear()
	bottle.mesh.mesh = null
	bottle.mesh.material_override = null

	var model := DRAGONFIRE_MODEL.instantiate() as Node3D
	model.name = "DragonfireModel"
	bottle.mesh.add_child(model)

	var combined := AABB()
	var has_bounds := false
	for node in model.find_children("*", "MeshInstance3D", true, false):
		var part := node as MeshInstance3D
		if part == null or part.mesh == null:
			continue
		_apply_finish_fidelity(part)
		bottle._model_meshes.append(part)
		var local_xf := _transform_relative_to(part, model)
		var part_box := local_xf * part.get_aabb()
		combined = part_box if not has_bounds else combined.merge(part_box)
		has_bounds = true

	if not has_bounds:
		push_error("DragonfireModel has no MeshInstance3D bounds")
		return

	# Preserve authored proportions and align bottom-centre anchor on bottle.mesh
	# so snap_transform() seats the base flush at y=0 and scale_bottle() scales from deck.
	bottle.size = combined.size
	bottle.mesh.position = Vector3(0.0, -bottle.size.y / 2.0, 0.0)
	model.position = Vector3(0.0, -combined.position.y, 0.0)

	# Update the per-instance CylinderShape3D created by fire_bottle.gd::_apply_data().
	var shape := CylinderShape3D.new()
	shape.radius = maxf(bottle.size.x, bottle.size.z) / 2.0
	shape.height = bottle.size.y
	bottle.collision.position = Vector3.ZERO
	bottle.collision.shape = shape


static func _transform_relative_to(node: Node3D, ancestor: Node3D) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var cur: Node = node
	while cur != null and cur != ancestor:
		if cur is Node3D:
			xf = (cur as Node3D).transform * xf
		cur = cur.get_parent()
	return xf


func _apply_finish_fidelity(part: MeshInstance3D) -> void:
	for surf in part.mesh.get_surface_count():
		var src := part.mesh.surface_get_material(surf) as StandardMaterial3D
		if src == null:
			continue
		var mname := src.resource_name
		if not SPECULAR_BY_MAT.has(mname):
			continue
		if not _materials.has(mname):
			var mat := src.duplicate() as StandardMaterial3D
			mat.metallic_specular = SPECULAR_BY_MAT[mname]
			if mname == "DE_Finish_Vessel_AmberRed":
				mat.clearcoat_enabled = true
				mat.clearcoat = 0.26
				mat.clearcoat_roughness = 0.30
			_materials[mname] = mat
		part.set_surface_override_material(surf, _materials[mname])
