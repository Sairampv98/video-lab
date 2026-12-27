shader_type spatial;
// A pane of smooth glass (cloud batch 58, M2): what stands behind shows through, dimmed a little; the reflection of the room (a
// reflection probe) is added at full strength (premultiplied alpha), stronger at a flat angle (Fresnel). Lamps are mirrored as
// discs of about a flame's size, not as the tiny blinding points that a roughness of 0.03 makes of them.
render_mode blend_premul_alpha, cull_disabled, depth_draw_never;

uniform float rough : hint_range(0.0, 1.0) = 0.03;
uniform float dim : hint_range(0.0, 1.0) = 0.08;        // how much of what stands behind the glass takes away, straight on
uniform float lamp_size = 200.0;                       // how sharp a lamp's mirror image is: 200, a disc about 5 degrees across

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
	float lobe = (lamp_size + 2.0) / (2.0 * PI) * pow(max(dot(reflect(-LIGHT, NORMAL), VIEW), 0.0), lamp_size);
	SPECULAR_LIGHT += fresnel * lobe * LIGHT_COLOR * ATTENUATION / PI;
}
