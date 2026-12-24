"""The match score at the angle a picture was really drawn from (match_views.py, DECISIONS row 15b-16, step 3).

Drawn "45 degree" pictures are often turned by 30 only. Scored at 45 they cost even a perfect model points.

Run: <venv python> -m unittest tests.test_true_score
"""
import json, struct, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import match_views as M  # noqa: E402


def boxes_glb(path, boxes):
    """a model of plain boxes ((low corner), (high corner))"""
    v, f = [], []
    for lo, hi in boxes:
        n = len(v)
        v += [[(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)]
        for a, b, c, d in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            f += [[n + a, n + b, n + c], [n + a, n + c, n + d]]
    v, f = np.array(v, '<f4'), np.array(f, '<u2')
    binc = v.tobytes() + f.tobytes()
    binc += b'\0' * (-len(binc) % 4)
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}],
           'materials': [{'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [0.6, 0.2, 0.1, 1], 'metallicFactor': 0}}],
           'meshes': [{'primitives': [{'attributes': {'POSITION': 0}, 'indices': 1, 'material': 0}]}],
           'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': len(v), 'type': 'VEC3', 'min': v.min(0).tolist(), 'max': v.max(0).tolist()},
                         {'bufferView': 1, 'componentType': 5123, 'count': f.size, 'type': 'SCALAR'}],
           'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': v.nbytes}, {'buffer': 0, 'byteOffset': v.nbytes, 'byteLength': f.nbytes}],
           'buffers': [{'byteLength': len(binc)}]}
    js = json.dumps(doc).encode()
    js += b' ' * (-len(js) % 4)
    path.write_bytes(struct.pack('<4sIIII', b'glTF', 2, 28 + len(js) + len(binc), len(js), 0x4E4F534A) + js + struct.pack('<II', len(binc), 0x004E4942) + binc)


class TrueScore(unittest.TestCase):
    def test_a_picture_drawn_from_30_degrees_is_scored_from_there(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t)
            # a body with one arm to its left and a long foot in front (it faces x), so that every angle looks different
            boxes_glb(td / 'model.glb', [((-0.2, 0, -0.35), (0.2, 2, 0.35)), ((-0.1, 1.2, -1.0), (0.1, 1.4, -0.35)), ((0.2, 0, -0.2), (0.9, 0.25, 0.2))])
            shots = {'front': 'front', 'left': 'left', 'top': 'top', 'a45': 'y30', 'a-45': 'y-45'}
            r = sp.run(['node', str(HERE.parent / 'tools' / 'sheet_views.mjs'), str(td / 'model.glb'), '--out', str(td), '--id', 'm', '--arms', '0', '--facing', 'x',
                        '--views', ','.join(shots.values())], capture_output=True, text=True, encoding='utf-8', timeout=120)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            (td / 'pics').mkdir()
            for v, s in shots.items():
                (td / f'm_{s}.png').replace(td / 'pics' / f'{v}.png')
            pics = M.pictures(td / 'pics')
            got = M.score(td / 'model.glb', pics)
            true = M.true_score(td / 'model.glb', pics, got)
            (td / 'report.txt').write_text('- so the top view was left out of the shape: it looks taken from close above\n', encoding='utf-8')
            without = M.true_score(td / 'model.glb', {k: pics[k] for k in ('front', 'top')}, got)
        self.assertLess(got['a45']['outline'], true['a45']['outline'] - 4)   # the label is 15 degrees off
        self.assertEqual((true['a45']['at'], true['a-45']['at']), (30, -45))
        self.assertGreater(min(true['a45']['outline'], true['a-45']['outline']), 98)
        self.assertEqual(true['front'], got['front'])
        self.assertIn('top', true)                                       # nobody rejected it
        self.assertNotIn('top', without)                                 # sheet3d did


if __name__ == '__main__':
    unittest.main()
