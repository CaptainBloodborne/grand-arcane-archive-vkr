extends SceneTree
## Offline bake only. Use Stage 6 as the material authority; never attach its script to the saved scene.
const GLB := "res://staging/environment/nexus/stage6_1/meridian_nexus_stage6_1.glb"
const TARGET := "res://staging/environment/nexus/models/meridian_nexus_stage6_1.tscn"

func _initialize() -> void:
	var nexus := Node3D.new()
	nexus.name = "MeridianNexusStage6_1"
	var compact := "--compact" in OS.get_cmdline_user_args()
	var source := "res://assets/production/architecture/meridian_nexus/final/meridian_nexus_stage6_1_final.glb" if compact else GLB
	var target := "res://scenes/architecture/meridian_nexus_stage6_1_final.tscn" if compact else TARGET
	var model := (load(source) as PackedScene).instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
	model.name = "Model"
	nexus.add_child(model)
	model.owner = nexus
	nexus.set_editable_instance(model, true)
	nexus.set_script(preload("res://staging/environment/nexus/meridian_nexus_stage6_materials.gd"))
	nexus.call("_ready")
	var surfaces := 0
	for instance in model.find_children("*", "MeshInstance3D", true, false):
		surfaces += instance.mesh.get_surface_count()
	if surfaces == 0 or nexus.get("applied_surfaces") != surfaces:
		push_error("Incomplete material assignment; scene not saved")
		nexus.free()
		quit(1)
		return
	print("Serialized surfaces: ", surfaces)
	nexus.set_script(null)
	var packed := PackedScene.new()
	var result := packed.pack(nexus)
	if result == OK:
		result = ResourceSaver.save(packed, target)
	nexus.free()
	print("STAGE 6.1 SERIALIZATION: ", error_string(result))
	quit(result)
