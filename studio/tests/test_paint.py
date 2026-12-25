"""Cloud batch 16: the painted background (tools/paint.py).

A made-up frame: a background full of fine detail (noise and thin stripes) and a flat character disc with an ink ring, and its mask.
- After painting, the background has far less small detail (the mean step between neighbouring pixels drops by more than half);
- the character's pixels are exactly as they were;
- the same frame paints the same way twice (seeded paper and pigment);
- a 960x540 frame takes under 5 s on the CPU;
- the command line pairs the frames of two folders.
The mask pass itself is tested in tests/test_anime_look.py (test_the_mask_pass); `script3d.py render --paint` runs both.

Run: <venv python> -m unittest tests.test_paint
"""
import subprocess as sp, sys, tempfile, time, unittest
from pathlib import Path

import numpy as np
from PIL import Image

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import paint as PT  # noqa: E402


def frame(h=540, w=960):
    rng = np.random.default_rng(3)
    base = np.zeros((h, w, 3))
    base[: h // 2] = (0.55, 0.7, 0.9)                     # sky
    base[h // 2:] = (0.35, 0.33, 0.3)                     # road
    base += (rng.random((h, w, 1)) - 0.5) * 0.25          # fine grain
    base[:, ::6] *= 0.8                                   # thin stripes
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot(xx - w * 0.4, yy - h * 0.55)
    disc, ring = d < 120, (d >= 120) & (d < 124)
    base[disc] = (0.9, 0.5, 0.2)
    base[ring] = (0.1, 0.07, 0.07)
    rgb = np.round(np.clip(base, 0, 1) * 255).astype(np.uint8)
    mask = np.where(disc | ring, 255, 0).astype(np.uint8)
    return rgb, mask


def detail(a, where):
    a = a.astype(np.float64)
    g = np.abs(np.diff(a, axis=1)).sum(-1)[:-1, :] + np.abs(np.diff(a, axis=0)).sum(-1)[:, :-1]
    return g[where[:-1, :-1]].mean()


class Paint(unittest.TestCase):
    def test_background_painted_character_kept(self):
        rgb, mask = frame()
        t = time.time()
        out = PT.paint_frame(rgb, mask)
        dt = time.time() - t
        bg = mask == 0
        inner = bg.copy(); inner[:12] = inner[-12:] = False; inner[:, :12] = inner[:, -12:] = False
        self.assertLess(detail(out, inner), 0.5 * detail(rgb, inner), 'the small detail goes')
        self.assertTrue(np.array_equal(out[mask == 255], rgb[mask == 255]), 'the character is untouched')
        self.assertLess(dt, 5.0, f'{dt:.2f} s for a 960x540 frame')
        self.assertTrue(np.array_equal(out, PT.paint_frame(rgb, mask)), 'the same each time')
        # the two big areas keep their own colours: painting does not smear the sky into the road
        self.assertLess(abs(float(out[100, 800, 2]) - float(rgb[:200, 700:900, 2].mean())), 25)

    def test_command_line(self):
        rgb, mask = frame(180, 320)
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            for sub in ('b', 'm'):
                (d / sub).mkdir()
            for i in range(2):
                Image.fromarray(rgb).save(d / 'b' / f'frame{i:08d}.png')
                Image.fromarray(mask).save(d / 'm' / f'frame{i:08d}.png')
            r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'paint.py'), '--beauty', str(d / 'b'), '--mask', str(d / 'm'),
                        '--out', str(d / 'o')], capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual(sorted(p.name for p in (d / 'o').iterdir()), ['frame00000000.png', 'frame00000001.png'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
