shader_type spatial;
// The ink round computed hair (cloud batch 43). strands.comp writes the points: a hair's two edges are its points 2i and 2i+1,
// UV.x 0 and 1, the first on the -side of the hair (side = across the hair and the way to the camera, as strands.comp has it).
render_mode unshaded, cull_disabled, shadows_disabled;
#include "hair_ink.gdshaderinc"

void vertex() {
	vec3 eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
	vec3 side = cross(normalize(TANGENT), normalize(eye - VERTEX));
	side /= max(length(side), 1e-6);
	VERTEX = hair_ink_move(VERTEX, side * (UV.x * 2.0 - 1.0), eye, PROJECTION_MATRIX, VIEWPORT_SIZE);
}
