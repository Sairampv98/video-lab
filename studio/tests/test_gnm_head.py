"""tools/gnm_head.py (a real face in place of the carved one), its fit (gen3d/adapters/gnm_fit.py), and what the clips, the shots and
the layers do with such a face. GNM itself is not needed: a small egg with a neck, eyes, lids and teeth stands in for the fitted head,
and a second one with shoulders and a cap of hair for the build.

Run: <venv python> -I tests/test_gnm_head.py
"""
import contextlib, io, json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

STUDIO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(STUDIO / 'tools'), str(STUDIO / 'gen3d' / 'adapters')]
import gnm_fit as gf  # noqa: E402
import gnm_head as gh  # noqa: E402
import layers as ly  # noqa: E402
import rig_clips as rc  # noqa: E402
import script3d as s3  # noqa: E402

SKIN, HAIR, SHIRT = (.80, .60, .50), (.15, .10, .08), (.2, .3, .7)
BONES = [('spine_1', None, (0, 1.0, 0)), ('spine_2', 0, (0, 1.2, 0)), ('neck', 1, (0, 1.45, 0)), ('head', 2, (0, 1.53, 0))]
for _s, _z in (('l', -1), ('r', 1)):
    _k = len(BONES)
    BONES += [(f'arm_1_{_s}', 1, (0, 1.4, .17 * _z)), (f'arm_2_{_s}', _k, (0, 1.2, .3 * _z)), (f'leg_1_{_s}', 0, (0, .9, .08 * _z)), (f'leg_2_{_s}', _k + 2, (.01, .5, .08 * _z)),
              (f'leg_3_{_s}', _k + 3, (0, .08, .08 * _z))]


def tube(rows, n=48, top=True):
    """a closed skin around the upright axis from (height, forward radius, side radius) rows, going up; UVs by angle and row"""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.array([(rx * np.cos(t), y, rz * np.sin(t)) for y, rx, rz in rows for t in a])
    F = [(i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n) for i in range(len(rows) - 1) for k in range(n)]
    F += [(i * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n) for i in range(len(rows) - 1) for k in range(n)]
    if top:
        V = np.r_[V, [(0, rows[-1][0] + .004, 0)]]
        F += [((len(rows) - 1) * n + k, len(V) - 1, (len(rows) - 1) * n + (k + 1) % n) for k in range(n)]
    return V, np.array(F)


def egg(wide=0., skull=0., fine=1):
    """rows of a neck and a head, chin at 1.52, crown at 1.74; wide makes the neck thicker, skull the upper head"""
    rows = [(y, .05 + wide, .05 + wide) for y in np.arange(1.40, 1.505, .01 / fine)]
    for t in np.linspace(-.75, 1.45, 26 * fine):
        y = 1.63 + .11 * np.sin(t)
        s = skull * np.clip((y - 1.66) / .03, 0, 1)
        rows.append((y, .095 * np.cos(t) + s, .075 * np.cos(t) + s))
    return rows


def ball(c, r, n=14):
    rows = [(r * np.sin(t), r * np.cos(t), r * np.cos(t)) for t in np.linspace(-1.5, 1.5, n)]
    V, F = tube(rows, n)
    return V[:, [1, 0, 2]] * (1, -1, 1) + c, F              # the pole looks forward


def fitted():
    """what gnm_fit.py writes, for the egg: skin, two eyes with lids before them, teeth and tongue"""
    V, F = tube(egg(skull=.02))
    parts = {'skin_exterior': np.arange(len(V)), 'skin': np.arange(len(V))}
    pos, tri, joints = [V], [F], {'neck': (0, 1.46, 0), 'head': (0, 1.55, 0)}
    front = V[:, 0] > .03
    low = V[:, 1] < 1.60
    parts['chin_region'] = np.flatnonzero(front & low & (V[:, 1] > 1.52))
    parts['nose_region'] = np.flatnonzero((V[:, 0] > .08) & (abs(V[:, 2]) < .015) & (abs(V[:, 1] - 1.62) < .015))
    parts['hockey_mask'] = np.flatnonzero(front)
    parts['ears'] = np.flatnonzero((abs(V[:, 2]) > .073) & (abs(V[:, 1] - 1.63) < .012))
    for side, z in (('left', -1), ('right', 1)):
        s = np.sign(V[:, 2]) == z
        parts[f'{side}_cheek_region'] = np.flatnonzero(front & s & (abs(V[:, 1] - 1.60) < .02))
        parts[f'{side}_infraorbital_region'] = parts[f'{side}_cheek_region']
        c = np.array([.066, 1.65, .03 * z])
        E, G = ball(c, .014)
        at = sum(map(len, pos))
        pos.append(E), tri.append(G + at)
        ids = np.arange(at, at + len(E))
        out = E[:, 0] - c[0]
        parts.setdefault('eyes', []).append(ids)
        parts.setdefault('eye_exteriors', []).append(ids)
        parts[f'{side}_eye'] = ids
        parts.setdefault('irises', []).append(ids[out > .0125])
        parts.setdefault('pupils', []).append(ids[out > .0135])
        joints[f'{side}_eye'] = tuple(c)
    for name, y in (('teeth', 1.585), ('tongue', 1.575)):
        E, G = ball(np.array([.05, y, 0]), .012)
        at = sum(map(len, pos))
        pos.append(E), tri.append(G + at)
        parts[name] = np.arange(at, at + len(E))
    V, F = np.concatenate(pos), np.concatenate(tri)
    names = list(parts) + ['gums', 'mouth_sock', 'eye_sockets']
    groups = np.zeros((len(names), len(V)), bool)
    for i, n in enumerate(names[:len(parts)]):
        groups[i, np.concatenate(parts[n]) if isinstance(parts[n], list) else parts[n]] = True
    # laid flat: around by angle, up by height
    u = np.arctan2(V[:, 2], V[:, 0]) / (2 * np.pi) + .5
    c = u[F]
    c = np.where((np.ptp(c, axis=1) > .5)[:, None] & (c < .5), c + 1, c) * .9
    uv = np.stack([c, ((V[:, 1] - 1.38) / .4)[F]], 2)
    shapes = np.zeros((len(gf.ARKIT), len(V), 3))
    arkit = list(gf.ARKIT)
    skin = groups[names.index('skin')]
    shapes[arkit.index('jawOpen')] = np.where((skin | groups[names.index('teeth')])[:, None] & (V[:, 1:2] < 1.59), (0, -.02, 0), 0)      # down to the neck's end: it would tear the seam
    for side, n in (('left', 'eyeBlinkLeft'), ('right', 'eyeBlinkRight')):
        near = skin & (np.linalg.norm(V - joints[f'{side}_eye'], axis=1) < .03) & (V[:, 0] > .066)
        shapes[arkit.index(n)][near] = (-.012, -.004, 0)                                                                              # straight through the eyeball
    J = ['neck', 'head', 'left_eye', 'right_eye']
    return dict(neutral=V, look=np.zeros_like(V), triangles=F, uv=uv, groups=groups, group_names=np.array(names), shapes=shapes, shape_names=np.array(arkit),
                joints=np.array([joints[j] for j in J], float), joint_names=np.array(J), views=np.array(['front']), view_yaw=np.zeros(1), view_shift=np.zeros((1, 2)),
                uncertainty=np.array('{"front": 1.9}'))


def build(d, bare=False):
    """a folder as sheet3d writes it: the pictures of a plain person and the model with its carved head, and hair as a piece of its own;
    bare: the same person without the shirt"""
    d = Path(d)
    d.mkdir(exist_ok=True)
    s = .025 if bare else 0
    body, F = tube([(0, .02, .02), (.02, .09, .12), (.9, .1, .15), (.92, .1 - s, .15 - s), (1.0, .1 - s, .16 - s), (1.1, .1 - s, .165 - s), (1.2, .1 - s, .17 - s), (1.3, .1 - s, .18 - s), (1.36, .08, .12), (1.39, .06, .07)] + egg(wide=.006, fine=3), 96)
    cap = [r for r in egg(skull=.008, fine=2) if r[0] > 1.66]
    hair, HF = tube([(y, a + .004, b + .004) for y, a, b in cap])
    front = hair[:, 0] > .055                                  # a hairline: none over the forehead
    HF = HF[~front[HF].any(1)]
    HF = np.r_[HF, HF[:, ::-1] + len(hair)]                    # a shell: its inside faces the skull
    hair = np.r_[hair, hair * (.97, 1, .97) - (0, .002, 0)]
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'nodes': [], 'accessors': [], 'bufferViews': [], 'meshes': [], 'skins': [{'joints': list(range(len(BONES)))}],
           'materials': [{'name': n, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'roughnessFactor': .75}} for n in ('body', 'hair')]}
    for i, (n, up, at) in enumerate(BONES):
        off = np.subtract(at, BONES[up][2] if up is not None else (0, 0, 0))
        doc['nodes'].append({'name': n, 'translation': [float(x) for x in off], 'children': [k for k, b in enumerate(BONES) if b[1] == i]})
    doc['nodes'].append({'name': 'body', 'mesh': 0, 'skin': 0})
    binc = bytearray()
    w = gh.Writer(doc, binc)
    for name, V, F_, col in (('body', body, F, np.where(bare | (body[:, 1:2] > 1.42), SKIN, SHIRT)), ('hair', hair, HF, np.tile(HAIR, (len(hair), 1)))):
        W = np.zeros((len(V), len(BONES)))
        k = np.clip((V[:, 1] - 1.44) / .1, 0, 1)
        W[:, 3], W[:, 2] = k, np.where(V[:, 1] > 1.40, 1 - k, 0)
        W[:, 1] = np.where((V[:, 1] <= 1.40) & (V[:, 1] > 1), 1, 0)
        for s, c in (('l', V[:, 2] < 0), ('r', V[:, 2] >= 0)):
            W[:, [b[0] for b in BONES].index(f'leg_3_{s}')] = (V[:, 1] <= .1) & c
            W[:, [b[0] for b in BONES].index(f'leg_1_{s}')] = (V[:, 1] <= 1) & (V[:, 1] > .1) & c
        prim = {'attributes': w.attributes(V, gh.normals(V, F_), W, None, gh.linear(np.array(col))), 'indices': w.raw(F_.reshape(-1, 1).astype(np.uint32), 'SCALAR'),
                'material': len(doc['meshes'])}
        doc['meshes'].append({'name': name, 'primitives': [prim]})
    doc['nodes'].append({'name': 'hair', 'mesh': 1, 'skin': 0})
    doc['scenes'] = [{'nodes': [0, len(BONES), len(BONES) + 1]}]
    inv = np.stack([np.eye(4)] * len(BONES))
    inv[:, :3, 3] = [-np.array(b[2]) for b in BONES]
    doc['skins'][0]['inverseBindMatrices'] = w.raw(inv.transpose(0, 2, 1).reshape(-1, 16).astype(np.float32), 'MAT4')
    rc.write_glb(d / 'model.glb', doc, binc)
    H, px = 1.752, 500
    for n, side in (('front', 2), ('back', 2), ('left', 0), ('right', 0)):
        W_, im, mk = 200, np.full((px, 200, 3), 255, np.uint8), np.zeros((px, 200), np.uint8)
        flip = -1 if n in ('front', 'left') else 1
        for V, F_, c in ((body, F, None), (hair, HF, HAIR)):
            xy = np.c_[(V[:, side] * (flip if side == 2 else -flip)) / H * px + W_ / 2, (H - V[:, 1]) / H * px]
            ids = gh.raster(xy, F_, W_, px)[0]
            if c is not None and n == 'front':
                continue
            y = H - (np.nonzero(ids >= 0)[0] + .5) / px * H
            im[ids >= 0] = (np.array(c) * 255 if c else np.where(y[:, None] > 1.42, SKIN, SHIRT) * 255).astype(np.uint8)
            mk[ids >= 0] = 255
        Image.fromarray(im).save(d / f'{n}.png'), Image.fromarray(mk).save(d / f'{n}_mask.png')
    (d / 'model.sculpta').write_text(f'W = 0.36\nH = {H}\n', encoding='utf-8')
    return d


class Made(unittest.TestCase):
    """the egg's head on the build's shoulders"""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = build(cls.tmp.name)
        cls.height, cls.views = gh.read_build(cls.dir)
        cls.log = []
        cls.fit = fitted()
        gh.put(cls.fit, cls.dir / 'model.glb', cls.views, cls.height, cls.dir / 'out.glb', 256, cls.log.append)
        cls.doc, cls.binc = rc.read_glb(cls.dir / 'out.glb')
        cls.mesh = {n['name']: cls.doc['meshes'][n['mesh']] for n in cls.doc['nodes'] if 'mesh' in n}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def get(self, node, what):
        p = self.mesh[node]['primitives'][0]
        i = p['indices'] if what == 'indices' else p['attributes'][what]
        return np.array(rc.accessor(self.doc, self.binc, i), float)

    def shape(self, node, name):
        m = self.mesh[node]
        return np.array(rc.accessor(self.doc, self.binc, m['primitives'][0]['targets'][m['extras']['targetNames'].index(name)]['POSITION']), float)

    def test_parts_bones_and_names(self):
        self.assertEqual(set(self.mesh), {'body', 'hair', 'head', 'eye_l', 'eye_r', 'teeth', 'tongue'})
        joints = [self.doc['nodes'][j]['name'] for j in self.doc['skins'][0]['joints']]
        self.assertEqual(joints[-2:], ['eye_l', 'eye_r'])
        head = next(n for n in self.doc['nodes'] if n.get('name') == 'head' and 'mesh' not in n)
        self.assertTrue({'eye_l', 'eye_r'} <= {self.doc['nodes'][c]['name'] for c in head['children']})
        self.assertLess(self.get('eye_l', 'POSITION')[:, 2].mean(), 0)                 # the left is at -Z
        for n in ('head', 'teeth', 'tongue'):
            self.assertEqual(len(self.mesh[n]['extras']['targetNames']), 52, n)
        self.assertNotIn('targets', self.mesh['body']['primitives'][0])               # a big body with 52 empty shapes costs 140 MB

    def test_the_neck_is_one_closed_skin(self):
        V = np.concatenate([self.get(n, 'POSITION') for n in ('body', 'head')])
        nb = len(self.get('body', 'POSITION'))
        F = np.concatenate([self.get('body', 'indices').astype(int), self.get('head', 'indices').astype(int) + nb]).reshape(-1, 3)
        w = gh.weld(V)[F]
        e = np.concatenate([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]).tolist()
        both = {tuple(x) for x in e}
        self.assertEqual(len(both), len(e), 'two triangles run along an edge the same way')
        y = {k: v for k, v in zip(gh.weld(V).tolist(), V[:, 1])}
        self.assertEqual([x for x in both if x[::-1] not in both and y[x[0]] > .01], [])      # only the feet of the stand-in are open

    def seam(self):
        B, H = self.get('body', 'POSITION'), self.get('head', 'POSITION')
        d, i = gh.cKDTree(B).query(H)
        s = d < 1e-6
        self.assertGreater(s.sum(), 40)
        return s, i[s]

    def test_both_sides_of_the_seam_move_and_shine_alike(self):
        s, i = self.seam()
        n = (self.get('head', 'NORMAL')[s] * self.get('body', 'NORMAL')[i]).sum(1)
        self.assertGreater(n.min(), .995)
        nj = len(self.doc['skins'][0]['joints'])

        def full(node):
            J, W = self.get(node, 'JOINTS_0').astype(int), self.get(node, 'WEIGHTS_0')
            out = np.zeros((len(J), nj))
            for k in range(4):
                np.add.at(out, (np.arange(len(J)), J[:, k]), W[:, k])
            return out
        self.assertLess(abs(full('head')[s] - full('body')[i]).max(), 1e-3)

    def test_no_face_shape_opens_the_neck(self):
        s, _ = self.seam()
        self.assertGreater(abs(self.fit['shapes'][list(gf.ARKIT).index('jawOpen')][self.fit['neutral'][:, 1] < 1.5]).max(), .01)     # GNM's own would
        for n in self.mesh['head']['extras']['targetNames']:
            self.assertLess(abs(self.shape('head', n)[s]).max(), 1e-6, n)
        self.assertGreater(abs(self.shape('head', 'jawOpen')).max(), .015)

    def test_the_skull_stays_under_the_hair(self):
        old = gh.Old(self.dir / 'model.glb')
        c = np.array([0, 1.65, 0])
        look = gh.outside_of_hair(old, c)
        far, _, r = look(self.fit['neutral'][self.fit['groups'][1]])
        self.assertGreater((r - far)[far > 0].max(), .002)                              # the fitted skull is bigger than the hair
        far, _, r = look(self.get('head', 'POSITION'))
        self.assertLess((r - far)[far > 0].max(), 0)

    def test_a_shut_lid_goes_over_the_eye(self):
        h = gh.Head(self.fit)
        k = h.shape_names.index('eyeBlinkLeft')
        c = h.joints['left_eye']
        lid = np.flatnonzero(abs(h.shapes[k]).max(1) > 0)
        near = lambda: np.linalg.norm(h.V[lid] + h.shapes[k][lid] - c, axis=1).min()
        self.assertLess(near(), .013)                                                   # through the eyeball of 14 mm
        gh.lids_over_eyes(h, lambda *a: None)
        self.assertGreater(near(), .0143)
        for s in (.35, .5, .65):
            self.assertGreater(np.linalg.norm(h.V[lid] + s * h.shapes[k][lid] - c, axis=1).min(), .014)

    def test_skin_has_the_pictures_colour(self):
        im = self.doc['images'][self.doc['textures'][self.doc['materials'][self.mesh['head']['primitives'][0]['material']]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
        v = self.doc['bufferViews'][im['bufferView']]
        t = np.asarray(Image.open(io.BytesIO(bytes(self.binc[v['byteOffset']:v['byteOffset'] + v['byteLength']]))).convert('RGB')) / 255.
        V, uv = self.get('head', 'POSITION'), self.get('head', 'TEXCOORD_0')
        cheek = (V[:, 0] > .05) & (abs(V[:, 1] - 1.6) < .01)
        x = np.clip((uv[cheek] * 256).astype(int), 0, 255)
        self.assertLess(abs(np.median(t[x[:, 1], x[:, 0]], 0) - SKIN).max(), .03)

    def test_the_same_twice(self):
        gh.put(fitted(), self.dir / 'model.glb', self.views, self.height, self.dir / 'again.glb', 256, lambda *a: None)
        self.assertEqual((self.dir / 'again.glb').read_bytes(), (self.dir / 'out.glb').read_bytes())
        with self.assertRaises(SystemExit):                                             # it has a face now
            gh.put(fitted(), self.dir / 'out.glb', self.views, self.height, self.dir / 'no.glb', 256, lambda *a: None)

    def test_clips_talk_and_blink_with_shapes(self):
        rig = rc.Rig(self.doc)
        self.assertEqual({self.doc['nodes'][i]['name'] for i, _ in rc.jaw_shapes(rig)}, {'head', 'teeth', 'tongue'})
        with contextlib.redirect_stdout(io.StringIO()), mock.patch.object(sys, 'argv', ['rig_clips', str(self.dir / 'out.glb'), '--out', str(self.dir / 'clips.glb'), '--clips', 'idle,talk']):
            rc.main()
        doc, binc = rc.read_glb(self.dir / 'clips.glb')
        names = self.mesh['head']['extras']['targetNames']
        for clip, wide in (('idle', 0), ('talk', .2)):
            a = next(x for x in doc['animations'] if x['name'] == clip)
            seen = {}
            for ch in a['channels']:
                if ch['target']['path'] == 'weights':
                    seen[doc['nodes'][ch['target']['node']]['name']] = np.array(rc.accessor(doc, binc, a['samplers'][ch['sampler']]['output'])).reshape(-1, 52)
            self.assertEqual(set(seen), {'head', 'teeth', 'tongue'})
            jaw = seen['head'][:, names.index('jawOpen')]
            self.assertGreaterEqual(jaw.max(), wide)
            self.assertLess(max(jaw[0], jaw[-1], jaw.max() - .5), .01)
            np.testing.assert_allclose(seen['teeth'][:, names.index('jawOpen')], jaw)
            self.assertGreater(seen['head'][:, names.index('eyeBlinkLeft')].max(), .9)

    def test_shots_and_scalp_use_the_new_head(self):
        face = s3.face_of(self.dir / 'out.glb')
        self.assertEqual(face['shapes'], {'blink': ['eyeBlinkLeft', 'eyeBlinkRight'], 'jaw': 'jawOpen'})
        self.assertEqual((face['jaw'], face['eyes']), (None, []))                       # no eyeball is squeezed
        with contextlib.redirect_stdout(io.StringIO()):
            ly.scalp(self.dir / 'out.glb', self.dir / 'scalp.glb')
        doc, binc = rc.read_glb(self.dir / 'scalp.glb')
        n = next(n for n in doc['nodes'] if n.get('name') == 'scalp')
        self.assertGreater(np.array(rc.accessor(doc, binc, doc['meshes'][n['mesh']]['primitives'][0]['attributes']['POSITION']))[:, 1].min(), 1.55)     # not the stump of the neck


class Around(unittest.TestCase):
    def test_all_of_arkits_names(self):
        self.assertEqual(len(gf.ARKIT), 52)
        self.assertTrue({'eyeBlinkLeft', 'jawOpen', 'mouthSmileRight', 'browInnerUp', 'cheekPuff', 'noseSneerLeft', 'tongueOut', 'mouthClose', 'eyeLookInLeft'} <= set(gf.ARKIT))
        self.assertEqual(gf.ARKIT['eyeLookInLeft'], ['eyes_look_right_l'])              # the left eye looks in when it looks to the right

    def test_the_fit_finds_shape_place_and_the_real_angle(self):
        rng = np.random.default_rng(3)
        base, B = rng.normal(0, .06, (200, 3)), rng.normal(0, .004, (6, 200, 3))
        want, r = np.array([1., -.5, .7, .2, 0, -.8]), np.array([.05, -.08, .03])
        q = (base + np.tensordot(want, B, 1)) @ gf.turn(r).T
        obs = []
        for yaw, real, shift in ((0, 0, (.01, 1.6)), (90, 90, (-.02, 1.6)), (45, 39, (.015, 1.61))):
            obs.append(dict(yaw=yaw, uv=q @ gf.camera(np.radians(real))[0].T + shift, w=np.full(200, 1000.)))
        obs[1]['uv'][:10] += .05                                                        # ten points found in the wrong place
        p, got, T, yaw, _ = gf.solve(base, B, 4, obs)
        np.testing.assert_allclose(p, want, atol=.03)
        np.testing.assert_allclose(got, r, atol=.003)
        np.testing.assert_allclose(np.degrees(yaw), (0, 90, 39), atol=.3)
        np.testing.assert_allclose(T, [(.01, 1.6), (-.02, 1.6), (.015, 1.61)], atol=.001)

    def test_a_cartoon_keeps_its_head(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = build(tmp)
            before = (d / 'model.glb').read_bytes()

            def says_no(job, out, log=print):
                self.assertEqual((job['refuse_over'], len(job['views'])), (4.5, 4))
                raise gh.Refused('GNM refused: uncertainty 6.68 on the front picture')
            said = io.StringIO()
            with mock.patch.object(gh, 'fit', says_no), contextlib.redirect_stdout(said):
                self.assertEqual(gh.main(['put', '--build', str(d), '--out', str(d / 'x.glb')]), 4)
                self.assertFalse(s3.real_head({'id': 'toon', 'head': 'gnm'}, d / 'model.glb', d))
            self.assertIn('6.68', said.getvalue())
            self.assertFalse((d / 'x.glb').exists())
            self.assertEqual((d / 'model.glb').read_bytes(), before)

    def test_a_bare_body_under_clothes_gets_the_head_too(self):
        """the body from the base pictures has a carved head of its own: it may not stay under the real one"""
        def sheet(cmd, timeout=0):
            build(cmd[cmd.index('--out') + 1], bare=True)
            return 0, '', 0
        with tempfile.TemporaryDirectory() as tmp:
            d = build(Path(tmp) / 'a')
            glb = d / 'made.glb'
            glb.write_bytes((d / 'model.glb').read_bytes())
            fits = mock.Mock(side_effect=lambda job, out, log=print: (np.savez(out, **fitted()), fitted())[1])
            with contextlib.redirect_stdout(io.StringIO()) as said, mock.patch.object(gh, 'fit', fits), mock.patch.object(s3, 'run', sheet), \
                    mock.patch.object(s3, 'layer_choice', lambda c, p: ('base', {'front': 'x.png'}, None)), mock.patch.object(s3, 'can_build', lambda k, v: True), \
                    mock.patch.object(s3, 'grey_subject', lambda p: False):
                face = s3.head_and_layers({'id': 'a', 'kind': 'biped', 'height_m': 1.752, 'head': 'gnm'}, glb, d, d / 'none.json', Path(tmp) / 'work', d, d, 'sheet3d')
            self.assertEqual(fits.call_count, 1)                                        # it takes 15 seconds: once
            self.assertEqual(face['shapes']['jaw'], 'jawOpen', said.getvalue())
            doc, binc = rc.read_glb(glb)
            top = {n['name']: max(np.array(rc.accessor(doc, binc, p['attributes']['POSITION']))[:, 1].max() for p in doc['meshes'][n['mesh']]['primitives']) for n in doc['nodes'] if 'mesh' in n}
            self.assertTrue({'body', 'clothes', 'head', 'teeth'} <= set(top), said.getvalue())
            self.assertLess(top['body'], 1.58)                                          # up to the cut
            self.assertGreater(top['head'], 1.7)

    def test_a_missing_gnm_is_not_remembered(self):
        c = {'id': 'a', 'head': 'gnm'}
        with mock.patch.object(gh, 'ready', lambda: False):
            without = s3.spec_key(c)
        with mock.patch.object(gh, 'ready', lambda: True):
            self.assertNotEqual(s3.spec_key(c), without)
        self.assertEqual(s3.spec_key({'id': 'a'}), json.dumps({'id': 'a'}))              # nobody else is built again

    def test_the_script_says_which_head(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = build(tmp)
            with contextlib.redirect_stdout(io.StringIO()), mock.patch.object(gh, 'fit', lambda *a, **k: fitted()):
                self.assertFalse(s3.real_head({'id': 'a'}, d / 'model.glb', d))
                self.assertFalse(s3.real_head({'id': 'a', 'head': 'square'}, d / 'model.glb', d))
                self.assertTrue(s3.real_head({'id': 'a', 'head': 'gnm'}, d / 'model.glb', d))
            self.assertIsNotNone(s3.face_of(d / 'model.glb')['shapes'])
            spec = d / 'a.json'                                                         # the bones of a tail stay, those of the painted face go
            spec.write_text(json.dumps({'format': 'bones.v1', 'ops': [{'op': 'reweight', 'name': 'head'}, {'op': 'add', 'name': 'jaw', 'face': {'kind': 'jaw'}}, {'op': 'mouth', 'name': 'mouth'},
                                                                      {'op': 'add', 'name': 'tail_1', 'parent': 'spine_1', 'at': [0, 1, 0]}]}), encoding='utf-8')
            self.assertEqual([o['name'] for o in json.loads(s3.without_face(spec, d, 'a').read_text(encoding='utf-8'))['ops']], ['tail_1'])


if __name__ == '__main__':
    unittest.main()
