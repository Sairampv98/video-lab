"""Spec desk-script (spec/desk-script/SPEC.md), batch 87: dialogue in the Script form.

S1  a scene has a narrator text or lines (speaker, text, voice, speed); lines are added, removed and moved: built in the desk
    only, the saved vo passes "check" and the vo step gives both voices
S2  "speaker" offers the people of the scene and Narrator, not a person who is not in the scene
S3  each line has Listen: it asks for that line only, and nothing else runs
S4  text to lines and back keeps the words
S5  opening and saving last_ferry changes nothing, as data

The pages run in headless Chrome (tests/desk_safe_page.mjs); skipped without Chrome, node and puppeteer-core.
Run: <venv python> -m unittest tests.test_desk_script
"""
import copy
import json
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools'))
from test_desk_safe import run_pages  # noqa: E402
from test_pages import have_browser  # noqa: E402
import new_project as NP  # noqa: E402
import review_desk as D  # noqa: E402


def two_people(folder):
    """a project with hero in scene 1 and mara in scene 2, each scene with a narrator text"""
    here = Path(folder) / 'talk'
    assert NP.main([str(here), '--title', 'Two people']) == 0
    job = json.loads((here / 'job.json').read_text()); job['out'] = (here / 'out').as_posix(); NP.write_job(here / 'job.json', job)
    d = json.loads((here / 'script.json').read_text())
    c = d['characters'][0]
    d['characters'] = [dict(c, id='hero', name='Hero'), dict(c, id='mara', name='Mara')]
    s = d['scenes'][0]
    d['scenes'] = [dict(s, id='s01', vo='One two three.', cast=[{'id': 'hero', 'at': [0, 0]}]),
                   dict(s, id='s02', vo='Four five.', cast=[{'id': 'mara', 'at': [0, 0]}], camera={'shot': 'medium', 'on': ['mara']})]
    (here / 'script.json').write_text(json.dumps(d, indent=1) + '\n', encoding='utf-8')
    D.Desk(here / 'job.json').script_save(d)                    # job.json fits the two scenes
    return here, json.loads((here / 'script.json').read_text())


def check(here):
    return sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'script3d.py'), 'check', str(here / 'script.json')],
                  capture_output=True, text=True, cwd=STUDIO)


@unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
class Dialogue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keep = tempfile.TemporaryDirectory()
        cls.here, cls.d = two_people(cls.keep.name)
        lines = copy.deepcopy(cls.d)
        lines['scenes'][0]['vo'] = [{'who': 'Narrator', 'text': 'It begins.'}, {'who': 'hero', 'text': 'Here I am.', 'voice': 'af_heart', 'speed': 1.2}]
        cases = [{'name': 'dialogue_build', 'script': cls.d}, {'name': 'dialogue_switch', 'script': cls.d},
                 {'name': 'dialogue_listen', 'script': lines}]
        cls.got = run_pages(cls.here, cases)
        cls.ferry = Path(cls.keep.name) / 'last_ferry'
        shutil.copytree(STUDIO / 'projects' / 'last_ferry', cls.ferry)
        job = json.loads((cls.ferry / 'job.json').read_text()); job['out'] = (cls.ferry / 'out').as_posix()
        (cls.ferry / 'job.json').write_text(json.dumps(job, indent=1))
        cls.ferry_before = json.loads((cls.ferry / 'script.json').read_text())
        cls.got_ferry = run_pages(cls.ferry, [{'name': 'open_and_save', 'script': None}])

    @classmethod
    def tearDownClass(cls):
        cls.keep.cleanup()

    def case(self, name, got=None):
        c = (got or self.got)['cases'][name]
        self.assertNotIn('error', c, c.get('error'))
        return c

    def test_s1_s2_two_speakers_built_in_the_desk(self):
        c = self.case('dialogue_build')
        self.assertEqual(c['answer']['status'], 200)
        self.assertEqual(c['speakers'], ['Narrator', 'hero'], 'the people of the scene and the narrator, not mara')
        vo = c['after']['scenes'][0]['vo']
        self.assertEqual(vo, [{'who': 'hero', 'text': 'I am here.', 'voice': 'af_heart', 'speed': 1.1}, {'who': 'Narrator', 'text': 'One two three.'}])
        self.assertEqual(c['after']['scenes'][1]['vo'], 'Four five.')
        (self.here / 'script.json').write_text(json.dumps(c['after'], indent=1), encoding='utf-8')
        r = check(self.here)
        self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
        out = self.here / 'out'
        r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'script3d.py'), 'vo', str(self.here / 'script.json'), '--out', str(out)],
                   capture_output=True, text=True, cwd=STUDIO)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        doc = json.loads(next(out.glob('*.vo.json')).read_text())
        voices = [x['voice'] for x in doc['scenes'][0]['vo']]
        self.assertEqual(voices[0], 'af_heart'); self.assertNotEqual(voices[1], 'af_heart')

    def test_s3_listen_asks_for_that_line_only(self):
        c = self.case('dialogue_listen')
        self.assertEqual(c['answer']['status'], 200)
        self.assertEqual([x[0] for x in c['asked']], ['/api/line_sample'], c['asked'])
        self.assertEqual(json.loads(c['asked'][0][1]), {'text': 'Here I am.', 'voice': 'af_heart', 'speed': 1.2})

    def test_s4_text_to_lines_and_back_keeps_the_words(self):
        c = self.case('dialogue_switch')
        self.assertEqual(c['as_lines'], ['One two three.'])
        self.assertEqual(c['after']['scenes'][0]['vo'], 'One two three.')
        self.assertEqual(c['after'], self.d)

    def test_s5_last_ferry_is_the_same_after_a_save(self):
        c = self.case('open_and_save', self.got_ferry)
        self.assertEqual(c['answer']['status'], 200)
        self.assertEqual(json.loads((self.ferry / 'script.json').read_text()), self.ferry_before)

    def test_no_errors_on_the_pages(self):
        self.assertEqual(self.got['errors'] + self.got_ferry['errors'], [])


class Listen(unittest.TestCase):
    """S3 on the desk itself: one line spoken with its voice and speed, into the review folder"""
    def test_a_line_is_spoken(self):
        if not D.kokoro_voices():
            self.skipTest('no Kokoro voices here')
        with tempfile.TemporaryDirectory() as t:
            here, _ = two_people(t)
            desk = D.Desk(here / 'job.json'); desk.dry = False
            r = desk.line_sample('Here I am.', 'af_heart', 1.2)
            self.assertTrue(r['ok']); self.assertTrue(Path(r['sample']).exists())
            self.assertEqual(Path(r['sample']).parent, desk.out / 'review' / 'voices')
            with self.assertRaises(ValueError):
                desk.line_sample('', 'af_heart', 1)
            with self.assertRaises(ValueError):
                desk.line_sample('Hi', 'no_voice', 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
