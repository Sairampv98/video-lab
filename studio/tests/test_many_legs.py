"""Many legs and tentacles: spiders, crabs, insects, octopuses (sheet3d/src/legs.rs, DECISIONS row 15b-11).

From outlines alone the legs of a spider merge into sheets, because in every level picture they hide each other. They are
traced in the picture from above and get their heights from the others. A made-up six-legged animal, whose true shape is
known, is drawn here as a level camera sees it, and once more with the 45 degree pictures taken from 20 degrees above, as
picture models draw them. Both times every leg must come out where it is, with bones of its own.

Run: <venv python> -m unittest tests.test_many_legs
"""
import math, re, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import bones as B  # noqa: E402
import script3d as S  # noqa: E402

KNEE, FOOT = (1.15, 0.75), (1.75, 0.06)          # distance from the middle and height
YAWS = {'front': 0, 'back': 180, 'left': 90, 'right': -90, 'a45': 45, 'a-45': -45, 'a135': 135, 'a-135': -135}


def feet():
    """six feet: (x, y) with +x the front and +y the animal's left"""
    return [(FOOT[0] * math.cos(math.radians(a)), FOOT[0] * math.sin(math.radians(a))) for a in (45, 90, 135, -45, -90, -135)]


def balls():
    """the animal as (x, y, z, radius, colour)"""
    out = [(0.75 * t, 0, 0.55, 0.42 * math.sqrt(max(0.0, 1 - t * t)) + 0.01, (70, 120, 60)) for t in np.linspace(-1, 1, 60)]
    for x, y in feet():
        d = math.hypot(x, y)
        way = [(0.25, 0.5), KNEE, FOOT]
        for (a, za), (b, zb) in zip(way, way[1:]):
            out += [(x / d * (a + f * (b - a)), y / d * (a + f * (b - a)), za + f * (zb - za), 0.06, (150, 70, 40)) for f in np.linspace(0, 1, 60)]
    return out


def draw(path, yaw, down=0, size=700):
    """as a camera sees it that stands `yaw` degrees to the animal's left and looks `down`; from above, the head is at the top"""
    im = Image.new('RGB', (size, size), 'white')
    d, a, e, k = ImageDraw.Draw(im), math.radians(yaw), math.radians(down), size / 4.4
    todo = []
    for x, y, z, r, c in balls():
        t = x * math.cos(a) + y * math.sin(a)
        todo.append((t * math.cos(e) + z * math.sin(e), -x * math.sin(a) + y * math.cos(a), z * math.cos(e) - t * math.sin(e), r, c))
    for _, u, v, r, c in sorted(todo):
        d.ellipse([size / 2 + (u - r) * k, size / 2 - (v + r) * k, size / 2 + (u + r) * k, size / 2 - (v - r) * k], fill=c)
    im.save(path)


class ManyLegs(unittest.TestCase):
    def build(self, td, down):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists() or not (Path(exe).parent / f'sculpta{S.EXE}').exists():
            self.skipTest('no sheet3d with its engines')
        cmd = [str(exe), 'build', '--character', '--kind', 'many-legs', '--height', '1', '--detail', '0.4', '--out', str(td / 'out')]
        for v, yaw in YAWS.items():
            draw(td / f'{v}.png', yaw, down if v[0] == 'a' else 0)
            cmd += ['--angled', f'{td / v}.png:{v[1:]}'] if v[0] == 'a' else [f'--{v}', str(td / f'{v}.png')]
        draw(td / 'top.png', 180, 90)
        im = Image.open(td / 'top.png').rotate(180)
        im.save(td / 'top.png')
        r = sp.run(cmd + ['--top', str(td / 'top.png')], capture_output=True, text=True, timeout=100)
        self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
        return (td / 'out' / 'report.txt').read_text(encoding='utf-8')

    def check(self, glb, report):
        self.assertIn('pieces=1', report)
        self.assertIn('6 legs', report)
        doc, binc = B.read_glb(glb)
        names = {n.get('name', '') for n in doc['nodes']}
        self.assertLessEqual({f'leg{k}_{b}_{side}' for k in (1, 2, 3) for b in (1, 2) for side in 'lr'}, names)
        # in the file y is up and x the front
        pts = np.concatenate([np.asarray(B.read_acc(doc, binc, p['attributes']['POSITION']), float) for m in doc['meshes'] for p in m['primitives']])
        flat = pts[:, [0, 2]]
        for x, y in feet():
            for r, z in (KNEE, FOOT):
                to = np.array([x * r / FOOT[0], z, -y * r / FOOT[0]])
                self.assertLess(np.linalg.norm(pts - to, axis=1).min(), 0.17, f'no leg at {to.round(2)}')
        for a in (67.5, 112.5, -67.5, -112.5):           # the space between two legs is open
            mid = KNEE[0] * np.array([math.cos(math.radians(a)), -math.sin(math.radians(a))])
            self.assertGreater(np.linalg.norm(flat - mid, axis=1).min(), 0.2, f'a sheet between the legs at {a} degrees')

    def test_every_leg_stands_where_it_is(self):
        with tempfile.TemporaryDirectory() as t:
            report = self.build(Path(t), 0)
            self.check(Path(t) / 'out' / 'model.glb', report)
            self.assertNotIn('not taken by a level camera', report)

    def test_pictures_from_above_are_corrected(self):
        with tempfile.TemporaryDirectory() as t:
            report = self.build(Path(t), 20)
            self.check(Path(t) / 'out' / 'model.glb', report)
            down = re.search(r'45°: turned -?\d+, from (\d+) above', report)
            self.assertTrue(down and 14 <= int(down[1]) <= 26, report[:1500])

    def test_without_a_picture_from_above_it_says_what_is_missing(self):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists():
            self.skipTest('no sheet3d')
        with tempfile.TemporaryDirectory() as t:
            for v in ('front', 'left'):
                draw(Path(t) / f'{v}.png', YAWS[v])
            r = sp.run([str(exe), 'build', '--character', '--kind', 'many-legs', '--height', '1', '--out', f'{t}/out', '--front', f'{t}/front.png', '--left', f'{t}/left.png'], capture_output=True, text=True, timeout=60)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('needs a TOP picture', r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main()
