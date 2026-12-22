shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back;

uniform vec3 linear_tint = vec3(0.86, 0.93, 1.0);
uniform float center_alpha : hint_range(0.0, 1.0) = 0.045;
uniform float edge_alpha : hint_range(0.0, 1.0) = 0.52;
uniform float edge_power : hint_range(1.0, 5.0) = 2.4;
uniform float specular : hint_range(0.0, 1.0) = 0.24;
uniform float rough : hint_range(0.0, 1.0) = 0.26;

void fragment() {
	float edge = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), edge_power);
	ALBEDO = linear_tint;
	SPECULAR = specular;
	ROUGHNESS = rough;
	ALPHA = mix(center_alpha, edge_alpha, edge);
}
