"""Wings held out to the sides (sheet3d/src/wings.rs, DECISIONS row 15b-5), the match score and the sheet cutter.

A drawn bird is built with sheet3d. Its wings are a thin line from the front and hidden from the side, so the hull of a
body alone loses them.

Run: <venv python> -m unittest tests.test_wings
"""
import json, re, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import bones as B  # noqa: E402
import match_views as M  # noqa: E402
import script3d as S  # noqa: E402
import sheet_pictures as P  # noqa: E402


def draw(path, size, shapes, fill=(150, 95, 50)):
    im = Image.new('RGB', size, 'white')
    d = ImageDraw.Draw(im)
    for kind, xy in shapes:
        getattr(d, kind)(xy, fill=fill)
    im.save(path)


def bird(td):
    """400 long, 800 from wing tip to wing tip, 200 tall, on one pair of legs; the head is left in the side picture"""
    draw(td / 'left.png', (460, 260), [('ellipse', (100, 60, 330, 160)), ('ellipse', (30, 30, 130, 110)), ('rectangle', (320, 90, 430, 110)),
                                       ('rectangle', (205, 140, 225, 230)), ('rectangle', (185, 218, 235, 230))])
    front = [('ellipse', (380, 30, 480, 160)), ('rectangle', (30, 80, 830, 96)), ('rectangle', (400, 140, 416, 230)), ('rectangle', (444, 140, 460, 230))]
    draw(td / 'front.png', (860, 260), front)
    draw(td / 'back.png', (860, 260), front)
    draw(td / 'top.png', (860, 460), [('ellipse', (380, 30, 480, 330)), ('rectangle', (410, 320, 450, 430)),
                                      ('polygon', [(430, 120), (30, 180), (30, 240), (430, 260), (830, 240), (830, 180)])])


def dragon(td):
    """a chubby dragon: from the front its head hides where the wings start"""
    wing = [(430, 300), (430, 245), (530, 140), (690, 220), (600, 290), (520, 270)]
    front = [('ellipse', (250, 220, 450, 450)), ('ellipse', (220, 20, 480, 230)), ('rectangle', (260, 380, 320, 480)), ('rectangle', (380, 380, 440, 480)),
             ('polygon', wing), ('polygon', [(700 - x, y) for x, y in wing])]
    draw(td / 'front.png', (700, 500), front)
    draw(td / 'back.png', (700, 500), front)
    draw(td / 'left.png', (700, 500), [('ellipse', (20, 20, 260, 230)), ('ellipse', (130, 220, 520, 430)), ('rectangle', (130, 120, 240, 330)),
                                       ('polygon', [(480, 280), (680, 350), (480, 370)]), ('rectangle', (160, 330, 230, 480)), ('rectangle', (420, 330, 490, 480)),
                                       ('polygon', [(270, 300), (280, 145), (430, 200), (400, 290)])])
    top = [(420, 270), (690, 400), (600, 420), (430, 400)]
    draw(td / 'top.png', (700, 700), [('ellipse', (250, 130, 450, 520)), ('ellipse', (220, 20, 480, 260)), ('polygon', [(300, 480), (350, 680), (400, 480)]),
                                      ('polygon', top), ('polygon', [(700 - x, y) for x, y in top])])


def outer_bones(glb, part=0.3):
    """the bones that the skin beyond `part` of the span, on both sides, follows most: {name: how many points}"""
    doc, binc = B.read_glb(glb)
    names = [doc['nodes'][j].get('name') for j in doc['skins'][0]['joints']]
    ps, js = [], []
    for m in doc['meshes']:
        for q in m['primitives']:
            a = q['attributes']
            j, w = (np.asarray(B.read_acc(doc, binc, a[k])) for k in ('JOINTS_0', 'WEIGHTS_0'))
            ps.append(np.asarray(B.read_acc(doc, binc, a['POSITION']), float))
            js.append(j[np.arange(len(j)), w.argmax(1)].astype(int))
    p, j = np.concatenate(ps), np.concatenate(js)
    u, n = np.unique(j[np.abs(p[:, 2]) > part * np.ptp(p[:, 2])], return_counts=True)
    return {names[a]: int(b) for a, b in zip(u, n)}


class Wings(unittest.TestCase):
    def test_a_chubby_dragons_wings_are_joined_and_follow_their_bones(self):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists() or not (Path(exe).parent / f'sculpta{S.EXE}').exists():
            self.skipTest('no sheet3d with its engines')
        with tempfile.TemporaryDirectory() as t:
            td = Path(t)
            dragon(td)
            cmd = [str(exe), 'build', '--character', '--kind', 'quadruped', '--height', '0.9', '--detail', '0.5', '--out', str(td / 'out')]
            for v in ('front', 'back', 'left', 'top'):
                cmd += [f'--{v}', str(td / f'{v}.png')]
            r = sp.run(cmd, capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
            self.assertIn('pieces=1', (td / 'out' / 'report.txt').read_text(encoding='utf-8'))
            got = outer_bones(td / 'out' / 'model.glb')
            self.assertTrue(got and all(k.startswith('wing_') for k in got), got)

    def test_wings_reach_their_tips_and_have_bones(self):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists() or not (Path(exe).parent / f'sculpta{S.EXE}').exists():
            self.skipTest('no sheet3d with its engines')
        with tempfile.TemporaryDirectory() as t:
            td = Path(t)
            bird(td)
            cmd = [str(exe), 'build', '--character', '--kind', 'biped', '--height', '0.4', '--detail', '0.4', '--out', str(td / 'out')]
            for v in ('front', 'back', 'left', 'top'):
                cmd += [f'--{v}', str(td / f'{v}.png')]
            r = sp.run(cmd, capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
            doc, binc = B.read_glb(td / 'out' / 'model.glb')
            p = np.concatenate([np.asarray(B.read_acc(doc, binc, q['attributes']['POSITION']), float) for m in doc['meshes'] for q in m['primitives']])
            span = np.ptp(p, axis=0)
            self.assertGreater(span[2], 0.95 * 800 / 200 * 0.4)                 # the wings go all the way out
            outer = p[np.abs(p[:, 2]) > 0.3 * span[2]]
            self.assertGreater(np.ptp(outer[:, 0]), 0.1)                        # and are sheets, not sticks
            names = {n.get('name') for n in doc['nodes']}
            self.assertTrue({'wing_1_l', 'wing_4_r', 'leg_1_l', 'leg_1_r'} <= names, names)
            self.assertFalse([n for n in names if n and n.startswith(('fleg', 'hleg'))])


class Match(unittest.TestCase):
    def test_same_picture_scores_full_and_a_lost_part_costs_its_area(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t)
            draw(td / 'a.png', (400, 400), [('rectangle', (100, 100, 300, 300)), ('rectangle', (180, 78, 200, 100))])
            draw(td / 'b.png', (700, 700), [('rectangle', (250, 300, 450, 500))])       # moved, and without the horn
            draw(td / 'c.png', (400, 400), [('rectangle', (100, 100, 300, 300))], fill=(40, 60, 200))
            a, b, c = (M.subject(td / f'{k}.png') for k in 'abc')
            same = M.compare(a, a)
            self.assertGreater(same['outline'], 99)
            self.assertGreater(same['colour'], 99)
            self.assertAlmostEqual(M.compare(a, b)['outline'], 99, delta=2)
            self.assertLess(M.compare(b, c)['colour'], 5)


class Sheet(unittest.TestCase):
    def test_cells_are_cut_along_the_lines(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t)
            shapes = [('rectangle', (0, y - 1, 900, y + 1)) for y in (310, 600)] + [('rectangle', (x - 1, 0, x + 1, 900)) for x in (290, 600)]
            shapes += [('ellipse', (c * 300 + 100, r * 300 + 100, c * 300 + 100 + 10 * (r * 3 + c + 1), r * 300 + 200)) for r in range(3) for c in range(3)]
            draw(td / 's.png', (900, 900), shapes, fill=(0, 0, 0))
            self.assertEqual(P.cut(td / 's.png', td / 'o'), [])
            wide = [int((np.asarray(Image.open(td / 'o' / f'{v}.jpg').convert('L')) < 128).any(0).sum()) for v in P.VIEWS]
            for i, w in enumerate(wide):
                self.assertAlmostEqual(w, 10 * (i + 1), delta=3)

    def test_a_frame_round_the_whole_sheet_stays_out_of_the_cells(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t)
            shapes = [('rectangle', (12, y - 1, 888, y + 1)) for y in (12, 304, 596, 888)] + [('rectangle', (x - 1, 12, x + 1, 888)) for x in (12, 304, 596, 888)]
            shapes += [('ellipse', (c * 292 + 120, r * 292 + 100, c * 292 + 200, r * 292 + 220)) for r in range(3) for c in range(3)]
            draw(td / 's.png', (900, 900), shapes, fill=(0, 0, 0))
            self.assertEqual(P.cut(td / 's.png', td / 'o'), [])
            for v in P.VIEWS:
                dark = np.asarray(Image.open(td / 'o' / f'{v}.jpg').convert('L')) < 128
                self.assertAlmostEqual(int(dark.any(0).sum()), 80, delta=3, msg=v)

    def test_the_prompt_asks_for_nine_views_and_keeps_the_rules(self):
        for prop in (False, True):
            t = P.sheet_prompt('a test thing', prop=prop)
            self.assertIn('a test thing', t)
            self.assertIn('9. TOP', t)
            self.assertNotIn('One view only', t)
            self.assertNotIn('[', t)

    def test_each_kind_has_its_own_words(self):
        seen = set()
        for kind in P.BUILD:
            prop = kind == 'prop'
            t = P.sheet_prompt('a test thing', prop=prop, kind=kind)
            pose, rules, views = P.words(kind)
            self.assertTrue(rules or views, kind)
            self.assertEqual(bool(pose), not prop, kind)
            for x in [pose, *rules, *views.values()]:
                self.assertIn(x, t)
            self.assertEqual(len(re.findall(r'(?m)^5\. ', t.split('The cells')[0])), 1, kind)
            rule_numbers = [int(n) for n in re.findall(r'(?m)^(\d+)\. ', t.split('The picture is a square sheet')[0])]
            self.assertEqual(rule_numbers, list(range(1, len(rule_numbers) + 1)), kind)
            seen.add(t)
            if not prop:
                self.assertNotIn('Four legs: standing', t)        # the general pose is gone, only this kind's is left
        self.assertEqual(len(seen), len(P.BUILD))

    def test_the_build_command_takes_the_pictures_that_help(self):
        self.assertIn('--angled "D/a-45.jpg:-45"', P.build_command('four_legs', 'D'))
        self.assertNotIn('--angled', P.build_command('two_legs_tail', 'D'))
        self.assertIn('--top "D/top.jpg"', P.build_command('bird', 'D'))
        self.assertIn('--kind legless', P.build_command('snake', 'D'))
        self.assertIn('--kind many-legs', P.build_command('many_legs', 'D'))
        self.assertIn('--angled "D/a135.jpg:135"', P.build_command('tentacles', 'D'))

    def test_without_a_kind_the_prompt_is_the_old_one(self):
        for d in sorted((HERE.parent / 'samples' / 'sheet3d').glob('*/pictures')):
            about = json.loads((d / 'about.json').read_text(encoding='utf-8'))
            if not about.get('kind'):
                self.assertEqual(P.sheet_prompt(**about), (d / 'prompt.txt').read_text(encoding='utf-8'), d.parent.name)


if __name__ == '__main__':
    unittest.main()
