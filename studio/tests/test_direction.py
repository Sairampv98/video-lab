"""Spec direction (spec/direction/SPEC.md), batch 91: what the script asks for, happens.

D1  a scene with a focus or an aperture gets a renderer that can blur (forward_plus) without naming one; a script that forces
    "compatibility" is told that the blur will be lost, in the check and at the godot step; the fox shot asks for blur
D2  the checker refuses a focus_on that is not in the scene ("lampp", with "did you mean lamp") and a lens outside 8 to 300 mm
D3  the checker warns when a character stands, or walks to a spot, inside a solid set piece (the fox in the lamp); rooms, ponds,
    soft beds and a piece it bounces on are left out; a warning never stops the script; the desk's Script page shows both

The Script page is opened in headless Chrome (tests/desk_direction_page.mjs); skipped without Chrome.
Run: <venv python> -m unittest tests.test_direction
"""
import copy
import json
import os
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools'))
from test_pages import have_browser  # noqa: E402
import new_project as NP  # noqa: E402
import script3d as S3  # noqa: E402
import script_check as SC  # noqa: E402


class Args:
    renderer = None


class Direction(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.here = Path(self.t.name) / 'lamp_test'
        self.assertEqual(NP.main([str(self.here), '--title', 'Lamp test']), 0)
        d = json.loads((self.here / 'script.json').read_text(encoding='utf-8'))
        d['characters'].append({'id': 'fox', 'name': 'Fox', 'kind': 'quadruped', 'height_m': 0.5, 'look': 'a red fox'})
        d['props'].append({'id': 'lamp', 'name': 'Lamp', 'height_m': 1.2, 'look': 'an old street lamp'})
        d['environments'][0]['set_pieces'] = [{'id': 'lamp', 'at': [2.0, 1.0], 'prop': 'lamp', 'size_m': 0.6}]
        d['scenes'][0]['cast'].append({'id': 'fox', 'at': [-2.0, 1.0]})
        self.base = d

    def tearDown(self):
        self.t.cleanup()

    def script(self, change=None):
        d = copy.deepcopy(self.base)
        if change:
            change(d)
        p = self.here / 'script.json'
        p.write_text(json.dumps(d, indent=1), encoding='utf-8')
        return S3.Script(p)

    def cam(self, d):
        return d['scenes'][0]['camera']

    # ---------------------------------------------------------------- D1
    def test_d1_blur_gets_a_renderer_that_can_blur(self):
        s = self.script()
        self.assertEqual(S3.renderer_of(s, Args()), 'compatibility', 'no blur: the quick renderer stays')
        for k, v in (('f_stop', 2.0), ('focus_on', 'fox')):
            s = self.script(lambda d: self.cam(d).update({k: v}))
            self.assertEqual(s.errors, [])
            self.assertEqual(S3.renderer_of(s, Args()), 'forward_plus', k)
            self.assertEqual([n for n in s.notes if 'blur' in n], [])
        s = self.script(lambda d: (self.cam(d).update(shot='keys', keys=[
            {'t': 0, 'position': [0, -4, 1.5], 'target': [0, 0, 1], 'focus_m': 3.0}]), self.cam(d).pop('on')))
        self.assertEqual(S3.renderer_of(s, Args()), 'forward_plus', 'a focus distance on a camera key counts too')

    def test_d1_a_forced_renderer_that_cannot_blur_is_named(self):
        s = self.script(lambda d: (d.update(renderer='compatibility'), self.cam(d).update(f_stop=1.4)))
        self.assertEqual(s.errors, [], 'a warning, not a refusal')
        self.assertEqual(S3.renderer_of(s, Args()), 'compatibility', 'what the script forces is kept')
        self.assertTrue(any('scene s01 asks for background blur' in n and 'cannot blur' in n for n in s.notes), s.notes)
        r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'script3d.py'), 'check', str(self.here / 'script.json')],
                   capture_output=True, text=True, cwd=STUDIO)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('NOTE scene s01 asks for background blur', r.stdout)
        a = Args(); a.renderer = 'compatibility'                          # --renderer compatibility at the godot step
        s = self.script(lambda d: self.cam(d).update(f_stop=1.4))
        self.assertIn('cannot blur', SC.blur_note(s.d, S3.renderer_of(s, a)))
        self.assertIsNone(SC.blur_note(s.d, S3.renderer_of(s, Args())))

    def test_d1_the_fox_shot(self):
        s = S3.Script(STUDIO / 'projects' / 'proof_fox_shower' / 'script.json')
        self.assertEqual(SC.blur_scenes(s.d), ['f01', 'f02'])
        self.assertNotIn('renderer', s.d, 'the fox shot names no renderer')
        self.assertEqual(S3.renderer_of(s, Args()), 'forward_plus')

    # ---------------------------------------------------------------- D2
    def test_d2_focus_and_lens_that_cannot_be(self):
        s = self.script(lambda d: self.cam(d).update(focus_on='lampp'))
        self.assertTrue(any('focus on "lampp" is not in this scene; did you mean "lamp"?' in e for e in s.errors), s.errors)
        s = self.script(lambda d: self.cam(d).update(lens=900))
        self.assertTrue(any('a 900 mm lens cannot be used; it is from 8 to 300 mm' in e for e in s.errors), s.errors)
        s = self.script(lambda d: (self.cam(d).update(shot='keys', keys=[{'t': 0, 'position': [0, -4, 1.5], 'target': [0, 0, 1], 'lens': 4}]),
                                   self.cam(d).pop('on')))
        self.assertTrue(any('camera key 1: a 4 mm lens cannot be used' in e for e in s.errors), s.errors)
        for mm in (8, 300):
            self.assertEqual(self.script(lambda d: self.cam(d).update(lens=mm, focus_on='lamp')).errors, [], mm)

    # ---------------------------------------------------------------- D3
    def test_d3_a_character_inside_a_set_piece(self):
        s = self.script(lambda d: d['scenes'][0]['cast'][1].update(at=[2.1, 1.1]))
        self.assertEqual(s.errors, [], 'a warning never stops the script')
        self.assertTrue(any(n.startswith('scene s01: fox stands inside the set piece "lamp" (0.1 m from its middle; it is about 0.6 m across)')
                            for n in s.notes), s.notes)
        s = self.script(lambda d: d['scenes'][0]['cast'][1].update(move_to=[1.9, 0.9]))
        self.assertTrue(any('fox walks to a spot inside the set piece "lamp"' in n for n in s.notes), s.notes)
        self.assertFalse([n for n in self.script().notes if 'inside' in n], 'the fox two metres away is fine')
        s = self.script(lambda d: d['scenes'][0]['cast'][1].update(at=[2.5, 1.0]))
        self.assertFalse([n for n in s.notes if 'inside' in n], 'just outside the lamp (0.5 m from its middle, 0.3 m wide)')

        def rock(d):
            d['environments'][0]['set_pieces'].append({'id': 'boulder', 'at': [-5.0, 0.0], 'rock': 'granite'})
            d['scenes'][0]['cast'][1]['at'] = [-5.6, 0.3]
        self.assertTrue(any('"boulder"' in n and 'about 2.0 m across' in n for n in self.script(rock).notes), 'a rock is 2 m unless it says')

        for piece in ({'water': {'size_m': [3, 3], 'level_m': 0.03}}, {'room': {'width_m': 4, 'length_m': 5}},
                      {'sculta': 'x', 'soft': True, 'size_m': 2}):
            def other(d, piece=piece):
                d['environments'][0]['set_pieces'] = [dict({'id': 'spot', 'at': [-2.0, 1.0]}, **piece)]
            self.assertFalse([n for n in self.script(other).notes if 'inside' in n], piece)

        def bounce(d):
            d['environments'][0]['set_pieces'] = [{'id': 'bed', 'at': [-2.0, 1.0], 'sculta': 'x', 'size_m': 2}]
            d['scenes'][0]['contacts'] = [{'do': 'bounce', 'who': 'fox', 'on': 'bed', 'during': [0.2, 0.8]}]
        self.assertFalse([n for n in self.script(bounce).notes if 'inside' in n], 'a piece it bounces on')

    @unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
    def test_d3_on_the_desks_script_page(self):
        d = copy.deepcopy(self.base)
        d['scenes'][0]['cast'][1]['at'] = [2.1, 1.1]
        d['scenes'][0]['camera'].update(f_stop=1.4)
        d['renderer'] = 'compatibility'
        (self.here / 'script.json').write_text(json.dumps(d, indent=1), encoding='utf-8')
        job = json.loads((self.here / 'job.json').read_text(encoding='utf-8'))
        job['out'] = (self.here / 'out').as_posix()
        NP.write_job(self.here / 'job.json', job)
        srv = sp.Popen([sys.executable, '-I', str(STUDIO / 'tools' / 'review_desk.py'), str(self.here / 'job.json'), '--port', '0', '--no-window'],
                       stdout=sp.PIPE, stderr=sp.STDOUT, text=True, env=dict(os.environ, REVIEW_DESK_DRYRUN='1'))
        try:
            line = srv.stdout.readline()
            self.assertIn('http://127.0.0.1:', line, line)
            url = line.split(': ', 1)[1].strip()
            shots = os.environ.get('DIRECTION_PICTURES') or self.t.name
            r = sp.run(['node', str(HERE / 'desk_direction_page.mjs'), url, shots], capture_output=True, text=True, cwd=STUDIO, timeout=600)
        finally:
            srv.terminate(); srv.wait(20)
        got = next((json.loads(x[5:]) for x in r.stdout.splitlines() if x.startswith('DESK ')), None)
        self.assertIsNotNone(got, r.stdout[-800:] + r.stderr[-800:])
        self.assertEqual(got['errors'], [])
        self.assertIn('No problems', got['problems'])
        self.assertIn('2 warnings', got['notes'])
        self.assertIn('fox stands inside the set piece "lamp"', got['notes'])
        self.assertIn('cannot blur', got['notes'])


if __name__ == '__main__':
    unittest.main()
