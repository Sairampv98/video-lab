"""Spec desk-safe (spec/desk-safe/SPEC.md), batch 84: the desk never destroys work and never hides a problem.

K1  saving a page keeps every field that the page does not show: a script with every schema field filled, one field changed
    on each page that saves, the real Save pressed: only that field differs
K2  a dialogue list is never shown or saved as plain text: its box is locked and says why
K3  "camera frames" keeps props and set pieces that the camera shows, and offers them too
K7  an error on a save is shown in words and the desk goes on: caption time "abc", then a right time saves
K8  a page that loads late never draws over another page: every menu entry, then at once Set up or Script

The pages are opened in headless Chrome (tests/desk_safe_page.mjs); skipped without Chrome, node and puppeteer-core.
Run: <venv python> -m unittest tests.test_desk_safe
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
from full_script import differences, full_script  # noqa: E402
from test_pages import have_browser  # noqa: E402
import new_project as NP  # noqa: E402
import review_desk as D  # noqa: E402

# what each page's one change may change in script.json: nothing else
CHANGED = {
    'script_title': {'title'},
    'choices_pacing': {'hold_s'},
    'choices_voice': {'voices.Narrator', 'voice'},
    'models_words': {'characters.0.model_prompt'},
    'moves_source': {'characters.0.animation.body'},
    'moves_actions': {'scenes.0.cast.0.actions.0.during'},
    'moves_contacts': {'scenes.0.contacts.0.times'},
    'bends_character': {'characters.0.bends.cape.length_m'},
    'bends_place': {'environments.0.wind.mps'},
}


def project(folder):
    here = Path(folder) / 'full'
    assert NP.main([str(here), '--title', 'Every field']) == 0
    job = json.loads((here / 'job.json').read_text())
    job['out'] = (here / 'out').as_posix()
    NP.write_job(here / 'job.json', job)
    full = full_script()
    (here / 'script.json').write_text(json.dumps(full, indent=1) + '\n', encoding='utf-8')
    out = here / 'out'; out.mkdir(exist_ok=True)
    (out / 'captions.generated.json').write_text(json.dumps({'made_from': 'x', 'cues': [
        {'start': 0.0, 'end': 1.0, 'text': 'It begins.'}, {'start': 1.2, 'end': 2.0, 'text': 'Here I am.'}]}), encoding='utf-8')
    return here, full


def run_pages(here, cases):
    env = dict(os.environ, REVIEW_DESK_DRYRUN='1')
    srv = sp.Popen([sys.executable, '-I', str(STUDIO / 'tools' / 'review_desk.py'), str(here / 'job.json'), '--port', '0', '--no-window'],
                   stdout=sp.PIPE, stderr=sp.STDOUT, text=True, env=env)
    try:
        line = srv.stdout.readline()
        assert 'http://127.0.0.1:' in line, line
        url = line.split(': ', 1)[1].strip()
        spec = here / 'cases.json'
        spec.write_text(json.dumps({'script': (here / 'script.json').as_posix(), 'cases': cases}), encoding='utf-8')
        r = sp.run(['node', str(HERE / 'desk_safe_page.mjs'), url, str(spec)], capture_output=True, text=True, cwd=STUDIO, timeout=900)
        alive = srv.poll() is None
    finally:
        srv.terminate(); srv.wait(20)
    got = next((json.loads(x[5:]) for x in r.stdout.splitlines() if x.startswith('DESK ')), None)
    assert got is not None, r.stdout[-1500:] + r.stderr[-1500:]
    got['alive'] = alive
    return got


@unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keep = tempfile.TemporaryDirectory()
        cls.here, cls.full = project(cls.keep.name)
        cam = copy.deepcopy(cls.full)
        cam['scenes'][0]['camera']['on'] = ['cup', 'pond']
        cases = [{'name': n, 'script': cls.full} for n in CHANGED] + [{'name': 'script_camera', 'script': cam},
                                                                      {'name': 'captions_wrong_time', 'script': cls.full},
                                                                      {'name': 'pages_in_a_hurry', 'script': cls.full}]
        cls.got = run_pages(cls.here, cases)

    @classmethod
    def tearDownClass(cls):
        cls.keep.cleanup()

    def case(self, name):
        c = self.got['cases'][name]
        self.assertNotIn('error', c, c.get('error'))
        return c

    def test_k1_each_page_keeps_what_it_does_not_show(self):
        for name, allowed in CHANGED.items():
            with self.subTest(page=name):
                c = self.case(name)
                if c.get('skipped'):
                    self.skipTest(c['skipped'])
                self.assertEqual(c['answer']['status'], 200, c['answer'])
                diff = set(differences(self.full, c['after']))
                self.assertTrue(diff, f'{name}: the change was not saved')
                extra = {x for x in diff if not any(x == a or x.startswith(a + '.') for a in allowed)}
                self.assertEqual(extra, set(), f'{name} changed more than its one field')

    def test_k2_dialogue_is_kept_and_its_box_is_locked(self):
        c = self.case('script_title')
        self.assertEqual(c['after']['scenes'][0]['vo'], self.full['scenes'][0]['vo'])
        self.assertTrue(c['vo_box']['disabled'], c['vo_box'])
        self.assertNotIn('[object Object]', c['vo_box']['text'])
        self.assertIn('dialogue', c['vo_box']['why'])

    def test_k3_camera_frames_keeps_and_offers_props_and_set_pieces(self):
        c = self.case('script_camera')
        self.assertEqual(c['answer']['status'], 200)
        self.assertEqual(sorted(c['after']['scenes'][0]['camera']['on']), ['cup', 'hero', 'pond'])
        for x in ('hero', 'cup', 'pond'):
            self.assertIn(x, c['offered'])

    def test_k7_a_wrong_caption_time_is_said_and_the_next_save_works(self):
        c = self.case('captions_wrong_time')
        self.assertTrue(self.got['alive'], 'the desk stopped')
        self.assertNotEqual(c['first'].get('status'), 200, c['first'])
        self.assertTrue(any('caption 1' in t for t in c['toasts_first']), c['toasts_first'])
        self.assertEqual(c['second']['status'], 200, c['second'])
        mine = json.loads((self.here / 'captions_edit.json').read_text())
        self.assertAlmostEqual(mine['cues'][0]['start'], 0.1)

    def test_k8_a_late_page_never_draws_over_another(self):
        c = self.case('pages_in_a_hurry')
        self.assertGreaterEqual(c['tried'], 8)
        self.assertEqual(c['wrong'], [])

    def test_no_errors_on_the_pages(self):
        self.assertEqual(self.got['errors'], [])


class Server(unittest.TestCase):
    """K7 without a browser: an error of any kind on a save comes back in words"""
    def test_an_unexpected_error_comes_back_in_words(self):
        with tempfile.TemporaryDirectory() as t:
            here, _ = project(t)
            desk = D.Desk(here / 'job.json')
            with self.assertRaises(ValueError) as e:
                desk.captions_save([{'start': None, 'end': 1, 'text': 'x'}])
            self.assertIn('caption 1', str(e.exception))
            self.assertIn('start', str(e.exception))


if __name__ == '__main__':
    unittest.main(verbosity=2)
