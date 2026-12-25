"""Cloud batch 11: a city street (script3d.py env, biome "city_street").

- `script3d.py check` takes the name;
- the env step makes a street through the stage: a road running away from the camera (+Y) whose top lies on the stage's
  ground, a raised pavement on each side, and a row of plain houses behind each pavement, none of them on the road;
  no trees, no rocks, no rivers;
- the street is the same each time (its houses come from a fixed seed);
- the four old landscapes, the place under water and the volcano gave the same files before and after (checked by hand).
Needs rootcause and sculta for the env part.

Run: <venv python> -m unittest tests.test_city_street
"""
import json, sys, tempfile, unittest
from pathlib import Path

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
            r = run('check', script(td, 'city_street'))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_the_street_is_the_same_each_time(self):
        self.assertEqual(S.street_sculta(), S.street_sculta())
        self.assertEqual(S.street_sculta(), S.CITY_STREET['backdrop'])

    @unittest.skipUnless(have_tools(), 'needs rootcause and sculta')
    def test_the_env_step_makes_a_street(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / 'out'
            r = run('env', script(td, 'city_street', water=True), '--out', out)
            self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
            edir = out / 'env' / 'fair'
            env = json.loads((edir / 'env.json').read_text(encoding='utf-8'))
            self.assertNotIn('water_network', (edir / 'world.rcp').read_text(encoding='utf-8'))
            kinds = [o['kind'] for o in env['objects']]
            self.assertNotIn('tree', kinds)
            self.assertNotIn('rock', kinds)
            back = [o for o in env['objects'] if o['kind'] == 'backdrop']
            self.assertEqual(len(back), 1)
            g = S.Ground.from_json(env['ground'])
            self.assertAlmostEqual(back[0]['pos'][2], g.at(0, 0), places=3, msg='the street sits on the stage ground')
            doc, binc = rc.read_glb(out / back[0]['glb'])
            parts = built('street', td, doc, binc)
        road = parts['road'][0]
        self.assertAlmostEqual(road[:, 1].max(), 0.02, places=3, msg='the road top is the ground')
        self.assertAlmostEqual(road[:, 0].max() - road[:, 0].min(), 7.0, places=3)
        self.assertGreater(-road[:, 2].min(), 70, 'the road runs far away from the camera (stage +Y is glTF -Z)')
        for side in ('l', 'r'):
            pave = parts[f'pavement_{side}'][0]
            self.assertAlmostEqual(pave[:, 1].max(), 0.17, places=3)
            houses = [v for n, (v, _) in parts.items() if n.startswith(f'house_{side}_')]
            self.assertGreaterEqual(len(houses), 6)
            for v in houses:
                self.assertGreater(abs(v[:, 0]).min(), 6.0, 'a house stands behind the pavement, not on the road')
                self.assertGreater(v[:, 1].max(), 6.0)
                self.assertEqual(v[:, 0].max() < 0, side == 'l', 'left houses at -X, right at +X')


if __name__ == '__main__':
    unittest.main(verbosity=2)
