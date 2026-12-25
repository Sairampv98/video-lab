"""Cloud batch 9: a place under water (script3d.py env, biome "under_water").

- `script3d.py check` takes the new name and still turns down one it does not know;
- the env step makes a sea bed (rootcause's temperate land, no rivers even if asked), water plants built with sculta where
  the land's trees would stand, and a palette with a dense blue fog and the sun straight above;
- every scene keeps the light from above, whatever its sun_from says;
- a place on land is made as before: its palette has none of the water's colours, and its world asks rootcause for its
  own biome (the four old landscapes gave the same files before and after the change, checked by hand for the commit).
Needs rootcause and sculta; the env part is skipped without them.

Run: <venv python> -m unittest tests.test_under_water
"""
import copy, json, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import script3d as S  # noqa: E402

BASE = json.loads((STUDIO / 'projects' / 'anim_check' / 'script.json').read_text(encoding='utf-8'))


def script(td, biome, water=False):
    d = copy.deepcopy(BASE)
    d['environments'][0].update(biome=biome, water=water)
    d['scenes'] = d['scenes'][:1]
    d['scenes'][0].update(cast=[], vo=[{'who': 'narrator', 'text': 'Down here the light comes from above.'}])
    d['scenes'][0].pop('contacts', None)
    d.update(characters=[], props=[], voices={'narrator': 'am_michael'})
    f = Path(td) / f'{biome}.json'
    f.write_text(json.dumps(d), encoding='utf-8')
    return f


def run(*args):
    return sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'script3d.py'), *map(str, args)], capture_output=True, text=True)


def have_tools():
    try:
        return Path(S.prog('ROOTCAUSE', S.BIN / f'rootcause{S.EXE}')).exists() and (S.BIN / f'sculta{S.EXE}').exists()
    except SystemExit:
        return False


class T(unittest.TestCase):
    def test_check_takes_the_name(self):
        with tempfile.TemporaryDirectory() as td:
            r = run('check', script(td, 'under_water'))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            r = run('check', script(td, 'under_the_sea'))
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('under_water', r.stdout)

    def test_the_light_comes_from_above_in_every_scene(self):
        e = {'biome': 'under_water', 'time_of_day': 'noon', 'sun_from': 'left'}
        pal = S.scene_light(e, S.env_palette(e, {}, None), {'sun_from': 'right'})
        self.assertEqual(pal['sun_dir'], S.UNDER_WATER['sun_dir'])
        self.assertLess(pal['sun_dir'][1], -0.95)
        land = S.scene_light({'biome': 'temperate'}, S.env_palette({'biome': 'temperate'}, {}, None), {'sun_from': 'right'})
        self.assertNotEqual(land['sun_dir'], S.UNDER_WATER['sun_dir'])
        self.assertNotEqual(land['fog_color'], S.UNDER_WATER['fog_color'])

    @unittest.skipUnless(have_tools(), 'needs rootcause and sculta')
    def test_the_env_step_makes_a_sea_bed(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / 'out'
            r = run('env', script(td, 'under_water', water=True), '--out', out)
            self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
            edir = out / 'env' / 'fair'
            env = json.loads((edir / 'env.json').read_text(encoding='utf-8'))
            world = (edir / 'world.rcp').read_text(encoding='utf-8')
            self.assertIn('biome="temperate"', world)
            self.assertNotIn('water_network', world, 'no rivers under the sea')
            self.assertFalse((edir / 'water.glb').exists())
            self.assertEqual(env['species'], ['kelp'])
            plants = [o for o in env['objects'] if o['kind'] == 'tree']
            self.assertGreater(len(plants), 10)
            self.assertTrue(all('tree_kelp_' in o['glb'] and (out / o['glb']).exists() for o in plants))
            o = env['outdoor']
            self.assertGreater(o['fog_density'], 0.02, 'the fog hides the distance')
            self.assertGreater(o['fog_color'][2], o['fog_color'][0] * 3, 'and is blue')
            self.assertLess(o['sun_dir'][1], -0.95, 'the light comes from above')
            # a place on land asks rootcause for its own biome and keeps its water
            r = run('env', script(td, 'tropical', water=True), '--out', Path(td) / 'land')
            self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
            world = (Path(td) / 'land' / 'env' / 'fair' / 'world.rcp').read_text(encoding='utf-8')
            self.assertIn('biome="tropical"', world)
            self.assertIn('water_network', world)


if __name__ == '__main__':
    unittest.main(verbosity=2)
