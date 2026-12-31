// Light under water for FastWater3D (cloud batch 45, R15), included by fast/liquid.gdshader after `much()`.
// The parts that a compiled variant may leave out (WL_CAUSTICS, WL_SHAFTS, WL_SHAFTS_MAP, WL_SHAFTS_TRACED) are named there.
// Everything here comes from the computed water itself: the surface is the same level of `full` that liquid.gdshader
// draws, so the bright lines on the bottom move when a wave passes, and are gone without a sun.
//
// Taken from minamo (https://github.com/kanaworksai-hue/minamo, MIT, (c) 2026 東京AI映像合同会社), ported by hand
// from WGSL and TSL to Godot's shading language:
// - the exact Fresnel formula of src/ocean/caustics.js and waterMaterial.js (wl_reflected);
// - the caustics as the ratio of areas before and after refraction (Evan Wallace's method, which minamo rasterises
//   in src/ocean/caustics.js). Here it is worked out for one point at a time from three neighbouring places of
//   the surface, so no extra pass and no extra texture are needed, and replayed water gets it too;
// - the shift of the pattern by the mean refracted sun direction (Caustics.update);
// - the light shafts as the caustic light marched along the view ray inside the water, with the contrast
//   expanded again after the averaging (SHAFTS in src/post/post.js);
// - Snell's window seen from below: the sky refracted into the water and brightened by n squared, and the water's
//   own colour reflected where the light cannot leave (waterMaterial.js, "camera below water").

uniform vec3 light_to = vec3(0.0, 1.0, 0.0);   // towards the sun, in the water's own space
uniform vec3 light = vec3(0.0);                 // the sun's colour times its energy; black: no sun, so no caustics and no shafts
uniform float caustics = 1.0;                   // 0: the bottom as before
uniform float shafts = 1.0;                     // 0: no shafts
uniform int shaft_steps = 8;
uniform bool shafts_map = false;                // cloud batch 55: look the caustic light up in a map made once a frame
uniform sampler3D light_map : filter_linear, repeat_disable;   // water_map.comp CAUSTIC, with shafts_map
uniform sampler2D level_map : filter_linear, repeat_disable;   // water_map.comp LEVEL: each column pressed together, with level_map_on
uniform bool level_map_on = false;
uniform sampler2D soft_map : filter_linear, repeat_disable;    // water_map.comp SOFT: wl_level_soft, once a frame (cloud batch 83)
uniform bool soft_map_on = false;

const float WATER_N = 1.333;

// Unpolarised dielectric Fresnel reflectance; eta = n of the side the light goes into / n of the side it comes from.
// 1 where the light cannot leave (total internal reflection).
float wl_reflected(float cosi, float eta) {
	float sint2 = (1.0 - cosi * cosi) / (eta * eta);
	if (sint2 >= 1.0) { return 1.0; }
	float cost = sqrt(1.0 - sint2);
	float rs = (cosi - eta * cost) / (cosi + eta * cost);
	float rp = (eta * cosi - cost) / (eta * cosi + cost);
	return 0.5 * (rs * rs + rp * rp);
}

// How strongly the sun's light acts under water: 0 without a sun or with the sun at the horizon.
float wl_sunlit() {
	return step(1e-4, light.r + light.g + light.b) * smoothstep(0.02, 0.2, normalize(light_to).y);
}

// The height of the water's surface over the column at xz, in the water's own space. The body of water that stands
// on the bottom counts, not drops flying above it. -1 where the column is dry at the bottom or outside the box.
float wl_top(vec2 xz) {
	float half_cell = 0.5 * size.y / cells.y;
	if (much(vec3(xz.x, half_cell, xz.y)) < edge) { return -1.0; }
	float lo = half_cell, hi = size.y - half_cell;
	if (much(vec3(xz.x, hi, xz.y)) >= edge) { return size.y; }
	for (int k = 0; k < 7; ++k) {
		float mid = 0.5 * (lo + hi);
		if (much(vec3(xz.x, mid, xz.y)) >= edge) { lo = mid; } else { hi = mid; }
	}
	return 0.5 * (lo + hi);
}

// The same surface as the water in the column at xz would make if it were all pressed together: each cell counts as
// much as it is full. Unlike wl_top it has no kinks where the surface passes from one layer of cells to the next,
// which would draw the outlines of those layers as false bright lines. -1 outside the box.
float wl_level(vec2 xz) {
	vec2 uv = xz / size.xz + 0.5;
	if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) { return -1.0; }
	float hy = size.y / cells.y, sum = 0.0;
	for (int j = 0; j < int(cells.y); ++j) {
		sum += min(1.0, texture(full, vec3(uv.x, (float(j) + 0.5) / cells.y, uv.y)).x);
	}
	return sum * hy;
}

// The level of wl_level, evened out over a cell: the mean of four places half a cell apart (cloud batch 63). Read straight, the
// grid's surface is bent only at the edges of its cells, and the bright lines it makes ran along the rows and columns of the
// grid: long stripes in the water, longest under a low sun. From the map of levels when there is one, which is one look
// instead of one for each layer of cells.
float wl_level_soft(vec2 xz) {
	vec2 q = 0.5 * size.xz / cells.xz;
	vec4 h;
	if (level_map_on) {
		vec2 uv = xz / size.xz + 0.5, d = q / size.xz;
		if (any(lessThan(uv - d, vec2(0.0))) || any(greaterThan(uv + d, vec2(1.0)))) { return -1.0; }
		if (soft_map_on) {                       // the same mean, made once a frame on the grid of edges and middles (2n + 1 places a side)
			return texture(soft_map, (uv * 2.0 * cells.xz + 0.5) / (2.0 * cells.xz + 1.0)).x;
		}
		h = vec4(texture(level_map, uv + d).x, texture(level_map, uv + vec2(-d.x, d.y)).x, texture(level_map, uv + vec2(d.x, -d.y)).x, texture(level_map, uv - d).x);
	} else {
		h = vec4(wl_level(xz + q), wl_level(xz + vec2(-q.x, q.y)), wl_level(xz + vec2(q.x, -q.y)), wl_level(xz - q));
	}
	return min(min(h.x, h.y), min(h.z, h.w)) < 0.0 ? -1.0 : 0.25 * (h.x + h.y + h.z + h.w);
}

float wl_lv(vec2 xz, bool soft) {
	return soft ? wl_level_soft(xz) : wl_level(xz);
}

vec2 wl_land(vec2 at, float h, vec3 n, vec3 sun_way, float floor_y) {    // where a ray of sun entering at (at, h) meets the level floor_y
	vec3 t = refract(-sun_way, n, 1.0 / WATER_N);
	return at + t.xz / max(-t.y, 0.05) * (h - floor_y);
}

// Sunlight that reaches p under the surface, compared with flat water: more than 1 where the waves gather it into
// bright lines, less between them, 1 under calm water, above the water and outside it.
float wl_caustic_from(vec3 p, bool soft) {
	float d = wl_top(p.xz) - p.y;
	if (d <= 0.0) { return 1.0; }
	vec3 sun_way = normalize(light_to);
	vec3 t0 = refract(-sun_way, vec3(0.0, 1.0, 0.0), 1.0 / WATER_N);
	vec2 s = p.xz - t0.xz / max(-t0.y, 0.05) * d;            // where that light went in, were the water flat
	float e = 1.5 * size.x / cells.x;                         // more than a cell: the waves, not the grain of single drops
	vec2 ex = vec2(e, 0.0), ez = vec2(0.0, e);
	vec2 wall = 0.5 * size.xz - abs(s);                      // the drops thin out along the sides of the box: no lines from that
	float near_wall = smoothstep(2.0 * e, 3.5 * e, min(wall.x, wall.y));
	s -= 0.5 * (ex + ez);                                    // the three places below lie around s, not to one side of it
	float h00 = wl_lv(s, soft), h10 = wl_lv(s + ex, soft), h01 = wl_lv(s + ez, soft);
	float h20 = wl_lv(s + 2.0 * ex, soft), h11 = wl_lv(s + ex + ez, soft), h02 = wl_lv(s + 2.0 * ez, soft);
	if (min(min(min(h00, h10), min(h01, h20)), min(h11, h02)) <= 0.0) { return 1.0; }
	vec3 n00 = normalize(vec3(h00 - h10, e, h00 - h01));
	vec3 n10 = normalize(vec3(h10 - h20, e, h10 - h11));
	vec3 n01 = normalize(vec3(h01 - h11, e, h01 - h02));
	vec2 f00 = wl_land(s, h00, n00, sun_way, p.y);
	vec2 a = (wl_land(s + ex, h10, n10, sun_way, p.y) - f00) / e;
	vec2 b = (wl_land(s + ez, h01, n01, sun_way, p.y) - f00) / e;
	float area = abs(a.x * b.y - a.y * b.x);                 // the patch's size on the bottom over its size at the surface
	float through = (1.0 - wl_reflected(max(dot(sun_way, n00), 0.0), WATER_N)) / (1.0 - wl_reflected(sun_way.y, WATER_N));
	return mix(1.0, clamp(through / max(area, 0.06), 0.0, 8.0), near_wall);
}

// The bottom's bright lines from the level evened out over a cell (cloud batch 63); the shafts keep the plain level, as the light map has it.
float wl_caustic(vec3 p) {
	return wl_caustic_from(p, true);
}

// Shafts of light in the water between `from` and `to` along the view ray `ray` from `start`: the caustic light at
// points along the ray, the nearer ones counting more, with the contrast expanded again after the averaging.
// 1 under calm water; more where the ray passes through the bright sheets below the waves, less between them.
float wl_shafts(vec3 start, vec3 ray, float from, float to, vec2 pixel) {
	int n = max(shaft_steps, 1);
	float jitter = fract(52.9829189 * fract(dot(pixel, vec2(0.06711056, 0.00583715))));   // the same for a pixel in every frame
	float sum = 0.0, weight = 0.0;
	for (int k = 0; k < n; ++k) {
		float t = from + (to - from) * (float(k) + jitter) / float(n);
		vec3 q = start + ray * t;
		if (much(q) < edge) { continue; }
		float w = exp(-2.0 * murk * (t - from));
		float c;
#if defined(WL_SHAFTS_MAP) && defined(WL_SHAFTS_TRACED)
		if (shafts_map) { c = texture(light_map, vec3(q.x / size.x + 0.5, q.y / size.y, q.z / size.z + 0.5)).x; }
		else { c = wl_caustic_from(q, false); }
#elif defined(WL_SHAFTS_MAP)
		c = texture(light_map, vec3(q.x / size.x + 0.5, q.y / size.y, q.z / size.z + 0.5)).x;    // a variant: only the map
#else
		c = wl_caustic_from(q, false);
#endif
		sum += w * c;
		weight += w;
	}
	return weight > 0.0 ? clamp(1.0 + (sum / weight - 1.0) * 3.2, 0.1, 6.0) : 1.0;
}

// What the eye sees from under the water along `ray`, up to `to` (a wall of the box or what stands there; `behind` is
// that point). Where the ray reaches the surface from below: inside Snell's window the world above, bent and
// brightened by n squared, with the sun in it; outside it the light cannot leave, and the surface mirrors the water's
// own colour. Where it does not: the bottom or a body under water, with its bright lines. Then the water between.
vec3 wl_below(vec3 start, vec3 ray, float to, vec3 behind, vec2 screen_uv, vec2 pixel, mat4 to_clip) {
	float one = max(to / float(steps), 0.4 * size.y / cells.y), at = 0.0, out_at = -1.0;
	for (int k = 0; k < steps && at < to; ++k, at += one) {
		if (much(start + ray * at) >= edge) { continue; }
		float x = max(0.0, at - one), y = at;                  // in the water at x, out of it at y
		for (int t = 0; t < 5; ++t) { float mid = 0.5 * (x + y); if (much(start + ray * mid) >= edge) { x = mid; } else { y = mid; } }
		out_at = y;
		break;
	}
	float sunlit = wl_sunlit();
	vec3 own = tint * (sky * 0.10 + sun * 0.05);              // the water's own colour, as liquid.gdshader gives it
	float deep = out_at < 0.0 ? to : out_at;
	vec3 seen;
	if (out_at < 0.0) {
		seen = texture(screen, clamp(screen_uv, vec2(0.001), vec2(0.999))).rgb;
#ifdef WL_CAUSTICS
		if (sunlit * caustics > 0.0) { seen *= max(0.0, mix(1.0, wl_caustic(behind), 0.8 * sunlit * caustics)); }
#endif
	} else {
		vec3 p = start + ray * out_at; float e = size.y / cells.y;
		vec3 n = -vec3(much(p + vec3(e, 0, 0)) - much(p - vec3(e, 0, 0)), much(p + vec3(0, e, 0)) - much(p - vec3(0, e, 0)), much(p + vec3(0, 0, e)) - much(p - vec3(0, 0, e)));
		n = length(n) > 1e-5 ? normalize(n) : vec3(0.0, 1.0, 0.0);   // out of the water
		if (dot(n, ray) < 0.02) { n = normalize(n - (dot(n, ray) - 0.02) * ray); }
		float fr = wl_reflected(dot(n, ray), 1.0 / WATER_N);
		seen = own;
		if (fr < 1.0) {
			vec3 t = refract(ray, -n, WATER_N);
			vec4 c = to_clip * vec4(p + t * 50.0, 1.0);
			vec2 uv = c.xy / c.w * 0.5 + 0.5;
			vec3 above = c.w > 0.0 ? texture(screen, clamp(uv, vec2(0.001), vec2(0.999))).rgb : sky;   // past the picture's edge: its edge
			above += light * sunlit * pow(max(0.0, dot(t, normalize(light_to))), 400.0) * 4.0;
			seen = above * WATER_N * WATER_N * (1.0 - fr) + own * fr;
		}
	}
	vec3 through = seen * exp(-(1.0 - tint) * deep * murk * 4.0) + own * (1.0 - exp(-deep * murk));
#ifdef WL_SHAFTS
	if (sunlit * shafts > 0.0) {
		through = max(vec3(0.0), through + tint * light * 0.25 * sunlit * shafts * (wl_shafts(start, ray, 0.0, deep, pixel) - 1.0) * (1.0 - exp(-deep * murk)));
	}
#endif
	return through;
}
