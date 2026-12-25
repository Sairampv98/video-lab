"""Where sheet3d puts the joints of a four-legged animal, against a skeleton made by hand (Mesh2Motion's CC0 dog, whose
outlines are drawn here). Each leg was a straight post of three bones: hip and knee stood right above the paw, the hind
leg had no hock, and the root of the body sank into the thigh.
Uses sheet3d with --no-run (a second or two; skipped without sheet3d).

Run: <venv python> -m unittest tests.test_animal_joints
"""
import re, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import script3d as S  # noqa: E402

# the dog's outlines, 300 px for its 0.6 m, seen from its left and from the front
LEFT = [(0, 110), (44, 98), (44, 86), (49, 68), (62, 57), (85, 46), (87, 28), (92, 12), (101, 0), (106, 1), (110, 14), (117, 22), (122, 46), (130, 52),
        (144, 81), (169, 109), (178, 113), (191, 123), (270, 133), (294, 132), (324, 140), (366, 138), (382, 140), (406, 140), (424, 143), (466, 142),
        (469, 149), (474, 153), (467, 166), (430, 183), (408, 188), (382, 188), (342, 179), (324, 172), (320, 173), (314, 188), (305, 202), (298, 207),
        (298, 215), (303, 233), (312, 251), (314, 261), (301, 296), (295, 299), (286, 300), (258, 300), (251, 297), (252, 286), (265, 273), (277, 273),
        (283, 260), (276, 251), (250, 235), (238, 211), (235, 211), (224, 213), (196, 212), (197, 218), (188, 240), (182, 269), (174, 283), (173, 294),
        (158, 298), (132, 298), (128, 295), (126, 279), (142, 268), (152, 268), (154, 263), (155, 253), (151, 224), (138, 208), (133, 208), (120, 200),
        (89, 161), (70, 157), (41, 166), (31, 165), (29, 160), (35, 155), (37, 151), (40, 153), (53, 148), (54, 145), (19, 143), (12, 137), (10, 131),
        (4, 123), (1, 117)]
FRONT = [(0, 23), (4, 2), (9, 0), (23, 8), (31, 15), (40, 28), (46, 46), (66, 41), (78, 42), (89, 46), (95, 28), (104, 16), (111, 8), (122, 2), (126, 0),
        (131, 2), (135, 23), (134, 49), (130, 69), (130, 88), (133, 104), (132, 119), (121, 139), (112, 144), (114, 169), (110, 185), (113, 215), (112, 262),
        (114, 270), (119, 272), (123, 295), (123, 297), (117, 300), (109, 300), (84, 300), (83, 298), (82, 287), (87, 269), (87, 254), (83, 240), (82, 225),
        (78, 213), (57, 213), (55, 216), (52, 240), (48, 254), (48, 270), (53, 287), (51, 300), (18, 300), (12, 297), (12, 286), (15, 274), (16, 271),
        (20, 270), (23, 262), (22, 215), (24, 185), (20, 169), (23, 144), (14, 139), (7, 130), (2, 118), (2, 104), (5, 88), (5, 69), (1, 49)]
# joint: the place in the hand-made skeleton (forward, up; metres)
TRUE = {'hleg_l': [(-0.086, 0.269), (-0.051, 0.187), (-0.123, 0.094), (-0.110, 0.030)],
        'fleg_l': [(0.187, 0.236), (0.149, 0.132), (0.151, 0.035), (0.160, 0.010)]}
LONG = 0.95
EXE = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')


def chain(script, name):
    return [tuple(map(float, p.split(','))) for p in re.findall(r'\(([^()]*)\)', re.search(rf'chain\(\[(.*?)\], name="{name}"', script)[1])]


@unittest.skipUnless(Path(EXE).exists(), 'no sheet3d')
class AnimalJoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PIL import Image, ImageDraw
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            for name, shape in (('left', LEFT), ('front', FRONT)):
                im = Image.new('RGB', (max(x for x, _ in shape) + 40, 340), 'white')
                ImageDraw.Draw(im).polygon([(x + 20, y + 20) for x, y in shape], fill=(150, 95, 50))
                im.save(t / f'{name}.png')
            r = sp.run([str(EXE), 'build', '--character', '--kind', 'quadruped', '--height', '0.6', '--no-run', '--left', str(t / 'left.png'),
                        '--front', str(t / 'front.png'), '--out', str(t / 'out')], capture_output=True, text=True, timeout=300)
            assert r.returncode == 0, r.stdout[-800:] + r.stderr[-800:]
            cls.script = (t / 'out' / 'model.sculpta').read_text(encoding='utf-8')

    def test_each_joint_is_near_the_true_one(self):
        for name, true in TRUE.items():
            ours = chain(self.script, name)
            self.assertEqual(len(ours), 5, f'{name}: four bones')
            for i, (x, z) in enumerate(true):
                off = ((ours[i][0] - x) ** 2 + (ours[i][2] - z) ** 2) ** 0.5
                self.assertLess(off, 0.04 * LONG, f'{name} joint {i + 1}: {ours[i]} instead of {(x, z)}')

    def test_the_legs_bend_the_way_an_animals_do(self):
        hip, knee, hock = chain(self.script, 'hleg_l')[:3]
        self.assertGreater(knee[0], hip[0])
        self.assertLess(hock[0], hip[0])
        shoulder, elbow = chain(self.script, 'fleg_l')[:2]
        self.assertLess(elbow[0], shoulder[0])

    def test_the_root_of_the_body_is_in_the_body(self):
        spine, hip = chain(self.script, 'spine')[0], chain(self.script, 'hleg_l')[0]
        self.assertGreater(spine[2], 0.225)                                  # the belly is at 0.13 m, the back at 0.35 m
        self.assertLess(abs(spine[0] - hip[0]), 0.01)


if __name__ == '__main__':
    unittest.main()
