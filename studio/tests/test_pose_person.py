"""Cloud batch 40: tools/pose_person.py poses a CC0 person by joint angles and saves the true posed model.

- arms_away gives exactly the A-pose the CC0 test sheets use (true_distance.load with the arms 50 degrees down).
- hand_at_head puts the right hand by the head; arms_crossed puts each hand on the other side of the body; the step sets
  the right foot back.
- true_distance.measure finds the A-pose model 0 mm from itself.
Needs a Mesh2Motion person: the clone in dl/sheet3d_tests/m2m (projects/cc0_zoo/README.md) or the shelf's doctor_male.
Run: <venv python> -m unittest tests.test_pose_person
"""
import json, sys, tempfile, unittest
from pathlib import Path
import numpy as np

STUDIO = Path(__file__).resolve().parent.parent
REPO = STUDIO.parent
sys.path[:0] = [str(STUDIO / 'tools'), str(REPO / 'sheet3d' / 'devtools')]
import pose_person as P  # noqa: E402
import true_distance as T  # noqa: E402
from rig_clips import read_glb, write_glb  # noqa: E402

POSES = json.loads((STUDIO / 'projects' / 'cc0_poses' / 'poses.json').read_text(encoding='utf-8'))['poses']


def person():
    for f in (T.SRC / 'psx-26-doctor.glb', REPO / 'dl' / 'anim' / 'shelf' / 'doctor_male.glb'):
        if f.exists():
            return f
    return None


def posed(name, out):
    d, b = read_glb(person())
    P.pose(d, POSES['arms_away'] + ([] if name == 'arms_away' else POSES[name]))
    f = Path(out) / f'{name}.glb'
    write_glb(f, d, b)
    return f


def joints(f):
    d, _ = read_glb(f)
    w, _ = P.worlds(d)
    return {n.get('name', '').lower(): w[i][:3, 3] for i, n in enumerate(d['nodes'])}


@unittest.skipUnless(person(), 'no Mesh2Motion person')
class PosePerson(unittest.TestCase):
    def test_arms_away_is_the_sheets_a_pose(self):
        with tempfile.TemporaryDirectory() as t:
            mine = T.load(posed('arms_away', t))[0]
        sheet = T.load(person(), 50)[0]
        self.assertLess(np.abs(mine - sheet).max(), 1e-4)

    def test_the_poses_put_the_joints_where_they_say(self):
        with tempfile.TemporaryDirectory() as t:
            head = joints(posed('hand_at_head', t))
            cross = joints(posed('arms_crossed', t))
            step = joints(posed('foot_back_head_up', t))
        self.assertLess(np.linalg.norm(head['hand_r'][[0, 1]] - head['head'][[0, 1]]), 0.2, head['hand_r'])
        self.assertLess(cross['hand_l'][0], 0); self.assertGreater(cross['hand_r'][0], 0)      # +X is the person's left
        self.assertLess(step['foot_r'][2], step['thigh_r'][2] - 0.1)                           # +Z is the front
        self.assertGreater(step['foot_l'][2], step['thigh_l'][2] + 0.1)

    def test_measure_finds_a_model_on_itself(self):
        with tempfile.TemporaryDirectory() as t:
            f = posed('arms_crossed', t)
            # the same model turned to face +X, the way sheet3d builds face
            d, b = read_glb(f); sc = d['scenes'][d.get('scene', 0)]
            d['nodes'].append({'name': 'turn', 'rotation': [0, 0.5 ** 0.5, 0, 0.5 ** 0.5], 'children': sc['nodes']})
            sc['nodes'] = [len(d['nodes']) - 1]
            g = Path(t) / 'turned.glb'; write_glb(g, d, b)
            H = float(np.ptp(T.load(g)[0][:, 1]))
            o = T.measure(f, H, g)
        self.assertLess(o['all'][1], 1.0, o)
        self.assertLess(o['hands'][3], 1.0, o)


if __name__ == '__main__':
    unittest.main(verbosity=2)
