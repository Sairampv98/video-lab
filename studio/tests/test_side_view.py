"""Cloud batch 39: a true side view is not taken for a mirrored one (sheet3d/src/prep.rs, front_is_left and foot_lead).

A person who has one foot set back has the toes of that foot behind the shins, so the old sign (toes in front of the shins)
read a correct LEFT picture as facing the wrong way: it was mirrored, and the correct RIGHT picture then looked like a copy
and was left out. Now each foot is read against its own ankle.
- The shelf's doctor (Mesh2Motion, CC0) drawn in a step (tools/sheet_views.mjs --stride 16): nothing is mirrored and RIGHT
  is kept.
- The CC0 doctor's sheet with LEFT and RIGHT swapped: both are put right (before, LEFT was mirrored and RIGHT dropped).
The four CC0 people build as before: checked by hand for this batch (docs/HANDOVER_CLOUD_ROUNDS.md).

Needs sheet3d, Chrome and the shelf's doctor (tools/shelf.py get doctor_male); a minute.
Run: <venv python> -m unittest tests.test_side_view
"""
import shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools'))
import script3d as S  # noqa: E402
import shelf as SH  # noqa: E402
from test_pages import have_browser  # noqa: E402

ZOO_DOCTOR = STUDIO / 'projects' / 'cc0_zoo' / 'pictures' / 'doctor'


def exe():
    p = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
    return p if Path(p).exists() else None


def doctor():
    try:
        return SH.path('doctor_male')
    except ValueError:
        return None


def notes(pictures, name):
    views = S.find_views(pictures, name)
    cmd = [str(exe()), 'build', '--character', '--kind', 'biped', '--height', '1.8', '--no-run']
    for names, flag, ang in S.VIEWS:
        if names[0] in views and flag != '--top':
            cmd += [flag, f'{views[names[0]]}:{ang}' if ang is not None else str(views[names[0]])]
    with tempfile.TemporaryDirectory() as td:
        r = sp.run(cmd + ['--out', td], capture_output=True, text=True, timeout=600)
        assert r.returncode == 0, r.stdout[-600:] + r.stderr[-600:]
        return (Path(td) / 'report.txt').read_text(encoding='utf-8').split('--- engine')[0]


@unittest.skipUnless(exe(), 'no sheet3d')
class SideView(unittest.TestCase):
    @unittest.skipUnless(doctor() and have_browser(), 'needs the shelf doctor and Chrome')
    def test_a_foot_set_back(self):
        with tempfile.TemporaryDirectory() as t:
            r = sp.run(['node', str(STUDIO / 'tools' / 'sheet_views.mjs'), str(doctor()), '--out', t, '--id', 'doc', '--arms', '50',
                        '--stride', '16'], capture_output=True, text=True, cwd=STUDIO, timeout=600)
            self.assertEqual(r.returncode, 0, r.stdout[-500:])
            rep = notes(Path(t), 'doc')
        self.assertNotIn('so it was mirrored', rep, rep)
        self.assertNotIn('so it is a copy and was left out', rep, rep)
        self.assertNotIn('no usable RIGHT view', rep, rep)

    @unittest.skipUnless(ZOO_DOCTOR.exists(), 'no CC0 doctor pictures')
    def test_swapped_sides_are_put_right(self):
        with tempfile.TemporaryDirectory() as t:
            for f in ZOO_DOCTOR.glob('doctor_*.png'):
                v = f.stem[len('doctor_'):]
                v = {'left': 'right', 'right': 'left'}.get(v, v)
                shutil.copy(f, Path(t) / f'doctor_{v}.png')
            rep = notes(Path(t), 'doctor')
        self.assertIn('side view showed the front on the right, so it was mirrored', rep, rep)
        self.assertIn('LEFT and RIGHT were swapped on the sheet', rep, rep)
        self.assertNotIn('no usable RIGHT view', rep, rep)

    @unittest.skipUnless(ZOO_DOCTOR.exists(), 'no CC0 doctor pictures')
    def test_a_plain_sheet_is_left_as_it_is(self):
        rep = notes(ZOO_DOCTOR, 'doctor')
        self.assertNotIn('mirrored', rep.replace('painted from the LEFT view, mirrored', ''), rep)


if __name__ == '__main__':
    unittest.main(verbosity=2)
