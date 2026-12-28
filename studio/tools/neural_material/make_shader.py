"""Writes a Godot shader for one trained material: the weights as constants in 4x4 blocks. No NVIDIA feature.
python make_shader.py DIR OUT.gdshader      DIR holds net.json (train.py); the grids a0, a1, b0, b1 are set as shader parameters
Measured 28 December 2026, AMD Radeon integrated, 1920x1080 filled: 9.5 ms, against 91 ms with the weights read from a texture and 4.0 ms
for three ordinary maps. Same sums as decode.py: colour differs by at most 1 of 255."""
import json, sys
from pathlib import Path
import numpy as np


def layer(l, src, dst):
    w, b = np.array(l['w'], np.float32), np.array(l['b'], np.float32); o, i = w.shape; n = -(-o // 4)
    w, b = np.pad(w, ((0, n * 4 - o), (0, 0))), np.pad(b, (0, n * 4 - o)); v = lambda a: 'vec4(' + ', '.join(f'{float(x):.9f}' for x in a) + ')'
    return '\n'.join(f'\tvec4 {dst}{r} = {v(b[r * 4:r * 4 + 4])}' + ''.join(
        f'\n\t\t+ mat4({", ".join(v(w[r * 4:r * 4 + 4, c * 4 + k]) for k in range(4))}) * {src}{c}' for c in range(i // 4)) + ';' for r in range(n)), n


def shader(d):
    net = json.loads((Path(d) / 'net.json').read_text())['layers']; a, na = layer(net[0], 'x', 'h'); b, nb = layer(net[1], 'h', 'k'); c, _ = layer(net[2], 'k', 'y')
    grids = '\n'.join(f'uniform sampler2D grid_{g} : filter_linear, repeat_enable;' for g in ('a0', 'a1', 'b0', 'b1'))
    read = '\n'.join(f'\tvec4 x{i} = texture(grid_{g}, uv) * 2.0 - 1.0;' for i, g in enumerate(('a0', 'a1', 'b0', 'b1')))
    cut = lambda n, k: '\n'.join(f'\t{n}{i} = max({n}{i}, vec4(0.0));' for i in range(k))
    return f'''shader_type spatial;
// Made by make_shader.py. Colour is linearised here because the network gives sRGB.
{grids}
uniform float grid_size = 256.0;

void fragment() {{
	vec2 uv = fract(UV), turn = 6.283185307 * uv * grid_size;
{read}
	vec4 x4 = vec4(sin(turn), cos(turn));
{a}
{cut('h', na)}
{b}
{cut('k', nb)}
{c}
	y0 = 1.0 / (1.0 + exp(-y0)); y1 = 1.0 / (1.0 + exp(-y1));
	ALBEDO = mix(pow((y0.rgb + 0.055) / 1.055, vec3(2.4)), y0.rgb / 12.92, lessThan(y0.rgb, vec3(0.04045)));
	NORMAL_MAP = vec3(y0.a, y1.rg);
	ROUGHNESS = y1.b;
}}
'''


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    Path(sys.argv[2]).write_text(shader(sys.argv[1]), encoding='utf-8', newline='\n')
