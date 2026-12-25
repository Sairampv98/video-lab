"""Cloud batch 4: swimming and slithering clips for bodies without legs (tools/spine_clips.py, called from rig_clips.py).

Chains of bones built in the test with sheet3d's legless names (spine_1 .. spine_3, neck_*, head, tail_*, fins fin_1_l/r),
facing +X; the tail's bones are turned round at rest, as a chain pointing backwards is, so the turns must use each
joint's own axes. For the fish (swim) and the snake (slither), on the bones' places worked out from the clip:
- the wave runs from head to tail: along the body each point's sideways swing comes later than the one before it;
- the fish's swing grows towards the tail tip; the snake's bend is the same size all along;
- the first key equals the last, so the clip loops;
- the head stays within a tenth of the body's length of its line, and nothing leaves the ground plane;
- the fish's side fins don't move; the speed is in the extras; rig_clips.py hands a legless model on to spine_clips.

Run: <venv python> -m unittest tests.test_spine_clips
"""
import math, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import rig_clips as rc  # noqa: E402
import spine_clips as SC  # noqa: E402

BACK = [0.0, 1.0, 0.0, 0.0]          # half a turn about the vertical: the tail's bones point backwards (-X)


def creature(fish, tail_bones):
    """head at x = 0.75, the shared bone spine_1 at x = 0.3, the tail tip at x = 0, all 0.2 m above the ground"""
    nodes = []

    def add(name, parent, local, rot=None):
        n = {'name': name, 'translation': [float(v) for v in local], 'children': []}
        if rot:
            n['rotation'] = rot
        nodes.append(n)
        if parent is not None:
            nodes[parent]['children'].append(len(nodes) - 1)
        return len(nodes) - 1
    s1 = add('spine_1', None, (0.3, 0.2, 0))
    s2 = add('spine_2', s1, (0.1, 0, 0)); s3 = add('spine_3', s2, (0.1, 0, 0))
    n1 = add('neck_1', s3, (0.05, 0, 0)); n2 = add('neck_2', n1, (0.1, 0, 0))
    add('head', n2, (0.1, 0, 0))
    up, step = s1, 0.3 / tail_bones
    for k in range(1, tail_bones + 2):
        # tail_1 sits on the hip, turned round; along its own +X its children lie behind it
        up = add(f'tail_{k}', up, (0, 0, 0) if k == 1 else (step, 0, 0), BACK if k == 1 else None)
    if fish:
        add('fin_1_l', s2, (0, 0, -0.05)); add('fin_1_r', s2, (0, 0, 0.05))
    return {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': nodes}, bytearray()


def places(doc, binc, clip):
    """world places of every node at every key of the clip: [key][node] -> xyz"""
    anim = next(a for a in doc['animations'] if a['name'] == clip)
    keys = None
    rot = {}
    for ch in anim['channels']:
        sm = anim['samplers'][ch['sampler']]
        keys = rc.accessor(doc, binc, sm['input']).ravel()
        rot[ch['target']['node']] = rc.accessor(doc, binc, sm['output'])
    up = {c: i for i, n in enumerate(doc['nodes']) for c in n.get('children', [])}
    out = []
    for t in range(len(keys)):
        local = []
        for i, n in enumerate(doc['nodes']):
            m = rc.local_matrix(dict(n, rotation=list(rot[i][t])) if i in rot else n)
            local.append(m)
        world = {}

        def w(i):
            if i not in world:
                world[i] = local[i] if i not in up else w(up[i]) @ local[i]
            return world[i]
        out.append(np.array([w(i)[:3, 3] for i in range(len(doc['nodes']))]))
    return np.array(out), keys


def line(doc):
    """node indices from the head to the tail tip, as spine_clips walks them"""
    names = [n['name'] for n in doc['nodes']]
    tails = sorted((int(n.split('_')[1]), i) for i, n in enumerate(names) if n.startswith('tail_'))
    return [names.index(n) for n in ('head', 'neck_2', 'neck_1', 'spine_3', 'spine_2', 'spine_1')] + [i for _, i in tails]


class T(unittest.TestCase):
    def check(self, fish, tail_bones, clip):
        doc, binc = creature(fish, tail_bones)
        rest = np.array([rc.Rig(doc).pos(i) for i in range(len(doc['nodes']))])
        report = SC.add(doc, binc, ['idle', 'walk'])
        self.assertEqual(sorted(report['clips']), sorted(['idle', clip]))
        p, keys = places(doc, binc, clip)
        L = report['body_m']
        self.assertAlmostEqual(L, 0.75, places=6)
        # the loop: every channel's first key is its last
        anim = next(a for a in doc['animations'] if a['name'] == clip)
        for sm in anim['samplers']:
            v = rc.accessor(doc, binc, sm['output'])
            np.testing.assert_array_equal(v[0], v[-1])
        self.assertAlmostEqual(float(keys[-1]), SC.KINDS[clip][0], places=6)
        # rotations about the vertical only: nothing goes up or down
        np.testing.assert_allclose(p[:, :, 1], np.broadcast_to(rest[:, 1], p[:, :, 1].shape), atol=1e-6)
        # the head stays near its line (z = 0)
        head = doc['nodes'].index(next(n for n in doc['nodes'] if n['name'] == 'head'))
        self.assertLess(np.abs(p[:, head, 2]).max(), L / 10, 'the head leaves its line')
        # the wave's way: the phase of each point's sideways swing, from the shared bone to the tail tip, comes later
        order = line(doc)
        side = p[:-1, :, 2]                                          # the last key repeats the first
        w = np.exp(-2j * np.pi * np.arange(len(side)) / len(side))
        c = (side * w[:, None]).sum(0)
        swing = np.abs(c) * 2 / len(side)
        back = [i for i in order[5:] if swing[i] > 1e-4]             # spine_1 .. the tail tip, but not tail_1 that sits on it
        self.assertGreater(len(back), 3)
        lag = np.unwrap(-np.angle(c[back]))
        self.assertTrue(np.all(np.diff(lag) > 0), f'the wave does not run towards the tail: {np.round(lag, 2)}')
        size = np.abs(c) * 2 / len(side)                             # each point's sideways swing
        return doc, binc, report, size, order

    def test_a_fish_swims(self):
        doc, _, report, size, order = self.check(True, 4, 'swim')
        tip, mid = order[-1], order[8]
        self.assertGreater(size[tip], 2 * size[mid], 'the swing grows towards the tail tip')
        self.assertGreater(size[tip], 0.05 * report['body_m'])
        self.assertEqual(report['kind'], 'fish')
        moved = {ch['target']['node'] for a in doc['animations'] for ch in a['channels']}
        fins = {i for i, n in enumerate(doc['nodes']) if n['name'].startswith('fin_')}
        self.assertFalse(moved & fins, 'the side fins keep still')
        self.assertEqual(doc['extras']['clips']['speeds_mps'], report['speeds_mps'])
        self.assertAlmostEqual(report['speeds_mps']['swim'], 0.6 * 0.75 / 1.0, places=3)

    def test_a_snake_slithers_with_one_size_of_wave(self):
        doc, binc, report, size, order = self.check(False, 12, 'slither')
        self.assertEqual(report['kind'], 'snake')
        rest, _ = creature(False, 12)
        _, _, _, step = SC.body(rc.Rig(rest))
        anim = next(a for a in doc['animations'] if a['name'] == 'slither')
        per_metre = []
        for ch in anim['channels']:
            j = ch['target']['node']
            if rest['nodes'][j]['name'] == 'spine_1':                # it turns the whole body to keep the head on its line
                continue
            q = rc.accessor(doc, binc, anim['samplers'][ch['sampler']]['output'])
            r0 = np.array(rest['nodes'][j].get('rotation', [0, 0, 0, 1]), float)
            most = max(2 * math.acos(min(1.0, abs(float(np.dot(r0, k / np.linalg.norm(k)))))) for k in q)
            per_metre.append(most / step[j])
        self.assertGreater(len(per_metre), 15)
        self.assertLess(np.ptp(per_metre) / np.mean(per_metre), 0.02, 'the bend per metre is the same along the whole body')
        self.assertAlmostEqual(report['speeds_mps']['slither'], 0.9 * (0.75 / 1.5) / 1.6, places=3)

    def test_rig_clips_hands_a_legless_body_on(self):
        doc, binc = creature(True, 4)
        with tempfile.TemporaryDirectory() as t:
            f, out = Path(t) / 'fish.glb', Path(t) / 'fish_anim.glb'
            rc.write_glb(f, doc, binc)
            r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'rig_clips.py'), str(f), '--out', str(out)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn('swim', r.stdout)
            d, _ = rc.read_glb(out)
        self.assertEqual(sorted(a['name'] for a in d['animations']), ['idle', 'swim'])
        self.assertIn('swim', d['extras']['clips']['speeds_mps'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
