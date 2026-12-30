"""Batch 64: material3d, step 1 (tools/material3d.py).

A small skinned figure is made here: a body (a closed tube and a ball for a head) with painted vertex colours, a picture
laid on it by projection from the front (as sheet3d colours its builds) and a face shape; the inside of a mouth with
only a material colour; two hands with no texture layout at all; two bones and a clip. Then:
- every part gets a layout of its own, with under 0.5% of its texels covered twice and little stretch;
- the bones, weights, clip, face shape, names and size stay, corner by corner;
- the new picture shows the colours the parts showed before;
- a checker swatch of 10 cm laid on the body changes colour every 5 cm up the body and round it.
With sheet3d on this computer the CC0 walker is built and laid out too (about a minute)."""
import io, json, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
import material3d as M  # noqa: E402
from layers import acc_read, acc_add, read_glb, write_glb  # noqa: E402

R = 0.15                       # the body's radius


def tube_and_head(seg=48, rings=40):
    pos, tris = [], []
    ys = np.linspace(0.3, 1.3, rings)
    for y in ys:
        for k in range(seg):
            a = 2 * np.pi * k / seg
            pos.append((R * np.cos(a), y, R * np.sin(a)))
    for r in range(rings - 1):
        for k in range(seg):
            i, j = r * seg + k, r * seg + (k + 1) % seg
            tris += [(i, j + seg, j), (i, i + seg, j + seg)]
    for y, top in ((0.3, False), (1.3, True)):          # caps
        c = len(pos)
        pos.append((0, y, 0))
        ring = 0 if not top else (rings - 1) * seg
        for k in range(seg):
            i, j = ring + k, ring + (k + 1) % seg
            tris.append((c, i, j) if not top else (c, j, i))
    head0 = len(pos)
    n = 24
    for t in range(1, n):
        th = np.pi * t / n
        for k in range(n * 2):
            ph = 2 * np.pi * k / (n * 2)
            pos.append((0.1 * np.sin(th) * np.cos(ph), 1.45 + 0.1 * np.cos(th), 0.1 * np.sin(th) * np.sin(ph)))
    top, bot = len(pos), len(pos) + 1
    pos += [(0, 1.55, 0), (0, 1.35, 0)]
    for t in range(n - 2):
        for k in range(n * 2):
            i, j = head0 + t * n * 2 + k, head0 + t * n * 2 + (k + 1) % (n * 2)
            tris += [(i, j + n * 2, j), (i, i + n * 2, j + n * 2)]
    last = head0 + (n - 2) * n * 2
    for k in range(n * 2):
        tris.append((top, head0 + k, head0 + (k + 1) % (n * 2)))
        tris.append((bot, last + (k + 1) % (n * 2), last + k))
    pos = np.array(pos, np.float32)
    tris = np.array(tris, np.int64)
    # make every triangle face outwards: from the head's centre, the middle of the tube for its caps, else the tube's axis
    cm = pos[tris].mean(1)
    cen = np.stack([np.zeros(len(tris)), cm[:, 1], np.zeros(len(tris))], 1)
    caps = np.isin(tris, [head0 - 2, head0 - 1]).any(1)
    cen[caps] = (0, 0.8, 0)
    cen[cm[:, 1] > 1.34] = (0, 1.45, 0)
    nrm = np.cross(pos[tris[:, 1]] - pos[tris[:, 0]], pos[tris[:, 2]] - pos[tris[:, 0]])
    flip = np.einsum('ij,ij->i', nrm, cm - cen) < 0
    tris[flip] = tris[flip][:, [0, 2, 1]]
    return pos, tris


def box(c, s):
    c, s = np.array(c, np.float32), np.array(s, np.float32)
    p = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], np.float32) * s / 2 + c
    t = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4],
                  [1, 5, 7], [1, 7, 3]], np.int64)
    return p, t


def body_colour(y):
    """the painted colour of the body at height y (linear RGBA)"""
    return np.stack([0.2 + 0.5 * (y - 0.3), 0.6 - 0.3 * (y - 0.3), np.full_like(y, 0.5), np.ones_like(y)], -1).astype(np.float32)


def picture_rows():
    """the old projected picture: 64 x 64, its colour changes down the picture only"""
    v = (np.arange(64) + 0.5) / 64
    rows = np.stack([0.9 - 0.4 * v, 0.5 + 0.4 * v, 0.8 * np.ones_like(v)], 1)
    return np.repeat(rows[:, None, :], 64, 1)


def make_figure(path):
    from PIL import Image
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0, 4]}], 'nodes': [], 'meshes': [], 'accessors': [],
           'bufferViews': [], 'buffers': [{'byteLength': 0}]}
    binc = bytearray()

    def prim(pos, tris, colour=None, uv=None, joints=None, weights=None, target=None, material=0):
        nrm = pos - pos.mean(0)
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-9)[:, None]
        a = {'POSITION': acc_add(doc, binc, pos, 'VEC3'), 'NORMAL': acc_add(doc, binc, nrm.astype(np.float32), 'VEC3')}
        if colour is not None:
            a['COLOR_0'] = acc_add(doc, binc, colour, 'VEC4')
        if uv is not None:
            a['TEXCOORD_0'] = acc_add(doc, binc, uv.astype(np.float32), 'VEC2')
        a['JOINTS_0'] = acc_add(doc, binc, joints, 'VEC4', 5121)
        a['WEIGHTS_0'] = acc_add(doc, binc, weights.astype(np.float32), 'VEC4')
        p = {'attributes': a, 'indices': acc_add(doc, binc, tris.astype(np.uint32).reshape(-1, 1), 'SCALAR', 5125), 'material': material}
        if target is not None:
            p['targets'] = [{'POSITION': acc_add(doc, binc, target.astype(np.float32), 'VEC3')}]
        return p

    def skin_of(pos):
        j = np.zeros((len(pos), 4), np.uint8)
        j[:, 1] = 1
        w = np.zeros((len(pos), 4), np.float32)
        up = np.clip((pos[:, 1] - 0.7) / 0.2, 0, 1)
        w[:, 0], w[:, 1] = 1 - up, up
        return j, w
    pos, tris = tube_and_head()
    uv = np.stack([pos[:, 2] + 0.5, 1.0 - pos[:, 1] / 1.6], 1)            # seen from the front: front and back share texels
    tgt = np.zeros_like(pos)
    tgt[pos[:, 1] > 1.36, 0] = 0.01
    j, w = skin_of(pos)
    body = prim(pos, tris, body_colour(pos[:, 1]), uv, j, w, tgt, 0)
    mp, mt = box((0.07, 1.42, 0), (0.03, 0.02, 0.05))
    j, w = skin_of(mp)
    mouth = prim(mp, mt, None, None, j, w, np.zeros_like(mp), material=1)
    hands = []
    for x in (0.25, -0.25):
        hp, ht = box((x, 0.8, 0), (0.06, 0.12, 0.03))
        j, w = skin_of(hp)
        hands.append(prim(hp, ht, np.tile([[0.8, 0.55, 0.45, 1.0]], (8, 1)).astype(np.float32), None, j, w, material=2))
    doc['meshes'] = [{'name': 'body', 'primitives': [body, mouth], 'weights': [0.0]},
                     {'name': 'hand_l', 'primitives': [hands[0]]}, {'name': 'hand_r', 'primitives': [hands[1]]}]
    ibm = np.stack([np.eye(4, dtype=np.float32), np.eye(4, dtype=np.float32)])
    ibm[1][3, 1] = -0.8          # column-major: the chest bone sits 0.8 m up
    doc['nodes'] = [{'name': 'figure', 'children': [1, 2, 3]},
                    {'name': 'body', 'mesh': 0, 'skin': 0}, {'name': 'hand_l', 'mesh': 1, 'skin': 0}, {'name': 'hand_r', 'mesh': 2, 'skin': 0},
                    {'name': 'hips', 'children': [5]}, {'name': 'chest', 'translation': [0, 0.8, 0]}]
    doc['skins'] = [{'joints': [4, 5], 'skeleton': 4, 'inverseBindMatrices': acc_add(doc, binc, ibm.reshape(2, 16), 'MAT4')}]
    t = acc_add(doc, binc, np.array([[0.0], [1.0]], np.float32), 'SCALAR')
    doc['accessors'][t].update(min=[0.0], max=[1.0])
    r = acc_add(doc, binc, np.array([[0, 0, 0, 1], [0, 0, 0.2588, 0.9659]], np.float32), 'VEC4')
    doc['animations'] = [{'name': 'lean', 'samplers': [{'input': t, 'output': r, 'interpolation': 'LINEAR'}],
                          'channels': [{'sampler': 0, 'target': {'node': 5, 'path': 'rotation'}}]}]
    b = io.BytesIO()
    Image.fromarray(np.round(picture_rows() * 255).astype(np.uint8)).save(b, 'PNG')
    data = b.getvalue()
    while len(binc) % 4:
        binc.append(0)
    doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(binc), 'byteLength': len(data)})
    binc.extend(data)
    doc['images'] = [{'bufferView': len(doc['bufferViews']) - 1, 'mimeType': 'image/png'}]
    doc['textures'] = [{'source': 0}]
    doc['materials'] = [{'name': 'body', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0}},
                        {'name': 'mouth_inside', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [0.16, 0.04, 0.04, 1]}},
                        {'name': 'skin', 'pbrMetallicRoughness': {'metallicFactor': 0}}]
    write_glb(path, doc, binc)


def tri_data(doc, binc, pr, key):
    t = acc_read(doc, binc, pr['indices'], as_float=False).reshape(-1, 3).astype(np.int64)
    return acc_read(doc, binc, pr['attributes'][key] if key in pr['attributes'] else pr['targets'][0]['POSITION'], as_float=False)[t]


def picture(doc, binc, pr):
    from PIL import Image
    t = doc['materials'][pr['material']]['pbrMetallicRoughness']['baseColorTexture']['index']
    return np.asarray(Image.open(io.BytesIO(M._image_bytes(doc, binc, t))).convert('RGB'), np.float32) / 255.0


def uv_at(doc, binc, pr, points, facing):
    """the new texture place of surface points: in the triangle facing `facing` whose plane holds the point"""
    t = acc_read(doc, binc, pr['indices'], as_float=False).reshape(-1, 3).astype(np.int64)
    pos = acc_read(doc, binc, pr['attributes']['POSITION']).astype(np.float64)
    uv = acc_read(doc, binc, pr['attributes']['TEXCOORD_0']).astype(np.float64)
    n, _ = M.tri_normals(pos, t)
    out = []
    for p, f in zip(points, facing):
        cand = np.nonzero(n @ f > 0.95)[0]
        a, b, c = pos[t[cand, 0]], pos[t[cand, 1]], pos[t[cand, 2]]
        v0, v1, v2 = b - a, c - a, p - a
        d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
        d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
        den = d00 * d11 - d01 * d01
        l1 = (d11 * d20 - d01 * d21) / den
        l2 = (d00 * d21 - d01 * d20) / den
        l0 = 1 - l1 - l2
        k = np.argmax(np.minimum(np.minimum(l0, l1), l2))
        i = cand[k]
        out.append(l0[k] * uv[t[i, 0]] + l1[k] * uv[t[i, 1]] + l2[k] * uv[t[i, 2]])
    return np.array(out)


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = Path(tempfile.mkdtemp())
        cls.src = cls.td / 'figure.glb'
        make_figure(cls.src)
        cls.out = cls.td / 'laid.glb'
        cls.rep = M.layout(cls.src, cls.out, density=1024, log=lambda *_: None)
        cls.d0, cls.b0 = read_glb(cls.src)
        cls.d1, cls.b1 = read_glb(cls.out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.td, ignore_errors=True)

    def test_every_part_has_a_layout(self):
        self.assertEqual(sorted(self.rep), ['body', 'hand_l', 'hand_r', 'mouth_inside'])
        self.assertEqual(self.rep['body']['replaced'], 'a projection of the pictures')
        self.assertEqual(self.rep['hand_l']['replaced'], 'none')
        for name, r in self.rep.items():
            self.assertLess(r['overlap'], 0.005, name)
            self.assertLess(r['stretch_p95'], 1.25, (name, r))
            self.assertGreater(r['scale_p5'], 0.85, (name, r))
        for m in self.d1['meshes']:
            for i, pr in enumerate(m['primitives']):
                self.assertIn('TEXCOORD_0', pr['attributes'])
                self.assertNotIn('COLOR_0', pr['attributes'])
                self.assertIn(str(i), m['extras']['material3d_layout'])
        self.assertEqual(M.measure(self.out)['body']['overlap'], self.rep['body']['overlap'])

    def test_bones_weights_clip_shape_names_and_size_stay(self):
        self.assertEqual([n.get('name') for n in self.d0['nodes']], [n.get('name') for n in self.d1['nodes']])
        self.assertEqual([m['name'] for m in self.d0['meshes']], [m['name'] for m in self.d1['meshes']])
        self.assertEqual(self.d0['skins'][0]['joints'], self.d1['skins'][0]['joints'])
        np.testing.assert_array_equal(acc_read(self.d0, self.b0, self.d0['skins'][0]['inverseBindMatrices']),
                                      acc_read(self.d1, self.b1, self.d1['skins'][0]['inverseBindMatrices']))
        a0, a1 = self.d0['animations'][0], self.d1['animations'][0]
        self.assertEqual((a0['name'], a0['channels']), (a1['name'], a1['channels']))
        for k in ('input', 'output'):
            np.testing.assert_array_equal(acc_read(self.d0, self.b0, a0['samplers'][0][k]), acc_read(self.d1, self.b1, a1['samplers'][0][k]))
        for m0, m1 in zip(self.d0['meshes'], self.d1['meshes']):
            self.assertEqual(m0.get('weights'), m1.get('weights'))
            for p0, p1 in zip(m0['primitives'], m1['primitives']):
                for key in ('POSITION', 'NORMAL', 'JOINTS_0', 'WEIGHTS_0', 'target'):
                    if key == 'target' and 'targets' not in p0:
                        self.assertNotIn('targets', p1)
                        continue
                    np.testing.assert_array_equal(tri_data(self.d0, self.b0, p0, key), tri_data(self.d1, self.b1, p1, key), key)
        p0 = self.d0['meshes'][0]['primitives'][0]
        p1 = self.d1['meshes'][0]['primitives'][0]
        np.testing.assert_array_equal(tri_data(self.d0, self.b0, p0, 'COLOR_0'), tri_data(self.d1, self.b1, p1, '_PAINTED_COLOR'))

    def test_the_picture_shows_the_old_colours(self):
        pr = self.d1['meshes'][0]['primitives'][0]
        img = picture(self.d1, self.b1, pr)
        t = acc_read(self.d1, self.b1, pr['indices'], as_float=False).reshape(-1, 3).astype(np.int64)
        pos = acc_read(self.d1, self.b1, pr['attributes']['POSITION'])
        uv = acc_read(self.d1, self.b1, pr['attributes']['TEXCOORD_0'])
        c = pos[t].mean(1)
        got = M.bilinear(img, uv[t].mean(1))
        old = M.bilinear(picture_rows().astype(np.float32), np.stack([c[:, 2] + 0.5, 1 - c[:, 1] / 1.6], 1))
        want = M.to_srgb(body_colour(c[:, 1])[:, :3] * M.to_lin(old))
        err = np.abs(got - want).max(1)
        self.assertLess(np.percentile(err, 99), 4 / 255, np.percentile(err, [50, 99, 100]))
        for mi, want in ((0, (0.16, 0.04, 0.04)), (1, (0.8, 0.55, 0.45)), (2, (0.8, 0.55, 0.45))):
            pr = self.d1['meshes'][mi]['primitives'][1 if mi == 0 else 0]
            img = picture(self.d1, self.b1, pr)
            np.testing.assert_allclose(img.reshape(-1, 3).mean(0), M.to_srgb(np.array(want)), atol=2 / 255)

    def test_a_checker_of_10_cm_changes_every_5_cm(self):
        maps = M.checker(self.td / 'checker', squares=2)
        out = self.td / 'checker.glb'
        rep = M.swatch(self.out, 'body', maps, 10, out, log=lambda *_: None)
        self.assertEqual(rep['maps'], ['basecolor'])
        d, b = read_glb(out)
        pr = d['meshes'][0]['primitives'][0]
        img = picture(d, b, pr)
        blue = lambda c: c[:, 2] - c[:, 0] > 0.3   # noqa: E731
        # up the front of the body, in the middle of each 5 cm square
        ys = 0.6 + 0.05 * np.arange(8) + 0.025
        pts = np.stack([np.full(8, R * np.cos(0.04)), ys, np.full(8, R * np.sin(0.04))], 1)
        uv = uv_at(d, b, pr, pts, [np.array([1.0, 0, 0])] * 8)
        up = blue(M.bilinear(img, uv))
        self.assertTrue(all(up[k] != up[k + 1] for k in range(7)), up)
        # round the body at one height, 5 cm apart along the surface, on the side facing +X and on the one facing +Z
        for f in (np.array([1.0, 0, 0]), np.array([0, 0, 1.0])):
            ang = np.arctan2(f[2], f[0]) + (np.arange(4) - 1.5) * 0.05 / R
            ang = ang[np.abs(ang - np.arctan2(f[2], f[0])) < 0.33]
            pts = np.stack([R * np.cos(ang), np.full(len(ang), 0.8125), R * np.sin(ang)], 1) * [0.999, 1, 0.999]
            face = [np.array([np.cos(a), 0, np.sin(a)]) for a in ang]
            uv = uv_at(d, b, pr, pts, face)
            got = blue(M.bilinear(img, uv))
            self.assertTrue(all(got[k] != got[k + 1] for k in range(len(got) - 1)), (f, got))
        self.assertEqual(d['extras']['material3d']['swatches']['body']['size_cm'], 10)

    def test_normal_roughness_and_metal_go_on_too(self):
        from PIL import Image
        sw = self.td / 'tilted'
        sw.mkdir()
        n = np.zeros((32, 32, 3), np.uint8)
        n[:] = (159, 128, 251)                        # a normal leaning to the swatch's right
        Image.fromarray(n).save(sw / 'tilted_normal.png')
        Image.fromarray(np.full((32, 32), 77, np.uint8)).save(sw / 'tilted_roughness.png')
        Image.fromarray(np.full((32, 32), 255, np.uint8)).save(sw / 'tilted_metallic.png')
        out = self.td / 'tilted.glb'
        rep = M.swatch(self.out, 'hand_l', M.find_maps(sw), 4, out, log=lambda *_: None)
        self.assertEqual(rep['maps'], ['normal', 'roughness', 'metallic'])
        d, b = read_glb(out)
        pr = d['meshes'][1]['primitives'][0]
        mat = d['materials'][pr['material']]
        from PIL import Image as I
        nimg = np.asarray(I.open(io.BytesIO(M._image_bytes(d, b, mat['normalTexture']['index']))).convert('RGB'))
        orm = np.asarray(I.open(io.BytesIO(M._image_bytes(d, b, mat['pbrMetallicRoughness']['metallicRoughnessTexture']['index']))).convert('RGB'))
        lay = d['meshes'][1]['extras']['material3d_layout']['0']
        idx = M.chart_coords(lay, lay['side'])[0]
        self.assertTrue(np.all(np.abs(nimg.reshape(-1, 3)[idx].astype(int) - (159, 128, 251)) <= 2))
        self.assertTrue(np.all(np.abs(orm.reshape(-1, 3)[idx].astype(int) - (255, 77, 255)) <= 1))
        self.assertNotIn('baseColorFactor', [k for k in mat['pbrMetallicRoughness'] if mat['pbrMetallicRoughness'][k] != [1, 1, 1, 1]])

    def test_a_part_that_is_not_there(self):
        with self.assertRaises(SystemExit) as e:
            M.swatch(self.out, 'cape', {'basecolor': 'x.png'}, 10, self.td / 'x.glb')
        self.assertIn('body', str(e.exception))


class Walker(unittest.TestCase):
    def test_the_cc0_walker(self):
        import script3d as S
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists() or not (Path(exe).parent / f'sculpta{S.EXE}').exists():
            self.skipTest('no sheet3d with its engines')
        views = S.find_views(STUDIO / 'projects' / 'cc0_sample' / 'sample_pictures', 'walker')
        cmd = [str(exe), 'build', '--character', '--kind', 'biped', '--height', '1.78']
        for names, flag, ang in S.VIEWS:
            if names[0] in views and flag != '--top':
                cmd += [flag, f'{views[names[0]]}:{ang}' if ang is not None else str(views[names[0]])]
        with tempfile.TemporaryDirectory() as td:
            r = sp.run(cmd + ['--out', td], capture_output=True, text=True, timeout=900)
            self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
            rep = M.layout(Path(td) / 'model.glb', Path(td) / 'laid.glb', log=lambda *_: None)
            self.assertTrue({'body', 'hand_l', 'hand_r', 'hair'} <= set(rep), sorted(rep))
            for name, x in rep.items():
                self.assertLess(x['overlap'], 0.005, name)
                self.assertLess(x['stretch_p95'], 1.25, (name, x))
            d0, _ = read_glb(Path(td) / 'model.glb')
            d1, _ = read_glb(Path(td) / 'laid.glb')
            self.assertEqual(d0['skins'][0]['joints'], d1['skins'][0]['joints'])
            self.assertEqual([n.get('name') for n in d0['nodes']], [n.get('name') for n in d1['nodes']])


if __name__ == '__main__':
    unittest.main()
