shader_type spatial;
// One star of water_stars.gdshader: four thin rays as long as `reach` pixels, brightest near the flash, the same in every size of
// the picture, as a lens spreads a bright point. Hidden where the particle is off.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform float reach = 18.0;                // pixels

varying vec2 corner;
varying vec3 bright;

void vertex() {
	bright = COLOR.rgb;
	corner = VERTEX.xy * 2.0;                                 // the quad goes from -0.5 to 0.5
	vec4 c = PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0));
	POSITION = COLOR.a < 0.5 ? vec4(2.0, 2.0, 2.0, 1.0) : c + vec4(corner * reach * 2.0 / VIEWPORT_SIZE * c.w, 0.0, 0.0);
}

void fragment() {
	vec2 px = corner * reach;
	float r = length(px);
	float rays = max(exp(-px.y * px.y / 0.5), exp(-px.x * px.x / 0.5)) * smoothstep(1.0, 2.0, r);
	float fade = max(0.0, 1.0 - r / reach);
	ALBEDO = bright * rays * fade * fade;
}
