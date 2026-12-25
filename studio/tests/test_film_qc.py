"""Cloud batch 18: checks for a finished film (tools/film.py qc).

Made-up films, 2 s at 24 fps: a bar sweeps across a gradient every frame, with a red "character" disc.
- The clean film passes: no blank frames, no stutters, no brightness jumps.
- A broken copy is caught where it is broken: frame 20 repeats frame 19 (a stutter), frame 30 is a white flash, frame 40 is black.
- A brightness change at a listed cut is not a jump.
- On twos (each picture held two frames) passes with --twos and is caught without it; three frames held is a stutter even on twos.
- The key-frame sheet gives brightness, saturation and, from a mask film, the character's hue (red: about 0 degrees).

Run: <venv python> -m unittest tests.test_film_qc
"""
import json, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import film as FM  # noqa: E402
import review as RV  # noqa: E402

W, H, N, FPS = 320, 180, 48, 24


def picture(i, disc=True):
    x = np.linspace(40, 200, W)[None, :, None] * np.ones((H, 1, 3))
    x[..., 2] += 30
    bar = int(10 + i * (W - 40) / N)
    x[:, bar:bar + 16] = (230, 230, 90)
    if disc:
        yy, xx = np.mgrid[0:H, 0:W]
        x[(xx - 80) ** 2 + (yy - 90) ** 2 < 30 ** 2] = (220, 40, 40)
    return np.clip(x, 0, 255).astype(np.uint8)


def mask(i):
    yy, xx = np.mgrid[0:H, 0:W]
    m = np.zeros((H, W, 3), np.uint8)
    m[(xx - 80) ** 2 + (yy - 90) ** 2 < 30 ** 2] = 255
    return m


def encode(frames, path):
    p = sp.run([RV.FFMPEG, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                '-c:v', 'libx264', '-qp', '0', '-pix_fmt', 'yuv444p', str(path)], input=b''.join(f.tobytes() for f in frames))
    assert p.returncode == 0
    return path


class FilmQC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        clean = [picture(i) for i in range(N)]
        broken = list(clean)
        broken[20] = clean[19]
        broken[30] = np.full_like(clean[0], 250)
        broken[40] = np.zeros_like(clean[0])
        cut = [picture(i) if i < 24 else (picture(i) * 0.4).astype(np.uint8) for i in range(N)]
        twos = [picture(i - i % 2) for i in range(N)]
        threes = list(twos)
        threes[22] = threes[21] = threes[20]
        cls.v = {k: encode(f, cls.tmp / f'{k}.mp4') for k, f in
                 dict(clean=clean, broken=broken, cut=cut, twos=twos, threes=threes, mask=[mask(i) for i in range(N)]).items()}

    def test_clean_passes(self):
        got, _ = FM.qc(self.v['clean'])
        self.assertTrue(got['ok'], got)
        self.assertEqual(got['frames'], N)

    def test_broken_is_caught_where_it_is_broken(self):
        got, _ = FM.qc(self.v['broken'])
        self.assertFalse(got['ok'])
        self.assertIn(round(20 / FPS, 3), got['stutters'])
        self.assertIn(round(40 / FPS, 3), got['blank'])
        self.assertIn(round(30 / FPS, 3), [j['t'] for j in got['jumps']], got['jumps'])

    def test_a_cut_is_not_a_jump(self):
        self.assertFalse(FM.qc(self.v['cut'])[0]['ok'], 'without the cut listed the drop is a jump')
        self.assertTrue(FM.qc(self.v['cut'], cuts=[1.0])[0]['ok'])

    def test_on_twos(self):
        self.assertTrue(FM.qc(self.v['twos'], twos=True)[0]['ok'])
        self.assertFalse(FM.qc(self.v['twos'])[0]['ok'], 'held frames are stutters in a film on ones')
        got, _ = FM.qc(self.v['threes'], twos=True)
        self.assertEqual(got['stutters'], [round(21 / FPS, 3)], got)

    def test_keys_and_the_characters_hue(self):
        got, _ = FM.qc(self.v['clean'], mask=self.v['mask'], keys=4)
        self.assertEqual(len(got['keys']), 4)
        for key, _i in got['keys']:
            self.assertTrue(key['character_hue'] < 8 or key['character_hue'] > 352, key)
            self.assertGreater(key['saturation'], 0.1)
        sheet = self.tmp / 'keys.png'
        r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'film.py'), 'qc', str(self.v['broken']), '--sheet', str(sheet),
                    '--json', str(self.tmp / 'qc.json')], capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn('QC BAD', r.stdout)
        self.assertTrue(sheet.exists())
        self.assertEqual(len(json.loads((self.tmp / 'qc.json').read_text())['keys']), 12)


if __name__ == '__main__':
    unittest.main(verbosity=2)
