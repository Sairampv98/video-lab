"""The CC0 sample project (projects/cc0_sample, decision 17): its script checks out, all eight pictures are found under
the names the models step looks for, its face spec is a bones.v1 file with the mouth on the lips (not on the nostrils),
the picture renderer has its usage line, and a sheet3d build of it gets the face template's nose (row 15b-2; about a
minute, skipped without sheet3d and its engines).

Run: <venv python> -m unittest tests.test_cc0_sample
"""
import json, os, shutil, subprocess as sp, sys, tempfile, unittest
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
        # the mouth is a mouth's distance under the eyes (the CC0 model: 6.7 cm), not on the nostrils just under them
        eye_y = j['found']['eyes'][0]['at'][1]
        self.assertTrue(0.055 < eye_y - j['found']['mouth_y'] < 0.085, (eye_y, j['found']['mouth_y']))

    def test_job_reads_the_sample_pictures(self):
        j = json.loads((PROJ / 'job.json').read_text(encoding='utf-8'))
        models = next(st for st in j['stages'] if st['id'] == 'models')
        self.assertIn('{here}/sample_pictures', models['cmd'])

    def test_face_template(self):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists() or not (Path(exe).parent / f'sculpta{S.EXE}').exists():
            self.skipTest('no sheet3d with its engines')
        views = S.find_views(PROJ / 'sample_pictures', 'walker')
        cmd = [str(exe), 'build', '--character', '--kind', 'biped', '--height', '1.78', '--detail', '1']
        for names, flag, ang in S.VIEWS:
            if names[0] in views and flag != '--top':
                cmd += [flag, f'{views[names[0]]}:{ang}' if ang is not None else str(views[names[0]])]
        with tempfile.TemporaryDirectory() as td:
            r = sp.run(cmd + ['--out', td], capture_output=True, text=True, timeout=900)
            self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
            rep = (Path(td) / 'report.txt').read_text(encoding='utf-8')
            self.assertIn('face template: a nose', rep)
            sc = (Path(td) / 'model.sculpta').read_text(encoding='utf-8')
            self.assertIn('left="left_hull_mask.png"', sc)
            self.assertTrue((Path(td) / 'left_hull_mask.png').exists())

    @unittest.skipUnless(shutil.which('node'), 'no node')
    def test_renderer_usage(self):
        r = sp.run(['node', str(STUDIO / 'tools' / 'sheet_views.mjs')], capture_output=True, text=True, cwd=STUDIO)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn('usage', r.stdout)


if __name__ == '__main__':
    unittest.main()
