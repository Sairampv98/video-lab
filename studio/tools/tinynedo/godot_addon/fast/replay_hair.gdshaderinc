// The body of replay_hair.gdshader, also for its anime look versions replay_hair_cel and replay_hair_ink (cloud batch 43).

uniform sampler2D place : filter_nearest, repeat_disable;
uniform vec4 box = vec4(0.0, 0.0, 0.0, 1.0);       // corner and side
uniform int points = 8;
uniform int copies = 1;
uniform int smooth_ = 1;
uniform vec4 shape = vec4(0.0);
uniform float frizz = 0.0;
uniform float uneven = 0.0;
uniform float clump = 1.0;                         // how much of the wetness sticks hairs together
uniform vec2 width = vec2(0.0015, 0.0003);         // half of it, at the root and at the tip

vec4 get(int s, int k) {
	int rows = textureSize(place, 0).y;
	return texelFetch(place, ivec2(s / rows * points + k, s % rows), 0);
}
vec3 at(int s, int k) {
	if (k < 0) return 2.0 * get(s, 0).xyz - get(s, 1).xyz;
	if (k >= points) return 2.0 * get(s, points - 1).xyz - get(s, points - 2).xyz;
	return get(s, k).xyz;
}
vec3 way(float w) {
	float both = floor(w * 65535.0 + 0.5);
	vec2 o = vec2(mod(both, 256.0), floor(both / 256.0)) / 255.0 * 2.0 - 1.0;
	vec3 n = vec3(o, 1.0 - abs(o.x) - abs(o.y));
	float t = max(-n.z, 0.0);
	n.x += n.x >= 0.0 ? -t : t;
	n.y += n.y >= 0.0 ? -t : t;
	return normalize(n);
}

void vertex() {
	int each = (points - 1) * smooth_ + 1;
	int i = VERTEX_ID / 2, k = i % each, hair = i / each, s = hair / copies, c = hair % copies;
#ifdef HAIR_INK
	if (c % max(ink_from, 1) != 0) {                                  // cloud batch 56: a hair that gives no ink is not drawn again
		POSITION = vec4(2.0, 2.0, 2.0, 1.0);
	} else {
#endif
	float full = float(k) / float(each - 1);
	float u = full * (copies > 1 ? 1.0 - uneven * hair_dice(uint(hair), 9u) : 1.0), t = u * float(points - 1);
	int z = min(int(t), points - 2);
	t -= float(z);
	vec3 a = at(s, z - 1), b = at(s, z), d = at(s, z + 1), e = at(s, z + 2);
	vec3 n = way(get(s, 0).w), to = hair_way(a, b, d, e, t);
	float wet = mix(get(s, max(z, 2)).w, get(s, max(z + 1, 2)).w, t);
	vec3 p = hair_line(a, b, d, e, t) * box.w + box.xyz
			+ hair_beside(uint(s), uint(c), uint(copies), u, way(get(s, 1).w), normalize(at(s, 1) - at(s, 0) + vec3(1e-7)), to, hair_wet(shape, wet * clump), frizz * (1.0 - wet * clump));
	vec3 eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
	vec3 side = cross(to, normalize(eye - p));
	side /= max(length(side), 1e-6);
	float least = 0.7 * distance(eye, p) / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
	VERTEX = p + side * max(least, mix(width.x, width.y, copies > 1 ? full * full : full)) * (VERTEX_ID % 2 == 0 ? -1.0 : 1.0);
#ifdef HAIR_INK
	VERTEX = hair_ink_move(VERTEX, side * (VERTEX_ID % 2 == 0 ? -1.0 : 1.0), eye, PROJECTION_MATRIX, VIEWPORT_SIZE, ink_from > 1 ? mix(shape.x, shape.y, u) : 0.0);
#endif
	NORMAL = normalize(n - to * dot(n, to) * 0.7);
	along = (MODELVIEW_MATRIX * vec4(to, 0.0)).xyz;
	own = UV2.x;
	soaked = wet > hair_dice(uint(hair), 10u) ? 1.0 : 0.0;
#ifdef HAIR_INK
	POSITION = PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(VERTEX, 1.0));      // once POSITION is written anywhere, it is written everywhere
	}
#endif
}
