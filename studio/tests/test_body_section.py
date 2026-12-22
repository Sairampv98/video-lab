"""Row 15b-16, step 2: how square a standing body is in section is read from the pictures taken part way round. An
ellipse fitted into the front and side outlines cuts off the corners of a real chest, hips and thighs, and the back
across the shoulder blades, which the 45 degree pictures show. The trunk takes the exponent that fits their widths;
across the shoulders the front and the back half each take their own (section_rows, from the crotch to the base of
the neck), and the head and the legs stay round. Without pictures taken part way round the sections stay ellipses. Uses the CC0 walker's pictures and sheet3d with --no-run (a few seconds; skipped without sheet3d).

Run: <venv python> -m unittest tests.test_body_section
"""
import re, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
import script3d as S  # noqa: E402

PROJ = STUDIO / 'projects' / 'cc0_sample'
NUM = r'-?\d+(?:\.\d+)?'


def build(angled):
    exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
    if not Path(exe).exists():
        raise unittest.SkipTest('no sheet3d')
    views = S.find_views(PROJ / 'sample_pictures', 'walker')
    cmd = [str(exe), 'build', '--character', '--kind', 'biped', '--height', '1.78', '--no-run']
    for names, flag, ang in S.VIEWS:
        if names[0] in views and flag != '--top' and (angled or ang is None):
            cmd += [flag, f'{views[names[0]]}:{ang}' if ang is not None else str(views[names[0]])]
    with tempfile.TemporaryDirectory() as td:
        r = sp.run(cmd + ['--out', td], capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            raise AssertionError(r.stdout[-800:] + r.stderr[-800:])
        return (Path(td) / 'model.sculpta').read_text(encoding='utf-8')


class T(unittest.TestCase):
    def test_trunk_squarer_from_angled_pictures(self):
        sc = build(True)
        rows = re.search(r'section_rows=\[(.*?)\]\]?', sc).group(1)
        rows = [tuple(float(x) for x in r.split(',')) for r in re.findall(r'\(([^()]*)\)', rows)]
        self.assertGreaterEqual(len(rows), 4)
        # ellipses at both ends: below the crotch and above the base of the neck
        self.assertEqual(rows[0][1:], (2.0, 2.0))
        self.assertEqual(rows[-1][1:], (2.0, 2.0))
        self.assertGreater(rows[0][0], 0.35)
        self.assertLess(rows[0][0], 0.55)
        self.assertGreater(rows[-1][0], 0.75)
        self.assertLess(rows[-1][0], 0.95)
        # the trunk squarer than an ellipse, one exponent for both halves
        trunk = rows[1]
        self.assertGreater(trunk[1], 2.0)
        self.assertEqual(trunk[1], trunk[2])
        # across the shoulders the back is squarer than the front (the shoulder blades)
        shoulders = rows[-2]
        self.assertGreater(shoulders[2], shoulders[1] + 1.0)
        self.assertGreaterEqual(shoulders[2], 3.0)

    def test_ellipses_without_angled_pictures(self):
        sc = build(False)
        m = re.search(rf'section=({NUM})', sc)
        self.assertIsNotNone(m)
        self.assertAlmostEqual(float(m.group(1)), 2.0)
        self.assertNotIn('section_rows', sc)


if __name__ == '__main__':
    unittest.main()
