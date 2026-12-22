"""Lighter copies of models (tools/mesh_quality.py) and how the godot step uses them.

Run: <venv python> -m unittest tests.test_mesh_quality
"""
import json, struct, sys, tempfile, types, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import mesh_quality as Q  # noqa: E402
import script3d as S  # noqa: E402


def ball(path, n=100, speck=False):
    """a skinned, coloured ball with one clip; speck adds a tiny second material that a low copy loses"""
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, n + 1), np.linspace(0, np.pi, n + 1))
    pos = np.stack([np.sin(v) * np.cos(u), np.cos(v), np.sin(v) * np.sin(u)], -1).reshape(-1, 3).astype('<f4')
    i = (np.arange(n)[:, None] * (n + 1) + np.arange(n)).ravel()
    tri = np.concatenate([np.stack([i, i + 1, i + n + 1], 1), np.stack([i + 1, i + n + 2, i + n + 1], 1)]).astype('<u4')
    blobs, views, acc = b'', [], []

    def add(a, ctype, kind, **kw):
        nonlocal blobs
        views.append({'buffer': 0, 'byteOffset': len(blobs), 'byteLength': a.nbytes})
        acc.append({'bufferView': len(views) - 1, 'componentType': ctype, 'count': len(a), 'type': kind, **kw})
        blobs += a.tobytes() + b'\0' * (-a.nbytes % 4)
        return len(acc) - 1
    w = np.zeros((len(pos), 4), '<f4'); w[:, 0] = 1
    at = {'POSITION': add(pos, 5126, 'VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()), 'NORMAL': add(pos, 5126, 'VEC3'),
          'COLOR_0': add(np.abs(pos), 5126, 'VEC3'), 'JOINTS_0': add((w * 0).astype('u1'), 5121, 'VEC4'), 'WEIGHTS_0': add(w, 5126, 'VEC4')}
    prims = [{'attributes': at, 'indices': add(tri.ravel(), 5125, 'SCALAR'), 'material': 0}]
    if speck:
        p = (np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]]) * 1e-5).astype('<f4')
        prims.append({'attributes': {'POSITION': add(p, 5126, 'VEC3', min=p.min(0).tolist(), max=p.max(0).tolist())},
                      'indices': add(np.array([0, 1, 1], '<u4'), 5125, 'SCALAR'), 'material': 1})
    t = add(np.array([0, 1], '<f4'), 5126, 'SCALAR', min=[0], max=[1])
    rot = add(np.array([[0, 0, 0, 1], [0, 1, 0, 0]], '<f4'), 5126, 'VEC4')
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0, 1]}],
           'nodes': [{'name': 'body', 'mesh': 0, 'skin': 0}, {'name': 'hips'}], 'skins': [{'joints': [1]}],
           'materials': [{'name': 'skin'}, {'name': 'mouth_inside'}][:len(prims)], 'meshes': [{'name': 'body', 'primitives': prims}],
           'animations': [{'name': 'walk', 'samplers': [{'input': t, 'output': rot}], 'channels': [{'sampler': 0, 'target': {'node': 1, 'path': 'rotation'}}]}],
           'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blobs)}]}
    j = json.dumps(doc).encode(); j += b' ' * (-len(j) % 4)
    Path(path).write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(blobs)) + struct.pack('<I4s', len(j), b'JSON') + j
                           + struct.pack('<I4s', len(blobs), b'BIN\0') + blobs)


class MeshQuality(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.d = Path(t.name)

    def test_levels_cut_triangles_and_keep_the_parts(self):
        ball(self.d / 'a.glb')
        want = Q.parts(Q.read(self.d / 'a.glb'))
        for q, share in (('medium', 0.25), ('low', 0.10)):
            used, before, after, _ = Q.lighter(self.d / 'a.glb', self.d / f'{q}.glb', q)
            doc = Q.read(self.d / f'{q}.glb')
            self.assertEqual(used, q)
            self.assertLess(after, before * share * 1.15)
            self.assertEqual(Q.parts(doc), want)
            self.assertFalse(doc.get('extensionsRequired'))
            self.assertIn('COLOR_0', doc['meshes'][0]['primitives'][0]['attributes'])

    def test_a_copy_that_loses_a_part_is_not_used(self):
        ball(self.d / 'a.glb', speck=True)
        used, before, after, notes = Q.lighter(self.d / 'a.glb', self.d / 'b.glb', 'low')
        self.assertEqual((used, before), ('high', after))
        self.assertIn('mouth_inside', notes[0])
        self.assertEqual((self.d / 'a.glb').read_bytes(), (self.d / 'b.glb').read_bytes())

    def test_small_models_are_left_alone(self):
        ball(self.d / 'a.glb', n=20)
        self.assertEqual(Q.lighter(self.d / 'a.glb', self.d / 'b.glb', 'low')[0], 'high')

    def test_godot_gets_the_copy_and_the_full_model_stays(self):
        (self.d / 'models').mkdir()
        for k in ('hero', 'crowd'):
            ball(self.d / 'models' / f'{k}.glb')
        full = (self.d / 'models' / 'crowd.glb').read_bytes()
        s = types.SimpleNamespace(props={}, characters={'hero': {'id': 'hero', 'quality': 'high'}, 'crowd': {'id': 'crowd'}}, d={'model_quality': 'medium'})
        dst = self.d / 'godot'
        self.assertEqual(S.sync_tree(self.d / 'models', dst, swap=S.light_models(s, self.d)), 2)
        self.assertEqual((dst / 'hero.glb').read_bytes(), full)
        self.assertLess((dst / 'crowd.glb').stat().st_size, len(full) / 2)
        self.assertEqual((self.d / 'models' / 'crowd.glb').read_bytes(), full)
        self.assertEqual(S.sync_tree(self.d / 'models', dst, swap=S.light_models(s, self.d)), 0)    # nothing changed: nothing copied

    def test_quality_does_not_rebuild_the_model(self):
        self.assertEqual(S.spec_key({'id': 'a', 'quality': 'low'}), S.spec_key({'id': 'a'}))


if __name__ == '__main__':
    unittest.main()
