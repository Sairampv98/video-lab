"""Cloud batch 38: rain's bead size and colour from the script (tools/rain.py "bead_mm" and "colour"; rain.gd bead_mm).

Rain on black, 6 m across, seen from the front; at 1.0 s a fast wave stops every drop, and at 3.0 s they all hang.
- With "bead_mm": 12 more pixels are bright than with the default bead (as wide as the drop's streak, a few pixels).
- With a red "colour" the drops are red.
- Without the two settings the rain is drawn as before: no bead or colour reaches rain.gd, and its default is the same
  picture as bead_mm 0.
- rain.py checks the two settings and passes them on.
Needs Godot (GODOT in studio.env) for the pictures.
Run: <venv python> -m unittest tests.test_rain_beads
"""
import json, re, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path[:0] = [str(HERE), str(STUDIO / 'tools')]
import rain as RN  # noqa: E402
from test_tinynedo import godot  # noqa: E402

ADDON = STUDIO / 'tools' / 'previz2godot' / 'godot_addon'

GD = '''extends SceneTree
func _initialize() -> void: go.call_deferred()
func one(bead: float, col: Color, set_bead: bool, path: String) -> void:
	var view := SubViewport.new(); view.size = Vector2i(480, 270); view.own_world_3d = true; root.add_child(view)
	var env := WorldEnvironment.new(); env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR; env.environment.background_color = Color.BLACK; view.add_child(env)
	var cam := Camera3D.new(); cam.fov = 40.0; view.add_child(cam); cam.look_at_from_position(Vector3(0, 2, 9), Vector3(0, 2, 0), Vector3.UP)
	var rain = load("res://rain.gd").new()
	rain.seed = 5; rain.centre = Vector2.ZERO; rain.size = 6.0; rain.rate = 120.0; rain.speed = 7.0; rain.high = 4.0
	rain.drop_mm = 2.0; rain.colour = col
	if set_bead: rain.bead_mm = bead
	rain.freeze_t = 1.0; rain.freeze_at = Vector2(0.0, 0.0); rain.wave = 50.0
	view.add_child(rain)
	rain.shot_time = 3.0
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	for k in 3: await RenderingServer.frame_post_draw
	view.get_texture().get_image().save_png(path)
	view.queue_free()
func go() -> void:
	await one(0.0, Color(1, 1, 1, 1), false, "default.png")
	await one(0.0, Color(1, 1, 1, 1), true, "zero.png")
	await one(12.0, Color(1, 1, 1, 1), true, "big.png")
	await one(0.0, Color(1, 0.1, 0.1, 1), false, "red.png")
	print("BEADS done"); quit()
'''


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class Beads(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        shutil.copy(ADDON / 'rain.gd', cls.tmp)
        (cls.tmp / 'go.gd').write_text(GD, encoding='utf-8')
        (cls.tmp / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n[rendering]\nrenderer/rendering_method="forward_plus"\n', encoding='utf-8')
        r = sp.run([str(godot()), '--path', str(cls.tmp), '--script', 'res://go.gd'], capture_output=True, timeout=300, cwd=cls.tmp)
        cls.log = (r.stdout + r.stderr).decode('utf-8', 'replace')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        if re.search(r'no GPU device|Unable to create|no display|Can.t open display', self.log, re.I):
            self.skipTest('no GPU or no window here')
        self.assertIn('BEADS done', self.log, self.log[-2500:])

    def pic(self, n):
        return np.asarray(Image.open(self.tmp / f'{n}.png').convert('RGB')).astype(int)

    def test_a_bigger_bead_lights_more_pixels(self):
        bright = lambda a: int((a.max(axis=2) > 60).sum())     # noqa: E731
        small, big = bright(self.pic('default')), bright(self.pic('big'))
        self.assertGreater(small, 20, small)
        self.assertGreater(big, 1.5 * small, (small, big))

    def test_the_colour_is_the_drops(self):
        a = self.pic('red')
        lit = a.max(axis=2) > 60
        self.assertGreater(lit.sum(), 20)
        r, g, b = (a[..., i][lit].mean() for i in range(3))
        self.assertGreater(r, 2 * max(g, b), (r, g, b))

    def test_the_default_is_as_before(self):
        self.assertTrue(np.array_equal(self.pic('default'), self.pic('zero')))


class Script(unittest.TestCase):
    def test_checks_and_passes_on(self):
        d = {'environments': [{'id': 'e', 'rain': {'bead_mm': 50, 'colour': [1, 0, 2]}}], 'scenes': []}
        e = RN.problems(d)
        self.assertTrue(any('bead_mm must be a number from 0.3 to 30' in x for x in e), e)
        self.assertTrue(any('colour is [r, g, b]' in x for x in e), e)
        env = {'id': 'e', 'rain': {'bead_mm': 6, 'colour': [0.2, 0.4, 0.9]}, 'set_pieces': []}
        o = RN.shot_object(env, {}, [], lambda x, y: 0.0, [], [0, 0, 0], Path('.'))['rain']
        self.assertEqual(o['bead_mm'], 6.0)
        self.assertEqual(o['colour'], [0.2, 0.4, 0.9, 0.45])
        plain = RN.shot_object({'id': 'e', 'rain': {'rate': 60}, 'set_pieces': []}, {}, [], lambda x, y: 0.0, [], [0, 0, 0], Path('.'))['rain']
        self.assertNotIn('bead_mm', plain)
        self.assertNotIn('colour', plain)


if __name__ == '__main__':
    unittest.main(verbosity=2)
