"""Mist with shafts of sun (step 8c): tools/mist.py, the outdoor look's volumetric fog (shot_look.gd), and the warm-up frame that
render.py draws and throws away, because the first frame Godot draws has the mist without the sun's shadows in it."""
import json
import os
import re
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools')); sys.path.insert(0, str(HERE))
import mist as MI                # noqa: E402
from test_tinynedo import godot  # noqa: E402


class InTheScript(unittest.TestCase):
    def test_mistakes_are_named_and_a_scene_wins_over_its_place(self):
        d = {'environments': [{'id': 'park', 'mist': {'density': 3, 'colour': '#fff'}}], 'scenes': [{'id': 's1', 'mist': 'thick'}]}
        e = MI.problems(d)
        self.assertTrue(any('density' in x for x in e) and any('colour' in x for x in e) and any('s1' in x for x in e), e)
        env = {'mist': {'density': 0.03, 'height_m': 4}}
        self.assertEqual(MI.of(env, {})['density'], 0.03)
        self.assertIsNone(MI.of(env, {'mist': False}), 'false clears it in one scene')
        self.assertEqual(MI.of({}, {'mist': {'shafts': 3}})['shafts'], 3.0)
        self.assertTrue(MI.wanted({'environments': [env], 'scenes': []}))

    def test_the_scene_light_carries_it_and_the_shot_needs_forward_plus(self):
        import script3d as S3
        pal = S3.scene_light({'time_of_day': 'morning', 'mist': {'density': 0.02}}, {'sky_horizon': [0.8, 0.8, 0.8]}, {})
        self.assertEqual(pal['mist']['density'], 0.02)
        from types import SimpleNamespace
        s = SimpleNamespace(d={'environments': [{'mist': {'density': 0.02}}], 'scenes': [], 'characters': []})
        self.assertEqual(S3.renderer_of(s), 'forward_plus')


FAKE = r'''import json, os, sys
from pathlib import Path
from PIL import Image
a = sys.argv[1:]
movie = Path(a[a.index('--write-movie') + 1]); fps = int(a[a.index('--fixed-fps') + 1])
user = a[a.index('--') + 1:] if '--' in a else []
start, to = int(user[user.index('--from') + 1]), int(user[user.index('--to') + 1])
sub = int(user[user.index('--sub') + 1]) if '--sub' in user else 1
n = (to - start + 1) * sub + (1 if '--warm' in user else 0)
Path(os.environ['FAKE_LOG']).write_text(json.dumps(user))
for i in range(n):                                   # frame i shows its own number as its grey value
    v = 200 if ('--warm' in user and i == 0) else 10 * i
    Image.new('RGB', (4, 4), (v, v, v)).save(movie.with_name(f'frame{i:08d}.png'))
'''


class WarmUp(unittest.TestCase):
    """render.py draws one frame first and throws it away (a fake Godot that writes numbered frames)"""

    def run_render(self, *extra):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / 'proj' / 'shots').mkdir(parents=True)
            (t / 'proj' / 'shots' / 's.godot.json').write_text(json.dumps({'fps': 24, 'frames': 10}))
            fake = t / 'godot.py'; fake.write_text(FAKE)
            if os.name == 'nt':                          # Windows starts no shell script
                sh = t / 'godot.cmd'; sh.write_text(f'@"{sys.executable}" "{fake}" %*\n')
            else:
                sh = t / 'godot.sh'; sh.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{fake}" "$@"\n'); sh.chmod(0o755)
            env = dict(os.environ, GODOT=str(sh), FAKE_LOG=str(t / 'log.json'), STUDIO_TIMINGS=str(t / 'timings.jsonl'))
            r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'previz2godot' / 'render.py'), '--project', str(t / 'proj'), '--shot', 's',
                        '--from', '2', '--to', '4', '--res', '8x8', '--out', str(t / 'out'), '--name', 'x', '--min-free-gb', '0', *extra],
                       capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            from PIL import Image
            vals = [Image.open(p).getpixel((0, 0))[0] for p in sorted((t / 'out' / 'x').glob('frame*.png'))]
            return vals, json.loads((t / 'log.json').read_text())

    def test_the_first_frame_drawn_is_thrown_away(self):
        vals, user = self.run_render()
        self.assertIn('--warm', user)
        self.assertEqual(vals, [10, 20, 30], 'the three frames asked for, without the warm-up (200)')

    def test_with_sub_frames_too(self):
        vals, user = self.run_render('--sub', '2')
        self.assertEqual(len(vals), 3)
        self.assertNotIn(200, vals)

    def test_it_can_be_left_out(self):
        vals, user = self.run_render('--no-warm')
        self.assertNotIn('--warm', user); self.assertEqual(vals, [0, 10, 20])


GD = '''extends SceneTree
func _initialize() -> void: go.call_deferred()
func go() -> void:
	var root3 := Node3D.new(); root.add_child(root3)
	var cam := Camera3D.new(); root3.add_child(cam)
	var look = load("res://shot_look.gd").new(); look._cam = cam
	var env := Environment.new(); var sun := DirectionalLight3D.new(); root3.add_child(sun)
	look._mist(root3, env, sun, {"density": 0.05, "height_m": 2.5, "shafts": 3.0, "foot": 1.0}, Color(0.9, 0.9, 0.95))
	var fv: FogVolume = root3.get_node("Mist")
	print("MIST ", JSON.stringify({"on": env.volumetric_fog_enabled, "global": env.volumetric_fog_density, "reproject": env.volumetric_fog_temporal_reprojection_enabled,
		"shafts": sun.light_volumetric_fog_energy, "density": (fv.material as FogMaterial).density, "falloff": (fv.material as FogMaterial).height_falloff,
		"bottom": fv.position.y - fv.size.y / 2.0}))
	quit()
'''


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class InGodot(unittest.TestCase):
    def test_the_outdoor_look_makes_a_volume_of_mist_that_needs_no_earlier_frame(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copy(STUDIO / 'tools' / 'previz2godot' / 'godot_addon' / 'shot_look.gd', tmp)
            (tmp / 'go.gd').write_text(GD, encoding='utf-8')
            (tmp / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n', encoding='utf-8')
            r = sp.run([str(godot()), '--headless', '--path', str(tmp), '--script', 'res://go.gd'], capture_output=True, timeout=120)
            log = (r.stdout + r.stderr).decode('utf-8', 'replace')
            m = re.search(r'^MIST (\{.*\})', log, re.M)
            self.assertIsNotNone(m, log[-1500:])
            g = json.loads(m[1])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        self.assertTrue(g['on']); self.assertEqual(g['global'], 0.0)
        self.assertFalse(g['reproject'], 'no blending with earlier frames')
        self.assertEqual(g['shafts'], 3.0); self.assertAlmostEqual(g['density'], 0.05, places=5)
        self.assertAlmostEqual(g['falloff'], 1 / 2.5, places=5)
        self.assertAlmostEqual(g['bottom'], 1.0, places=4, msg='it lies on the land')


if __name__ == '__main__':
    unittest.main()
