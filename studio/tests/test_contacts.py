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
        self.assertEqual(len(got['more']), 1, 'the drops')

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

    def test_the_light_does_not_turn_over(self):
        # Godot mixes base * (1 - sum of weights) + shapes and keeps only the direction of a normal
        for name in [self.plan(script())['pieces']['pond']]:
            W, _, _ = self.moved(name)
            self.assertLess(np.abs(W.sum(1)).max(), 1e-3)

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
