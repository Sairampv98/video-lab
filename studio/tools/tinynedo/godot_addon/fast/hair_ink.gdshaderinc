// The ink line round a whole head of hair (cloud batch 43): each hair drawn again, wider by `px` pixels on each side, in the
// ink's colour and pushed back from the camera by `depth` metres (0.25: behind the whole head), so it shows only beyond the
// outline of the hair as a whole, not along every single hair inside it. FastHair3D.cel() hangs it on the hair's material as its next pass.
uniform float px = 3.0;
uniform float depth = 0.25;
uniform vec4 ink : source_color = vec4(0.08, 0.06, 0.06, 1.0);
varying vec3 along;
varying float soaked;
varying float own;

// p: a point of the hair (model space), side: across the hair on this point's side of it, eye: the camera (model space)
vec3 hair_ink_move(vec3 p, vec3 side, vec3 eye, mat4 proj, vec2 view) {
	float pixel = distance(eye, p) / (abs(proj[1][1]) * view.y) * 2.0;      // one pixel at that distance, in metres
	return p + side * px * pixel + normalize(p - eye) * depth;
}

void fragment() {
	ALBEDO = ink.rgb;
}
