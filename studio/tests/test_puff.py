"""A short round tail on a two-legged character (sheet3d/src/tail.rs, find_puff; round 51).

The hare's puff is hidden by the body from the front and the back, so the hull made it as wide as the hips: a shelf
across the back. sheet3d now finds such a lump in the side picture (a notch above and below it), takes it out of the
side outline and adds it back as a ball as wide as it is tall. A figure without the lump gets no ball.

Run: <venv python> -m unittest tests.test_puff
"""
import subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'tools'))
import bones as B  # noqa: E402
import script3d as S  # noqa: E402
from test_tail import draw  # noqa: E402


def figure(td, puff):
    """440 tall, facing left in its side view; the puff is a round lump on the back at hip height"""
    side = [('ellipse', (240, 20, 320, 100)), ('ellipse', (225, 90, 320, 300)), ('rectangle', (255, 280, 300, 430))]
    if puff:
        side.append(('ellipse', (300, 190, 352, 242)))
    draw(td / 'left.png', (420, 440), side)
    draw(td / 'right.png', (420, 440), [(k, (420 - xy[2], xy[1], 420 - xy[0], xy[3])) for k, xy in side])
    front = [('ellipse', (170, 20, 250, 100)), ('ellipse', (120, 90, 300, 300)), ('rectangle', (70, 130, 120, 155)),
             ('rectangle', (300, 130, 350, 155)), ('rectangle', (135, 280, 190, 430)), ('rectangle', (230, 280, 285, 430))]
    draw(td / 'front.png', (420, 440), front)
    draw(td / 'back.png', (420, 440), front)


class Puff(unittest.TestCase):
    def build(self, td, puff):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists() or not (Path(exe).parent / f'sculpta{S.EXE}').exists():
            self.skipTest('no sheet3d with its engines')
        figure(td, puff)
        cmd = [str(exe), 'build', '--character', '--kind', 'biped', '--height', '1', '--detail', '0.4', '--out', str(td / 'out')]
        for v in ('front', 'back', 'left', 'right'):
            cmd += [f'--{v}', str(td / f'{v}.png')]
        r = sp.run(cmd, capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
        doc, binc = B.read_glb(td / 'out' / 'model.glb')
        p = np.concatenate([np.asarray(B.read_acc(doc, binc, q['attributes']['POSITION']), float) for m in doc['meshes'] for q in m['primitives']])
        return (td / 'out' / 'report.txt').read_text(encoding='utf-8', errors='replace'), p

    def test_the_puff_is_a_ball_not_a_shelf(self):
        with tempfile.TemporaryDirectory() as t:
            report, p = self.build(Path(t), True)
            self.assertIn('a short round tail found in the side outline', report)
            x, y, z = p[:, 0], -p[:, 2], p[:, 1]                         # gltf: x forward, y up, z = -(model y)
            band = (z > 0.42) & (z < 0.48)                               # the middle of the puff
            back = band & (x < x[band].min() + 0.03)                     # its rearmost 3 cm
            self.assertGreater(back.sum(), 10)
            hips = np.ptp(y[band])
            self.assertLess(np.ptp(y[back]), 0.5 * hips)                # a ball, not as wide as the hips

    def test_no_puff_no_ball(self):
        with tempfile.TemporaryDirectory() as t:
            report, _ = self.build(Path(t), False)
            self.assertNotIn('round tail', report)


if __name__ == '__main__':
    unittest.main()
