// Smooth object-space value noise, stable across UV seams and pivot changes.
varying vec3 local_position;

void vertex() {
	local_position = VERTEX;
}

float lattice(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

float grain(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	vec3 x = vec3(1.0, 0.0, 0.0);
	vec3 y = x.yxz;
	vec3 z = x.yzx;
	float low = mix(mix(lattice(i), lattice(i+x), f.x), mix(lattice(i+y), lattice(i+x+y), f.x), f.y);
	float high = mix(mix(lattice(i+z), lattice(i+x+z), f.x), mix(lattice(i+y+z), lattice(i+x+y+z), f.x), f.y);
	float footprint = length(fwidth(p));
	return mix(mix(low, high, f.z), 0.5, smoothstep(0.5, 1.5, footprint));
}
