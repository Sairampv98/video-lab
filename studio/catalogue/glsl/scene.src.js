// GLSL: the whole frame is one fragment shader. For every pixel the GPU runs main() with the pixel position and the
// uniform time u_t; no geometry, no state. Here: 16 glowing cells; the live range [lo, hi] narrows step by step
// (find 63), cells outside it fade; a soft light sweeps to the middle cell. Seek = set u_t and draw one quad.
const c = document.createElement('canvas'); c.width = 1920; c.height = 1080; document.getElementById('stage').appendChild(c);
const gl = c.getContext('webgl2', { preserveDrawingBuffer: true, antialias: false });
const vs = `#version 300 es
in vec2 p; void main(){ gl_Position = vec4(p, 0., 1.); }`;
const fs = `#version 300 es
precision highp float; out vec4 o; uniform float u_t; uniform vec2 u_res;
float box(vec2 p, vec2 b, float r){ vec2 d = abs(p) - b + r; return length(max(d, 0.)) + min(max(d.x, d.y), 0.) - r; }
float ease(float x){ x = clamp(x, 0., 1.); return x * x * (3. - 2. * x); }
void main(){
  vec2 uv = (gl_FragCoord.xy - .5 * u_res) / u_res.y;                 // centre origin, height = 1
  vec3 bg = mix(vec3(.059,.078,.125), vec3(.10,.13,.20), uv.y + .5);  // night palette gradient
  // steps of find 63 on 16 cells: (lo, hi) -> (0,15) (8,15) (12,15) (12,12)
  float s1 = ease((u_t - 1.5) / .6), s2 = ease((u_t - 3.5) / .6), s3 = ease((u_t - 5.5) / .6);
  float lo = mix(mix(0., 8., s1), 12., s2), hi = mix(15., 12., s3);
  float mid = floor((lo + hi) * .5 + .001);
  vec3 col = bg; float glow = 0.;
  for (int i = 0; i < 16; i++) {
    float fi = float(i); vec2 c0 = vec2((fi - 7.5) * .105, -.02);
    float d = box(uv - c0, vec2(.044, .06), .012);
    float live = step(lo - .5, fi) * step(fi, hi + .5);
    float isMid = 1. - step(.5, abs(fi - mid));
    vec3 cell = mix(vec3(.25,.27,.32), vec3(.97,.95,.90), live);
    cell = mix(cell, vec3(.96,.72,.19), isMid * live);                  // mid = amber
    float found = step(6.3, u_t) * step(abs(fi - 12.), .5);          // after the last step: found
    cell = mix(cell, vec3(.18,.77,.71), found);                         // found = teal
    col = mix(col, cell, 1. - smoothstep(0., .003, d));
    glow += (live * .25 + isMid * .6 * (1. - found)) * exp(-max(d, 0.) * 40.) * .25;
    col += vec3(.18,.77,.71) * found * exp(-max(d, 0.) * 30.) * .35;
  }
  float sweep = exp(-pow((uv.x - (mid - 7.5) * .105) * 6., 2.)) * .18;   // soft light over the middle cell
  col += vec3(.95,.8,.5) * (glow + sweep);
  col *= 1. - .35 * dot(uv * vec2(.6, .9), uv * vec2(.6, .9));        // vignette
  float g = fract(sin(dot(gl_FragCoord.xy + floor(u_t * 30.), vec2(12.9898, 78.233))) * 43758.5453);
  col += (g - .5) * .025;                                               // seeded grain, changes per frame
  o = vec4(pow(col, vec3(1. / 1.0)), 1.);
}`;
const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
const prog = gl.createProgram(); gl.attachShader(prog, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(prog); gl.useProgram(prog);
const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
const loc = gl.getAttribLocation(prog, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
gl.uniform2f(gl.getUniformLocation(prog, 'u_res'), 1920, 1080); const uT = gl.getUniformLocation(prog, 'u_t');
window.studioReady = Promise.resolve(true);
window.studio = { duration: 8, fps: 30, canvas: c, seek(t) { gl.uniform1f(uT, t); gl.drawArrays(gl.TRIANGLES, 0, 3); } };
