"""The sole of a foot is flat from the heel to the toes when the side picture shows it flat.

The lowest rows of an outline are ragged: the tips of the toes reach a pixel or two further down than the heel. The last
row also went on under the ground when the engine smoothed the widths of the round section, so near the ground the section
shrank to the toes, and the heels of all people hung 15 to 45 mm in the air. The outlines here are drawn by the test and
only the engine runs (a few seconds; skipped without sculpta).

Run: <venv python> -m unittest tests.test_flat_sole
"""
import subprocess as sp, sys, tempfile, unittest
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
import script3d as S  # noqa: E402
import rig_clips as R  # noqa: E402

PX = 0.002            # metres a pixel
H = 800               # rows: 1.6 m


def picture(path, width, boxes):
    """boxes: (left, right, top, bottom) in metres from the middle and from the ground"""
    m = np.zeros((H, width), np.uint8)
    for a, b, top, bottom in boxes:
        m[H - round(top / PX):H - round(bottom / PX), width // 2 + round(a / PX):width // 2 + round(b / PX)] = 255
    Image.fromarray(m).convert('RGB').save(path)
    return width * PX


def feet(td, ragged=2 * PX, lift=0.0):
    """Points of two legs with feet, the toes lower than the heels by `ragged` and the right foot higher by `lift`."""
    engine = Path(S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')).parent / f'sculpta{S.EXE}'
    if not engine.exists():
        raise unittest.SkipTest('no sculpta')
    # the front picture's right is the model's left; the toes point outwards, so they are the outer part of the foot
    w = picture(td / 'front.png', 300, [
        (-0.2, 0.2, 1.6, 0.8), (0.05, 0.15, 0.8, 0.08), (0.05, 0.16, 0.08, ragged), (0.12, 0.16, ragged, 0),
        (-0.15, -0.05, 0.8, 0.08 + lift), (-0.16, -0.05, 0.08 + lift, ragged + lift), (-0.16, -0.12, ragged + lift, lift)])
    # in the left picture the front of the model points to the left
    l = picture(td / 'left.png', 200, [(-0.1, 0.1, 1.6, 0.8), (-0.04, 0.1, 0.8, 0.08), (-0.16, 0.1, 0.08, ragged), (-0.16, -0.12, ragged, 0)])
    (td / 'm.sculpta').write_text(
        f'units("m")\nresolution(0.006)\nbody = hull(size=({l}, {w}, {H * PX}), front="front.png", left="left.png", round=0.004, section=2, soften=1.5)\n  | mesh()\n', encoding='utf-8')
    r = sp.run([str(engine), 'eval', '--no-strict', '--out', 'm.glb', 'm.sculpta'], cwd=td, capture_output=True, text=True, timeout=120)
    if r.returncode:
        raise AssertionError(r.stdout[-600:] + r.stderr[-600:])
    doc, b = R.read_glb(str(td / 'm.glb'))
    return np.concatenate([R.accessor(doc, b, p['attributes']['POSITION']) for m in doc['meshes'] for p in m['primitives']])


def sole(v, side):
    """Lowest point (mm) at eight places from the heel (-X) to the toes, on the model's left (-1) or right (1)"""
    q = v[(v[:, 2] * side > 0.02) & (v[:, 1] < 0.1)]
    return [1000 * q[abs(q[:, 0] - x) < 0.008][:, 1].min() for x in np.linspace(-0.085, 0.145, 8)]


class T(unittest.TestCase):
    def test_heel_on_the_ground(self):
        with tempfile.TemporaryDirectory() as td:
            v = feet(Path(td))
        for side in (-1, 1):
            low = sole(v, side)
            self.assertLess(max(low), 9, f'side {side}: {np.round(low)}')

    def test_a_higher_foot_keeps_its_own_sole(self):
        """The rows under a foot that stands 6 mm higher belong to the other foot, not to it."""
        with tempfile.TemporaryDirectory() as td:
            v = feet(Path(td), lift=0.006)
        low, high = sole(v, -1), sole(v, 1)
        self.assertLess(max(low), 9, np.round(low))
        self.assertLess(max(high), 15, np.round(high))


if __name__ == '__main__':
    unittest.main()
