"""Capes, hair, flags, sheets and soft balls written in a script: its mistakes, the body as capsules, and what a shot gets."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bends as BE                    # noqa: E402
import script3d as S3                 # noqa: E402
import test_retarget_clips as RT      # noqa: E402


def script():
    return {'characters': [{'id': 'sam', 'kind': 'biped', 'bends': {'cape': {}, 'hair': {'length_m': 0.2}}}],
            'environments': [{'id': 'here', 'wind': {'mps': 5, 'toward_deg': 90}, 'set_pieces': [
                {'id': 'castle', 'at': [0, 0], 'sculta': ''},
                {'id': 'banner', 'at': [2, 1], 'flag': {'size_m': [1.2, 0.8]}},
                {'id': 'cloth', 'at': [0, 0], 'sheet': {'on': ['castle', 'sam', 'ball'], 'drop_at': 0.5}},
                {'id': 'ball', 'at': [1, 0], 'soft_ball': {'on': ['castle']}}]}]}


class Bends(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keep = tempfile.TemporaryDirectory(); cls.tmp = Path(cls.keep.name)
        RT.person_glb(cls.tmp / 'sam.glb')
        cls.body = BE.body(cls.tmp / 'sam.glb')

    @classmethod
    def tearDownClass(cls):
        cls.keep.cleanup()

    def shot(self, d, cast=('sam',)):
        objs = [{'name': n, 'pos': [0.5, 0, 0]} for n in cast]
        self.said = []
        BE.add(d, {'id': 's1'}, d['environments'][0], objs, self.tmp, {'sam': {'glb': 'sam.glb'}}, None, lambda x, y: 0.1, 0.6, 4.0, say=self.said.append)
        return {o['name']: o for o in objs}

    def test_a_right_script_has_no_mistakes_and_one_without_any_is_left_alone(self):
        self.assertEqual(BE.problems(script()), []); self.assertTrue(BE.wanted(script()))
        plain = {'characters': [{'id': 'sam'}], 'environments': [{'id': 'here', 'set_pieces': [{'id': 'castle', 'at': [0, 0], 'sculta': ''}]}]}
        self.assertEqual(BE.problems(plain), []); self.assertFalse(BE.wanted(plain))

    def test_every_mistake_is_named(self):
        for change, word in ((lambda d: d['characters'][0]['bends'].update(skirt={}), 'cape'),
                             (lambda d: d['characters'][0]['bends']['cape'].update(colour='#fff'), 'colour'),
                             (lambda d: d['characters'][0]['bends']['cape'].update(color='red'), '#B3151F'),
                             (lambda d: d['characters'][0]['bends']['hair'].update(strands=9000), 'strands'),
                             (lambda d: d['characters'][0].update(kind='quadruped'), 'two legs'),
                             (lambda d: d['environments'][0]['wind'].update(mps=90), 'mps'),
                             (lambda d: d['environments'][0]['set_pieces'][1]['flag'].update(size_m=3), 'size_m'),
                             (lambda d: d['environments'][0]['set_pieces'][2]['sheet'].update(on=['nobody']), 'nobody'),
                             (lambda d: d['environments'][0]['set_pieces'][2]['sheet'].update(drop_at=2), 'drop_at'),
                             (lambda d: d['environments'][0]['set_pieces'][3]['soft_ball'].update(on=['cloth']), 'while'),
                             (lambda d: d.update(renderer='compatibility'), 'forward_plus')):
            d = script(); change(d)
            said = BE.problems(d)
            self.assertTrue(any(word in x for x in said), (word, said))

    def test_forward_plus_is_taken_only_when_something_bends(self):
        class S: d = script()
        self.assertEqual(S3.renderer_of(S), 'forward_plus')
        S.d = {'characters': []}
        self.assertEqual(S3.renderer_of(S), S3.DEFAULT_RENDERER)

    def test_the_capsules_cover_the_body_and_do_not_stand_far_out(self):
        caps = self.body['capsules']
        self.assertLessEqual(len(caps), BE.MOST)
        self.assertTrue({'spine_2', 'head', 'arm_1_l', 'arm_1_r', 'leg_1_l', 'leg_1_r'} <= {c['bone'] for c in caps})
        P = np.concatenate(list(self.body['points'].values()))
        gap = np.full(len(P), np.inf)
        for c in caps:
            a, b = np.array(c['a']), np.array(c['b'])
            u = np.clip(((P - a) @ (b - a)) / max((b - a) @ (b - a), 1e-9), 0, 1)
            gap = np.minimum(gap, np.linalg.norm(P - a - u[:, None] * (b - a), axis=1) - c['r'])
        self.assertLess(np.percentile(gap, 90), 0.06, 'nine points of ten are in a capsule or near one')
        self.assertGreater(gap.min(), -0.2)

    def test_the_skin_of_the_back_stays_under_the_capsules(self):
        """a flat, wide back with shoulder blades: one capsule per bone left them out, and they showed through the cape"""
        u, y = (v.ravel() for v in np.meshgrid(np.linspace(0, 2 * np.pi, 120, endpoint=False), np.linspace(1.0, 1.5, 60)))
        z = 0.2 * np.cos(u)
        blade = 0.03 * np.exp(-((abs(z) - 0.09) / 0.04) ** 2 - ((y - 1.38) / 0.07) ** 2) * (np.sin(u) < 0)
        P = np.stack([0.11 * np.sign(np.sin(u)) * abs(np.sin(u)) ** 0.6 - blade, y, z], 1)
        caps = BE.trunk({'spine_1': P[y < 1.25], 'spine_2': P[y >= 1.25]}, 0.007)
        self.assertEqual({c[0] for c in caps}, {'spine_1', 'spine_2'})
        back = P[(P[:, 0] < -0.05) & (y > 1.06) & (y < 1.43) & (abs(z) < 0.17)]
        gap = np.full(len(back), np.inf)
        for _, a, b, r in caps:
            t = np.clip(((back - a) @ (b - a)) / max((b - a) @ (b - a), 1e-9), 0, 1)
            gap = np.minimum(gap, np.linalg.norm(back - a - t[:, None] * (b - a), axis=1) - r)
        self.assertLess(gap.max(), 0.012)
        self.assertGreater(gap.min(), -0.08, 'the cape would stand off the back')

    def test_a_cape_hangs_behind_and_hair_leaves_the_face_free(self):
        sam = self.shot(script())['sam']
        cape, hair = sam['bends']
        self.assertLess(cape['top'][0], self.body['points']['spine_2'][:, 0].min(), 'it looks to +X, so the cape is on the other side')
        self.assertGreater(cape['top'][1] - cape['size'][1], 0.1, 'above the ground')
        face = np.array([0.1, 1.68, 0.0])
        for at, size in hair['parts']:
            self.assertFalse(all(at[k] <= face[k] <= at[k] + size[k] for k in range(3)), 'hair in the face')
        self.assertLess(hair['comb'][0], 0, 'combed back')
        self.assertEqual(hair['length'], 0.2); self.assertTrue(sam['body'])

    def test_a_shot_gets_its_pieces_and_what_they_fall_on(self):
        got = self.shot(script())
        sheet = got['Set_cloth']['bends'][0]
        self.assertEqual(sheet['on'], ['Set_castle', 'sam', 'Set_ball'])
        self.assertAlmostEqual(sheet['start'], 0.6 + 0.5 * 4.0)
        self.assertEqual(got['Set_ball']['bends'][0]['start'], 0.0)
        self.assertEqual(got['Set_banner']['shapes'][0]['prim'], 'cyl')
        np.testing.assert_allclose(got['Set_banner']['bends'][0]['wind'], [5, 0, 0], atol=1e-3)
        self.assertEqual(self.shot(script())['Set_ball']['bends'][0]['on'], ['Set_castle', 'sam'], 'nobody named him')
        self.assertNotIn('sam', self.shot(script(), cast=())['Set_cloth']['bends'][0]['on'], 'somebody who is not in the scene')

    def test_the_wind_moves_the_trees_and_nothing_else_of_the_place(self):
        for wind, moved in (({'mps': 5}, True), ({'mps': 0}, False), (None, False)):
            objs = [{'name': n, 'pos': [0, 0, 0], 'meta': {'surface': n}} for n in ('tree', 'rock')]
            BE.add({}, {'id': 's1'}, {'id': 'here', **({'wind': wind} if wind else {})}, objs, self.tmp, {}, None, lambda x, y: 0.0, 0.6, 4.0, say=lambda _: None)
            self.assertEqual(['sway' in o for o in objs], [moved, False], wind)

    def test_the_schema_knows_the_same_settings(self):
        defs = json.loads((STUDIO / 'schemas' / 'video_script.v1.json').read_text(encoding='utf-8'))['$defs']
        people, places, pieces = (defs[k]['properties'] for k in ('character', 'environment', 'set_piece'))
        for kind, keys in BE.KEYS.items():
            x = people['bends']['properties'].get(kind) or places.get(kind) or pieces.get(kind)
            self.assertEqual(set(x['properties']), keys, kind)

    def test_adding_does_not_change_the_script(self):
        d = script(); before = copy.deepcopy(d); self.shot(d)
        self.assertEqual(d, before)


if __name__ == '__main__':
    unittest.main()
