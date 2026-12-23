"""Row 15b-16, round 32: the armpit and the top picture of a standing character.

Above the armpit the arm and the body are one shape in the front picture, and the arm took the depth of the chest from
one row to the next: a level step around the upper arm, like the hem of a short sleeve, that opened when the arm moved.
Sculpta now carries the arm's round section on into the shoulder. And a top picture that doesn't fit the front and side
pictures is left out of a two-legged body: stretched to fit, it flattened the nose and cut ridges down the chest.
Uses a drawn person and sheet3d with its engines (about 10 s; skipped without them).

Run: <venv python> -m unittest tests.test_armpit
"""
import subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import bones as B  # noqa: E402
import script3d as S  # noqa: E402

CLOTH = (150, 95, 50)
HEIGHT = 1.7                     # metres, for 400 px
ARMPIT = 150                     # px from the top of the picture: where the arm leaves the body


def draw(path, size, shapes):
    im = Image.new('RGB', size, 'white')
    d = ImageDraw.Draw(im)
    for kind, box in shapes:
        getattr(d, kind)(box, fill=CLOTH)
    im.save(path)


def pictures(td, top_depth):
    """A person 400 px tall: a chest 110 wide and 90 deep, arms 34 thick in an A pose, seen from the front, back, left
    and above (`top_depth` px deep there; 90 fits the side picture)."""
    front = [('ellipse', (170, 20, 230, 90)), ('rectangle', (188, 80, 212, 110)), ('rounded_rectangle', (145, 100, 255, 250))]
    front += [('polygon', [(150, 102), (145, ARMPIT), (85, 250), (57, 235), (125, 112)])]
    front += [('polygon', [(250, 102), (255, ARMPIT), (315, 250), (343, 235), (275, 112)])]
    front += [('rectangle', (150, 240, 192, 420)), ('rectangle', (208, 240, 250, 420))]
    draw(td / 'front.png', (400, 440), front)
    draw(td / 'back.png', (400, 440), front)
    draw(td / 'left.png', (400, 440), [('ellipse', (165, 20, 235, 90)), ('rectangle', (188, 80, 212, 110)),
                                       ('rounded_rectangle', (155, 100, 245, 250)), ('rectangle', (175, 240, 225, 420))])
    draw(td / 'top.png', (400, 300), [('ellipse', (57, 150 - top_depth / 2, 343, 150 + top_depth / 2))])


def build(td, *more):
    exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
    if not Path(exe).exists() or not (Path(exe).parent / f'sculpta{S.EXE}').exists():
        raise unittest.SkipTest('no sheet3d with its engines')
    cmd = [str(exe), 'build', '--character', '--kind', 'biped', '--height', str(HEIGHT)]
    for v in ('front', 'back', 'left'):
        cmd += [f'--{v}', str(td / f'{v}.png')]
    r = sp.run(cmd + list(more) + ['--out', str(td / 'out')], capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise AssertionError(r.stdout[-800:] + r.stderr[-800:])
    return (td / 'out' / 'model.sculpta').read_text(encoding='utf-8'), (td / 'out' / 'report.txt').read_text(encoding='utf-8')


def positions(glb):
    doc, binc = B.read_glb(glb)
    prims = [q for m in doc['meshes'] for q in m['primitives']]
    return np.concatenate([np.asarray(B.read_acc(doc, binc, q['attributes']['POSITION']), float) for q in prims])


class T(unittest.TestCase):
    def test_arm_keeps_its_depth_above_the_armpit(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t)
            pictures(td, 90)
            build(td, '--detail', '1')
            p = positions(td / 'out' / 'model.glb')
        # the built model faces +x, y is up, z is across
        px = HEIGHT / 400
        up = p[:, 1] - p[:, 1].min()
        armpit = HEIGHT - (ARMPIT - 20) * px
        for side in (1, -1):
            # a strip along the middle of the upper arm: its depth, row by row, from below the armpit to above it
            on = abs(side * p[:, 2] - 72 * px) < 5 * px
            rows = [p[on & (abs(up - z) < 2 * px), 0] for z in np.arange(armpit - 20 * px, armpit + 24 * px, 4 * px)]
            depth = np.array([np.ptp(r) for r in rows if len(r) > 3]) / px
            self.assertGreater(len(depth), 6)
            # about as deep as the arm is wide (50 px along a level line), never as deep as the chest (90)
            self.assertLess(depth.max(), 65, depth)
            self.assertLess(abs(np.diff(depth)).max(), 8, depth)

    def test_top_picture_that_does_not_fit(self):
        for deep, used in ((90, True), (120, False)):
            with tempfile.TemporaryDirectory() as t:
                td = Path(t)
                pictures(td, deep)
                script, report = build(td, '--top', str(td / 'top.png'), '--no-run')
            self.assertEqual('top="' in script, used, report[-1500:])
            self.assertEqual('top view was left out' in report, not used)


if __name__ == '__main__':
    unittest.main()
