"""Batch 67: detail3d, step 1 (tools/detail3d.py).

A small figure is made here (Y up, facing +X as sheet3d builds): a body, a head with a nose and painted eyes and mouth,
two hands. Its close-ups have every file (colour, outline, depth, normals, camera, request), and the camera file puts a
point of the model on the pixel where the picture shows it. Then the check: the close-up itself and a copy with fine
detail drawn over it are accepted; copies shifted, turned, scaled, or with the large shapes inside moved while the
outline stays, are refused with the reason. The image model itself does not run here.
Batch 68 (apply): the figure laid out by material3d is seen from the front and 35 degrees round; the returned pictures carry
fine stripes fixed on the body, 6 mm apart up the face. Applied, the head's height map holds those stripes where the
close-ups saw it (the front and the turned view agree, so no seam), its normal map leans with them, the back of the head
stays flat, and a refused picture is left out."""
import io, json, math, shutil, sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
sys.path.insert(0, str(HERE))
import detail3d as D  # noqa: E402
from layers import acc_add, write_glb  # noqa: E402

SIZE = 256


def ball(c, r, n=20):
    pos, tris = [], []
    for i in range(n + 1):
        th = math.pi * i / n
        for k in range(2 * n):
            ph = 2 * math.pi * k / (2 * n)
            pos.append((c[0] + r * math.sin(th) * math.cos(ph), c[1] + r * math.cos(th), c[2] + r * math.sin(th) * math.sin(ph)))
    for i in range(n):
        for k in range(2 * n):
            a, b = i * 2 * n + k, i * 2 * n + (k + 1) % (2 * n)
            tris += [(a, b, b + 2 * n), (a, b + 2 * n, a + 2 * n)]
    return np.array(pos, np.float32), np.array(tris, np.int64)


def boxm(c, s):
    p = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], np.float32) * np.array(s, np.float32) / 2 + c
    t = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4],
                  [1, 5, 7], [1, 7, 3]], np.int64)
    return p, t


def tube(y0, y1, r, seg=40, rings=30):
    pos, tris = [], []
    for y in np.linspace(y0, y1, rings):
        for k in range(seg):
            a = 2 * math.pi * k / seg
            pos.append((r * math.cos(a), y, r * math.sin(a)))
    for i in range(rings - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            tris += [(a, b, b + seg), (a, b + seg, a + seg)]
    return np.array(pos, np.float32), np.array(tris, np.int64)


def head_colour(p):
    """skin, with dark eyes and a red mouth on the front (+X) of the head"""
    c = np.tile([0.6, 0.38, 0.28, 1.0], (len(p), 1)).astype(np.float32)
    front = p[:, 0] > 0.06
    eyes = front & (np.abs(p[:, 1] - 1.48) < 0.015) & (np.abs(np.abs(p[:, 2]) - 0.035) < 0.02)
    mouth = front & (np.abs(p[:, 1] - 1.41) < 0.012) & (np.abs(p[:, 2]) < 0.035)
    c[eyes] = (0.03, 0.03, 0.04, 1)
    c[mouth] = (0.5, 0.05, 0.05, 1)
    return c


def make_figure(path):
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0, 1, 2, 3, 4]}], 'nodes': [], 'meshes': [],
           'accessors': [], 'bufferViews': [], 'buffers': [{'byteLength': 0}]}
    binc = bytearray()
    parts = []
    hp, ht = ball((0, 1.45, 0), 0.1, 40)
    parts.append(('head', hp, ht, head_colour(hp)))
    np_, nt = boxm((0.105, 1.445, 0), (0.03, 0.05, 0.025))
    parts.append(('nose', np_, nt, np.tile([0.62, 0.4, 0.3, 1.0], (8, 1)).astype(np.float32)))
    bp, bt = tube(0.0, 1.33, 0.15)
    col = np.where((bp[:, 1] > 0.7)[:, None], [[0.25, 0.3, 0.6, 1]], [[0.15, 0.15, 0.18, 1]]).astype(np.float32)
    parts.append(('body', bp, bt, col))
    for name, z in (('hand_l', -0.3), ('hand_r', 0.3)):
        p, t = boxm((0, 0.8, z), (0.04, 0.16, 0.08))
        parts.append((name, p, t, np.tile([0.6, 0.38, 0.28, 1.0], (8, 1)).astype(np.float32)))
    for i, (name, p, t, c) in enumerate(parts):
        nrm = p - p.mean(0)
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-9)[:, None]
        pr = {'attributes': {'POSITION': acc_add(doc, binc, p, 'VEC3'), 'NORMAL': acc_add(doc, binc, nrm.astype(np.float32), 'VEC3'),
                             'COLOR_0': acc_add(doc, binc, c, 'VEC4')},
              'indices': acc_add(doc, binc, t.astype(np.uint32).reshape(-1, 1), 'SCALAR', 5125), 'material': 0}
        doc['meshes'].append({'name': name, 'primitives': [pr]})
        doc['nodes'].append({'name': name, 'mesh': i})
    doc['materials'] = [{'name': 'paint', 'pbrMetallicRoughness': {'metallicFactor': 0}}]
    write_glb(path, doc, binc)


def magenta_fill(img, keep):
    out = img.copy()
    out[~keep] = D.BG
    return out


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = Path(tempfile.mkdtemp())
        make_figure(cls.td / 'figure.glb')
        cls.made = D.views(cls.td / 'figure.glb', cls.td / 'views', parts=['face', 'hands', 'shirt'], size=SIZE, log=lambda *_: None)
        from PIL import Image
        cls.face = cls.td / 'views' / 'face'
        cls.img = np.asarray(Image.open(cls.face / 'colour.png').convert('RGB'))
        cls.mask = np.asarray(Image.open(cls.face / 'outline.png')) > 127

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.td, ignore_errors=True)

    def returned(self, img, name):
        from PIL import Image
        p = self.td / f'{name}.png'
        Image.fromarray(img.astype(np.uint8)).save(p)
        return D.check(self.face, p, log=lambda *_: None)

    def test_every_file_of_a_close_up(self):
        self.assertEqual(self.made, ['face', 'hands_left', 'hands_right', 'shirt'])
        for f in ('colour.png', 'albedo.png', 'outline.png', 'part.png', 'depth.npy', 'depth.png', 'normal.png', 'camera.json', 'request.txt'):
            self.assertTrue((self.face / f).exists(), f)
        cam = json.loads((self.face / 'camera.json').read_text(encoding='utf-8'))
        self.assertEqual((cam['width'], cam['height'], cam['background']), (SIZE, SIZE, '#FF00FF'))
        dep = np.load(self.face / 'depth.npy')
        np.testing.assert_array_equal(np.isfinite(dep), self.mask)
        self.assertGreater(self.mask.mean(), 0.25)                      # the face fills the close-up
        # the camera file puts the tip of the nose on its pixel, at its depth
        tip = np.array([[0.12, 1.445, 0.0]])
        pc = D.to_camera(cam, tip)
        x, y = D.to_pixels(cam, pc)[0]
        self.assertTrue(self.mask[int(y), int(x)])
        self.assertAlmostEqual(float(dep[int(y), int(x)]), float(pc[0, 2]), delta=0.01)
        req = (self.face / 'request.txt').read_text(encoding='utf-8')
        self.assertIn('the outline', req)
        self.assertIn(f'{SIZE} x {SIZE}', req)
        # the left hand is seen from its own side (-Z): the camera stands to the figure's left
        hl = json.loads((self.td / 'views' / 'hands_left' / 'camera.json').read_text(encoding='utf-8'))
        self.assertLess(hl['position'][2], -0.5)

    def test_the_close_up_itself_and_fine_detail_pass(self):
        ok, why, _ = self.returned(self.img, 'same')
        self.assertTrue(ok, why)
        rng = np.random.default_rng(1)
        detail = self.img.astype(np.float32) * 1.04
        yy, xx = np.mgrid[0:SIZE, 0:SIZE]
        detail += (rng.normal(0, 6, detail.shape) + 8 * np.sin(xx * 2.1)[..., None] * np.cos(yy * 1.7)[..., None])
        ok, why, num = self.returned(magenta_fill(np.clip(detail, 0, 255), self.mask), 'detail')
        self.assertTrue(ok, (why, num))

    def test_moved_turned_and_scaled_are_refused(self):
        from PIL import Image
        moved = magenta_fill(np.roll(self.img, 6, axis=1), np.roll(self.mask, 6, axis=1))
        ok, why, _ = self.returned(moved, 'moved')
        self.assertFalse(ok)
        self.assertIn('the outline moved 6 px right', why)
        base = Image.fromarray(self.img)
        turned = np.asarray(base.rotate(4, resample=Image.NEAREST, fillcolor=D.BG))
        ok, why, _ = self.returned(turned, 'turned')
        self.assertFalse(ok)
        self.assertTrue(any(w.startswith('the outline') for w in why), why)
        big = base.resize((int(SIZE * 1.06), int(SIZE * 1.06)), Image.NEAREST)
        o = (big.size[0] - SIZE) // 2
        scaled = np.asarray(big.crop((o, o, o + SIZE, o + SIZE)))
        ok, why, _ = self.returned(scaled, 'scaled')
        self.assertFalse(ok)
        self.assertTrue(any(w.startswith('the outline grew by') for w in why), why)

    def test_large_shapes_moved_inside_the_same_outline_are_refused(self):
        inner = np.roll(self.img, (7, 0), axis=(0, 1))                 # the eyes and mouth 7 px lower, the outline kept
        keep = np.roll(self.mask, (7, 0), axis=(0, 1)) & self.mask
        out = np.where(keep[..., None], inner, self.img)
        ok, why, num = self.returned(magenta_fill(out, self.mask), 'inner')
        self.assertFalse(ok, num)
        self.assertTrue(any(w.startswith('the large shapes inside') for w in why), why)

    def test_wrong_size_and_empty(self):
        from PIL import Image
        p = self.td / 'wide.png'
        Image.fromarray(np.zeros((SIZE, SIZE * 2, 3), np.uint8)).save(p)
        ok, why, _ = D.check(self.face, p, log=lambda *_: None)
        self.assertFalse(ok)
        self.assertIn('must have the close-up\'s shape', why[0])
        ok, why, _ = self.returned(np.zeros_like(self.img) + np.array(D.BG, np.uint8), 'empty')
        self.assertFalse(ok)
        self.assertIn('the model is gone', why[0])


def unproject(cam, dep):
    """the world point under every pixel of a close-up (from its camera file and depth)"""
    h, w = dep.shape
    t = 18.0 / cam['lens_mm']
    ys, xs = np.mgrid[0:h, 0:w] + 0.5
    d = np.nan_to_num(dep, nan=1.0)
    pc = np.stack([(2 * xs / w - 1) * t * d, (1 - 2 * ys / h) * t * w / h * d, -d], -1)
    v = np.asarray(cam['view'])
    return (pc - v[:3, 3]) @ v[:3, :3]


PERIOD = 0.006


def stripes(view):
    """a returned picture: the close-up with fine light and dark stripes fixed on the body, PERIOD apart in height"""
    from PIL import Image
    cam = json.loads((view / 'camera.json').read_text(encoding='utf-8'))
    dep = np.load(view / 'depth.npy')
    img = np.asarray(Image.open(view / 'colour.png').convert('RGB')).astype(np.float32)
    wp = unproject(cam, dep)
    mod = 1 + 0.15 * np.sin(2 * np.pi * wp[..., 1] / PERIOD)
    out = np.where(np.isfinite(dep)[..., None], np.clip(img * mod[..., None], 0, 255), img)
    return out.astype(np.uint8)


class Apply(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import material3d as M3
        from PIL import Image
        cls.td = Path(tempfile.mkdtemp())
        make_figure(cls.td / 'figure.glb')
        M3.layout(cls.td / 'figure.glb', cls.td / 'laid.glb', density=1024, log=lambda *_: None)
        D.views(cls.td / 'laid.glb', cls.td / 'views', parts=['face'], size=384, turns=(0, 35), log=lambda *_: None)
        cls.ret = {}
        for v in ('face', 'face_turn35'):
            p = cls.td / f'{v}.png'
            Image.fromarray(stripes(cls.td / 'views' / v)).save(p)
            cls.ret[v] = p
        cls.vds = [cls.td / 'views' / 'face', cls.td / 'views' / 'face_turn35']

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.td, ignore_errors=True)

    def head(self, out):
        """the head's height (metres) and normal pictures, and for each covered texel its world height and place"""
        import material3d as M3
        from layers import read_glb, acc_read
        from PIL import Image
        doc, binc = read_glb(out)
        mi = next(i for i, m in enumerate(doc['meshes']) if m['name'] == 'head')
        pr = doc['meshes'][mi]['primitives'][0]
        mat = doc['materials'][pr['material']]
        ex = mat['extras']['detail3d']
        H = np.asarray(Image.open(io.BytesIO(M3._image_bytes(doc, binc, ex['heightTexture']['index']))), np.float64) / 65535
        H = (H - 0.5) * 2 * D.DEPTH_MM / 1000
        N = np.asarray(Image.open(io.BytesIO(M3._image_bytes(doc, binc, mat['normalTexture']['index']))).convert('RGB'), np.float64) / 127.5 - 1
        side = H.shape[0]
        pos = acc_read(doc, binc, pr['attributes']['POSITION']).astype(np.float64)
        tris = acc_read(doc, binc, pr['indices'], as_float=False).reshape(-1, 3).astype(np.int64)
        uv = acc_read(doc, binc, pr['attributes']['TEXCOORD_0']).astype(np.float64) * side
        tex, ti, bc = M3.raster(uv, tris, side)
        wp = np.einsum('nk,nkc->nc', bc, pos[tris[ti]])
        return H.reshape(-1)[tex], N.reshape(-1, 3)[tex], wp, ex

    def test_the_stripes_go_into_the_height_and_normal_maps(self):
        out = self.td / 'detail.glb'
        rep = D.apply(self.td / 'laid.glb', self.vds, self.ret, out, log=lambda *_: None)
        self.assertIn('head', rep)
        h, n, wp, ex = self.head(out)
        self.assertEqual(ex['views'], ['face', 'face_turn35'])
        front = (wp[:, 0] > 0.04) & (np.abs(wp[:, 1] - 1.45) < 0.06) & (np.abs(wp[:, 2]) < 0.05)
        want = np.sin(2 * np.pi * wp[front, 1] / PERIOD)
        corr = np.corrcoef(h[front], want)[0, 1]
        self.assertGreater(corr, 0.6, corr)                     # light stripes stand out, dark ones go in
        # the slope up the face (the normal's green) follows the stripes' slope
        slope = np.cos(2 * np.pi * wp[front, 1] / PERIOD)
        self.assertLess(np.corrcoef(n[front, 1], slope)[0, 1], -0.4)
        back = wp[:, 0] < -0.06                                  # no close-up saw the back of the head
        self.assertLess(np.abs(h[back]).max(), 1e-4)
        self.assertGreater(n[back, 2].min(), 0.99)

    def test_two_close_ups_agree_where_they_overlap(self):
        a, b = self.td / 'a.glb', self.td / 'b.glb'
        D.apply(self.td / 'laid.glb', self.vds[:1], self.ret, a, log=lambda *_: None)
        D.apply(self.td / 'laid.glb', self.vds[1:], self.ret, b, log=lambda *_: None)
        ha, _, wp, _ = self.head(a)
        hb, _, _, _ = self.head(b)
        both = (np.abs(ha) > 1e-5) & (np.abs(hb) > 1e-5) & (np.abs(wp[:, 1] - 1.45) < 0.05)
        self.assertGreater(both.sum(), 500)
        self.assertGreater(np.corrcoef(ha[both], hb[both])[0, 1], 0.7)

    def test_a_refused_picture_is_left_out(self):
        from PIL import Image
        moved = np.asarray(Image.open(self.ret['face_turn35'])).copy()
        moved = np.roll(moved, 9, axis=1)
        moved[:, :9] = D.BG
        p = self.td / 'moved.png'
        Image.fromarray(moved).save(p)
        said = []
        out = self.td / 'one.glb'
        D.apply(self.td / 'laid.glb', self.vds, {'face': self.ret['face'], 'face_turn35': p}, out, log=said.append)
        self.assertTrue(any(s.startswith('APPLY face_turn35: left out, the check refused it') for s in said), said)
        self.assertEqual(self.head(out)[3]['views'], ['face'])


if __name__ == '__main__':
    unittest.main()
