"""Cloud batch 14: the desk's Set up page (tools/review_desk.py and desk.html), drawn from tools/setup_check.py --json.

A desk is started on a tiny job with Godot pointing at a file that is not there and Audacity at nowhere:
- the Godot row is red ("missing, needed") with its next step; needed things come first;
- the missing Audacity is optional: grey, not red, so it doesn't look like a fault;
- after the Godot file appears, "Check again" shows Godot as found.

Needs Chrome, node and puppeteer-core (skipped without).
Run: <venv python> -m unittest tests.test_desk_setup
"""
import json, os, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))
from test_pages import have_browser  # noqa: E402

RED = 'rgb(255, 93, 93)'


@unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
class DeskSetup(unittest.TestCase):
    def test_set_up_page(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            job = {'format': 'pipeline_job.v1', 'name': 'tiny', 'title': 'Tiny', 'out': (d / 'out').as_posix(),
                   'stages': [{'id': 'check', 'tool': 'python', 'cmd': ['{py}', '-c', 'print(1)'], 'outputs': []}]}
            (d / 'job.json').write_text(json.dumps(job), encoding='utf-8')
            godot = d / 'godot'
            env = dict(os.environ, GODOT=str(godot), AUDACITY=(d / 'nowhere' / 'audacity').as_posix(), REVIEW_DESK_DRYRUN='1')
            srv = sp.Popen([sys.executable, '-I', str(STUDIO / 'tools' / 'review_desk.py'), str(d / 'job.json'), '--port', '0',
                            '--no-window'], stdout=sp.PIPE, stderr=sp.STDOUT, text=True, env=env)
            try:
                line = srv.stdout.readline()
                self.assertIn('http://127.0.0.1:', line, line)
                url = line.split(': ', 1)[1].strip()
                r = sp.run(['node', str(HERE / 'desk_setup_page.mjs'), url, str(godot)], capture_output=True, text=True,
                           cwd=STUDIO, timeout=400)
            finally:
                srv.terminate(); srv.wait(20)
            got = next((json.loads(x[5:]) for x in r.stdout.splitlines() if x.startswith('DESK ')), None)
            self.assertIsNotNone(got, r.stdout[-800:] + r.stderr[-800:])
            self.assertEqual(got['errors'], [])
            before = {x['id']: x for x in got['before']}
            self.assertEqual(before['godot']['state'], 'missing')
            self.assertEqual(before['godot']['colour'], RED)
            self.assertTrue(before['godot']['next'].strip())
            self.assertIn('Godot', got['head'])
            self.assertEqual(before['audacity']['state'], 'optional')
            self.assertNotEqual(before['audacity']['colour'], RED)
            order = [x['state'] for x in got['before']]
            self.assertLess(max(i for i, x in enumerate(got['before']) if x['id'] == 'godot'),
                            min(i for i, x in enumerate(got['before']) if x['id'] == 'audacity'))
            self.assertNotIn('missing', order[order.index('optional'):])           # needed things first
            after = {x['id']: x for x in got['after']}
            self.assertEqual(after['godot']['state'], 'found')


if __name__ == '__main__':
    unittest.main(verbosity=2)
