// Hair in the anime look (cloud batch 43): two or three flat tones and no shine, the hair's own colour kept. Replaces
// hair_look.gdshaderinc in hair_cel.gdshader and replay_hair_cel.gdshader; the strands move as they do without the look.
// FastHair3D.cel() puts it on and takes its tones from the look's settings.
uniform int tones : hint_range(2, 3) = 3;
uniform float shadow : hint_range(0.0, 1.0) = 0.62;        // the darkest tone, as a share of the lit one
uniform float wet_darker : hint_range(0.0, 1.0) = 0.5;
varying vec3 along;
varying float soaked;
varying float own;

void fragment() {
	// Godot turns the normal round on the far face of a ribbon; a hair's normal is its head's, whichever face is seen
	NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
	ALBEDO = COLOR.rgb * mix(1.0, 1.0 - wet_darker, soaked);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}

void light() {
	// how much light this side of the head gets, as hair_look does it, then cut into flat steps
	float lit = clamp((dot(NORMAL, LIGHT) + 0.4) / 1.4, 0.0, 1.0) * ATTENUATION;
	float step_ = tones >= 3 ? (lit > 0.6 ? 1.0 : lit > 0.3 ? 0.5 * (1.0 + shadow) : shadow) : (lit > 0.45 ? 1.0 : shadow);
	DIFFUSE_LIGHT += LIGHT_COLOR * step_ / PI;
}
