"""Row 15b-16, rounds 34 and 35: five places where a standing character showed a step, a slab, a spike or a wrong colour.

- the chest beside the armpit: it got deeper within a few rows, because the arms counted as part of its width there;
- a hand with a thumb on a thick arm (a mitten; no built fingers): it ended like a torn cuff where the thumb parts;
- a tail that hangs behind the legs: it was a slab as wide as both legs;
- built hands: they took the colour of the palm in the shade of the front picture, and ended in a hard edge at the wrist;
- a flat shoe: the foot bone stood out of its top like a spike, and out of its tip as a stub.
Uses the drawn person of test_armpit and sheet3d with its engines (about 20 s; skipped without them).

Run: <venv python> -m unittest tests.test_body_parts
"""
import re, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_armpit as A  # noqa: E402

PX = A.HEIGHT / 400              # metres in one px of the pictures; the feet stand at y = 420
FORK = 290                       # px from the top: where the thumb parts from the fingers


def mirrored(box):
    return [(400 - x, y) for x, y in box]


def add(path, shapes, colour=A.CLOTH):
    im = Image.open(path)
    d = ImageDraw.Draw(im)
    for box in shapes:
        d.polygon(box, fill=colour)
    im.save(path)


def model(td, *more):
    script, _ = A.build(td, '--detail', '1', *more)
    p = A.positions(td / 'out' / 'model.glb')
    # px: forward, from the middle to the character's side, down from the top of the picture
    return np.stack([p[:, 0] / PX, p[:, 2] / PX, 420 - (p[:, 1] - p[:, 1].min()) / PX], 1), script


def depths(p, across, rows, half=4):
    """front to back in px, row by row, of a strip `across` px from the middle"""
    on = abs(p[:, 1] - across) < half
    got = [p[on & (abs(p[:, 2] - y) < 2), 0] for y in rows]
    return np.array([np.ptp(r) if len(r) > 3 else np.nan for r in got])


class T(unittest.TestCase):
    def test_chest_beside_the_armpit(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90); p, _ = model(td)
        for side in (1, -1):
            d = depths(p, side * 42, range(A.ARMPIT - 20, A.ARMPIT + 24, 4))
            self.assertFalse(np.isnan(d).any(), d)
            self.assertLess(abs(d[2:] - d[:-2]).max(), 6, d)

    def test_hand_with_a_thumb_has_no_cuff(self):
        palm = [(57, 235), (85, 250), (92, FORK), (40, FORK), (44, 255)]
        fingers, thumb = [(40, FORK - 1), (64, FORK - 1), (58, 335), (40, 335)], [(76, FORK - 1), (92, FORK - 1), (92, 315), (80, 315)]
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            for v in ('front', 'back'):
                add(td / f'{v}.png', [f(b) for b in (palm, fingers, thumb) for f in (list, mirrored)])
            p, script = model(td)
        self.assertNotIn('hand_l = ', script, 'a thick arm keeps the hand of the pictures')
        for side in (1, -1):
            d = depths(p, side * (200 - 52), range(FORK - 20, FORK + 24, 4))
            self.assertFalse(np.isnan(d).any(), d)
            self.assertLess(abs(np.diff(d)).max(), 6, d)

    def test_tail_behind_the_legs_is_as_narrow_as_in_the_front_picture(self):
        gap, tail = [(186, 262), (214, 262), (214, 425), (186, 425)], [(195, 245), (205, 245), (205, 380), (195, 380)]
        side = [(238, 215), (262, 235), (262, 380), (252, 380), (252, 243), (238, 230)]
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            for v in ('front', 'back'):
                add(td / f'{v}.png', [gap], (255, 255, 255)); add(td / f'{v}.png', [tail])
            add(td / 'left.png', [side])
            p, _ = model(td)
        legs = p[(p[:, 2] > 395), 0]
        for y in (290, 320, 350):
            row = p[abs(p[:, 2] - y) < 3]
            behind = row[row[:, 0] < legs.min() - 10]
            self.assertGreater(len(behind), 5, 'the tail is there')
            self.assertLess(np.ptp(behind[:, 1]), 16, y)
            self.assertGreater(np.ptp(behind[:, 1]), 5, y)

    def test_hands_take_the_colour_that_is_not_in_shade(self):
        dark, light, fur = (95, 65, 52), (205, 160, 140), (200, 170, 120)
        # thin arms, so the hands are built; the cloth arms of the drawn person are painted over first
        old = [[(150, 98), (144, 155), (144, 260), (30, 260), (30, 98)]]
        arm = [(160, 102), (160, 122), (70, 250), (58, 243)]
        hand = [(58, 243), (70, 250), (50, 290), (40, 285)]
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            for v, colour in (('front', dark), ('back', light)):
                f = td / f'{v}.png'
                add(f, [g(b) for b in old for g in (list, mirrored)], (255, 255, 255))
                add(f, [arm, mirrored(arm)], fur); add(f, [hand, mirrored(hand)], colour)
            script, report = A.build(td, '--no-run')
        m = re.search(r'mat\("skin[^"]*", color=\(([^)]*)\)', script)
        self.assertTrue(m, script[-3000:])
        got = np.array([float(x) for x in m[1].split(',')])
        self.assertLess(abs(got - np.array(light) / 255).max(), 0.08, got)
        # the wrist starts in the arm's colour and runs into the hand's
        hand_l = script[script.index('hand_l = '):]
        first = re.search(r'color\(([^)]*)\)', hand_l[:hand_l.index('mat(')])
        self.assertTrue(first, hand_l[:1200])
        self.assertLess(abs(np.array([float(x) for x in first[1].split(',')]) - np.array(fur) / 255).max(), 0.08, first[1])

    def test_foot_bone_stays_inside_a_flat_shoe(self):
        tip, heel, top = 130, 225, 412                       # px in the side picture; the character looks to the left
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            add(td / 'left.png', [[(176, 400), (tip, top), (tip, 420), (heel, 420), (heel, 400)]])
            for v in ('front', 'back'):                      # turned out: wider on the outer side only
                shoe = [(135, 400), (192, 400), (192, 420), (135, 420)]
                add(td / f'{v}.png', [shoe, mirrored(shoe)])
            p, script = model(td)
        u = (tip + 245) / 2 - p[:, 0]                        # the side picture's px; the chest ends at 245
        front = (u < 170) & (p[:, 2] > 330)
        self.assertGreater(front.sum(), 50, 'the shoe is there')
        above = (top - (u - tip) * 12 / 46) - p[:, 2]        # how far a point is over the shoe's outline
        self.assertLess(above[front].max(), 2.5)
        self.assertGreater(u[p[:, 2] > 330].min(), tip - 1.5)
        leg = next(l for l in script.splitlines() if 'name="leg_l"' in l)
        ball = [float(x) / PX for x in re.findall(r'\(([^()]*)\)', leg)[-1].split(',')]
        self.assertAlmostEqual(ball[1], 200 - (135 + 192) / 2, delta=2)
        self.assertLess(ball[2] + ball[3], 14, 'below the top of the shoe')


if __name__ == '__main__':
    unittest.main()
