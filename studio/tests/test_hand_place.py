"""A built hand lies where the front picture shows it.

A hanging hand is seen on its narrow side from the front. The built hand always had the same relaxed curl, so its fingers
pointed down where the picture's went on in the arm's line: the arms of all people were 8 to 11 cm short from tip to tip,
and the wrist was as thick as the middle of the forearm. Now the hand follows the middle line of its own outline. Uses the
CC0 walker's pictures, the police
officer's where they are (tools/cc0_zoo_pictures.py makes them), and sheet3d with --no-run (a few seconds; skipped without it).

Run: <venv python> -m unittest tests.test_hand_place
"""
import re, subprocess as sp, sys, tempfile, unittest
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import script3d as S  # noqa: E402

PROJECTS = HERE.parent / 'projects'
FINGERS = ('index', 'middle', 'ring', 'pinky')


class Hands:
    PICTURES, NAME, HEIGHT = None, '', 0

    @classmethod
    def setUpClass(cls):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists():
            raise unittest.SkipTest('no sheet3d')
        if not cls.PICTURES.exists():
            raise unittest.SkipTest('no pictures')
        views = S.find_views(cls.PICTURES, cls.NAME)
        cmd = [str(exe), 'build', '--character', '--kind', 'biped', '--height', str(cls.HEIGHT), '--no-run']
        for names, flag, ang in S.VIEWS:
            if names[0] in views and flag != '--top':
                cmd += [flag, f'{views[names[0]]}:{ang}' if ang is not None else str(views[names[0]])]
        with tempfile.TemporaryDirectory() as td:
            r = sp.run(cmd + ['--out', td], capture_output=True, text=True, timeout=300)
            if r.returncode:
                raise AssertionError(r.stdout[-800:] + r.stderr[-800:])
            cls.script = (Path(td) / 'model.sculpta').read_text(encoding='utf-8')
            cls.mask = np.asarray(Image.open(Path(td) / 'front_mask.png').convert('L')) > 127
        cls.H, cls.W = (float(re.search(rf'^{k} = ([\d.]+)', cls.script, re.M)[1]) for k in 'HW')

    def chain(self, name):
        line = re.search(rf'chain\(\[(.*?)\], name="{name}"', self.script)
        self.assertIsNotNone(line, f'no {name}')
        return np.array([[float(x) for x in q.split(',')] for q in re.findall(r'\(([^()]*)\)', line[1])])

    def off(self, y, z):
        """metres from the front outline, 0 inside"""
        h, w = self.mask.shape
        r, c = np.nonzero(self.mask[int(.35 * h):int(.65 * h)])
        d = np.hypot(((c + .5) / w - .5) * self.W - y, (1 - (r + int(.35 * h) + .5) / h) * self.H - z)
        return max(0.0, d.min() - self.H / h)

    def test_fingers_lie_in_the_outline(self):
        for side in ('l', 'r'):
            for f in FINGERS:
                for k, (x, y, z, r) in enumerate(self.chain(f'{f}_{side}')):
                    self.assertLess(self.off(y, z), 0.008, f'{f}_{side}, joint {k}')

    def test_arms_are_as_long_as_drawn(self):
        cols = np.flatnonzero(self.mask.any(0))
        drawn = (cols[-1] + 1 - cols[0]) / self.mask.shape[1] * self.W
        tip = {s: max(abs(q[1]) + q[3] for f in FINGERS for q in self.chain(f'{f}_{s}')) for s in 'lr'}
        self.assertAlmostEqual(tip['l'] + tip['r'], drawn, delta=0.03)

    def test_the_wrist_is_as_thick_as_drawn(self):
        h, w = self.mask.shape
        for side, sign in (('l', 1), ('r', -1)):
            a, b = self.chain(f'hand_{side}')[:2, 1:3]
            d = (b - a) / np.linalg.norm(b - a); across = np.array([-d[1], d[0]])
            inside = [k for k in np.arange(-.06, .06, .001) for y, z in [a + across * k] if self.mask[int((1 - z / self.H) * h), int((y / self.W + .5) * w)]]
            drawn = 0.5 * np.ptp(inside)
            hand = self.script[self.script.index(f'hand_{side} = blend'):]
            # the second capsule: at the wrist itself
            built = float(re.findall(r'capsule\(\([^()]*\), \([^()]*\), ([\d.]+), ([\d.]+)\)', hand)[1][0])
            self.assertLess(built, 1.35 * drawn, f'hand_{side}: {built:.3f} m, drawn {drawn:.3f}')


class Walker(Hands, unittest.TestCase):
    PICTURES, NAME, HEIGHT = PROJECTS / 'cc0_sample' / 'sample_pictures', 'walker', 1.78


class Police(Hands, unittest.TestCase):
    """slim wrists under strong forearms"""
    PICTURES, NAME, HEIGHT = PROJECTS / 'cc0_zoo' / 'pictures' / 'police', 'police', 1.75


if __name__ == '__main__':
    unittest.main()
