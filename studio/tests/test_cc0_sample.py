"""The CC0 sample project (projects/cc0_sample, decision 17): its script checks out, all eight pictures are found under
the names the models step looks for, its face spec is a bones.v1 file, and the picture renderer has its usage line.
Building the model takes sheet3d (about 30 s): projects/cc0_sample/README.md says how.

Run: <venv python> -m unittest tests.test_cc0_sample
"""
import json, shutil, subprocess as sp, sys, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
import script3d as S  # noqa: E402

PROJ = STUDIO / 'projects' / 'cc0_sample'


class T(unittest.TestCase):
    def test_script_and_pictures(self):
        s = S.Script(PROJ / 'script.json')
        self.assertEqual(s.errors, [])
        views = S.find_views(PROJ / 'sample_pictures', 'walker')
        self.assertEqual(sorted(views), sorted(['front', 'back', 'left', 'right', 'a45', 'a-45', 'a135', 'a-135']))
        self.assertTrue(S.can_build('character', views))
        self.assertIn('CC0', (PROJ / 'README.md').read_text(encoding='utf-8'))

    def test_face_spec(self):
        j = json.loads((PROJ / 'bones' / 'walker.json').read_text(encoding='utf-8'))
        self.assertEqual(j['format'], 'bones.v1')
        self.assertTrue(j['ops'])

    def test_job_reads_the_sample_pictures(self):
        j = json.loads((PROJ / 'job.json').read_text(encoding='utf-8'))
        models = next(st for st in j['stages'] if st['id'] == 'models')
        self.assertIn('{here}/sample_pictures', models['cmd'])

    @unittest.skipUnless(shutil.which('node'), 'no node')
    def test_renderer_usage(self):
        r = sp.run(['node', str(STUDIO / 'tools' / 'sheet_views.mjs')], capture_output=True, text=True, cwd=STUDIO)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn('usage', r.stdout)


if __name__ == '__main__':
    unittest.main()
