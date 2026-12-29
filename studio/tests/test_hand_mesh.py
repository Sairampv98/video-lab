"""tools/hand_mesh.py: astra-hand's mesh in place of the built hands (batch 73). A small made-up person stands in for a sheet3d build:
two forearms (tubes on arm_2_l and arm_2_r), two box hands, and finger bones where a hand has them. Godot is not needed.

Run: <venv python> -I tests/test_hand_mesh.py
"""
import copy, sys, unittest
from pathlib import Path

import numpy as np

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import hand_mesh as hm  # noqa: E402
import rig_clips as rc  # noqa: E402

FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')


def acc(doc, binc, arr, typ, comp):
    arr = np.ascontiguousarray(arr, {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[comp])
    while len(binc) % 4:
        binc.append(0)
    doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(binc), 'byteLength': arr.nbytes})
    binc.extend(arr.tobytes())
    a = {'bufferView': len(doc['bufferViews']) - 1, 'componentType': comp, 'count': len(arr), 'type': typ}
    if typ == 'VEC3':
        a['min'], a['max'] = arr.min(0).tolist(), arr.max(0).tolist()
    doc['accessors'].append(a)
    return len(doc['accessors']) - 1


ARMS = (('r', 1, 0.), ('l', -1, 0.))
FOUR_ARMS = ARMS + (('r2', 1, -.3), ('l2', -1, -.3))     # a second pair 30 cm lower, hands hand_r2 and hand_l2 (batch 79)


def person(arms=ARMS):
    """a made-up rigged person, 1.70 m: arms hanging, the hands' bones laid out like the kit's (right) and mirrored (left)"""
    K = hm.kit()
    AB, names = K['bone_rest'].astype(float), list(K['bone_names'])
    # the kit's hand turned so that the fingers point down and the palm faces the body
    R = np.array([[0, 0, 1], [-1, 0, 0], [0, -1, 0.]]).T
    nodes, world = [dict(name='root', children=[])], {0: np.eye(4)}
    joints = []

    def add(name, parent, pos):
        i = len(nodes)
        w = np.eye(4)
        w[:3, 3] = pos
        world[i] = w
        nodes.append(dict(name=name, translation=(pos - world[parent][:3, 3]).tolist()))
        nodes[parent].setdefault('children', []).append(i)
        joints.append(i)
        return i
    for s, z, dy in arms:
        mir = np.diag([1, 1, z])
        arm = add(f'arm_2_{s}', 0, np.array([0, 1.25 + dy, .3 * z]))
        hand = add(f'hand_{s}', arm, np.array([0, 1.0 + dy, .3 * z]))
        add(f'grip_{s}', hand, np.array([.01, .93 + dy, .3 * z]))
        h0 = AB[names.index('hand_r')][:3, 3]
        for f in FINGERS:
            par = hand
            for k in (1, 2, 3):
                p = mir @ (R @ (AB[names.index(f'{f}_0{k}_r')][:3, 3] - h0)) + [0, 1.0 + dy, .3 * z]
                par = add(f'{f}_{k}_{s}', par, p)
    doc = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=nodes, meshes=[], accessors=[], bufferViews=[],
               materials=[dict(name='body'), dict(name='skin_l'), dict(name='skin_r')])
    binc = bytearray()
    ibm = np.stack([np.linalg.inv(world[j]).T for j in joints]).reshape(-1, 16)
    doc['skins'] = [dict(joints=joints, inverseBindMatrices=acc(doc, binc, ibm, 'MAT4', 5126))]
    jn = [nodes[j]['name'] for j in joints]

    def mesh(name, P, T, j, mat):
        J = np.zeros((len(P), 4)); J[:, 0] = jn.index(j)
        W = np.zeros((len(P), 4)); W[:, 0] = 1
        C = np.tile([.8, .6, .5, 1], (len(P), 1))
        attrs = dict(POSITION=acc(doc, binc, P, 'VEC3', 5126), JOINTS_0=acc(doc, binc, J, 'VEC4', 5123), WEIGHTS_0=acc(doc, binc, W, 'VEC4', 5126),
                     COLOR_0=acc(doc, binc, C, 'VEC4', 5126))
        doc['meshes'].append(dict(name=name, primitives=[dict(attributes=attrs, indices=acc(doc, binc, T.ravel(), 'SCALAR', 5125), material=mat)]))
        nodes.append(dict(name=name, mesh=len(doc['meshes']) - 1, skin=0))
        doc['scenes'][0]['nodes'].append(len(nodes) - 1)
    a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    for s, z, dy in arms:
        rows = [np.c_[.03 * np.cos(a), np.full(24, y + dy), .3 * z + .03 * np.sin(a)] for y in np.linspace(1.25, 1.005, 50)]
        P = np.concatenate(rows)
        T = [(i * 24 + k, (i + 1) * 24 + k, (i + 1) * 24 + (k + 1) % 24) for i in range(49) for k in range(24)]
        T += [(i * 24 + k, (i + 1) * 24 + (k + 1) % 24, i * 24 + (k + 1) % 24) for i in range(49) for k in range(24)]
        mesh(f'forearm_{s}', P, np.array(T), f'arm_2_{s}', 0)
        B = np.array([[x, y + dy, .3 * z + w] for x in (-.02, .02) for y in (.85, 1.02) for w in (-.04, .04)])
        mesh(f'hand_{s}', B, np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6]]), f'hand_{s}',
             1 if s.startswith('l') else 2)
    mesh('stand', np.array([[0, 0, 0], [0, 1.7, 0], [.01, 0, 0]]), np.array([[0, 1, 2]]), 'arm_2_r', 0)   # the person's height
    return doc, binc


class HandMesh(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc0, cls.bin0 = person()
        cls.doc, cls.bin = copy.deepcopy(cls.doc0), bytearray(cls.bin0)
        cls.done = hm.put(cls.doc, cls.bin, hm.numbers('woman'), 'game', log=lambda *a: None)

    def test_both_hands_replaced(self):
        self.assertEqual(sorted(self.done), ['l', 'r'])
        for s in 'lr':
            m = next(m for m in self.doc['meshes'] if m['name'] == f'hand_{s}')
            n = self.doc['accessors'][m['primitives'][0]['indices']]['count'] // 3
            self.assertGreater(n, 1400)
            self.assertLess(n, 2100)
            self.assertIn('normalTexture', self.doc['materials'][m['primitives'][0]['material']])
        self.assertAlmostEqual(self.done['l']['scale'], self.done['r']['scale'], 6)

    def test_finger_rests_are_the_kits(self):
        """the inverse bind matrices and the nodes agree, and the new finger joints lie where the kit's are (not where they were)"""
        rig = rc.Rig(self.doc)
        sk = self.doc['skins'][0]
        ibm = rc.accessor(self.doc, self.bin, sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        old = rc.Rig(self.doc0)
        moved = []
        for k, j in enumerate(sk['joints']):
            np.testing.assert_allclose(np.linalg.inv(ibm[k]), rig.world[j], atol=1e-4)
            name = self.doc['nodes'][j]['name']
            moved.append((name, np.linalg.norm(rig.pos(j) - old.pos(j))))
        for name, d in moved:
            if name.split('_')[0] in FINGERS and not name.startswith('thumb'):
                self.assertLess(d, .02, name)               # the made-up hand was laid out like the kit
            elif name.split('_')[0] not in FINGERS:
                self.assertLess(d, 1e-9, name)              # nothing else moves: arms, hands, grips

    def test_wrist_stays_inside_the_arm(self):
        """below where the arm ends, no point of the new hand lies outside the forearm's tube (radius 30 mm)"""
        for s, z in (('r', 1), ('l', -1)):
            m = next(m for m in self.doc['meshes'] if m['name'] == f'hand_{s}')
            P = rc.accessor(self.doc, self.bin, m['primitives'][0]['attributes']['POSITION'])
            under = P[:, 1] > 1.007
            self.assertTrue(under.any())
            r = np.hypot(P[under, 0], P[under, 2] - .3 * z)
            self.assertLess(r.max(), .0301)
            self.assertGreater(P[:, 1].max(), 1.005)
            # a clean edge (batch 73 fix): the points of the triangles that reach below the cut lie on it, a ring of them
            self.assertLess(P[:, 1].max(), 1.005 + hm.WRIST_IN + .002)
            self.assertGreaterEqual((P[:, 1] > P[:, 1].max() - 1e-4).sum(), 12)

    def test_the_same_wrist_at_every_size(self):
        """the kit's wrist ring comes from the full hand: whether the arm's end is a sleeve, and how wide the hand is there, do not
        change with the mesh size (batch 73 fix: the woman's sleeve was taken for skin at 4,000 and 8,000 only)"""
        seen = set()
        for size in ('game', 4000, 'film'):
            d, b = copy.deepcopy(self.doc0), bytearray(self.bin0)
            done = hm.put(d, b, hm.numbers('woman'), size, log=lambda *a: None)
            seen.add(tuple((s, done[s]['sleeve'], done[s]['kit_wrist_mm']) for s in 'lr'))
        self.assertEqual(len(seen), 1, seen)

    def test_finger_clips(self):
        names = [a['name'] for a in self.doc['animations']]
        self.assertEqual(names, [f'fingers_{n}' for n in hm.kit()['clip_names']])
        for a in self.doc['animations']:
            self.assertEqual(len(a['channels']), 30)

    def test_the_rest_is_untouched(self):
        for m0, m1 in zip(self.doc0['meshes'], self.doc['meshes']):
            if not m0['name'].startswith('hand_'):
                self.assertEqual(m0, m1)
        for n0, n1 in zip(self.doc0['nodes'], self.doc['nodes']):
            if n0['name'].split('_')[0] not in FINGERS:
                self.assertEqual(n0, n1)

    def test_made_again_the_same(self):
        """the hand is made from the untouched kit and the numbers: twice gives the same bytes; other numbers change it"""
        d2, b2 = copy.deepcopy(self.doc0), bytearray(self.bin0)
        hm.put(d2, b2, hm.numbers('woman'), 'game', log=lambda *a: None)
        self.assertEqual(bytes(b2), bytes(self.bin))
        d3, b3 = copy.deepcopy(self.doc0), bytearray(self.bin0)
        hm.put(d3, b3, hm.numbers('man'), 'game', log=lambda *a: None)
        self.assertNotEqual(bytes(b3), bytes(self.bin))

    def test_tendons_number(self):
        a = hm.shape(hm.numbers('man'))
        b = hm.shape(hm.numbers('woman'))
        d = np.linalg.norm(a - b, axis=1)
        dor = hm.kit()['full_dorsal'].astype(float)
        self.assertGreater(d[dor > .8].mean(), 3 * d[dor < .05].mean() + 1e-7)


if __name__ == '__main__':
    unittest.main()
