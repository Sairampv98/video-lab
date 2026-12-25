"""Row 15b-16, round 61: the skull under the hair, and the hair as a piece of its own (sheet3d/src/skull.rs).

The pictures show one outline round head and hair. A face between long hair came out as wide as the hair, and there was
no head under it that the hair could move over. Now hair is told from skin by its colour, the body ends in a skull, and
the hair is a node "hair" beside it:
- long hair: the jaw is as wide as the face in the picture, not as the hair; the outline round both stays as drawn;
- long hair that lies flat on the back, where no outline shows it, goes on as far as its colour in the picture from behind;
- short hair, a beard and a dark collar: the beard and the collar have the hair's colour but are not hair;
- a line round the drawing: it is as dark as the hair, and made a man with short hair one with hair to his hips;
- the hair covers the skull from above and from behind, and takes no skin colour from the picture;
- a head in one colour (a dummy, an animal's fur) and --one-piece-hair: no hair, one piece as before.
Uses the drawn person of test_armpit and sheet3d with its engines (about 25 s; skipped without them).

Run: <venv python> -m unittest tests.test_hair
"""
import re, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'tools'))
import bones as BN  # noqa: E402
import test_armpit as A  # noqa: E402
from test_body_parts import mesh  # noqa: E402

PX = A.HEIGHT / 400              # metres in one px of the pictures; the feet stand at y = 420
SKIN, HAIR = (235, 180, 140), (80, 50, 35)


def person(td, long, collar=False, line=False):
    """The drawn person with a face 50 px wide, a chin at y = 92 and dark eyes. Long hair hangs 90 px wide to y = 130;
    short hair ends at y = 72 at the back and goes with a beard."""
    for name in ('front', 'back', 'left'):
        im = Image.open(td / f'{name}.png'); d = ImageDraw.Draw(im)
        d.rectangle((100, 0, 300, 99), fill='white')
        side = name == 'left'
        # the head: 50 wide, 66 deep, from the crown at 20 to the chin at 92, and a neck
        neck = (186, 80, 222, 112) if side else (186, 80, 214, 112)
        if long:
            hair = [(178, 20, 246, 90), (205, 55, 246, 130)] if side else [(155, 20, 245, 110), (155, 65, 245, 130)]
        else:
            hair = [(170, 20, 238, 84)] if side else [(172, 20, 228, 80)]
        if not side:
            d.rectangle(neck, fill=SKIN)
        for i, box in enumerate(hair):
            (d.ellipse if i == 0 else d.rectangle)(box, fill=HAIR)
        if side:
            d.rectangle(neck if not long else (186, 80, 212, 112), fill=SKIN)
            d.polygon([(172, 40), (204, 40), (204, 84), (190, 92), (172, 92)], fill=SKIN)
            d.ellipse((176, 54, 181, 58), fill=(20, 15, 15))
            if not long:
                d.polygon([(172, 76), (198, 72), (198, 84), (190, 92), (172, 92)], fill=HAIR)
        elif name == 'front':
            if long:                                      # between the strands: the neck and the shirt
                d.rectangle((186, 88, 214, 104), fill=SKIN); d.rectangle((180, 104, 220, 131), fill=A.CLOTH)
            d.polygon([(175, 40), (225, 40), (225, 74), (212, 92), (188, 92), (175, 74)], fill=SKIN)
            for x in (185, 209):
                d.ellipse((x, 53, x + 6, 59), fill=(20, 15, 15))
            if not long:
                d.polygon([(178, 80), (222, 80), (212, 92), (188, 92)], fill=HAIR)
        elif not long:
            d.rectangle((186, 74, 214, 112), fill=SKIN)
        if collar:
            d.rectangle((176, 100, 226, 112) if side else (176, 100, 224, 112), fill=HAIR)
        if line:                                          # a dark line round the whole figure, 2 px wide
            a = np.array(im); on = np.abs(a.astype(int) - 255).sum(2) > 30; inner = on.copy()
            for _ in range(2):
                q = inner.copy()
                q[1:] &= inner[:-1]; q[:-1] &= inner[1:]; q[:, 1:] &= inner[:, :-1]; q[:, :-1] &= inner[:, 1:]
                inner = q
            a[on & ~inner] = HAIR; im = Image.fromarray(a)
        im.save(td / f'{name}.png')


def built(td, *more):
    """the nodes' points in px (x to the front, y across, z down the picture), the script and the report"""
    script, report = A.build(td, '--detail', '1', *more)
    doc, _ = A.B.read_glb(td / 'out' / 'model.glb')
    out = {}
    for n in doc['nodes']:
        if 'mesh' in n and n['name'] in ('body', 'hair'):
            out[n['name']] = mesh(td / 'out' / 'model.glb', doc['meshes'][n['mesh']]['name'])[0]
    low = min(v[:, 2].min() for v in out.values())
    return {k: np.c_[v[:, :2], 420 - (v[:, 2] - low)] for k, v in out.items()}, script, report


def across(v, y, half=2):
    q = v[abs(v[:, 2] - y) < half][:, 1]
    return np.ptp(q) if len(q) else 0.0


class T(unittest.TestCase):
    def test_a_face_between_long_hair_is_as_wide_as_the_face(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90); person(td, True)
            m, _, report = built(td)
        self.assertIn('hair', m, report[-1200:])
        body, hair = m['body'], m['hair']
        for y in (66, 74):
            self.assertAlmostEqual(across(body, y), 50, delta=7, msg=f'the face in row {y}; the hair is 90 px wide there')
            self.assertAlmostEqual(across(hair, y), 90, delta=5, msg=f'the hair in row {y}')
        self.assertLess(across(body, 96), 44, 'the neck between the hair')
        # a brown shirt is nearer to brown hair than skin is, but it is no hair
        self.assertAlmostEqual(across(hair, 120), 90, delta=8, msg='the strands on the shoulders')
        # the hair reaches as far down as drawn, and the skull stands under it
        self.assertAlmostEqual(hair[:, 2].max(), 130, delta=6)
        self.assertGreater(body[:, 2].min(), hair[:, 2].min() + 0.5, 'the hair covers the crown')

    def test_long_hair_goes_on_flat_on_the_back(self):
        """Below the place where hair leaves the side outline, only the picture from behind shows it. It was painted on the
        back there, and the hair ended in a square cut above it. A dress in the hair's colour tells nothing: as before."""
        for dress in (False, True):
            with self.subTest(dress=dress), tempfile.TemporaryDirectory() as t:
                td = Path(t); A.pictures(td, 90); person(td, True)
                back = Image.open(td / 'back.png'); d = ImageDraw.Draw(back)
                if dress:
                    a = np.array(back); on = np.abs(a.astype(int) - A.CLOTH).sum(2) < 40; a[on] = HAIR
                    back = Image.fromarray(a)
                else:
                    d.rectangle((165, 125, 235, 155), fill=HAIR); d.ellipse((165, 145, 235, 165), fill=HAIR)
                back.save(td / 'back.png')
                m, _, report = built(td)
                self.assertIn('hair', m, report[-1200:])
                hair, body = m['hair'], m['body']
                if dress:
                    self.assertAlmostEqual(hair[:, 2].max(), 130, delta=6)
                    continue
                self.assertAlmostEqual(hair[:, 2].max(), 165, delta=5, msg='the lower end of the hair')
                for y in (135, 142, 150):
                    # (at its sides it thins out into the round back)
                    self.assertAlmostEqual(across(hair, y), 70, delta=14, msg=f'the hair in row {y}')
                    # it lies on the back, not in it
                    mid = lambda v: v[(abs(v[:, 2] - y) < 2) & (abs(v[:, 1]) < 10)][:, 0].min()
                    self.assertLess(mid(hair), mid(body) - 0.8, f'the hair over the back in row {y}')

    def test_a_beard_a_dark_collar_and_a_drawn_line_are_not_hair(self):
        for collar, line in ((False, False), (True, True)):
            with self.subTest(collar=collar, line=line), tempfile.TemporaryDirectory() as t:
                td = Path(t); A.pictures(td, 90); person(td, False, collar, line)
                m, _, report = built(td)
                self.assertIn('hair', m, report[-1200:])
                v = m['hair']
                self.assertLess(v[:, 2].max(), 92, 'the hair ends at the nape, 74 to 84 px down')
                self.assertEqual(int(((v[:, 0] > 12) & (v[:, 2] > 70)).sum()), 0, 'no hair on the chin')

    def test_the_hair_covers_the_skull_and_has_no_skin_on_it(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90); person(td, True)
            m, _, _ = built(td)
            doc, binc = A.B.read_glb(td / 'out' / 'model.glb')
            i = next(n['mesh'] for n in doc['nodes'] if n.get('name') == 'hair')
            paint = np.asarray(A.B.read_acc(doc, binc, doc['meshes'][i]['primitives'][0]['attributes']['COLOR_0']), float)
        body, hair = m['body'], m['hair']
        # from above: over every bit of skull behind the forehead lies hair
        top = {}
        for x, y, z in hair:
            k = (int(x // 3), int(y // 3)); top[k] = min(top.get(k, 1e9), z)
        skull = body[(body[:, 2] < 40) & (body[:, 0] < 10)]
        bare = np.mean([top.get((int(x // 3), int(y // 3)), 1e9) > z + 0.3 for x, y, z in skull])
        self.assertLess(bare, 0.02, f'{100 * bare:.0f} % of the skull shows from above')
        got = 255 * paint[:, :3].clip(0, 1) ** (1 / 2.2)      # the points' colours are linear
        skin = np.abs(got - SKIN).sum(1) < np.abs(got - HAIR).sum(1)
        self.assertLess(skin.mean(), 0.01, f'{100 * skin.mean():.1f} % of the hair has the colour of skin')

    def test_long_hair_does_not_pull_neck_nose_and_eyes_down(self):
        """The hair hid the neck, so the head bone began at the shoulders. A chin that falls back from the lip made nose, lips and chin one bulge."""
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90); person(td, True)
            for name in ('front', 'left'):
                im = Image.open(td / f'{name}.png'); d = ImageDraw.Draw(im)
                if name == 'left':                       # the nose from 54 to 72, tip at 69; then back to the chin at 92
                    d.polygon([(163, 40), (172, 40), (172, 92), (163, 92)], fill='white')
                    d.polygon([(172, 54), (164, 69), (170, 72), (179, 92), (190, 92), (190, 54)], fill=SKIN)
                    d.polygon([(163, 93), (179, 93), (170, 72), (163, 71)], fill='white')
                    d.rectangle((163, 93, 197, 112), fill='white')            # the throat lies well behind the chin
                    d.rectangle((198, 90, 212, 112), fill=SKIN)
                else:
                    d.rectangle((192, 81, 208, 83), fill=(150, 60, 60))
                im.save(td / f'{name}.png')
            _, script, report = built(td)
            m = BN.Model(td / 'out' / 'model.glb')
            face, _ = BN.find_face(m)
        z = [float(x.split(',')[2]) for x in re.findall(r'chain\(\[\(([^)]*)\)[^\n]*name="head"', script)]
        self.assertAlmostEqual(420 - z[0] / PX, 92, delta=4, msg='the head bone starts at the chin')
        nose = re.search(r'a nose ([0-9.]+) cm long', report)
        self.assertLess(float(nose.group(1)) / 100 / PX, 24, 'the nose is 18 px long, to the chin it would be 38')
        self.assertAlmostEqual(420 - face['eye_y'] / PX, 56, delta=5)

    def test_a_bald_head_with_a_big_eye_has_no_hair(self):
        """the white of the eye differed from the back of the head, and the shaded skull was taken for hair"""
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90); person(td, False)
            for name in ('front', 'back', 'left'):
                a = np.array(Image.open(td / f'{name}.png')); on = (a == HAIR).all(2) | (a == SKIN).all(2); a[on] = SKIN
                shade = 1 - 0.12 * np.abs(np.sin(np.arange(len(a)) / 5))[:, None, None]      # light and shade on it
                a = np.where(on[:, :, None], a * shade, a).astype(np.uint8)
                im = Image.fromarray(a)
                d = ImageDraw.Draw(im)                                   # a high collar at the back of the neck
                d.rectangle((200, 74, 240, 112) if name == 'left' else (184, 94, 216, 112), fill=A.CLOTH)
                if name == 'front':
                    d.ellipse((180, 42, 220, 66), fill=(250, 250, 250)); d.ellipse((195, 49, 205, 59), fill=(20, 15, 15))
                im.save(td / f'{name}.png')
            self.assertNotIn('\nhair = ', A.build(td, '--no-run')[0])

    def test_one_colour_or_the_option_leaves_one_piece(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            script, _ = A.build(td, '--no-run')
            self.assertNotIn('\nhair = ', script)
            person(td, True)
            self.assertIn('\nhair = ', A.build(td, '--no-run')[0])
            self.assertNotIn('\nhair = ', A.build(td, '--no-run', '--one-piece-hair')[0])


if __name__ == '__main__':
    unittest.main()
