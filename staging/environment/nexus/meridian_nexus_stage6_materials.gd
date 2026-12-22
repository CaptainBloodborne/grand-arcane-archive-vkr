extends Node3D
## Surface overrides only. Keys are original Blender material names, not node names.

const FINISH_SHADER := preload("res://assets/production/shared/materials/meridian_nexus/stage6/finish.gdshader")
const ENERGY_SHADER := preload("res://assets/production/shared/materials/meridian_nexus/stage6/energy.gdshader")
const MATERIALS := {
	"MN | Meridian teal": preload("res://assets/production/shared/materials/meridian_nexus/stage6/teal.tres"),
	"MN5R | Containment glass": preload("res://assets/production/shared/materials/meridian_nexus/stage6/glass.tres"),
	"MAT | Globe | Meridian Celestial Atlas | P2 C Maximum": preload("res://assets/production/shared/materials/meridian_nexus/mn_globe_atlas.tres"),
}

# Linear albedo, effective metallic, roughness, variation, grain frequency.
const FINISHES := {
	"MN | Limestone": [Vector3(0.473531, 0.417885, 0.304987), 0.0, 0.82, 0.085, 7.0],
	"MN | Limestone recess": [Vector3(0.296138, 0.258183, 0.184475), 0.0, 0.90, 0.085, 7.0],
	"MN | Antique brass": [Vector3(0.467784, 0.323143, 0.109462), 0.56, 0.34, 0.08, 16.0],
	"MN | Aged bronze": [Vector3(0.119716, 0.087618, 0.049586), 0.42, 0.461, 0.24, 12.0],
	"MN | Bearing race": [Vector3(0.017642, 0.016807, 0.013702), 0.48, 0.36, 0.10, 16.0],
}

# Scene-linear emission and strength from build_meridian_nexus_stage5_revision1.py.
const ENERGY := {
	"MN5R | Fire molten heart": [Vector3(1.0, 0.48, 0.015), 2.4],
	"MN5R | Fire flame": [Vector3(0.95, 0.06, 0.0), 0.9],
	"MN5R | Fire flame hot": [Vector3(1.0, 0.45, 0.010), 1.6],
	"MN5R | Fire ember": [Vector3(1.0, 0.62, 0.045), 2.0],
	"MN5R | Fire ember dark": [Vector3(0.60, 0.02, 0.0), 0.6],
	"MN5R | Frost star heart": [Vector3(0.55, 0.92, 1.0), 2.0],
	"MN5R | Frost crystal": [Vector3(0.15, 0.55, 1.0), 1.5],
	"MN5R | Frost shard": [Vector3(0.08, 0.30, 0.90), 0.9],
	"MN5R | Frost dust": [Vector3(0.70, 0.90, 1.0), 1.8],
	"MN5R | Frost mist": [Vector3(0.20, 0.45, 0.90), 0.4],
	"MN5R | Nature seed": [Vector3(0.06, 0.20, 0.01), 0.35],
	"MN5R | Nature heart": [Vector3(0.25, 1.0, 0.08), 1.6],
	"MN5R | Nature vine": [Vector3(0.06, 0.40, 0.02), 0.7],
	"MN5R | Nature leaf": [Vector3(0.20, 0.90, 0.04), 1.3],
	"MN5R | Nature spore": [Vector3(0.70, 1.0, 0.10), 1.6],
	"MN5R | Arcane core": [Vector3(0.12, 0.010, 0.70), 0.8],
	"MN5R | Arcane filament": [Vector3(0.10, 0.010, 0.60), 0.7],
	"MN5R | Arcane accent": [Vector3(0.45, 0.12, 1.0), 1.6],
	"MN5R | Arcane node": [Vector3(0.45, 0.10, 1.0), 1.5],
}

@export_range(0.0, 2.0, 0.01) var energy_gain := 0.8
var applied_surfaces := 0


func _ready() -> void:
	var materials := MATERIALS.duplicate()
	for key in FINISHES:
		var finish := ShaderMaterial.new()
		finish.resource_name = key
		finish.shader = FINISH_SHADER
		var values: Array = FINISHES[key]
		finish.set_shader_parameter("linear_albedo", values[0])
		finish.set_shader_parameter("metal", values[1])
		finish.set_shader_parameter("rough", values[2])
		finish.set_shader_parameter("variation", values[3])
		finish.set_shader_parameter("grain_scale", values[4])
		materials[key] = finish
	for key in ENERGY:
		var energy := ShaderMaterial.new()
		energy.resource_name = key
		energy.shader = ENERGY_SHADER
		energy.set_shader_parameter("linear_tint", ENERGY[key][0])
		energy.set_shader_parameter("strength", ENERGY[key][1])
		energy.set_shader_parameter("gain", energy_gain)
		materials[key] = energy

	for node in $Model.find_children("*", "MeshInstance3D", true, false):
		var instance := node as MeshInstance3D
		if instance.mesh == null:
			continue
		for surface in instance.mesh.get_surface_count():
			var source := instance.mesh.surface_get_material(surface)
			var key := source.resource_name if source else ""
			if not materials.has(key):
				push_error("Stage 6 unmapped material '%s' on %s surface %d" % [key, instance.get_path(), surface])
				continue
			instance.set_surface_override_material(surface, materials[key])
			applied_surfaces += 1
	assert(applied_surfaces > 0, "Stage 6 Model has no mapped surfaces")
