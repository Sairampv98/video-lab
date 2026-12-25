"""Cloud batch 23: the "what makes a shot look made by a computer" list (.claude/skills/film/looks_fake.md).

- The list has its six groups in order (light, contact, scale, material, camera, effects) and the three habits (shrink it, turn it
  grey, flip it), and the film skill names it in its step for the six stills.
- The review desk shows it on every stage page: the desk serves it, and a stage page lists its six groups (headless Chrome).

Run: <venv python> -m unittest tests.test_looks_fake
"""
import json, re, subprocess as sp, sys, tempfile, unittest, os
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
REPO = STUDIO.parent
sys.path.insert(0, str(HERE))
from test_pages import have_browser  # noqa: E402

LIST = REPO / '.claude' / 'skills' / 'film' / 'looks_fake.md'
GROUPS = ['Light', 'Contact', 'Scale', 'Material', 'Camera', 'Effects']


class TheList(unittest.TestCase):
    def test_groups_in_order_and_habits(self):
        text = LIST.read_text(encoding='utf-8')
        heads = [re.sub(r'^\d+\.\s*', '', h) for h in re.findall(r'^## (.+)$', text, re.M)]
        self.assertEqual(heads[:6], GROUPS)
        habits = text.split('## Three habits')[1].lower()
        for word in ('shrink', 'grey', 'flip'):
            self.assertIn(word, habits)

    def test_the_skill_names_it(self):
        skill = (REPO / '.claude' / 'skills' / 'film' / 'SKILL.md').read_text(encoding='utf-8')
        six = skill.split('## 4. Six stills')[1].split('## 5.')[0]
        self.assertIn('looks_fake.md', six)


@unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
class OnTheDesk(unittest.TestCase):
    def test_a_stage_page_shows_it(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            job = {'format': 'pipeline_job.v1', 'name': 'tiny', 'title': 'Tiny', 'out': (d / 'out').as_posix(),
                   'stages': [{'id': 'check', 'tool': 'python', 'cmd': ['{py}', '-c', 'print(1)'], 'outputs': []}]}
            (d / 'job.json').write_text(json.dumps(job), encoding='utf-8')
            srv = sp.Popen([sys.executable, '-I', str(STUDIO / 'tools' / 'review_desk.py'), str(d / 'job.json'), '--port', '0', '--no-window'],
                           stdout=sp.PIPE, stderr=sp.STDOUT, text=True, env=dict(os.environ, REVIEW_DESK_DRYRUN='1'))
            try:
                url = srv.stdout.readline().split(': ', 1)[1].strip()
                r = sp.run(['node', str(HERE / 'desk_fake_page.mjs'), url], capture_output=True, text=True, cwd=STUDIO, timeout=240)
            finally:
                srv.terminate(); srv.wait(20); srv.stdout.close()
        got = next((json.loads(x[5:]) for x in r.stdout.splitlines() if x.startswith('DESK ')), None)
        self.assertIsNotNone(got, r.stdout[-600:] + r.stderr[-600:])
        self.assertEqual(got['errors'], [])
        self.assertIn('made by a computer', got['summary'])
        self.assertEqual([re.sub(r'^\d+\.\s*', '', h) for h in got['headings']][:6], GROUPS)


if __name__ == '__main__':
    unittest.main(verbosity=2)
