"""Cloud batch 32: story seeds for `script3d.py new` (templates/story_seeds.json, tools/new_project.py).

- About ten outlines, each with a hook, a turn, an end, and scenes with a place and an action; written for video-lab.
- `script3d.py new FOLDER --seed NAME` writes a script that `script3d.py check` accepts, for every seed: its characters and
  places, one scene for each outline scene, the hook in the first scene's beat and the end in the last's.
- An unknown seed is named in a plain sentence with the list.
- The desk's New video form offers the list and makes a project from the one picked (headless Chrome).

Run: <venv python> -m unittest tests.test_story_seeds
"""
import json, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))
from test_pages import have_browser  # noqa: E402
from test_start_desk import start, stop  # noqa: E402

SEEDS = json.loads((STUDIO / 'templates' / 'story_seeds.json').read_text(encoding='utf-8'))['seeds']


def s3d(*a):
    r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'script3d.py'), *map(str, a)], capture_output=True, text=True,
               cwd=STUDIO, timeout=300)
    return r.returncode, r.stdout + r.stderr


class Seeds(unittest.TestCase):
    def test_the_outlines(self):
        self.assertGreaterEqual(len(SEEDS), 9)
        self.assertEqual(len({s['id'] for s in SEEDS}), len(SEEDS))
        for s in SEEDS:
            for k in ('name', 'hook', 'turn', 'end'):
                self.assertTrue(s[k].strip(), (s['id'], k))
            places = {p['id'] for p in s['places']}
            for sc in s['scenes']:
                self.assertIn(sc['place'], places)
                self.assertTrue(sc['action'].strip())

    def test_each_seed_makes_a_script_that_checks(self):
        with tempfile.TemporaryDirectory() as t:
            for s in SEEDS:
                rc, log = s3d('new', Path(t) / s['id'], '--seed', s['id'])
                self.assertEqual(rc, 0, f'{s["id"]}: {log[-600:]}')
                rc, log = s3d('check', Path(t) / s['id'] / 'script.json', '--out', Path(t) / ('o_' + s['id']))
                self.assertEqual(rc, 0, f'{s["id"]}: {log[-600:]}')
                d = json.loads((Path(t) / s['id'] / 'script.json').read_text(encoding='utf-8'))
                self.assertEqual(d['title'], s['name'])
                self.assertEqual(len(d['scenes']), len(s['scenes']))
                self.assertIn(s['hook'], d['scenes'][0]['beat'])
                self.assertIn(s['end'], d['scenes'][-1]['beat'])
                self.assertTrue((Path(t) / s['id'] / 'job.json').exists())

    def test_an_unknown_seed(self):
        with tempfile.TemporaryDirectory() as t:
            rc, log = s3d('new', Path(t) / 'x', '--seed', 'no_such_story')
        self.assertEqual(rc, 2)
        self.assertIn('there is no story outline "no_such_story"', log)
        self.assertIn('chase', log)


@unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
class OnTheDesk(unittest.TestCase):
    def test_the_form_offers_the_list(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            p, url, log = start(t)
            try:
                self.assertIsNotNone(url, log)
                r = sp.run(['node', str(HERE / 'desk_seed_page.mjs'), url, 'rescue'], capture_output=True, text=True, cwd=STUDIO, timeout=600)
            finally:
                stop(p)
            got = next((json.loads(x[5:]) for x in r.stdout.splitlines() if x.startswith('DESK ')), None)
            self.assertIsNotNone(got, r.stdout[-800:] + r.stderr[-800:])
            self.assertEqual(got['errors'], [])
            self.assertEqual([o[0] for o in got['options'][1:]], [s['id'] for s in SEEDS])
            self.assertEqual(got['title'], 'The rescue')
            self.assertIn('goat', got['hook'])
            d = json.loads((t / 'projects' / 'the_rescue' / 'script.json').read_text(encoding='utf-8'))
            self.assertEqual([c['id'] for c in d['characters']], ['lumi', 'kid'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
