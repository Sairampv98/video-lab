"""Step S3: a garment of one character put on another (tools/wear.py).

Two drawn people of different size, each a trunk and two legs of plain tubes on bones named as sheet3d names them; a skirt made
for the first goes on the second. The test measures the points itself: the program's own report is not used as proof."""
import sys, tempfile, unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import wear as W  # noqa: E402
from layers import acc_add, read_glb, write_glb  # noqa: E402


def tube(r, y0, y1, z, seg=24, rings=14):
    a = np.arange(seg) * 2 * np.pi / seg
    y = np.linspace(y0, y1, rings)
    p = np.stack([np.tile(r * np.cos(a), rings), np.repeat(y, seg), z + np.tile(r * np.sin(a), rings)], 1)
    n = np.stack([np.tile(np.cos(a), rings), np.zeros(seg * rings), np.tile(np.sin(a), rings)], 1)
    i = np.arange(seg)
    t = [np.stack([k * seg + i, (k + 1) * seg + i, k * seg + (i + 1) % seg], 1) for k in range(rings - 1)]
    t += [np.stack([k * seg + (i + 1) % seg, (k + 1) * seg + i, (k + 1) * seg + (i + 1) % seg], 1) for k in range(rings - 1)]
    return p, n, np.concatenate(t)


def person(path, s, thick, skirt=None):
    """s: height factor, thick: radius of the trunk. Bones: spine_1 (hips), arms only as places, two legs"""
    names = ['spine_1', 'spine_2', 'arm_1_l', 'arm_1_r', 'leg_1_l', 'leg_2_l', 'leg_1_r', 'leg_2_r']
    at = np.array([[0, .9, 0], [0, 1.2, 0], [0, 1.4, -.2], [0, 1.4, .2], [0, .85, -.09], [0, .45, -.09], [0, .85, .09], [0, .45, .09]]) * s
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'buffers': [{'byteLength': 0}], 'bufferViews': [], 'accessors': [], 'materials': [{}],
           'nodes': [{'name': n} for n in names], 'meshes': [], 'skins': []}
    b = bytearray()
    m = np.tile(np.eye(4), (8, 1, 1)); m[:, :3, 3] = -at
    doc['skins'] = [{'joints': list(range(8)), 'inverseBindMatrices': acc_add(doc, b, m.transpose(0, 2, 1).reshape(-1, 16).astype(np.float32), 'MAT4', 5126)}]
    parts = [('body', [(*tube(thick, .8 * s, 1.4 * s, 0), 0), (*tube(.07 * s, 0, .85 * s, -.09 * s), 4), (*tube(.07 * s, 0, .85 * s, .09 * s), 6)])]
    if skirt:
        parts.append(('sheet_clothes', [(*tube(skirt, .55 * s, 1.1 * s, 0), 0)]))
    for name, ps in parts:
        P, N, J, T, k = [], [], [], [], 0
        for p, n, t, j in ps:
            P.append(p); N.append(n); T.append(t + k); k += len(p)
            jj = np.zeros((len(p), 4), np.uint16); jj[:, 0] = np.where((j > 0) & (p[:, 1] < .45 * s), j + 1, j); J.append(jj)
        P, N, J, T = map(np.concatenate, (P, N, J, T))
        w = np.zeros((len(P), 4), np.float32); w[:, 0] = 1
        doc['meshes'].append({'primitives': [{'material': 0, 'indices': acc_add(doc, b, T.reshape(-1).astype(np.uint32), 'SCALAR', 5125),
            'attributes': {'POSITION': acc_add(doc, b, P.astype(np.float32), 'VEC3', 5126), 'NORMAL': acc_add(doc, b, N.astype(np.float32), 'VEC3', 5126),
                           'JOINTS_0': acc_add(doc, b, J, 'VEC4', 5123), 'WEIGHTS_0': acc_add(doc, b, w, 'VEC4', 5126)}}]})
        doc['nodes'].append({'name': name, 'mesh': len(doc['meshes']) - 1, 'skin': 0})
    doc['scenes'] = [{'nodes': list(range(len(doc['nodes'])))}]
    doc['buffers'][0]['byteLength'] = len(b)
    write_glb(path, doc, bytes(b))


class Wear(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory(); d = Path(cls.dir.name)
        person(d / 'a.glb', 1.0, .15, skirt=.19)
        person(d / 'b.glb', 1.1, .23)                          # taller and much thicker: the skirt only scaled would sit inside
        cls.before = (d / 'b.glb').read_bytes()
        W.put(d / 'a.glb', 'sheet_clothes', d / 'b.glb', d / 'c.glb', name='clothes_skirt', log=lambda *_: None)
        cls.d = d
        cls.doc, cls.bin = read_glb(d / 'c.glb')
        cls.p, cls.n, cls.j, cls.w, cls.t = W.mesh_of(cls.doc, cls.bin, W.node_named(cls.doc, 'clothes_skirt'))

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def test_outside_the_new_body(self):
        r = np.hypot(self.p[:, 0], self.p[:, 2])[self.p[:, 1] > .8 * 1.1]
        self.assertGreater(len(r), 50)
        self.assertGreater(r.min(), .23)                       # the trunk's radius, known from the drawing
        self.assertLess(r.max(), .30)                          # and it did not fly off (the first way of pushing did)

    def test_length_follows_the_new_bones(self):
        self.assertAlmostEqual(self.p[:, 1].max(), 1.1 * 1.1, delta=.03)
        self.assertAlmostEqual(self.p[:, 1].min(), .55 * 1.1, delta=.04)

    def test_no_torn_or_stretched_cloth(self):
        a, _, _, _, t = W.mesh_of(*read_glb(self.d / 'a.glb'), W.node_named(read_glb(self.d / 'a.glb')[0], 'sheet_clothes'))
        ln = lambda x: np.linalg.norm(x[t[:, 0]] - x[t[:, 1]], axis=1)
        self.assertEqual(len(a), len(self.p))
        self.assertLess((ln(self.p) / ln(a)).max(), 2.0)

    def test_moves_with_the_skin_under_it(self):
        self.assertTrue(np.allclose(self.w.sum(1), 1, atol=1e-5))
        low = self.p[:, 1] < .75
        names = W.skin_of(self.doc, self.bin, W.node_named(self.doc, 'clothes_skirt'))[0]
        for z, leg in ((-1, 'leg_1_l'), (1, 'leg_1_r')):       # the skirt was made with the hips' bone alone
            m = low & (self.p[:, 2] * z > .15)
            self.assertGreater((self.w * (self.j == names.index(leg))).sum(1)[m].mean(), .5)

    def test_the_new_body_is_untouched(self):
        old, ob = read_glb(self.d / 'b.glb')
        for x, y in zip(W.mesh_of(old, ob, W.node_named(old, 'body')), W.mesh_of(self.doc, self.bin, W.node_named(self.doc, 'body'))):
            self.assertTrue(np.array_equal(x, y))
        self.assertEqual((self.d / 'b.glb').read_bytes(), self.before)

    def test_the_check_sees_a_body_that_shows(self):
        doc, b = read_glb(self.d / 'c.glb'); b = bytearray(b)
        g = W.node_named(doc, 'clothes_skirt'); pr = doc['meshes'][g['mesh']]['primitives'][0]
        q = self.p.copy(); q[:, [0, 2]] *= .8
        pr['attributes']['POSITION'] = W.acc_add(doc, b, q.astype(np.float32), 'VEC3', 5126)
        doc['buffers'][0]['byteLength'] = len(b)
        write_glb(self.d / 'bad.glb', doc, bytes(b))
        self.assertGreater(W.check(self.d / 'bad.glb', 'clothes_skirt', log=lambda *_: None)['rest']['through_percent'], 20)
        self.assertLess(W.check(self.d / 'c.glb', 'clothes_skirt', log=lambda *_: None)['rest']['through_percent'], .5)


if __name__ == '__main__':
    unittest.main()
