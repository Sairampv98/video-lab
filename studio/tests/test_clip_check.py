"""Feet that stay on the floor (rig_clips.plant_feet), the tool that measures it (clip_check.py), and the parts of
unimate_cpu.py that need no weights. The bodies are made here, so no downloaded file is needed.

    python -m unittest tests.test_clip_check        (from the studio folder)
"""
import contextlib
import math
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import clip_check as CC      # noqa: E402
import rig_clips as RC       # noqa: E402
import unimate_cpu as U      # noqa: E402

BOX = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)
FACES = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])


def body_glb(path, joints, boxes):
    """a skinned GLB: joints {name: (parent, position)}, boxes [(joint, low corner, high corner)], each cut into slices"""
    names = list(joints)
    nodes = []
    for n, (p, at) in joints.items():
        base = np.array(joints[p][1]) if p else np.zeros(3)
        nodes.append({'name': n, 'translation': [float(v) for v in np.array(at) - base],
                      'children': [names.index(c) for c in names if joints[c][0] == n]})
    P, J, F = [], [], []
    for joint, lo, hi in boxes:
        lo, hi = np.array(lo, float), np.array(hi, float)
        for k in range(4):                                  # slices along x, so a sole has points along its length
            a, b = lo.copy(), hi.copy()
            a[0], b[0] = lo[0] + (hi[0] - lo[0]) * k / 4, lo[0] + (hi[0] - lo[0]) * (k + 1) / 4
            F.append(FACES + 8 * len(P)); P.append(a + BOX * (b - a)); J += [names.index(joint)] * 8
    P, F, J = np.concatenate(P), np.concatenate(F), np.array(J)
    doc, binc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0, len(nodes)]}], 'nodes': nodes}, bytearray()
    four = lambda v, rest=0.0: np.stack([v] + [np.full(len(v), rest)] * 3, 1)
    pos = RC.add_accessor(doc, binc, P, 'VEC3')
    doc['accessors'][pos].update(min=P.min(0).tolist(), max=P.max(0).tolist())
    ji, wi = RC.add_accessor(doc, binc, four(J), 'VEC4'), RC.add_accessor(doc, binc, four(np.ones(len(J))), 'VEC4')
    # joints and indices are whole numbers in glTF
    for arr, typ in ((four(J).astype('<u2'), 'VEC4'), (F.astype('<u2').reshape(-1, 1), 'SCALAR')):
        while len(binc) % 4:
            binc.append(0)
        doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(binc), 'byteLength': arr.nbytes})
        binc.extend(arr.tobytes())
        doc['accessors'].append({'bufferView': len(doc['bufferViews']) - 1, 'componentType': 5123, 'count': len(arr), 'type': typ})
    ji, idx = len(doc['accessors']) - 2, len(doc['accessors']) - 1
    inv = np.repeat(np.eye(4)[None], len(names), 0)
    inv[:, :3, 3] = [-np.array(joints[n][1]) for n in names]
    ibm = RC.add_accessor(doc, binc, inv.transpose(0, 2, 1).reshape(-1, 16), 'MAT4')
    doc['meshes'] = [{'primitives': [{'attributes': {'POSITION': pos, 'JOINTS_0': ji, 'WEIGHTS_0': wi}, 'indices': idx}]}]
    doc['skins'] = [{'joints': list(range(len(names))), 'inverseBindMatrices': ibm}]
    nodes.append({'name': 'body', 'mesh': 0, 'skin': 0})
    RC.write_glb(path, doc, binc)


def two_legs(path):
    joints = {'spine_1': (None, (0, 1.0, 0)), 'spine_2': ('spine_1', (0, 1.3, 0)), 'head': ('spine_2', (0, 1.6, 0))}
    boxes = [('spine_1', (-.1, .95, -.15), (.1, 1.3, .15)), ('spine_2', (-.1, 1.3, -.15), (.1, 1.55, .15)), ('head', (-.1, 1.6, -.1), (.1, 1.8, .1))]
    for s, z in (('l', -.1), ('r', .1)):
        joints |= {f'leg_1_{s}': ('spine_1', (0, .95, z)), f'leg_2_{s}': (f'leg_1_{s}', (.01, .5, z)), f'leg_3_{s}': (f'leg_2_{s}', (0, .08, z))}
        boxes += [(f'leg_1_{s}', (-.05, .5, z - .05), (.05, .95, z + .05)), (f'leg_2_{s}', (-.04, .08, z - .04), (.04, .5, z + .04)),
                  (f'leg_3_{s}', (-.07, 0, z - .05), (.18, .08, z + .05))]
    body_glb(path, joints, boxes)


def four_legs(path):
    joints = {'spine_1': (None, (-.3, .6, 0)), 'spine_2': ('spine_1', (.3, .6, 0)), 'head': ('spine_2', (.5, .8, 0))}
    boxes = [('spine_1', (-.4, .5, -.12), (0, .7, .12)), ('spine_2', (0, .5, -.12), (.4, .7, .12)), ('head', (.45, .75, -.08), (.7, .95, .08))]
    for k, top, x in (('h', 'spine_1', -.3), ('f', 'spine_2', .3)):
        for s, z in (('l', -.1), ('r', .1)):
            joints |= {f'{k}leg_1_{s}': (top, (x, .55, z)), f'{k}leg_2_{s}': (f'{k}leg_1_{s}', (x, .3, z)), f'{k}leg_3_{s}': (f'{k}leg_2_{s}', (x, .07, z))}
            boxes += [(f'{k}leg_1_{s}', (x - .04, .3, z - .04), (x + .04, .55, z + .04)), (f'{k}leg_2_{s}', (x - .03, .07, z - .03), (x + .03, .3, z + .03)),
                      (f'{k}leg_3_{s}', (x - .04, 0, z - .04), (x + .08, .07, z + .04))]
    body_glb(path, joints, boxes)


def quiet(f, *a):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        code = f(*a)
    return code, out.getvalue()


class Feet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.dir.cleanup)
        cls.tmp = Path(cls.dir.name)

    def measure(self, make, name, clips='idle,walk_slow,walk,walk_fast,turn'):
        src, out = self.tmp / f'{name}.glb', self.tmp / f'{name}_anim.glb'
        make(src)
        with mock.patch.object(sys, 'argv', ['rig_clips.py', str(src), '--out', str(out), '--clips', clips]):
            self.assertIn(quiet(RC.main)[0], (0, None))
        body = CC.Body(out)
        speeds = body.doc['extras']['clips']['walk_speeds_mps']
        return {a['name']: CC.check_clip(body, a, speeds.get(a['name'], 0.0), inside=False) for a in body.doc['animations']}

    def test_feet_keep_still_on_the_floor(self):
        for make in (two_legs, four_legs):
            for clip, r in self.measure(make, make.__name__).items():
                with self.subTest(body=make.__name__, clip=clip):
                    # the frame in which a foot leaves the floor still counts as standing: about 10 to 15% on two legs
                    self.assertLess(r['slide_pct'], 20 if make is two_legs else 8)
                    self.assertLess(r['sink_pct'], 0.5)
                    self.assertLess(r['hover_pct'], 0.5)
                    self.assertLess(r['jump_pct'], 0.1)

    def test_the_measure_sees_a_sliding_walk(self):
        with mock.patch.object(RC, 'plant_feet', lambda *a: None):
            r = self.measure(two_legs, 'sliding', 'walk')['walk']
        self.assertGreater(r['slide_pct'], 60)

    def test_the_knee_bends_forward_and_reaches(self):
        u, v = np.array([0.0, -.45, 0]), np.array([0.0, -.42, 0])
        for d in ([.2, -.8, 0], [-.3, -.7, .05], [0, -.6, 0]):
            q1, q2 = RC.bend_leg(u, v, np.array(d, float), -1.0)
            knee = RC.q_mat(q1) @ u
            np.testing.assert_allclose(knee + RC.q_mat(q1) @ RC.q_mat(q2) @ v, d, atol=1e-6)
            self.assertGreater(knee[0] * -d[1] + knee[1] * d[0], 0)      # in front of the line from hip to ankle


def with_clip(src, out, name, frames, hips=None, turns=None):
    """the model with one clip: hips [(x, y, z) a frame] for spine_1's place, turns {joint: [(x, y, z, w) a frame]}"""
    doc, binc = RC.read_glb(src)
    idx = {n.get('name'): i for i, n in enumerate(doc['nodes'])}
    tin = RC.add_accessor(doc, binc, np.arange(frames) / 24, 'SCALAR')
    an = {'name': name, 'samplers': [], 'channels': []}
    for node, path, vals in ([('spine_1', 'translation', hips)] if hips is not None else []) + [(j, 'rotation', q) for j, q in (turns or {}).items()]:
        an['samplers'].append({'input': tin, 'output': RC.add_accessor(doc, binc, np.array(vals, float), 'VEC3' if path == 'translation' else 'VEC4'), 'interpolation': 'LINEAR'})
        an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': idx[node], 'path': path}})
    doc['animations'] = [an]
    RC.write_glb(out, doc, binc)
    return CC.Body(out), an


class OnTheFloor(unittest.TestCase):
    """what counts as standing on the floor, and what else lies on it"""

    def setUp(self):
        self.keep = tempfile.TemporaryDirectory(); self.tmp = Path(self.keep.name)
        two_legs(self.tmp / 'm.glb')

    def tearDown(self):
        self.keep.cleanup()

    def test_a_foot_coming_down_in_the_air_is_no_slide(self):
        """both feet 5 cm up (more than GROUNDED, less than OFF_FLOOR), one swinging fast: the lowest foot is not standing"""
        n = 12
        swing = [[math.sin(a / 2), 0, 0, math.cos(a / 2)] for a in np.radians(np.linspace(-30, 30, n))]
        body, an = with_clip(self.tmp / 'm.glb', self.tmp / 'a.glb', 'leap', n, hips=[[0, 1.05, 0]] * n, turns={'leg_1_l': swing})
        r = CC.check_clip(body, an, 0.0, inside=False)
        self.assertGreater(r['hover_pct'], CC.GROUNDED * 100)
        self.assertEqual(r['slide_pct'], 0.0)

    def test_a_standing_foot_that_slips_is_still_seen(self):
        n = 12
        body, an = with_clip(self.tmp / 'm.glb', self.tmp / 'b.glb', 'skid', n, hips=[[x, 1.0, 0] for x in np.linspace(0, 0.3, n)])
        r = CC.check_clip(body, an, 0.0, inside=False)
        self.assertGreater(r['slide_pct'], 10); self.assertGreater(r['touch_pct'], 10)

    def test_a_body_that_lies_and_slips_is_told_by_its_part(self):
        """lying on its side (feet off the floor), pushed along: the slip is on the body, not the feet"""
        n = 12
        side = [[0, 0, math.sin(math.pi / 4), math.cos(math.pi / 4)]] * n
        body, an = with_clip(self.tmp / 'm.glb', self.tmp / 'c.glb', 'lie', n, hips=[[x, 0.1, 0] for x in np.linspace(0, 0.4, n)], turns={'spine_1': side})
        r = CC.check_clip(body, an, 0.0, inside=False)
        self.assertGreater(r['touch_pct'], 10, r)
        self.assertIn(r['touch_part'], ('body', 'leg_l', 'leg_r'))


class UniMateParts(unittest.TestCase):
    PAR = [-1, 0, 0, 1, 2]
    REST = np.array([[0, 1, 0], [.3, 1, 0], [-.3, 1, 0], [.3, .5, 0], [-.3, .5, 0]], float)

    def test_no_turn_gives_the_rest_pose(self):
        feat = np.zeros((4, 5, 12)); feat[..., 3], feat[..., 7] = 1, 1; feat[:, 0, 1] = 1
        turn, root, pos = U.decode(feat, self.PAR, self.REST)
        np.testing.assert_allclose(turn, np.broadcast_to(np.eye(3), turn.shape), atol=1e-9)
        np.testing.assert_allclose(pos, np.broadcast_to(self.REST, pos.shape), atol=1e-9)

    def test_the_solver_follows_a_known_curve(self):
        np.testing.assert_allclose(U.dopri5(lambda t, y: y, np.ones(3)), np.e, rtol=2e-3)

    def test_joint_labels(self):
        want = {'spine_1': 'Hips', 'spine_2': 'Spine', 'neck_2': 'Neck', 'tail_3': 'Tail', 'hleg_1_l': 'Left Back Thigh', 'hleg_3_l': 'Left Back Ankle', 'fleg_4_r': 'Right Front Foot', 'wing_4_r': 'Right Wing End',
                'leg_2_r': 'Right Knee', 'index_1_l': None, 'grip_r': None}
        self.assertEqual({n: U.joint_label(n) for n in want}, want)

    def test_our_axes_and_the_models_agree(self):
        np.testing.assert_allclose(U.TO_MODEL @ [1, 0, 0], [0, 0, 1])           # forward
        np.testing.assert_allclose(U.TO_MODEL @ [0, 0, -1], [1, 0, 0])          # its left
        self.assertAlmostEqual(np.linalg.det(U.TO_MODEL), 1.0)


if __name__ == '__main__':
    unittest.main()
