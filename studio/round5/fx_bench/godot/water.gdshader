shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Water plane for the Round 5 FX bench: 4 analytic sine waves -> world-space normal, low roughness so
// Forward+ SSR reflects the scene, specular glints from the sun. Opaque (SSR needs an opaque surface).
uniform vec3 deep_color : source_color = vec3(0.015, 0.05, 0.075);
uniform float wave_scale = 0.55;
uniform float wave_speed = 1.0;
uniform float normal_strength = 0.55;

varying vec3 wpos;
varying float wt;

float waves(vec2 p, float t) {
	float h = 0.0;
	h += sin(p.x * 0.9 + t * 1.6) * 0.5;
	h += sin(p.y * 1.3 - t * 1.1) * 0.4;
	h += sin((p.x + p.y) * 2.1 + t * 2.3) * 0.22;
	h += sin((p.x * 1.7 - p.y * 0.6) + t * 3.1) * 0.15;
	return h;
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wt = TIME;
}

void fragment() {
	vec2 p = wpos.xz * wave_scale;
	float t = wt * wave_speed;
	float e = 0.08;
	float h0 = waves(p, t);
	float hx = waves(p + vec2(e, 0.0), t);
	float hz = waves(p + vec2(0.0, e), t);
	vec3 n = normalize(vec3(-(hx - h0) / e * normal_strength, 1.0, -(hz - h0) / e * normal_strength));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = deep_color;
	ROUGHNESS = 0.035;
	METALLIC = 0.0;
	SPECULAR = 0.85;
}
