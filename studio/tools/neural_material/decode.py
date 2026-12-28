"""Reads what train.py saved and draws the maps again with numpy alone. The Godot shader has to do exactly this.
python decode.py DIR [SIZE]     writes DIR/decoded_color.png, _normal.png, _rough.png
Files in DIR: a0.png a1.png (grid A, 8 values), b0.png b1.png (grid B, 8 values), net.json (three layers, ReLU between, sigmoid at the end)."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image


def grid(d, n):
    return np.concatenate([np.asarray(Image.open(d / f'{n}{i}.png').convert('RGBA'), np.float32) / 255 for i in (0, 1)], 2)


def look(g, u, v):
    """Bilinear, repeating, texel centres at half: the same as filter_linear, repeat_enable in Godot."""
    h, w = g.shape[:2]
    x, y = u * w - .5, v * h - .5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    at = lambda i, j: g[j % h, i % w]
    return (at(x0, y0) * (1 - fx) + at(x0 + 1, y0) * fx) * (1 - fy) + (at(x0, y0 + 1) * (1 - fx) + at(x0 + 1, y0 + 1) * fx) * fy


def decode(d, size):
    d = Path(d); net = json.loads((d / 'net.json').read_text()); a, b = grid(d, 'a'), grid(d, 'b')
    c = (np.arange(size) + .5) / size; u, v = np.meshgrid(c, c)
    t = 2 * np.pi * np.stack([u, v], -1) * a.shape[0]
    x = np.concatenate([look(a, u, v) * 2 - 1, look(b, u, v) * 2 - 1, np.sin(t), np.cos(t)], -1).astype(np.float32)
    for i, l in enumerate(net['layers']):
        x = x @ np.asarray(l['w'], np.float32).T + np.asarray(l['b'], np.float32)
        x = np.maximum(x, 0) if i < len(net['layers']) - 1 else 1 / (1 + np.exp(-x))
    return x                                            # 0..2 colour (sRGB), 3..5 normal (0..1), 6 roughness


if __name__ == '__main__':
    d, size = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 1024
    y = (decode(d, size) * 255).round().astype(np.uint8)
    for n, c in (('color', y[..., :3]), ('normal', y[..., 3:6]), ('rough', y[..., 6])): Image.fromarray(c).save(d / f'decoded_{n}.png')
