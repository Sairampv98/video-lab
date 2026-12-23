"""Row 15b-20: the arm's line runs through the middle of the arm in the front picture, and the hull's own hand is cut
away whole. A straight line from the shoulder to the fingertips ran along the lower edge of an arm in an A pose: rows
where it left the arm got no round section and were cut into strips by the angled pictures, and the cut for the built
hand, centred on that line, left a lump of the hull's hand over it. Its depth comes from the pictures taken part way
round where they agree (row 15b-16, step 2): the side picture can't see it. Uses the CC0 walker's pictures and sheet3d with
--no-run (a few seconds; skipped without sheet3d).

Run: <venv python> -m unittest tests.test_arm_middle
"""
import re, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
import script3d as S  # noqa: E402

PROJ = STUDIO / 'projects' / 'cc0_sample'
NUM = r'-?\d+(?:\.\d+)?'


def runs(mask, z, w, h):
    """(lo, hi) in model y of the filled runs in the mask's row at height z"""
    row = min(mask.height - 1, int((1 - z / h) * mask.height))
    px = mask.load()
    out, a = [], None
    for i in range(mask.width + 1):
        on = i < mask.width and px[i, row] > 127
        if on and a is None:
            a = i
        if not on and a is not None:
            out.append((w * ((a + 0.5) / mask.width - 0.5), w * ((i - 0.5) / mask.width - 0.5)))
            a = None
    return out


class T(unittest.TestCase):
    def test_arm_line_in_the_middle(self):
        from PIL import Image
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists():
            self.skipTest('no sheet3d')
        views = S.find_views(PROJ / 'sample_pictures', 'walker')
        cmd = [str(exe), 'build', '--character', '--kind', 'biped', '--height', '1.78', '--no-run']
        for names, flag, ang in S.VIEWS:
            if names[0] in views and flag != '--top':
                cmd += [flag, f'{views[names[0]]}:{ang}' if ang is not None else str(views[names[0]])]
        with tempfile.TemporaryDirectory() as td:
            r = sp.run(cmd + ['--out', td], capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
            sc = (Path(td) / 'model.sculpta').read_text(encoding='utf-8')
            w = float(re.search(rf'^W = ({NUM})', sc, re.M).group(1))
            h = float(re.search(rf'^H = ({NUM})', sc, re.M).group(1))
            limbs = re.search(r'limbs=\[(\[.*?\])\]', sc).group(1)
            arms = [[tuple(float(x) for x in p.split(',')) for p in re.findall(r'\(([^()]*)\)', a)] for a in re.findall(r'\[(.*?)\]', limbs)]
            self.assertEqual(len(arms), 2)
            mask = Image.open(Path(td) / 'front_mask.png').convert('L')
            for arm in arms:
                # many points along the arm, not just shoulder, elbow, wrist and fingertip
                self.assertGreater(len(arm), 8)
                off = []
                for (_, y, z) in arm[1:-1]:
                    run = [(lo, hi) for lo, hi in runs(mask, z, w, h) if lo <= y <= hi and not (lo <= 0 <= hi)]
                    if not run:
                        continue  # where the arm meets the body
                    lo, hi = run[0]
                    off.append(abs(y - 0.5 * (lo + hi)) / (0.5 * (hi - lo)))
                self.assertGreater(len(off), 5)
                self.assertLess(max(off), 0.2, off)
            # the walker's pictures are exact renders, so the 45 degree views agree on how far back the arms hang: the
            # line takes that depth (behind the shoulder joint, which stays where the skeleton put it)
            for arm in arms:
                behind = [x for (x, _, _) in arm[1:-1] if x < arm[0][0] - 0.02]
                self.assertGreater(len(behind), len(arm) // 2, arm)
            # the hull's own hand is cut away by a box past the wrist, wide front to back
            cuts = re.findall(rf'carve\(loft\(\[\(({NUM}), ({NUM}), ({NUM})\), .*?\[\(0, ({NUM}), ({NUM}), 8\)', sc)
            self.assertEqual(len(cuts), 2)
            for c in cuts:
                self.assertGreaterEqual(float(c[3]), 0.06 * h - 1e-4)


if __name__ == '__main__':
    unittest.main()
