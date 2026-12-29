"""Batch 75: GNM Body under the clothes (tools/gnm_body.py) and Deflate64 (tools/deflate64.py).

Runs without GNM's model: a small stand-in body with GNM's 64 joint names, parents and 24 twist helpers is made here, dressed in
a person 1 cm larger (its "clothes"), and fitted back. When gnm_body.npz is on this computer, the real body is also fitted to
that person."""
import sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import deflate64  # noqa: E402
import gnm_body as gb  # noqa: E402
import rig_clips as rc  # noqa: E402

FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')


def names_and_parents():
    names = ['hips', 'spine_1', 'spine_2', 'spine_3', 'neck', 'head', 'left_eye', 'right_eye']
    par = {'spine_1': 'hips', 'spine_2': 'spine_1', 'spine_3': 'spine_2', 'neck': 'spine_3', 'head': 'neck',
           'left_eye': 'head', 'right_eye': 'head'}
    for s in ('right', 'left'):
        chain = [f'{s}_shoulder', f'{s}_arm', f'{s}_elbow', f'{s}_hand']
        names += chain
        par.update({chain[0]: 'spine_3', chain[1]: chain[0], chain[2]: chain[1], chain[3]: chain[2]})
        for f in FINGERS:
            for k in range(1, 5):
                n = f'{s}_hand_{f}_{k}'
                names.append(n)
                par[n] = f'{s}_hand' if k == 1 else f'{s}_hand_{f}_{k - 1}'
    for s in ('right', 'left'):
        chain = [f'{s}_leg', f'{s}_knee', f'{s}_foot', f'{s}_toe_base']
        names += chain
        par.update({chain[0]: 'hips', chain[1]: chain[0], chain[2]: chain[1], chain[3]: chain[2]})
    return names, [names.index(par[n]) if n in par else len(names) - 1 for n in names]


def joints(names):
    """a stick person in GNM's axes (Y up, facing +Z, the left at +X)"""
    P = {'hips': (0, .9, 0), 'spine_1': (0, 1.0, 0), 'spine_2': (0, 1.1, 0), 'spine_3': (0, 1.2, 0), 'neck': (0, 1.4, 0),
         'head': (0, 1.53, .02), 'left_eye': (.03, 1.6, .08), 'right_eye': (-.03, 1.6, .08)}
    for s, x in (('left', 1), ('right', -1)):
        P.update({f'{s}_shoulder': (x * .02, 1.38, 0), f'{s}_arm': (x * .17, 1.37, 0), f'{s}_elbow': (x * .35, 1.19, 0),
                  f'{s}_hand': (x * .53, 1.01, 0), f'{s}_leg': (x * .09, .87, 0), f'{s}_knee': (x * .1, .47, 0),
                  f'{s}_foot': (x * .11, .08, -.04), f'{s}_toe_base': (x * .12, .015, .09)})
        for i, f in enumerate(FINGERS):
            base = np.array([x * .56, .98, .03 - .015 * i]) if f != 'thumb' else np.array([x * .54, 1.0, .04])
            for k in range(1, 5):
                P[f'{s}_hand_{f}_{k}'] = tuple(base + (k - 1) * .025 * np.array([x * .7, -.7, 0]))
    return np.array([P[n] for n in names], float)


def tube(a, b, r, n=10, m=6):
    t = np.linspace(0, 1, m)
    d = (b - a) / np.linalg.norm(b - a)
    u = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    P = np.array([a + (b - a) * tt + r * (np.cos(g) * u + np.sin(g) * v) for tt in t for g in ang])
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + k) for i in range(m - 1) for k in range(n)]
    F += [((i + 1) * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n) for i in range(m - 1) for k in range(n)]
    cap = len(P)
    P = np.vstack([P, a, b])
    F += [(cap, (k + 1) % n, k) for k in range(n)] + [(cap + 1, (m - 1) * n + k, (m - 1) * n + (k + 1) % n) for k in range(n)]
    return P, np.array(F), np.r_[np.repeat(t, n), 0, 1]


def stand_in(path):
    """an npz with the keys of gnm_body.npz that gnm_body.py reads"""
    names, parents = names_and_parents()
    J = joints(names)
    ix = {n: i for i, n in enumerate(names)}
    kids = {i: [k for k, p in enumerate(parents) if p == i and k != i] for i in range(64)}
    rig_names = list(names)
    control, driver, frac = list(range(64)), [-1] * 64, [0.0] * 64
    for base, drv in (('leg', 'leg'), ('knee', 'foot'), ('arm', 'arm'), ('elbow', 'hand')):
        for s in ('right', 'left'):
            for k in (1, 2, 3):
                rig_names.append(f'{s}_{base}_twist_{k}')
                control.append(ix[f'{s}_{base}'])
                driver.append(ix[f'{s}_{drv}'])
                frac.append(.25 * k)
    V, F, Wd, head, hand = [], [], [], [], []
    radius = lambda n: (.12 if n.startswith(('hips', 'spine')) else .05 if n == 'neck' else .09 if n == 'head' else .008
                        if '_hand_' in n else .03 if n.endswith('_hand') else .05 if n.endswith(('arm', 'elbow')) else .065
                        if n.endswith(('leg', 'knee')) else .035)
    for j, n in enumerate(names):
        if n.endswith('_eye') or not kids[j]:
            continue
        c = kids[j][0] if n != 'hips' else ix['spine_1']
        if n == 'spine_3':
            c = ix['neck']
        b = J[c] if n != 'head' else J[j] + [0, .2, 0]
        if n.endswith('_foot'):                                        # a foot from heel to toes, its sole flat on the floor
            P, T, t = tube(J[j] * [1, 0, 1] + [0, .035, -.05], J[c] * [1, 0, 1] + [0, .035, .05], .032)
            P[:, 1] = np.maximum(P[:, 1], .005)
        else:
            P, T, t = tube(J[j], b, radius(n))
        w = np.zeros((len(rig_names), len(P)))
        helpers = [d for d in range(64, len(rig_names)) if control[d] == j]
        chain = [j] + helpers + ([c] if n != 'head' and not n.endswith(('_eye', '_4', '_toe_base')) else [j])
        for i, tt in enumerate(t):                                     # smooth weights along the bone, into the next one
            s = tt * (len(chain) - 1) if helpers else max(0.0, tt - .5)
            k = min(int(s), len(chain) - 2)
            w[chain[k], i] += 1 - (s - k)
            w[chain[k + 1], i] += s - k
        F.append(T + sum(len(v) for v in V))
        V.append(P)
        Wd.append(w)
        head.append(np.full(len(P), n in ('head', 'neck')))
        hand.append(np.full(len(P), 'hand' in n))
    V, F, Wd = np.vstack(V), np.vstack(F), np.hstack(Wd)
    W64 = Wd[:64].copy()
    for d in range(64, len(rig_names)):
        W64[control[d]] += Wd[d]
    nv = len(V)
    groups = {g: np.zeros(nv) for g in ('scleras', 'irises', 'pupils', 'teeth', 'gums', 'tongue', 'upper_lip', 'lower_lip',
                                         'eyes', 'feet_bases')}
    groups['skin_exterior'] = np.ones(nv)
    groups['head'] = np.concatenate(head).astype(float)
    hand = np.concatenate(hand)
    groups['left_hand'], groups['right_hand'] = (hand & (V[:, 0] > 0)).astype(float), (hand & (V[:, 0] < 0)).astype(float)
    idn = [f'skel_{i:03d}' for i in range(61)] + [f'body_{i:03d}' for i in range(4)] + [f'hand_{i:03d}' for i in range(2)]
    Bv, Bj = np.zeros((len(idn), nv, 3)), np.zeros((len(idn), 64, 3))
    Bv[0, :, 1], Bj[0, :, 1] = V[:, 1] * .02, J[:, 1] * .02                       # taller
    Bv[1, :, 0], Bj[1, :, 0] = V[:, 0] * .03, J[:, 0] * .03                       # broader
    near = np.array([W64[:, i].argmax() for i in range(nv)])
    out = V - J[near]
    Bv[61] = out * .03                                                            # stouter
    orient = np.zeros((64, 3, 3))
    for j in range(64):
        d = (J[kids[j][0]] - J[j]) if kids[j] else np.array([0, 1.0, 0])
        d /= np.linalg.norm(d)
        u = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0])
        u /= np.linalg.norm(u)
        orient[j] = np.stack([u, np.cross(d, u), d], 1)
    np.savez(path, template_vertex_positions=V, template_joint_positions=J, vertex_identity_basis=Bv,
             joint_identity_basis=Bj, identity_names=np.array(idn), joint_names=np.array(names),
             joint_parent_indices=np.array(parents, np.int32), skinning_weights=W64, triangles=F.astype(np.int32),
             vertex_groups=np.array(list(groups.values())), vertex_group_names=np.array(list(groups)),
             bone_aligned_template_joint_orientations=orient, skeletal_pca_mapping=np.eye(61),
             **{'deformation_rig/joint_names': np.array(rig_names), 'deformation_rig/skinning_weights': Wd,
                'deformation_rig/control_joint_indices': np.array(control, np.int32),
                'deformation_rig/twist_driver_indices': np.array(driver, np.int32),
                'deformation_rig/twist_fractions': np.array(frac, np.float32)})


def dressed(body, grow=.01):
    """a person GLB as sheet3d writes one: bones by our names with no turns, one skinned mesh 1 cm outside the body"""
    V, J = body.T, body.JT
    fn = np.cross(V[body.tris[:, 1]] - V[body.tris[:, 0]], V[body.tris[:, 2]] - V[body.tris[:, 0]])
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, body.tris[:, k], fn)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    sole = V[:, 1] < .006
    C = V + grow * N * (~sole)[:, None]
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'accessors': [],
           'bufferViews': [], 'skins': []}
    binc = bytearray()
    js = []
    for j, g in enumerate(body.names):
        n = gb.our_name(g)
        if n in ('spine_1b', 'spine_1c') or n.split('_')[0] in FINGERS and n.split('_')[1] == '4':
            continue
        doc['nodes'].append({'name': n, 'translation': [float(v) for v in J[j]]})
        js.append(len(doc['nodes']) - 1)
    outer = ((body.groups['skin_exterior'] > .5) & (body.groups['eyes'] < .5))[body.tris].all(1)     # no mouth or eyeballs
    pos = gb.add(doc, binc, C.astype(np.float32), 'VEC3')
    idx = gb.add(doc, binc, body.tris[outer].astype(np.uint32).reshape(-1), 'SCALAR', 5125)
    doc['meshes'].append({'name': 'body', 'primitives': [{'attributes': {'POSITION': pos}, 'indices': idx}]})
    doc['skins'].append({'joints': js})
    doc['nodes'].append({'name': 'body', 'mesh': 0, 'skin': 0})
    return doc, binc


def bits(fields):
    """a bit stream (first bit lowest) from (value, count, reversed) fields; Huffman codes go in highest bit first"""
    out, acc, n = bytearray(), 0, 0
    for v, c, rev in fields:
        if rev:
            v = int(format(v, f'0{c}b')[::-1], 2)
        acc |= v << n
        n += c
        while n >= 8:
            out.append(acc & 255)
            acc >>= 8
            n -= 8
    if n:
        out.append(acc)
    return bytes(out)


class Deflate64(unittest.TestCase):
    def test_what_only_deflate64_has(self):
        """length code 285 with 16 extra bits, and distance code 30 (over 32 KB back), in a fixed-code block"""
        lit = lambda b: (0x30 + b, 8, True) if b < 144 else (0x190 + b - 144, 9, True)
        f = [(1, 1, False), (1, 2, False), lit(ord('a')), lit(ord('b'))]
        f += [(0xC5, 8, True), (40000 - 3, 16, False), (1, 5, True)]                        # 40,000 bytes, 2 back
        f += [lit(ord('c'))]
        f += [(4, 7, True), (30, 5, True), (40001 - 32769, 14, False)]                         # length 6, 40,001 back
        f += [(0, 7, True)]                                                                    # end of block
        want = b'ab' + (b'ab' * 20000) + b'c'
        want += want[len(want) - 40001:len(want) - 40001 + 6]
        self.assertEqual(deflate64.inflate(bits(f)), want)

    def test_ordinary_blocks(self):
        import zlib
        data = bytes(np.random.default_rng(1).integers(0, 40, 50000).astype(np.uint8))      # no match of 258 bytes
        z = zlib.compressobj(9, zlib.DEFLATED, -15)
        self.assertEqual(deflate64.inflate(z.compress(data) + z.flush()), data)
        z = zlib.compressobj(0, zlib.DEFLATED, -15)
        self.assertEqual(deflate64.inflate(z.compress(data) + z.flush()), data)


class Names(unittest.TestCase):
    def test_our_names(self):
        for g, o in (('hips', 'spine_1'), ('spine_3', 'spine_2'), ('spine_1', 'spine_1b'), ('left_elbow', 'arm_2_l'),
                     ('right_hand', 'hand_r'), ('left_hand_index_4', 'index_4_l'), ('right_toe_base', 'toe_r'),
                     ('left_shoulder', 'clavicle_l'), ('right_arm_twist_2', 'arm_1_twist_2_r'), ('left_knee_twist_3', 'leg_2_twist_3_l'),
                     ('right_eye', 'eye_r')):
            self.assertEqual(gb.our_name(g), o)

    def test_twist_angle(self):
        """GNM's swing-twist split: a pure twist gives itself back, a pure swing nothing"""
        a = np.array([0, 1.0, 0])
        self.assertAlmostEqual(gb.twist_angle(a * 2.1, a), 2.1, 6)
        self.assertAlmostEqual(gb.twist_angle(np.array([.7, 0, 0]), a), 0, 6)


class Fit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        p = Path(cls.tmp.name) / 'stand_in.npz'
        stand_in(p)
        cls.body = gb.Body(p)
        doc, binc = dressed(cls.body)
        cls.person = gb.Person(doc, binc)
        cls.x, cls.R, cls.t, cls.soles, sec = gb.fit(cls.body, cls.person, rounds=3, log=None)
        cls.fig = gb.figures(cls.body, cls.person, cls.x, cls.R, cls.t, cls.soles, sec)
        cls.truth = gb.figures(cls.body, cls.person, np.zeros(cls.body.K), np.tile(np.eye(3), (64, 1, 1)), np.zeros(3), {}, 0)
        cls.doc, cls.bin = gb.write(cls.body, cls.x, cls.R, cls.t)
        cls.glb = Path(cls.tmp.name) / 'body.glb'
        rc.write_glb(cls.glb, cls.doc, bytearray(cls.bin))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_inside_the_clothes(self):
        """the stand-in's crude tubes leave a few points on the wrong side even for the true answer: no more than 3 % over that"""
        self.assertLess(self.fig['skin_out_over_5mm_pct'], self.truth['skin_out_over_5mm_pct'] + 3)
        self.assertLess(self.fig['skin_out_over_15mm_pct'], 1)
        self.assertLess(self.fig['joints_mm_mean'], 10)

    def test_soles_on_the_floor_and_shoulders_down(self):
        self.assertLess(max(self.fig['soles_off_mm']), 10)
        self.assertLess(max(self.fig['shoulder_above_person_mm'].values()), 10)

    def test_bones_by_our_names_and_twist_helpers(self):
        doc, binc = rc.read_glb(self.glb)
        names = [n['name'] for n in doc['nodes']]
        for n in ('spine_1', 'spine_2', 'arm_1_l', 'arm_2_r', 'hand_l', 'index_1_r', 'thumb_3_l', 'leg_3_r', 'toe_l',
                  'spine_1b', 'index_4_l', 'arm_1_twist_1_l', 'arm_2_twist_3_r', 'leg_1_twist_2_l', 'leg_2_twist_1_r'):
            self.assertIn(n, names)
        self.assertEqual(len(doc['skins'][0]['joints']), 88)
        h = doc['nodes'][names.index('arm_2_twist_2_l')]
        self.assertEqual(names[next(i for i, n in enumerate(doc['nodes']) if names.index('arm_2_twist_2_l') in n.get('children', []))],
                         'arm_2_l')
        self.assertEqual(h['extras']['twist']['driver'], 'hand_l')

    def test_rest_is_the_fit(self):
        V0, J0 = self.body.rest(self.x)
        Rw, Pw = self.body.fk(J0, self.R, self.t)
        want = self.body.skin(V0, J0, Rw, Pw)
        got, _ = gb.pose_glb(self.doc, self.bin)
        self.assertLess(np.abs(got - want).max(), 1e-4)

    def test_wrist_turned_120_stays_round(self):
        doc, binc = rc.read_glb(self.glb)
        _, res = gb.turned(doc, binc, 'l', 120)
        self.assertGreater(res['with_twist_bones'], 85)
        self.assertLess(res['without'], res['with_twist_bones'] - 15)

    def test_twist_keys_follow_the_driver(self):
        doc, binc = rc.read_glb(self.glb)
        names = [n['name'] for n in doc['nodes']]
        ax = np.array(doc['nodes'][names.index('arm_2_twist_1_l')]['extras']['twist']['axis'])
        gb.add_clip(doc, binc, 'turn', {'hand_l': ax * 1.2})
        self.assertEqual(gb.twist(doc, binc), 3)
        a = doc['animations'][0]
        got = {}
        import bones as BB
        for c in a['channels']:
            q = BB.read_acc(doc, binc, a['samplers'][c['sampler']]['output'])[-1]
            got[names[c['target']['node']]] = 2 * np.arctan2(np.dot(q[:3], ax), q[3])
        for k, share in ((1, .25), (2, .5), (3, .75)):
            self.assertAlmostEqual(got[f'arm_2_twist_{k}_l'], 1.2 * share, 4)

    @unittest.skipUnless(gb.find(), 'gnm_body.npz is not on this computer (python -I tools/gnm_body.py setup)')
    def test_the_real_body(self):
        """GNM's own average body, dressed 1 cm larger, is found again"""
        body = gb.Body(gb.find())
        person = gb.Person(*dressed(body))
        x, R, t, soles, sec = gb.fit(body, person, rounds=3, log=None)
        fig = gb.figures(body, person, x, R, t, soles, sec)
        self.assertLess(fig['joints_mm_mean'], 10)
        self.assertLess(fig['skin_out_over_15mm_pct'], 1)
        self.assertLess(max(fig['soles_off_mm']), 6)


class Leaves(unittest.TestCase):
    def test_nothing_calls_it(self):
        """an optional step: no other tool imports it, so every model is built as before"""
        tools = HERE.parent / 'tools'
        users = [p.name for p in tools.glob('*.py') if p.name != 'gnm_body.py' and 'import gnm_body' in p.read_text(encoding='utf-8', errors='replace')]
        self.assertEqual(users, [])


if __name__ == '__main__':
    unittest.main()
