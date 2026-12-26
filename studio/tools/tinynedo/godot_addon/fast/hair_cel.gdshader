shader_type spatial;
// hair.gdshader in the anime look (cloud batch 43)
render_mode cull_disabled;
#include "hair_cel.gdshaderinc"

void vertex() {
	along = (MODELVIEW_MATRIX * vec4(TANGENT, 0.0)).xyz;
	own = UV2.x;
	soaked = dot(cross(NORMAL, TANGENT), BINORMAL) < 0.0 ? 1.0 : 0.0;
}
