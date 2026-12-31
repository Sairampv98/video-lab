"""The stage of a place with water stands on dry ground (tools/script3d.py: under_water, flattest).

Found by the full run of 31 December 2026: the flattest ground of a lake shore was the bottom of the lake, and the film was made there."""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import script3d as S  # noqa: E402

XS = ZS = [float(x) for x in range(-100, 101, 5)]


def lake(x, z):
    """a flat lake bed 3 m down round the middle, a gently uneven shore outside it"""
    return -3.0 if x * x + z * z < 40 ** 2 else 1.0 + 0.004 * abs(x) + 0.05 * ((x + z) % 10 == 0)


class DryStage(unittest.TestCase):
    def setUp(self):
        self.h = {(x, z): lake(x, z) for x in XS for z in ZS}
        self.water = [(x + 1.0, 0.0, z + 1.0) for x in XS for z in ZS if x * x + z * z < 40 ** 2]

    def test_without_the_rule_it_is_the_lake_bed(self):
        x, y, z, _ = S.flattest(XS, ZS, self.h, 2, 6)
        self.assertEqual(y, -3.0)

    def test_dry_and_the_water_behind(self):
        wet = S.under_water(XS, ZS, self.h, self.water)
        x, y, z, _ = S.flattest(XS, ZS, self.h, 2, 6, wet=wet)
        for a in range(-2, 3):
            for b in range(-2, 3):
                self.assertGreater(lake(x + 5 * a, z + 5 * b), 0)
        self.assertTrue(any(lake(x, z - d) < 0 for d in range(10, 61, 5)), 'no water behind the stage')

    def test_no_dry_ground_is_said_plainly(self):
        with self.assertRaisesRegex(SystemExit, 'no dry, flat ground'):
            S.flattest(XS, ZS, self.h, 2, 6, wet={(x, z) for x in XS for z in ZS})


if __name__ == '__main__':
    unittest.main()
