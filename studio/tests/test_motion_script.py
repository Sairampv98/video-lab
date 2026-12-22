"""Movements as text (tools/motion_script.py). Needs no downloaded files."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import clip_source as CS       # noqa: E402
import motion_script as M      # noqa: E402

LICENSED = {'format': M.FORMAT, 'name': 'secret', 'about': 'x', 'rig': 'mixamo', 'licence': M.LICENCE['mixamo'], 'length_s': 1, 'loops': False,
            'hips': [[0, 0, 0, 0]], 'joints': {}}


def changed(base, *changes):
    return M.motion({'format': M.FORMAT, 'name': 'x', 'from': base, 'changes': list(changes)})


def angle(m):
    return np.degrees(np.arccos(np.clip((np.trace(m, axis1=1, axis2=2) - 1) / 2, -1, 1)))


class Scripts(unittest.TestCase):
    def test_every_script_in_the_repo_is_valid_free_and_listed(self):
        known = set(json.loads((STUDIO / 'schemas' / 'motion_script.v1.json').read_text(encoding='utf-8'))['properties'])
        files = sorted(M.repo_dir().glob('*.json'))
        self.assertGreater(len(files), 249)
        self.assertEqual(set(M.index(M.repo_dir())), {f.stem for f in files})
        for f in files:
            d = json.loads(f.read_text(encoding='utf-8'))
            self.assertEqual(set(d) - known, set(), f.name)
            self.assertTrue(d.get('changes') if 'from' in d else {'rig', 'length_s', 'loops', 'hips', 'joints', 'licence'} <= set(d), f.name)
            for track in [d['hips'], *d['joints'].values()] if 'joints' in d else []:
                self.assertTrue(all(len(k) == 4 for k in track) and all(a[0] < b[0] for a, b in zip(track, track[1:])), f.name)
            self.assertEqual(d['name'], f.stem)
            self.assertEqual(M.resolve(d)[0]['rig'], 'mesh2motion', f.name)

    def test_the_changed_ones_can_all_be_made(self):
        for f in M.repo_dir().glob('*.json'):
            if json.loads(f.read_text(encoding='utf-8')).get('from'):
                m = M.motion(f.stem)
                self.assertTrue(all(np.isfinite(p).all() for _, p in m.world().values()), f.stem)

    def test_read_back_gives_the_same_clip(self):
        m = M.motion('walk')
        w = m.world()
        names = {o: n for o, n, _ in M.joints('mesh2motion')}
        rest = {names[j]: v for j, v in m.rest().items()}
        d = M.to_script(M.frames_at({names[j]: v for j, v in w.items()}, m.seconds), rest, 'mesh2motion', 'again', m.seconds)
        self.assertTrue(d['loops'])
        again = M.Motion(d).world()
        self.assertLess(max(np.linalg.norm(again[j][1] - w[j][1], axis=1).max() for j in w), 0.04)

    def test_changes(self):
        base = M.motion('walk')
        self.assertAlmostEqual(changed('walk', {'pace': 2}).seconds, base.seconds / 2, places=3)
        self.assertAlmostEqual(changed('walk', {'repeat': 3}).seconds, base.seconds * 3, places=3)
        reach = lambda m: np.ptp(m.world()['foot_l'][1][:, 0])
        self.assertLess(reach(changed('walk', {'stride': 0.6})), 0.75 * reach(base))
        twice = changed('walk', {'mirror': True}, {'mirror': True})
        self.assertLess(np.abs(twice.turn['arm_l'] - base.turn['arm_l']).max(), 1e-6)
        for bad in ({'pace': 9}, {'turn': 'wing', 'by': [1, 0, 0]}, {'spin': 1}, {'pace': 1, 'stride': 1}, {'trim': [0.5, 0.2]}):
            with self.assertRaises(ValueError):
                changed('walk', bad)

    def test_the_head_shakes_both_ways_and_ends_where_it_began(self):
        a, b = M.motion('idle_shake_head'), M.motion('idle_subtle')
        off = M.to_vec(a.turn['head'] @ np.swapaxes(b.turn['head'], 1, 2))[:, 1]
        self.assertGreater(off.max(), 20)
        self.assertLess(off.min(), -20)
        self.assertLess(abs(off[-1]) + abs(off[0]), 0.5)

    def test_a_borrowed_wave_leaves_the_legs_alone(self):
        a, b = M.motion('walk_waving'), changed('walk_relaxed', {'repeat': 4})
        self.assertLess(angle(np.swapaxes(a.turn['shin_l'], 1, 2) @ b.turn['shin_l']).max(), 0.1)
        self.assertGreater(angle(np.swapaxes(a.turn['forearm_r'], 1, 2) @ b.turn['forearm_r']).max(), 30)


class Licences(unittest.TestCase):
    def test_licensed_scripts_stay_out_of_git(self):
        with self.assertRaises(ValueError):
            M.save(LICENSED, M.repo_dir())
        self.assertFalse((M.repo_dir() / 'secret.json').exists())
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):
                (Path(t) / '.git').mkdir()
                M.save(LICENSED, Path(t) / 'a')

    def test_the_source_follows_a_licensed_script(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, {'MOTION_SCRIPTS': t}):
            M.save(LICENSED, Path(t) / 'mixamo')
            self.assertEqual(M.load('mixamo/secret')['name'], 'secret')
        self.assertEqual(CS.used({'a': M.clip_name('mixamo/secret', 'mixamo')}, [[0, 'a']]), ['mixamo'])
        self.assertEqual(CS.used({'a': M.clip_name('walk', 'mesh2motion')}, [[0, 'a']]), ['mesh2motion'])


class InAScript(unittest.TestCase):
    def test_check_names_a_wrong_script(self):
        d = {'characters': [{'id': 'p'}], 'scenes': [{'id': 's', 'cast': [{'id': 'p', 'actions': [{'do': 'walk_brisq', 'from': 'script'}]}]}]}
        self.assertIn('walk_brisk', CS.problems(d)[0])
        d['scenes'][0]['cast'][0]['actions'][0]['do'] = 'walk_brisk'
        self.assertEqual(CS.problems(d), [])


if __name__ == '__main__':
    unittest.main()
