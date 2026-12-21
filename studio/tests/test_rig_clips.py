"""rig_clips.py: idle, walk and talk clips added to a rig, checked on the stand-in bodies script3d.py makes.

Covers: a two-legged and a four-legged stand-in get every clip; each clip loops (first and last key equal); every
rotation is a unit quaternion; on two legs the left and right hips swing in opposite directions, on four legs the
diagonal pairs move together; the walk speeds are ordered; running the tool twice gives one set of clips, not two.
Needs sculta (sheet3d/bin/<os>/); skipped without it.
"""
import json
import math
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
import script3d as S      # noqa: E402
import rig_clips as R     # noqa: E402

PY = sys.executable
SCULTA = S.BIN / f'sculta{S.EXE}'

BIPED = {'id': 'hare', 'name': 'Hare', 'kind': 'biped', 'height_m': 0.7, 'look': 'a grey hare with large ears',
         'clothes': 'a green vest', 'hair_or_fur': 'light-grey fur'}
QUAD = {'id': 'deer', 'name': 'Deer', 'kind': 'quadruped', 'height_m': 1.2, 'look': 'a deer with short antlers',
        'hair_or_fur': 'reddish-brown fur'}


def channels(doc, binc, anim):
    """{(node name, path): (times, values)}"""
    def acc(i):
        a = doc['accessors'][i]
        bv = doc['bufferViews'][a['bufferView']]
        n = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
        return np.frombuffer(bytes(binc), dtype=np.float32, count=a['count'] * n, offset=bv['byteOffset']).reshape(a['count'], n)
    out = {}
    for ch in anim['channels']:
        s = anim['samplers'][ch['sampler']]
        out[(doc['nodes'][ch['target']['node']]['name'], ch['target']['path'])] = (acc(s['input'])[:, 0], acc(s['output']))
    return out


@unittest.skipUnless(SCULTA.exists(), 'sculta is not in sheet3d/bin')
class Clips(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.out = {}
        for c in (BIPED, QUAD):
            glb = cls.tmp / f'{c["id"]}.glb'
            S.sculta_glb(S.standin_sculta(c, c['kind']), glb, cls.tmp / 'work')
            anim = cls.tmp / f'{c["id"]}_anim.glb'
            r = sp.run([PY, '-I', STUDIO / 'tools' / 'rig_clips.py', glb, '--out', anim, '--report', cls.tmp / f'{c["id"]}.json'],
                       capture_output=True, text=True)
            assert r.returncode == 0, r.stdout + r.stderr
            cls.out[c['id']] = anim

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def load(self, cid):
        return R.read_glb(self.out[cid])

    def test_every_clip_loops_with_unit_rotations(self):
        for cid in ('hare', 'deer'):
            doc, binc = self.load(cid)
            names = [a['name'] for a in doc['animations']]
            self.assertEqual(names, ['idle', 'walk_slow', 'walk', 'walk_fast', 'turn', 'talk', 'point', 'blink'])
            for a in doc['animations']:
                for (node, path), (t, v) in channels(doc, binc, a).items():
                    self.assertAlmostEqual(float(t[0]), 0.0)
                    self.assertTrue(np.allclose(v[0], v[-1], atol=1e-4) or np.allclose(v[0], -v[-1], atol=1e-4), (cid, a['name'], node))
                    if path == 'rotation':
                        self.assertTrue(np.allclose(np.linalg.norm(v, axis=1), 1.0, atol=1e-4))

    def test_two_legs_swing_against_each_other(self):
        doc, binc = self.load('hare')
        ch = channels(doc, binc, next(a for a in doc['animations'] if a['name'] == 'walk'))
        l = ch[('leg_l', 'rotation')][1][:, 2]        # z of the quaternion: the swing about the hips
        r = ch[('leg_r', 'rotation')][1][:, 2]
        self.assertLess(float(np.corrcoef(l, r)[0, 1]), -0.9)

    def test_four_legs_move_in_diagonal_pairs(self):
        doc, binc = self.load('deer')
        ch = channels(doc, binc, next(a for a in doc['animations'] if a['name'] == 'walk'))
        z = {n: ch[(n, 'rotation')][1][:, 2] for n in ('leg_fl', 'leg_fr', 'leg_bl', 'leg_br')}
        self.assertGreater(float(np.corrcoef(z['leg_fl'], z['leg_br'])[0, 1]), 0.9)
        self.assertLess(float(np.corrcoef(z['leg_fl'], z['leg_fr'])[0, 1]), -0.9)

    def test_walk_speeds_are_ordered_and_rerun_replaces(self):
        rep = json.loads((self.tmp / 'hare.json').read_text())
        sp_ = rep['walk_speeds_mps']
        self.assertLess(sp_['walk_slow'], sp_['walk'])
        self.assertLess(sp_['walk'], sp_['walk_fast'])
        again = self.tmp / 'hare_twice.glb'
        r = sp.run([PY, '-I', STUDIO / 'tools' / 'rig_clips.py', self.out['hare'], '--out', again], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        doc, _ = R.read_glb(again)
        self.assertEqual(len(doc['animations']), 8)
        self.assertEqual(sum(1 for n in doc['nodes'] if n.get('name') == 'rig_root'), 1)
        # a re-run drops the old clips' data too: the same file, byte for byte (found by the rebuild check, Dec 20)
        self.assertEqual(again.read_bytes(), self.out['hare'].read_bytes())

    def test_shot_picks_the_walk_nearest_the_move_speed(self):
        info = {'clips': {'walk_speeds_mps': {'walk_slow': 0.5, 'walk': 0.8, 'walk_fast': 1.1}}}
        cast = {'id': 'hare', 'at': [0, 0], 'move_to': [4, 0], 'move': [0.2, 1.0], 'talks': [0.0, 0.1]}
        keys = S.clip_keys(cast, info, 5.0, 0.5, 6.0)       # 4 m in 4 s = 1.0 m/s; the eased middle runs about 15% faster
        self.assertEqual(keys, [[0.0, 'idle'], [0.5, 'talk'], [1.0, 'idle'], [1.5, 'walk_fast'], [5.5, 'idle']])


    def test_turning_steps_on_the_spot(self):
        doc, binc = self.load('hare')
        ch = channels(doc, binc, next(a for a in doc['animations'] if a['name'] == 'turn'))
        l = ch[('leg_l', 'rotation')][1][:, 2]
        r = ch[('leg_r', 'rotation')][1][:, 2]
        self.assertGreater(float(np.ptp(l)), 0.05, 'each leg lifts')
        self.assertLess(float(np.max(np.abs(l) * np.abs(r))), 0.004, 'one foot at a time')
        info = {'clips': {'walk_speeds_mps': {'walk': 0.8}, 'clips': {'idle': 3, 'walk': 1, 'turn': 1}}}
        keys = S.clip_keys({'id': 'hare', 'at': [0, 0], 'face_deg': 0, 'turn_to_deg': 120}, info, 4.0, 0.5, 5.0)
        self.assertEqual(keys, [[0.0, 'idle'], [1.7, 'turn'], [2.35, 'idle']])
        keys = S.clip_keys({'id': 'hare', 'at': [0, 0], 'face_deg': 0, 'turn_to_deg': 10}, info, 4.0, 0.5, 5.0)
        self.assertEqual(keys, [[0.0, 'idle']], 'a small turn needs no steps')


if __name__ == '__main__':
    unittest.main(verbosity=2)
