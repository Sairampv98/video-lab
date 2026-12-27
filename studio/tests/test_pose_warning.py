"""Cloud batch 48: sheet3d's report warns, in one plain sentence with the next step (a sheet in the A pose), when the pose
is one it cannot build well: arms crossed, a hand at the head or in a pocket, legs in a step (sheet3d/src/skel.rs).

- The CC0 doctor posed as in cloud batch 40 (tools/pose_person.py): arms crossed, a hand at the head, a hand in the
  pocket, a foot set back get the sentence; the same doctor in the A pose does not.
- The four CC0 people (walker, doctor, police, woman) do not.
Needs sheet3d (sheet3d/bin), Chrome and a Mesh2Motion person for the posed ones (the clone in dl/sheet3d_tests/m2m or the
shelf's doctor_male); the skeleton only (--no-run), so under a minute.
Run: <venv python> -m unittest tests.test_pose_warning
"""
import subprocess as sp, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path[:0] = [str(HERE), str(STUDIO / 'tools')]
import script3d as S  # noqa: E402
from test_pages import have_browser  # noqa: E402
from test_pose_person import person, posed  # noqa: E402

PEOPLE = {'walker': STUDIO / 'projects' / 'cc0_sample' / 'sample_pictures'}
PEOPLE.update({n: STUDIO / 'projects' / 'cc0_zoo' / 'pictures' / n for n in ('doctor', 'police', 'woman')})
SENTENCE = 'WARNING: this pose cannot be built well'


def exe():
    p = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
    return p if Path(p).exists() else None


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
class PoseWarning(unittest.TestCase):
    @unittest.skipUnless(person() and have_browser(), 'needs a Mesh2Motion person and Chrome')
    def test_the_posed_doctor(self):
        want = {'arms_away': None, 'arms_crossed': 'arms and hands', 'hand_at_head': 'arms and hands',
                'hand_in_pocket': 'arms and hands', 'foot_back_head_up': 'legs and feet'}
        with tempfile.TemporaryDirectory() as t:
            for pose, parts in want.items():
                glb = posed(pose, t)
                r = sp.run(['node', str(STUDIO / 'tools' / 'sheet_views.mjs'), str(glb), '--out', str(Path(t) / pose), '--id', pose, '--arms', '0'],
                           capture_output=True, text=True, cwd=STUDIO, timeout=600)
                self.assertEqual(r.returncode, 0, r.stdout[-500:])
                rep = notes(Path(t) / pose, pose)
                lines = [x for x in rep.splitlines() if SENTENCE in x]
                if parts is None:
                    self.assertEqual(lines, [], pose)
                else:
                    self.assertEqual(len(lines), 1, (pose, rep))
                    self.assertIn(f'so the {parts} of this model cannot be trusted', lines[0])
                    self.assertIn('give a sheet in the A pose', lines[0])

    def test_the_cc0_people_get_no_warning(self):
        for name, pictures in PEOPLE.items():
            if not pictures.exists():
                continue
            self.assertNotIn(SENTENCE, notes(pictures, name), name)


if __name__ == '__main__':
    unittest.main(verbosity=2)
