"""Clothes and hair as their own pieces (tools/layers.py), on made-up skinned tubes: no sheet3d needed.

Run: <venv python> -m unittest tests.test_layers
"""
import json, struct, sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import layers as LY  # noqa: E402
import json_patch  # noqa: E402

SKIN = (0.30, 0.42, 0.30)       # a green-grey skin, the same in both sets
SUIT = (0.35, 0.35, 0.35)       # the base set's grey suit
CLOTH = (0.45, 0.18, 0.06)      # a brown shirt
HAIR = (0.05, 0.03, 0.02)


def tube(radius_at, colour_at, rings=60, seg=24, height=2.0):
    ys = np.linspace(0, height, rings)
    pos, col = [], []
    for y in ys:
        for k in range(seg):
            a = 2 * np.pi * k / seg
            r = radius_at(y)
            pos.append([r * np.cos(a), y, r * np.sin(a)]); col.append(list(colour_at(y)) + [1.0])
    tris = []
    for i in range(rings - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            tris += [(a, b + seg, b), (a, a + seg, b + seg)]
    return np.array(pos, np.float32), np.array(col, np.float32), np.array(tris, np.uint32)


def skinned_glb(path, parts):
    """parts: [(name, pos, col, tris)], one primitive each, on a skin of spine (0 m), neck (1.5 m), head (1.7 m)"""
    binc = bytearray()
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0, 1]}], 'accessors': [], 'bufferViews': [],
           'nodes': [{'name': 'body', 'mesh': 0, 'skin': 0}, {'name': 'spine', 'children': [2]},
                     {'name': 'neck', 'translation': [0, 1.5, 0], 'children': [3]}, {'name': 'head', 'translation': [0, 0.2, 0]}],
           'materials': [], 'meshes': [{'primitives': []}]}
    ys = {1: 0.0, 2: 1.5, 3: 1.7}
    ibm = np.stack([np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, -ys[j], 0, 1]], np.float32) for j in (1, 2, 3)])
    doc['skins'] = [{'joints': [1, 2, 3], 'inverseBindMatrices': LY.acc_add(doc, binc, ibm.reshape(3, 16), 'MAT4')}]
    for name, pos, col, tris in parts:
        jt = np.zeros((len(pos), 4), np.uint8)
        jt[:, 0] = np.where(pos[:, 1] > 1.6, 2, np.where(pos[:, 1] > 1.4, 1, 0))
        w = np.zeros((len(pos), 4), np.float32); w[:, 0] = 1
        doc['materials'].append({'name': name, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1]}})
        doc['meshes'][0]['primitives'].append({'attributes': {
            'POSITION': LY.acc_add(doc, binc, pos, 'VEC3'), 'NORMAL': LY.acc_add(doc, binc, LY.normals(pos, tris.astype(np.int64)), 'VEC3'),
            'COLOR_0': LY.acc_add(doc, binc, col, 'VEC4'), 'JOINTS_0': LY.acc_add(doc, binc, jt, 'VEC4', 5121),
            'WEIGHTS_0': LY.acc_add(doc, binc, w, 'VEC4')},
            'indices': LY.acc_add(doc, binc, tris.reshape(-1, 1), 'SCALAR', 5125), 'material': len(doc['materials']) - 1})
    LY.write_glb(path, doc, binc)


def clothed():
    r = lambda y: 0.15 + (0.012 if 0.6 <= y <= 1.3 else 0) + (0.06 if y > 1.8 else 0)
    c = lambda y: CLOTH if 0.6 <= y <= 1.3 else HAIR if y > 1.8 else SKIN
    return tube(r, c)


def base():
    return tube(lambda y: 0.15, lambda y: SUIT if 0.6 <= y <= 1.3 else SKIN)


def textured(path, src):
    """the same model coloured by a texture instead (white vertex colours, UVs, an sRGB PNG), as sheet3d writes a model
    built with pictures taken at an angle: the texture's rows run up the tube, so a row's colour is the height's"""
    import io
    from PIL import Image
    doc, binc = LY.read_glb(src)
    for pr in doc['meshes'][0]['primitives']:
        pos = LY.acc_read(doc, binc, pr['attributes']['POSITION'])
        pr['attributes']['COLOR_0'] = LY.acc_add(doc, binc, np.ones((len(pos), 4), np.float32), 'VEC4')
        pr['attributes']['TEXCOORD_0'] = LY.acc_add(doc, binc, np.stack([np.full(len(pos), 0.5), 1 - pos[:, 1] / 2.0], 1).astype(np.float32), 'VEC2')
    rows = 256
    srgb = lambda c: [round(255 * (x * 12.92 if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055)) for x in c]
    col = lambda y: CLOTH if 0.6 <= y <= 1.3 else HAIR if y > 1.8 else SKIN
    img = np.array([[srgb(col(2.0 * (1 - (r + 0.5) / rows)))] * 4 for r in range(rows)], np.uint8)
    buf = io.BytesIO(); Image.fromarray(img).save(buf, 'PNG'); raw = buf.getvalue()
    while len(binc) % 4:
        binc.append(0)
    doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(binc), 'byteLength': len(raw)}); binc.extend(raw)
    doc['images'] = [{'bufferView': len(doc['bufferViews']) - 1, 'mimeType': 'image/png'}]
    doc['textures'] = [{'source': 0}]
    for pr in doc['meshes'][0]['primitives']:
        doc['materials'][pr['material']]['pbrMetallicRoughness']['baseColorTexture'] = {'index': 0}
    LY.write_glb(path, doc, binc)


class T(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        skinned_glb(self.d / 'clothed.glb', [('body', *clothed())])
        skinned_glb(self.d / 'base.glb', [('body', *base())])

    def piece(self, path, name):
        doc, binc = LY.read_glb(path)
        m = next(m for m in doc['meshes'] if m['name'] == name)
        a = m['primitives'][0]['attributes']
        return LY.acc_read(doc, binc, a['POSITION']), LY.acc_read(doc, binc, a['COLOR_0']), doc

    def test_from_the_base_body(self):
        rep = LY.split(self.d / 'clothed.glb', self.d / 'out.glb', base=self.d / 'base.glb')
        self.assertEqual([p['name'] for p in rep['pieces']], ['body', 'clothes', 'hair'])
        cp, cc, doc = self.piece(self.d / 'out.glb', 'clothes')
        self.assertTrue(0.55 <= cp[:, 1].min() and cp[:, 1].max() <= 1.35, 'the clothes are the shirt band')
        hp, _, _ = self.piece(self.d / 'out.glb', 'hair')
        self.assertGreater(hp[:, 1].min(), 1.7)
        bp, bc, _ = self.piece(self.d / 'out.glb', 'body')
        band = (bp[:, 1] > 0.7) & (bp[:, 1] < 1.2)
        self.assertLess(np.linalg.norm(bp[band][:, [0, 2]], axis=1).max(), 0.15 + 1e-3, 'the body stays under the shirt')
        arm = bp[:, 1] < 0.5
        self.assertTrue(np.allclose(bc[arm, :3], SKIN, atol=0.02), 'bare skin keeps its colour')
        # every piece on the one skin, and listed for the cloth and hair steps
        self.assertEqual({n.get('skin') for n in doc['nodes'] if 'mesh' in n}, {0})
        self.assertEqual(doc['extras']['layers']['pieces'], ['body', 'clothes', 'hair'])
        self.assertEqual(LY.show(self.d / 'out.glb')['layers']['mode'], 'base')

    def test_a_speck_of_skin_colour_makes_no_hole_in_a_garment(self):
        pos, col, tris = tube(lambda y: 0.15, lambda y: CLOTH if 0.6 <= y <= 1.3 else SKIN, rings=400, seg=160)
        speck = np.linalg.norm(pos - (0.15, 0.95, 0), axis=1) < 0.02
        col[speck, :3] = SUIT                                                  # the colour of the base body there
        skinned_glb(self.d / 'speck.glb', [('body', pos, col, tris)])
        LY.split(self.d / 'speck.glb', self.d / 'out.glb', base=self.d / 'base.glb')
        cp, _, _ = self.piece(self.d / 'out.glb', 'clothes')
        self.assertGreater(int(speck.sum()), 12)
        self.assertLess(np.linalg.norm(cp - (0.15, 0.95, 0), axis=1).min(), 0.012, 'the garment goes on over the speck')

    def test_from_colour_parts_after_a_build(self):
        p, c, t = clothed()
        cen = p[t].mean(1)
        shirt = (cen[:, 1] >= 0.6) & (cen[:, 1] <= 1.3)
        skinned_glb(self.d / 'regions.glb', [('skin', p, c, t[~shirt]), ('top', p, c, t[shirt])])
        self.assertEqual([x['name'] for x in LY.parts(self.d / 'regions.glb')], ['skin', 'top'])
        with self.assertRaises(SystemExit):
            LY.split(self.d / 'clothed.glb', self.d / 'out.glb', regions=self.d / 'regions.glb', clothes=['shirt'])
        rep = LY.split(self.d / 'clothed.glb', self.d / 'out.glb', regions=self.d / 'regions.glb', clothes=['top'])
        self.assertEqual([(x['name'], x['triangles']) for x in rep['pieces']], [('body', len(t)), ('clothes', int(shirt.sum()))])
        cp, _, _ = self.piece(self.d / 'out.glb', 'clothes')
        self.assertGreater(np.linalg.norm(cp[:, [0, 2]], axis=1).min(), 0.157, 'lifted off the body (0.004 of the height)')

    def test_hair_the_model_came_with_is_kept_and_not_cut_out_twice(self):
        """sheet3d builds people with the hair as a node of its own over a skull (skull.rs)"""
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            skinned_glb(td / 'm.glb', [('model', *clothed())]); skinned_glb(td / 'b.glb', [('model', *base())])
            doc, binc = LY.read_glb(td / 'm.glb'); binc = bytearray(binc)
            cap = tube(lambda y: 0.22 if y > 1.8 else 0.0, lambda y: HAIR)
            skinned_glb(td / 'cap.glb', [('hair', *cap)])
            _, a, t, _ = LY.skinned_mesh(*LY.read_glb(td / 'cap.glb'))
            doc['meshes'].append({'primitives': [{'attributes': {
                'POSITION': LY.acc_add(doc, binc, a['POSITION'], 'VEC3'), 'NORMAL': LY.acc_add(doc, binc, a['NORMAL'], 'VEC3'),
                'JOINTS_0': LY.acc_add(doc, binc, a['JOINTS_0'], 'VEC4', 5121), 'WEIGHTS_0': LY.acc_add(doc, binc, a['WEIGHTS_0'], 'VEC4')},
                'indices': LY.acc_add(doc, binc, t.astype(np.uint32).reshape(-1, 1), 'SCALAR', 5125)}]})
            doc['nodes'].append({'name': 'hair', 'mesh': 1, 'skin': 0}); doc['scenes'][0]['nodes'].append(len(doc['nodes']) - 1)
            LY.write_glb(td / 'm.glb', doc, bytes(binc))
            for how in ({'base': td / 'b.glb'}, {'regions': td / 'm.glb', 'clothes': ['model'], 'hair': ['model']}):
                rep = LY.split(td / 'm.glb', td / 'out.glb', **how)
                names = [n['name'] for n in LY.read_glb(td / 'out.glb')[0]['nodes'] if 'mesh' in n]
                self.assertEqual(sorted(names), ['body', 'clothes', 'hair'], how)
                self.assertEqual({p['name']: p['triangles'] for p in rep['pieces']}['hair'], len(t), 'the hair is not the one the model came with')

    def test_the_scalp_is_the_skull_under_the_hair_and_nothing_below_it(self):
        """long hair touches the cheeks and the back too, and none grows there"""
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            head = lambda r: tube(lambda y: r, lambda y: SKIN, rings=160, seg=64)
            p, c, t = head(0.15)                                             # its points twice along seams, in patches of 32 triangles
            patch = np.arange(len(t)) // 32; key, back = np.unique(np.c_[np.repeat(patch, 3), t.ravel()], axis=0, return_inverse=True)
            skinned_glb(td / 'm.glb', [('model', p[key[:, 1]], c[key[:, 1]], back.reshape(-1, 3).astype(np.uint32))])
            with self.assertRaises(SystemExit):
                LY.scalp(td / 'm.glb', td / 'none.glb')                        # no hair of its own
            doc, binc = LY.read_glb(td / 'm.glb'); binc = bytearray(binc)
            # hair all round from 1 m up, closed on the skull; its inside faces the skull
            (p, c, t), (q, _, _) = head(0.15), head(0.20)
            t = t[p[t][:, :, 1].min(1) > 1.0]; n = LY.normals(p, t.astype(np.int64))
            hole = (abs(p[:, 1] - 1.9) < 0.013) & (p[:, 0] > 0.148)                # a speck the hair does not touch
            inner = np.where(hole[:, None], p * (1.12, 1, 1.12), p)
            doc['meshes'].append({'primitives': [{'attributes': {
                'POSITION': LY.acc_add(doc, binc, np.r_[inner, q].astype(np.float32), 'VEC3'), 'NORMAL': LY.acc_add(doc, binc, np.r_[-n, n].astype(np.float32), 'VEC3')},
                'indices': LY.acc_add(doc, binc, np.r_[t[:, ::-1], t + len(p)].astype(np.uint32).reshape(-1, 1), 'SCALAR', 5125)}]})
            doc['nodes'].append({'name': 'hair', 'mesh': 1, 'skin': 0}); doc['scenes'][0]['nodes'].append(len(doc['nodes']) - 1)
            LY.write_glb(td / 'm.glb', doc, bytes(binc))
            LY.scalp(td / 'm.glb', td / 'out.glb')
            d, b = LY.read_glb(td / 'out.glb')
            node = next(x for x in d['nodes'] if x['name'] == 'scalp'); a = d['meshes'][node['mesh']]['primitives'][0]
            v, w, j = (LY.acc_read(d, b, a['attributes'][k], k != 'JOINTS_0') for k in ('POSITION', 'WEIGHTS_0', 'JOINTS_0'))
            tri = v[LY.acc_read(d, b, a['indices'], False).reshape(-1, 3).astype(int)]
        self.assertEqual(node['skin'], 0); self.assertAlmostEqual(float(np.linalg.norm(v[:, [0, 2]], axis=1).max()), 0.15, places=5)
        self.assertTrue((w.sum(1) > 0.99).all() and (j[v[:, 1] > 1.7][:, 0] == 2).all(), 'the scalp moves with the head')
        eyes, nape = 2 - 0.71 * 0.3, 2 - (0.71 - 0.42) * 0.3 - 2 * 0.42 * 0.3      # the head is 0.3 m wide
        self.assertAlmostEqual(float(v[v[:, 0] > 0.05][:, 1].min()), eyes, delta=0.03, msg='in front no lower than the eyes')
        self.assertAlmostEqual(float(v[:, 1].min()), nape, delta=0.03, msg='behind down to the nape')
        area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1).sum() / 2
        whole = np.pi * 0.15 * ((2 - eyes) + (2 - nape))
        self.assertAlmostEqual(area / whole, 1, delta=0.06, msg='no holes in it')

    def test_a_piece_with_its_own_material_stays_with_the_body(self):
        p, c, t = clothed()
        skinned_glb(self.d / 'mouth.glb', [('body', p, c, t), ('mouth_inside', p[:30], c[:30], np.array([[0, 1, 2]], np.uint32))])
        doc, binc = LY.read_glb(self.d / 'mouth.glb')
        del doc['meshes'][0]['primitives'][1]['attributes']['COLOR_0']
        LY.write_glb(self.d / 'mouth.glb', doc, binc)
        LY.split(self.d / 'mouth.glb', self.d / 'out.glb', base=self.d / 'base.glb')
        doc, _ = LY.read_glb(self.d / 'out.glb')
        body = next(m for m in doc['meshes'] if m['name'] == 'body')
        self.assertEqual(len(body['primitives']), 2)
        self.assertEqual(doc['materials'][body['primitives'][1]['material']]['name'], 'mouth_inside')


    def test_a_textured_model_keeps_its_colours(self):
        textured(self.d / 'tex.glb', self.d / 'clothed.glb')
        # colour parts: the pieces keep the UVs and the texture
        p, c, t = clothed()
        cen = p[t].mean(1)
        shirt = (cen[:, 1] >= 0.6) & (cen[:, 1] <= 1.3)
        skinned_glb(self.d / 'regions.glb', [('skin', p, c, t[~shirt]), ('top', p, c, t[shirt])])
        textured(self.d / 'regions.glb', self.d / 'regions.glb')
        LY.split(self.d / 'tex.glb', self.d / 'out.glb', regions=self.d / 'regions.glb', clothes=['top'])
        doc, _ = LY.read_glb(self.d / 'out.glb')
        for m in doc['meshes']:
            self.assertIn('TEXCOORD_0', m['primitives'][0]['attributes'], m['name'])
            self.assertIn('baseColorTexture', doc['materials'][m['primitives'][0]['material']]['pbrMetallicRoughness'])
        # the base body: the texture goes into the vertex colours, so bare skin and the shirt keep their colours
        rep = LY.split(self.d / 'tex.glb', self.d / 'out2.glb', base=self.d / 'base.glb')
        self.assertTrue(rep.get('texture_baked'))
        cp, cc, doc = self.piece(self.d / 'out2.glb', 'clothes')
        self.assertTrue(np.allclose(np.median(cc[:, :3], 0), CLOTH, atol=0.03))
        bp, bc, _ = self.piece(self.d / 'out2.glb', 'body')
        self.assertTrue(np.allclose(np.median(bc[bp[:, 1] < 0.5, :3], 0), SKIN, atol=0.03))
        self.assertNotIn('baseColorTexture', json.dumps(doc['materials']))

class Patch(unittest.TestCase):
    RAW = '{\n  "id": "x",\n  "characters": [\n    {\n      "id": "a", "kind": "biped", "height_m": 1,\n      "notes": "n"\n    }\n  ]\n}\n'

    def test_keeps_the_layout(self):
        a = json_patch.update(self.RAW, ['characters', 'id=a'], {'layers': 'base', 'kind': 'quadruped'})
        self.assertIn('"id": "a", "kind": "quadruped", "height_m": 1,', a)
        self.assertIn('      "notes": "n",\n      "layers": "base"\n', a)
        self.assertEqual(json_patch.update(a, ['characters', 'id=a'], {'layers': None, 'kind': 'biped'}), self.RAW)
        self.assertEqual(json.loads(json_patch.update(self.RAW, [], {'hold_s': 0.5}))['hold_s'], 0.5)


if __name__ == '__main__':
    unittest.main()
