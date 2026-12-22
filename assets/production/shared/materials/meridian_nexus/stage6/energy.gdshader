shader_type spatial;
#include "res://assets/production/shared/materials/meridian_nexus/stage6/grain.gdshaderinc"

uniform vec3 linear_tint;
uniform float strength : hint_range(0.0, 3.0);
uniform float gain : hint_range(0.0, 2.0) = 0.8;
uniform float noise_scale = 42.0;
uniform float lit_base = 0.34;
uniform float face_gain = 0.78;
uniform float edge_gain = 1.08;

void fragment() {
	vec3 p = local_position * noise_scale;
	float field = mix(grain(p), grain(2.0 * p), 0.38);
	float ramp = clamp((field - 0.28) / 0.46, 0.0, 1.0);
	vec3 tint = mix(linear_tint * 0.55, min(linear_tint * 1.18, vec3(1.0)), ramp);
	float facing = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	ALBEDO = linear_tint * lit_base;
	ROUGHNESS = 0.5;
	SPECULAR = 0.3;
	EMISSION = tint * strength * gain * mix(edge_gain, face_gain, facing);
}
