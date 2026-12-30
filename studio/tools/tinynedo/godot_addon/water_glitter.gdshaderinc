// Light on water for FastWater3D (cloud batch 46, R16), included by fast/liquid.gdshader after water_light.gdshaderinc.
// The glittering path of a low sun and the long, broken reflections of lamps, made of many small flashes: each
// small patch of the surface (glint_size) has a slope of its own, the small waves the grid is too coarse to compute,
// fixed to its place. A patch flashes when its slope sends the light into the eye, so the flashes gather into a path
// towards the light, longer the lower the light. Nothing here depends on time: still water does not flicker, and the
// flashes move only when the computed surface under them moves.
// No code was taken for this part. The idea of one random facet per patch is the usual one for glints.

uniform float glitter = 1.0;                       // 0: one smooth highlight of the sun, as before, and no lamps
uniform float glint_size = 0.02;                   // metres
uniform float stars = 1.0;                         // 0: no rays round the brightest flashes
uniform int lamps = 0;                             // how many of the four below are lamps
uniform vec4 lamp_at[4];                           // lamps in the water's own space; w 1 for a lamp, 0 for none
uniform vec3 lamp_light[4];                        // their colours times their energies

const float GLINT_SPREAD = 0.2;                    // how steep the small waves are: the spread of their slopes
const float GLINT_SHARP = 0.05;                    // how much a slope may differ and still flash

uint wl_hash(ivec2 c, uint salt) {
	uint h = uint(c.x) * 73856093u ^ uint(c.y) * 19349663u ^ salt * 83492791u;
	h ^= h >> 16u; h *= 0x7feb352du; h ^= h >> 15u; h *= 0x846ca68bu; h ^= h >> 16u;
	return h;
}

float wl_unit(ivec2 c, uint salt) {
	return float(wl_hash(c, salt) & 0xffffffu) / 16777216.0;
}

// The low sun counts fully below about 15 degrees and not at all above about 27; a high sun keeps the old highlight.
float wl_low_sun() {
	return glitter * wl_sunlit() * (1.0 - smoothstep(0.25, 0.45, normalize(light_to).y));
}

// The surface's own slope for the flashes: from each column's water pressed together, over two cells, which is
// calmer than the drawn level's slope, so that small unrest of the drops does not switch flashes on and off.
vec3 wl_calm_normal(vec3 p, vec3 drawn) {
	float e = 2.0 * size.x / cells.x;
	float l = wl_level(p.xz - vec2(e, 0.0)), r = wl_level(p.xz + vec2(e, 0.0));
	float b = wl_level(p.xz - vec2(0.0, e)), f = wl_level(p.xz + vec2(0.0, e));
	float here = wl_level(p.xz);
	if (min(min(l, r), min(b, f)) <= 0.0 || abs(p.y - here) > 3.0 * size.y / cells.y) { return drawn; }  // a splash
	return normalize(vec3(l - r, 2.0 * e, b - f));
}

// How brightly the patch with index c flashes for light coming from `to_light`, seen along `ray`, on a surface whose
// slope is n. Its own slope is drawn once from a normal spread of slopes; the flash fades as the needed slope moves away.
float wl_flash(ivec2 c, vec3 n, vec3 ray, vec3 to_light) {
	vec3 h = normalize(to_light - ray);           // the patch's normal that would send the light into the eye
	float hn = dot(h, n);
	if (hn <= 0.05) { return 0.0; }
	vec3 tx = normalize(cross(n, vec3(0.0, 0.0, 1.0)));
	vec3 tz = cross(tx, n);
	vec2 need = vec2(dot(h, tx), dot(h, tz)) / hn;
	float u1 = max(wl_unit(c, 1u), 1e-6), u2 = wl_unit(c, 2u);   // Box and Muller: two slopes from two numbers
	vec2 own = GLINT_SPREAD * sqrt(-2.0 * log(u1)) * vec2(cos(6.2831853 * u2), sin(6.2831853 * u2));
	vec2 off = own - need;
	return exp(-dot(off, off) / (2.0 * GLINT_SHARP * GLINT_SHARP));
}

// How often the small waves have the slope that sends light from `to_light` into the eye at all (cloud batch 63): the drawn flashes
// are dimmed by it, so that a flash far from the middle of the path is dim as well as rare. Before, every flash was as bright as the
// brightest, and the path an even confetti. The stars still look at the flashes' own brightness.
float wl_path(vec3 n, vec3 ray, vec3 to_light) {
	vec3 h = normalize(to_light - ray);
	float hn = max(dot(h, n), 0.05);
	float need = length(h - n * dot(h, n)) / hn;            // the needed slope's size; its direction does not matter here
	return exp(-need * need / (2.0 * GLINT_SPREAD * GLINT_SPREAD));
}

// A lamp's flashes keep the lamp's colour (cloud batch 63): a warm lamp is so strong that most of its flashes went past white on
// every channel, an even white confetti over the whole pond. Squeezed softly by the brightest channel, a strong flash ends below
// GLINT_PEAK in that lamp's colour, and a weak one stays weak.
const float GLINT_PEAK = 1.0;
vec3 wl_keep_hue(vec3 c) {
	float m = max(c.r, max(c.g, c.b));
	return c / (1.0 + m / GLINT_PEAK);
}

// The flashes at the surface point p, for the low sun and the lamps, as they reach the eye: the sun's, and the lamps' still unsqueezed.
// `drawn`: dimmed away from the middle of the path (wl_path), as they are drawn; otherwise as bright as they are, for the stars.
vec3 wl_glints_raw(vec3 p, vec3 n, vec3 ray, bool drawn, out vec3 lamp) {
	lamp = vec3(0.0);
	vec2 g = p.xz / glint_size;
	ivec2 c = ivec2(floor(g));
	vec2 centre = vec2(wl_unit(c, 3u), wl_unit(c, 4u)) * 0.6 + 0.2;
	float spot = smoothstep(0.4, 0.15, length(fract(g) - centre));   // a small round flash, not the whole patch
	if (spot <= 0.0) { return vec3(0.0); }
	float cos_in = max(dot(n, -ray), 0.0);
	float shine = wl_reflected(max(cos_in, 0.05), WATER_N);
	vec3 out_ = vec3(0.0);
	float low = wl_low_sun();
	if (low > 0.0) {
		vec3 to = normalize(light_to);
		out_ += light * low * 12.0 * wl_flash(c, n, ray, to) * (drawn ? wl_path(n, ray, to) : 1.0);
	}
	for (int k = 0; k < 4; ++k) {
		if (lamp_at[k].w < 0.5 || lamp_at[k].y <= p.y) { continue; }
		vec3 to = normalize(lamp_at[k].xyz - p);
		lamp += lamp_light[k] * glitter * 12.0 * wl_flash(c, n, ray, to) * (drawn ? wl_path(n, ray, to) : 1.0);
	}
	float to_eye = shine * spot / max(wl_reflected(0.05, WATER_N), 1e-3);
	lamp *= to_eye;
	return out_ * to_eye;
}

// The flashes as drawn: the lamps' in their own colour.
vec3 wl_glints(vec3 p, vec3 n, vec3 ray) {
	vec3 lamp;
	vec3 sun_ = wl_glints_raw(p, n, ray, true, lamp);
	return sun_ + wl_keep_hue(lamp);
}

// Rays of a star round the brightest flashes near this pixel: the flashes of the patches seen a few pixels to the
// side, above and below, on the same level of water, as a lens would spread them.
vec3 wl_stars(vec3 start, vec3 p, vec3 n, vec2 screen_uv, vec2 pixel_size, mat4 screen_to_local) {
	if (stars <= 0.0) { return vec3(0.0); }
	vec3 out_ = vec3(0.0);
	const float REACH[6] = float[6](2.0, 4.0, 6.0, 9.0, 12.0, 16.0);
	const vec2 WAY[4] = vec2[4](vec2(1.0, 0.0), vec2(-1.0, 0.0), vec2(0.0, 1.0), vec2(0.0, -1.0));
	for (int d = 0; d < 4; ++d) {
		for (int k = 0; k < 6; ++k) {
			vec2 uv = screen_uv + WAY[d] * REACH[k] * pixel_size;
			vec4 far = screen_to_local * vec4(uv * 2.0 - 1.0, 0.5, 1.0);
			vec3 ray = normalize(far.xyz / far.w - start);
			if (abs(ray.y) < 1e-4) { continue; }
			float t = (p.y - start.y) / ray.y;
			if (t <= 0.0) { continue; }
			vec3 q = start + ray * t;
			vec2 g = q.xz / glint_size;
			ivec2 c = ivec2(floor(g));
			vec3 lamp;                    // how bright the flash really is, before the lamps' are squeezed into their colour
			vec3 bright = wl_glints_raw(vec3((vec2(c) + vec2(wl_unit(c, 3u), wl_unit(c, 4u)) * 0.6 + 0.2) * glint_size, p.y).xzy, n, ray, false, lamp);
			bright += lamp;
			float lum = dot(bright, vec3(0.3, 0.6, 0.1));
			float fade = 1.0 - REACH[k] / 18.0;
			out_ += bright * smoothstep(3.0, 8.0, lum) * 0.06 * fade * fade;
		}
	}
	return out_ * stars;
}
