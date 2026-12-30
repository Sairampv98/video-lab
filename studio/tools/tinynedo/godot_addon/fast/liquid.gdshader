shader_type spatial;
// Finds the surface in the grid of liquid.comp and shows what is behind it, bent and dimmed by the depth of the water.
render_mode unshaded, cull_front, depth_test_disabled, depth_draw_never, shadows_disabled;

// Compiled variants (cloud batch 60): water.gd compiles this shader once for each set of parts in use, with TN_VARIANT and the
// names of those parts defined (fast/variants.gd), so the GPU carries no code for what is off. Without TN_VARIANT every part is in
// and each is switched by its uniform, as before.
#ifndef TN_VARIANT
#define WL_CAUSTICS                                 // the bright lines on the bottom
#define WL_SHAFTS                                   // shafts of sunlight in the water
#define WL_SHAFTS_MAP                               // the shafts from the light map (cloud batch 55)
#define WL_SHAFTS_TRACED                            // the shafts worked out at each place of the ray, the old way
#define WL_GLITTER                                  // flashes of a low sun and of lamps
#define WL_STAR_SEARCH                              // rays round the flashes, each pixel looking round itself, the old way
#define WL_REFLECT                                  // the real scene in the water (cloud batch 57)
#endif

uniform sampler3D full : filter_linear, repeat_disable;
uniform sampler2D screen : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D depth : hint_depth_texture, filter_nearest;

float clip(float d) {                       // the Compatibility renderer keeps depth in another range
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	return d * 2.0 - 1.0;
#else
	return d;
#endif
}
uniform vec3 size = vec3(1.0);
uniform vec3 cells = vec3(32.0);
uniform int steps = 64;
uniform float edge = 0.45;
uniform vec3 tint : source_color = vec3(0.35, 0.75, 0.8);
uniform float murk = 1.2;
uniform float bend = 0.04;
uniform vec3 to_sun = vec3(0.3, 0.9, 0.2);
uniform vec3 sun = vec3(1.0);
uniform vec3 sky : source_color = vec3(0.6, 0.75, 0.9);
uniform float reflect = 0.0;                    // cloud batch 57: 1, the real scene in the water, from the picture of a mirrored camera
uniform float mirror_ = 0.0;                    // 1: a mirror, the scene nearly wholly, at any angle
uniform sampler2D mirror_pic : filter_linear, repeat_disable;
uniform mat4 mirror_vp;                         // from the world to the mirrored camera's picture
uniform float mirror_reach = 1.5;               // how far away what the water mirrors stands, about: how far a tilted wave moves it

varying vec3 there;
varying vec3 eye;

void vertex() {
	there = VERTEX;
	eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
}

float much(vec3 p) {
	vec3 uv = vec3(p.x / size.x + 0.5, p.y / size.y, p.z / size.z + 0.5);
	return any(lessThan(uv, vec3(0.0))) || any(greaterThan(uv, vec3(1.0))) ? 0.0 : texture(full, uv).x;
}

#include "res://addons/godot_tinynedo/water_light.gdshaderinc"
#include "res://addons/godot_tinynedo/water_glitter.gdshaderinc"

void fragment() {
	vec3 way = normalize(there - eye);
	vec3 low = (vec3(-0.5 * size.x, 0.0, -0.5 * size.z) - eye) / way, high = (vec3(0.5 * size.x, size.y, 0.5 * size.z) - eye) / way;
	vec3 a = min(low, high), b = max(low, high);
	float from = max(max(a.x, a.y), max(a.z, 0.0)), to = min(b.x, min(b.y, b.z));
	vec4 seen = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, clip(texture(depth, SCREEN_UV).x), 1.0);
	mat4 back = inverse(MODEL_MATRIX) * INV_VIEW_MATRIX;
	to = min(to, dot((back * vec4(seen.xyz / seen.w, 1.0)).xyz - eye, way));
	if (to <= from) { discard; }
	if (from <= 0.0 && much(eye) >= edge) {                                                     // the eye is under water
		ALBEDO = wl_below(eye, way, to, (back * vec4(seen.xyz / seen.w, 1.0)).xyz, SCREEN_UV, FRAGCOORD.xy, PROJECTION_MATRIX * VIEW_MATRIX * MODEL_MATRIX);
	} else {
		float one = max((to - from) / float(steps), 0.4 * size.y / cells.y), at = from + 0.001, first = -1.0, deep = 0.0;
		for (int k = 0; k < steps && at < to; ++k, at += one) {
			if (much(eye + way * at) < edge) { continue; }
			if (first < 0.0) {                                     // between here and the step before
				float x = max(from, at - one), y = at;
				for (int t = 0; t < 5; ++t) { float mid = 0.5 * (x + y); if (much(eye + way * mid) < edge) { x = mid; } else { y = mid; } }
				first = y;
			}
			deep += one;
		}
		if (first < 0.0) { discard; }
		vec3 p = eye + way * first; float e = size.y / cells.y;
		vec3 n = -vec3(much(p + vec3(e, 0, 0)) - much(p - vec3(e, 0, 0)), much(p + vec3(0, e, 0)) - much(p - vec3(0, e, 0)), much(p + vec3(0, 0, e)) - much(p - vec3(0, 0, e)));
		n = length(n) > 1e-5 ? normalize(n) : -way;
		if (dot(n, way) > 0.0) { n = normalize(n - 1.02 * dot(n, way) * way); }
		vec3 nv = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(n, 0.0)).xyz);
		vec2 uv = SCREEN_UV - vec2(nv.x, -nv.y) * bend * min(1.0, deep * 4.0);
		vec4 behind = INV_PROJECTION_MATRIX * vec4(uv * 2.0 - 1.0, clip(texture(depth, uv).x), 1.0);
		if (length(behind.xyz / behind.w) < first) { uv = SCREEN_UV; behind = seen; }              // what stands in front of the water is not bent into it
		vec3 bottom = texture(screen, clamp(uv, vec2(0.001), vec2(0.999))).rgb;
		float sunlit = wl_sunlit();
#ifdef WL_CAUSTICS
		if (sunlit * caustics > 0.0) {                                                              // the bright lines where it lies under water
			vec3 under = (back * vec4(behind.xyz / behind.w, 1.0)).xyz;
			bottom *= max(0.0, mix(1.0, wl_caustic(under), 0.8 * sunlit * caustics));
		}
#endif
		vec3 through = bottom * exp(-(1.0 - tint) * deep * murk * 4.0);
		through += tint * (sky * 0.10 + sun * 0.05) * (1.0 - exp(-deep * murk));
#ifdef WL_SHAFTS
		if (sunlit * shafts > 0.0) {                                                                // shafts of sunlight that move with the waves
			through = max(vec3(0.0), through + tint * light * 0.25 * sunlit * shafts * (wl_shafts(eye, way, first, to, FRAGCOORD.xy) - 1.0) * (1.0 - exp(-deep * murk)));
		}
#endif
		// Cloud batch 63: along the sides of the box the top's slope is mostly the box's edge, which tilts the surface outwards.
		// Reflected with it, the light came at a grazing angle, nearly wholly mirrored, and the mirror was looked up below the ground,
		// where it sees nothing: a jagged rim of sky round the pond. Within a few cells of the sides the top reflects as the level;
		// the side of the water itself, seen through the box's wall below the top, keeps its own slope.
		vec2 wall = 0.5 * size.xz - abs(p.xz);
		float inner = smoothstep(size.x / cells.x, 3.0 * size.x / cells.x, min(wall.x, wall.y));
		vec3 nr = n;
		if (inner < 1.0) {
			float top = 1.0 - smoothstep(size.y / cells.y, 2.0 * size.y / cells.y, wl_level(clamp(p.xz, -0.5 * size.xz, 0.5 * size.xz)) - p.y);
			nr = normalize(mix(n, mix(vec3(0.0, 1.0, 0.0), n, inner), top));
		}
		float f = 0.02 + 0.98 * pow(1.0 - max(0.0, dot(nr, -way)), 5.0);
		vec3 r = reflect(way, nr);
		float low = wl_low_sun();                                                                   // a low sun: flashes instead of one highlight
		vec3 above = mix(through, sky, smoothstep(-0.2, 0.4, r.y));
#ifdef WL_REFLECT
		if (reflect > 0.0) {                                                                         // the real scene, moved by the slope of the waves
			vec3 at = (MODEL_MATRIX * vec4(p + (r - reflect(way, vec3(0.0, 1.0, 0.0))) * mirror_reach, 1.0)).xyz;   // a tilted wave looks elsewhere
			vec4 c = mirror_vp * vec4(at, 1.0);
			vec2 muv = c.xy / c.w * 0.5 + 0.5;
			muv.y = 1.0 - muv.y;
			float top = c.w > 0.0 ? smoothstep(0.3, 0.7, nr.y) : 0.0;                                  // a steep side of the water stays as before
			above = mix(above, texture(mirror_pic, clamp(muv, vec2(0.0), vec2(1.0))).rgb, top);
			f = mix(f, 0.9, mirror_ * top);
		}
#endif
		vec3 mirrored = above + sun * pow(max(0.0, dot(r, to_sun)), 250.0) * 6.0 * (1.0 - low);
		ALBEDO = mix(through, mirrored, f);
#ifdef WL_GLITTER
		if (glitter > 0.0 && (low > 0.0 || lamps > 0)) {                                           // the glittering path, the lamps
			vec3 calm = wl_calm_normal(p, n);
			ALBEDO += wl_glints(p, calm, way);
#ifdef WL_STAR_SEARCH
			ALBEDO += wl_stars(eye, p, calm, SCREEN_UV, 1.0 / VIEWPORT_SIZE, back * INV_PROJECTION_MATRIX);
#endif
		}
#endif
	}
}
