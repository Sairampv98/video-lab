"""Where sheet3d puts the joints of a person, against a skeleton made by hand (the CC0 walker's own), and that a coat
does not pull the hips down. The elbow was half way to the fingertips instead of the wrist (9 cm off), the hips sat where
the outline of the legs parts (in a doctor's coat 36 cm too low), the knees followed them, the shoulders were too far
out, the neck bent under the chin, the ankle stood over the middle of the foot, and the toes had no bone.
Uses the CC0 walker's pictures and sheet3d with --no-run (a few seconds; skipped without sheet3d).

Run: <venv python> -m unittest tests.test_skeleton_joints
"""
import math, re, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
import script3d as S  # noqa: E402

PROJ = STUDIO / 'projects' / 'cc0_sample'
# chain, joint: the place in the hand-made skeleton (forward, left, up; metres)
TRUE = {('arm_l', 0): (-0.071, 0.134, 1.413), ('arm_l', 1): (-0.091, 0.329, 1.178), ('leg_l', 0): (-0.022, 0.096, 0.931),
        ('leg_l', 1): (-0.005, 0.104, 0.513), ('leg_l', 2): (-0.071, 0.116, 0.096)}


def build(td, change=None):
    """the model's script, made from the walker's pictures; change(name, picture) may paint on them"""
    from PIL import Image
    views = S.find_views(PROJ / 'sample_pictures', 'walker')
    cmd = [str(S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')), 'build', '--character', '--kind', 'biped', '--height', '1.78', '--no-run']
    for names, flag, ang in S.VIEWS:
        if names[0] in views and flag != '--top':
            p = views[names[0]]
            if change:
                img = Image.open(p).convert('RGBA'); change(names[0], img); p = Path(td) / f'in_{names[0]}.png'; img.save(p)
            cmd += [flag, f'{p}:{ang}' if ang is not None else str(p)]
    r = sp.run(cmd + ['--out', str(Path(td) / 'out')], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout[-800:] + r.stderr[-800:]
    return (Path(td) / 'out' / 'model.sculpta').read_text(encoding='utf-8')


def chain(script, name):
    return [tuple(map(float, p.split(','))) for p in re.findall(r'\(([^()]*)\)', re.search(rf'chain\(\[(.*?)\], name="{name}"', script)[1])]


@unittest.skipUnless(Path(S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')).exists(), 'no sheet3d')
class Joints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hold = tempfile.TemporaryDirectory(); cls.script = build(cls.hold.name)

    @classmethod
    def tearDownClass(cls):
        cls.hold.cleanup()

    def test_joints_are_where_a_person_has_them(self):
        for (name, i), want in TRUE.items():
            got = chain(self.script, name)[i][:3]
            self.assertLess(math.dist(got, want), 0.035, f'{name} joint {i}: {got} instead of {want}')
        self.assertLess(chain(self.script, 'neck')[0][2], 1.419 + 0.06, 'the neck bends from between the shoulders')

    def test_toes_have_a_bone_of_their_own(self):
        m = re.search(r'bone\("toe_l", \(([^)]*)\), \(([^)]*)\), parent="leg_3_l"', self.script)
        self.assertIsNotNone(m)
        ball, tip = (tuple(map(float, g.split(','))) for g in m.groups())
        self.assertLess(math.dist(ball, chain(self.script, 'leg_l')[3][:3]), 0.002, 'it starts where the foot bone ends')
        self.assertGreater(tip[0] - ball[0], 0.03)

    def test_a_coat_does_not_pull_the_hips_down(self):
        from PIL import ImageDraw

        def coat(name, img):                       # closes the gap between the legs down to the knees
            box = img.getchannel('A').getbbox(); h = box[3] - box[1]; mid = (box[0] + box[2]) / 2
            ImageDraw.Draw(img).rectangle((mid - 0.07 * h, box[1] + 0.45 * h, mid + 0.07 * h, box[1] + 0.7 * h), fill=(120, 120, 130, 255))
        with tempfile.TemporaryDirectory() as td:
            legs = chain(build(td, coat), 'leg_l')
        for i, what in enumerate(('hip', 'knee')):
            self.assertAlmostEqual(legs[i][2], TRUE['leg_l', i][2], delta=0.04, msg=what)


if __name__ == '__main__':
    unittest.main()
