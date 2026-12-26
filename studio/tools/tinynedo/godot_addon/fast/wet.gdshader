// Over whatever cloth is made of: darker where it is wet, and with a little shine. See wet.gd.
shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, cull_disabled, ambient_light_disabled, fog_disabled, shadows_disabled;
uniform float darker : hint_range(0.0, 1.0) = 0.45;
uniform float gleam : hint_range(0.0, 1.0) = 0.12;
uniform bool one_sided = true;                             // the material below is not drawn from behind
uniform sampler2D cut : source_color, hint_default_white;  // where the material below lets one see through
uniform vec4 cut_place = vec4(1.0, 1.0, 0.0, 0.0);
uniform float cut_at = 0.0;                                // > 0: holes with a sharp edge
uniform bool played = false;                               // from a recording: CUSTOM3 is which vertex it is, not how wet
uniform sampler2D place : filter_nearest, hint_default_black;
uniform bool cel = false;                                  // the anime look (cloud batch 43/44, wet.gd cel()): one darker step, a clear edge, no shine
varying float wet;
varying float dark;

void vertex() {
	int k = int(CUSTOM3.x + 0.5);
	wet = played ? texelFetch(place, ivec2(k & 1023, k >> 10), 0).r : CUSTOM3.x;
}

void fragment() {
	float there = texture(cut, UV * cut_place.xy + cut_place.zw).a;
	// cloth stays dark until most of the water is gone, then it turns light quickly
	dark = (cel ? step(0.36, wet) : smoothstep(0.12, 0.6, wet)) * (cut_at > 0.0 ? step(cut_at, there) : there);
	if (dark < 0.004 || (one_sided && !FRONT_FACING)) {
		discard;
	}
	ALBEDO = vec3(0.0);
	ROUGHNESS = 1.0;
	ALPHA = dark * darker;
}

void light() {
	SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * SPECULAR_AMOUNT * (cel ? 0.0 : gleam) * dark * step(0.0, dot(NORMAL, LIGHT)) * pow(max(dot(NORMAL, normalize(LIGHT + VIEW)), 0.0), 40.0);
}
