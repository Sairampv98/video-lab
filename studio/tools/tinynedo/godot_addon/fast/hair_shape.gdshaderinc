// Where the drawn hairs of one computed strand lie beside it. For strands.comp and replay_hair.gdshader, so only what both languages know.
float hair_dice(uint a, uint b) {
	uint x = a * 1664525u + b * 1013904223u + 374761393u;
	x ^= x >> 15u; x *= 2246822519u; x ^= x >> 13u; x *= 3266489917u; x ^= x >> 16u;
	return float(x & 16777215u) / 16777216.0;
}
// from: direction of the strand at its root, to: here, both of length 1; side: across it at the root, fixed to the skin
// shape: how far the hairs are from their strand at the root and at the tip, radius of a curl, its turns
vec3 hair_beside(uint strand, uint copy, uint copies, float u, vec3 side, vec3 from, vec3 to, vec4 shape, float frizz) {
	vec3 a = normalize(side - from * dot(side, from) + vec3(1e-7)), axis = cross(from, to);
	float c = dot(from, to);
	if (c > -0.98) a += cross(axis, a) + cross(axis, cross(axis, a)) / (1.0 + c);      // turned with the strand, by the shortest way
	a = normalize(a - to * dot(a, to) + vec3(1e-7));
	vec3 b = cross(to, a);
	uint one = strand * 64u + copy;
	float turn = 6.2831853 * hair_dice(one, 1u), far = copies > 1u ? sqrt(hair_dice(one, 2u)) * mix(shape.x, shape.y, u) : 0.0;
	vec2 at = vec2(cos(turn), sin(turn)) * far;
	float curl = 6.2831853 * (hair_dice(strand, 3u) + shape.w * u * (0.85 + 0.3 * hair_dice(strand, 4u))) + 0.7 * (hair_dice(one, 5u) - 0.5);
	at += vec2(cos(curl), sin(curl)) * shape.z * smoothstep(0.0, 0.2, u);
	float z = 6.2831853 * hair_dice(one, 6u);
	at += vec2(sin(z + u * (17.0 + 14.0 * hair_dice(one, 7u))), sin(1.7 * z + u * (13.0 + 16.0 * hair_dice(one, 8u)))) * frizz * u;
	return a * at.x + b * at.y;
}
// wet hairs draw together to thin locks, and curls hang out a little
vec4 hair_wet(vec4 shape, float wet) {
	return shape * vec4(1.0 - 0.5 * wet, 1.0 - 0.8 * wet, 1.0 - 0.35 * wet, 1.0);
}
// between p1 and p2, on a smooth line through all four (Catmull-Rom), and its direction
vec3 hair_line(vec3 p0, vec3 p1, vec3 p2, vec3 p3, float t) {
	return 0.5 * (2.0 * p1 + (p2 - p0) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t * t + (3.0 * p1 - p0 - 3.0 * p2 + p3) * t * t * t);
}
vec3 hair_way(vec3 p0, vec3 p1, vec3 p2, vec3 p3, float t) {
	return normalize((p2 - p0) + 2.0 * (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t + 3.0 * (3.0 * p1 - p0 - 3.0 * p2 + p3) * t * t + vec3(1e-7));
}
