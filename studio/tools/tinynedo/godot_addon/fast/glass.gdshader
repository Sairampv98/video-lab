shader_type spatial;
// A pane of smooth glass (cloud batch 58, M2): what stands behind shows through, dimmed a little; the reflection of the room (a
// reflection probe) is added at full strength (premultiplied alpha), stronger at a flat angle (Fresnel). Lamps are mirrored as
// tongues of flame, not as the tiny blinding points that a roughness of 0.03 makes of them: round at the foot, narrowing upwards,
// so that the campfire's highlight lamps, stacked up the flame, show as a flame (cloud batch 63; before, round discs, a blob).
render_mode blend_premul_alpha, cull_disabled, depth_draw_never;

uniform float rough : hint_range(0.0, 1.0) = 0.03;
uniform float dim : hint_range(0.0, 1.0) = 0.08;        // how much of what stands behind the glass takes away, straight on
uniform float lamp_size = 200.0;                       // how bright a lamp's mirror image is, as a disc of this sharpness: 200
uniform float lamp_width = 0.05;                       // half the width of a lamp's tongue at its foot, in radians (about 3 degrees)
uniform float lamp_height = 0.3;                       // how far above the lamp its tongue ends, in radians (about 17 degrees)

varying float fresnel;

void fragment() {
	fresnel = 0.04 + 0.96 * pow(1.0 - abs(dot(NORMAL, VIEW)), 5.0);
	ALBEDO = vec3(0.0);
	METALLIC = 0.0;
	ROUGHNESS = rough;
	SPECULAR = 0.5;
	ALPHA = mix(dim, 1.0, fresnel);
}

void light() {
	vec3 seen = reflect(-VIEW, NORMAL);                          // where the eye looks in the glass
	float ahead = dot(seen, LIGHT);
	vec3 past = seen - LIGHT * ahead;                            // how far it looks past the lamp, as an angle
	vec3 up = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	up = normalize(up - LIGHT * dot(up, LIGHT) + vec3(0.0, 1e-5, 0.0));
	float above = dot(past, up), aside = length(past - up * above);
	float wide = lamp_width * clamp(1.0 - above / lamp_height, 0.0, 1.0);   // the tongue narrows up to its tip
	float across = aside / max(wide, 1e-4), below = min(above, 0.0) / lamp_width;
	float lobe = wide > 0.0 && ahead > 0.0 ? (lamp_size + 2.0) / (2.0 * PI) * exp(-2.0 * (across * across + below * below)) : 0.0;
	SPECULAR_LIGHT += fresnel * lobe * LIGHT_COLOR * ATTENUATION / PI * SPECULAR_AMOUNT;   // a lamp without a highlight shows none (cloud batch 63)
}
