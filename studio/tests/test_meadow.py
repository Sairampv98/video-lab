"""The meadow (step 8c): tools/meadow.py writes it into a shot, previz2godot/godot_addon/meadow.gd plants and moves it."""
import json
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
import meadow as MD              # noqa: E402
from test_tinynedo import godot  # noqa: E402


class InTheScript(unittest.TestCase):
    def test_mistakes_are_named(self):
        d = {'environments': [{'id': 'park', 'meadow': {'blades_per_m2': -3, 'grass': 'green', 'flowerz': 2}}]}
        e = MD.problems(d)
        self.assertTrue(any('blades_per_m2' in x for x in e) and any('grass' in x for x in e) and any('flowerz' in x for x in e), e)
        self.assertEqual(MD.problems({'environments': [{'id': 'park', 'meadow': {}}]}), [])

    def test_the_shot_object_stands_on_the_land_and_keeps_set_pieces_bare(self):
        env = {'id': 'park', 'clearing_m': 10, 'meadow': {'height_m': 0.5}}
        objs = [{'kind': 'set_piece', 'id': 'castle', 'pos': [2.0, 1.0, 0], 'radius': 3.0}, {'kind': 'tree', 'pos': [5, 5, 0]}]
        cam = [{'position': [0, -6, 1.0]}, {'position': [2, -6, 1.4]}]
        o = MD.shot_object(env, objs, lambda x, y: 0.1 * x, cam, [1.0, 0.0, 2.0], 0.5)['meadow']
        self.assertEqual(o['size_m'], 16.0, 'the clearing and some more')
        self.assertEqual(len(o['grid']), MD.GRID * MD.GRID)
        self.assertAlmostEqual(o['grid'][0], 0.1 * -8.0, places=4); self.assertAlmostEqual(o['grid'][MD.GRID - 1], 0.1 * 8.0, places=4)
        self.assertEqual(o['clear'], [[2.0, 1.0, 3.0]])
        self.assertEqual(o['eye'], [1.0, -6.0, 1.2])
        self.assertEqual((o['wind'], o['gusts'], o['height_m']), ([1.0, 0.0, 2.0], 0.5, 0.5))

    def test_far_from_the_camera_fewer_blades_are_planted(self):
        base = {'near_m': 6.0, 'size_m': 40.0, 'blades_per_m2': 300.0, 'centre': [0, 0], 'most': 10 ** 7}
        n = MD.planted({**base, 'eye': [0, 0, 1]})
        self.assertLess(n, 0.3 * 300 * 40 * 40, 'less than a third of a full field')
        self.assertGreater(n, 300 * 3.14 * 36, 'and the near circle is full')


GD = '''extends SceneTree
var view: SubViewport
func _initialize() -> void: go.call_deferred()
func shot() -> Image:
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	return view.get_texture().get_image()
func apart(a: Image, b: Image) -> float:
	var n := 0
	for y in range(0, a.get_height(), 2):
		for x in range(0, a.get_width(), 2):
			if (a.get_pixel(x, y) - b.get_pixel(x, y)).get_luminance() > 0.02 or (b.get_pixel(x, y) - a.get_pixel(x, y)).get_luminance() > 0.02: n += 1
	return float(n) / (a.get_width() * a.get_height() / 4.0)
func make(wind: Vector3) -> Node3D:
	var m: Node3D = load("res://meadow.gd").new()
	m.seed = 3; m.size = 6.0; m.density = 400.0; m.height = 0.4; m.flowers = 10.0; m.near = 2.0; m.eye = Vector3(0, -3, 0.3)
	m.wind = wind; m.gusts = 0.5; m.grid_n = 3; m.grid = PackedFloat32Array([0, 0, 0, 0.3, 0.3, 0.3, 0.6, 0.6, 0.6]); m.clear = [[0.0, 2.0, 1.0]]
	return m
func go() -> void:
	view = SubViewport.new(); view.size = Vector2i(200, 120); view.own_world_3d = true; root.add_child(view)
	var cam := Camera3D.new(); cam.position = Vector3(0, 0.4, 3.2); cam.rotation_degrees = Vector3(-8, 0, 0); view.add_child(cam)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-20, 160, 0); view.add_child(sun)
	var env := WorldEnvironment.new(); env.environment = Environment.new(); env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.6, 0.7, 0.9); view.add_child(env)
	var out := {}
	var still := make(Vector3.ZERO); view.add_child(still)
	out["blades"] = still.blades; out["heads"] = still.heads
	var mm: MultiMesh = still.get_node("Blades").multimesh
	var worst := 0.0; var bare := 0; var far_n := 0; var near_n := 0
	for i in mm.instance_count:
		var o := mm.get_instance_transform(i).origin
		worst = maxf(worst, absf(o.y - still.ground_at(o.x, -o.z)))
		if Vector2(o.x, -o.z - 2.0).length() < 1.0: bare += 1
		var d := Vector2(o.x, -o.z + 3.0).length()
		if d < 2.0: near_n += 1
		elif d > 4.0: far_n += 1
	out["ground_err"] = worst; out["in_bare"] = bare; out["near_n"] = near_n; out["far_n"] = far_n
	var near_a := 0.0; var far_a := 0.0                        # the areas of those two parts of the field, counted on a grid
	for j in 120:
		for i in 120:
			var p := Vector2(-3.0 + (i + 0.5) * 0.05, -3.0 + (j + 0.5) * 0.05)
			var d2 := (p - Vector2(0, -3)).length()
			if Vector2(p.x, p.y - 2.0).length() < 1.0: continue
			if d2 < 2.0: near_a += 0.0025
			elif d2 > 4.0: far_a += 0.0025
	out["near_a"] = near_a; out["far_a"] = far_a
	still.shot_time = 1.0; var s1 := await shot()
	still.shot_time = 2.0; var s2 := await shot()
	out["still_moves"] = apart(s1, s2)
	still.free()
	var windy := make(Vector3(5, 0, 0)); view.add_child(windy)
	windy.shot_time = 1.0; var w1 := await shot()
	windy.shot_time = 2.0; var w2 := await shot()
	windy.shot_time = 1.0; var w3 := await shot()
	out["windy_moves"] = apart(w1, w2); out["windy_again"] = apart(w1, w3)
	var again := make(Vector3(5, 0, 0)); view.add_child(again); out["same_planting"] = again.blades == windy.blades and again.blades > 0
	print("MEADOW ", JSON.stringify(out)); quit()
'''


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class InGodot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        shutil.copy(STUDIO / 'tools' / 'previz2godot' / 'godot_addon' / 'meadow.gd', cls.tmp)
        (cls.tmp / 'go.gd').write_text(GD, encoding='utf-8')
        (cls.tmp / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n[rendering]\nrenderer/rendering_method="forward_plus"\n', encoding='utf-8')
        r = sp.run([str(godot()), '--path', str(cls.tmp), '--script', 'res://go.gd'], capture_output=True, timeout=180)
        cls.log = (r.stdout + r.stderr).decode('utf-8', 'replace')
        m = re.search(r'^MEADOW (\{.*\})', cls.log, re.M)
        cls.got = json.loads(m[1]) if m else None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        if re.search(r'no GPU device|Unable to create|no display|Can.t open display', self.log, re.I):
            self.skipTest('no GPU or no window here')
        self.assertNotIn('SHADER ERROR', self.log, self.log[-1500:])
        self.assertIsNotNone(self.got, self.log[-2000:])

    def test_it_is_planted_on_the_ground_and_not_in_the_bare_circle(self):
        g = self.got
        self.assertGreater(g['blades'], 2000); self.assertGreater(g['heads'], 10)
        self.assertLess(g['ground_err'], 1e-4, 'every blade stands on the land')
        self.assertEqual(g['in_bare'], 0)
        self.assertTrue(g['same_planting'], 'the same seed plants the same field')

    def test_far_from_the_camera_it_is_thinner(self):
        g = self.got
        near, far = g['near_n'] / g['near_a'], g['far_n'] / g['far_a']
        self.assertGreater(near, 340, f'as thick as asked near the camera: {near:.0f} a square metre')
        self.assertLess(far, 0.4 * near, f'past twice the near distance, under (2 m / 4 m)^2 of it and some: {far:.0f}')

    def test_it_moves_only_in_the_wind_and_a_moment_looks_the_same_again(self):
        g = self.got
        self.assertLess(g['still_moves'], 0.001)
        self.assertGreater(g['windy_moves'], 0.02)
        self.assertEqual(g['windy_again'], 0.0)


if __name__ == '__main__':
    unittest.main()
