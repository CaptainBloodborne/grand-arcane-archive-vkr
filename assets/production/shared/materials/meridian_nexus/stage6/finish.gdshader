shader_type spatial;
#include "res://assets/production/shared/materials/meridian_nexus/stage6/grain.gdshaderinc"

// Blender scene-linear values, not display-space color picker values.
uniform vec3 linear_albedo;
uniform float metal : hint_range(0.0, 1.0);
uniform float rough : hint_range(0.0, 1.0);
uniform float variation : hint_range(0.0, 0.5);
uniform float grain_scale = 9.0;

void fragment() {
	vec3 p = local_position * grain_scale;
	float mottling = (mix(grain(p), grain(p * 5.0), 0.35) * 2.0 - 1.0) * variation;
	ALBEDO = linear_albedo * (1.0 + mottling);
	METALLIC = metal;
	ROUGHNESS = clamp(rough - mottling * 0.45, 0.0, 1.0);
}
