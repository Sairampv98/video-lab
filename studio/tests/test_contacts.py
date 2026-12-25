"""What touches what in a scene: the jump out of the water, the bounce on something soft, and the surfaces that give way."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import contacts as CT            # noqa: E402
import hold as HO                # noqa: E402
import rig_clips as RC           # noqa: E402
import test_hold as TH           # noqa: E402
import test_retarget_clips as RT      # noqa: E402

FPS = 24


def script(**k):
    x = {'do': 'leap', 'who': 'sam', 'on': 'pond', 'during': [0.2, 0.6], 'to': [1.0, 0], 'up_m': 1.0, **k}
    return {'characters': [{'id': 'sam'}],
            'environments': [{'id': 'here', 'set_pieces': [{'id': 'pond', 'at': [0, 0], 'water': {'size_m': [6, 4]}}, {'id': 'bed', 'at': [0, 0], 'soft': True, 'sculta': ''}]}],
            'scenes': [{'id': 's1', 'environment': 'here', 'cast': [{'id': 'sam', 'at': [-1.0 if x['do'] == 'leap' else 0, 0]}], 'contacts': [x]}]}


class Contacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keep = tempfile.TemporaryDirectory(); cls.tmp = Path(cls.keep.name)
        (cls.tmp / 'models').mkdir()
        RT.person_glb(cls.tmp / 'models' / 'sam.glb')
        TH.block(cls.tmp / 'bed.glb', (4.0, 0.8, 4.0))         # its corners only: here with faces too
        d, b = RC.read_glb(cls.tmp / 'bed.glb'); b = bytearray(b)
        F = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
        d['meshes'][0]['primitives'][0]['indices'] = CT.index_accessor(d, b, F)
        RC.write_glb(cls.tmp / 'bed.glb', d, b)
        cls.models = {'sam': {'glb': 'models/sam.glb', 'height_m': 1.8}}

    @classmethod
    def tearDownClass(cls):
        cls.keep.cleanup()

    def plan(self, d):
        pieces = {'pond': {'id': 'pond', 'pos': [0, 0, 0], 'glb': 'pond.glb'}, 'bed': {'id': 'bed', 'pos': [0, 0, 0], 'glb': 'bed.glb'}}
        self.said = []
        return CT.plan(d, d['scenes'][0], self.models, pieces, self.tmp, 0.0, 6.0, 6.5, FPS, say=self.said.append)

    def moved(self, name):
        """the heights of a baked surface: (frames, points), as a player adds them up"""
        d, b = RC.read_glb(self.tmp / name)
        ch = d['animations'][0]['channels'][0]
        pr = d['meshes'][d['nodes'][ch['target']['node']]['mesh']]['primitives'][0]
        W = RC.accessor(d, b, d['animations'][0]['samplers'][ch['sampler']]['output']).reshape(-1, len(pr['targets']))
        T = np.stack([RC.accessor(d, b, t['POSITION'])[:, 1] for t in pr['targets']])
        return W, W @ T, RC.accessor(d, b, pr['attributes']['POSITION'])

    def test_a_scene_without_contacts_is_left_alone(self):
        d = script(); d['scenes'][0].pop('contacts')
        self.assertEqual(CT.problems(d), []); self.assertIsNone(self.plan(d))

    def test_a_place_or_time_the_schema_checker_took_away_does_not_stop_the_check(self):
        for bad in (None, [], [0.1], [0.1, None], [None, None]):
            d = script(); d['scenes'][0]['cast'][0]['at'] = bad; CT.problems(d)
            d = script(); CT.pieces_of(d, d['scenes'][0])['pond']['at'] = bad; CT.problems(d)
            d = script(); d['scenes'][0]['contacts'][0].update(do='bounce', on='bed'); d['scenes'][0]['contacts'][0].pop('to', None)
            d['scenes'][0]['cast'][0]['actions'] = [{'do': 'wave', 'during': bad}]; CT.problems(d)
            d['scenes'][0]['cast'][0]['actions'] = [{'do': 'wave', 'during': [0.0, 0.1]}]; d['scenes'][0]['contacts'][0]['during'] = bad
            self.assertTrue(any('`during` must be' in p for p in CT.problems(d)))

    def test_a_leap_follows_gravity_and_the_water_answers_in_time(self):
        d = script(); self.assertEqual(CT.problems(d), [])
        got = self.plan(d); f = got['facts'][0]
        self.assertAlmostEqual(f['in_s'] - f['out_s'], 2 * np.sqrt(2 * 1.0 / 9.81), delta=0.12, msg='as long as a fall from that height takes, twice')
        W, H, P = self.moved(got['pieces']['pond'])
        before = int((f['out_s'] - 0.6) * FPS)
        self.assertLess(np.abs(H[:before]).max(), 0.02, 'still water before it comes')
        near = np.linalg.norm(P[:, [0, 2]] - [1.0, 0], axis=1) < 0.4
        after = slice(int(f['in_s'] * FPS), int((f['in_s'] + 0.6) * FPS))
        self.assertGreater(np.abs(H[after][:, near]).max(), 0.03, 'and it is stirred where it falls in')
        self.assertEqual(len(got['more']), 1, 'the splash')

    def test_a_splash_is_there_only_while_it_lasts(self):
        got = self.plan(script()); f = got['facts'][0]
        d, b = RC.read_glb(self.tmp / got['more'][0]['glb'])
        an = d['animations'][0]; seen = []
        for ch in an['channels']:
            pr = d['meshes'][d['nodes'][ch['target']['node']]['mesh']]['primitives']
            t = RC.accessor(d, b, an['samplers'][ch['sampler']]['input'])[:, 0]
            W = RC.accessor(d, b, an['samplers'][ch['sampler']]['output']).reshape(len(t), -1)
            self.assertTrue(((W == 0) | (W == 1)).all()); self.assertLessEqual(W.sum(1).max(), 1, 'one pose at a time')
            for p in pr:
                rest, F = RC.accessor(d, b, p['attributes']['POSITION']), RC.accessor(d, b, p['indices']).reshape(-1, 3)
                self.assertLess(np.abs(rest[F] - rest[F[:, :1]]).max(), 1e-5, 'nothing to be seen before and after')
            on = np.nonzero(W.sum(1))[0]; seen.append((t[on[0]], t[on[-1]]))
        self.assertAlmostEqual(min(a for a, _ in seen), f['out_s'], delta=0.1)
        self.assertLess(max(z for _, z in seen), f['in_s'] + 3.2)

    def test_drops_fall_as_things_fall(self):
        s = CT.Splash(np.random.default_rng(1), [0, 0], 0.0, 4.0, [1, 0], 0.15, 0.01, 200, 0.1)
        n, down, t = len(s.dr), 0, 0.0
        top = 0
        while not s.over(t) and t < 5:
            down += len(s.step(t, lambda P: np.zeros(len(P)))); t += 1 / FPS
            top = max(top, s.frames[-1][1][:, 2].max())
        self.assertEqual(down, n, 'each comes down once'); self.assertLess(t, 2)
        self.assertGreater(top, 0.1); self.assertLess(top, 4.0 ** 2 / (2 * 9.81), 'no higher than what throws it')
        p, v = CT.flown(np.array([[0, 0, 0.0]]), np.array([[1, 0, 3.0]]), 0.001, np.array([[0.5]]))
        self.assertAlmostEqual(float(p[0, 2]), 3 * 0.5 - 0.5 * 9.81 * 0.25, places=2); self.assertAlmostEqual(float(v[0, 2]), 3 - 9.81 * 0.5, places=2)

    def test_the_bed_gives_way_under_the_feet_and_comes_back(self):
        d = script(do='bounce', on='bed', during=[0.1, 0.6], times=2, up_m=0.5, dent_m=0.25); d['scenes'][0]['contacts'][0].pop('to')
        self.assertEqual(CT.problems(d), [])
        got = self.plan(d); f = got['facts'][0]
        self.assertGreater(f['sinks_m'], 0.2); self.assertLess(f['cuts_in_m'], 0.02, 'nobody stands inside the bed')
        self.assertEqual(len(f['lands_s']), 2)
        _, H, _ = self.moved(got['pieces']['bed'])
        air = int((f['lands_s'][1] - 0.3) * FPS)
        self.assertGreater(H[air].min(), 0.5 * H.min(), 'it comes back while nobody is on it')

    def test_who_sits_has_both_hands_on_something(self):
        d = script(do='bounce', on='bed', during=[0.1, 0.6], times=1, up_m=0.4, then='sit'); d['scenes'][0]['contacts'][0].pop('to')
        got = self.plan(d); f = got['facts'][0]
        self.assertFalse([s for s in self.said if 'WARN' in s], self.said)
        self.assertIn(f.get('hands'), ('bed', 'thigh')); self.assertLess(f['hands_off_m'], 0.02)
        import clip_check
        b = clip_check.Body(self.tmp / got['who']['sam']['glb'])
        W = b.worlds(b.doc['animations'][-1], np.array([0.0, 6.0]))
        hips = W[b.rig.idx('leg_1_l')][:, 1, 3]
        self.assertLess(hips[1], hips[0] - 0.25 * b.rig.height, 'it does sit')

    def test_a_dent_slopes_to_what_makes_it(self):
        s = CT.Sheet([-2, -2], [2, 2], 40, 1, 0, 1, lambda x, y: np.ones(np.broadcast(x, y).shape))
        low = np.full(tuple(s.n), np.inf); c = s.n // 2
        low[c[0] - 1:c[0] + 2, c[1] - 1:c[1] + 2] = -0.4
        h = CT.stretched(s, low, 1.0)
        line = h[c[0]:, c[1]]
        self.assertAlmostEqual(float(line[0]), -0.4, delta=0.02)
        self.assertTrue((np.diff(line) >= -1e-9).all(), 'it only rises on the way out')
        self.assertLess(line[int(0.4 / s.dx)], -0.05, 'and is still down 0.4 m away'); self.assertEqual(float(line[-1]), 0)

    def test_shapes_are_stored_short_and_read_back_right(self):
        rng = np.random.default_rng(1)
        V = rng.uniform(-0.9, 0.9, (500, 3))
        for bits, size, most in ((16, 8, 2e-5), (8, 4, 5e-3)):
            d, b = {}, bytearray()
            i = CT.short(d, b, V, bits)
            self.assertEqual(len(b), 500 * size)
            self.assertLess(np.abs(RC.accessor(d, b, i) - V).max(), most)
            self.assertNotIn('extensionsRequired', d, 'Godot 4.8 refuses such a file')
        d, b = {}, bytearray()
        self.assertLess(np.abs(RC.accessor(d, b, CT.short(d, b, 3 * V)) - 3 * V).max(), 1e-6, 'too large for it, so as before')
        self.assertNotIn('extensionsUsed', d)

    def test_what_stands_round_the_bed_leans_in(self):
        W, B = CT.shapes(np.zeros((3, 4)))[:2]; self.assertEqual(np.abs(W @ B).max(), 0)
        tall = self.tmp / 'tall.glb'; d, b = RC.read_glb(self.tmp / 'bed.glb')
        d['nodes'].append({'name': 'tower', 'mesh': 0, 'translation': [1.9, 1.0, 1.9], 'scale': [0.05, 1.5, 0.05]}); d['scenes'][0]['nodes'].append(1)
        RC.write_glb(tall, d, b)
        s = CT.Soft(tall, [0, 0]); sheet = CT.Sheet(s.lo[:2], s.hi[:2], 40, 1, 0, 1, s.free)
        H = np.zeros((20, int(np.prod(sheet.n)))); H[5:] = -0.3
        s.write(self.tmp / 'leans.glb', sheet, H, np.arange(20) / FPS)
        d, b = RC.read_glb(self.tmp / 'leans.glb'); world = RC.Rig(d).world[1]
        pr = d['meshes'][d['nodes'][1]['mesh']]['primitives'][0]
        P = RC.accessor(d, b, pr['attributes']['POSITION']) @ world[:3, :3].T + world[:3, 3]
        shift = RC.accessor(d, b, pr['targets'][-1]['POSITION']) @ world[:3, :3].T
        top = P[:, 1] > P[:, 1].max() - 0.01
        self.assertLess(shift[top][:, 0].max(), -0.02); self.assertLess(shift[top][:, 2].max(), -0.02)

    def test_seams_on_a_plain_bed(self):
        glb = self.tmp / 'seams.glb'; glb.write_bytes((self.tmp / 'bed.glb').read_bytes())
        d, b = RC.read_glb(glb); pr = d['meshes'][0]['primitives'][0]; b = bytearray(b)
        P = RC.accessor(d, b, pr['attributes']['POSITION'])
        pr['attributes'] = {'POSITION': pr['attributes']['POSITION'], 'NORMAL': RC.add_accessor(d, b, np.tile([0, 1.0, 0], (len(P), 1)), 'VEC3')}
        RC.write_glb(glb, d, b)
        self.assertTrue(CT.quilt(glb))
        d, b = RC.read_glb(glb); at = d['meshes'][0]['primitives'][0]['attributes']
        Q, C = RC.accessor(d, b, at['POSITION']), RC.accessor(d, b, at['COLOR_0'])
        self.assertAlmostEqual(float(Q[:, 1].max()), float(P[:, 1].max()), delta=0.01, msg='the tubes stay as high as the bed')
        self.assertLess(C[:, 0].min(), 0.7, 'darker along a seam'); self.assertGreater(len(Q), 200)
        self.assertFalse(CT.quilt(glb), 'once is enough')

    def test_the_light_does_not_turn_over(self):
        # Godot adds one shape after the other to base * (1 - sum of weights) and keeps only the direction of a normal
        for name in [self.plan(script())['pieces']['pond']]:
            W, _, _ = self.moved(name)
            self.assertGreaterEqual(W.min(), 0); self.assertLess(W.sum(1).max(), 1 + 1e-5)

    def test_a_bed_of_two_large_triangles_is_a_bed_all_over(self):
        s = CT.Soft(self.tmp / 'bed.glb', [0, 0])
        self.assertGreater(s.there.mean(), 0.97)

    def test_two_nodes_with_one_mesh(self):
        d, b = RC.read_glb(self.tmp / 'bed.glb')
        d['nodes'].append({'name': 'again', 'mesh': 0, 'translation': [0, 0, 4.0]}); d['scenes'][0]['nodes'].append(1)
        two = self.tmp / 'two.glb'; RC.write_glb(two, d, b)
        s = CT.Soft(two, [0, 0])
        self.assertEqual(len({n['mesh'] for n in s.doc['nodes']}), 2)

    def test_mistakes_are_named(self):
        good, wrong = script(), {}
        def bad(**k):
            d = copy.deepcopy(good); d['scenes'][0]['contacts'][0].update(k); return d
        wrong['`do` must be'] = bad(do='sink'); wrong['`who` must be'] = bad(who='mia'); wrong['with "water"'] = bad(on='bed')
        wrong['`during` must'] = bad(during=[0.6, 0.2]); wrong['`to` is not in the water'] = bad(to=[5, 0]); wrong['`up_m` must'] = bad(up_m=0)
        busy = copy.deepcopy(good); busy['scenes'][0]['cast'][0]['move_to'] = [1, 1]; wrong['is all it does'] = busy
        for words, d in wrong.items():
            self.assertTrue(any(words in p for p in CT.problems(d)), f'{words}: {CT.problems(d)}')


def castle(path, bed=(3.0, 0.6, 3.0), wall=0.45, tower=0.9):
    """a bed with a wall round it and a tower at each corner, as boxes with faces; glTF axes, the bed's middle at 0"""
    a, h, b = bed
    boxes = [((0, 0, 0), bed)] + [((x, h, z), (w, wall, l)) for x, z, w, l in
                                   ((0, -b / 2 + .05, a, .1), (0, b / 2 - .05, a, .1), (-a / 2 + .05, 0, .1, b), (a / 2 - .05, 0, .1, b))] \
        + [((x, h, z), (.35, tower, .35)) for x in (-a / 2 + .1, a / 2 - .1) for z in (-b / 2 + .1, b / 2 - .1)]
    P, F = [], []
    for (cx, cy, cz), (w, t, l) in boxes:
        F.append(np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]]) + 8 * len(P))
        P.append([[cx + x * w / 2, cy + y * t, cz + z * l / 2] for x in (-1, 1) for y in (0, 1) for z in (-1, 1)])
    d, b_ = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': 'castle', 'mesh': 0}]}, bytearray()
    d['meshes'] = [{'primitives': [{'attributes': {'POSITION': RC.add_accessor(d, b_, np.array(P, np.float32).reshape(-1, 3), 'VEC3')},
                                    'indices': CT.index_accessor(d, b_, np.concatenate(F))}]}]
    RC.write_glb(path, d, b_)
    return [((x - w / 2, -z - l / 2, y), (x + w / 2, -z + l / 2, y + t)) for (x, y, z), (w, t, l) in boxes[1:]]     # the script's axes


class BeforeAndAfter(unittest.TestCase):
    """the walk to a bouncy castle, the jump onto it from the ground, and actions before and after the bounce"""

    @classmethod
    def setUpClass(cls):
        import subprocess as sp
        cls.keep = tempfile.TemporaryDirectory(); cls.tmp = Path(cls.keep.name)
        (cls.tmp / 'models').mkdir()
        RT.person_glb(cls.tmp / 'plain.glb')
        r = sp.run([sys.executable, '-I', str(Path(CT.__file__).with_name('rig_clips.py')), str(cls.tmp / 'plain.glb'), '--out', str(cls.tmp / 'models' / 'sam.glb')],
                   capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        d, _ = RC.read_glb(cls.tmp / 'models' / 'sam.glb')
        cls.clips = d['extras']['clips']
        cls.models = {'sam': {'glb': 'models/sam.glb', 'height_m': 1.8, 'clips': {
            'walk_speeds_mps': cls.clips['walk_speeds_mps'], 'names': {},
            'actions': {'|point|': {'clip': 'point', 'loops': False, 'from': 'preset'}, '|talk|': {'clip': 'talk', 'loops': True, 'from': 'preset'}}}}}
        cls.walls = castle(cls.tmp / 'castle.glb')

    @classmethod
    def tearDownClass(cls):
        cls.keep.cleanup()

    def script(self, cast=None, **k):
        x = {'do': 'bounce', 'who': 'sam', 'on': 'castle', 'at': [0.3, 0.0], 'during': [0.4, 0.7], 'times': 2, 'up_m': 0.35, **k}
        return {'characters': [{'id': 'sam'}], 'environments': [{'id': 'yard', 'set_pieces': [{'id': 'castle', 'at': [0, 0], 'soft': True}]}],
                'scenes': [{'id': 's1', 'environment': 'yard', 'cast': [{'id': 'sam', 'at': [-4.0, -1.0], 'face_deg': 0, **(cast or {})}], 'contacts': [x]}]}

    def plan(self, d, total=9.0, around=(), models=None):
        self.said = []
        got = CT.plan(d, d['scenes'][0], models or self.models, {'castle': {'id': 'castle', 'pos': [0, 0, 0], 'glb': 'castle.glb'}}, self.tmp, 0.0, total - 0.5, total, FPS,
                      say=self.said.append, around=around)
        m = got['who']['sam']
        b = CT.CC.Body(self.tmp / m['glb']); an = b.doc['animations'][0]
        ts = RC.accessor(b.doc, b.bin, an['samplers'][0]['input'])[:, 0]
        self.rest = b.P
        V = CT.stage(b.skin(b.worlds(an, ts), np.arange(len(b.P))), m['pos'][:2], m['deg'], m['pos'][2])
        return got, ts, V

    def test_what_it_holds_stays_in_its_hands_through_the_bounce(self):
        import handling as HD
        d = self.script(cast={'holds': ['cup']})
        d['props'] = [{'id': 'cup', 'grip': {}}]
        self.assertEqual(CT.problems(d), [])
        self.assertTrue(any('one prop at most' in p for p in CT.problems(self.script(cast={'holds': ['cup', 'lamp']}))))
        TH.block(self.tmp / 'cup.glb', (0.08, 0.1, 0.08))
        glb = self.tmp / 'models' / 'holder.glb'
        glb.write_bytes((self.tmp / 'models' / 'sam.glb').read_bytes())
        info, said = {'height_m': 1.8, 'names': {'idle': 'idle', 'walk': 'walk'}}, []
        HD.add(d['characters'][0], d, info, glb, lambda pid: self.tmp / 'cup.glb', said.append)
        self.assertIn('cup', info.get('held', {}), said)
        keep = self.models
        self.models = {'sam': {**keep['sam'], 'glb': 'models/holder.glb', 'held': info['held']}}
        try:
            got, ts, _ = self.plan(d)
        finally:
            self.models = keep
        f = got['facts'][0]
        self.assertEqual(f['holds'], 'cup'); self.assertTrue(f['holds_with'])

        def gap(body, an, t):
            """how far the hold point is from each hand that holds it, in metres"""
            W = body.worlds(an, t)
            k = body.rig.idx('hold_cup')
            return np.stack([np.linalg.norm(W[k][:, :3, 3] - W[body.rig.idx(f'hand_{s}')][:, :3, 3], axis=1) for s in f['holds_with']], 1)
        model = CT.CC.Body(glb)
        want = gap(model, next(a for a in model.doc['animations'] if a['name'] == info['held']['cup']['clips']['idle']), np.zeros(1))[0]
        b = CT.CC.Body(self.tmp / got['who']['sam']['glb'])
        g = gap(b, b.doc['animations'][0], ts)
        air = (ts > f['lands_s'][0] - 0.6) & (ts < f['lands_s'][-1])
        self.assertTrue(air.any())
        self.assertLess(np.abs(g - want).max(), 0.02, f'the cup stays in its hands all the scene, also in the air: {np.abs(g - want).max():.3f} m')

    def test_it_picks_up_before_the_walk_holds_it_only_in_its_hands_and_throws_it_from_its_hand_once_it_sits(self):
        import handling as HD
        import script3d as S3
        d = self.script(cast={'actions': [{'do': 'pick_up', 'prop': 'cup', 'during': [0.02, 0.1]},
                                          {'do': 'throw', 'prop': 'cup', 'to': [2.5, 2.5], 'with': 'point', 'from': None,       # the test body has no throw clip
                                           'during': [0.86, 0.95]}]}, then='sit')
        d['props'] = [{'id': 'cup', 'grip': {}}]
        d['scenes'][0]['cast'].append({'id': 'cup', 'at': [-3.4, -1.0]})
        self.assertEqual(CT.problems(d), [])
        TH.block(self.tmp / 'cup.glb', (0.08, 0.1, 0.08))
        glb = self.tmp / 'models' / 'thrower.glb'
        glb.write_bytes((self.tmp / 'models' / 'sam.glb').read_bytes())
        info, said = {'height_m': 1.8, 'names': {'idle': 'idle', 'walk': 'walk'}, 'clips': self.models['sam']['clips']}, []
        HD.add(d['characters'][0], d, info, glb, lambda pid: self.tmp / 'cup.glb', said.append)
        moves = {m['do'] for m in info['held']['cup']['moves']}
        self.assertTrue({'pick_up', 'throw'} <= moves, (moves, said))
        models = {'sam': {**self.models['sam'], 'glb': 'models/thrower.glb', 'held': info['held']}, 'cup': {'height_m': 0.1, 'glb': 'cup.glb'}}
        total, sc = 12.0, d['scenes'][0]
        hands = HD.plan(d, sc, models, 0.0, total - 0.5, total, say=said.append)
        mine = hands['people']['sam']
        picked = next(b for a, b, k in mine['moves'] if k['do'] == 'pick_up')
        self.said = []
        got = CT.plan(d, sc, models, {'castle': {'id': 'castle', 'pos': [0, 0, 0], 'glb': 'castle.glb'}}, self.tmp, 0.0, total - 0.5, total, FPS,
                      say=self.said.append, hands=hands)
        f, m = got['facts'][0], got['who']['sam']
        self.assertIn('walk_s', f, (f, self.said, hands['cast']))
        self.assertGreaterEqual(f['walk_s'][0], picked - 1e-6, 'it walks to the castle only once it has the cup')
        self.assertEqual([a['do'] for a in f['actions']], ['pick_up', 'throw'], self.said)
        self.assertFalse([w for w in self.said if 'WARN' in w and 'cup' in w], self.said)
        b = CT.CC.Body(self.tmp / m['glb']); an = b.doc['animations'][0]
        ts = RC.accessor(b.doc, b.bin, an['samplers'][0]['input'])[:, 0]
        W = b.worlds(an, ts)
        hold = W[b.rig.idx('hold_cup')][:, :3, 3]
        hand = np.min([np.linalg.norm(hold - W[b.rig.idx(f'hand_{s}')][:, :3, 3], axis=1) for s in 'lr'], 0)
        span = next(sp_ for sp_ in mine['spans'] if sp_[2] == 'cup' and sp_[0] > 0)
        air = (ts > f['lands_s'][0] - 0.6) & (ts < f['lands_s'][-1])
        self.assertLess(hand[air].max(), 0.15, 'the cup is in a hand in the air')
        cupped = (ts > span[0] + 0.2) & (ts < span[1] - 0.2)
        self.assertLess(hand[cupped].max(), 0.15, 'and all the time it holds it')
        # its arms take the holding pose only while the cup is in its hands
        src = CT.Actor(glb)
        held = CT.pose(src, info['held']['cup']['clips']['idle'], np.zeros(1))
        mine_pose = CT.pose(CT.Actor(self.tmp / m['glb']), CT.CLIP, ts, 0.0, False)
        j = src.rig.idx('arm_2_' + f['holds_with'][0])
        off = CT.apart(mine_pose[j], np.repeat(held[j], len(ts), 0))
        first = next(a_ for a_, b_, k_ in mine['moves'] if k_['do'] == 'pick_up')
        self.assertGreater(off[ts < first - 0.15].min(), 8.0, 'it does not hold its arm as if the cup were in it before it picks it up')
        self.assertLess(np.median(off[cupped]), 3.0, 'and does while it holds it')
        # the throw leaves from where the baked hand is, not where a standing body would have it
        self.assertEqual(len(m['releases']), 1)
        r = m['releases'][0]
        k = int(round(r['t'] * FPS))
        there = CT.stage(hold[k][None], m['pos'][:2], m['deg'], m['pos'][2])[0]
        np.testing.assert_allclose(r['at'], there, atol=0.03)
        self.assertGreater(r['at'][2], 0.3, 'from the hands of somebody sitting on the bed, which sinks under it')
        before = [list(fl) for fl in hands['props']['cup']['flights']]
        _, tracks, _ = HD.objects(hands, models, lambda x, y: 0.0, FPS, total)
        old = next(p_ for p_ in next(t for t in tracks if t['object'] == 'cup' and t['prop'] == 'pos')['keys'] if abs(p_[0] - before[0][0]) < 1e-3)
        self.assertGreater(np.linalg.norm(np.subtract(old[1], r['at'])), 0.1, 'a standing body would have let go of it somewhere else')
        S3.released(hands, got)
        self.assertEqual(hands['props']['cup']['flights'][0][5], r['at'])
        objs, tracks, _ = HD.objects(hands, models, lambda x, y: 0.0, FPS, total)
        pos = next(t for t in tracks if t['object'] == 'cup' and t['prop'] == 'pos')['keys']
        first = next(p_ for p_ in pos if abs(p_[0] - before[0][0]) < 1e-3)
        np.testing.assert_allclose(first[1], r['at'], atol=1e-3, err_msg='its flight starts at the hand')

    def test_actions_go_before_or_after_the_contact(self):
        good = self.script(cast={'actions': [{'do': 'point', 'during': [0.0, 0.3]}, {'do': 'talk', 'during': [0.75, 1.0]}]})
        self.assertEqual(CT.problems(good), [])
        props = self.script(cast={'actions': [{'do': 'pick_up', 'prop': 'box', 'during': [0.0, 0.1]},
                                              {'do': 'throw', 'prop': 'box', 'during': [0.8, 0.9]}]}, then='sit')
        self.assertEqual(CT.problems(props), [], 'a pick-up before the walk and a throw once it sits')
        given = self.script(); given['characters'].append({'id': 'mia'})
        given['scenes'][0]['cast'].append({'id': 'mia', 'at': [-3, 1], 'actions': [{'do': 'give', 'prop': 'box', 'to': 'sam', 'during': [0.5, 0.6]}]})
        self.assertTrue(any('it takes things only before' in p for p in CT.problems(given)), CT.problems(given))
        wrong = {}
        wrong['is during the contact'] = self.script(cast={'actions': [{'do': 'point', 'during': [0.5, 0.8]}]})
        wrong['comes before the walk'] = self.script(cast={'actions': [{'do': 'pick_up', 'prop': 'box', 'during': [0.5, 0.6]}]})
        wrong['only pick_up, put_down, give and throw'] = self.script(cast={'actions': [{'do': 'swing', 'prop': 'box', 'during': [0.0, 0.2]}]})
        wrong['falls during the contact'] = self.script(cast={'actions': [{'do': 'throw', 'prop': 'box', 'during': [0.8, 0.9]}]})
        wrong['`at` is for a bounce'] = self.script(at=[1, 'x'])
        for words, d in wrong.items():
            self.assertTrue(any(words in p for p in CT.problems(d)), f'{words}: {CT.problems(d)}')
        leap = script(); leap['scenes'][0]['cast'][0]['actions'] = [{'do': 'point', 'during': [0.8, 1.0]}]
        self.assertTrue(any('under water before and after' in p for p in CT.problems(leap)))
        leap = script(at=[0, 0])
        self.assertTrue(any('a leap starts where it stands' in p for p in CT.problems(leap)))

    def test_it_walks_round_and_jumps_over_the_wall_without_touching_it(self):
        got, ts, V = self.plan(self.script())
        f = got['facts'][0]
        self.assertGreater(f['walk_m'], 1.0); self.assertAlmostEqual(f['jump_from_m'], 0.6, delta=0.01, msg='from the ground, as deep as the bed is high')
        self.assertGreater(f['jump_over_m'], 0.45, 'higher than the walls stand over the bed')
        self.assertEqual(f['into_walls_m'], 0.0); self.assertFalse([s for s in self.said if 'into the walls' in s], self.said)
        low = V[..., 2].min(1)
        before = ts < f['walk_s'][0]
        self.assertLess(np.abs(low[before]).max(), 0.02, 'it stands on the ground first')
        np.testing.assert_allclose(V[0].mean(0)[:2], [-4.0, -1.0], atol=0.3, err_msg='where the cast puts it')
        np.testing.assert_allclose(V[-1].mean(0)[:2], [0.3, 0.0], atol=0.3, err_msg='and it ends where the contact puts it')
        self.assertGreater(low[-1], 0.6 - 0.3, 'on the bed, not under it')
        for lo, hi in self.walls:
            inside = ((V > np.array(lo) + 0.01) & (V < np.array(hi) - 0.01)).all(-1)
            self.assertFalse(inside.any(), f'no part of it goes through the wall or tower at {lo}: frames {np.nonzero(inside.any(1))[0][:5]}')
        w0, w1 = (np.searchsorted(ts, t) for t in f['walk_s'])
        moved = np.linalg.norm(V[w1].mean(0)[:2] - V[w0].mean(0)[:2])
        self.assertAlmostEqual(moved / (ts[w1] - ts[w0]), min(self.clips['walk_speeds_mps'].values(), key=lambda v: abs(np.log(v / 1.2))), delta=0.15,
                               msg='as fast as its walk clip goes: the feet do not slide')
        keys = got['who']['sam']['keys']
        self.assertGreater(len(keys), 10); self.assertLess(np.linalg.norm(np.array(keys[0][1][:2]) - [-4.0, -1.0]), 0.05, 'the camera follows it from the start')

    def test_it_steps_round_on_the_ground_and_turns_back_in_the_air(self):
        got, ts, V = self.plan(self.script(cast={'at': [-3.4, 2.4], 'face_deg': 180}, at=[0.0, 0.0]))
        f = got['facts'][0]
        self.assertEqual(len(f['turns_s']), 2, 'before the walk and before the jump')
        low = self.rest[:, 1] < self.rest[:, 1].min() + 0.08
        for a, b, by in f['turns_s']:
            k = (ts > a) & (ts < b)
            for side in (1, -1):
                foot = V[k][:, low & (side * self.rest[:, 2] > 0.02), 2].min(1)
                self.assertGreater(foot.max() - V[k][:, :, 2].min(), 0.02, f'a foot stays down while it turns by {by} degrees at {a} s')
        a, b = f['turns_back_s']
        k = (ts > a + 0.05) & (ts < b - 0.05)
        self.assertGreater(V[k][:, :, 2].min(), 0.6, 'it is over the bed, not on it')

    def test_from_any_corner_no_arm_goes_through_a_tower(self):
        for at in ([-3.2, -3.0], [-3.4, 2.4], [3.4, -2.6]):
            got, ts, V = self.plan(self.script(cast={'at': at}, at=[0.0, 0.0]))
            self.assertEqual(got['facts'][0]['into_walls_m'], 0.0, f'from {at}')

    def test_a_small_body_walks_to_it_and_does_not_run(self):
        was = self.models['sam']
        slow = dict(zip(sorted(self.clips['walk_speeds_mps'], key=self.clips['walk_speeds_mps'].get), (0.36, 0.61, 2.32, 3.12)))
        self.models['sam'] = {**was, 'height_m': 1.0, 'clips': {**was['clips'], 'walk_speeds_mps': slow}}
        try:
            f = self.plan(self.script(during=[0.7, 0.9]), 20.0)[0]['facts'][0]
        finally:
            self.models['sam'] = was
        self.assertAlmostEqual(f['walk_m'] / (f['walk_s'][1] - f['walk_s'][0]), 0.61, delta=0.05, msg='2.32 m/s is a run for somebody 1 m tall')

    def test_without_room_for_the_walk_the_jump_waits(self):
        d = self.script(during=[0.05, 0.4])
        got, ts, V = self.plan(d)
        self.assertTrue(any('so it jumps at' in s for s in self.said), self.said)
        self.assertGreater(got['facts'][0]['walk_s'][0], 0.0)

    def test_after_sitting_an_action_lifts_only_the_arm_it_uses(self):
        d = self.script(cast={'actions': [{'do': 'point', 'during': [0.8, 1.0]}]}, then='sit', during=[0.35, 0.6])
        got, ts, V = self.plan(d, 10.0)
        f = got['facts'][0]
        self.assertEqual(f['actions'][0]['moves'], 'arms, chest and head')
        self.assertIn(f.get('hands_up'), ('l', 'r'), f'one arm points, the other stays on the bed: {f}')

    def test_it_jumps_on_where_the_camera_sees_it(self):
        cam = [7.07, -4.13, 2.5]                                 # far off and high, beyond a tower from the place it would take

        def hidden(p):
            q = np.array(cam) + (np.array(p) - cam) * np.linspace(0, 0.97, 400)[:, None]
            return any(((q > np.array(lo)) & (q < np.array(hi))).all(1).any() for lo, hi in self.walls)
        d = self.script()
        place = self.plan(d)[0]['facts'][0]['jump_at']
        self.assertTrue(hidden([*place, 0.9]), f'without a camera in the script it would jump from behind a tower, at {place}')
        d['scenes'][0]['camera'] = {'shot': 'keys', 'keys': [{'t': 0, 'position': cam, 'target': [0, 0, 0.8]}]}
        f = self.plan(d)[0]['facts'][0]
        self.assertTrue(f['jump_seen'])
        for z in (0.9, 1.6):
            self.assertFalse(hidden([*f['jump_at'], z]), f'the camera sees it take off at {f["jump_at"]}')
        self.assertEqual(f['into_walls_m'], 0.0)
        d['scenes'][0]['camera']['keys'][0]['position'] = [0.3, 0.0, 0.3]      # in the bed: it sees no place at all
        f = self.plan(d)[0]['facts'][0]
        self.assertIs(f['jump_seen'], False)
        self.assertEqual(f['jump_at'], place, 'then the best place, as without a camera')
        self.assertTrue(any('the camera sees no place round castle' in s for s in self.said), self.said)

    def test_it_takes_off_clear_of_trees_other_pieces_and_people(self):
        """the place it would jump from gets a tree, then somebody standing there: it walks to another place, past them"""
        d = self.script()
        place = np.array(self.plan(d)[0]['facts'][0]['jump_at'])
        tree = {'kind': 'tree', 'name': 'Tree_000', 'pos': [*place, 0.0], 'radius': 1.2}
        f = self.plan(d, around=[tree])[0]['facts'][0]
        self.assertGreater(np.linalg.norm(np.array(f['jump_at']) - place), 0.4, 'not at the trunk')
        self.assertTrue(CT.walk_clear(CT.blockers([tree], self.tmp, [], place), np.array([-4.0, -1.0]), np.array(f['jump_at']), 0.2))
        self.assertEqual(f['into_walls_m'], 0.0)
        d['characters'].append({'id': 'mia'}); d['scenes'][0]['cast'].append({'id': 'mia', 'at': [float(place[0]), float(place[1])]})
        f = self.plan(d, models={**self.models, 'mia': self.models['sam']})[0]['facts'][0]
        self.assertGreater(np.linalg.norm(np.array(f['jump_at']) - place), 0.4, 'not where somebody stands')

    def test_it_jumps_on_where_a_tree_does_not_hide_it(self):
        d = self.script()
        place = np.array(self.plan(d)[0]['facts'][0]['jump_at'])
        out_ = (place - [0.3, 0.0]) / np.linalg.norm(place - [0.3, 0.0])
        side = np.array([-out_[1], out_[0]])
        cam = np.array([*(place + out_ * 6.0 + side * 2.0), 1.6])          # beyond the place, a little to the side, looking at the castle
        d['scenes'][0]['camera'] = {'shot': 'keys', 'keys': [{'t': 0, 'position': cam.tolist(), 'target': [0, 0, 0.8]}]}
        crown = {'kind': 'tree', 'name': 'Tree_001', 'pos': [*(place + (cam[:2] - place) * 0.3), 0.0], 'radius': 0.7}
        assert not CT.sight_clear(CT.blockers([crown], self.tmp, [], place), cam, [*place, 1.2]), 'the tree stands in the way of that place'
        f = self.plan(d, around=[crown])[0]['facts'][0]
        self.assertTrue(f['jump_seen'])
        self.assertTrue(CT.sight_clear(CT.blockers([crown], self.tmp, [], place), cam, [*f['jump_at'], 1.2]), f['jump_at'])

    def test_a_shot_type_has_a_camera_to_plan_with(self):
        d = self.script(); sc = d['scenes'][0]; sc['camera'] = {'shot': 'wide'}
        cam = CT.shot_camera(sc, {c['id']: c for c in sc['cast']}, self.models, lambda x, y: 0.0, 9.0, 0.0, 8.5)
        self.assertEqual(len(cam), 3); self.assertGreater(cam[2], 0.5)
        self.assertGreater(np.linalg.norm(cam[:2] - [-4.0, -1.0]), 2.0, 'it stands back from who it frames')

    def test_a_body_too_big_for_its_place_is_named(self):
        d = self.script(at=[1.1, 0.0])                         # the arms held out reach over the wall
        got, ts, V = self.plan(d)
        self.assertGreater(got['facts'][0]['into_walls_m'], 0.05)
        self.assertTrue(any('too big for its place' in s for s in self.said), self.said)

    def test_an_arm_that_only_stirs_is_not_used(self):
        act = CT.Actor(self.tmp / 'models' / 'sam.glb'); i, ts = act.rig.idx, np.arange(48) / 24
        stand, eye = CT.pose(act, 'idle', ts), np.repeat(np.eye(4)[None], 48, 0)
        W = act.worlds(ts, stand, eye); up = CT.ease(ts, 0.2, 0.8)
        def raised(**deg):
            return act.turned(W, stand, {i(f'arm_1_{s}'): np.array([CT.turn([1.0, 0, 0], np.radians(d * u)) for u in up]) @ W[i(f'arm_1_{s}')][:, :3, :3] for s, d in deg.items()})
        w = np.ones(48)
        self.assertEqual(CT.arms_used(act, raised(r=-110, l=30), w, stand), {'r'}, 'the left one stirs, more than the 25 degrees that count')
        self.assertEqual(CT.arms_used(act, raised(r=-110, l=100), w, stand), {'l', 'r'})
        self.assertEqual(CT.arms_used(act, stand, w, stand), set())

    def test_a_wave_while_sitting_is_beside_the_head_and_the_other_hand_stays(self):
        was = self.models['sam']; acts = {**was['clips']['actions'], '|greeting|': {'clip': 'greeting', 'loops': False, 'from': 'preset'}}
        d, b = RC.read_glb(self.tmp / 'models' / 'sam.glb')         # a wave: one forearm up beside the body, the chest upright
        act = CT.Actor(self.tmp / 'models' / 'sam.glb'); i, ts = act.rig.idx, np.arange(72) / 24
        stand = CT.pose(act, 'idle', ts); W = act.worlds(ts, stand, np.repeat(np.eye(4)[None], 72, 0)); up = CT.ease(ts, 0.0, 0.5)
        fore = HO.unit(W[i('hand_r')][:, :3, 3] - W[i('arm_2_r')][:, :3, 3])
        ax = np.cross(fore, [0.2, 1.0, 0.1]); ang = np.degrees(np.arctan2(np.linalg.norm(ax, axis=1), fore @ [0.2, 1.0, 0.1])) * up
        wave = act.turned(W, stand, {i('arm_2_r'): HO.along(ax, ang) @ W[i('arm_2_r')][:, :3, :3]})
        ts0, real = ts, CT.pose
        def pose(actor, name, t, start=None, loops=True):
            if name != 'greeting':
                return real(actor, name, t, start, loops)
            k = np.clip(np.round((t - (start or 0)) * 24).astype(int), 0, 71)
            return {j: m[k] for j, m in wave.items()}
        self.models['sam'] = {**was, 'clips': {**was['clips'], 'actions': acts}}
        real_actor = CT.Actor
        class Waver(real_actor):
            def __init__(self, *a, **k):
                super().__init__(*a, **k); self.anims = {**self.anims, 'greeting': self.anims['idle']}
        CT.pose, CT.Actor = pose, Waver
        try:
            got, t, V = self.plan(self.script(cast={'actions': [{'do': 'greeting', 'during': [0.78, 1.0]}]}, then='sit', during=[0.35, 0.55]), 12.0)
        finally:
            CT.pose, CT.Actor, self.models['sam'] = real, real_actor, was
        f = got['facts'][0]; self.assertEqual(f.get('hands_up'), 'r', f)
        self.assertLess(f['hands_off_m'], 0.03, 'the other hand is on the bed')
        body = CT.CC.Body(self.tmp / got['who']['sam']['glb']); M = body.worlds(body.doc['animations'][0], t); j = body.rig.idx
        last = t > t[-1] - 1.0
        hand, head, elbow, shoulder = (M[j(n)][last][:, 1, 3] for n in ('hand_r', 'head', 'arm_2_r', 'arm_1_r'))
        self.assertGreater((elbow - shoulder).min(), -0.03 * 1.8, 'the elbow is as high as the shoulder')
        self.assertGreater((hand - head).min(), -0.06 * 1.8, 'the hand is beside the head')
        rest = M[j('hand_l')][t > t[-1] - 3.5][:, :3, 3]
        self.assertLess(np.ptp(rest, 0).max(), 0.06, 'the hand on the bed does not slide while the chest comes up')

    def test_an_action_before_the_walk_moves_the_whole_body(self):
        got, ts, V = self.plan(self.script(cast={'actions': [{'do': 'point', 'during': [0.0, 0.08]}]}))
        self.assertEqual(got['facts'][0]['actions'][0]['moves'], 'whole body')


class ContactFace(unittest.TestCase):
    """somebody whose scene is one contact clip talks and blinks like anybody else (step 4 of docs/CLOUD_NEXT.md)"""

    def test_the_jaw_moves_with_its_lines_and_the_eyes_blink(self):
        import json
        from types import SimpleNamespace
        sys.path.insert(0, str(Path(CT.__file__).parent))
        import script3d as S3
        face = {'jaw': {'bone': 'jaw', 'open_deg': 22.0}, 'eyes': [{'bone': 'eye_l', 'closed_scale': 0.12}, {'bone': 'eye_r', 'closed_scale': 0.12}]}
        with tempfile.TemporaryDirectory() as t:
            out = Path(t)
            (out / 'voice').mkdir(); (out / 'contacts').mkdir()
            words = [{'w': 'hello', 'start': 1.0, 'end': 1.4}, {'w': 'there', 'start': 1.5, 'end': 1.9}]
            (out / 'voice' / 's1.timing.json').write_text(json.dumps({'sentences': [{'who': 'sam', 'words': words}, {'who': 'mia', 'words': [
                {'w': 'yes', 'start': 3.0, 'end': 3.3}]}]}), encoding='utf-8')
            d, b = {'asset': {'version': '2.0'}, 'nodes': [{'name': n} for n in ('hips', 'jaw', 'eye_l')]}, bytearray()
            RC.write_glb(out / 'contacts' / 'sam.glb', d, b)
            s = SimpleNamespace(characters={'sam': {'id': 'sam', 'name': 'Sam'}, 'mia': {'id': 'mia', 'name': 'Mia'}})
            sc = {'id': 's1', 'vo': [{'who': 'sam', 'text': 'Hello there.'}, {'who': 'mia', 'text': 'Yes.'}]}
            m = {'pos': [0.2, 0.0, 0.76], 'deg': 0.0, 'glb': 'contacts/sam.glb'}
            obj = S3.contact_object(s, sc, {'id': 'sam'}, {'face': face}, m, out, 0.0, 0.0, 8.0)
            plain = S3.contact_object(s, sc, {'id': 'sam'}, {}, m, out, 0.0, 0.0, 8.0)
        self.assertEqual(obj['clips'], {CT.CLIP: CT.CLIP}); self.assertNotIn('face', plain)
        mouth = obj['face']['mouth']
        opened = [k for k in mouth if k[1] > 0.3]
        self.assertTrue(opened and all(1.0 <= k[0] <= 1.9 for k in opened), f'the jaw opens while Sam speaks, not while Mia does: {mouth}')
        self.assertTrue(obj['face']['blinks'])
        self.assertEqual([e['bone'] for e in obj['face']['eyes']], ['eye_l'], 'only the joints the contact clip kept')


class DeskPage(unittest.TestCase):
    """the review desk's Movements page: one row per contact, saved into the script with the same checks"""

    def test_contacts_are_listed_saved_and_checked(self):
        import json
        import review_desk as D
        with tempfile.TemporaryDirectory() as t:
            here = Path(t) / 'job'; (here / 'out').mkdir(parents=True)
            (here / 'job.json').write_text(json.dumps({'format': 'pipeline_job.v1', 'name': 't', 'out': (here / 'out').as_posix(),
                                                       'stages': [{'id': 'models', 'cmd': ['x'], 'outputs': []}, {'id': 'shots', 'cmd': ['x'], 'outputs': []}]}))
            d = {'characters': [{'id': 'sam'}, {'id': 'fin'}],
                 'environments': [{'id': 'yard', 'set_pieces': [{'id': 'castle', 'at': [0, 0], 'soft': True}, {'id': 'pond', 'at': [5, 0], 'water': {'size_m': [4, 3]}},
                                                                {'id': 'rock', 'at': [9, 9]}]}],
                 'scenes': [{'id': 's1', 'environment': 'yard', 'cast': [{'id': 'sam', 'at': [-4, -1], 'actions': [{'do': 'point', 'during': [0.0, 0.2]}]}, {'id': 'fin', 'at': [5, 0]}]}]}
            (here / 'script.json').write_text(json.dumps(d, indent=1))
            desk, read = D.Desk(here / 'job.json'), lambda: json.loads((here / 'script.json').read_text())
            got = desk.moves_data()['scenes'][0]
            self.assertEqual(got['contacts'], [])
            self.assertEqual([(p['id'], p['kind']) for p in got['pieces']], [('castle', 'soft'), ('pond', 'water')], 'only what can be touched')
            # as the page sends them: a leap takes no `at`, `times` or `then`, a bounce no `to`; empty boxes are left out
            sent = [{'do': 'bounce', 'who': 'sam', 'on': 'castle', 'during': [0.4, 0.7], 'times': '2', 'at': [0.3, 0], 'then': 'sit', 'to': [1, 1], 'up_m': ''},
                    {'do': 'leap', 'who': 'fin', 'on': 'pond', 'during': [0.2, 0.6], 'up_m': 0.8, 'to': [6, 0], 'at': [1, 1], 'times': 3, 'then': 'sit'}]
            desk.moves_save({'scene': 's1', 'contacts': sent})
            self.assertEqual(read()['scenes'][0]['contacts'],
                             [{'do': 'bounce', 'who': 'sam', 'on': 'castle', 'during': [0.4, 0.7], 'times': 2, 'then': 'sit', 'at': [0.3, 0.0]},
                              {'do': 'leap', 'who': 'fin', 'on': 'pond', 'during': [0.2, 0.6], 'up_m': 0.8, 'to': [6.0, 0.0]}])
            self.assertEqual(desk.moves_data()['scenes'][0]['contacts'], read()['scenes'][0]['contacts'], 'the page shows what is saved')
            was = (here / 'script.json').read_text()
            for words, bad in (('is during the contact', dict(sent[0], during=[0.1, 0.5])), ('must be a number', dict(sent[0], up_m='high')),
                               ('`to` is not in the water', dict(sent[1], to=[20, 0]))):
                with self.assertRaisesRegex(ValueError, words):
                    desk.moves_save({'scene': 's1', 'contacts': [bad]})
            with self.assertRaisesRegex(ValueError, 'is during the contact'):     # and the actions, the other way round
                desk.moves_save({'scene': 's1', 'character': 'sam', 'actions': [{'do': 'point', 'during': [0.5, 0.6]}]})
            self.assertEqual((here / 'script.json').read_text(), was, 'a refused change is not written')
            desk.moves_save({'scene': 's1', 'contacts': []})
            self.assertNotIn('contacts', read()['scenes'][0])


    def test_the_map_the_usual_values_and_what_bends(self):
        import json
        import review_desk as D
        with tempfile.TemporaryDirectory() as t:
            here = Path(t) / 'job'; (here / 'out').mkdir(parents=True)
            (here / 'job.json').write_text(json.dumps({'format': 'pipeline_job.v1', 'name': 't', 'out': (here / 'out').as_posix(),
                                                       'stages': [{'id': 'models', 'cmd': ['x'], 'outputs': []}, {'id': 'shots', 'cmd': ['x'], 'outputs': []}]}))
            d = {'characters': [{'id': 'sam', 'kind': 'biped', 'height_m': 1.6}, {'id': 'rex', 'kind': 'quadruped'}],
                 'environments': [{'id': 'yard', 'set_pieces': [{'id': 'castle', 'at': [0, 0], 'soft': True}, {'id': 'pond', 'at': [5, 0], 'water': {'size_m': [4, 3]}},
                                                                {'id': 'rock', 'at': [9, 9]}, {'id': 'banner', 'at': [2, 2], 'flag': {'color': '#F2C230'}}]}],
                 'scenes': [{'id': 's1', 'environment': 'yard', 'cast': [{'id': 'sam', 'at': [-4, -1]}, {'id': 'rex', 'at': [3, 1]}]}]}
            (here / 'script.json').write_text(json.dumps(d, indent=1))
            desk, read = D.Desk(here / 'job.json'), lambda: json.loads((here / 'script.json').read_text())
            got = desk.moves_data()
            mp = got['scenes'][0]['map']
            self.assertEqual([(p['id'], p['kind'], p['at']) for p in mp['pieces']],
                             [('castle', 'soft', [0.0, 0.0]), ('pond', 'water', [5.0, 0.0]), ('rock', 'piece', [9.0, 9.0]), ('banner', 'flag', [2.0, 2.0])])
            self.assertEqual(mp['pieces'][1]['size'], [4, 3]); self.assertEqual(mp['cast'], [{'id': 'sam', 'at': [-4.0, -1.0]}, {'id': 'rex', 'at': [3.0, 1.0]}])
            self.assertEqual(got['tall']['sam'], 1.6, 'the page works out what an empty height gives from this')
            b = got['bends']
            self.assertEqual([(c['id'], c['biped']) for c in b['characters']], [('sam', True), ('rex', False)])
            self.assertEqual(b['places'][0]['pieces'], [{'id': 'banner', 'name': 'banner', 'at': [2, 2], 'kind': 'flag', 'settings': {'color': '#F2C230'}}])
            desk.bends_save({'character': 'sam', 'bends': {'cape': {'color': '#B3151F', 'length_m': '0.9'}, 'hair': {}}})
            self.assertEqual(read()['characters'][0]['bends'], {'cape': {'color': '#B3151F', 'length_m': 0.9}, 'hair': {}})
            was = (here / 'script.json').read_text()
            for words, bad in (('strands must be', {'character': 'sam', 'bends': {'hair': {'strands': 5}}}),
                               ('two legs', {'character': 'rex', 'bends': {'cape': {}}}),
                               ('mps must be', {'place': 'yard', 'wind': {'mps': 50}, 'pieces': b['places'][0]['pieces']}),
                               ('same name', {'place': 'yard', 'pieces': [{'id': 'rock', 'kind': 'flag', 'at': [0, 0]}]})):
                with self.assertRaisesRegex(ValueError, words):
                    desk.bends_save(bad)
            self.assertEqual((here / 'script.json').read_text(), was, 'a refused change is not written')
            desk.bends_save({'place': 'yard', 'wind': {'mps': '4', 'toward_deg': '90'}, 'pieces': [
                {'id': 'banner', 'kind': 'flag', 'at': [2, 2.5], 'settings': {'color': '#F2C230', 'size_m': [1.2, 0.7]}},
                {'id': 'cloth', 'kind': 'sheet', 'at': ['0', '0'], 'settings': {'up_m': 1.4, 'on': 'castle', 'drop_at': 0.3}}]})
            e = read()['environments'][0]
            self.assertEqual(e['wind'], {'mps': 4.0, 'toward_deg': 90.0})
            self.assertEqual([p['id'] for p in e['set_pieces']], ['castle', 'pond', 'rock', 'banner', 'cloth'], 'each stays in its place, a new one goes last')
            self.assertEqual(e['set_pieces'][3], {'id': 'banner', 'at': [2.0, 2.5], 'flag': {'color': '#F2C230', 'size_m': [1.2, 0.7]}})
            self.assertEqual(e['set_pieces'][4]['sheet'], {'up_m': 1.4, 'on': ['castle'], 'drop_at': 0.3})
            self.assertIn('shots', json.dumps(desk.load()['edits']), 'made again from the shots')
            desk.bends_save({'place': 'yard', 'wind': None, 'pieces': []})
            e = read()['environments'][0]
            self.assertNotIn('wind', e); self.assertEqual([p['id'] for p in e['set_pieces']], ['castle', 'pond', 'rock'])


class Size(unittest.TestCase):
    def test_a_model_with_bones_grows_whole(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / 'p.glb'; RT.person_glb(f)
            d, b = RC.read_glb(f); was = RC.Rig(d); tall, hand = was.height, was.pos(was.idx('hand_l'))
            RC.scale(d, b, 2.5); RC.write_glb(f, d, b)
            import clip_check
            body = clip_check.Body(f)
            self.assertAlmostEqual(body.rig.height, 2.5 * tall, places=3)
            np.testing.assert_allclose(body.rig.pos(body.rig.idx('hand_l')), 2.5 * hand, atol=1e-4)
            P = body.skin(body.worlds(None, np.zeros(1)))[0]
            self.assertAlmostEqual(float(np.ptp(P[:, 1])), 2.5 * tall, delta=0.02 * tall, msg='the skin goes with its bones')


if __name__ == '__main__':
    unittest.main()
