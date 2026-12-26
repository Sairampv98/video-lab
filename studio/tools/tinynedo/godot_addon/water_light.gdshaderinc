// Light under water for FastWater3D (cloud batch 45, R15), included by fast/liquid.gdshader after `much()`.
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

vec2 wl_land(vec2 at, float h, vec3 n, vec3 sun_way, float floor_y) {    // where a ray of sun entering at (at, h) meets the level floor_y
	vec3 t = refract(-sun_way, n, 1.0 / WATER_N);
	return at + t.xz / max(-t.y, 0.05) * (h - floor_y);
}

// Sunlight that reaches p under the surface, compared with flat water: more than 1 where the waves gather it into
// bright lines, less between them, 1 under calm water, above the water and outside it.
float wl_caustic(vec3 p) {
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
	float h00 = wl_level(s), h10 = wl_level(s + ex), h01 = wl_level(s + ez);
	float h20 = wl_level(s + 2.0 * ex), h11 = wl_level(s + ex + ez), h02 = wl_level(s + 2.0 * ez);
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
		sum += w * wl_caustic(q);
		weight += w;
	}
	return weight > 0.0 ? clamp(1.0 + (sum / weight - 1.0) * 3.2, 0.1, 6.0) : 1.0;
}
