shader_type spatial;
// Looks through the grid of gas.comp. The box is drawn from its inside, so the camera may stand in the smoke.
render_mode unshaded, cull_front, depth_test_disabled, depth_draw_never, blend_premul_alpha, shadows_disabled, fog_disabled;

uniform sampler3D gas : filter_linear, repeat_disable;
uniform sampler3D shade : filter_linear, repeat_disable;
uniform sampler2D depth : hint_depth_texture, filter_nearest;

float clip(float d) {                       // the Compatibility renderer keeps depth in another range
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	return d * 2.0 - 1.0;
#else
	return d;
#endif
}
uniform vec3 size = vec3(1.0);
uniform int steps = 40;
uniform float dense = 8.0;
uniform float glow = 6.0;
uniform vec3 smoke_tint : source_color = vec3(0.5);
uniform vec3 sun = vec3(1.0);
uniform vec3 sky = vec3(0.25);
uniform float detail = 0.5;
uniform float clock = 0.0;

varying vec3 there;
varying vec3 eye;

void vertex() {
	there = VERTEX;
	eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
}

float hash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float noise(vec3 x) {
	vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

// what hot soot looks like: dark red, orange, yellow, nearly white
vec3 flame(float t) { t = clamp(t, 0.0, 1.4); return vec3(1.0, 0.42 * t + 0.08, 0.16 * t * t * t) * t * t; }

void fragment() {
	vec3 way = normalize(there - eye);
	vec3 low = (vec3(-0.5 * size.x, 0.0, -0.5 * size.z) - eye) / way, high = (vec3(0.5 * size.x, size.y, 0.5 * size.z) - eye) / way;
	vec3 a = min(low, high), b = max(low, high);
	float from = max(max(a.x, a.y), max(a.z, 0.0)), to = min(b.x, min(b.y, b.z));
	vec4 seen = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, clip(texture(depth, SCREEN_UV).x), 1.0);
	vec3 solid = (inverse(MODEL_MATRIX) * INV_VIEW_MATRIX * vec4(seen.xyz / seen.w, 1.0)).xyz;
	to = min(to, dot(solid - eye, way));                       // it ends at what stands in it
	if (to <= from) { discard; }
	float all = length(size) / float(steps), one = max((to - from) / float(steps), 0.5 * all);
	float at = from + one * fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
	vec3 light = vec3(0.0); float through = 1.0;
	for (int k = 0; k < steps && at < to && through > 0.02; ++k, at += one) {
		vec3 p = eye + way * at, uv = vec3(p.x / size.x + 0.5, p.y / size.y, p.z / size.z + 0.5);
		vec4 s = texture(gas, uv);
		if (s.x + s.y < 0.004) { continue; }
		vec3 wall = min(uv, 1.0 - uv); wall.y = 1.0 - uv.y;      // it fades out before the box ends
		s.xy *= smoothstep(0.0, 0.12, min(wall.x, min(wall.y, wall.z)));
		float finer = 1.0;
		if (detail > 0.0) {                                    // finer than the grid: only what the eye wants, no physics
			vec3 q = p / size.y * 22.0 - vec3(0.0, clock * 2.2, 0.0);
			finer = 1.0 + detail * (noise(q) + 0.5 * noise(q * 2.1) - 0.75) * 1.6;
			s.xy *= max(finer, 0.0);
		}
		float thick = s.x * dense * one, block = 1.0 - exp(-thick);
		vec3 lit = smoke_tint * (sun * texture(shade, uv).x + sky);
		light += through * (lit * block + flame(s.y) * glow * smoothstep(0.22, 0.5, s.y) * one / size.y * 6.0);
		through *= 1.0 - block;
	}
	ALBEDO = light;
	ALPHA = 1.0 - through;
}
