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
    def build(self, td, tail, more=()):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists() or not (Path(exe).parent / f'sculpta{S.EXE}').exists():
            self.skipTest('no sheet3d with its engines')
        figure(td, tail)
        cmd = [str(exe), 'build', '--character', '--kind', 'biped', '--height', '1', '--detail', '0.4', '--out', str(td / 'out')]
        for v in ('front', 'back', 'left'):
            cmd += [f'--{v}', str(td / f'{v}.png')]
        for a in more:
            cmd += ['--angled', a]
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

    def test_45_degree_pictures_are_left_out_with_a_tail(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            figure(t, True)
            (t / 'a45.png').write_bytes((t / 'left.png').read_bytes())
            self.build(t, True, more=[f"{(t / 'a45.png').as_posix()}:45"])
            self.assertIn('taken at an angle were left out', (t / 'out' / 'report.txt').read_text(encoding='utf-8'))
            self.assertNotIn('angled=', (t / 'out' / 'model.sculpta').read_text(encoding='utf-8'))


class Hanging(unittest.TestCase):
    """a tail that hangs down belongs to a person, one that reaches back to a dinosaur"""

    @staticmethod
    def nodes(step):
        return [{'name': n} for n in ('arm_1_l', 'arm_1_r', 'leg_1_l', 'leg_1_r')] + [{'name': f'tail_{k}', 'translation': step} for k in range(1, 5)]

    def test_who_is_a_person(self):
        import clip_source as CS
        import unimate_cpu as U
        down, back = self.nodes([-0.02, -0.2, 0]), self.nodes([-0.2, -0.02, 0])
        self.assertTrue(R.tail_hangs(down)); self.assertFalse(R.tail_hangs(back)); self.assertFalse(R.tail_hangs(down[:4]))
        self.assertEqual([CS.body_of(n) for n in (down, back, down[:4])], ['human', 'kaiju', 'human'])
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / 'human').mkdir(); (Path(t) / 'human' / 'manifest.json').write_text('{}')
            self.assertEqual([U.weights_for(n, t) for n in (down, back)], ['human', 'general'])


class Gap(unittest.TestCase):
    """legs that meet at the feet surround a space: it stays open, and does not become a slab in the background's white"""

    def test_the_space_between_the_legs_stays_open(self):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists() or not (Path(exe).parent / f'sculpta{S.EXE}').exists():
            self.skipTest('no sheet3d with its engines')
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            legs = [('rectangle', (x, 200, x + 30, 400)) for x in (80, 150, 330, 400)] + [('rectangle', (80, 385, 180, 400))]
            draw(t / 'left.png', (520, 440), [('ellipse', (20, 60, 130, 160)), ('rectangle', (70, 110, 440, 230))] + legs)
            im = Image.open(t / 'left.png')
            ImageDraw.Draw(im).ellipse((50, 90, 72, 112), fill='white')          # an eye as white as the background stays
            im.save(t / 'left.png')
            draw(t / 'front.png', (300, 440), [('ellipse', (90, 60, 210, 230)), ('rectangle', (95, 200, 125, 400)), ('rectangle', (175, 200, 205, 400))])
            cmd = [str(exe), 'build', '--character', '--kind', 'quadruped', '--height', '1', '--detail', '0.3',
                   '--front', str(t / 'front.png'), '--left', str(t / 'left.png'), '--out', str(t / 'out')]
            r = sp.run(cmd, capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
            m = np.asarray(Image.open(t / 'out' / 'left_mask.png').convert('L')) > 127
            h, w = m.shape                                                       # the drawing is 420 wide and 340 high
            self.assertFalse(m[int(h * 260 / 340), int(w * 110 / 420)])          # between the front legs, which meet at the feet
            self.assertTrue(m[int(h * 41 / 340), int(w * 41 / 420)])             # the eye is not a hole
            self.assertIn('opened in: left', (t / 'out' / 'report.txt').read_text(encoding='utf-8'))


class LowBelly(unittest.TestCase):
    """the knee was put at the belly's height; under a round body that is almost the ground, and the leg could not fold"""

    def test_the_knee_stays_off_the_ground(self):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists() or not (Path(exe).parent / f'sculpta{S.EXE}').exists():
            self.skipTest('no sheet3d with its engines')
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            draw(t / 'left.png', (520, 440), [('ellipse', (20, 60, 150, 190)), ('rectangle', (90, 120, 440, 380)),
                                              ('rectangle', (90, 300, 150, 400)), ('rectangle', (380, 300, 440, 400))])
            draw(t / 'front.png', (300, 440), [('ellipse', (80, 60, 220, 380)), ('rectangle', (85, 300, 125, 400)), ('rectangle', (175, 300, 215, 400))])
            cmd = [str(exe), 'build', '--character', '--kind', 'quadruped', '--height', '1', '--detail', '0.3',
                   '--front', str(t / 'front.png'), '--left', str(t / 'left.png'), '--out', str(t / 'out')]
            r = sp.run(cmd, capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
            rig = R.Rig(B.read_glb(t / 'out' / 'model.glb')[0])
            for leg in ('fleg', 'hleg'):
                hip, knee, ankle = (rig.pos(rig.idx(f'{leg}_{k}_l'))[1] for k in (1, 2, 3))
                self.assertGreater(knee, 0.3 * hip)
                self.assertGreater(knee - ankle, 0.1 * hip)


if __name__ == '__main__':
    unittest.main()
