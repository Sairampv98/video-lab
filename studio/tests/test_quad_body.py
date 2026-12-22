"""Four-legged bodies are round in section (DECISIONS row 15b-3).

A drawn animal, with a head wider than its body, is built with sheet3d. The hull alone pulls the front outline along the
whole body, so its sections are boxes as wide as the head.

Run: <venv python> -m unittest tests.test_quad_body
"""
import subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import bones as B  # noqa: E402
import script3d as S  # noqa: E402

FUR = (150, 95, 50)


def draw(path, size, shapes):
    im = Image.new('RGB', size, 'white')
    d = ImageDraw.Draw(im)
    for kind, box in shapes:
        getattr(d, kind)(box, fill=FUR)
    im.save(path)


def pictures(td):
    """100 px = 0.2 m: a body 300 long, 100 tall and 90 wide, a head 130 wide, legs 100 long."""
    side = [('ellipse', (40, 40, 170, 170)), ('rounded_rectangle', (120, 100, 420, 200)), ('rectangle', (410, 115, 500, 130))]
    side += [('rectangle', (x, 180, x + 30, 300)) for x in (150, 370)]
    draw(td / 'left.png', (540, 340), side)
    legs = [('rectangle', (x, 180, x + 25, 300)) for x in (110, 165)]
    body = [('ellipse', (105, 100, 195, 200))]
    draw(td / 'front.png', (300, 340), body + legs + [('ellipse', (85, 40, 215, 170))])
    draw(td / 'back.png', (300, 340), body + legs + [('ellipse', (85, 40, 215, 170))])


def positions(glb):
    doc, binc = B.read_glb(glb)
    prims = [q for m in doc['meshes'] for q in m['primitives']]
    return np.concatenate([np.asarray(B.read_acc(doc, binc, q['attributes']['POSITION']), float) for q in prims])


class T(unittest.TestCase):
    def test_body_is_round_and_narrower_than_the_head(self):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists() or not (Path(exe).parent / f'sculpta{S.EXE}').exists():
            self.skipTest('no sheet3d with its engines')
        with tempfile.TemporaryDirectory() as t:
            td = Path(t)
            pictures(td)
            cmd = [str(exe), 'build', '--character', '--kind', 'quadruped', '--height', '0.52', '--detail', '1']
            for v in ('front', 'back', 'left'):
                cmd += [f'--{v}', str(td / f'{v}.png')]
            r = sp.run(cmd + ['--out', str(td / 'out')], capture_output=True, text=True, timeout=900)
            self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
            p = positions(td / 'out' / 'model.glb')
            script = (td / 'out' / 'model.sculpta').read_text(encoding='utf-8')
            report = (td / 'out' / 'report.txt').read_text(encoding='utf-8')
        # the built model faces +x, y is up; a slice of the body halfway between the legs
        x0, x1 = p[:, 0].min(), p[:, 0].max()
        mid = p[abs(p[:, 0] - (x0 + 0.48 * (x1 - x0))) < 0.02 * (x1 - x0)]
        lo, hi = mid[:, 1].min(), mid[:, 1].max()
        t = (mid[:, 1] - lo) / (hi - lo) * 2 - 1        # -1 at the belly, 1 at the back
        width = lambda a, b: abs(mid[(t > a) & (t < b), 2]).max()
        middle = width(-0.25, 0.25)
        # an ellipse is 0.6 of its width at 0.8 of its height, a box all of it
        self.assertLess(width(0.75, 0.9) / middle, 0.85)
        self.assertLess(middle, 0.85 * abs(p[:, 2]).max())
        self.assertIn('| keep(barrel', script)
        self.assertIn('round in section', report)


if __name__ == '__main__':
    unittest.main()
