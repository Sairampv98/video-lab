"""Bodies without legs: fish and snakes (sheet3d/src/legless.rs, DECISIONS row 15b-10).

Built as a four-legged character a shark got leg bones in its fins, and a snake never finished. A drawn fish and a drawn
snake must come out in one piece, with bones along the body and none for legs.

Run: <venv python> -m unittest tests.test_legless
"""
import subprocess as sp, sys, tempfile, unittest
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import bones as B  # noqa: E402
import match_views as M  # noqa: E402
import script3d as S  # noqa: E402
from tests.test_wings import outer_bones  # noqa: E402


def draw(path, size, shapes):
    im = Image.new('RGB', size, 'white')
    d = ImageDraw.Draw(im)
    for kind, xy in shapes:
        getattr(d, kind)(xy, fill=(60, 130, 150))
    im.save(path)


class Legless(unittest.TestCase):
    def build(self, td, height):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists() or not (Path(exe).parent / f'sculpta{S.EXE}').exists():
            self.skipTest('no sheet3d with its engines')
        cmd = [str(exe), 'build', '--character', '--kind', 'legless', '--height', str(height), '--detail', '0.5', '--out', str(td / 'out')]
        for v in ('front', 'left', 'top'):
            cmd += [f'--{v}', str(td / f'{v}.png')]
        r = sp.run(cmd, capture_output=True, text=True, timeout=100)
        self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
        report = (td / 'out' / 'report.txt').read_text(encoding='utf-8')
        names = {n.get('name', '') for n in B.read_glb(td / 'out' / 'model.glb')[0]['nodes']}
        self.assertIn('pieces=1', report)
        self.assertFalse([n for n in names if 'leg' in n], names)
        return names, report

    def test_a_fish_keeps_its_thin_fins(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            # nose left; a tail fin with a notch, a back fin, and side fins that slope down
            draw(t / 'left.png', (700, 400), [('ellipse', (50, 110, 540, 290)), ('polygon', [(500, 200), (640, 90), (600, 200), (640, 310)]),
                                              ('polygon', [(230, 130), (330, 40), (340, 130)])])
            draw(t / 'front.png', (460, 400), [('ellipse', (150, 110, 310, 290)), ('polygon', [(225, 120), (229, 40), (231, 40), (235, 120)]),
                                               ('polygon', [(160, 225), (40, 285), (44, 295), (175, 250)]), ('polygon', [(300, 225), (420, 285), (416, 295), (285, 250)])])
            draw(t / 'top.png', (460, 700), [('ellipse', (150, 50, 310, 540)), ('rectangle', (225, 500, 235, 640)),
                                             ('polygon', [(160, 230), (40, 330), (165, 330)]), ('polygon', [(300, 230), (420, 330), (295, 330)])])
            names, report = self.build(t, 0.5)
            self.assertIn('side fins found', report)
            self.assertLessEqual({'spine_1', 'head', 'tail_1', 'tail_5', 'fin_1_l', 'fin_1_r'}, names)
            self.assertNotIn('tail_6', names)
            outer = outer_bones(t / 'out' / 'model.glb', 0.25)                  # the fins move with their own bones
            self.assertTrue(outer and all(k.startswith('fin_') for k in outer), outer)
            left = M.score(t / 'out' / 'model.glb', {'left': t / 'left.png'})
            self.assertGreater(left['left']['outline'], 93)

    def test_a_snake_finishes_and_has_a_long_tail(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            draw(t / 'left.png', (1300, 200), [('ellipse', (40, 60, 160, 130)), ('polygon', [(100, 75), (900, 75), (1260, 122), (1260, 126), (100, 128)])])
            draw(t / 'front.png', (300, 300), [('ellipse', (60, 60, 240, 220))])
            draw(t / 'top.png', (200, 1300), [('ellipse', (60, 40, 140, 160)), ('polygon', [(72, 100), (128, 100), (128, 900), (102, 1260), (98, 1260), (72, 900)])])
            names, _ = self.build(t, 0.1)
            self.assertIn('tail_12', names)


if __name__ == '__main__':
    unittest.main()
