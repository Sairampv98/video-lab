// How hair takes the light: a hair is a thin cylinder, so what counts is the angle between it and the light (Kajiya and Kay 1989),
// with one shine in the colour of the lamp and a second, wider one in the colour of the hair. See hair.gdshader.
uniform float shine : hint_range(0.0, 2.0) = 0.5;
uniform float sharpness : hint_range(1.0, 400.0) = 90.0;
uniform float dark_roots : hint_range(0.0, 1.0) = 0.45;    // little light gets down to the skin
uniform float wet_darker : hint_range(0.0, 1.0) = 0.5;      // how much darker when it is wet
uniform float uneven_colour : hint_range(0.0, 1.0) = 0.25;
varying vec3 along;
varying float soaked;                                       // 1: wet
varying float own;                                          // a number for each hair, 0 to 1

void fragment() {
	ALBEDO = COLOR.rgb * mix(1.0 - dark_roots, 1.0, smoothstep(0.0, 0.5, UV.y)) * (1.0 + uneven_colour * (own * 2.0 - 1.0)) * mix(1.0, 1.0 - wet_darker, soaked);
	ROUGHNESS = 0.7;
	SPECULAR = 0.2;
}

void light() {
	vec3 t = normalize(along);
	vec3 half_way = normalize(LIGHT + VIEW);
	float around = clamp((dot(NORMAL, LIGHT) + 0.4) / 1.4, 0.0, 1.0);          // the far side of the head is dark
	float across = sqrt(max(0.0, 1.0 - pow(dot(t, LIGHT), 2.0)));
	vec3 full = LIGHT_COLOR * ATTENUATION * around;
	DIFFUSE_LIGHT += full * mix(0.35, 1.0, across) / PI;
	float move = 0.08 + 0.1 * (own - 0.5);
	float first = dot(normalize(t + NORMAL * move), half_way), second = dot(normalize(t - NORMAL * move * 2.0), half_way);
	SPECULAR_LIGHT += full * SPECULAR_AMOUNT * shine * (mix(0.12, 0.4, soaked) * pow(sqrt(max(0.0, 1.0 - first * first)), sharpness)
			+ 1.3 * ALBEDO * pow(sqrt(max(0.0, 1.0 - second * second)), sharpness * 0.25));
}
