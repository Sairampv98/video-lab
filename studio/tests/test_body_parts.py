"""Row 15b-16, rounds 34 to 54: twenty-one places where a standing character showed a step, a slab, a spike or a wrong colour.

- the chest beside the armpit: it got deeper within a few rows, because the arms counted as part of its width there;
- a hand with a thumb on a thick arm (a mitten; no built fingers): it ended like a torn cuff where the thumb parts;
- a tail that hangs behind the legs: it was a slab as wide as both legs;
- built hands: they took the colour of the palm in the shade of the front picture, and ended in a hard edge at the wrist;
- a flat shoe: the foot bone stood out of its top like a spike, and out of its tip as a stub;
- the trunk: a mane or a belt in the side picture, and a pocket in a 45 degree picture, cut level ledges across it;
- thick sleeves that meet the body low: the neck and the shoulders went down to there, and the arm bone's flesh was a
  string from the waist to the forearm;
- an arm behind the middle of the body: the end of its bone stayed in the middle and stood out of the forearm like a
  second thumb, and the joint with the built hand tore the skin above the wrist;
- the tip of long hair, hanging free beside the back: it was left as a loose slab when the hair above it was smoothed;
- a line drawing: the line round the figure came out as a dark band down the side of the arms;
- a picture on a white page: its outermost pixels are half white and made pale patches on the arms;
- a bright front picture and a dark back one: a hard, jagged change of light down the outside of the arms;
- the built hand's upper end: it lay on the arm like a tongue, and fur ended in a hard edge there.
- a drawn hand whose fingertips lean in, away from the end of the arm's line: it was cut thin like a thumb, or ended in
  a flat cut with a nub under it (round 42).
- the neck: a notch a few rows tall in the 45 degree pictures cut a groove round it, above the trunk's top (round 43).
- the neck's sides: they were cut off flat, with level stripes, because its round section was wider than the outline (round 52).
- the chin: it was as wide as the neck, with a level ledge under it from one side to the other (round 52).
- the arms: they hung at the body's middle when the angled pictures disagree, though the side picture shows them (round 53).
- the side of the head: the hairline was painted twice, once from the front picture and once from the side one (round 54).
- an open coat that hangs below the crotch: the front picture shows its back between the legs, so the gap there was a
  solid slab painted as cloth (round 47).
Uses the drawn person of test_armpit and sheet3d with its engines (about 20 s; skipped without them).

Run: <venv python> -m unittest tests.test_body_parts
"""
import io
import re, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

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


def long_neck(td, chin):
    """The drawn person with a neck that shows, 40 px wide and 32 deep; with `chin` a face that stands out in front of it."""
    A.pictures(td, 90)
    for name, neck, x in (('front', (180, 60, 220, 112), 0), ('back', (180, 60, 220, 112), 0), ('left', (184, 60, 216, 112), 5)):
        im = Image.open(td / f'{name}.png')
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 400, 99), fill='white')
        d.rectangle(neck, fill=A.CLOTH)
        d.ellipse((168 - x, 20, 232 + x, 82), fill=A.CLOTH)
        if chin and name == 'left':
            d.rectangle((163, 50, 200, 82), fill=A.CLOTH)       # the left picture's front is on its left
        im.save(td / f'{name}.png')


def slim_arms(td, back):
    """A person with thin arms that hang `back` px behind the middle of the body at the hand, seen from eight sides."""
    parts = []                                               # (forward, side, down) of both ends, half the width
    for s in (1, -1):
        elbow = (-back / 2, 95 * s, 185)
        parts += [((0, 40 * s, 112), elbow, 8), (elbow, (-back, 140 * s, 255), 7), ((0, 28 * s, 240), (0, 28 * s, 412), 20)]
    more = ['--right', str(td / 'right.png')]
    for name, deg in (('front', 0), ('back', 180), ('left', 90), ('right', -90), ('a45', 45), ('a-45', -45), ('a135', 135), ('a-135', -135)):
        c, n = np.cos(np.radians(deg)), np.sin(np.radians(deg))
        at = lambda q: 200 + q[1] * c - q[0] * n
        half = np.hypot(50 * c, 36 * n)
        shapes = [('rounded_rectangle', (200 - half, 98, 200 + half, 255)), ('rectangle', (188, 80, 212, 110)), ('ellipse', (168, 20, 232, 92))]
        A.draw(td / f'{name}.png', (400, 440), shapes)
        im = Image.open(td / f'{name}.png')
        d = ImageDraw.Draw(im)
        for a, b, w in parts:
            d.line([(at(a), a[2]), (at(b), b[2])], fill=A.CLOTH, width=2 * w)
            for q in (a, b):
                d.ellipse((at(q) - w, q[2] - w, at(q) + w, q[2] + w), fill=A.CLOTH)
        im.save(td / f'{name}.png')
        if name[0] == 'a':
            more += ['--angled', f"{td / f'{name}.png'}:{deg}"]
    return more


def sharp_edges(glb, side):
    """Of 1000 edges on the forearm of the body, those where the surface turns by more than 50 degrees."""
    doc, binc = A.B.read_glb(glb)
    prims = [q for m in doc['meshes'] for q in m['primitives']]
    q = max(prims, key=lambda q: doc['accessors'][q['indices']]['count'])
    v = np.asarray(A.B.read_acc(doc, binc, q['attributes']['POSITION']), float) / PX
    f = np.asarray(A.B.read_acc(doc, binc, q['indices'])).reshape(-1, 3)
    _, i, j = np.unique((v * 100).round().astype(np.int64), axis=0, return_index=True, return_inverse=True)
    v, f = v[i], j.ravel()[f]
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    face = np.tile(np.arange(len(f)), 3)
    o = np.lexsort((e[:, 1], e[:, 0]))
    e, face = e[o], face[o]
    m = np.flatnonzero((e[1:] == e[:-1]).all(1))
    mid = v[e[m]].mean(1)
    on = (side * mid[:, 2] > 85) & (side * mid[:, 2] < 125) & (mid[:, 1] - v[:, 1].min() > 165)
    turned = (n[face[m]] * n[face[m + 1]]).sum(1) < np.cos(np.radians(50))
    return 1000 * (on & turned).sum() / on.sum()


def wrist(td):
    """The left wrist and the way up the arm, in px (to the side, up from the feet), from the script."""
    text = (td / 'out' / 'model.sculpta').read_text(encoding='utf-8')
    line = next(l for l in text.splitlines() if 'name="hand_l"' in l and 'chain' in l)
    y, z = [float(q) / PX for q in re.search(r'\(-?[\d.]+, (-?[\d.]+), (-?[\d.]+), ', line).groups()]
    return np.array([y, z]), np.array([-45, 70]) / np.hypot(45, 70)


def mesh(glb, name):
    """Vertices in px (forward, to the side, up), triangles, texture places and the texture of one mesh."""
    doc, binc = A.B.read_glb(glb)
    q = next(m for m in doc['meshes'] if m.get('name') == name)['primitives'][0]
    v = np.asarray(A.B.read_acc(doc, binc, q['attributes']['POSITION']), float)[:, [0, 2, 1]] * (1, -1, 1) / PX
    f = np.asarray(A.B.read_acc(doc, binc, q['indices'])).reshape(-1, 3)
    if 'TEXCOORD_0' not in q['attributes']:
        return v, f, None, None
    view = doc['bufferViews'][doc['images'][0]['bufferView']]
    at = view.get('byteOffset', 0)
    image = np.array(Image.open(io.BytesIO(bytes(binc[at:at + view['byteLength']]))).convert('RGB')).astype(float)
    return v, f, np.asarray(A.B.read_acc(doc, binc, q['attributes']['TEXCOORD_0']), float), image


def arm_seams(glb):
    """The colours (0 to 255) on both sides of every edge on the lower arms where two pictures meet."""
    doc, binc = A.B.read_glb(glb)
    prims = [q for m in doc['meshes'] for q in m['primitives']]
    q = max(prims, key=lambda q: doc['accessors'][q['indices']]['count'])
    v = np.asarray(A.B.read_acc(doc, binc, q['attributes']['POSITION']), float) / PX
    uv = np.asarray(A.B.read_acc(doc, binc, q['attributes']['TEXCOORD_0']), float)
    f = np.asarray(A.B.read_acc(doc, binc, q['indices'])).reshape(-1, 3)
    view = doc['bufferViews'][doc['images'][0]['bufferView']]
    at = view.get('byteOffset', 0)
    image = np.array(Image.open(io.BytesIO(bytes(binc[at:at + view['byteLength']]))).convert('RGB')).astype(float)
    _, same = np.unique((v * 100).round().astype(np.int64), axis=0, return_inverse=True)
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    turned = same.ravel()[e[:, 0]] > same.ravel()[e[:, 1]]
    e[turned] = e[turned][:, ::-1]
    g = same.ravel()[e]
    o = np.lexsort((g[:, 1], g[:, 0]))
    e, g = e[o], g[o]
    m = np.flatnonzero((g[1:] == g[:-1]).all(1))
    a, b = e[m], e[m + 1]
    mid = v[a].mean(1)
    down = v[:, 1].max() - mid[:, 1]
    on = (np.abs(uv[a] - uv[b]).max((1, 2)) > 1e-6) & (np.abs(mid[:, 2]) > 75) & (down > 130) & (down < 200)

    def colour(k):
        x, y = (uv[k].mean(1) * [image.shape[1], image.shape[0]]).astype(int).T
        return image[y.clip(0, image.shape[0] - 1), x.clip(0, image.shape[1] - 1)]
    return colour(a[on]), colour(b[on])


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

    def test_a_hanging_tail_begins_at_the_waist_and_has_bones(self):
        """A lion that stands like a man: above the place where the tail hangs free, tail and body are one outline from the
        side. The whole seat was pushed out to the tail's back there, and the tail had no bones."""
        gap, tail = [(186, 280), (214, 280), (214, 425), (186, 425)], [(195, 245), (205, 245), (205, 380), (195, 380)]
        seat, side = [(200, 240), (245, 240), (245, 276), (200, 276)], [(243, 198), (258, 225), (258, 380), (248, 380), (248, 260), (243, 250)]
        got = {}
        for name in ('tail', 'none'):
            with tempfile.TemporaryDirectory() as t:
                td = Path(t); A.pictures(td, 90)
                for v in ('front', 'back'):
                    add(td / f'{v}.png', [gap], (255, 255, 255))
                    if name == 'tail':
                        add(td / f'{v}.png', [tail])
                add(td / 'left.png', [seat] + ([side] if name == 'tail' else []))
                p, script = model(td)
                doc, _ = A.B.read_glb(td / 'out' / 'model.glb')
                got[name] = p, script, {n.get('name') for n in doc['nodes']}
        p, script, names = got['tail']
        self.assertTrue({'tail_1', 'tail_2', 'tail_3', 'tail_4'} <= names, names)
        self.assertIn('pose("tail_side", tail_1=(10, 0, 0)', script)              # it swings sideways, and does not twist
        for y in (235, 250, 262, 300, 340):
            behind = p[(abs(p[:, 2] - y) < 3) & (p[:, 0] < p[:, 0].min() + 6)]
            self.assertGreater(len(behind), 3, (y, 'the tail is there'))
            self.assertLess(np.ptp(behind[:, 1]), 16, (y, 'it is as narrow as in the front picture'))
        self.assertFalse([n for n in got['none'][2] if n and n.startswith('tail')])
        self.assertNotIn('left_hull_mask.png) and added back as a tube', got['none'][1])

    def test_no_flap_between_the_legs_in_front_of_a_hanging_tail(self):
        """Legs that part slowly, like wide trousers: the front picture's strip of tail in the narrow slit met the legs' own
        depth from the side and stood as a flap between them, seen when the character walked."""
        gap, tail = [(194, 280), (206, 280), (222, 425), (178, 425)], [(195, 245), (205, 245), (205, 380), (195, 380)]
        seat, side = [(200, 240), (245, 240), (245, 276), (200, 276)], [(243, 198), (258, 225), (258, 380), (248, 380), (248, 260), (243, 250)]
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            for v in ('front', 'back'):
                add(td / f'{v}.png', [gap], (255, 255, 255)); add(td / f'{v}.png', [tail])
            add(td / 'left.png', [seat, side])
            p, _ = model(td)
        middle = p[(p[:, 2] > 284) & (p[:, 2] < 372) & (abs(p[:, 1]) < 7)]
        self.assertGreater(len(middle), 50, 'the tail is there')
        self.assertEqual(int((middle[:, 0] > p[:, 0].min() + 14).sum()), 0, 'and nothing in front of it')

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

    def test_a_mane_in_the_side_picture_is_no_ledge(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            add(td / 'left.png', [[(144, 125), (200, 125), (200, 200), (144, 200)]])       # 11 px out, ends at once
            p, _ = model(td)
        for across in (0, 20, 30):
            d = depths(p, across, range(170, 232, 3))
            self.assertFalse(np.isnan(d).any(), d)
            self.assertLess(abs(d[1:] - d[:-1]).max(), 3.5, (across, d))
            self.assertGreater(d[0] - d[-1], 5, 'the mane is still there')

    def test_a_pocket_in_a_45_degree_picture_is_no_ledge(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            more = []
            for deg in (45, -45, 135, -135):
                arm = [(200 + 0.707 * (x - 200), y) for x, y in [(250, 102), (255, A.ARMPIT), (315, 250), (343, 235), (275, 112)]]
                A.draw(td / f'a{deg}.png', (400, 440), [('ellipse', (167, 20, 233, 90)), ('rectangle', (188, 80, 212, 110)), ('rounded_rectangle', (150, 100, 250, 204)),
                       ('rectangle', (159, 200, 241, 212)), ('rectangle', (150, 212, 250, 250)), ('polygon', arm), ('polygon', mirrored(arm)),
                       ('rectangle', (156, 240, 198, 420)), ('rectangle', (202, 240, 244, 420))])
                more += ['--angled', f"{td / f'a{deg}.png'}:{deg}"]
            p, _ = model(td, *more)
        for across in (30, 36, -30, -36):
            d = depths(p, across, range(184, 236, 3))
            self.assertFalse(np.isnan(d).any(), d)
            self.assertLess(abs(d[1:] - d[:-1]).max(), 3.5, (across, d))

    def test_a_short_tail_stays_as_drawn(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            add(td / 'left.png', [[(230, 190), (268, 190), (268, 222), (230, 222)]])       # 23 px out of the back
            p, _ = model(td)
        d = depths(p, 0, range(170, 242, 3))
        self.assertGreater(np.nanmax(d) - np.nanmedian(d), 9, d)

    def test_thick_sleeves_leave_the_shoulders_where_they_are(self):
        low = 185                                            # px: the armpit, 59% of the height
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            for v in ('front', 'back'):
                sleeve = [(255, 104), (300, 165), (322, 215), (300, 225), (255, low)]
                add(td / f'{v}.png', [sleeve, mirrored(sleeve)])
            p, script = model(td)
        line = lambda name: next(l for l in script.splitlines() if f'name="{name}"' in l)
        z = lambda name: 420 - float(re.search(r'\(([^()]*)\)', line(name))[1].split(',')[2]) / PX
        self.assertLess(z('neck'), 125, 'the neck is under the head')
        self.assertLess(z('arm_l'), 155, 'the shoulder is above the armpit')
        for side in (1, -1):                                 # the open gap between the body and the arm
            y = side * p[:, 1]
            gap = (y > 60) & (y < 78) & (p[:, 2] > 212) & (p[:, 2] < 222)
            self.assertEqual(gap.sum(), 0, 'nothing hangs between the arm and the body')

    def test_arm_bone_and_wrist_stay_in_an_arm_that_hangs_back(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t)
            script, _ = A.build(td, '--detail', '1', *slim_arms(td, 12))
            sharp = [sharp_edges(td / 'out' / 'model.glb', side) for side in (1, -1)]
        self.assertIn('hand_l = ', script, 'the arms are thin enough for built hands')
        for side in 'lr':
            line = next(l for l in script.splitlines() if f'name="arm_{side}"' in l)
            end = float(re.findall(r'\((-?[\d.]+), ', line)[-1]) / PX
            self.assertLess(end, -5, 'the bone ends in the arm, not in front of it')
        self.assertLess(max(sharp), 7, sharp)

    def test_the_tip_of_long_hair_is_no_loose_slab(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            hair = [(200, 60), (263, 80), (263, 160), (200, 160)]
            tip = [(249, 158), (263, 158), (263, 170), (249, 170)]                         # 4 px free of the back
            add(td / 'left.png', [hair, tip])
            p, _ = model(td)
        d = depths(p, 0, range(130, 190, 4))
        self.assertFalse(np.isnan(d).any(), d)
        self.assertLess(abs(d[1:] - d[:-1]).max(), 7, d)

    def test_the_line_round_a_drawing_is_not_painted_on_the_arms(self):
        for inked in (True, False):
            with tempfile.TemporaryDirectory() as t:
                td = Path(t); A.pictures(td, 90)
                for v in ('front', 'back', 'left'):
                    im = Image.open(td / f'{v}.png').convert('L').resize((1200, 1320), Image.BICUBIC)
                    body = im.filter(ImageFilter.GaussianBlur(3)).point(lambda g: 255 * (g < 180))
                    on = np.array(body) > 0                                                # a round pen, 5 px wide
                    pen = [(i, j) for i in range(-5, 6) for j in range(-5, 6) if i * i + j * j <= 25]
                    inside = Image.fromarray(np.all([np.roll(on, q, (0, 1)) for q in pen], 0).astype(np.uint8) * 255)
                    out = Image.new('RGB', im.size, 'white')
                    out.paste((45, 20, 10) if inked else A.CLOTH, mask=body)
                    out.paste(A.CLOTH, mask=inside)
                    out.save(td / f'{v}.png')
                A.build(td, '--detail', '1')
                paint = np.array(Image.open(td / 'out' / 'front.png').convert('L')).astype(int)
                mask = np.array(Image.open(td / 'out' / 'front_mask.png').convert('L')) > 127
            cloth = np.median(paint[mask])
            self.assertLess((paint[mask] < 0.8 * cloth).mean(), 0.01, f'dark paint left at the edge (line drawn: {inked})')

    def test_the_side_picture_does_not_colour_an_arm_or_the_body_beside_it(self):
        """Four pictures only, so the points are coloured, not a texture. Where the side picture holds the bare arm elsewhere
        than the model does, or not at all, it painted a strip of shirt down the arm and a strip of skin down the shirt."""
        skin = (110, 190, 130)
        for shown in (True, False):
            with self.subTest(arm_in_the_side_picture=shown), tempfile.TemporaryDirectory() as t:
                td = Path(t); A.pictures(td, 90)
                for v in ('front', 'back', 'left'):
                    im = Image.open(td / f'{v}.png'); d = ImageDraw.Draw(im)
                    if v != 'left':
                        for s in (1, -1):
                            d.polygon([(200 + s * (x - 200), y) for x, y in ((250, 102), (255, A.ARMPIT), (315, 250), (343, 235), (275, 112))], fill=skin)
                    elif shown:
                        d.rectangle((162, 112, 186, 246), fill=skin)
                    im.resize((1200, 1320), Image.NEAREST).filter(ImageFilter.GaussianBlur(1.5)).save(td / f'{v}.png')    # a soft edge
                A.build(td, '--detail', '1')
                doc, binc = A.B.read_glb(td / 'out' / 'model.glb')
                q = max((q for m in doc['meshes'] for q in m['primitives']), key=lambda q: doc['accessors'][q['indices']]['count'])['attributes']
                v = np.asarray(A.B.read_acc(doc, binc, q['POSITION']), float)[:, [0, 2, 1]] / PX
                c = 255 * np.asarray(A.B.read_acc(doc, binc, q['COLOR_0']), float)[:, :3].clip(0, 1) ** (1 / 2.2)
                row = 420 - (v[:, 2] - v[:, 2].min()); at = row.astype(int).clip(0, 299)
                ends = np.zeros(300); np.maximum.at(ends, at, abs(v[:, 1]))
                bare = np.abs(c - skin).sum(1) < np.abs(c - A.CLOTH).sum(1)
                side = (row > 165) & (row < 232)
                arm, body = side & (abs(v[:, 1]) > ends[at] - 2), side & (abs(v[:, 1]) < 57)       # the arm's outer face; the shirt
                self.assertGreater(min(arm.sum(), body.sum()), 100)
                self.assertLess((~bare[arm]).mean(), 0.005, 'shirt on the arm')
                self.assertLess(bare[body].mean(), 0.005, 'skin on the shirt')

    def test_no_stripes_on_the_arms_and_no_line_across_the_thighs(self):
        """Four pictures with a grain, the side picture darker. An arm's outer side took each row from one point at the edge
        of the front picture, and the side picture set in below the hands from one row to the next."""
        rng = np.random.default_rng(1)
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            for v in ('front', 'back', 'left'):
                im = np.array(Image.open(td / f'{v}.png').resize((1200, 1320), Image.NEAREST)).astype(float)
                on = im.sum(2) < 600
                im[on] = im[on] * (0.6 if v == 'left' else 1) + rng.normal(0, 25, (1320, 1200, 1))[on]
                Image.fromarray(im.clip(0, 255).astype(np.uint8)).save(td / f'{v}.png')
            A.build(td, '--detail', '1')
            doc, binc = A.B.read_glb(td / 'out' / 'model.glb')
            q = max((q for m in doc['meshes'] for q in m['primitives']), key=lambda q: doc['accessors'][q['indices']]['count'])['attributes']
            v = np.asarray(A.B.read_acc(doc, binc, q['POSITION']), float)[:, [0, 2, 1]] / PX
            c = 255 * (np.asarray(A.B.read_acc(doc, binc, q['COLOR_0']), float)[:, :3].clip(0, 1) ** (1 / 2.2)).mean(1)
        row = 420 - (v[:, 2] - v[:, 2].min()); at = row.astype(int).clip(0, 419)
        ends = np.zeros(420); np.maximum.at(ends, at, abs(v[:, 1]))
        outer = abs(v[:, 1]) > ends[at] - 2
        rows = lambda on, a, b: np.array([c[on & (at == y)].mean() for y in range(a, b) if (on & (at == y)).any()])
        arm = rows(outer, 160, 230)
        thigh = rows(outer & (abs(v[:, 0]) < 15), 236, 330)
        self.assertGreater(len(arm), 50)
        self.assertLess(abs(np.diff(arm)).mean(), 1.2, 'stripes on the arm: 2.7 from row to row before, 0.5 now')
        step = max(abs(thigh[i + 4:i + 8].mean() - thigh[i:i + 4].mean()) for i in range(len(thigh) - 8))
        self.assertLess(step, 16, 'a level line across the thigh: 35 before, 7 now, of 42 between the pictures')

    def test_a_right_picture_that_is_turned_is_left_out(self):
        for turned in (True, False):
            with tempfile.TemporaryDirectory() as t:
                td = Path(t); A.pictures(td, 90)
                im = Image.open(td / 'left.png').transpose(Image.FLIP_LEFT_RIGHT)
                (Image.open(td / 'front.png') if turned else im).save(td / 'right.png')
                script, report = A.build(td, '--right', str(td / 'right.png'), '--no-run')
            self.assertEqual('one of them is turned' in report, turned, report[-1200:])

    def test_the_white_page_is_not_painted_on_the_arms(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            for v in ('front', 'back', 'left'):                                            # a soft edge, 3 px wide
                im = Image.open(td / f'{v}.png').resize((1200, 1320), Image.NEAREST)
                im.filter(ImageFilter.GaussianBlur(1.5)).save(td / f'{v}.png')
            A.build(td, '--detail', '1')
            paint = np.array(Image.open(td / 'out' / 'front.png').convert('L')).astype(int)
            mask = np.array(Image.open(td / 'out' / 'front_mask.png').convert('L')) > 127
        cloth = np.median(paint[mask])
        self.assertLess((paint[mask] > cloth + 25).mean(), 0.002, 'pale paint left at the edge')

    def test_a_dark_back_picture_meets_a_bright_front_picture(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t)
            more = slim_arms(td, 0)                                                        # 45 degree pictures: a texture
            for v in ('back', 'a135', 'a-135'):
                im = np.array(Image.open(td / f'{v}.png').convert('RGB')).astype(float)
                im[im.sum(2) < 600] *= 0.45
                Image.fromarray(im.astype(np.uint8)).save(td / f'{v}.png')
            A.build(td, '--detail', '1', *more)
            a, b = arm_seams(td / 'out' / 'model.glb')
        self.assertGreater(len(a), 50, 'the pictures meet on the arms')
        jump = np.abs(a - b).mean(1)
        whole = 0.55 * np.mean(A.CLOTH)                                                    # what the pictures differ by
        self.assertLess(jump.mean(), 0.4 * whole, 'the light changes slowly from one picture to the other')

    def test_the_built_hand_ends_in_a_ring_round_the_arm(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t)
            A.build(td, '--detail', '1', *slim_arms(td, 0))
            w, up = wrist(td)
            v = mesh(td / 'out' / 'model.glb', 'hand_l')[0]
        q = v[:, 1:] - w
        along, off = q @ up, np.abs(q @ (up[1], -up[0]))
        self.assertLess(along[off > 7].max(), 6, 'above the wrist the hand lies inside the arm (7 px thick)')

    def test_fur_runs_into_the_hand_and_a_sleeve_ends_there(self):
        fur = np.array(A.CLOTH, float)
        for hand, end in (((185, 130, 85), fur + 17.5), ((235, 205, 180), fur)):
            with self.subTest(hand=hand), tempfile.TemporaryDirectory() as t:
                td = Path(t)
                more = slim_arms(td, 0)
                for v in ('front', 'back'):
                    im = np.array(Image.open(td / f'{v}.png').convert('RGB'))
                    y, x = np.mgrid[:im.shape[0], :im.shape[1]]
                    im[(y > 222) & (np.abs(x - 200) > 80) & (im.sum(2) < 600)] = hand
                    Image.fromarray(im).save(td / f'{v}.png')
                A.build(td, '--detail', '1', *more)
                w, up = wrist(td)
                v, f, uv, image = mesh(td / 'out' / 'model.glb', 'body')
            q = v[f].mean(1)[:, 1:] - w
            on = (q @ up > 3) & (q @ up < 7) & (np.abs(q @ (up[1], -up[0])) < 9)
            self.assertGreater(on.sum(), 50, 'the arm just above the wrist')
            at = (uv[f[on]].mean(1) * (image.shape[1], image.shape[0])).astype(int)
            colour = np.median(image[at[:, 1], at[:, 0]], axis=0)
            self.assertLess(np.abs(colour - end).max(), 8, f'the arm ends in {colour}, not in {end}')

    def test_a_drawn_hand_that_leans_in_is_a_hand_with_round_fingertips(self):
        # a mitten on a thick arm that bends in toward the leg below the arm's end, with no thumb: the arm's line ends at
        # its outer edge, and the fingertips lie away from it
        hand = [(57, 235), (85, 250), (90, 300), (86, 325), (78, 335), (70, 330), (56, 300), (48, 262)]
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            for v in ('front', 'back'):
                add(td / f'{v}.png', [f(hand) for f in (list, mirrored)])
            p, script = model(td)
        self.assertNotIn('hand_l = ', script, 'a thick arm keeps the hand of the pictures')
        for side in (1, -1):
            h = p[(side * p[:, 1] > 105) & (p[:, 2] > 255)]
            d = {y: np.ptp(h[abs(h[:, 2] - y) < 1.5, 0]) for y in (300, 329)}
            self.assertGreater(d[300], 24, f'as deep as a palm, not as thin as a thumb: {d}')
            self.assertLess(d[329], 0.8 * d[300], f'the fingertips are round seen from the side: {d}')

    def test_a_notch_on_the_neck_in_the_45_degree_pictures_is_no_groove(self):
        neck = [('rectangle', (188, 80, 212, 93)), ('rectangle', (193, 93, 207, 97)), ('rectangle', (188, 97, 212, 110))]
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            more = []
            for deg in (45, -45, 135, -135):
                arm = [(200 + 0.707 * (x - 200), y) for x, y in [(250, 102), (255, A.ARMPIT), (315, 250), (343, 235), (275, 112)]]
                A.draw(td / f'a{deg}.png', (400, 440), [('ellipse', (167, 20, 233, 90))] + neck + [('rounded_rectangle', (150, 100, 250, 250)),
                       ('polygon', arm), ('polygon', mirrored(arm)), ('rectangle', (156, 240, 198, 420)), ('rectangle', (202, 240, 244, 420))])
                more += ['--angled', f"{td / f'a{deg}.png'}:{deg}"]
            p, _ = model(td, *more)

        def radius(y, deg):
            """from the neck's middle, toward `deg` (0 = forward), in px"""
            r = p[abs(p[:, 2] - y) < 0.7]
            r = r[np.hypot(r[:, 0], r[:, 1]) < 30] - [(r[:, 0].max() + r[:, 0].min()) / 2, 0, 0]
            a = np.degrees(np.arctan2(r[:, 1], r[:, 0])) % 360
            return np.hypot(r[:, 0], r[:, 1])[np.minimum(abs(a - deg), 360 - abs(a - deg)) < 16].max()
        for deg in (45, 135, 225, 315):
            notch = min(radius(y, deg) for y in range(93, 98))
            beside = min(radius(91, deg), radius(98, deg))
            self.assertGreater(notch, beside - 1, f'no groove at {deg} degrees: {notch:.1f} px against {beside:.1f} above and below')


    def test_the_neck_is_round_and_not_cut_flat_at_its_sides(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); long_neck(td, False)
            p, _ = model(td)
        flat = []
        for y in range(88, 95):
            q = p[abs(p[:, 2] - y) < 0.7]
            fwd, side = q[:, 0] - (q[:, 0].max() + q[:, 0].min()) / 2, abs(q[:, 1])
            flat.append(np.ptp(fwd[side > 0.96 * side.max()]) / np.ptp(fwd))
        # on an ellipse 0.28 of the depth lies that far out
        self.assertLess(np.median(flat), 0.42, f'share of the depth that is a flat side: {np.round(flat, 2)}')

    def test_the_jaw_rises_from_the_chin_to_both_sides(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); long_neck(td, True)
            p, _ = model(td)
        # the lowest place of what stands out in front of the neck
        out = p[(p[:, 0] > 21) & (p[:, 2] < 92) & (p[:, 2] > 60)]
        low = lambda lo, hi: out[(abs(out[:, 1]) >= lo) & (abs(out[:, 1]) < hi)][:, 2].max()
        middle, beside = low(0, 4), low(13, 17)
        self.assertGreater(middle, 78, 'the chin stays where the side picture has it')
        self.assertGreater(middle - beside, 2, f'no level ledge under the chin: {middle:.1f} px down in the middle, {beside:.1f} beside it')

    def test_ears_that_stand_up_keep_their_roots(self):
        # the neck is smoothed up to half way to the top of the head, and the ears' tips are not that top
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); long_neck(td, False)
            for name in ('front', 'back', 'left'):
                im = Image.open(td / f'{name}.png')
                big = Image.new('RGB', (400, 520), 'white'); big.paste(im, (0, 80)); d = ImageDraw.Draw(big)
                for x in ((192,) if name == 'left' else (168, 212)):
                    d.rounded_rectangle((x, 8, x + 20, 120), 8, fill=A.CLOTH)
                big.save(td / f'{name}.png')
            p, _ = model(td)
        # 492 px with the ears, built as tall as the 400 px of the others
        k = 400 / 492
        for y in (106, 110, 114, 118):      # the ears' roots, 64 px apart on the outside and the same on both sides
            q = p[abs(p[:, 2] - (420 - (500 - y) * k)) < 0.8][:, 1] / k
            self.assertLess(abs(q.max() + q.min()), 4, f'row {y}: {q.min():.1f} to {q.max():.1f}')
            self.assertGreater(np.ptp(q), 58, f'row {y}: {q.min():.1f} to {q.max():.1f}')

    def test_an_arm_hangs_where_its_colour_is_in_the_side_picture(self):
        # no pictures from part way round: only the sleeve's colour says how far back the arm hangs
        sleeve = (190, 70, 50)
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            for name in ('front', 'back'):
                add(td / f'{name}.png', [[(200 + s * (x - 200), y) for x, y in [(256, 112), (256, A.ARMPIT), (315, 250), (343, 235), (275, 112)]] for s in (1, -1)], sleeve)
            add(td / 'left.png', [[(196, 112), (232, 112), (232, 242), (196, 242)]], sleeve)        # its middle is 14 px behind the body's
            p, _ = model(td)
        for y in (190, 205, 220):
            q = p[(abs(p[:, 2] - y) < 2) & (abs(p[:, 1]) > 75)]
            for s in (1, -1):
                x = q[q[:, 1] * s > 0][:, 0]
                self.assertAlmostEqual((x.max() + x.min()) / 2, -14, delta=5, msg=f'row {y}, side {s}: the arm lies at {x.min():.1f} to {x.max():.1f}')

    def test_the_side_of_the_head_has_one_hairline(self):
        # The front picture's hairline lies further forward on the head than the side picture's: where the pictures met
        # at a fixed angle, hair, skin and hair again followed each other between the eye and the ear.
        skin, hair = (235, 180, 140), (80, 50, 35)
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); more = slim_arms(td, 0)
            # where the face begins and ends across each picture, in px; none on those from behind
            face = {'front': (180, 220), 'left': (150, 194), 'right': (206, 250), 'a45': (150, 206), 'a-45': (194, 250)}
            for name in ('front', 'back', 'left', 'right', 'a45', 'a-45', 'a135', 'a-135'):
                a = np.array(Image.open(td / f'{name}.png').convert('RGB'))
                y, x = np.mgrid[:a.shape[0], :a.shape[1]]
                head = (a.sum(2) < 600) & (y < 93)
                a[head] = hair
                lo, hi = face.get(name, (0, 0))
                a[head & (x >= lo) & (x < hi) & (y >= 36)] = skin
                Image.fromarray(a).save(td / f'{name}.png')
            A.build(td, '--detail', '1', *more)
            doc, _ = A.B.read_glb(td / 'out' / 'model.glb')
            name = max(doc['meshes'], key=lambda m: doc['accessors'][m['primitives'][0]['indices']]['count'])['name']
            v, f, uv, image = mesh(td / 'out' / 'model.glb', name)
        self.assertIsNotNone(image, 'the model has no texture')
        c, at = v[f].mean(1), (uv[f].mean(1) * [image.shape[1], image.shape[0]]).astype(int)
        got = image[at[:, 1].clip(0, image.shape[0] - 1), at[:, 0].clip(0, image.shape[1] - 1)]
        is_hair = np.abs(got - hair).sum(1) < np.abs(got - skin).sum(1)
        down = 20 + v[:, 2].max() - c[:, 2]
        turn = np.degrees(np.arctan2(c[:, 1], c[:, 0]))             # 0 in front, 90 at the ear
        for side in (1, -1):
            for row in (48, 56, 64):
                near = abs(down - row) < 4
                share = [is_hair[near & (side * turn >= d) & (side * turn < d + 8)] for d in range(0, 144, 8)]
                line = ''.join('?' if not len(q) else 'H' if q.mean() > 0.5 else 's' for q in share)
                self.assertRegex(line, '^s+H+$', f'row {row}, side {side}: s is skin and H hair, from the nose to the back')

    def test_an_open_coat_leaves_the_gap_between_the_legs_open_in_front(self):
        coat, legs = (175, 195, 220), (45, 45, 55)

        def dress(td, opened):
            A.pictures(td, 90)
            r = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            if opened:
                add(td / 'front.png', [r(140, 100, 170, 330), r(230, 100, 260, 330), r(192, 240, 208, 330)], coat)
                add(td / 'front.png', [r(150, 240, 192, 420), r(208, 240, 250, 420)], legs)
            else:
                add(td / 'front.png', [r(150, 240, 250, 420)], legs)
                add(td / 'front.png', [r(140, 100, 260, 330)], coat)
            add(td / 'back.png', [r(150, 240, 250, 420)], legs)
            add(td / 'back.png', [r(140, 100, 260, 330)], coat)
            add(td / 'left.png', [r(175, 240, 225, 420)], legs)
            add(td / 'left.png', [r(155, 100, 245, 330)], coat)
        rows = range(262, 322, 6)
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); dress(td, True)
            p, script = model(td)
        self.assertIn('the open coat', script)
        gap, leg = np.nanmedian(depths(p, 0, rows, 3)), np.nanmedian(depths(p, 21, rows))
        self.assertLess(gap, 0.35 * leg, f'between the legs only a thin sheet is left: {gap:.1f} px deep against {leg:.1f} px for a leg')
        back = [p[(abs(p[:, 1]) < 3) & (abs(p[:, 2] - y) < 2), 0] for y in rows]
        self.assertTrue(all(len(b) > 3 for b in back), 'the coat behind the legs is still there')
        legs_back = p[(abs(p[:, 1] - 21) < 4) & (abs(p[:, 2] - 290) < 2), 0].min()
        self.assertLess(np.median([b.max() for b in back]), legs_back + 0.5 * leg, 'the sheet is at the back, behind the legs')
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); dress(td, False)
            script, _ = A.build(td, '--detail', '1')
        self.assertNotIn('the open coat', script, 'a closed coat shows no legs in front: nothing is cut')


    def slit(self, front):
        """Builds the drawn person with 45 degree pictures whose legs enclose a narrow slit, its edges softened as by a
        JPEG; `front` changes the front and back pictures first. Returns the notes of the report."""
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90)
            for v in ('front', 'back'):
                front(td / f'{v}.png')
            more = []
            for deg in (45, -45):
                p = td / f'a{deg}.png'
                A.draw(p, (400, 440), [('ellipse', (166, 20, 234, 90)), ('rectangle', (188, 80, 212, 110)), ('rounded_rectangle', (150, 100, 250, 250)),
                                       ('polygon', [(155, 102), (150, 150), (115, 250), (95, 238), (135, 112)]), ('polygon', [(245, 102), (250, 150), (285, 250), (305, 238), (265, 112)]),
                                       ('rectangle', (155, 240, 245, 420))])
                im = np.asarray(Image.open(p)).copy()
                # 12 px wide, from the crotch to the shoes: white in the middle only, up to 7 off at its edges
                for k, off in enumerate((4, 4, 4, 3, 2, 0, 0, 2, 3, 4, 4, 4)):
                    im[262:396, 194 + k] = 255 - off
                Image.fromarray(im).save(p); more += ['--angled', f'{p}:{deg}']
            return A.build(td, '--detail', '1', *more)[1]

    def test_a_narrow_slit_between_the_legs_is_opened_in_a_45_degree_picture(self):
        opened = [n for n in self.slit(lambda p: None).splitlines() if 'between the legs was opened' in n]
        self.assertEqual(len(opened), 1, 'the paper between the legs became a white slab')
        self.assertIn('45\u00b0', opened[0]); self.assertIn('-45\u00b0', opened[0])

    def test_a_white_stripe_on_closed_clothes_is_not_opened(self):
        # the front picture shows no space between the legs, so the stripe is cloth
        self.assertNotIn('between the legs was opened', self.slit(lambda p: add(p, [[(150, 240), (250, 240), (250, 420), (150, 420)]])))


if __name__ == '__main__':
    unittest.main()
