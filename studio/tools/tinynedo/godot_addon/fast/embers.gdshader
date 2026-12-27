shader_type particles;
// Embers (cloud batch 54): born where the foot of the flame is hot, carried by the gas a little behind its speed, heavier than air, and
// cooling faster in cool air until they go out. They live in the world, so a carried fire leaves them behind; the grid is in the space
// of FastFire3D (EMISSION_TRANSFORM), whose box stands on the node.

uniform sampler3D gas : filter_linear, repeat_disable;     // y: temperature
uniform sampler3D speed : filter_linear, repeat_disable;   // m/s
uniform vec3 size = vec3(1.5, 3.0, 1.5);
uniform float radius = 0.3;
uniform bool alive = true;                 // false: no new ones, the fire is out

float hash(float n) { return fract(sin(n * 12.9898) * 43758.5453); }
vec3 box_uv(vec3 p) { return vec3(p.x / size.x + 0.5, p.y / size.y, p.z / size.z + 0.5); }

void start() {
	float seed = float(INDEX) * 7.31 + float(NUMBER) * 0.137;
	float a = hash(seed) * TAU, d = sqrt(hash(seed + 1.7)) * radius * 0.8;
	vec3 p = vec3(cos(a) * d, radius * (0.2 + 0.6 * hash(seed + 3.1)), sin(a) * d);
	TRANSFORM = mat4(1.0);
	TRANSFORM[3].xyz = (EMISSION_TRANSFORM * vec4(p, 1.0)).xyz;
	VELOCITY = vec3(0.0);
	CUSTOM = vec4(0.0, 0.7 + 0.3 * hash(seed + 5.3), 0.5 + hash(seed + 6.7), 0.0);   // age, glow, size
	float t = texture(gas, box_uv(p)).y;
	ACTIVE = alive && t > 0.25 && hash(seed + 9.1) < t;                    // only where it burns, more where it burns hotter
}

void process() {
	vec3 p = (inverse(EMISSION_TRANSFORM) * vec4(TRANSFORM[3].xyz, 1.0)).xyz, uv = box_uv(p);
	vec3 v = mat3(EMISSION_TRANSFORM) * texture(speed, uv).xyz;
	float t = texture(gas, uv).y;
	float seed = float(INDEX) * 3.7 + CUSTOM.x * 13.0;
	vec3 jiggle = (vec3(hash(seed), hash(seed + 1.3), hash(seed + 2.9)) - 0.5) * 2.0;
	VELOCITY += (v - VELOCITY) * min(1.0, DELTA * 3.0) + (vec3(0.0, -0.8, 0.0) + jiggle * 1.5) * DELTA;
	CUSTOM.x += DELTA;
	CUSTOM.y -= DELTA * (0.25 + 1.5 * max(0.0, 0.35 - t));                   // cools, faster in cool air
	float g = max(CUSTOM.y, 0.0);
	COLOR = vec4(vec3(1.0, 0.3 + 0.45 * g, 0.08 * g) * g * g * 3.5, 1.0);
	float s = 0.6 + 0.4 * g;
	TRANSFORM[0].xyz = vec3(CUSTOM.z * s, 0.0, 0.0);
	TRANSFORM[1].xyz = vec3(0.0, CUSTOM.z * s, 0.0);
	TRANSFORM[2].xyz = vec3(0.0, 0.0, CUSTOM.z * s);
	if (CUSTOM.y <= 0.0 || any(lessThan(uv, vec3(0.0))) || any(greaterThan(uv, vec3(1.0)))) {
		ACTIVE = false;
	}
}
