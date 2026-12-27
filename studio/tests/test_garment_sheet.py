"""tools/garment_sheet.py: painted clothes as a light sheet of cloth.

A made-up figure is built here: a body of tubes on a skeleton, a skirt that is closed underneath (as a garment cut from a closed
shell is), and a shirt whose short sleeves are one piece with the body where the arms touch it. Both are dense, as painted
garments are. Run: <venv python> -m unittest tests.test_garment_sheet
"""
import io, json, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import garment_sheet as GS  # noqa: E402
from layers import acc_read, acc_add  # noqa: E402
from rig_clips import read_glb, write_glb  # noqa: E402

JOINTS = [  # name, parent, world position (Y up, the figure faces +X, its left is +Z)
    ('hips', None, (0, 1.0, 0)), ('spine_1', 'hips', (0, 1.18, 0)), ('spine_2', 'spine_1', (0, 1.33, 0)),
    ('neck', 'spine_2', (0, 1.5, 0)), ('head', 'neck', (0, 1.6, 0)),
    ('clavicle_l', 'spine_2', (0, 1.44, 0.08)), ('arm_l', 'clavicle_l', (0, 1.42, 0.215)), ('forearm_l', 'arm_l', (0, 1.15, 0.215)),
    ('clavicle_r', 'spine_2', (0, 1.44, -0.08)), ('arm_r', 'clavicle_r', (0, 1.42, -0.215)), ('forearm_r', 'arm_r', (0, 1.15, -0.215)),
    ('leg_l', 'hips', (0, 0.95, 0.09)), ('shin_l', 'leg_l', (0, 0.5, 0.09)),
    ('leg_r', 'hips', (0, 0.95, -0.09)), ('shin_r', 'leg_r', (0, 0.5, -0.09)),
]
JI = {n: i for i, (n, _, _) in enumerate(JOINTS)}


def grid(rows, cols, closed_ring=True):
    """triangles of a rows x cols grid of points, rings closed round"""
    t = []
    for i in range(rows - 1):
        for j in range(cols if closed_ring else cols - 1):
            a, b = i * cols + j, i * cols + (j + 1) % cols
            c, d = a + cols, b + cols
            t += [[a, c, b], [b, c, d]]
    return np.array(t)


def body_scale(y):
    """the torso narrows from the shoulders to the neck"""
    return 1.0 if y <= 1.42 else 1.0 - 0.55 * min(1.0, (y - 1.42) / 0.10)


def tube(centre, rx, rz, y0, y1, n=40, rows=20, torso=False):
    """a closed tube: its side, and a cap at each end"""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ys = np.linspace(y0, y1, rows)
    p = [[centre[0] + rx * k * np.cos(a), y, centre[1] + rz * k * np.sin(a)] for y in ys for a in th
         for k in [body_scale(y) if torso else 1.0]]
    t = grid(rows, n).tolist()
    lo, hi = len(p), len(p) + 1
    p += [[centre[0], y0, centre[1]], [centre[0], y1, centre[1]]]
    top = (rows - 1) * n
    for j in range(n):
        t += [[lo, j, (j + 1) % n], [hi, top + (j + 1) % n, top + j]]
    return np.array(p), np.array(t)


def skirt(around=256, down=110, under=18, tight=False):
    th = np.linspace(0, 2 * np.pi, around, endpoint=False)
    pts, ys = [], np.linspace(1.0, 0.6, down)
    for y in ys:
        s = (1.0 - y) / 0.4
        r = 0.13 + 0.17 * s ** 1.3
        for a in th:
            if tight and y > 0.97:                  # a waistband pressed into the body, as painted in a crease
                pts.append([0.119 * np.cos(a), y, 0.168 * np.sin(a)])
            else:
                pts.append([r * np.cos(a), y, (r + 0.05 * (1 - s)) * np.sin(a)])
    for k in range(1, under + 1):                   # the underside, from the hem in toward the legs: it has to be opened
        r = 0.30 - 0.13 * k / under
        for a in th:
            pts.append([r * np.cos(a), 0.6, r * np.sin(a)])
    p = np.array(pts)
    t = grid(down + under, around)
    t = t[:, ::-1]                                  # rows run downward: turn the triangles to face out
    return p, t


def belt(around=64, n=10):
    """a closed ring round the skirt, 6 cm under its upper edge"""
    p = [[(0.155 + 0.012 * np.cos(b)) * np.cos(a), 0.94 + 0.02 * np.sin(b), (0.205 + 0.012 * np.cos(b)) * np.sin(a)]
         for b in np.linspace(0, 2 * np.pi, n, endpoint=False) for a in np.linspace(0, 2 * np.pi, around, endpoint=False)]
    t = grid(n, around)
    last = grid(2, around) + (n - 1) * around
    return np.array(p), np.concatenate([t, last % (n * around)])


def shirt_radius(a, y):
    d = np.array([np.cos(a), np.sin(a)])
    r = np.hypot(np.cos(a) / 0.135, np.sin(a) / 0.185) ** -1          # the torso, an ellipse
    if 1.1 <= y <= 1.42:                                              # short sleeves, one piece with the body
        for cz in (0.215, -0.215):
            c = np.array([0.0, cz]); b = d @ c; disc = b * b - (c @ c - 0.058 ** 2)
            if disc >= 0:
                r = max(r, b + np.sqrt(disc))
    return r


def shirt(around=220, down=120):
    th = np.linspace(0, 2 * np.pi, around, endpoint=False)
    pts = []
    for y in np.linspace(0.95, 1.52, down):
        for a in th:
            r = shirt_radius(a, min(y, 1.42))
            if y > 1.42:                                              # over the shoulders to the neck, 1.3 cm off the body
                to = 1.013 / np.hypot(np.cos(a) / 0.12, np.sin(a) / 0.17) * body_scale(y) + 0.013
                r = r + (to - r) * min(1.0, (y - 1.42) / 0.04)
            pts.append([r * np.cos(a), y, r * np.sin(a)])
    return np.array(pts), grid(down, around)


def coat(around=220, down=200, gap=0.45):
    """the shirt down to the thighs and open in front: neck, fronts and hem are one edge"""
    th = np.linspace(gap, 2 * np.pi - gap, around)
    pts = []
    for y in np.linspace(1.52, 0.6, down):
        for a in th:
            r = shirt_radius(a, min(max(y, 0.95), 1.42)) + 0.06 * max(0.0, (0.95 - y) / 0.35)
            if y > 1.42:
                to = 1.013 / np.hypot(np.cos(a) / 0.12, np.sin(a) / 0.17) * body_scale(y) + 0.013
                r = r + (to - r) * min(1.0, (y - 1.42) / 0.04)
            pts.append([r * np.cos(a), y, r * np.sin(a)])
    return np.array(pts), grid(down, around, closed_ring=False)[:, ::-1]


def weights_for(p, kind):
    if kind == 'coat':
        (J, W), (J2, W2) = weights_for(p, 'shirt'), weights_for(p, 'skirt')
        low = p[:, 1] < 0.95
        J[low], W[low] = J2[low], W2[low]
        return J, W
    n = len(p)
    J = np.zeros((n, 4), int); W = np.zeros((n, 4))
    for i, (x, y, z) in enumerate(p):
        if kind == 'skirt':
            s = np.clip((1.0 - y) / 0.4, 0, 1)
            J[i, :2] = [JI['hips'], JI['leg_l'] if z > 0 else JI['leg_r']]; W[i, :2] = [1 - 0.6 * s, 0.6 * s]
        elif kind == 'shirt':
            side = 'l' if z > 0 else 'r'
            arm = np.hypot(x, abs(z) - 0.215) < 0.064 and 1.1 <= y <= 1.42
            if arm:
                J[i, :2] = [JI['arm_' + side], JI['spine_2']]; W[i, :2] = [0.5, 0.5]
            else:
                J[i, :2] = [JI['spine_1'], JI['spine_2']]; W[i, :2] = [1 - np.clip((y - 1.0) / 0.5, 0, 1), np.clip((y - 1.0) / 0.5, 0, 1)]
        else:
            J[i, 0] = JI['spine_1']; W[i, 0] = 1
    return J, W


def figure(path, garments=('skirt', 'shirt'), mode='base', small=False, tight=False):
    """a layered GLB as tools/layers.py writes it: body, clothes_skirt, clothes_shirt, one skin"""
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'accessors': [],
           'bufferViews': [], 'materials': [], 'skins': [], 'extras': {'layers': {'mode': mode, 'pieces': ['body'] + [f'clothes_{g}' for g in garments]}}}
    binc = bytearray()
    for name, parent, w in JOINTS:
        pw = np.array(JOINTS[JI[parent]][2]) if parent else np.zeros(3)
        doc['nodes'].append({'name': name, 'translation': [float(x) for x in np.array(w) - pw]})
        if parent:
            doc['nodes'][JI[parent]].setdefault('children', []).append(JI[name])
    doc['scenes'][0]['nodes'].append(0)
    ibm = np.stack([np.eye(4) for _ in JOINTS])
    for i, (_, _, w) in enumerate(JOINTS):
        ibm[i, :3, 3] = -np.array(w)
    doc['skins'].append({'joints': list(range(len(JOINTS))), 'inverseBindMatrices': acc_add(doc, binc, np.stack([m.T.ravel() for m in ibm]).astype(np.float32), 'MAT4')})
    parts = [tube((0, 0), 0.12, 0.17, 0.95, 1.52, rows=40, torso=True), tube((0, 0.09), 0.065, 0.065, 0.05, 0.98), tube((0, -0.09), 0.065, 0.065, 0.05, 0.98),
             tube((0, 0.215), 0.045, 0.045, 1.12, 1.42), tube((0, -0.215), 0.045, 0.045, 1.12, 1.42)]   # upper arms only
    bp, bt, base = [], [], 0
    for p, t in parts:
        bp.append(p); bt.append(t + base); base += len(p)
    pieces = [('body', np.concatenate(bp), np.concatenate(bt), 'body')]
    for g in garments:
        p, t = skirt(tight=tight) if g == 'skirt' else belt() if g == 'belt' else coat() if g == 'coat' else shirt()
        if small:
            p = (p - [0, 1.0, 0]) * 0.12 + [0, 1.0, 0]
        pieces.append((f'clothes_{g}', p, t, g))
    for name, p, t, kind in pieces:
        J, W = weights_for(p, kind)
        n = len(p)
        if kind == 'skirt':                                   # painted: a red band at the hem, blue above it
            col = np.where((p[:, 1] < 0.7)[:, None], [[0.8, 0.05, 0.05, 1]], [[0.05, 0.1, 0.8, 1]])
        else:
            col = np.tile([[0.7, 0.65, 0.5, 1]], (n, 1))
        doc['materials'].append({'name': name, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1]}})
        prim = {'attributes': {'POSITION': acc_add(doc, binc, p.astype(np.float32), 'VEC3'),
                               'COLOR_0': acc_add(doc, binc, col.astype(np.float32), 'VEC4', 5121, normalized=True),
                               'JOINTS_0': acc_add(doc, binc, J, 'VEC4', 5121), 'WEIGHTS_0': acc_add(doc, binc, W.astype(np.float32), 'VEC4')},
                'indices': acc_add(doc, binc, t.reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125), 'material': len(doc['materials']) - 1}
        doc['meshes'].append({'name': name, 'primitives': [prim]})
        doc['nodes'].append({'name': name, 'mesh': len(doc['meshes']) - 1, 'skin': 0})
        doc['scenes'][0]['nodes'].append(len(doc['nodes']) - 1)
    write_glb(path, doc, binc)
    return path


def sheet(doc, binc, name):
    ni = next(i for i, n in enumerate(doc['nodes']) if n.get('name') == name)
    pr = doc['meshes'][doc['nodes'][ni]['mesh']]['primitives'][0]
    a = {k: acc_read(doc, binc, v, as_float=(k != 'JOINTS_0')) for k, v in pr['attributes'].items()}
    t = acc_read(doc, binc, pr['indices'], as_float=False).reshape(-1, 3).astype(int)
    first, tw = GS.weld(a['POSITION'].astype(np.float64), t)          # welded as the plugin welds
    return a, t, first, tw, pr, ni


class RoundALimb(unittest.TestCase):
    def test_tights_go_round_a_leg_and_the_flap_of_a_coat_does_not(self):
        a, b = np.array([0.0, 0.9, 0.09]), np.array([0.0, 0.5, 0.09])
        th, y = np.meshgrid(np.linspace(0, 2 * np.pi, 16, endpoint=False), np.linspace(0.52, 0.88, 13))
        for name, on, want in (('tights', np.ones(th.size, bool), True), ('flap', np.sin(th.ravel()) > -0.1, False)):
            P = np.stack([0.08 * np.cos(th.ravel()), y.ravel(), 0.09 + 0.08 * np.sin(th.ravel())], 1)[on]
            got = GS.goes_round(P, a, b, 0.105, 0.05)
            self.assertEqual(set(got.tolist()), {want}, name)
        far = np.stack([0.2 * np.cos(th.ravel()), y.ravel(), 0.09 + 0.2 * np.sin(th.ravel())], 1)
        self.assertFalse(GS.goes_round(far, a, b, 0.105, 0.05).any(), 'the hem of a skirt goes round it too, but far off')


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.TemporaryDirectory()
        d = Path(cls.td.name)
        cls.src = figure(d / 'figure.glb')
        cls.out = d / 'sheets.glb'
        cls.rep = GS.run(cls.src, cls.out, report=d / 'r.json')
        cls.doc, cls.bin = read_glb(cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.td.cleanup()

    def test_one_sheet_for_each_garment(self):
        names = [n.get('name') for n in self.doc['nodes']]
        self.assertIn('sheet_skirt', names); self.assertIn('sheet_shirt', names)
        ex = {s['name']: s for s in self.doc['extras']['sheets']}
        self.assertEqual(set(ex), {'sheet_skirt', 'sheet_shirt'})
        for s in ex.values():
            self.assertEqual(set(s), {'name', 'from', 'points', 'median_edge_m', 'longest_edge_m', 'hold_bones'})
        self.assertEqual(self.doc['extras']['layers']['mode'], 'base')

    def test_one_layer_open_and_even(self):
        for name in ('sheet_skirt', 'sheet_shirt'):
            with self.subTest(name=name):
                a, t, first, tw, _, _ = sheet(self.doc, self.bin, name)
                P = a['POSITION'][first].astype(np.float64)
                _, inv = GS.edges_of(tw)
                cnt = np.bincount(inv.ravel())
                self.assertLessEqual(cnt.max(), 2)                          # no edge with more than two triangles
                self.assertEqual(len(set(GS.components(len(tw), tw).tolist())), 1)   # no loose bits
                self.assertEqual(GS.bowties(tw, len(P)), [])
                self.assertTrue(1000 <= len(P) <= 5000, len(P))
                u, _ = GS.edges_of(tw)
                L = np.linalg.norm(P[u[:, 0]] - P[u[:, 1]], axis=1)
                self.assertTrue(0.02 <= np.median(L) <= 0.04, np.median(L))
                self.assertLess(L.max(), 2.6 * np.median(L))
                ex = next(s for s in self.doc['extras']['sheets'] if s['name'] == name)
                self.assertEqual(ex['points'], len(P))
                self.assertAlmostEqual(ex['median_edge_m'], float(np.median(L)), places=3)

    def test_the_skirt_is_open_underneath(self):
        a, t, first, tw, _, _ = sheet(self.doc, self.bin, 'sheet_skirt')
        P = a['POSITION'][first]
        r = np.hypot(P[:, 0], P[:, 2])
        self.assertFalse(((P[:, 1] < 0.62) & (r < 0.26)).any())             # nothing of the closed underside is left
        be, _, _ = GS.boundary_edges(tw)
        ys = sorted(P[lp, 1].mean() for lp in GS.loops(be))
        self.assertEqual(len(ys), 2, ys)                                     # the waist and the hem
        self.assertLess(ys[0], 0.63); self.assertGreater(ys[1], 0.97)

    def test_outside_the_garment_and_not_in_the_body(self):
        for name in ('sheet_skirt', 'sheet_shirt'):
            with self.subTest(name=name):
                s = next(x for x in self.rep['sheets'] if x['name'] == name)
                self.assertLessEqual(s['off_garment_m']['max'], 0.008 if name == 'sheet_skirt' else 0.02, s['off_garment_m'])
                self.assertEqual(s['probes_inside_body'], 0)

    def test_held_and_free(self):
        a, t, first, tw, _, _ = sheet(self.doc, self.bin, 'sheet_skirt')
        P, red = a['POSITION'][first], a['COLOR_0'][first]
        self.assertTrue(np.all(red[:, 1:3] == 0) and np.all(red[:, 3] == 1))
        self.assertLess(red[P[:, 1] > 0.98, 0].max(), 0.05)                 # the waistband is held
        self.assertGreater(red[P[:, 1] < 0.62, 0].min(), 0.9)               # the hem is free
        a, t, first, tw, _, _ = sheet(self.doc, self.bin, 'sheet_shirt')
        P, red = a['POSITION'][first], a['COLOR_0'][first]
        fused = (np.hypot(P[:, 0], np.abs(P[:, 2]) - 0.215) < 0.064) & (P[:, 1] > 1.15) & (P[:, 1] < 1.38)
        self.assertTrue(fused.any())
        self.assertLess(red[fused, 0].max(), 0.05)                           # a sleeve that is one piece with the body is held
        ex = next(s for s in self.doc['extras']['sheets'] if s['name'] == 'sheet_shirt')
        self.assertIn('arm_l', ex['hold_bones']); self.assertIn('spine_2', ex['hold_bones'])

    def test_an_open_coat_hangs_from_its_collar_and_not_from_its_hem(self):
        d = Path(self.td.name)
        rep = GS.run(figure(d / 'coat.glb', garments=('coat',)), d / 'coat_out.glb')
        doc, binc = read_glb(d / 'coat_out.glb')
        a, t, first, tw, _, _ = sheet(doc, binc, 'sheet_coat')
        P, red = a['POSITION'][first], a['COLOR_0'][first][:, 0]
        self.assertEqual(len(rep['sheets'][0]['open_edges']), 1)       # one loop all round, or this tests nothing
        self.assertLess(red[P[:, 1] > 1.5].max(), 0.05)                          # the collar is held
        self.assertGreater(red[P[:, 1] < 0.62].min(), 0.6)                       # the hem is free

    def test_weights_from_the_garment(self):
        a, t, first, tw, _, _ = sheet(self.doc, self.bin, 'sheet_skirt')
        P, J, W = a['POSITION'][first], a['JOINTS_0'][first], a['WEIGHTS_0'][first]
        self.assertTrue(np.allclose(W.sum(1), 1, atol=1e-3))
        low_left = (P[:, 1] < 0.65) & (P[:, 2] > 0.1)
        self.assertTrue(np.all(J[low_left, 1] == JI['leg_l']))
        self.assertGreater(W[low_left, 1].min(), 0.5)

    def test_texture_shows_the_painted_garment(self):
        from PIL import Image
        a, t, first, tw, pr, _ = sheet(self.doc, self.bin, 'sheet_skirt')
        mat = self.doc['materials'][pr['material']]
        img = self.doc['images'][self.doc['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
        bv = self.doc['bufferViews'][img['bufferView']]
        im = np.asarray(Image.open(io.BytesIO(bytes(self.bin[bv['byteOffset']:bv['byteOffset'] + bv['byteLength']]))))
        uv = a['TEXCOORD_0']
        self.assertTrue((uv >= 0).all() and (uv <= 1).all())
        px = im[np.clip((uv[:, 1] * im.shape[0]).astype(int), 0, im.shape[0] - 1), np.clip((uv[:, 0] * im.shape[1]).astype(int), 0, im.shape[1] - 1)]
        P = a['POSITION']
        hem, top = P[:, 1] < 0.66, P[:, 1] > 0.8
        self.assertGreater(px[hem, 0].mean(), px[hem, 2].mean() + 80)        # red at the hem
        self.assertGreater(px[top, 2].mean(), px[top, 0].mean() + 80)        # blue above

    def test_painted_garment_unchanged_and_same_file_twice(self):
        d0, b0 = read_glb(self.src)
        for name in ('clothes_skirt', 'clothes_shirt', 'body'):
            n0 = next(n for n in d0['nodes'] if n.get('name') == name)
            n1 = next(n for n in self.doc['nodes'] if n.get('name') == name)
            p0 = d0['meshes'][n0['mesh']]['primitives'][0]; p1 = self.doc['meshes'][n1['mesh']]['primitives'][0]
            for k in p0['attributes']:
                np.testing.assert_array_equal(acc_read(d0, b0, p0['attributes'][k]), acc_read(self.doc, self.bin, p1['attributes'][k]))
        again = Path(self.td.name) / 'again.glb'
        GS.run(self.src, again)
        self.assertEqual(again.read_bytes(), self.out.read_bytes())

    def test_a_closed_belt_stays_solid_and_holds_the_cloth_under_it(self):
        with tempfile.TemporaryDirectory() as td:
            red = {}
            for g in (('skirt',), ('skirt', 'belt')):
                src = figure(Path(td) / 'f.glb', garments=g, mode='separate')
                rep = GS.run(src, Path(td) / 'o.glb')
                self.assertEqual([s['name'] for s in rep['sheets']], ['sheet_skirt'])
                self.assertEqual(rep['solid'], ['clothes_belt'] if 'belt' in g else [])
                a = sheet(*read_glb(Path(td) / 'o.glb'), 'sheet_skirt')[0]
                near = np.abs(a['POSITION'][:, 1] - 0.94) < 0.01
                red[g] = (a['COLOR_0'][near, 0].max(), a['COLOR_0'][:, 0].max())
            self.assertLess(red[('skirt', 'belt')][0], 0.2)
            self.assertGreater(red[('skirt',)][0], red[('skirt', 'belt')][0])
            self.assertGreater(red[('skirt', 'belt')][1], 0.9)                 # the hem still swings
            with self.assertRaises(GS.Refuse):
                GS.run(figure(Path(td) / 'b.glb', garments=('belt',), mode='separate'), Path(td) / 'p.glb')

    def test_colour_parts_model_gets_a_sheet_with_a_note(self):
        with tempfile.TemporaryDirectory() as td:
            src = figure(Path(td) / 'f.glb', garments=('skirt',), mode='regions')
            rep = GS.run(src, Path(td) / 'o.glb')
            self.assertIn('no body of its own', rep['note'])
            self.assertEqual(len(rep['sheets']), 1)

    def test_a_garment_painted_into_the_body_is_held_there(self):
        """where the painted garment itself lies in the body (a crease), the sheet follows the garment and is held"""
        with tempfile.TemporaryDirectory() as td:
            src = figure(Path(td) / 'f.glb', garments=('skirt',), tight=True)
            rep = GS.run(src, Path(td) / 'o.glb')
            s = rep['sheets'][0]
            self.assertGreater(s['points_by_a_crease'], 0)
            self.assertEqual(s['probes_inside_body'], 0)
            doc, binc = read_glb(Path(td) / 'o.glb')
            a, t, first, tw, _, _ = sheet(doc, binc, 'sheet_skirt')
            P, red = a['POSITION'][first], a['COLOR_0'][first]
            self.assertLess(red[P[:, 1] > 0.985, 0].max(), 0.05)

    def test_says_why_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            cases = [(figure(d / 'none.glb', garments=()), [], 'has no garment'),
                     (self.out, [], 'already has sheets'),
                     (figure(d / 'tiny.glb', garments=('skirt',), small=True), [], 'too small for cloth'),
                     (self.src, ['--edge', '0.08'], 'outside 0.02 to 0.04')]
            for src, extra, words in cases:
                with self.subTest(words=words):
                    out = d / 'out.glb'
                    r = sp.run([sys.executable, '-I', str(HERE.parent / 'tools' / 'garment_sheet.py'), str(src), '--out', str(out)] + extra,
                               capture_output=True, text=True)
                    self.assertEqual(r.returncode, 2)
                    self.assertIn(words, r.stdout); self.assertNotIn('Traceback', r.stdout + r.stderr)
                    self.assertEqual(r.stdout.count('.'), r.stdout.rstrip().count('.'))
                    self.assertEqual(len(r.stdout.strip().split('\n')), 1)
                    self.assertFalse(out.exists())


class Holes(unittest.TestCase):
    """a patch over a small hole must not bring a third triangle to any edge (the dress of a real model was refused for one)"""

    def holed(self, bridge):
        """a flat ring round a square hole 0-1-2-3 whose corners 0 and 2 are nearest; `bridge`: the edge 0-2 is there already, and full"""
        P = [(0, 0, 0.4), (0.5, 0, 0), (0, 0, -0.4), (-0.5, 0, 0)]
        P += [(3 * x, 0, 3 * z) for x, _, z in P]
        t = []
        for k in range(4):
            a, b = k, (k + 1) % 4
            t += [[a, b, a + 4], [b, b + 4, a + 4]]
        if bridge:
            P += [(0, 1, 0), (0, -1, 0)]
            t += [[0, 2, 8], [2, 0, 9], [0, 8, 9], [2, 9, 8]]        # a closed bit, so that it has no rim of its own
        return np.array(t), np.array(P, float)

    def most(self, t):
        e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1)
        return np.unique(e, axis=0, return_counts=True)[1].max()

    def test_an_edge_that_is_full_is_not_used_again(self):
        for bridge in (False, True):
            t, P = self.holed(bridge)
            got, added = GS.fill_small_holes(t, P, P[4:8], 1.0)            # the outer rim is an opening of the garment
            self.assertLessEqual(self.most(got), 2, f'bridge {bridge}')
            self.assertEqual(added, 2, f'bridge {bridge}: the hole is closed, the other way round if it has to be')


if __name__ == '__main__':
    unittest.main()
