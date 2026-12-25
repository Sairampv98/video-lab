"""Cloud batch 22: rain that stops (rain.gd freeze_t / freeze_at / wave / thaw_t; a rain's "freeze" in the script, tools/rain.py).

White rain on black, 6 m across, seen from the front. From 1.0 s a wave runs out from the left edge at 2 m/s; the drops thaw at 6.0 s.
- Before the freeze, two frames in a row differ (the rain falls).
- At 3.0 s the wave (4 m out, counting depth too) has reached the left part only: there the drops stand still, while on the right they still fall.
- At 5.0 s every drop hangs: two frames in a row are the same.
- After the thaw they fall again.
- A frame is the same however it is reached (drawn first or after others).
- rain.py checks and passes on the freeze; a wrong one gets a plain sentence.

Needs Godot (GODOT in studio.env) for the pictures.
Run: <venv python> -m unittest tests.test_rain_freeze
"""
import json, re, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools'))
from test_tinynedo import godot  # noqa: E402

ADDON = STUDIO / 'tools' / 'previz2godot' / 'godot_addon'
FPS = 24

GD = '''extends SceneTree
var view: SubViewport
var rain
func _initialize() -> void: go.call_deferred()
func at(t: float, path: String) -> void:
	rain.shot_time = t
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	for k in 2: await RenderingServer.frame_post_draw
	view.get_texture().get_image().save_png(path)
func go() -> void:
	view = SubViewport.new(); view.size = Vector2i(480, 270); view.own_world_3d = true; root.add_child(view)
	var env := WorldEnvironment.new(); env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR; env.environment.background_color = Color.BLACK; view.add_child(env)
	var cam := Camera3D.new(); cam.fov = 40.0; view.add_child(cam); cam.look_at_from_position(Vector3(0, 2, 9), Vector3(0, 2, 0), Vector3.UP)
	rain = load("res://rain.gd").new()
	rain.seed = 5; rain.centre = Vector2.ZERO; rain.size = 6.0; rain.rate = 120.0; rain.speed = 7.0; rain.high = 4.0
	rain.drop_mm = 4.0; rain.streak = 0.04; rain.colour = Color(1, 1, 1, 1)
	rain.freeze_t = 1.0; rain.freeze_at = Vector2(-3.0, 0.0); rain.wave = 2.0; rain.thaw_t = 6.0
	view.add_child(rain)
	var f := 1.0 / 24.0
	await at(3.0, "late_first.png")
	for t in [0.5, 0.5 + f, 3.0, 3.0 + f, 5.0, 5.0 + f, 6.5, 6.5 + f]:
		await at(t, "t_%.4f.png" % t)
	print("FREEZE ", JSON.stringify({"ok": true, "drops": rain.drops})); quit()
'''


def img(d, name):
    return np.asarray(Image.open(d / name).convert('L')).astype(int)


def moved(a, b, cols=slice(None)):
    """share of pixels in the rain's rows (and the given columns) that changed by more than 40 levels"""
    rows = slice(45, 225)
    return float((np.abs(a[rows, cols] - b[rows, cols]) > 40).mean())


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class Freeze(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        shutil.copy(ADDON / 'rain.gd', cls.tmp)
        (cls.tmp / 'go.gd').write_text(GD, encoding='utf-8')
        (cls.tmp / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n[rendering]\nrenderer/rendering_method="forward_plus"\n', encoding='utf-8')
        r = sp.run([str(godot()), '--path', str(cls.tmp), '--script', 'res://go.gd'], capture_output=True, timeout=300, cwd=cls.tmp)
        cls.log = (r.stdout + r.stderr).decode('utf-8', 'replace')
        m = re.search(r'^FREEZE (\{.*\})', cls.log, re.M)
        cls.got = json.loads(m[1]) if m else None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        if re.search(r'no GPU device|Unable to create|no display|Can.t open display', self.log, re.I):
            self.skipTest('no GPU or no window here')
        self.assertIsNotNone(self.got, self.log[-2500:])
        self.f = 1.0 / FPS

    def pair(self, t):
        return img(self.tmp, f't_{t:.4f}.png'), img(self.tmp, f't_{t + self.f:.4f}.png')

    def test_falls_before_the_freeze(self):
        self.assertGreater(moved(*self.pair(0.5)), 0.003)

    def test_behind_the_wave_still_ahead_falling(self):
        a, b = self.pair(3.0)
        left, right = moved(a, b, slice(117, 180)), moved(a, b, slice(300, 363))   # x -3 .. -1.5 and 1.5 .. 3
        self.assertLess(left, 0.0005, f'behind the wave: {left}')
        self.assertGreater(right, 0.003, f'ahead of it: {right}')

    def test_all_hang_then_fall_again(self):
        self.assertLess(moved(*self.pair(5.0)), 0.0002)
        self.assertGreater(moved(*self.pair(6.5)), 0.003)

    def test_same_however_reached(self):
        self.assertTrue(np.array_equal(img(self.tmp, 'late_first.png'), img(self.tmp, 't_3.0000.png')))


class Script(unittest.TestCase):
    def test_checks_and_passes_on(self):
        import rain as RN
        d = {'environments': [{'id': 'e', 'rain': {'rate': 60, 'freeze': {'at_s': 3, 'thaw_s': 2}}}], 'scenes': []}
        self.assertTrue(any('thaw_s must come after at_s' in x for x in RN.problems(d)))
        d['environments'][0]['rain']['freeze'] = {'at_s': 3, 'when': 1}
        self.assertTrue(any('"when" is not a freeze key' in x for x in RN.problems(d)))
        d['environments'][0]['rain']['freeze'] = {'at_s': 3, 'at': [1, 2], 'thaw_s': 6}
        self.assertEqual(RN.problems(d), [])
        o = RN.shot_object({'rain': d['environments'][0]['rain']}, {}, [], lambda x, y: 0.0, [], [0, 0, 0], Path('.'))
        self.assertEqual(o['rain']['freeze'], {'at_s': 3.0, 'at': [1.0, 2.0], 'wave_mps': 12.0, 'thaw_s': 6.0})
        src = (ADDON / 'build_scene.gd').read_text(encoding='utf-8')
        self.assertIn('it.freeze_t = float(fz["at_s"])', src)


if __name__ == '__main__':
    unittest.main(verbosity=2)
