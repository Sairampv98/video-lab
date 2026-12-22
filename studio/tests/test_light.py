"""The light of a scene built from a video script: its time of day, and where the sun stands."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import script3d as S      # noqa: E402

PAL = {'sun_dir': [0, -1, 0], 'sun_color': [1, 1, 1], 'sun_energy': 1.7, 'sky_top': [0.4, 0.5, 0.7], 'sky_horizon': [0.7, 0.8, 0.9],
       'ambient_energy': 0.55, 'fog_color': [0.7, 0.8, 0.9]}


class Light(unittest.TestCase):
    def test_a_scene_has_its_own_time_of_day(self):
        place = {'time_of_day': 'noon'}
        noon, night = S.scene_light(place, PAL, {}), S.scene_light(place, PAL, {'time_of_day': 'night'})
        self.assertEqual(noon['sky_top'], PAL['sky_top'], 'the place as it was made')
        self.assertLess(night['sun_energy'], noon['sun_energy']); self.assertLess(sum(night['sky_top']), sum(noon['sky_top']))
        self.assertEqual(PAL['sun_energy'], 1.7, 'the place itself is not changed')

    def test_the_sun_lights_faces_unless_told_otherwise(self):
        # Godot's axes: the default camera stands at +Z, so light that travels to -Z falls on what the camera sees
        self.assertLess(S.scene_light({}, PAL, {})['sun_dir'][2], 0)
        self.assertGreater(S.scene_light({}, PAL, {'sun_from': 'back'})['sun_dir'][2], 0)
        self.assertGreater(S.scene_light({'sun_from': 'back'}, PAL, {})['sun_dir'][2], 0)
        self.assertLess(S.scene_light({'sun_from': 'back'}, PAL, {'sun_from': 'front'})['sun_dir'][2], 0, 'the scene wins')

    def test_original_gives_the_light_from_before_sun_from(self):
        own = S.scene_light({}, dict(PAL, fill=0.9), {'sun_from': 'original'})
        self.assertEqual(own['sun_dir'], PAL['sun_dir'], "where the place's own sky puts the sun")
        self.assertNotIn('fill', own, 'and no fill from the camera')
        self.assertEqual(S.scene_light({'sun_from': 'original'}, PAL, {})['sun_dir'], PAL['sun_dir'], 'for the whole place')
        self.assertNotEqual(S.scene_light({'sun_from': 'original'}, PAL, {'sun_from': 'front'})['sun_dir'], PAL['sun_dir'], 'the scene wins')
        night = S.scene_light({'time_of_day': 'noon'}, PAL, {'sun_from': 'original', 'time_of_day': 'night'})
        self.assertLess(night['sun_energy'], PAL['sun_energy'], "a scene's own time of day still counts")
        self.assertIn('fill', S.scene_light({}, PAL, {}), 'the new light stays the default')


if __name__ == '__main__':
    unittest.main()
