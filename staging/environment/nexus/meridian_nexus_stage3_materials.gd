extends Node3D
## Applies the explicit Stage 3 StandardMaterial3D resources to the imported
## Meridian Nexus GLB. Surface overrides are used so the imported mesh data and
## material slots remain untouched and the mapping stays visible in one place.

const MATERIALS := {
	"MN | Limestone": preload("res://assets/production/shared/materials/meridian_nexus/mn_limestone.tres"),
	"MN | Limestone recess": preload("res://assets/production/shared/materials/meridian_nexus/mn_limestone_recess.tres"),
	"MN | Antique brass": preload("res://assets/production/shared/materials/meridian_nexus/mn_antique_brass.tres"),
	"MN | Aged bronze": preload("res://assets/production/shared/materials/meridian_nexus/mn_aged_bronze.tres"),
	"MN | Meridian teal": preload("res://assets/production/shared/materials/meridian_nexus/mn_meridian_teal.tres"),
	"MN | Bearing race": preload("res://assets/production/shared/materials/meridian_nexus/mn_bearing_race.tres"),
	"MAT | Globe | Meridian Celestial Atlas | P2 C Maximum": preload("res://assets/production/shared/materials/meridian_nexus/mn_globe_atlas.tres"),
}

var applied_surfaces := 0


func _ready() -> void:
	for node in find_children("*", "MeshInstance3D", true, false):
		var mesh_instance := node as MeshInstance3D
		var mesh := mesh_instance.mesh
		if mesh == null:
			continue
		for surface in mesh.get_surface_count():
			var source := mesh.surface_get_material(surface)
			if source == null:
				continue
			var material: StandardMaterial3D = MATERIALS.get(source.resource_name)
			if material == null:
				push_warning("Stage 3 material mapping missing for '%s' on %s" % [source.resource_name, mesh_instance.name])
				continue
			mesh_instance.set_surface_override_material(surface, material)
			applied_surfaces += 1
	print("STAGE3 MATERIALS applied_surfaces=%d" % applied_surfaces)
