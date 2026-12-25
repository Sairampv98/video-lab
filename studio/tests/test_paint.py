"""Cloud batch 16: the painted background (tools/paint.py).

A made-up frame: a background full of fine detail (noise and thin stripes) and a flat character disc with an ink ring, and its mask.
- After painting, the background has far less small detail (the mean step between neighbouring pixels drops by more than half);
- the character's pixels are exactly as they were;
- the same frame paints the same way twice (seeded paper and pigment);
- a 960x540 frame takes under 5 s on the CPU;
- the command line pairs the frames of two folders;
- batch 20: a smear along x blurs detail along x and not across it, the character stays sharp; a radial smear grows toward
  the edges; impact frames are two colours with the character solid ink, on the frames asked for and no others;
  script3d's anime_fx turns into paint.py's options, an impact time into two frames.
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


def grad(a, axis, where):
    d = np.abs(np.diff(a.astype(np.float64), axis=axis)).sum(-1)
    d = d[:, :-1] if axis == 0 else d[:-1, :]
    w = where[:-1, :-1]
    return d[:w.shape[0], :w.shape[1]][w].mean()


class Action(unittest.TestCase):
    def dots(self, h=270, w=480, block=True):
        rng = np.random.default_rng(5)
        img = np.full((h, w, 3), 120, np.uint8)
        big = (rng.random(((h + 5) // 6, (w + 5) // 6)) > 0.5)
        img[np.kron(big, np.ones((6, 6), bool))[:h, :w]] = 230          # 6 px blocks: detail in both directions
        mask = np.zeros((h, w), np.uint8)
        if block:
            mask[100:170, 200:260] = 255
            img[mask == 255] = (200, 60, 40)
        return img, mask

    def stripes(self, axis, h=270, w=480):
        """stripes 8 px wide that change along `axis` only (1: along x, 0: along y), and a character block"""
        k = np.arange(w if axis == 1 else h) // 8 % 2
        line = np.where(k, 220, 90).astype(np.uint8)
        img = np.repeat(np.repeat((line[None, :] if axis == 1 else line[:, None])[..., None], 3, 2), h if axis == 1 else 1, 0)
        img = np.array(np.broadcast_to(img, (h, w, 3)))
        mask = np.zeros((h, w), np.uint8)
        mask[100:170, 200:260] = 255
        img[mask == 255] = (200, 60, 40)
        return img, mask

    def test_smear_along_not_across(self):
        ratios = {}
        for axis in (1, 0):
            img, mask = self.stripes(axis)
            bg = mask == 0
            bg[:, :40] = bg[:, -40:] = False; bg[:40] = bg[-40:] = False
            bg[90:180, 120:270] = False                       # away from the character's edge
            flat = PT.paint_frame(img, mask, radius=2, paper=0, pigment=0)
            sm = PT.paint_frame(img, mask, radius=2, paper=0, pigment=0, smear=(1, 0), smear_px=80)
            ratios[axis] = grad(sm, axis, bg) / grad(flat, axis, bg)
            self.assertTrue(np.array_equal(sm[mask == 255], img[mask == 255]), 'the character stays sharp')
        self.assertLess(ratios[1], 0.5, f'stripes across the motion are smeared away: {ratios}')
        self.assertGreater(ratios[0], 0.95, f'stripes along the motion stay: {ratios}')

    def test_radial_smear_grows_toward_the_edges(self):
        img, mask = self.dots(block=False)
        flat = PT.paint_frame(img, mask, radius=2, paper=0, pigment=0)
        sm = PT.paint_frame(img, mask, radius=2, paper=0, pigment=0, smear='radial', smear_px=80)
        h, w = mask.shape
        mid = np.zeros_like(mask, bool); mid[h // 2 - 20:h // 2 + 20, w // 2 - 20:w // 2 + 20] = True
        edge = np.zeros_like(mask, bool); edge[10:50, 10:80] = True
        loss = lambda m: grad(sm, 1, m) / grad(flat, 1, m) + grad(sm, 0, m) / grad(flat, 0, m)   # noqa: E731
        self.assertLess(loss(edge), loss(mid) - 0.3, f'edge {loss(edge):.2f}, middle {loss(mid):.2f}')

    def test_impact_frames(self):
        img, mask = self.dots()
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / 'b').mkdir(); (d / 'm').mkdir()
            for i in range(5):
                Image.fromarray(img).save(d / 'b' / f'frame{i:08d}.png'); Image.fromarray(mask).save(d / 'm' / f'frame{i:08d}.png')
            r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'paint.py'), '--beauty', str(d / 'b'), '--mask', str(d / 'm'),
                        '--out', str(d / 'o'), '--impact-frames', '2,3', '--radius', '2'], capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            colours = [len(np.unique(np.asarray(Image.open(d / 'o' / f'frame{i:08d}.png')).reshape(-1, 3), axis=0)) for i in range(5)]
            self.assertEqual([c == 2 for c in colours], [False, False, True, True, False], colours)
            imp = np.asarray(Image.open(d / 'o' / 'frame00000002.png'))
            self.assertTrue((imp[mask == 255] == (24, 18, 18)).all(), 'the character is solid ink')

    def test_script_options(self):
        import script3d as S3
        with tempfile.TemporaryDirectory() as t:
            out = Path(t); (out / 'shots').mkdir()
            (out / 'shots' / 's1.shotspec.json').write_text('{"events": [{"name": "punch", "t": 1.5}]}', encoding='utf-8')
            sc = {'id': 's1', 'anime_fx': {'smear': [-1, 0], 'smear_px': 60, 'impact': ['punch', 0.5], 'impact_colour': '#ff3322'}}
            self.assertEqual(S3.anime_fx_args(sc, out, 24), ['--smear', '-1,0', '--smear-px', '60', '--impact-frames', '36,37,12,13',
                                                             '--impact-colour', '#ff3322'])
            self.assertEqual(S3.anime_fx_args({'id': 's1'}, out, 24), [])
            with self.assertRaises(SystemExit):
                S3.anime_fx_args({'id': 's1', 'anime_fx': {'impact': ['kick']}}, out, 24)


if __name__ == '__main__':
    unittest.main(verbosity=2)
