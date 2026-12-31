"""Step S2: one swatch picture laid on the right parts of a sheet3d model (tools/swatch_sheet.py).

The model is made here as sheet3d writes model_regions.glb: a node "body" whose first region is "bottom", then "skin",
"top" and a "hair" region, and a node "hair" of its own, so that the names "body" and "hair" could each mean two parts.
The swatch picture is drawn here with a light that falls off to one side. Then:
- the four squares are cut in the right order, repeat without an edge, and the slow light is gone;
- each region gets its own square, skin gets none, and sheet3d's names are kept;
- a region whose colour is not its square's is left as it is, unless --map says otherwise;
- the drawn colours stay unless the square's own colours are asked for."""
import io, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import material3d as M  # noqa: E402
import swatch_sheet as S  # noqa: E402
from layers import acc_add, read_glb, write_glb  # noqa: E402

COL = {'shirt': (0.75, 0.2, 0.2), 'trousers': (0.2, 0.3, 0.7), 'shoes': (0.2, 0.15, 0.1), 'hair': (0.7, 0.55, 0.2)}
SKIN = (0.85, 0.65, 0.55)


def tube(y0, y1, r=0.15, seg=24, rings=8):
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    p = np.array([(r * np.cos(t), y, r * np.sin(t)) for y in np.linspace(y0, y1, rings) for t in a], np.float32)
    t = []
    for k in range(rings - 1):
        for i in range(seg):
            a0, b0 = k * seg + i, k * seg + (i + 1) % seg
            t += [(a0, a0 + seg, b0), (b0, a0 + seg, b0 + seg)]
    return p, np.array(t, np.uint32)


def model(path, colours):
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0, 1]}], 'nodes': [{'name': 'body', 'mesh': 0}, {'name': 'hair', 'mesh': 1}],
           'meshes': [{'primitives': []}, {'primitives': []}], 'materials': [], 'accessors': [], 'bufferViews': [], 'buffers': [{'byteLength': 0}]}
    b = bytearray()
    for mesh, name, span in ((0, 'bottom', (0.1, 0.8)), (0, 'skin', (1.4, 1.5)), (0, 'top', (0.8, 1.4)), (0, 'hair', (1.5, 1.6)), (1, 'hair', (1.6, 1.8))):
        p, t = tube(*span)
        n = p * [1, 0, 1]
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        doc['materials'].append({'name': name, 'pbrMetallicRoughness': {'baseColorFactor': [*M.to_lin(np.array(colours[name])).tolist(), 1]}})
        doc['meshes'][mesh]['primitives'].append({'attributes': {
            'POSITION': acc_add(doc, b, p, 'VEC3', 5126), 'NORMAL': acc_add(doc, b, n.astype(np.float32), 'VEC3', 5126)},
            'indices': acc_add(doc, b, t.reshape(-1), 'SCALAR', 5125), 'material': len(doc['materials']) - 1})
    write_glb(path, doc, bytes(b))


def sheet(path, n=256):
    y, x = np.mgrid[0:n, 0:n]
    weave = (1 + 0.15 * np.sign(np.sin(x / 3)) * np.sign(np.sin(y / 3))) * (0.8 + 0.4 * x / n)       # brighter to the right
    q = {k: np.clip(np.array(c) * weave[..., None], 0, 1) for k, c in COL.items()}
    a = np.vstack([np.hstack([q['shirt'], q['trousers']]), np.hstack([q['shoes'], q['hair']])])
    Image.fromarray(np.round(a * 255).astype(np.uint8)).save(path)


def part_pictures(path):
    """{region name: the texels its charts cover}, read from the file itself"""
    doc, b = read_glb(path)
    out = {}
    for node, mi, i, pr in M.parts(doc):
        m = doc['materials'][pr['material']]
        lay = doc['meshes'][mi]['extras']['material3d_layout'][str(i)]
        img = Image.open(io.BytesIO(M._image_bytes(doc, b, m['pbrMetallicRoughness']['baseColorTexture']['index']))).convert('RGB')
        out[f'{node}.{m["name"]}'] = (np.asarray(img, np.float64).reshape(-1, 3)[M.chart_coords(lay, lay['side'])[0]] / 255, 'normalTexture' in m)
    return out


class Swatches(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        self.right = {'top': COL['shirt'], 'bottom': COL['trousers'], 'hair': COL['hair'], 'skin': SKIN}
        sheet(self.d / 's.png')

    def run_on(self, colours, **kw):
        model(self.d / 'm.glb', colours)
        r = S.apply(self.d / 'm.glb', self.d / 's.png', self.d / 'o.glb', log=lambda *_: None, density=256.0, **kw)
        return r, part_pictures(self.d / 'o.glb')

    def test_squares(self):
        r = S.split(self.d / 's.png', self.d / 'maps', log=lambda *_: None)
        self.assertEqual(set(r), set(COL))
        for k, c in COL.items():
            img = np.asarray(Image.open(self.d / 'maps' / k / f'{k}_basecolor.png'), np.float64) / 255
            np.testing.assert_allclose(img.reshape(-1, 3).mean(0), c, atol=0.03)
            w = img.shape[1] // 4
            self.assertLess(abs(img[:, :w].mean() - img[:, -w:].mean()) / img.mean(), 0.08, f'{k}: the light still falls off')
            two = np.hstack([img, img])                 # laid twice side by side: the seam is no stronger than the weave
            step = np.abs(np.diff(two, axis=1)).mean((0, 2))
            self.assertLess(step[img.shape[1] - 1], 1.5 * step.max() if step.max() == step[img.shape[1] - 1] else step.max() + 1e-9)

    def test_right_parts(self):
        r, p = self.run_on(self.right)
        self.assertEqual({k: v['square'] for k, v in r['laid'].items()},
                         {'body.bottom': 'trousers', 'body.top': 'shirt', 'body.hair': 'hair', 'hair.hair': 'hair'})
        self.assertEqual(set(p), {'body.bottom', 'body.skin', 'body.top', 'body.hair', 'hair.hair'})
        for k, (tex, has_normal) in p.items():
            np.testing.assert_allclose(tex.mean(0), self.right[k.split('.')[1]], atol=0.05, err_msg=k)
            self.assertEqual(has_normal, k != 'body.skin', k)
            self.assertEqual(tex.std(0).max() > 0.02, k != 'body.skin', f'{k}: weave')

    def test_other_colour_is_left(self):
        green = {**self.right, 'top': (0.1, 0.6, 0.2)}
        r, p = self.run_on(green)
        self.assertIn('body.top', r['left'])
        self.assertFalse(p['body.top'][1])
        r, p = self.run_on(green, chosen={'top': 'shirt'})
        self.assertIn('body.top', r['laid'])
        np.testing.assert_allclose(p['body.top'][0].mean(0), green['top'], atol=0.05)          # the drawn colour stays
        r, p = self.run_on(green, chosen={'top': 'shirt'}, flat=True)
        np.testing.assert_allclose(p['body.top'][0].mean(0), COL['shirt'], atol=0.05)          # the square's own colour

    def test_plain_refusals(self):
        model(self.d / 'm.glb', self.right)
        with self.assertRaisesRegex(SystemExit, 'no region collar'):
            S.apply(self.d / 'm.glb', self.d / 's.png', self.d / 'o.glb', chosen={'collar': 'shirt'}, log=lambda *_: None)
        Image.new('RGB', (600, 300)).save(self.d / 'wide.png')
        with self.assertRaisesRegex(SystemExit, 'square'):
            S.split(self.d / 'wide.png', self.d / 'maps')


if __name__ == '__main__':
    unittest.main()
