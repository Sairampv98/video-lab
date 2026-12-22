"""A tail on a two-legged character (sheet3d/src/tail.rs, DECISIONS row 15b-9).

A drawn dinosaur is built without a top picture, where nothing shows how wide its tail is; the same figure without the
tail must come out without tail bones.

Run: <venv python> -m unittest tests.test_tail
"""
import subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import bones as B  # noqa: E402
import rig_clips as R  # noqa: E402
import script3d as S  # noqa: E402


def draw(path, size, shapes):
    im = Image.new('RGB', size, 'white')
    d = ImageDraw.Draw(im)
    for kind, xy in shapes:
        getattr(d, kind)(xy, fill=(60, 130, 110))
    im.save(path)


def figure(td, tail):
    """400 tall; from the side the legs stand under the body and the tail runs 340 out behind them, just above half height"""
    side = [('ellipse', (60, 20, 170, 100)), ('ellipse', (90, 60, 220, 290)), ('rectangle', (135, 260, 185, 420)), ('rectangle', (110, 400, 185, 420))]
    if tail:
        side.append(('polygon', [(170, 170), (170, 260), (540, 262), (540, 250)]))
    draw(td / 'left.png', (580, 440), side)
    front = [('ellipse', (170, 20, 250, 100)), ('ellipse', (130, 60, 290, 290)), ('rectangle', (20, 130, 400, 155)),
             ('rectangle', (145, 260, 190, 420)), ('rectangle', (230, 260, 275, 420))]
    draw(td / 'front.png', (420, 440), front)
    draw(td / 'back.png', (420, 440), front)


class Tail(unittest.TestCase):
    def build(self, td, tail):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists() or not (Path(exe).parent / f'sculpta{S.EXE}').exists():
            self.skipTest('no sheet3d with its engines')
        figure(td, tail)
        cmd = [str(exe), 'build', '--character', '--kind', 'biped', '--height', '1', '--detail', '0.4', '--out', str(td / 'out')]
        for v in ('front', 'back', 'left'):
            cmd += [f'--{v}', str(td / f'{v}.png')]
        r = sp.run(cmd, capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
        doc, binc = B.read_glb(td / 'out' / 'model.glb')
        p = np.concatenate([np.asarray(B.read_acc(doc, binc, q['attributes']['POSITION']), float) for m in doc['meshes'] for q in m['primitives']])
        return doc, p, {n.get('name') for n in doc['nodes']}

    def test_tail_is_narrow_has_bones_and_moves(self):
        with tempfile.TemporaryDirectory() as t:
            doc, p, names = self.build(Path(t), True)
            self.assertTrue({'tail_1', 'tail_4'} <= names, names)
            back = p[p[:, 0] < p[:, 0].min() + 0.4 * np.ptp(p[:, 0])]           # the character faces +x: the far part of the tail
            self.assertGreater(len(back), 20)
            self.assertLess(np.ptp(back[:, 2]), 0.2)                            # the hips are 0.4 wide
            rig = R.Rig(doc)
            hip, foot = (rig.pos(rig.idx(n)) for n in ('leg_1_l', 'leg_3_l'))
            self.assertLess(abs(hip[0] - foot[0]), 0.12)                        # the thigh starts above the foot, not in the tail
            clips, _, _ = R.build_clips(rig, R.find_limbs(rig), ['walk'])
            j = rig.idx('tail_2')
            turns = np.array([rot[j] for rot, _, _ in clips['walk']['frames']])
            self.assertGreater(np.ptp(turns, axis=0).max(), 0.02)
            self.assertLess(np.abs(turns[0] - turns[-1]).max(), 1e-6)           # and the swing loops

    def test_no_tail_no_bones(self):
        with tempfile.TemporaryDirectory() as t:
            _, _, names = self.build(Path(t), False)
            self.assertFalse([n for n in names if n and n.startswith('tail')])


if __name__ == '__main__':
    unittest.main()
