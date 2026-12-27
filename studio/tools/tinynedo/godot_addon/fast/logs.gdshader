shader_type spatial;
// Logs in a fire (cloud batch 54): bark that chars towards the flame, and cracks that glow with the fire's heat. FastFire3D.logs_look()
// gives the material and sets heat, fire_at, reach and clock at every step; the logs only need it as their material.

uniform vec3 wood : source_color = vec3(0.12, 0.08, 0.05);
uniform vec3 charred : source_color = vec3(0.03, 0.026, 0.024);
uniform float heat = 0.0;                  // 0: cold, 1: the hottest flame; it follows the fire slowly, as embers keep their heat
uniform vec3 fire_at = vec3(0.0);          // the foot of the flame, in the world
uniform float reach = 0.5;                 // metres from there that still char and glow
uniform float clock = 0.0;
uniform float cracks = 16.0;               // how fine the cracks are: about this many a metre

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float hash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float noise(vec3 x) {
	vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void fragment() {
	float near = 1.0 - smoothstep(0.2 * reach, reach, distance(world, fire_at));
	vec3 q = world * cracks;
	float a = noise(q), b = noise(q * 2.3 + 7.1);
	float line = 1.0 - abs(a * 2.0 - 1.0), fine = 1.0 - abs(b * 2.0 - 1.0);     // 1 along the cracks
	float t = heat * near;
	float wide = mix(0.975, 0.86, t);                                             // hotter: wider cracks
	float crack = max(smoothstep(wide, 1.0, line), 0.7 * smoothstep(wide + 0.005, 1.0, fine)) * smoothstep(0.0, 0.3, near);
	float breath = t * (0.8 + 0.2 * sin(clock * 1.3 + a * 11.0) * sin(clock * 0.7 + b * 7.0));   // embers breathe, each on its own
	vec3 ember = vec3(1.0, 0.18 + 0.3 * breath, 0.04 * breath * breath) * breath * breath;       // dark red to orange
	ALBEDO = mix(wood, charred, near) * (1.0 - 0.8 * crack);
	ROUGHNESS = mix(0.8, 0.95, near);
	EMISSION = ember * (crack * 9.0 + 0.25 * near * smoothstep(0.4, 0.9, a));   // the cracks, and a faint glow in the char around them
}
