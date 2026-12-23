"""Props in people's hands: the grip (hold.py), who has what when (handling.py), and Godot putting it in the hand.
The person, the clips and the props are made here, so no downloaded file is needed.

    python -m unittest tests.test_hold        (from the studio folder; the last class needs Godot)
"""
import copy
import json
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
sys.path.insert(0, str(HERE))
import clip_source as CS          # noqa: E402
import handling as HD             # noqa: E402
import hold as HO                 # noqa: E402
import retarget_clips as R        # noqa: E402
import rig_clips as RC            # noqa: E402
import test_godot_twoway as TW    # noqa: E402
import test_retarget_clips as RT  # noqa: E402  (its person and its clip maker)
from paths import P               # noqa: E402

LAMP, BOX = {'at': 'top', 'carry': 'raised'}, {}


def block(path, size):
    """a box-shaped prop standing on its origin: size = (front to back, height, side to side)"""
    x, y, z = size[0] / 2, size[1], size[2] / 2
    v = np.array([[a, b, c] for a in (-x, x) for b in (0, y) for c in (-z, z)], np.float32)
    doc, binc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': 'prop', 'mesh': 0}]}, bytearray()
    at = RC.add_accessor(doc, binc, v, 'VEC3')
    doc['meshes'] = [{'primitives': [{'attributes': {'POSITION': at}}]}]
    RC.write_glb(path, doc, binc)


def slerp(a, b, w):
    p, q = np.array(RC.mat_quat(a)), np.array(RC.mat_quat(b))
    q = -q if p @ q < 0 else q
    t = np.arccos(min(1.0, p @ q))
    x, y, z, s = p if t < 1e-6 else (np.sin((1 - w) * t) * p + np.sin(w * t) * q) / np.sin(t)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * s), 2 * (x * z + y * s)], [2 * (x * y + z * s), 1 - 2 * (x * x + z * z), 2 * (y * z - x * s)],
                     [2 * (x * z - y * s), 2 * (y * z + x * s), 1 - 2 * (x * x + y * y)]])


class Person(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keep = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls.keep.name)
        human = cls.tmp / 'human'; human.mkdir()
        RT.write_clip(human / 'rest-pose.glb')
        RT.write_walk(human / 'walk.glb')
        down = {f'upperarm_{s}': np.zeros(31) for s in 'lr'}
        RT.write_clip(human / 'idle.glb', {'spine_03': 2 * np.sin(np.linspace(0, 2 * np.pi, 31)), **down}, 31)
        swing = np.concatenate([np.linspace(0, 60, 8), np.linspace(60, -100, 8), np.linspace(-100, 0, 15)])
        RT.write_clip(human / 'fling.glb', {'upperarm_r': swing}, 31)
        cls.bare = cls.tmp / 'bare.glb'; RT.person_glb(cls.bare)
        cls.body = cls.tmp / 'body.glb'
        R.retarget(cls.bare, human, 'human', cls.body)
        cls.box, cls.lamp = cls.tmp / 'box.glb', cls.tmp / 'lamp.glb'
        block(cls.box, (0.34, 0.3, 0.42)); block(cls.lamp, (0.14, 0.24, 0.14))
        cls.out = cls.tmp / 'held.glb'
        moves = [{'do': 'pick_up'}, {'do': 'put_down'}, {'do': 'give', 'up_m': 0.9}, {'do': 'take', 'up_m': 0.9}]
        cls.reps = {'box': HO.add(cls.body, cls.out, cls.box, 'box', BOX, ['idle', 'walk'], 'idle', moves)}
        cls.reps['lamp'] = HO.add(cls.out, cls.out, cls.lamp, 'lamp', LAMP, ['idle', 'walk'], 'idle', [{'do': 'pick_up'}, {'do': 'throw', 'clip': 'fling'}])

    @classmethod
    def tearDownClass(cls):
        cls.keep.cleanup()

    def holder(self, pid):
        p = HO.Holder(self.out, HO.Prop(getattr(self, pid)), pid, self.reps[pid]['grip'], keep=True)
        p.place([])
        return p

    def off(self, p, W):
        """how far the palms are from the grip points, as a share of the height, in one pose {joint: 4x4}"""
        n = W[p.node]
        return max(np.linalg.norm(h[:3, 3] + h[:3, :3] @ p.spot(s) - n[:3, 3] - n[:3, :3] @ p.holds[s])
                   for s in p.sides for h in [W[p.rig.idx(f'hand_{s}')]]) / p.H


class Grip(Person):
    def test_the_size_decides_how_it_is_held(self):
        self.assertEqual({k: self.reps['box']['grip'][k] for k in ('hands', 'at', 'carry')}, {'hands': 2, 'at': 'sides', 'carry': 'front'})
        self.assertEqual({k: self.reps['lamp']['grip'][k] for k in ('hands', 'side')}, {'hands': 1, 'side': 'r'})
        stick = HO.settle({}, np.array([0.03, 0.8, 0.03]), 1.8)
        self.assertEqual((stick['carry'], stick['at']), ('upright', 'low'), 'a stick or a sword by its handle')

    def test_the_hands_stay_on_it_in_every_clip(self):
        for pid, rep in self.reps.items():
            self.assertEqual(rep['warn'], [])
            for name, r in HO.check(self.out, getattr(self, pid), rep).items():
                self.assertLess(r['gap'], 1.0, f'{name}: percent of the height between palm and prop')

    def test_bending_far_over_does_not_turn_it_round(self):
        # past a right angle the chest looks behind itself, and the hand and the prop once swung round there and back
        p = self.holder('lamp')
        for yaw in (0, 70, -150):
            for lean in (np.linspace(0, -130, 40), np.linspace(0, 60, 40)):         # forward and down, and backward
                W = np.tile(np.eye(4), (40, 1, 1)); W[:, :3, :3] = HO.turn(HO.Y, yaw) @ HO.turn(HO.Z, lean)
                got = p.heading({p.chest: W}, False)
                self.assertLess(np.abs((got - yaw + 180) % 360 - 180).max(), 1.0, f'turned {yaw}, leaning to {lean[-1]:.0f}')
        W = np.tile(np.eye(4), (40, 1, 1)); W[:, :3, :3] = HO.turn(HO.Y, 30) @ HO.turn(HO.X, np.linspace(0, 90, 40))
        self.assertLess(np.abs(p.heading({p.chest: W}, False) - 30).max(), 1.0, 'and lying down on its side')

    def test_a_bucket_in_a_deep_crouch_does_not_break_the_wrist(self):
        # it stands on the ground while the other hand puts something down, so the arm is folded and the forearm lies flat
        pail, out = self.tmp / 'pail.glb', self.tmp / 'pail_held.glb'; block(pail, (0.26, 0.42, 0.26))
        rep = HO.add(self.body, out, pail, 'pail', {'at': 'top', 'carry': 'low', 'side': 'l'}, ['idle'], 'idle', [{'do': 'pick_up'}])
        p = HO.Holder(out, HO.Prop(pail), 'pail', rep['grip'], keep=True); p.place([])
        _, W0, _ = p.clip('idle')
        W = p.bend({j: m[:1] for j, m in W0.items()}, HO.ease(np.arange(60) / 30, 0, 1.5))
        at, Rp = p.carried(W, False)
        S = W[p.rig.idx('arm_1_l')][:, :3, 3]
        aim, R3 = p.wrists('l', at, Rp, p.level(Rp), S, -0.45 * HO.X - 0.8 * HO.Y + 0.35 * HO.OUT['l'])
        E, T, _ = HO.two_bone(S, aim, p.la['l'], p.lb['l'], -0.45 * HO.X - 0.8 * HO.Y + 0.35 * HO.OUT['l'])
        fold = np.degrees(np.arccos(np.clip(HO.dot(HO.unit(R3 @ p.hand['l']['frame'][:, 0]), HO.unit(T - E))[:, 0], -1, 1)))
        self.assertLess(fold.max(), 70, 'as far as a wrist goes')
        self.assertLess(np.abs(np.diff(fold)).max(), 15, 'and it does not jump')

    def test_and_while_one_clip_blends_into_the_next(self):
        # what a player does between two clips: every joint's own turn and place mixed, not the finished pose
        for pid, a, b in (('box', 'idle', 'walk'), ('lamp', 'idle', 'walk'), ('lamp', 'idle', 'throw_fling')):
            p = self.holder(pid)
            A, B = p.clip(f'held_{pid}__{a}')[1], p.clip(f'held_{pid}__{b}')[1]
            for i in range(9):
                w, W = i / 8, {}
                for j in p.body.order:
                    q = p.rig.parent.get(j)
                    la, lb = (m[j][i] if q not in W else np.linalg.inv(m[q][i]) @ m[j][i] for m in (A, B))
                    m = np.eye(4)
                    m[:3, :3], m[:3, 3] = slerp(la[:3, :3], lb[:3, :3], w), (1 - w) * la[:3, 3] + w * lb[:3, 3]
                    W[j] = W[q] @ m if q in W else m
                self.assertLess(self.off(p, W), 0.02, f'{pid}: {a} into {b}, {w:.0%} of the way')

    def test_it_is_taken_where_it_stands_and_put_where_it_stays(self):
        for pid, do in (('box', 'pick_up'), ('box', 'put_down'), ('lamp', 'pick_up')):
            p, m = self.holder(pid), next(m for m in self.reps[pid]['moves'] if m['do'] == do)
            ts, W, _ = p.clip(m['hold_clip'])
            k = int(round(m['switch_s'] * HO.FPS))
            x, y, z = W[p.node][k][:3, 3]
            self.assertLess(np.abs(np.array([x, -z, y - p.floor]) - m['rest']).max(), 0.01, f'{pid} {do}')
            self.assertAlmostEqual(m['rest'][2], 0, delta=0.01, msg='on the ground')
            feet = np.array([W[p.rig.idx(f'leg_3_{s}')][:, :3, 3] for s in 'lr'])
            self.assertLess(np.ptp(feet, axis=1).max(), 0.03, 'the feet stay where they are')

    def test_the_legs_and_the_head_of_a_clip_are_left_alone(self):
        p = self.holder('box')
        a, b = p.clip('walk')[1], p.clip('held_box__walk')[1]
        for n in ('spine_1', 'head', 'leg_1_l', 'leg_2_r', 'leg_3_l'):
            self.assertLess(np.abs(a[p.rig.idx(n)] - b[p.rig.idx(n)]).max(), 1e-4, n)

    def test_a_pail_goes_round_the_leg(self):
        out = self.tmp / 'pail.glb'
        rep = HO.add(self.body, out, self.lamp, 'lamp', {'at': 'top', 'carry': 'low'}, ['idle', 'walk'], 'idle', [{'do': 'pick_up'}, {'do': 'put_down'}])
        for name, r in HO.check(out, self.lamp, rep).items():
            self.assertLess(r['inside'], 1.5, f'{name}: percent of the height it goes into the body')
            self.assertLess(r['gap'], 1.0, name)

    def test_a_second_run_leaves_nothing_behind(self):
        again = self.tmp / 'again.glb'
        HO.add(self.out, again, self.lamp, 'lamp', {**LAMP, 'side': 'l'}, ['idle'], 'idle', [])
        doc = RC.read_glb(again)[0]
        names = [n.get('name') for n in doc['nodes']]
        self.assertEqual(names.count('hold_lamp'), 1)
        under = [n['name'] for n in doc['nodes'] if names.index('hold_lamp') in n.get('children', [])]
        self.assertEqual(under, ['hand_l'], 'the prop changed hands')
        self.assertEqual([a['name'] for a in doc['animations'] if a['name'].startswith('held_lamp')], ['held_lamp__idle'])
        self.assertTrue(any(a['name'] == 'held_box__walk' for a in doc['animations']), 'the other prop keeps its clips')

    def test_two_hands_push_a_box_off_and_swing_it(self):
        out = self.tmp / 'x.glb'
        rep = HO.add(self.body, out, self.box, 'box', BOX, ['idle', 'fling'], 'idle', [{'do': 'throw', 'clip': 'fling'}], ['fling'])
        self.assertEqual(rep['warn'], [])
        push = rep['moves'][0]
        self.assertGreater(push['speed'][0], 0.8 * 1.8, 'it goes forward'); self.assertGreater(push['speed'][2], 0, 'and up')
        self.assertLess(abs(push['speed'][1]), 0.3 * push['speed'][0])
        for name, r in HO.check(out, self.box, rep).items():
            self.assertLess(r['gap'], 1.0, name)

    def test_two_fists_on_one_handle(self):
        out, pole = self.tmp / 'pole_held.glb', self.tmp / 'pole.glb'
        block(pole, (0.04, 1.2, 0.04))
        rep = HO.add(self.body, out, pole, 'pole', {'hands': 2}, ['idle', 'walk'], 'idle', [{'do': 'give', 'up_m': 1.1}])
        self.assertEqual((rep['grip']['at'], rep['grip']['carry'], rep['warn']), ('low', 'upright', []))
        for name, r in HO.check(out, pole, rep).items():
            self.assertLess(r['gap'], 1.0, name)
        p = HO.Holder(out, HO.Prop(pole), 'pole', rep['grip'], keep=True); p.place([])
        self.assertGreater(abs(p.holds['r'][1] - p.holds['l'][1]), 0.05 * p.H, 'one hand above the other')

    def test_both_fists_stay_on_in_a_wide_blow(self):
        out, pole = self.tmp / 'blow.glb', self.tmp / 'pole2.glb'
        block(pole, (0.04, 1.2, 0.04))
        rep = HO.add(self.body, out, pole, 'pole', {'hands': 2}, ['fling'], 'idle', [], ['fling'])
        self.assertEqual(rep['warn'], [])
        p = HO.Holder(out, HO.Prop(pole), 'pole', rep['grip'], keep=True); p.place([])
        _, W, _ = p.clip(rep['clips']['fling'])
        for s in 'rl':
            h, N = W[p.rig.idx(f'hand_{s}')], W[p.node]
            off = h[:, :3, 3] + h[:, :3, :3] @ p.spot(s) - N[:, :3, 3] - N[:, :3, :3] @ p.holds[s]
            self.assertLess(np.linalg.norm(off, axis=1).max(), 0.01 * p.H, s)

    def test_a_long_prop_leans_clear_of_the_face(self):
        out, pole = self.tmp / 'blade_held.glb', self.tmp / 'blade.glb'
        block(pole, (0.03, 0.9, 0.06))
        for side in 'rl':
            rep = HO.add(self.body, out, pole, 'blade', {'side': side}, ['idle'], 'idle', [])
            p = HO.Holder(out, HO.Prop(pole), 'blade', rep['grip'], keep=True)
            _, W, _ = p.clip('held_blade__idle')
            N, head = W[p.node], W[p.rig.idx('head')][:, 2, 3]
            tip = N[:, :3, 3] + N[:, :3, :3] @ np.array([0, 0.9, 0])
            self.assertGreater((HO.OUT[side][2] * (tip[:, 2] - head)).min(), 0.12 * p.H, f'{side}: seen from the front the tip is beside the head')

    def test_it_does_not_hang_into_the_ground(self):
        out = self.tmp / 'low.glb'
        rep = HO.add(self.body, out, self.lamp, 'lamp', {'at': 'top', 'carry': 'low'}, ['idle'], 'idle', [{'do': 'pick_up'}])
        p = HO.Holder(out, HO.Prop(self.lamp), 'pail', {'at': 'top', 'carry': 'low', 'side': 'l'})
        p.place([p.clip('idle')])
        _, W, _ = p.clip(rep['moves'][0]['hold_clip'])         # it bends down for one while the other hand has a second one
        at, Rp = p.carried(W, False)
        low = (at[:, None] + np.einsum('tij,cj->tci', Rp, p.corners()))[:, :, 1].min()
        self.assertGreaterEqual(low, p.floor - 1e-6)

    def test_a_box_at_an_angle_is_reached(self):
        out = self.tmp / 'angled.glb'
        rep = HO.add(self.body, out, self.box, 'box', BOX, [], 'idle', [{'do': 'pick_up', 'yaw': y} for y in (0, 20, -20, 45)])
        self.assertEqual(rep['warn'], [])
        for name, r in HO.check(out, self.box, rep).items():
            self.assertLess(r['gap'], 1.0, name)

    def test_a_thing_is_given_standing_up(self):
        out = self.tmp / 'given.glb'
        rep = HO.add(self.body, out, self.box, 'box', BOX, [], 'idle', [{'do': d, 'up_m': 0.65 * 1.8} for d in ('give', 'take')])
        for m in rep['moves']:
            self.assertLess(m['crouch'], 0.1, m['do'])
        self.assertLess(np.abs(np.subtract(*(m['middle'] for m in rep['moves']))).max(), 0.01, 'both have it in the same place')

    def test_no_arms_cannot_hold(self):
        legs = self.tmp / 'legs.glb'; RT.BODY.two_legs(legs)
        with self.assertRaises(ValueError):
            HO.add(legs, self.tmp / 'x.glb', self.box, 'box', BOX)


def script(sam=(), mia=(), box=True, **more):
    return {'characters': [{'id': 'sam', 'height_m': 1.8}, {'id': 'mia', 'height_m': 1.7}],
            'props': [{'id': 'box', 'height_m': 0.3, 'grip': {}}, {'id': 'lamp', 'height_m': 0.24, 'grip': LAMP}, {'id': 'cup', 'height_m': 0.1, 'grip': {}}, {'id': 'hat', 'height_m': 0.2}],
            'scenes': [{'id': 's1', 'cast': [{'id': 'sam', 'at': [0, 0], 'face_deg': 90, 'actions': list(sam), **more},
                                             {'id': 'mia', 'at': [3, 0], 'actions': list(mia)}] + ([{'id': 'box', 'at': [0.5, 0]}] if box else [])}]}


def boxed(d):
    d['props'][0]['grip'] = {'at': 'sides'}
    return d


def sided(d):
    for p in d['props']:
        if 'grip' in p:
            p['grip'] = {'side': 'r'}
    return d


def act(do, prop='box', at=0.1, **k):
    return {'do': do, 'prop': prop, 'during': [at, 0.95], **k}


class Handling(Person):
    def models(self, d):
        """what the models step leaves for the two people, with this file's own clips"""
        need = HD.plan(d, d['scenes'][0], None, 0.0, 10.0, 10.0)
        out = {pid: {'height_m': 0.3, 'glb': f'{pid}.glb'} for pid in ('box', 'lamp')}
        for cid in ('sam', 'mia'):
            held = {}
            for (who, pid), moves in need.items():
                if who == cid:
                    moves = [dict(m, clip='fling') if m['do'] == 'throw' else m for m in copy.deepcopy(moves)]
                    moves = [{k: v for k, v in m.items() if k != 'beside'} for m in moves]
                    held[pid] = HO.add(self.body, self.tmp / f'{cid}.glb', getattr(self, pid), pid, HD.grips(d)[pid]['grip'], ['idle', 'walk'], 'idle', moves)
            out[cid] = {'height_m': 1.8, 'held': held}
        return out

    def plan(self, d, said=None):
        m = self.models(d)
        return m, HD.plan(d, d['scenes'][0], m, 0.5, 10.0, 11.0, say=(said if said is not None else []).append)

    def test_a_script_without_grips_is_left_alone(self):
        d = script(box=False)
        self.assertIsNone(HD.plan(d, d['scenes'][0], {'sam': {}, 'mia': {}}, 0, 10, 10))
        self.assertEqual(HD.problems(d), [])

    def test_carried_from_here_to_there(self):
        d = script([act('pick_up', at=0.0), act('put_down', at=0.7)], move_to=[3, -1], move=[0.1, 0.6])
        self.assertEqual(HD.problems(d) + CS.problems(d), [])
        m, p = self.plan(d)
        sam = next(c for c in p['cast'] if c['id'] == 'sam')
        self.assertNotIn('actions', sam); self.assertNotIn('box', [c['id'] for c in p['cast']], 'the prop is an object of its own')
        up, down = (x[2] for x in p['people']['sam']['moves'])
        self.assertGreaterEqual(0.5 + 10 * sam['move'][0], 0.5 + up['length_s'] - 0.01, 'the walk waits for the box')
        on, off = p['props']['box']['owners']
        self.assertEqual((on[1], off[1]), ('sam', None))
        self.assertAlmostEqual(on[0], 0.5 + up['switch_s'], places=3)
        reach = HD.world(sam['at'], 90, up['middle'])
        self.assertLess(np.hypot(reach[0] - 0.5, reach[1]), 0.02, 'it stands where it can reach the box')
        keys = [[0.0, 'idle'], [4.0, 'walk'], [6.5, 'idle']]
        clips, loops = {'idle': 'idle', 'walk': 'walk'}, ['idle', 'walk']
        track = HD.clip_track(m['sam'], p['people']['sam'], keys, clips, loops, 11.0)
        self.assertEqual([clips[n] for _, n in track], ['idle', up['hold_clip'], 'held_box__idle', 'held_box__walk', 'held_box__idle', down['hold_clip'], 'idle'])
        objs, tracks, _ = HD.objects(p, m, lambda x, y: 0.0, 24, 11.0)
        weight = next(t for t in tracks if t['prop'].startswith('set:w_'))
        self.assertEqual([k[1] for k in weight['keys']], [0.0, 1.0, 0.0])

    def test_given_from_one_to_the_other(self):
        d = script([act('pick_up', at=0.0), act('give', at=0.4, to='mia')])
        m, p = self.plan(d)
        self.assertEqual([w for _, w in p['props']['box']['owners']], ['sam', 'mia'])
        t = p['props']['box']['owners'][-1][0]
        places = []
        for c in p['cast']:
            k = next(x for a, b, x in p['people'][c['id']]['moves'] if x['do'] in ('give', 'take') and abs(a + x['switch_s'] - t) < 1e-3)
            places.append([*HD.world(c['at'], c['face_deg'], k['middle']), k['middle'][2]])
        self.assertLess(np.abs(np.subtract(*places)).max(), 0.02, 'both have it in the same place when it changes hands')

    def test_a_tall_one_and_a_small_one_do_not_stand_inside_each_other(self):
        self.assertEqual(HD.given_at(1.8, 1.7), round(0.65 * 1.7, 3), 'about as tall: at the elbows')
        for small, big in ((0.62, 0.95), (1.1, 1.8), (1.0, 3.0)):
            up = HD.given_at(big, small)
            self.assertEqual(up, HD.given_at(small, big))
            self.assertLessEqual(up, 0.85 * small + 1e-3)
        out, H = self.tmp / 'tall.glb', 1.8                     # what the tall one of 1.8 and 1.3 m does, by its own height
        rep = HO.add(self.body, out, self.lamp, 'lamp', {}, [], 'idle', [{'do': 'give', 'up_m': u} for u in (0.65 * 1.3, HD.given_at(H, 1.3))])
        before, now = (m['middle'][0] for m in rep['moves'])
        self.assertGreater(now, before + 0.04 * H, 'it holds it further out')

    def test_thrown_it_flies_lands_and_lies_still(self):
        d = script([act('throw', 'lamp', 0.3, to=[4, 1])], box=False, holds=['lamp'])
        m, p = self.plan(d)
        t0, k, foot, face, to = p['props']['lamp']['flights'][0]
        pos, rot, end = HD.flight(t0, k, foot, face, to, lambda x, y: 0.0, 24, 11.0, 0)
        z = np.array([q[1][2] for q in pos])
        self.assertGreaterEqual(z.min(), 0); self.assertAlmostEqual(z[-1], 0, places=6)
        self.assertEqual(len(k['box']), 2, 'the throw tells how big the prop is')
        top = int(z.argmax())
        first = pos[top + int(np.argmax(np.diff(z[top:]) >= 0))][1]            # where it stops coming down
        self.assertLess(np.hypot(first[0] - 4, first[1] - 1), 0.35, 'it comes down where it was thrown to')
        self.assertLess(max(abs(rot[-1][1][0]), abs(rot[-1][1][1])) % 360, 1.0, 'it stands')

    def test_a_thrown_box_never_goes_into_the_ground(self):
        lo, hi = [-0.17, 0.0, -0.21], [0.17, 0.3, 0.21]
        C = np.array([[a, -c, b] for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (lo[2], hi[2])])        # Y up to Z up
        hill = lambda x, y: 0.1 * x
        for tilt in (0, 40, -70):
            for to in ([2.1, -0.2], [5, 1], None):
                for ground in (lambda x, y: 0.0, hill):
                    k = {'rest': [0.4, 0, 0.8], 'turn': HO.turn(HO.Z, tilt).tolist(), 'speed': [2.0, 0, 1.5], 'box': [lo, hi]}
                    pos, rot, end = HD.flight(1.0, k, [0, 0], 90, to, ground, 24, 11.0, 0)
                    x, R3 = np.array([q[1] for q in pos]), np.array([self.euler(*q[1]) for q in rot])
                    low = np.einsum('tij,cj->tci', R3, C)[:, :, 2].min(1) + x[:, 2] - [ground(*q[:2]) for q in x]
                    self.assertGreater(low.min(), -0.003, f'tilt {tilt}, to {to}: a corner is under the ground')
                    self.assertAlmostEqual(low[-1], 0, delta=0.003); self.assertGreater(R3[-1][2, 2], 0.9999, 'it stands')
                    step = np.degrees(np.arccos(np.clip((np.einsum('tji,tji->t', R3[1:], R3[:-1]) - 1) / 2, -1, 1)))
                    self.assertLess(step.max(), 30, f'tilt {tilt}, to {to}: it does not jump from one turn to another')

    @staticmethod
    def euler(x, y, z):
        return HO.turn([0, 0, 1], z) @ HO.turn([0, 1, 0], y) @ HO.turn([1, 0, 0], x)

    def test_one_in_each_hand(self):
        d = script([act('pick_up', 'cup', at=0.0), act('put_down', 'lamp', at=0.6)], box=False, holds=['lamp'])
        d['scenes'][0]['cast'].append({'id': 'cup', 'at': [0.5, 0]})
        self.assertEqual(HD.problems(d), []); self.assertEqual(HD.sides(d, 'sam'), {'lamp': 'r', 'cup': 'l'})
        cup, glb = self.tmp / 'cup.glb', self.tmp / 'two.glb'
        block(cup, (0.08, 0.1, 0.08)); glb.write_bytes(self.body.read_bytes())
        info = {'height_m': 1.8, 'names': {'idle': 'idle', 'walk': 'walk'}}
        said = []
        HD.add(d['characters'][0], d, info, glb, lambda pid: {'cup': cup, 'lamp': self.lamp}[pid], said.append)
        self.assertFalse([s for s in said if 'WARN' in s])
        both = info['held']['lamp']['beside']['cup']['idle']
        for pid, side in (('lamp', 'r'), ('cup', 'l')):
            self.assertEqual(info['held'][pid]['grip']['side'], side)
            p = HO.Holder(glb, HO.Prop(cup if pid == 'cup' else self.lamp), pid, info['held'][pid]['grip'], keep=True); p.place([])
            _, W, _ = p.clip(both)
            for f in (0, 10, 20):
                self.assertLess(self.off(p, {j: m[f] for j, m in W.items()}), 0.01, f'{pid} stays in its hand while the other one is held')
        m = {'sam': info, 'mia': {'height_m': 1.7}, **{pid: {'height_m': 0.2, 'glb': f'{pid}.glb'} for pid in ('cup', 'lamp')}}
        p = HD.plan(d, d['scenes'][0], m, 0.5, 10.0, 11.0, say=said.append)
        clips = {'idle': 'idle'}
        track = [clips[n] for _, n in HD.clip_track(info, p['people']['sam'], [[0.0, 'idle']], clips, ['idle'], 11.0)]
        took = p['people']['sam']['moves'][0][2]
        self.assertEqual(track[:3], ['held_lamp__idle', took['beside']['lamp'], both])
        self.assertEqual(track[-1], 'held_cup__idle', 'only the cup is left')

    def test_giving_to_a_place_is_a_mistake_and_does_not_stop_the_check(self):
        for to in ([], [1, 2], None):
            d = script(sam=[{'do': 'give', 'prop': 'lamp', 'to': to, 'during': [0.3, 0.6]}])
            next(c for c in d['scenes'][0]['cast'] if c['id'] == 'sam')['holds'] = ['lamp']
            self.assertTrue(any('`to` must be another character' in e for e in HD.problems(d)), HD.problems(d))

    def test_mistakes_are_named(self):
        bad = {'no prop with a grip': script([act('pick_up', 'hat')]), 'does not hold box': script([act('put_down')]), 'does not stand': script([act('pick_up')], box=False),
               'must be another character': script([act('pick_up', at=0), act('give', at=0.5, to='sam')]), 'already holds': script([act('pick_up')], holds=['lamp', 'cup']),
               'takes both hands': boxed(script([act('pick_up')], holds=['lamp'])), 'a right and a left hand': sided(script(box=False, holds=['lamp', 'cup'])),
               'must be a place': script([act('throw', 'lamp', to='nobody')], holds=['lamp'])}
        for words, d in bad.items():
            self.assertTrue(any(words in e for e in HD.problems(d)), f'{words}: {HD.problems(d)}')
        for grip in ({'hands': 3}, {'at': [0, 2, 0]}, {'colour': 1}, {'hands': 1, 'at': 'sides'}, 'top'):
            self.assertTrue(HO.problem(grip), grip)

    def test_the_desk_page_saves_what_is_done_to_a_prop(self):
        import review_desk as D
        here = self.tmp / 'job'; (here / 'out').mkdir(parents=True)
        (here / 'job.json').write_text(json.dumps({'format': 'pipeline_job.v1', 'name': 't', 'out': (here / 'out').as_posix(), 'stages': [{'id': 'models', 'cmd': ['x'], 'outputs': []}]}))
        d = script(); d['props'][0].pop('grip'); (here / 'script.json').write_text(json.dumps(d, indent=1))
        desk, read = D.Desk(here / 'job.json'), lambda: json.loads((here / 'script.json').read_text())
        self.assertEqual([p['id'] for p in desk.moves_data()['props']], ['box', 'lamp', 'cup', 'hat'])
        two = [act('pick_up', at=0.05), act('put_down', at=0.6)]
        desk.moves_save({'scene': 's1', 'character': 'sam', 'actions': two, 'holds': ''})
        self.assertEqual(read()['scenes'][0]['cast'][0]['actions'], two); self.assertEqual(read()['props'][0]['grip'], {}, 'now it can be held')
        was = read()
        with self.assertRaisesRegex(ValueError, 'does not hold lamp'):
            desk.moves_save({'scene': 's1', 'character': 'mia', 'actions': [act('give', 'lamp', to='sam')]})
        self.assertEqual(read(), was, 'a refused change is not written')
        desk.moves_save({'scene': 's1', 'character': 'mia', 'actions': [act('throw', 'lamp', to=[1, 2], **{'with': 'spear_throw'})], 'holds': 'lamp'})
        mia = read()['scenes'][0]['cast'][1]
        self.assertEqual((mia['holds'], mia['actions'][0]['to'], mia['actions'][0]['with']), (['lamp'], [1, 2], 'spear_throw'))
        desk.moves_save({'scene': 's1', 'character': 'mia', 'actions': [], 'holds': '-'})
        self.assertEqual(read()['scenes'][0]['cast'][1]['holds'], [])


FAR = '''extends SceneTree
var shot: Node3D
var f := 0
var far := 0.0
func _initialize() -> void:
	shot = (load("res://shots/hold.tscn") as PackedScene).instantiate()
	shot.set_process(false)
	root.add_child(shot)
func _process(_d: float) -> bool:
	shot.set_process(false)
	shot.apply_frame(f, false)
	var sk: Skeleton3D = shot.find_child("sam", true, false).find_children("*", "Skeleton3D", true, false)[0]
	var bone := sk.global_transform * sk.get_bone_global_pose(sk.find_bone("hold_lamp"))
	far = maxf(far, (shot.find_child("lamp", true, false) as Node3D).global_position.distance_to(bone.origin))
	f += 1
	if f > 30:
		print("FAR ", far)
		return true
	return false
'''


@unittest.skipUnless(TW.godot_ok(), 'Godot is not set up (GODOT in studio.env)')
class InGodot(Person):
    def test_the_prop_is_in_the_hand_on_every_frame(self):
        """Read from the attachment node it is a frame late, which shows as soon as the arm moves fast"""
        proj = self.tmp / 'proj'; proj.mkdir()
        (proj / 'project.godot').write_text(TW.PROJECT, encoding='utf-8')
        (proj / 'assets').mkdir()
        shutil.copyfile(self.out, proj / 'assets' / 'sam.glb')
        thing = {'pos': [0, 0, 0], 'rot': [0, 0, 0], 'group': 'lead', 'parent': None, 'shapes': [{'prim': 'cyl', 'size': [0.1, 0.1, 0.1], 'at': [0, 0, 0], 'rot': [0, 0, 0], 'color': '#888888'}]}
        spec = {**copy.deepcopy(TW.SPEC), 'id': 'hold', 'duration_s': 2.0, 'tracks': [{'object': 'sam', 'prop': 'clip', 'keys': [[0.0, 'idle'], [0.3, 'throw']]}],
                'objects': [{**thing, 'name': 'sam', 'model': {'glb': 'assets/sam.glb'}, 'clips': {'idle': 'held_lamp__idle', 'throw': 'held_lamp__throw_fling'},
                             'loop_clips': ['idle'], 'xfade': 0.25, 'attach': [{'bone': 'hold_lamp', 'name': 'sam__lamp', 'offset': [0, 0, 0]}]},
                            {**thing, 'name': 'sam__lamp', 'parent': 'sam', 'shapes': []},
                            {**thing, 'name': 'lamp', 'follow': {'anchors': ['sam__lamp']}, 'props': {'w_sam__lamp': 1.0}}]}
        path = self.tmp / 'hold.shotspec.json'; path.write_text(json.dumps(spec), encoding='utf-8')
        sp.run([P('GODOT'), '--headless', '--path', proj, '--import'], capture_output=True, text=True, timeout=60)
        r = sp.run([sys.executable, '-I', TW.P2G, path, '--project', proj, '--models'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        (proj / 'far.gd').write_text(FAR, encoding='utf-8')
        r = sp.run([P('GODOT'), '--headless', '--path', proj, '--quit-after', '200', '--script', 'res://far.gd'], capture_output=True, text=True, timeout=60)
        self.assertIn('FAR ', r.stdout, (r.stdout + r.stderr)[:1500])
        self.assertLess(float(r.stdout.split('FAR ')[1].split()[0]), 0.005)


# the shared bases must not run again as tests of their own
del Person

if __name__ == '__main__':
    unittest.main()
