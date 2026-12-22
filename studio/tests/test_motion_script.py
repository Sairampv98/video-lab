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
import retarget_clips as R      # noqa: E402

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


class Styles(unittest.TestCase):
    def test_every_style_goes_on_a_walk_a_pose_and_a_fall(self):
        for s in M.styles():
            for base in ('walk', 'sleeping', 'death_a'):
                w = M.motion(f'{base}+{s}').world()
                self.assertTrue(all(np.isfinite(p).all() for _, p in w.values()), f'{base}+{s}')

    def test_a_styled_walk_still_repeats(self):
        for base in ('walk', 'jog', 'sprint'):
            for s in M.styles():
                m = M.motion(f'{base}+{s}')
                self.assertTrue(m.loops)
                self.assertLess(max(np.linalg.norm(p[0] - p[-1]) for _, p in m.world().values()), 0.04 * m.tall, f'{base}+{s}')

    def test_tired_bends_who_stands_and_not_who_lies(self):
        lean = lambda n: angle(np.swapaxes(M.motion(n + '+tired').turn['head'], 1, 2)[:1] @ M.motion(n).turn['head'][:1])[0]
        self.assertGreater(lean('idle_subtle'), 10)
        self.assertLess(lean('sleeping'), 1)

    def test_stride_only_changes_walks(self):
        self.assertTrue(M.motion('walk').steps())
        self.assertFalse(M.motion('sitting_idle').steps())

    def test_two_styles_and_names(self):
        self.assertEqual(M.load('walk+old+waving')['name'], 'walk__old__waving')
        self.assertNotEqual(M.clip_name('walk+tired', 'mesh2motion'), M.clip_name('walk_tired', 'mesh2motion'))
        self.assertIn('no style "tirred"', CS.no_script('walk+tirred'))
        self.assertIn('too short', CS.no_script('dodge_left+looking_around'))
        self.assertIsNone(CS.no_script('walk+tired'))
        d = {'characters': [{'id': 'p', 'animation': {'from': 'script', 'style': 'tirred'}}], 'scenes': []}
        self.assertIn('tirred', CS.problems(d)[0])


class Planting(unittest.TestCase):
    def test_a_step_across_the_end_of_the_loop(self):
        """both feet swing low in the last three frames: the search for the foot that lands next once looked one frame too early"""
        n = 20
        feet = []
        for back in (range(0, 9), range(7, 16)):
            go = np.array([-0.05 if t in back else 0.05 * 9 / 11 for t in range(n)])
            x = np.concatenate([[0], np.cumsum(go)])
            feet.append({'goal': np.stack([x, 0 * x, 0 * x], 1), 'up': np.zeros(n + 1), 'low': 0.01})
        self.assertGreater(R.stride(feet, 1.0), 0)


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


    def test_a_gesture_that_is_cut_off_is_reported(self):
        self.assertTrue(M.is_gesture('walk+old+waving'))
        self.assertFalse(M.is_gesture('walk+old'))
        act, said = {'do': 'idle_subtle+waving', 'from': 'script', 'during': [0.2, 0.4]}, []
        info = {'clips': {'actions': {CS.key_of(act): {'clip': 'm2m_scr_x', 'loops': True, 'needs_s': 5.0}}}}
        CS.place([[0, 'idle']], {'id': 'p', 'actions': [act]}, info, 10, 0, 10, said.append)
        self.assertIn('cut off', said[0])
        CS.place([[0, 'idle']], {'id': 'p', 'actions': [{**act, 'during': [0.2, 0.8]}]}, info, 10, 0, 10, said.append)
        self.assertEqual(len(said), 1)

    def test_a_style_does_not_turn_a_walk_into_a_run(self):
        import script3d
        c = {'id': 'p', 'at': [0, 0], 'move_to': [3, 0], 'move': [0, 1]}
        info = {'clips': {'walk_speeds_mps': {'walk': 0.4, 'jog': 1.5}}}
        takes = lambda: {n for _, n in script3d.clip_keys(c, info, 4, 0, 4)}
        self.assertIn('jog', takes())
        info['clips']['walk_pick_mps'] = {'walk': 0.7, 'jog': 2.3}
        self.assertIn('walk', takes())
        self.assertNotIn('jog', takes())


if __name__ == '__main__':
    unittest.main()
