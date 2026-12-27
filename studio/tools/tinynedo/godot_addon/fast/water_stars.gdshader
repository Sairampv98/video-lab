shader_type particles;
// Stars round the brightest flashes on FastWater3D (cloud batch 55), as points: one particle stands for one small patch of the surface
// (glint_size) and is shown, with rays, only when that patch flashes brightly towards the camera. Before, every pixel of the water looked
// at the flashes of 24 patches round it; now each patch is looked at once a frame. The surface comes from water_map.comp's LEVEL.
// The flash is the one of water_glitter.gdshaderinc for the patch's middle.
render_mode disable_velocity;

uniform sampler2D level : filter_linear, repeat_disable;    // water pressed together in each column, metres
uniform vec3 size = vec3(2.0);
uniform vec3 cells = vec3(32.0);
uniform float glint_size = 0.02;
uniform int across = 1;                    // patches along x
uniform ivec2 first = ivec2(0);            // the patch in the corner
uniform vec3 eye = vec3(0.0, 1.0, 2.0);    // the camera, in the water's space
uniform vec3 light_to = vec3(0.0, 1.0, 0.0);
uniform vec3 light = vec3(0.0);
uniform float low = 0.0;                   // wl_low_sun(), worked out on the CPU
uniform float glitter = 1.0;
uniform float stars = 1.0;
uniform mat4 lamp_at;                      // a column each: where a lamp is, w 1 for a lamp (arrays did not reach a particle shader here)
uniform mat4 lamp_light;                   // a column each: its colour times its energy

const float WATER_N = 1.333;
const float GLINT_SPREAD = 0.2;
const float GLINT_SHARP = 0.05;

uint wl_hash(ivec2 c, uint salt) {
	uint h = uint(c.x) * 73856093u ^ uint(c.y) * 19349663u ^ salt * 83492791u;
	h ^= h >> 16u; h *= 0x7feb352du; h ^= h >> 15u; h *= 0x846ca68bu; h ^= h >> 16u;
	return h;
}
float wl_unit(ivec2 c, uint salt) { return float(wl_hash(c, salt) & 0xffffffu) / 16777216.0; }
float wl_reflected(float cosi, float eta) {
	float sint2 = (1.0 - cosi * cosi) / (eta * eta);
	if (sint2 >= 1.0) { return 1.0; }
	float cost = sqrt(1.0 - sint2);
	float rs = (cosi - eta * cost) / (cosi + eta * cost);
	float rp = (eta * cosi - cost) / (eta * cosi + cost);
	return 0.5 * (rs * rs + rp * rp);
}
float wl_flash(ivec2 c, vec3 n, vec3 ray, vec3 to_light) {
	vec3 h = normalize(to_light - ray);
	float hn = dot(h, n);
	if (hn <= 0.05) { return 0.0; }
	vec3 tx = normalize(cross(n, vec3(0.0, 0.0, 1.0)));
	vec3 tz = cross(tx, n);
	vec2 need = vec2(dot(h, tx), dot(h, tz)) / hn;
	float u1 = max(wl_unit(c, 1u), 1e-6), u2 = wl_unit(c, 2u);
	vec2 own = GLINT_SPREAD * sqrt(-2.0 * log(u1)) * vec2(cos(6.2831853 * u2), sin(6.2831853 * u2));
	vec2 off = own - need;
	return exp(-dot(off, off) / (2.0 * GLINT_SHARP * GLINT_SHARP));
}
float lv(vec2 xz) {
	vec2 uv = xz / size.xz + 0.5;
	if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) { return -1.0; }
	return texture(level, uv).x;
}

void make(uint index, mat4 emission, out mat4 xf, out vec4 colour) {
	ivec2 c = ivec2(int(index) % across, int(index) / across) + first;
	vec2 xz = (vec2(c) + vec2(wl_unit(c, 3u), wl_unit(c, 4u)) * 0.6 + 0.2) * glint_size;
	colour = vec4(0.0);
	xf = emission;
	float here = lv(xz), e = 2.0 * size.x / cells.x;
	float l = lv(xz - vec2(e, 0.0)), r = lv(xz + vec2(e, 0.0)), b = lv(xz - vec2(0.0, e)), f = lv(xz + vec2(0.0, e));
	if (min(here, min(min(l, r), min(b, f))) <= 0.0) { return; }
	vec3 n = normalize(vec3(l - r, 2.0 * e, b - f));
	vec3 p = vec3(xz.x, here, xz.y);
	vec3 ray = normalize(p - eye);
	if (dot(n, -ray) <= 0.0) { return; }
	vec3 bright = vec3(0.0);
	if (low > 0.0) { bright += light * low * 12.0 * wl_flash(c, n, ray, normalize(light_to)); }
	for (int k = 0; k < 4; ++k) {
		if (lamp_at[k].w < 0.5 || lamp_at[k].y <= p.y) { continue; }
		bright += lamp_light[k].xyz * glitter * 12.0 * wl_flash(c, n, ray, normalize(lamp_at[k].xyz - p));
	}
	bright *= wl_reflected(max(dot(n, -ray), 0.05), WATER_N) / max(wl_reflected(0.05, WATER_N), 1e-3);
	float lum = dot(bright, vec3(0.3, 0.6, 0.1));
	float s = smoothstep(3.0, 8.0, lum) * stars;
	if (s <= 0.0) { return; }
	xf = emission * mat4(vec4(1.0, 0.0, 0.0, 0.0), vec4(0.0, 1.0, 0.0, 0.0), vec4(0.0, 0.0, 1.0, 0.0), vec4(p, 1.0));
	colour = vec4(bright * s * 0.025, 1.0);                     // solid rays: less than the dotted ones of before, the same light in all
}

void start() { mat4 xf; vec4 colour; make(INDEX, EMISSION_TRANSFORM, xf, colour); TRANSFORM = xf; COLOR = colour; }
void process() { mat4 xf; vec4 colour; make(INDEX, EMISSION_TRANSFORM, xf, colour); TRANSFORM = xf; COLOR = colour; }
