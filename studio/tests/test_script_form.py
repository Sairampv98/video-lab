"""The desk's Script page (WITHOUT_AN_LLM.md step 4): a form drawn from the schema that writes script.json, checked after
every change, and a job.json written again when the script no longer fits it."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import new_project as NP     # noqa: E402
import review_desk as D      # noqa: E402
import script_check as SC    # noqa: E402

HTML = (STUDIO / 'tools' / 'review_desk' / 'desk.html').read_text(encoding='utf-8')


class Form(unittest.TestCase):
    def setUp(self):
        self.keep = tempfile.TemporaryDirectory()
        self.here = Path(self.keep.name) / 'first'
        self.assertEqual(NP.main([str(self.here), '--title', 'My first video']), 0)
        job = json.loads((self.here / 'job.json').read_text())
        job['out'] = (self.here / 'out').as_posix()
        NP.write_job(self.here / 'job.json', job)
        self.desk = D.Desk(self.here / 'job.json')

    def tearDown(self):
        self.keep.cleanup()

    def test_the_form_has_the_script_its_schema_and_no_problems(self):
        f = self.desk.script_form()
        self.assertTrue(f['ok']); self.assertEqual(f['problems'], [])
        self.assertEqual(f['script']['title'], 'My first video')
        self.assertIn('character', f['schema']['$defs'])
        self.assertGreaterEqual(len(f['shelf']), 30)

    def test_a_change_is_checked_without_saving(self):
        d = self.desk.script_form()['script']
        d['environments'][0]['biome'] = 'jungle'; d['characters'][0]['kind'] = 'bird'
        got = self.desk.script_check(d)['problems']
        self.assertTrue(any('biome' in e and 'temperate' in e for e in got), got)
        self.assertTrue(any('kind' in e for e in got), got)
        self.assertEqual(json.loads((self.here / 'script.json').read_text())['environments'][0]['biome'], 'temperate', 'nothing was written')
        self.assertFalse((self.here / '.script_form_check.json').exists())

    def test_saving_writes_the_script_and_a_job_that_fits_it(self):
        d = self.desk.script_form()['script']
        d['title'] = 'The fox in the meadow'
        d['environments'].append({'id': 'river', 'name': 'River', 'look': 'a slow river', 'biome': 'temperate'})
        d['scenes'].append({'id': 's02', 'vo': 'Then it reaches the river.', 'environment': 'river', 'cast': [{'id': 'hero', 'at': [0, 0]}],
                            'camera': {'shot': 'wide'}})
        r = self.desk.script_save(d)
        self.assertEqual(r['problems'], []); self.assertIn('job.json written again', r['out'])
        self.assertEqual(json.loads((self.here / 'script.json').read_text())['title'], 'The fox in the meadow')
        self.assertTrue((self.here / 'script.json.bak').exists()); self.assertTrue((self.here / 'job.old.json').exists())
        job = (self.here / 'job.json').read_text()
        self.assertIn('{out}/env/river/env.json', job); self.assertIn('The fox in the meadow', job)
        self.assertEqual(SC.job_problems(d, self.here / 'script.json'), [])
        self.assertEqual(self.desk.job['stages'][0]['id'], 'check', 'the desk goes on with the new job')
        self.assertEqual(self.desk.out, self.here / 'out', 'in the same out folder')
        self.assertEqual(self.desk.load()['edits'][f'{(self.here / "script.json").as_posix()}#script']['rerun'], 'check')
        r = self.desk.script_save(d)
        self.assertNotIn('job.json written again', r['out'], 'a job that fits is left alone')
        d['scenes'][0]['environment'] = 'nowhere'
        r = self.desk.script_save(d)
        self.assertTrue(any('nowhere' in e for e in r['problems']), 'saved with its problems named, so nothing typed is lost')

    def test_a_job_with_an_old_title_fps_or_voice_does_not_fit(self):
        d = json.loads((self.here / 'script.json').read_text())
        for key, value in (('title', 'Another'), ('fps', 30), ('voice', 'af_heart')):
            e = dict(d, **{key: value})
            got = SC.job_problems(e, self.here / 'script.json')
            self.assertTrue(any(f'the {key}' in x for x in got), (key, got))

    def test_the_page_makes_menus_sliders_and_follows_a_new_id(self):
        for part in ("sch.enum", 'type="range"', 'function sfRename', '/api/script_check', '/api/script_save', "'__script'"):
            self.assertIn(part, HTML)


if __name__ == '__main__':
    unittest.main()
