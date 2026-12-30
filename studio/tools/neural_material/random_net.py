"""A made-up trained material for tests and timings, where no training can run (no torch, no GPU): two 8 bit grids of smooth
noise and a network of the same shape as train.py's, with random weights. Not a material that looks like anything.
python random_net.py DIR [A] [B] [SEED]     writes DIR/a0.png a1.png b0.png b1.png net.json; A, B: cells of the grids (256, 64)
decode.py and make_shader.py read it as they read what train.py saves."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

F, W = 8, 32                                         # values a cell and width of the network, as train.py


def smooth(rng, n, values):
    """Noise of a few sizes that repeats at the edges, 0..1, as 8 bit."""
    out = np.zeros((n, n, values))
    for k in (4, 8, 16, 32):
        if k > n:
            continue
        g = rng.random((k, k, values))
        i = np.arange(n) * k / n
        i0 = np.floor(i).astype(int); f = (i - i0)[:, None]
        rows = g[i0 % k] * (1 - f[..., None]) + g[(i0 + 1) % k] * f[..., None]
        out += (rows[:, i0 % k] * (1 - f[None, :, :]) + rows[:, (i0 + 1) % k] * f[None, :, :]) / (k / 4)
    out -= out.min((0, 1)); out /= out.max((0, 1)) + 1e-9
    return (out * 255).round().astype(np.uint8)


def make(d, a_n=256, b_n=64, seed=1):
    d = Path(d); d.mkdir(parents=True, exist_ok=True); rng = np.random.default_rng(seed)
    for name, n in (('a', a_n), ('b', b_n)):
        g = smooth(rng, n, F)
        for k in (0, 1):
            Image.fromarray(g[..., 4 * k:4 * k + 4], 'RGBA').save(d / f'{name}{k}.png')
    layers = []
    for i, o in ((2 * F + 4, W), (W, W), (W, 7)):
        layers.append({'w': (rng.standard_normal((o, i)) * 1.4 / np.sqrt(i)).tolist(), 'b': (rng.standard_normal(o) * 0.1).tolist()})
    (d / 'net.json').write_text(json.dumps({'layers': layers, 'inputs': '8 of grid A, 8 of grid B (each *2-1), sin(u) sin(v) cos(u) cos(v) of 2 pi uv * size of A',
                                            'made_by': f'random_net.py, seed {seed}'}))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    a = sys.argv[2:]
    make(sys.argv[1], *(int(x) for x in a[:3]))
