"""Somebody flinches when a ball hits them: the clips, when and from where a ball touches whom, and the track of the shot."""
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import clip_check as CC               # noqa: E402
import flinch as FL                   # noqa: E402
import handling as HD                 # noqa: E402
import retarget_clips as R            # noqa: E402
import test_retarget_clips as RT      # noqa: E402

THROW = {'box': [[-0.1] * 3, [0.1] * 3], 'rest': [0, 0, 1.2], 'speed': [3.5, 0, 2.0], 'turn': np.eye(3).tolist()}      # its middle is its origin


def script(**ball):
    return {'characters': [{'id': 'sam'}, {'id': 'mia'}],
            'environments': [{'id': 'here', 'set_pieces': [{'id': 'drop', 'at': [0, 0], 'soft_ball': ball}] if ball else []}],
            'scenes': [{'id': 's1', 'environment': 'here', 'cast': [{'id': 'sam', 'at': [0, 0]}, {'id': 'mia', 'at': [2, 0]}]}]}


class Flinch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keep = tempfile.TemporaryDirectory(); cls.tmp = Path(cls.keep.name)
        human = cls.tmp / 'human'; human.mkdir()
        RT.write_clip(human / 'rest-pose.glb'); RT.write_walk(human / 'walk.glb')
        RT.write_clip(human / 'idle.glb', {'spine_03': 2 * np.sin(np.linspace(0, 2 * np.pi, 31)), **{f'upperarm_{s}': np.zeros(31) for s in 'lr'}}, 31)
        RT.person_glb(cls.tmp / 'bare.glb')
        cls.glb = cls.tmp / 'sam.glb'
        R.retarget(cls.tmp / 'bare.glb', human, 'human', cls.glb)
        cls.info, cls.said = {'clips': {'names': {'idle': 'idle'}}}, []
        FL.add({'id': 'sam'}, script(drop_at=0.5), cls.info, cls.glb, say=cls.said.append)
        cls.body = CC.Body(cls.glb)
        cls.shape = FL.shape(cls.glb)

    @classmethod
    def tearDownClass(cls):
        cls.keep.cleanup()

    def worlds(self, name, ts):
        return self.body.worlds(next(a for a in self.body.doc['animations'] if a['name'] == name), np.array(ts, float))

    def hits(self, at=(0, 0), turn=0.0):
        h = FL.Hits({})
        h.people, h.shapes = {'sam': ([[0.0, [*at, 0.0], 'linear']], [[0.0, [0, 0, turn], 'linear']])}, {'sam': self.shape}
        return h

    # ------------------------------------------------------------ the clips
    def test_each_clip_leans_away_from_the_ball_and_ends_as_it_began(self):
        self.assertIn('5 clips', self.said[-1])
        head = self.body.rig.idx('head')
        for side, way in FL.PUSH.items():
            ts = np.array([0, FL.LEAD, FL.LEAD + 0.15, FL.LONG])
            went, before, _, after = (self.worlds(f'flinch_{side}', ts)[head] - self.worlds('idle', np.mod(ts, 1.0))[head])[[2, 1, 0, 3], :3, 3]
            self.assertGreater(went @ np.array(way), (0.02 if side == 'top' else 0.05) * self.body.H, side)
            self.assertLess(np.abs(before).max(), 0.005, f'{side}: nothing before the hit')
            self.assertLess(np.abs(after).max(), 0.005, f'{side}: it stands again')

    def test_the_feet_stay_where_they_are(self):
        ts = np.linspace(0, FL.LONG, 40)
        for side in FL.PUSH:
            W, S = self.worlds(f'flinch_{side}', ts), self.worlds('idle', np.mod(ts, 1.0))
            for s in 'lr':
                j = self.body.rig.idx(f'leg_3_{s}')
                self.assertLess(np.linalg.norm(W[j][:, :3, 3] - S[j][:, :3, 3], axis=1).max(), 0.005, f'{side} {s}')

    def test_only_who_a_ball_can_reach_gets_clips(self):
        self.assertTrue(FL.in_reach(script(drop_at=0.2), 'sam')); self.assertFalse(FL.in_reach(script(size_m=0.5), 'sam'), 'it already lies there')
        self.assertFalse(FL.in_reach(script(), 'sam'))
        d = script(); d['scenes'][0]['cast'][1]['actions'] = [{'do': 'throw', 'prop': 'ball'}]
        self.assertTrue(FL.in_reach(d, 'sam')); self.assertFalse(FL.in_reach(d, 'mia'), 'her own throw')

    # ------------------------------------------------------------ the balls
    def test_a_ball_from_above_hits_when_gravity_brings_it_there(self):
        top = (np.maximum(self.shape[0][:, 1], self.shape[1][:, 1]) + self.shape[2]).max()
        h = self.hits(); h.balls(script(drop_at=0.5, up_m=3.0, size_m=0.4)['environments'][0], lambda x, y: 0.0, 1.0, 4.0, 9.0)
        self.assertEqual([(x['who'], x['what'], x['from']) for x in h.found], [('sam', 'drop', 'top')])
        self.assertAlmostEqual(h.found[0]['t'], 3.0 + math.sqrt(2 * (3.0 - 0.2 - top) / FL.G), delta=0.03)
        far = self.hits(at=(1.5, 0)); far.balls(script(drop_at=0.5, up_m=3.0)['environments'][0], lambda x, y: 0.0, 1.0, 4.0, 9.0)
        self.assertEqual(far.found, [])

    def test_a_thrown_one_bounces_off_and_says_from_where(self):
        for turn, side in ((180, 'front'), (0, 'back'), (90, 'left'), (-90, 'right')):
            h, deep = self.hits(at=(2, 0), turn=turn), []
            pos, _, _ = HD.flight(1.0, THROW, [0, 0], 90, [2, 0, 1.2], lambda x, y: 0.0, 24, 6.0, 0, lambda t, x, v, r: h.touch(t, x, v, r, 'ball'))
            self.assertEqual([(x['who'], x['from']) for x in h.found[:1]], [('sam', side)])
            for _, A, B, ra in h.bodies(0):
                for key in pos:
                    x = np.array(key[1]); u = B - A
                    w = np.clip(((x - A) * u).sum(1) / np.maximum((u * u).sum(1), 1e-12), 0, 1)
                    deep.append((ra + 0.1 - np.linalg.norm(x - A - w[:, None] * u, axis=1)).max())
            self.assertLess(max(deep), 0.03, 'the ball stays out of him')
            self.assertLess(pos[-1][1][0], 1.95, 'and comes back')

    def test_a_slow_one_moves_nobody(self):
        h = self.hits()
        self.assertIsNotNone(h.touch(1.0, np.array([0.15, 0, 1.7]), np.array([-1.0, 0, 0]), 0.1, 'ball')); self.assertEqual(h.found, [])

    # ------------------------------------------------------------ the track
    def react(self, t, keys, pos=None, moves=(), loops=('idle', 'talk', 'walk')):
        said, clips = [], {}
        hit = [{'who': 'sam', 'what': 'drop', 'from': 'top', 't': t, 'mps': 4.0}]
        got = FL.react('sam', hit, keys, self.info, clips, list(loops), pos or [[0.0, [0, 0, 0], 'linear']], list(moves), 9.0, say=said.append)
        return got, clips, said[-1]

    def test_the_push_is_on_time_and_the_scene_goes_on_after_it(self):
        got, clips, _ = self.react(3.0, [[0.0, 'idle'], [3.2, 'talk']])
        self.assertEqual(got, [[0.0, 'idle'], [round(3.0 - FL.LEAD, 3), 'flinch_top'], [round(3.0 - FL.LEAD + FL.LONG - FL.FADE, 3), 'talk']])
        self.assertIn('flinch_top', clips)

    def test_it_does_not_cut_something_in_two_and_says_so(self):
        keys = [[0.0, 'idle'], [2.5, 'wave'], [4.0, 'idle']]
        for kw, word in (({'keys': keys}, 'wave'), ({'keys': keys[:1], 'pos': [[2.0, [0, 0, 0], 'linear'], [5.0, [3, 0, 0], 'linear']]}, 'walking'),
                         ({'keys': keys[:1], 'moves': [[2.8, 4.0, {}]]}, 'prop')):
            got, clips, said = self.react(3.0, **kw)
            self.assertEqual((got, clips), (kw['keys'], {})); self.assertIn('WARN', said); self.assertIn(word, said)


if __name__ == '__main__':
    unittest.main()
