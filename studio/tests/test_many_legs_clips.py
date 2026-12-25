"""Cloud batch 5: six and eight legs walk like insects and spiders (tools/many_legs_clips.py, called from rig_clips.py).

A skinned body built in the test: a trunk along X and legs of three joints (hip, knee, ankle) with a small foot each,
named as sheet3d names many legs (leg1_1_l .. leg4_3_r). rig_clips.py makes the clips; the ankles' places are worked
out from the walk:
- six legs: at every key at least three feet are on the ground, and the sets are left 1, right 2, left 3 and the others;
- eight legs: at least four feet at every key, in sets of four;
- four legs: many_legs_clips leaves them alone, and the walk still moves in diagonal pairs (the four-legged walk is the
  same as before, byte for byte, because nothing of it changes; see the batch's commit).

Run: <venv python> -m unittest tests.test_many_legs_clips
"""
import subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import many_legs_clips as ML  # noqa: E402
import rig_clips as rc  # noqa: E402

HIP, KNEE, ANKLE = 0.30, 0.18, 0.03            # heights of the joints; the foot's points reach the floor at 0


def creature(per_side, names=lambda k, b, s: f'leg{k}_{b}_{s}'):
    nodes = [{'name': 'spine_1', 'translation': [0, HIP, 0], 'children': []}]
    xs = np.linspace(0.25, -0.25, per_side)
    pts, joint, legs = [], [], []
    for x in np.linspace(-0.4, 0.4, 40):              # the trunk
        for z in (-0.08, 0.08):
            pts.append([x, HIP + 0.03, z]); joint.append(0)
    for k, x in enumerate(xs, 1):
        for s, zs in (('l', -1), ('r', 1)):
            places = [(x, HIP, 0.1 * zs), (x, KNEE, 0.2 * zs), (x, ANKLE, 0.25 * zs)]
            up, prev = 0, np.array([0, HIP, 0.0])
            for b, at in enumerate(places, 1):
                at = np.array(at, float)
                nodes.append({'name': names(k, b, s), 'translation': [float(v) for v in at - prev], 'children': []})
                nodes[up]['children'].append(len(nodes) - 1)
                up, prev = len(nodes) - 1, at
                pts += [list(at + d) for d in ([0.01, 0, 0], [-0.01, 0, 0])]; joint += [up, up]
            for a in np.linspace(0, 2 * np.pi, 12, endpoint=False):     # the foot round the ankle, down to the floor
                for y in (0.0, ANKLE):
                    pts.append([x + 0.025 * np.cos(a), y, 0.25 * zs + 0.025 * np.sin(a)]); joint.append(up)
            legs.append((k, s, up))
    doc, binc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0, len(nodes)]}], 'nodes': nodes}, bytearray()
    pts = np.array(pts, float)
    pos = rc.add_accessor(doc, binc, pts, 'VEC3')
    doc['accessors'][pos].update(min=pts.min(0).tolist(), max=pts.max(0).tolist())
    j = np.zeros((len(pts), 4), np.uint8); j[:, 0] = joint
    while len(binc) % 4:
        binc.append(0)
    doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(binc), 'byteLength': j.nbytes}); binc.extend(j.tobytes())
    doc['accessors'].append({'bufferView': len(doc['bufferViews']) - 1, 'componentType': 5121, 'count': len(pts), 'type': 'VEC4'})
    w = np.zeros((len(pts), 4), np.float32); w[:, 0] = 1
    wei = rc.add_accessor(doc, binc, w, 'VEC4')
    world = rc.Rig(doc).world
    ib = np.array([np.linalg.inv(world[i]).T.reshape(-1) for i in range(len(nodes))])
    doc['skins'] = [{'joints': list(range(len(nodes))), 'inverseBindMatrices': rc.add_accessor(doc, binc, ib, 'MAT4')}]
    doc['meshes'] = [{'primitives': [{'attributes': {'POSITION': pos, 'JOINTS_0': len(doc['accessors']) - 2, 'WEIGHTS_0': wei}}]}]
    nodes.append({'name': 'body', 'mesh': 0, 'skin': 0})
    return doc, binc, legs


def walked(doc, binc, tmp):
    f, out = Path(tmp) / 'm.glb', Path(tmp) / 'm_anim.glb'
    rc.write_glb(f, doc, binc)
    r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'rig_clips.py'), str(f), '--out', str(out), '--clips', 'idle,walk'],
               capture_output=True, text=True)
    if r.returncode != 0:
        raise AssertionError(r.stdout[-800:] + r.stderr[-800:])
    return (*rc.read_glb(out), r.stdout)


FOOT = np.array([[0.025 * np.cos(a), y, 0.025 * np.sin(a), 1.0] for a in np.linspace(0, 2 * np.pi, 12, endpoint=False) for y in (-ANKLE, 0.0)])


def ankles(doc, binc, clip, legs):
    """the height of the lowest point of every foot at every key of the clip: [key][leg]"""
    anim = next(a for a in doc['animations'] if a['name'] == clip)
    rot, tra, keys = {}, {}, None
    for ch in anim['channels']:
        sm = anim['samplers'][ch['sampler']]
        keys = rc.accessor(doc, binc, sm['input']).ravel()
        (rot if ch['target']['path'] == 'rotation' else tra)[ch['target']['node']] = rc.accessor(doc, binc, sm['output'])
    up = {c: i for i, n in enumerate(doc['nodes']) for c in n.get('children', [])}
    out = []
    for t in range(len(keys)):
        memo = {}

        def w(i):
            if i not in memo:
                n = dict(doc['nodes'][i])
                if i in rot:
                    n['rotation'] = list(rot[i][t])
                if i in tra:
                    n['translation'] = list(tra[i][t])
                m = rc.local_matrix(n)
                memo[i] = m if i not in up else w(up[i]) @ m
            return memo[i]
        out.append([(w(i) @ FOOT.T)[1].min() for _, _, i in legs])
    return np.array(out)


class T(unittest.TestCase):
    def check(self, per_side, least):
        doc, binc, legs = creature(per_side)
        with tempfile.TemporaryDirectory() as t:
            got, gbinc, said = walked(doc, binc, t)
        self.assertIn(f'{2 * per_side} legs', said)
        y = ankles(got, gbinc, 'walk', legs)
        down = y < 0.004                               # on the floor (the body may come down a little to reach)
        self.assertGreaterEqual(int(down.sum(1).min()), least, f'feet on the ground per key: {down.sum(1).tolist()}')
        self.assertTrue(all(l['front'] is False for l in rc.find_limbs(rc.Rig(doc))['legs']), 'all knees bend one way')
        self.assertTrue(np.all(down.any(0)) and np.all((~down).any(0)), 'every foot stands and every foot lifts')
        return y, down, legs

    def apart(self, y, legs):
        """keys between two feet's highest moments, round the loop"""
        names = [f'{s}{k}' for k, s, _ in legs]
        n = len(y) - 1
        c = (y[:-1] * np.exp(-2j * np.pi * np.arange(n) / n)[:, None]).sum(0)
        top = (-np.angle(c) / (2 * np.pi) * n) % n                    # when each foot is highest, from its swing's first harmonic
        return lambda a, b: float(min((top[names.index(a)] - top[names.index(b)]) % n, (top[names.index(b)] - top[names.index(a)]) % n))

    def test_six_legs_step_in_threes(self):
        y, down, legs = self.check(3, 3)
        gap = self.apart(y, legs)
        for a, b in (('l1', 'r2'), ('r2', 'l3'), ('r1', 'l2'), ('l2', 'r3')):
            self.assertLessEqual(gap(a, b), 0.5, f'{a} and {b} step together')
        for a, b in (('l1', 'r1'), ('l2', 'r2'), ('l3', 'r3'), ('l1', 'l2')):
            self.assertGreaterEqual(gap(a, b), 5, f'{a} and {b} step in turn')

    def test_eight_legs_step_in_fours(self):
        y, down, legs = self.check(4, 4)
        gap = self.apart(y, legs)
        for a, b in (('l1', 'r2'), ('r2', 'l3'), ('l3', 'r4'), ('r1', 'l2'), ('l2', 'r3'), ('r3', 'l4')):
            self.assertLessEqual(gap(a, b), 0.5, f'{a} and {b} step together')
        for a, b in (('l1', 'r1'), ('l4', 'r4'), ('l2', 'l3')):
            self.assertGreaterEqual(gap(a, b), 5, f'{a} and {b} step in turn')

    def test_four_legs_are_left_as_they_were(self):
        doc, binc, legs = creature(2, names=lambda k, b, s: f'{"fh"[k - 1]}leg_{b}_{s}')
        limbs = rc.find_limbs(rc.Rig(doc))
        self.assertEqual(len(limbs['legs']), 4)
        self.assertFalse(any('phase' in l for l in limbs['legs']), 'no phase of its own: the diagonal pairs stay')
        self.assertEqual(ML.phase(limbs['legs'][0], 0.25, 1.0), 0.25)
        with tempfile.TemporaryDirectory() as t:
            got, gbinc, _ = walked(doc, binc, t)
        self.assertEqual([l['front'] for l in limbs['legs']], [True, True, False, False], 'the front legs still bend like elbows')
        gap = self.apart(ankles(got, gbinc, 'walk', legs), legs)
        self.assertLess(gap('l1', 'r2'), gap('l1', 'r1'), 'front left goes with back right, not with front right')


if __name__ == '__main__':
    unittest.main(verbosity=2)
