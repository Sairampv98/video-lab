"""Cloud batch 10: a volcano (script3d.py env, biome "volcano").

- `script3d.py check` takes the name;
- the palette is a sky the colour of smoke over dark ground, with the sun's light as on land (sun_from still works);
- the env step makes bare land (no trees, no rivers), and far behind the stage a dark cone standing on the land whose
  crater and streams of lava glow, the streams on the side that faces the stage;
- the four old landscapes and the place under water gave the same files before and after (checked by hand for the commit).
Needs rootcause and sculta for the env part.

Run: <venv python> -m unittest tests.test_volcano
"""
import json, sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'tools'))
import rig_clips as rc  # noqa: E402
import script3d as S  # noqa: E402
from test_sample_props import built  # noqa: E402
from test_under_water import have_tools, run, script  # noqa: E402


class T(unittest.TestCase):
    def test_check_takes_the_name(self):
        with tempfile.TemporaryDirectory() as td:
            r = run('check', script(td, 'volcano'))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_smoke_sky_and_a_sun_that_still_moves(self):
        e = {'biome': 'volcano', 'time_of_day': 'noon'}
        pal = S.env_palette(e, {}, None)
        self.assertEqual(pal['sky_top'], S.VOLCANO['sky_top'])
        self.assertLess(max(pal['ground']), 0.2, 'dark ground')
        self.assertLess(np.ptp(pal['sky_top']), 0.1, 'a grey sky, not a blue one')
        left = S.scene_light(e, pal, {'sun_from': 'left'})['sun_dir']
        right = S.scene_light(e, pal, {'sun_from': 'right'})['sun_dir']
        self.assertNotEqual(left, right)

    @unittest.skipUnless(have_tools(), 'needs rootcause and sculta')
    def test_the_env_step_makes_a_volcano(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / 'out'
            r = run('env', script(td, 'volcano', water=True), '--out', out)
            self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
            edir = out / 'env' / 'fair'
            env = json.loads((edir / 'env.json').read_text(encoding='utf-8'))
            self.assertNotIn('water_network', (edir / 'world.rcp').read_text(encoding='utf-8'))
            self.assertEqual(env['species'], [])
            self.assertFalse([o for o in env['objects'] if o['kind'] == 'tree'], 'bare land')
            back = [o for o in env['objects'] if o['kind'] == 'backdrop']
            self.assertEqual(len(back), 1)
            self.assertGreater(back[0]['pos'][1], 100, 'far behind the stage')
            doc, binc = rc.read_glb(out / back[0]['glb'])
            parts = built('volcano', td, doc, binc)
            cone, lava = parts['volcano'][0], parts['lava'][0]
            self.assertAlmostEqual(cone[:, 1].min(), 0.0, places=3, msg='the cone stands on the land')
            self.assertGreater(cone[:, 1].max(), 30)
            mats = {m['name']: m for m in doc['materials']}
            glow = mats['lava'].get('emissiveFactor', [0, 0, 0])
            self.assertTrue(glow[0] > 0.5 and glow[0] > 3 * glow[2], 'the lava glows orange')
            self.assertLess(max(mats['basalt']['pbrMetallicRoughness']['baseColorFactor'][:3]), 0.15, 'the cone is dark')
            self.assertGreater(lava[:, 2].max(), 30, 'the streams run down the side that faces the stage (glTF +Z)')


if __name__ == '__main__':
    unittest.main(verbosity=2)
