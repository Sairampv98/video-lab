shader_type spatial;
// Looks through the grid of gas.comp. The box is drawn from its inside, so the camera may stand in the smoke.
render_mode unshaded, cull_front, depth_test_disabled, depth_draw_never, blend_premul_alpha, shadows_disabled, fog_disabled;

// Compiled variants (cloud batch 60): fire.gd compiles this shader once for each set of parts in use, with TN_VARIANT and the
// names of those parts defined (fast/variants.gd), so the GPU carries only one of the two marches and only the looks that are on.
// Without TN_VARIANT every part is in and each is switched by its uniform, as before. HAZE is a part of its own, in both.
#ifndef TN_VARIANT
#define GAS_SHARED                                  // the 2x2 blocks share the places of a ray (cloud batch 51)
#define GAS_SINGLE                                  // every pixel marches every place, the old way
#define GAS_CAMPFIRE                                // the campfire's colours and tongues (cloud batch 52)
#define GAS_PLAIN                                   // the plain flame
#define GAS_BODY                                    // glowing soot hides what is behind it (F7)
#define GAS_BLUR                                    // motion blur along the gas's speed (F8)
#endif
#if defined(GAS_CAMPFIRE) && defined(GAS_PLAIN)
#define IS_CAMPFIRE campfire
#elif defined(GAS_CAMPFIRE)
#define IS_CAMPFIRE true
#else
#define IS_CAMPFIRE false
#endif
#ifdef GAS_BODY
#define HAS_BODY body_
#else
#define HAS_BODY false
#endif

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
uniform bool campfire = false;             // white-yellow core, deep red tips, the cool edge eaten into tongues (cloud batch 52)
uniform bool shared_ = true;               // each pixel of a 2x2 block marches a quarter of the steps, the block shares them (cloud batch 51)
uniform bool body_ = false;                // glowing soot also hides what is behind it (cloud batch 53, F7)
uniform bool blur_ = false;                // motion blur: each pixel looks at its own moment while the shutter is open, along the gas's speed (F8)
uniform float shutter = 0.0;               // seconds the shutter is open
uniform sampler3D speed : filter_linear, repeat_disable;     // m/s, with blur_
#ifdef HAZE
uniform float haze = 1.0;                  // the picture behind is bent by the heat along the ray (F4); this shader only with the switch on
uniform sampler2D behind : hint_screen_texture, filter_linear, repeat_disable;
#endif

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
vec3 flame_campfire(float t) { t = clamp(t, 0.0, 1.3); return vec3(1.0, 0.5 * smoothstep(0.15, 1.1, t), 0.22 * smoothstep(0.6, 1.3, t)) * t * t * 1.3; }

// Light and what lets through along the ray from `at`, every `stride` metres for `n` places, each standing for `len` metres.
// `late`: this pixel's moment, in seconds after the middle of the shutter. `heat`: the heat along the ray, and where it is (times the heat).
vec4 march(vec3 eye_, vec3 way, float at, float to, float stride, float len, int n, float late, out vec4 heat) {
	vec3 light = vec3(0.0); float through = 1.0;
	heat = vec4(0.0);
	for (int k = 0; k < n && at < to && through > 0.02; ++k, at += stride) {
		vec3 p = eye_ + way * at, uv = vec3(p.x / size.x + 0.5, p.y / size.y, p.z / size.z + 0.5);
#ifdef GAS_BLUR
		if (blur_) {                                           // where this bit of gas was at this pixel's moment
			p -= texture(speed, uv).xyz * late;
			uv = vec3(p.x / size.x + 0.5, p.y / size.y, p.z / size.z + 0.5);
		}
#endif
		vec4 s = texture(gas, uv);
		if (s.x + s.y < 0.004) { continue; }
		vec3 wall = min(uv, 1.0 - uv); wall.y = 1.0 - uv.y;      // it fades out before the box ends
		s.xy *= smoothstep(0.0, 0.12, min(wall.x, min(wall.y, wall.z)));
		heat += vec4(1.0, p) * s.y * len;
		float now_ = clock + late;
		if (detail > 0.0) {                                    // finer than the grid: only what the eye wants, no physics
			vec3 q = p / size.y * 22.0 - vec3(0.0, now_ * 2.2, 0.0);
			float finer = 1.0 + detail * (noise(q) + 0.5 * noise(q * 2.1) - 0.75) * 1.6;
			s.xy *= max(finer, 0.0);
		}
		vec3 hot_light;
		if (IS_CAMPFIRE) {                                     // long thin tongues: the cool edge is eaten away (the prototype of 2026-12-27)
			vec3 r = p / size.y * vec3(30.0, 11.0, 30.0) - vec3(0.0, now_ * 5.0, 0.0);
			float eat = abs(noise(r) * 2.0 - 1.0) + 0.5 * abs(noise(r * 2.3) * 2.0 - 1.0);
			s.y -= 0.34 * eat * smoothstep(1.0, 0.3, s.y) * smoothstep(0.0, 0.25, uv.y);
			hot_light = flame_campfire(s.y) * smoothstep(0.16, 0.3, s.y);
		} else {
			hot_light = flame(s.y) * smoothstep(0.22, 0.5, s.y);
		}
		vec3 shine = hot_light * glow / size.y * 6.0;            // light given per metre
		float thick = (s.x * dense + (HAS_BODY ? dot(shine, vec3(0.3, 0.59, 0.11)) * 2.5 : 0.0)) * len, block = 1.0 - exp(-thick);
		vec3 lit = smoke_tint * (sun * texture(shade, uv).x + sky);
		light += through * (lit * block + shine * len);
		through *= 1.0 - block;
	}
	return vec4(light, through);
}

void fragment() {
	vec3 way = normalize(there - eye);
	vec3 low = (vec3(-0.5 * size.x, 0.0, -0.5 * size.z) - eye) / way, high = (vec3(0.5 * size.x, size.y, 0.5 * size.z) - eye) / way;
	vec3 a = min(low, high), b = max(low, high);
	float from = max(max(a.x, a.y), max(a.z, 0.0)), to = min(b.x, min(b.y, b.z));
	vec4 seen = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, clip(texture(depth, SCREEN_UV).x), 1.0);
	vec3 solid = (inverse(MODEL_MATRIX) * INV_VIEW_MATRIX * vec4(seen.xyz / seen.w, 1.0)).xyz;
	to = min(to, dot(solid - eye, way));                       // it ends at what stands in it
	float all = length(size) / float(steps), one = max((to - from) / float(steps), 0.5 * all);
	vec4 got, heat;
	float late = 0.0;
#if defined(GAS_SHARED) && defined(GAS_SINGLE)
	if (shared_) {
#endif
#ifdef GAS_SHARED
		// Each pixel of a 2x2 block takes every fourth place, shifted by one place each, each standing for four, and the block
		// shares what the four found: the same 40 places, a quarter of the work. The four have to run even where a ray misses, for the sharing (the
		// differences between neighbours), so nothing is left out early here. Where the block straddles an edge of what stands
		// in the gas, the pixel marches all places itself.
		ivec2 px = ivec2(FRAGCOORD.xy);
		int quarter = (px.x & 1) + 2 * (px.y & 1);
		float jitter = fract(52.9829189 * fract(dot(vec2(px / 2) + 0.5, vec2(0.06711056, 0.00583715))));   // the block's own place in the pattern: on every other pixel the pattern ran in long stripes (cloud batch 63)
		float end = max(to, from);
		late = shutter * ((float(quarter) + 0.5) / 4.0 - 0.5);  // the four see four moments: the block shares a blur of four
		vec4 own = march(eye, way, from + one * (jitter + float(quarter)), end, 4.0 * one, 4.0 * one, (steps + 3) / 4, late, heat);
		float sx = (px.x & 1) == 0 ? 0.5 : -0.5, sy = (px.y & 1) == 0 ? 0.5 : -0.5;
		vec4 pair = own + sx * dFdxFine(own);
		got = pair + sy * dFdyFine(pair);
		pair = heat + sx * dFdxFine(heat);
		heat = pair + sy * dFdyFine(pair);
		float rim = max(max(abs(dFdxFine(end)), abs(dFdyFine(end))), max(abs(dFdxFine(from)), abs(dFdyFine(from))));   // also where the box itself begins
		if (to <= from) { discard; }
		if (rim > 2.0 * one) { got = march(eye, way, from + one * jitter, to, one, one, steps, late, heat); }
#endif
#if defined(GAS_SHARED) && defined(GAS_SINGLE)
	} else {
#endif
#ifdef GAS_SINGLE
		if (to <= from) { discard; }
		float jitter = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
		late = shutter * (fract(jitter * 7.31 + 0.37) - 0.5);
		got = march(eye, way, from + one * jitter, to, one, one, steps, late, heat);
#endif
#if defined(GAS_SHARED) && defined(GAS_SINGLE)
	}
#endif
	ALBEDO = got.rgb;
	ALPHA = 1.0 - got.a;
#ifdef HAZE
	if (heat.x > 0.002) {                                      // light bends in hot air: the picture behind, shifted by a wobble that rises with the heat
		vec3 w = heat.yzw / heat.x / size.y * 9.0 - vec3(0.0, clock * 3.0, 0.0);
		vec2 off = (vec2(noise(w), noise(w + vec3(17.3, 5.1, 9.7))) - 0.5) * min(heat.x, 1.0) * 0.05 * haze;
		vec2 at = SCREEN_UV + off;
		vec4 d = INV_PROJECTION_MATRIX * vec4(at * 2.0 - 1.0, clip(texture(depth, at).x), 1.0);
		vec3 there_ = (inverse(MODEL_MATRIX) * INV_VIEW_MATRIX * vec4(d.xyz / d.w, 1.0)).xyz;
		if (dot(there_ - eye, way) > from) {                    // not from something that stands in front of the gas
			ALBEDO = got.rgb + got.a * texture(behind, at).rgb;
			ALPHA = 1.0;
		}
	}
#endif
}
