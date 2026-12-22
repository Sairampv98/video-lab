"""Row 15b-16, step 2: how square a standing body is in section is read from the pictures taken part way round. An
ellipse fitted into the front and side outlines cuts off the corners of a real chest, hips and thighs, which the 45
degree pictures show. The exponent that fits their widths is used on the trunk only (section_band, from the crotch to
the base of the neck), so the head and the legs stay round. Without pictures taken part way round the sections
stay ellipses. Uses the CC0 walker's pictures and sheet3d with --no-run (a few seconds; skipped without sheet3d).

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
        n = float(re.search(rf'section=({NUM})', sc).group(1))
        self.assertGreater(n, 2.0)
        self.assertLessEqual(n, 4.0)
        lo, hi = (float(x) for x in re.search(rf'section_band=\(({NUM}), ({NUM})\)', sc).groups())
        # from the crotch (the legs stay round: the 45 degree pictures would cut a squarer thigh back in)
        self.assertGreater(lo, 0.4)
        self.assertLess(lo, 0.55)
        # to the base of the neck: well above the hips, below the chin
        self.assertGreater(hi, 0.7)
        self.assertLess(hi, 0.9)

    def test_ellipses_without_angled_pictures(self):
        sc = build(False)
        m = re.search(rf'section=({NUM})', sc)
        self.assertIsNotNone(m)
        self.assertAlmostEqual(float(m.group(1)), 2.0)
        self.assertNotIn('section_band', sc)


if __name__ == '__main__':
    unittest.main()
