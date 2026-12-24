"""Angled pictures drawn at another angle than their label (sheet3d/src/yawfit.rs, round 50).

Drawn sheets often turn their "45 degree" views less: the hare's are nearer 25 and 155 degrees, and a model carved with
them at 45 grows tabs on its ears. After the first build sheet3d finds the angle each angled picture fits best, builds
again with those angles and keeps whichever build matches all its pictures better. Pictures of the model seen from 25
degrees either side, labelled 45, must be moved and the second build kept; one seen from 45 must be left alone.

Run: <venv python> -m unittest tests.test_true_angle
"""
import subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'tools'))
import script3d as S  # noqa: E402
from test_tail import draw  # noqa: E402


def figure(td):
    """a flat body with one arm reaching forward, so its outline changes a lot as it turns"""
    side = [('ellipse', (240, 20, 320, 100)), ('ellipse', (230, 90, 320, 300)), ('rectangle', (90, 130, 245, 155)),
            ('rectangle', (260, 290, 300, 430))]                       # the character faces left in its left view
    draw(td / 'left.png', (420, 440), side)
    draw(td / 'right.png', (420, 440), [(k, (420 - xy[2], xy[1], 420 - xy[0], xy[3])) for k, xy in side])
    front = [('ellipse', (170, 20, 250, 100)), ('ellipse', (110, 90, 310, 300)), ('rectangle', (60, 130, 110, 155)),
             ('rectangle', (130, 290, 180, 430)), ('rectangle', (240, 290, 290, 430))]
    draw(td / 'front.png', (420, 440), front)
    draw(td / 'back.png', (420, 440), [(k, (420 - xy[2], xy[1], 420 - xy[0], xy[3])) for k, xy in front])


def flat(src, dst):
    """a render made into a drawing: the model in one colour on white"""
    a = np.asarray(Image.open(src).convert('RGB')).astype(int)
    bg = np.median(np.concatenate([a[:3].reshape(-1, 3), a[-3:].reshape(-1, 3)]), 0)
    m = np.abs(a - bg).max(2) > 12
    out = np.full(a.shape, 255, np.uint8); out[m] = (60, 130, 110)
    Image.fromarray(out).save(dst)


class TrueAngle(unittest.TestCase):
    def build(self, exe, td, out, angled=()):
        cmd = [str(exe), 'build', '--character', '--kind', 'biped', '--height', '1', '--detail', '0.4', '--out', str(out)]
        for v in ('front', 'back', 'left', 'right'):
            cmd += [f'--{v}', str(td / f'{v}.png')]
        for a in angled:
            cmd += ['--angled', a]
        r = sp.run(cmd, capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
        return (out / 'report.txt').read_text(encoding='utf-8', errors='replace')

    def test_picture_is_moved_to_the_angle_it_was_drawn_at(self):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists() or not (Path(exe).parent / f'sculpta{S.EXE}').exists():
            self.skipTest('no sheet3d with its engines')
        with tempfile.TemporaryDirectory() as t:
            td = Path(t)
            figure(td)
            self.build(exe, td, td / 'first')
            r = sp.run(['node', str(HERE.parent / 'tools' / 'sheet_views.mjs'), str(td / 'first' / 'model.glb'), '--out', str(td),
                        '--id', 'm', '--arms', '0', '--facing', 'x', '--views', 'y25,y-25,y45'], capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stderr[-800:])
            for a in (25, -25, 45):
                flat(td / f'm_y{a}.png', td / f'at{a}.png')
            # two pictures: with one of them the two builds match equally well, to a tenth of a percent
            moved = self.build(exe, td, td / 'moved', [f"{(td / 'at25.png').as_posix()}:45", f"{(td / 'at-25.png').as_posix()}:-45"])
            self.assertRegex(moved, r'the 45° picture fits the first build best seen from (20|25|30)°')
            self.assertIn('so that build is kept', moved)
            self.assertTrue((td / 'moved' / 'model.glb').exists())
            self.assertFalse((td / 'moved' / '_angles').exists())
            kept = self.build(exe, td, td / 'kept', [f"{(td / 'at45.png').as_posix()}:45"])
            self.assertNotIn('fits the first build best', kept)


if __name__ == '__main__':
    unittest.main()
