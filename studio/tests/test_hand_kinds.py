"""Batch 79: a hand for every kind of character that has hands. One kit with presets; other meshes only for other numbers of fingers
(3, 4, 6, from assets/hands/make_fingers.py); one hand for every arm that ends in a hand bone. Uses the made-up person of
test_hand_mesh (two arms or four), so it needs neither sheet3d nor Godot.

Run: <venv python> -I tests/test_hand_kinds.py
"""
import copy, re, sys, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
sys.path.insert(0, str(HERE))
import hand_mesh as hm  # noqa: E402
import rig_clips as rc  # noqa: E402
import test_hand_mesh as TH  # noqa: E402
from test_hand_kit import whole  # noqa: E402

QUIET = dict(log=lambda *a: None)
KINDS = STUDIO.parent / 'docs' / 'research' / '2026-12-28-laptop' / 'HANDS_79.md'


def boundary_loops(T):
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    s = {tuple(x) for x in e}
    return sum((b, a) not in s for a, b in e)


def joints_used(doc, binc, s):
    m = next(m for m in doc['meshes'] if m['name'] == f'hand_{s}')
    at = m['primitives'][0]['attributes']
    J = rc.accessor(doc, binc, at['JOINTS_0']).astype(int)
    W = rc.accessor(doc, binc, at['WEIGHTS_0']).astype(float)
    names = [doc['nodes'][j]['name'] for j in doc['skins'][0]['joints']]
    return {names[j] for j in np.unique(J[W > .01])}


class Presets(unittest.TestCase):
    def test_every_preset_is_whole_open_and_as_a_fist(self):
        base = whole(hm.numbers())
        for name in hm.PRESETS:
            with self.subTest(preset=name):
                self.assertEqual(hm.problems({'preset': name}), [])
                got = whole(hm.numbers(name))
                for p in ('rest', 'fist'):
                    self.assertLessEqual(got[p][0], base[p][0] * 1.35 + .05, p)
                    self.assertLessEqual(len(got[p][1]), len(base[p][1]) + 1, f'{p}: joints out of the skin {got[p][1]}')
        hm.use(5)

    def test_presets_differ(self):
        P = {n: hm.kit_hand(hm.numbers(n), 2000)['P'] for n in ('man', 'child', 'old', 'heavy', 'elf', 'dwarf')}
        for a in P:
            for b in P:
                if a < b and len(P[a]) == len(P[b]):
                    self.assertGreater(np.abs(P[a] - P[b]).max(), .002, (a, b))

    def test_android_grooves_at_the_joints(self):
        a = hm.hand(hm.numbers('android'), 2000)['map']
        b = hm.hand(hm.numbers('android', joint_lines=0), 2000)['map']
        self.assertGreater(np.abs(np.asarray(a, float) - np.asarray(b, float)).mean(), .05)


class Fingers(unittest.TestCase):
    def test_the_meshes(self):
        """3, 4 and 6 fingers: the palm is closed (the only open edge is where the kit is cut above the wrist), the fingers left out
        have no skin, the sixth has its three bones and its movements"""
        hm.use(5)
        five = boundary_loops(hm.kit()['full_tris'])
        for n, gone, extra in ((4, ['ring'], False), (3, ['ring', 'pinky'], False), (6, [], True)):
            with self.subTest(fingers=n):
                hm.use(n)
                K = hm.kit()
                self.assertEqual(boundary_loops(K['full_tris']), five)
                names = list(K['bone_names'])
                F = hm.smooth_web(K['full_joints'], K['full_weights'], K['full_tris'], len(K['full_smooth']))
                for f in gone:
                    self.assertEqual(F[:, names.index(f'{f}_01_r')].max(), 0)
                    self.assertIn(f'{f}_01_r', K['missing'])
                if extra:
                    self.assertEqual(names[-3:], ['extra_01_r', 'extra_02_r', 'extra_03_r'])
                    self.assertGreater((F[:, -3:].sum(1) > .5).sum(), 1000)
                    self.assertEqual(K['clip_local'].shape[2], 18)
                for size in (2000, 8000):
                    self.assertGreater(len(K[f'lod{size}_tris']), size * .9)
                got = whole(hm.numbers(fingers=n))
                self.assertLessEqual(len(got['fist'][1]), 2, got['fist'][1])
        hm.use(5)

    def test_four_fingers_on_a_person(self):
        doc, binc = TH.person()
        done = hm.put(doc, binc, hm.numbers(fingers=4), 'game', **QUIET)
        self.assertEqual(sorted(done), ['l', 'r'])
        for s in 'lr':
            used = joints_used(doc, binc, s)
            self.assertFalse(any(n.startswith('ring_') for n in used), used)
            self.assertIn(f'pinky_1_{s}', used)
        ring = {j for j, n in enumerate(doc['nodes']) if n.get('name', '').startswith('ring_')}
        for a in doc['animations']:
            self.assertFalse(any(c['target']['node'] in ring for c in a['channels']), a['name'])
            self.assertEqual(len(a['channels']), 24)

    def test_six_fingers_on_a_person(self):
        doc, binc = TH.person()
        hm.put(doc, binc, hm.numbers(fingers=6), 'game', **QUIET)
        names = [n.get('name') for n in doc['nodes']]
        for s in 'lr':
            ids = [names.index(f'extra_{i}_{s}') for i in (1, 2, 3)]
            self.assertIn(ids[0], doc['nodes'][names.index(f'hand_{s}')]['children'])
            self.assertIn(f'extra_1_{s}', joints_used(doc, binc, s))
        sk = doc['skins'][0]
        self.assertEqual(doc['accessors'][sk['inverseBindMatrices']]['count'], len(sk['joints']))
        rig = rc.Rig(doc)
        ibm = rc.accessor(doc, binc, sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        for k, j in enumerate(sk['joints']):
            np.testing.assert_allclose(np.linalg.inv(ibm[k]), rig.world[j], atol=1e-4)
        self.assertEqual(len(doc['animations'][0]['channels']), 36)
        hands = rc.find_hands(rig)
        self.assertEqual(len(hands['r']['chains']['extra']), 3)          # the film's fist curls it too

    def test_four_arms_get_four_hands(self):
        doc, binc = TH.person(TH.FOUR_ARMS)
        done = hm.put(doc, binc, {'l': hm.numbers('woman'), 'r': hm.numbers('woman')}, 'game', **QUIET)
        self.assertEqual(sorted(done), ['l', 'l2', 'r', 'r2'])
        for s in done:
            self.assertGreater(done[s]['triangles'], 1400)
            self.assertIn(f'index_3_{s}', joints_used(doc, binc, s))
        self.assertAlmostEqual(done['r2']['scale'], done['r']['scale'], 6)
        self.assertEqual(sorted(rc.find_hands(rc.Rig(doc))), ['l', 'l2', 'r', 'r2'])
        # the lower left hand is a left hand: its thumb is on the other side from the lower right one's
        P = {s: TH.rc.accessor(doc, binc, next(m for m in doc['meshes'] if m['name'] == f'hand_{s}')['primitives'][0]['attributes']['POSITION'])
             for s in ('l2', 'r2')}
        self.assertLess(P['l2'][:, 2].mean(), 0)
        self.assertGreater(P['r2'][:, 2].mean(), 0)


class Table(unittest.TestCase):
    def test_every_kind_has_an_answer(self):
        """the table says for every one of the 24 kinds of docs/CONCEPT_ART_TAXONOMY.md: kit, sheet3d's own, or missing"""
        tax = (STUDIO.parent / 'docs' / 'CONCEPT_ART_TAXONOMY.md').read_text(encoding='utf-8')
        part = tax.split('## Characters and creatures (24)')[1].split('###')[0]
        kinds = [r.split('|')[1].strip() for r in part.splitlines() if r.startswith('| ') and not r.startswith('| Kind') and '---' not in r]
        self.assertEqual(len(kinds), 24)
        text = KINDS.read_text(encoding='utf-8')
        rows = {r.split('|')[1].strip(): r for r in text.splitlines() if r.startswith('| ')}
        for k in kinds:
            self.assertIn(k, rows, k)
            self.assertTrue(re.search(r'\| (kit|sheet3d\'s own|missing)', rows[k]), rows[k])
            for preset in re.findall(r'`([a-z_]+)`', rows[k]):
                if preset not in ('fingers',):
                    self.assertIn(preset, hm.PRESETS, (k, preset))


if __name__ == '__main__':
    unittest.main()
