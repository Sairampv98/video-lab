"""Cloud batches 41 and 42: sheet3d with arms that do not stand free of the body (sheet3d/src/skel.rs, free_arms).

The CC0 doctor of Mesh2Motion is posed with tools/pose_person.py (projects/cc0_poses/poses.json), drawn with
tools/sheet_views.mjs, built and measured against the true posed model with sheet3d/devtools/true_distance.py.
- Crossed arms (41): no arm bones and no template hands (before, the elbows were taken for hands, and a hand stuck out of
  each as a grey fin); half of the arms' and trunk's surface within 10 mm of the true model, both ways.
- A hand at the head, a hand in the pocket (42): the skeleton is built round the body's middle, which one arm held out
  puts to one side of the picture; the free arm keeps its bones and its hand, the other gets none (before, the free arm
  was mirrored onto it: a hand hung in the air beside the hip, and in the pocket pose the neck and hips were wrong).
Needs sheet3d, Chrome and a Mesh2Motion person (the clone in dl/sheet3d_tests/m2m or the shelf's doctor_male); two minutes.
Run: <venv python> -m unittest tests.test_arms_on_body
"""
import subprocess as sp, sys, tempfile, unittest
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path[:0] = [str(HERE), str(STUDIO / 'tools'), str(STUDIO.parent / 'sheet3d' / 'devtools')]
import script3d as S  # noqa: E402
import true_distance as T  # noqa: E402
from test_pages import have_browser  # noqa: E402
from test_pose_person import person, posed  # noqa: E402


def exe():
    p = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
    return p if Path(p).exists() else None


def build(name, t):
    """The posed doctor's model, its build and the build's notes."""
    t = Path(t)
    true = posed(name, t)
    H = round(1.8 * np.ptp(T.load(true)[0][:, 1]) / np.ptp(T.load(posed('arms_away', t))[0][:, 1]), 3)
    r = sp.run(['node', str(STUDIO / 'tools' / 'sheet_views.mjs'), str(true), '--out', str(t / 'pics'), '--id', name, '--arms', '0'],
               capture_output=True, text=True, cwd=STUDIO, timeout=600)
    assert r.returncode == 0, r.stdout[-500:]
    views = S.find_views(t / 'pics', name)
    cmd = [str(exe()), 'build', '--character', '--kind', 'biped', '--height', str(H)]
    for names, flag, ang in S.VIEWS:
        if names[0] in views and flag != '--top':
            cmd += [flag, f'{views[names[0]]}:{ang}' if ang is not None else str(views[names[0]])]
    r = sp.run(cmd + ['--out', str(t / 'built')], capture_output=True, text=True, timeout=1200)
    assert r.returncode == 0, r.stdout[-800:] + r.stderr[-800:]
    report = (t / 'built' / 'report.txt').read_text(encoding='utf-8')
    return true, H, t / 'built' / 'model.glb', report


@unittest.skipUnless(exe() and person() and have_browser(), 'needs sheet3d, Chrome and a Mesh2Motion person')
class ArmsOnBody(unittest.TestCase):
    def test_crossed_arms(self):
        with tempfile.TemporaryDirectory() as t:
            true, H, model, report = build('arms_crossed', t)
            o = T.measure(true, H, model)
        notes, engine = report.split('--- engine output ---')
        self.assertIn('no arm stands free of the body', notes)
        self.assertIn('no arm bones', notes)
        self.assertNotIn('hands at y=', notes)
        self.assertNotIn('unknown bone', engine)
        self.assertLessEqual(o['arms+trunk'][0], 10.0, o)
        self.assertLessEqual(o['arms+trunk'][2], 10.0, o)
        self.assertLessEqual(o['hands'][2], 20.0, o)          # the hands are there: half of them within 2 cm

    def one_arm_free(self, name):
        with tempfile.TemporaryDirectory() as t:
            true, H, model, report = build(name, t)
            o = T.measure(true, H, model)
        notes, engine = report.split('--- engine output ---')
        self.assertIn("the skeleton was built around the body's middle", notes)
        self.assertIn('the right arm is not held like the other one', notes)
        self.assertIn('arm_1_l', engine)
        self.assertNotIn('arm_1_r', engine)
        self.assertNotIn('unknown bone', engine)
        self.assertLessEqual(o['arms+trunk'][0], 10.0, o)
        self.assertLessEqual(o['arms+trunk'][2], 10.0, o)
        return notes, o

    def test_hand_at_the_head(self):
        self.one_arm_free('hand_at_head')

    def test_hand_in_the_pocket(self):
        notes, o = self.one_arm_free('hand_in_pocket')
        self.assertLessEqual(o['hands'][0], 10.0, o)          # was 66 mm: a hand built in the air
        z = [float(x) for x in notes.split('neck z=')[1].split(',')[:1]]
        self.assertGreater(z[0], 1.45)                         # the neck where it is, not in the chest


if __name__ == '__main__':
    unittest.main(verbosity=2)
