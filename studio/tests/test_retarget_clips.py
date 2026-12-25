"""Ready-made clips put on our skeletons (retarget_clips.py) and the choice of where a clip comes from (clip_source.py).
The bodies and the clips are made here, so no downloaded file is needed.

    python -m unittest tests.test_retarget_clips        (from the studio folder)
"""
import json
import math
import os
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
sys.path.insert(0, str(HERE))
import captions as CAP            # noqa: E402
import clip_check as CC           # noqa: E402
import clip_source as CS          # noqa: E402
import retarget_clips as R        # noqa: E402
import rig_clips as RC            # noqa: E402
import script3d as S3             # noqa: E402
import test_clip_check as BODY    # noqa: E402  (its body maker)

FPS, HIP, KNEE, ANKLE = 30, 1.0, 0.55, 0.1


def skeleton():
    """{bone: (parent, place)} of a person as Mesh2Motion names them: facing +Z, so their left is +X"""
    b = {'pelvis': (None, (0, 1.05, 0)), 'spine_03': ('pelvis', (0, 1.35, 0)), 'neck_01': ('spine_03', (0, 1.5, 0)), 'head': ('neck_01', (0, 1.6, 0))}
    for s, x in (('l', .1), ('r', -.1)):
        b |= {f'thigh_{s}': ('pelvis', (x, HIP, 0)), f'calf_{s}': (f'thigh_{s}', (x, KNEE, .01)), f'foot_{s}': (f'calf_{s}', (x, ANKLE, 0)),
              f'ball_{s}': (f'foot_{s}', (x, .02, .12)), f'ball_leaf_{s}': (f'ball_{s}', (x, .02, .2)),
              f'clavicle_{s}': ('spine_03', (x / 2, 1.45, 0)), f'upperarm_{s}': (f'clavicle_{s}', (2 * x, 1.45, 0)),
              f'lowerarm_{s}': (f'upperarm_{s}', (2 * x, 1.2, 0)), f'hand_{s}': (f'lowerarm_{s}', (2 * x, .95, 0)), f'middle_01_{s}': (f'hand_{s}', (2 * x, .85, 0))}
    return b


def about_x(deg):
    a = np.radians(np.asarray(deg, float)) / 2
    return np.stack([np.sin(a), 0 * a, 0 * a, np.cos(a)], 1)


def write_clip(path, turns=None, frames=2):
    """a clip GLB: {bone: degrees about X, one per frame}"""
    b = skeleton(); names = list(b)
    nodes = [{'name': n, 'translation': [float(v) for v in np.array(at) - np.array(b[p][1] if p else (0, 0, 0))],
              'children': [names.index(c) for c in names if b[c][0] == n]} for n, (p, at) in b.items()]
    doc, binc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': nodes}, bytearray()
    tin = RC.add_accessor(doc, binc, np.arange(frames) / FPS, 'SCALAR')
    an = {'name': path.stem, 'samplers': [], 'channels': []}
    for n, deg in (turns or {'head': np.zeros(frames)}).items():
        an['samplers'].append({'input': tin, 'output': RC.add_accessor(doc, binc, about_x(deg), 'VEC4'), 'interpolation': 'LINEAR'})
        an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': names.index(n), 'path': 'rotation'}})
    doc['animations'] = [an]
    RC.write_glb(path, doc, binc)


def leg(z, y):
    """degrees of thigh, calf and foot that put the ankle z before the hip and y above where it rests, sole level"""
    a, b = HIP - KNEE, KNEE - ANKLE
    down = HIP - ANKLE - 0.02 - y
    far = min(math.hypot(z, down), (a + b) * 0.999)
    lean = math.atan2(z, down)
    up = math.acos((a * a + far * far - b * b) / (2 * a * far))
    low = math.acos((b * b + far * far - a * a) / (2 * b * far))
    return np.degrees([-(lean + up), up + low, lean - low])


def write_walk(path, step=0.4, frames=30):
    """feet that go back evenly on the floor for half the cycle and swing forward for the other half"""
    turns = {}
    for s, shift in (('l', 0), ('r', 0.5)):
        rows = []
        for i in range(frames + 1):
            u = (i / frames + shift) % 1
            rows.append(leg(step * (0.5 - 2 * u), 0.0) if u < 0.5 else leg(step * (2 * (u - 0.5) - 0.5), 0.12 * math.sin(math.pi * (u - 0.5) * 2)))
        for bone, deg in zip(('thigh', 'calf', 'foot'), np.array(rows).T):
            turns[f'{bone}_{s}'] = deg
    write_clip(path, turns, frames + 1)


def pack(rows):
    """meshoptimizer's vertex codec, the other way round, for the test of unpack_bytes"""
    count, stride = rows.shape
    out, last = bytearray([0xa0]), rows[0].copy()
    most, row = min((8192 // stride) & ~15, 256), 0
    while row < count:
        n = min(most, count - row)
        for k in range(stride):
            d = np.diff(np.concatenate([last[k:k + 1], rows[row:row + n, k]]).astype(np.int16)).astype(np.int8).astype(int)
            z = np.where(d < 0, -2 * d - 1, 2 * d).astype(np.uint8)
            z = np.concatenate([z, np.zeros(-n % 16, np.uint8)]).reshape(-1, 16)
            kinds, body = [], b''
            for g in z:
                kind = 0 if not g.any() else 1 if (g >= 3).sum() < 5 else 2 if (g >= 15).sum() < 5 else 3
                kinds.append(kind)
                if kind == 3:
                    body += g.tobytes()
                elif kind:
                    bits = 2 * kind; full = (1 << bits) - 1
                    v = np.minimum(g, full).reshape(-1, 8 // bits)
                    body += bytes(int(sum(int(x) << (8 - bits * (i + 1)) for i, x in enumerate(r))) for r in v) + g[g >= full].tobytes()
            kinds += [0] * (-len(kinds) % 4)
            out += bytes(sum(c << (2 * i) for i, c in enumerate(kinds[j:j + 4])) for j in range(0, len(kinds), 4)) + body
        last = rows[row + n - 1].copy(); row += n
    return bytes(out) + rows[0].tobytes()


def person_glb(path, toes=False):
    """two legs and two arms held out to the sides"""
    joints = {'spine_1': (None, (0, 1.0, 0)), 'spine_2': ('spine_1', (0, 1.3, 0)), 'head': ('spine_2', (0, 1.6, 0))}
    boxes = [('spine_1', (-.1, .95, -.15), (.1, 1.3, .15)), ('spine_2', (-.1, 1.3, -.15), (.1, 1.55, .15)), ('head', (-.1, 1.6, -.1), (.1, 1.8, .1))]
    for s, d in (('l', -1), ('r', 1)):
        box = lambda n, a, b: boxes.append((n, (a[0], a[1], min(a[2] * d, b[2] * d)), (b[0], b[1], max(a[2] * d, b[2] * d))))
        joints.update({f'leg_1_{s}': ('spine_1', (0, .95, .1 * d)), f'leg_2_{s}': (f'leg_1_{s}', (.01, .5, .1 * d)), f'leg_3_{s}': (f'leg_2_{s}', (0, .08, .1 * d)),
                       f'arm_1_{s}': ('spine_2', (0, 1.45, .2 * d)), f'arm_2_{s}': (f'arm_1_{s}', (0, 1.45, .45 * d)), f'hand_{s}': (f'arm_2_{s}', (0, 1.45, .7 * d))})
        box(f'leg_1_{s}', (-.05, .5, .05), (.05, .95, .15)); box(f'leg_2_{s}', (-.04, .08, .06), (.04, .5, .14)); box(f'leg_3_{s}', (-.07, 0, .05), (.18, .08, .15))
        box(f'arm_1_{s}', (-.04, 1.41, .2), (.04, 1.49, .45)); box(f'arm_2_{s}', (-.04, 1.41, .45), (.04, 1.49, .7)); box(f'hand_{s}', (-.04, 1.42, .7), (.04, 1.48, .85))
        if toes:
            joints[f'toe_{s}'] = (f'leg_3_{s}', (.11, .03, .1 * d)); boxes.pop(-4)
            box(f'leg_3_{s}', (-.07, 0, .05), (.11, .08, .15)); box(f'toe_{s}', (.11, 0, .05), (.18, .05, .15))
    BODY.body_glb(path, joints, boxes)


class Files(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hold = tempfile.TemporaryDirectory(); cls.tmp = Path(cls.hold.name)
        cls.clips = cls.tmp / 'clips'; human = cls.clips / 'human'; human.mkdir(parents=True)
        write_clip(human / 'rest-pose.glb')
        write_walk(human / 'walk.glb')
        write_clip(human / 'idle-subtle.glb', {'spine_03': 2 * np.sin(np.linspace(0, 2 * np.pi, 31))}, 31)
        write_clip(human / 'bow.glb', {'spine_03': np.linspace(0, 40, 16)}, 16)
        lift = np.array([leg(0.1, 0.25 * k) for k in np.linspace(0, 1, 16)]).T
        write_clip(human / 'lift-left.glb', dict(zip(('thigh_l', 'calf_l', 'foot_l'), lift)), 16)
        cls.body = cls.tmp / 'body.glb'; BODY.two_legs(cls.body)
        cls.out = cls.tmp / 'out.glb'
        cls.rep = R.retarget(cls.body, human, 'human', cls.out, prefix='m2m_')

    @classmethod
    def tearDownClass(cls):
        cls.hold.cleanup()

    def joints(self, name, path=None):
        """{joint: places (T, 3)} of a clip on our body"""
        b = CC.Body(path or self.out)
        an = next(a for a in b.doc['animations'] if a['name'] == name)
        end = max(float(RC.accessor(b.doc, b.bin, s['input'])[-1, 0]) for s in an['samplers'])
        w = b.worlds(an, np.linspace(0, end, 25))
        return {n.get('name'): np.asarray(w[i])[:, :3, 3] for i, n in enumerate(b.doc['nodes']) if n.get('name') != 'body'}


class Retarget(Files):
    def test_packed_numbers_come_back(self):
        rng = np.random.default_rng(3)
        rows = np.cumsum(rng.integers(-3, 4, (600, 8)), 0).astype(np.uint8)
        rows[:, 5] = 7                                       # a byte that never changes
        rows[:, 6] = rng.integers(0, 256, 600)               # and one that does all the time
        self.assertTrue((R.unpack_bytes(pack(rows), 600, 8) == rows).all())
        with self.assertRaises(ValueError):
            R.unpack_bytes(b'\xa1' + bytes(40), 1, 8)

    def test_packed_turns_come_back(self):
        q = np.array([[.1, -.2, .3, .927], [.8, .2, -.4, .4], [0, 0, 0, 1]]); q /= np.linalg.norm(q, axis=1)[:, None]
        rows = np.zeros((len(q), 4), '<i2')
        for r, v in zip(rows, q):
            big = int(np.abs(v).argmax()); v = v * np.sign(v[big])
            r[:3] = np.round(v[[(big + k) % 4 for k in (1, 2, 3)]] * math.sqrt(2) * 32767)
            r[3] = (32767 & ~3) | big
        got = R.unfilter(rows.view(np.uint8).reshape(-1, 8), 'QUATERNION').reshape(-1).view('<i2').reshape(-1, 4) / 32767
        self.assertLess(np.abs(np.abs((got * q).sum(1)) - 1).max(), 1e-3)

    def test_names_lengths_and_credit(self):
        doc, _ = RC.read_glb(self.out)
        self.assertEqual({a['name'] for a in doc['animations']}, {'m2m_walk', 'm2m_idle_subtle', 'm2m_bow', 'm2m_lift_left'})
        info = doc['extras']['clips']['retargeted']['m2m_walk']
        self.assertEqual(info['source'], 'human/walk.glb'); self.assertIn('CC0', info['credit'])
        self.assertAlmostEqual(self.rep['walk']['length_s'], 1.0, 2)
        self.assertTrue(self.rep['walk']['loops']); self.assertFalse(self.rep['bow']['loops'])

    def test_a_walk_keeps_its_speed_for_its_size_and_its_feet_on_the_floor(self):
        # the clip's feet go back 0.4 m in half a second; our legs are about as long (0.87 m hip to ankle, theirs 0.9)
        self.assertAlmostEqual(self.rep['walk']['speed_mps'], 0.8, delta=0.12)
        self.assertEqual(self.rep['idle_subtle']['speed_mps'], 0)
        j = self.joints('m2m_walk')
        low = min(j['leg_3_l'][:, 1].min(), j['leg_3_r'][:, 1].min())
        self.assertAlmostEqual(low, 0.08, delta=0.02)
        for s in 'lr':
            down = j[f'leg_3_{s}'][:, 1] < low + 0.01
            self.assertGreater(down.mean(), 0.3, 'each foot stands for part of the cycle')
        swing = j['leg_3_l'][:, 0] - j['leg_3_r'][:, 0]
        self.assertGreater(swing.max(), 0.2); self.assertLess(swing.min(), -0.2)

    def test_front_is_front_and_left_is_left(self):
        head = self.joints('m2m_bow')['head']
        self.assertGreater(head[-1, 0] - head[0, 0], 0.1, 'a bow goes to +X, where our characters look')
        j = self.joints('m2m_lift_left')
        self.assertGreater(np.ptp(j['leg_3_l'][:, 1]), 0.15)
        self.assertLess(np.ptp(j['leg_3_r'], axis=0).max(), 0.01, 'the other foot stays where it stands')

    def test_toes_stay_on_the_floor_while_the_heel_comes_up(self):
        """in a written walk; a foot in one piece stood on the tip of its toes"""
        body, out = self.tmp / 'toes.glb', self.tmp / 'toes_walk.glb'
        person_glb(body, toes=True)
        r = sp.run([sys.executable, '-I', HERE.parent / 'tools' / 'rig_clips.py', body, '--out', out, '--clips', 'walk'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        b = CC.Body(out); walk = b.doc['animations'][0]
        end = float(RC.accessor(b.doc, b.bin, walk['samplers'][0]['input']).max())
        w = b.worlds(walk, np.linspace(0, end, 61))
        foot, toe = (np.asarray(w[b_i]) for b_i in (next(i for i, n in enumerate(b.doc['nodes']) if n.get('name') == x) for x in ('leg_3_l', 'toe_l')))
        pitch = lambda m: np.degrees(np.arctan2(m[:, 1, 0], m[:, 0, 0]))
        up = pitch(foot) < -15
        self.assertGreater(up.sum(), 5, 'the heel comes up')
        self.assertLess(np.abs(pitch(toe)[up]).max(), 2, 'the toes stay flat')

    def test_a_missing_clip_says_what_there_is(self):
        with self.assertRaisesRegex(ValueError, 'no clip dance .*walk'):
            R.retarget(self.body, self.clips / 'human', 'human', self.tmp / 'no.glb', ['dance'])


class Source(Files):
    def setUp(self):
        env = mock.patch.dict(os.environ, {'MESH2MOTION_CLIPS': str(self.clips)}); env.start(); self.addCleanup(env.stop)
        self.glb = self.tmp / 'sam.glb'; self.glb.write_bytes(self.body.read_bytes())
        self.info = {'clips': {'idle': 3, 'walk': 1, 'talk': 2, 'turn': 1, 'point': 2}, 'walk_speeds_mps': {'walk': 0.9}}
        self.said = []

    def add(self, actions=(), option=None, **char):
        cast = {'id': 'sam', 'at': [0, 0], **({'actions': list(actions)} if actions else {})}
        return CS.add(self.glb, dict({'id': 'sam'}, **char), {'scenes': [{'id': 's1', 'cast': [cast]}]}, self.info, option, self.said.append)

    def animations(self):
        return {a['name'] for a in RC.read_glb(self.glb)[0].get('animations', [])}

    def test_a_script_that_asks_for_nothing_changes_nothing(self):
        before = json.dumps(self.info)
        self.add()
        self.assertEqual(json.dumps(self.info), before); self.assertEqual(self.said, [])
        self.assertEqual(self.glb.read_bytes(), self.body.read_bytes())
        cast = {'id': 'sam', 'at': [0, 0], 'move_to': [3, 0]}
        keys = S3.clip_keys(cast, {'clips': self.info}, 4.0, 0.0, 4.0)
        self.assertEqual(CS.tracks({'clips': self.info}, ['idle', 'talk', 'walk'], keys), ({n: n for n in ('idle', 'talk', 'walk')}, ['idle', 'talk', 'walk']))

    def test_one_action_from_mesh2motion(self):
        act = {'do': 'lift left', 'from': 'mesh2motion', 'during': [0.25, 0.5]}
        self.add([act])
        self.assertEqual(self.animations(), {'m2m_lift_left'})
        self.assertEqual(self.info['actions'][CS.key_of(act)], {'clip': 'm2m_lift_left', 'loops': False, 'from': 'mesh2motion'})
        self.assertEqual(self.info['walk_speeds_mps'], {'walk': 0.9}, 'standing and walking stay ours')
        info = {'clips': self.info}
        keys = S3.clip_keys({'id': 'sam', 'at': [0, 0], 'move_to': [3, 0], 'move': [0.0, 0.75], 'actions': [act]}, info, 4.0, 0.0, 5.0)
        self.assertEqual(keys, [[0.0, 'walk'], [1.0, 'm2m_lift_left'], [2.0, 'walk'], [3.0, 'idle']], 'the walk goes on after the action')
        clips, loops = CS.tracks(info, ['idle', 'talk', 'walk'], keys)
        self.assertIn('m2m_lift_left', clips); self.assertNotIn('m2m_lift_left', loops)
        self.assertEqual(CS.used(clips, keys), ['mesh2motion'])
        self.add()                                           # asked for no longer: the next run takes it out
        self.assertEqual(self.animations(), set())

    def test_an_action_to_the_end_lasts_through_the_cut(self):
        act = {'do': 'point', 'during': [0.5, 1.0]}
        self.add([act])
        keys = S3.clip_keys({'id': 'sam', 'at': [0, 0], 'actions': [act]}, {'clips': self.info}, 4.0, 0.5, 5.0)
        self.assertEqual(keys, [[0.0, 'idle'], [2.5, 'point']])

    def test_the_choice_when_running(self):
        for option, char, want in ((None, {}, None), ('mesh2motion', {}, 'm2m_walk'), (None, {'animation': {'from': 'mesh2motion'}}, 'm2m_walk'),
                                   ('preset', {'animation': {'from': 'mesh2motion'}}, None)):
            self.setUp()
            self.add(option=option, **char)
            self.assertEqual(self.info.get('names', {}).get('walk'), want, (option, char))
        self.add([{'do': 'point', 'from': 'preset'}], option='mesh2motion')
        self.assertEqual([a['clip'] for a in self.info['actions'].values()], ['point'], "an action's own source wins")
        self.assertAlmostEqual(self.info['walk_speeds_mps']['walk'], 0.8, delta=0.12)
        self.assertEqual(self.info['names']['idle'], 'm2m_idle_subtle')

    def test_the_gap_between_walk_and_jog_is_filled(self):
        write_walk(self.clips / 'human' / 'jog.glb', frames=15)
        self.addCleanup((self.clips / 'human' / 'jog.glb').unlink)
        self.info['walk_speeds_mps']['walk_fast'] = 1.2
        self.add(option='mesh2motion')
        speeds, names = self.info['walk_speeds_mps'], self.info['names']
        self.assertEqual(set(speeds), {'walk', 'walk_fast', 'jog_slow', 'jog'})
        self.assertAlmostEqual(speeds['jog_slow'] / speeds['jog'], 0.75, delta=0.06)
        self.assertEqual(names['jog_slow'], 'm2m_jog_slow'); self.assertNotIn('walk_fast', names, 'our own clip, under its own name')
        self.assertEqual(speeds['walk_fast'], 1.2)

    def test_what_cannot_be_made_is_said_and_left_out(self):
        self.add([{'do': 'dance', 'from': 'mesh2motion'}, {'do': 'dance'}])
        self.assertNotIn('actions', self.info); self.assertEqual(sum('WARN' in s for s in self.said), 2)
        self.said.clear()
        with mock.patch.dict(os.environ, {'MESH2MOTION_CLIPS': str(self.tmp / 'nowhere')}):
            self.add(option='mesh2motion')
        self.assertIn('presets are used', self.said[0]); self.assertNotIn('names', self.info)

    def test_unimate_is_labelled_kept_and_may_fail(self):
        act = {'do': 'an animal shakes its head', 'from': 'unimate'}
        name = CS.unimate_name(act); runs = []

        def fake(cmd, **_):
            runs.append(cmd)
            doc, binc = RC.read_glb(cmd[cmd.index('make') + 1])
            tin = RC.add_accessor(doc, binc, np.arange(2) / 30, 'SCALAR')
            doc.setdefault('animations', []).append({'name': name, 'samplers': [{'input': tin, 'output': RC.add_accessor(doc, binc, about_x([0, 5]), 'VEC4')}],
                                                     'channels': [{'sampler': 0, 'target': {'node': 0, 'path': 'rotation'}}]})
            RC.write_glb(cmd[cmd.index('--out') + 1], doc, binc)
            return sp.CompletedProcess(cmd, 0, '', '')
        with mock.patch.object(CS.sp, 'run', fake):
            self.add([act]); self.add([act])
        self.assertEqual(len(runs), 1, 'the same words are not made twice')
        self.assertIn('not for commercial use', self.info['actions'][CS.key_of(act)]['licence'])
        self.assertIn('not for commercial use', self.said[0])
        del self.info['actions']
        with mock.patch.object(CS.sp, 'run', lambda cmd, **_: sp.CompletedProcess(cmd, 1, '', 'no weights')):
            self.add([{'do': 'something else', 'from': 'unimate'}])
        self.assertNotIn('actions', self.info); self.assertIn('no weights', self.said[-1])

    def test_words_for_unimate_are_put_as_it_learned_them(self):
        for said, want in (('A person walks briskly forward.', 'An object walks briskly forward.'), ('shakes its head', 'An object shakes its head.'),
                           ('an animal shakes its head', 'An object shakes its head.'), ('An object jogs forward', 'An object jogs forward.')):
            self.assertEqual(CS.caption(said), want)

    def test_people_get_the_human_model_when_it_is_there(self):
        import unimate_cpu as U
        person_glb(self.tmp / 'person.glb'); nodes = RC.read_glb(self.tmp / 'person.glb')[0]['nodes']; folder = self.tmp / 'uni'
        self.assertEqual(U.weights_for(nodes, folder), 'general')
        (folder / 'human').mkdir(parents=True, exist_ok=True); (folder / 'human' / 'manifest.json').write_text('{}')
        self.assertEqual(U.weights_for(nodes, folder), 'human')
        self.assertEqual(U.weights_for(nodes + [{'name': 'tail_1'}], folder), 'general')
        self.assertEqual(U.weights_for([{'name': 'fleg_1_l'}, {'name': 'hleg_1_l'}], folder), 'general')

    def test_a_clip_of_the_human_model_lands_on_our_character(self):
        import types
        import unimate_cpu as U
        par = [-1, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 7, 7, 8, 9, 10, 11, 12, 15, 16, 18, 19]
        at = {'hips': (0, 1, 0), 'spine_a': (0, 1.1, 0), 'spine_b': (0, 1.2, 0), 'chest': (0, 1.3, 0), 'neck': (0, 1.5, 0), 'head': (0, 1.6, 0)}
        for s, x in (('l', 1), ('r', -1)):                # it faces +Z, its left is +X
            at.update({f'thigh_{s}': (.1 * x, .95, 0), f'calf_{s}': (.1 * x, .5, .01), f'foot_{s}': (.1 * x, .08, 0), f'toe_{s}': (.1 * x, 0, .12),
                       f'collar_{s}': (.05 * x, 1.45, 0), f'upper_{s}': (.2 * x, 1.45, 0), f'fore_{s}': (.45 * x, 1.45, 0), f'hand_{s}': (.7 * x, 1.45, 0)})
        rest = np.array([at[n] for n in U.HUMAN], float)
        feat = np.zeros((U.FRAMES, 22, U.FEAT)); feat[..., 3] = feat[..., 7] = 1; feat[:, 0, 1] = rest[0, 1]
        a = np.radians(80) * np.sin(np.linspace(0, np.pi, U.FRAMES))            # the left forearm lifts and comes back
        k = U.HUMAN.index('hand_l')                       # a joint's turn is written in the joint below it
        feat[:, k, 3], feat[:, k, 4], feat[:, k, 6], feat[:, k, 7] = np.cos(a), np.sin(a), -np.sin(a), np.cos(a)
        um = types.SimpleNamespace(w=types.SimpleNamespace(m={'parents': par, 'rest': rest.tolist(), 'labels': ['x'] * 22}), text=lambda s: np.zeros(4),
                                   skeleton=lambda *x: {}, sample=lambda *x, **k: feat)
        out, who = self.tmp / 'human_clip.glb', self.tmp / 'person2.glb'; person_glb(who)
        U.make_human(um, who, out, {'uni_wave': 'An object waves.'})
        doc, _ = RC.read_glb(out)
        self.assertIn('uni_wave', [x['name'] for x in doc['animations']])
        self.assertEqual((doc['extras']['unimate']['uni_wave']['weights'], doc['extras']['unimate']['uni_wave']['loops']), ('human', False))
        self.assertIn('not for commercial use', doc['extras']['unimate']['uni_wave']['licence'])
        body = CC.Body(out); an = next(x for x in body.doc['animations'] if x['name'] == 'uni_wave')
        W = body.worlds(an, np.linspace(0, (U.FRAMES - 1) / 30, 5)); ix = {n.get('name'): i for i, n in enumerate(body.doc['nodes'])}
        y = {s: np.asarray(W[ix[f'hand_{s}']])[:, 1, 3] for s in 'lr'}
        self.assertGreater(np.ptp(y['l']), 0.05); self.assertLess(np.ptp(y['r']), 0.02)

    def test_downloaded_weights_cannot_run_anything(self):
        import pickle
        import zipfile
        import unimate_cpu as U

        class Bad:
            def __reduce__(self):
                return os.mkdir, (str(Source.tmp / 'ran'),)
        f = self.tmp / 'bad.npy'
        with open(f, 'wb') as h:
            np.lib.format.write_array_header_1_0(h, {'descr': '|O', 'fortran_order': False, 'shape': ()}); pickle.dump(Bad(), h)
        with self.assertRaises(pickle.UnpicklingError):
            U.read_npy(f)
        z = self.tmp / 'bad.pt'
        with zipfile.ZipFile(z, 'w') as h:
            h.writestr('a/data.pkl', pickle.dumps({'x': Bad()}))
        U.read_checkpoint(z)
        self.assertFalse((self.tmp / 'ran').exists())
        got = U.averaged({'r.spectral_encoder.b': np.zeros(3), 'a': np.zeros(2), 'k.0.r.spectral_encoder.b': np.zeros(3), 'c': np.zeros((1, 2))},
                         [np.ones(3), np.ones(2), np.ones((1, 2))])
        self.assertEqual([float(v.sum()) for v in got.values()], [3, 2, 3, 2])
        with self.assertRaises(ValueError):
            U.averaged({'a': np.zeros(2)}, [np.ones(3)])

    def test_the_desk_page_reads_and_saves_the_choices(self):
        import review_desk as D
        here = self.tmp / 'job'; (here / 'out' / 'models').mkdir(parents=True, exist_ok=True)
        (here / 'out' / 'models' / 'sam.glb').write_bytes(self.body.read_bytes())
        (here / 'job.json').write_text(json.dumps({'format': 'pipeline_job.v1', 'name': 't', 'out': (here / 'out').as_posix(), 'stages': [{'id': 'models', 'cmd': ['x'], 'outputs': []}]}))
        text = '{\n "id": "t",\n "characters": [{"id": "sam", "name": "Sam"}],\n "scenes": [{"id": "s01", "cast": [{"id": "sam", "at": [0, 0]}]}]\n}\n'
        script = here / 'script.json'; script.write_text(text)
        desk = D.Desk(here / 'job.json')
        got = desk.moves_data()
        self.assertEqual((got['people'][0]['from'], got['people'][0]['body_found']), ('preset', 'human'))
        self.assertIn('bow', got['ready_made']['human']); self.assertEqual(got['scenes'], [{'id': 's01', 'cast': [{'id': 'sam', 'actions': [], 'holds': ['', '']}], 'contacts': [], 'pieces': [],
                                                                                    'map': {'pieces': [], 'cast': [{'id': 'sam', 'at': [0.0, 0.0]}]}}])
        act = {'do': 'bow', 'from': 'mesh2motion', 'during': [0.1, 0.4]}
        desk.moves_save({'character': 'sam', 'from': 'mesh2motion', 'body': ''}); desk.moves_save({'scene': 's01', 'character': 'sam', 'actions': [act]})
        doc = json.loads(script.read_text())
        self.assertEqual(doc['characters'][0]['animation'], {'from': 'mesh2motion'}); self.assertEqual(doc['scenes'][0]['cast'][0]['actions'], [act])
        self.assertEqual({v['rerun'] for v in desk.load()['edits'].values()}, {'models'}, 'the next run starts at the models')
        before = script.read_text()
        for bad in ([dict(act, do='dance')], [act, dict(act, during=[0.3, 0.6])], [{'do': ' '}], [dict(act, **{'from': 'mixamo'})]):
            with self.assertRaises(ValueError):
                desk.moves_save({'scene': 's01', 'character': 'sam', 'actions': bad})
        with self.assertRaises(KeyError):
            desk.moves_save({'scene': 's09', 'character': 'sam', 'actions': [act]})
        self.assertEqual(script.read_text(), before, 'a refused change is not written')
        desk.moves_save({'character': 'sam', 'from': 'preset'}); desk.moves_save({'scene': 's01', 'character': 'sam', 'actions': []})
        self.assertEqual(json.loads(script.read_text()), json.loads(text))

    def test_mistakes_in_the_script_are_named(self):
        cast = lambda *a, who='sam': {'id': who, 'at': [0, 0], 'actions': list(a)}
        d = {'characters': [{'id': 'sam', 'animation': {'from': 'mesh2motion', 'body': 'human'}}, {'id': 'tom', 'animation': {'from': 'mixamo', 'body': 'fish'}}],
             'scenes': [{'id': 's1', 'cast': [cast({'do': 'bow', 'during': [0.1, 0.5]}, {'do': 'walk', 'during': [0.4, 0.9]}),
                                              cast({'do': 'bow', 'from': 'web'}, {'do': 'bow', 'during': [0.9, 0.2]}, who='tom'),
                                              cast({'do': 'dance', 'from': 'mesh2motion'}), cast({'do': 'bow'}, who='ball'), cast({'from': 'preset'})]}]}
        said = '\n'.join(CS.problems(d))
        for part in ('tom: animation.from', 'tom: animation.body', '"bow" and "walk" overlap', 'action "bow": from must', 'action "bow": during must',
                     'no human clip "dance"', 'ball is not a character', 'actions must be a list'):
            self.assertIn(part, said)
        self.assertEqual(CS.problems({'characters': [{'id': 'sam'}], 'scenes': [{'id': 's1', 'cast': [{'id': 'sam', 'at': [0, 0]}]}]}), [])

    def test_bodies_and_credits(self):
        kind = lambda *n: CS.body_of([{'name': x} for x in n])
        self.assertEqual([kind('leg_1_l'), kind('leg_1_l', 'tail_1'), kind('leg_1_l', 'wing_1_l', 'tail_1'), kind('fleg_1_l'), kind('fleg_1_l', 'wing_1_l'), kind('fin_1')],
                         ['human', 'kaiju', 'bird', 'fox', 'dragon', None])
        uses = CAP.detect_uses({'scenes': [{'animation': ['unimate']}, {'animation': ['mesh2motion']}, {}]}, False)
        self.assertEqual(uses, ['mesh2motion', 'unimate'])
        lines, must = CAP.credits(uses)
        self.assertEqual(len(lines), 2); self.assertEqual(len(must), 1); self.assertIn('UniMate', must[0])


if __name__ == '__main__':
    unittest.main(verbosity=2)
