"""A place's ecosystem scatters boulders as well as trees: they become rocks, never trees (a temperate place failed with
"unknown species granite_boulder" in rootcause whenever a boulder was among the nearest instances)."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import script3d as S3  # noqa: E402


def inst(species, x, y, h=2.6):
    return {'species': species, 'position': [x, 0.0, y], 'height_m': h, 'scale': 1.0, 'yaw_deg': 0.0}


class Boulders(unittest.TestCase):
    def test_a_boulder_is_a_rock_of_its_preset_and_a_plant_is_not(self):
        self.assertEqual(S3.boulder_preset('granite_boulder'), 'granite')
        self.assertEqual(S3.boulder_preset('basalt_boulder'), 'basalt')
        self.assertIsNone(S3.boulder_preset('european_beech'))

    def test_boulders_never_go_in_with_the_trees(self):
        stage = lambda x, y, z: [x, z, 0.0]
        many = [inst('european_beech', 20 + i, 0) for i in range(10)] + [inst('granite_boulder', 18, 1), inst('scots_pine', 30, 0),
                                                                       inst('granite_boulder', 5, 0)]   # the last is in the clearing
        trees, boulders = S3.forest_parts(many, stage, 14, [], 70)
        self.assertEqual([t[2]['species'] for t in boulders], ['granite_boulder'])
        self.assertNotIn('granite_boulder', {t[2]['species'] for t in trees})
        self.assertEqual(len(trees), 11)
        self.assertEqual([round(t[0]) for t in trees][:2], [20, 21], 'nearest first')

    def test_the_cap_still_holds_and_the_set_pieces_keep_their_room(self):
        stage = lambda x, y, z: [x, z, 0.0]
        many = [inst('european_beech', 20 + i, 0) for i in range(10)]
        trees, _ = S3.forest_parts(many, stage, 14, [{'pos': [20, 0, 0], 'radius': 1.0}], 5)
        self.assertEqual(len(trees), 5)
        self.assertTrue(all(abs(t[1][0] - 20) >= 4 for t in trees))


if __name__ == '__main__':
    unittest.main()
