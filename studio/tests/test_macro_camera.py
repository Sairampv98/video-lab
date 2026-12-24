"""The macro camera (step 8c): a real lens with a focus that follows a subject and pulls from one to another, and motion blur
from sub-frames. tools/lens.py, previz2godot/shotspec.py Spec.focus, script3d.lens_of, shot_look.gd's lens, shot_driver.gd's
sub-frame times and previz2godot/subframes.py."""
import json
import math
import re
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools')); sys.path.insert(0, str(STUDIO / 'tools' / 'previz2godot')); sys.path.insert(0, str(HERE))
import lens as LN                # noqa: E402
import shotspec as SS            # noqa: E402
import subframes as SF           # noqa: E402
from test_tinynedo import godot  # noqa: E402

ADDON = STUDIO / 'tools' / 'previz2godot' / 'godot_addon'


def spec(keys):
    return {'format': 'shotspec/1', 'id': 'm', 'title': 'macro', 'fps': 24, 'duration_s': 4.0, 'up': 'z', 'units': 'm', 'source': {},
            'floor': True, 'camera': {'sensor_mm': 36, 'keys': keys},
            'objects': [{'name': 'Bee', 'parent': None, 'pos': [0, 0, 0], 'rot': [0, 0, 0], 'group': 'lead',
                         'shapes': [{'prim': 'box', 'size': [0.02, 0.02, 0.02], 'at': [0, 0, 0], 'rot': [0, 0, 0], 'color': '#C9A66B'}]},
                        {'name': 'Dog', 'parent': None, 'pos': [0, 3, 0], 'rot': [0, 0, 0], 'group': 'lead',
                         'shapes': [{'prim': 'box', 'size': [0.5, 0.5, 0.5], 'at': [0, 0, 0.25], 'rot': [0, 0, 0], 'color': '#8899AA'}]}],
            'tracks': [{'object': 'Bee', 'prop': 'pos', 'keys': [[0.0, [0, 0, 0], 'linear'], [4.0, [0, 1, 0], 'linear']]}],
            'labels': [], 'events': []}


class Lens(unittest.TestCase):
    def test_thin_lens_numbers(self):
        H = LN.hyperfocal(50, 8)
        self.assertAlmostEqual(H, (2500 / (8 * 0.024) + 50) / 1000, places=6)          # 13.07 m
        near, far = LN.limits(50, 8, H)
        self.assertTrue(math.isinf(far)); self.assertAlmostEqual(near, H / 2, delta=0.03)
        n1, f1 = LN.limits(100, 2.8, 0.3)
        self.assertLess(f1 - n1, 0.002, 'a 100 mm lens at f/2.8 a third of a metre away is sharp over less than 2 mm')
        self.assertEqual(LN.disc(50, 2.8, 3.0, 3.0), 0.0)
        self.assertGreater(LN.disc(50, 1.4, 3.0, 1e6), LN.disc(50, 8, 3.0, 1e6) * 5, 'a wider aperture blurs the background more')


class Focus(unittest.TestCase):
    def test_the_focus_follows_a_subject_and_pulls_to_another(self):
        keys = [{'t': 0.0, 'position': [0, -0.3, 0], 'target': [0, 0, 0], 'lens': 100, 'focus_on': 'Bee', 'f_stop': 2.8},
                {'t': 2.0, 'position': [0, -0.3, 0], 'target': [0, 0, 0], 'lens': 100, 'focus_on': 'Bee', 'easing': 'linear'},
                {'t': 3.0, 'position': [0, -0.3, 0], 'target': [0, 0, 0], 'lens': 100, 'focus_on': 'Dog', 'focus_up': 0.25}]
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'm.shotspec.json'; p.write_text(json.dumps(spec(keys)))
            s = SS.Spec(p)
            self.assertAlmostEqual(s.focus(0.0)[0], 0.3, places=4)
            self.assertAlmostEqual(s.focus(1.0)[0], 0.3 + 0.25, places=4, msg='it follows the bee as it flies off')
            mid = s.focus(2.5)[0]
            bee, dog = 0.3 + 2.5 / 4, math.hypot(3.3, 0.25)
            self.assertAlmostEqual(mid, (bee + dog) / 2, places=3, msg='half way through the pull, half way between the two')
            self.assertAlmostEqual(s.focus(3.5)[0], dog, places=4)
            self.assertEqual(s.focus(3.5)[1], 2.8)
            plain = spec([{k: v for k, v in keys[0].items() if k not in ('focus_on', 'f_stop')}])
            p.write_text(json.dumps(plain)); self.assertIsNone(SS.Spec(p).focus(1.0))

    def test_the_built_shot_carries_the_focus_every_frame(self):
        keys = [{'t': 0.0, 'position': [0, -0.3, 0.0], 'target': [0, 0, 0], 'lens': 100, 'focus_on': 'Bee', 'f_stop': 4}]
        import previz2godot as P2
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'm.shotspec.json'; p.write_text(json.dumps(spec(keys)))
            d = P2.build_json(SS.Spec(p), False, Path(t))
        tr = {x['name']: x['values'] for x in d['tracks'] if x['type'] == 'meta' and x['node'] == '__camera'}
        self.assertEqual(len(tr['focus_m']), d['frames'])
        self.assertAlmostEqual(tr['focus_m'][0], 0.3, places=4); self.assertAlmostEqual(tr['focus_m'][-1], 0.3 + 1.0 * (d['frames'] - 1) / 96, places=3)
        self.assertEqual(set(tr['f_stop']), {4.0})

    def test_a_script_camera_names_its_focus(self):
        import script3d as S3
        subjects = [{'id': 'sam', 'height': 1.8}]
        cam = {'shot': 'keys', 'focus_on': 'sam', 'f_stop': 2.0, 'keys': [{'t': 0, 'position': [0, -3, 1], 'target': [0, 0, 1]},
                                                                          {'t': 1, 'position': [0, -3, 1], 'target': [0, 0, 1], 'focus_m': 6.0}]}
        keys = S3.camera_keys({'camera': cam}, subjects, None, 2.0, 0.0, 2.0)
        self.assertEqual((keys[0]['focus_on'], keys[0]['focus_up'], keys[0]['f_stop']), ('sam', 1.62, 2.0), 'its eyes, nine tenths up')
        self.assertEqual((keys[1].get('focus_on'), keys[1]['focus_m']), (None, 6.0))


class SubFrames(unittest.TestCase):
    def test_each_frame_is_the_mean_of_its_sub_frames_in_linear_light(self):
        with tempfile.TemporaryDirectory() as t:
            for j, v in enumerate([0, 255, 255, 255, 10, 10, 10, 10]):
                Image.new('RGB', (4, 4), (v, v, v)).save(Path(t) / f'frame{j:08d}.png')
            raw, made = SF.average(t, 4)
            self.assertEqual((raw, made), (8, 2))
            a, b = (np.asarray(Image.open(Path(t) / f'frame{k:08d}.png'))[0, 0, 0] for k in (0, 1))
            self.assertEqual(int(a), round(255 * SF.to_srgb(0.75)), 'three white and one black: 75% of the light, not 75% of the code value')
            self.assertEqual(int(b), 10)
            self.assertEqual(sorted(x.name for x in Path(t).iterdir()), ['frame00000000.png', 'frame00000001.png'])


GD = '''extends SceneTree
var view: SubViewport
func _initialize() -> void: go.call_deferred()
func shot() -> Image:
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	return view.get_texture().get_image()
func sharp(im: Image, x0: int, x1: int) -> float:
	var e := 0.0
	for y in range(40, 80):
		for x in range(x0, x1 - 1):
			e += absf(im.get_pixel(x + 1, y).r - im.get_pixel(x, y).r)
	return e
func go() -> void:
	var out := {}
	var look = load("res://shot_look.gd")
	out["limits"] = [look.lens_limits(50.0, 2.8, 3.0).x, look.lens_limits(50.0, 2.8, 3.0).y, look.lens_limits(100.0, 2.8, 0.3).x]
	out["disc"] = look.lens_disc(50.0, 1.4, 3.0, 1.0e6)
	out["godot"] = look.lens_godot(50.0, 2.0, 1.14, 480.0)
	var drv = load("res://shot_driver.gd").new()
	drv.fps = 24; drv._sub = 4; drv._shutter = 0.5
	out["times"] = [drv.time_of(0), drv.time_of(1), drv.time_of(4), drv.time_of(5), drv.time_of(7)]
	drv.free()
	view = SubViewport.new(); view.size = Vector2i(320, 120); view.own_world_3d = true; root.add_child(view)
	var cam := Camera3D.new(); cam.fov = 2.0 * rad_to_deg(atan(18.0 / 50.0)); cam.keep_aspect = Camera3D.KEEP_WIDTH; view.add_child(cam)
	var env := WorldEnvironment.new(); env.environment = Environment.new(); env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.5, 0.5, 0.5); view.add_child(env)
	var im := Image.create(32, 32, false, Image.FORMAT_RGBA8)
	for y in 32:
		for x in 32: im.set_pixel(x, y, Color.WHITE if (x / 2 + y / 2) % 2 == 0 else Color.BLACK)
	var mat := StandardMaterial3D.new(); mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; mat.albedo_texture = ImageTexture.create_from_image(im)
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	for spot in [[-0.18, 1.0, 0.25], [1.1, 4.0, 1.0]]:
		var q := MeshInstance3D.new(); var m := QuadMesh.new(); m.size = Vector2(spot[2], spot[2]); q.mesh = m; q.material_override = mat
		q.position = Vector3(spot[0], 0, -spot[1]); view.add_child(q)
	var lk = look.new(); lk._cam = cam; root.add_child(lk)
	for f in [1.0, 4.0]:
		cam.set_meta("focus_m", f); cam.set_meta("f_stop", 1.4); lk._real_lens()
		var p := await shot()
		out["focus_" + str(f)] = [sharp(p, 20, 140), sharp(p, 180, 300)]
	print("MACRO ", JSON.stringify(out)); quit()
'''


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class InGodot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        for f in ('shot_look.gd', 'shot_driver.gd'):
            shutil.copy(ADDON / f, cls.tmp)
        (cls.tmp / 'go.gd').write_text(GD, encoding='utf-8')
        (cls.tmp / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n[rendering]\nrenderer/rendering_method="forward_plus"\n', encoding='utf-8')
        r = sp.run([str(godot()), '--path', str(cls.tmp), '--script', 'res://go.gd'], capture_output=True, timeout=180)
        cls.log = (r.stdout + r.stderr).decode('utf-8', 'replace')
        m = re.search(r'^MACRO (\{.*\})', cls.log, re.M)
        cls.got = json.loads(m[1]) if m else None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        if re.search(r'no GPU device|Unable to create|no display|Can.t open display', self.log, re.I):
            self.skipTest('no GPU or no window here')
        self.assertIsNotNone(self.got, self.log[-2000:])

    def test_godot_does_the_same_sums_as_lens_py(self):
        n, f = LN.limits(50, 2.8, 3.0)
        self.assertAlmostEqual(self.got['limits'][0], n, places=4); self.assertAlmostEqual(self.got['limits'][1], f, places=4)
        self.assertAlmostEqual(self.got['limits'][2], LN.limits(100, 2.8, 0.3)[0], places=5)
        self.assertAlmostEqual(self.got['disc'], LN.disc(50, 1.4, 3.0, 1e6), places=5)
        want = LN.godot(50, 2.0, 1.14, 480)
        for k in ('near', 'near_transition', 'far', 'far_transition', 'amount'):
            self.assertAlmostEqual(self.got['godot'][k], want[k], places=4, msg=k)

    def test_sub_frames_spread_over_half_a_frame_round_the_frame(self):
        t = self.got['times']
        self.assertEqual(t[0], 0.0, 'nothing before the start')
        self.assertAlmostEqual(t[1], 0.5 * (1.5 / 4 - 0.5) / 24 if t[1] > 0 else 0.0, places=6)
        self.assertAlmostEqual(t[2], (1 + 0.5 * (0.5 / 4 - 0.5)) / 24, places=6)
        self.assertAlmostEqual(t[4] - t[2], 0.5 * 3 / 4 / 24, places=6, msg='the four of a frame span three quarters of the shutter')

    def test_what_is_in_focus_is_sharp_and_the_other_is_not(self):
        near_f, far_f = self.got['focus_1.0'], self.got['focus_4.0']
        self.assertGreater(near_f[0], 1.5 * far_f[0], f'focused at 1 m the near board is sharper than when focused at 4 m: {near_f} {far_f}')
        self.assertGreater(far_f[1], 1.5 * near_f[1], f'and focused at 4 m the far board is: {near_f} {far_f}')


if __name__ == '__main__':
    unittest.main()
