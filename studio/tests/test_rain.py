"""Rain (step 8c): tools/rain.py writes it into a shot, previz2godot/godot_addon/rain.gd draws every drop from the shot's time."""
import json
import random
import re
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools')); sys.path.insert(0, str(HERE))
import rain as RN                # noqa: E402
import rig_clips as RC           # noqa: E402
from test_tinynedo import godot  # noqa: E402


def slab(path, w, l, top):
    """a flat box w by l (the script's x and y), its top at `top`, as a GLB with glTF's Y up"""
    P = np.array([[x * w / 2, y, z * l / 2] for x in (-1, 1) for y in (top - 0.01, top) for z in (-1, 1)], np.float32)
    F = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]], np.uint32)
    d, b = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': 'leaf', 'mesh': 0}]}, bytearray()
    d['meshes'] = [{'primitives': [{'attributes': {'POSITION': RC.add_accessor(d, b, P, 'VEC3')}, 'indices': RC.add_accessor(d, b, F.reshape(-1), 'SCALAR')}]}]
    RC.write_glb(path, d, b)


class InTheScript(unittest.TestCase):
    def test_mistakes_are_named(self):
        d = {'environments': [{'id': 'p', 'set_pieces': [{'id': 'leaf'}], 'rain': {'rate': 0, 'lying_on': ['lef'], 'wet': 1}}], 'scenes': []}
        e = RN.problems(d)
        self.assertTrue(any('rate' in x for x in e) and any('lef' in x for x in e) and any('wet' in x for x in e), e)
        self.assertIsNone(RN.of({'rain': {'rate': 5}}, {'rain': False}))

    def test_the_shot_object_knows_the_pond_the_land_and_the_drops_on_a_leaf(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); slab(t / 'leaf.glb', 0.4, 0.2, 0.55)
            env = {'id': 'p', 'set_pieces': [{'id': 'pond', 'at': [3, 0], 'water': {'size_m': [3, 2]}}, {'id': 'leaf', 'at': [0, 0]}],
                   'rain': {'rate': 50, 'area_m': 8, 'lying_on': ['leaf'], 'lying_per_m2': 1000}}
            objs = [{'kind': 'set_piece', 'id': 'pond', 'pos': [3, 0, 0], 'glb': 'pond.glb'},
                    {'kind': 'set_piece', 'id': 'leaf', 'pos': [1, 2, 0], 'rot': [0, 0, 90], 'glb': 'leaf.glb'}]
            o = RN.shot_object(env, {}, objs, lambda x, y: 0.05 * y, [{'target': [1, 2, 0]}], [0, 0, 0], t)['rain']
        self.assertEqual(o['centre'], [1, 2]); self.assertEqual(len(o['grid']), RN.GRID ** 2)
        self.assertEqual(o['water'], [[3.0, 0.0, 0.9, 0.14]], 'the pond, its water 0.14 m over the land')
        L = np.array(o['lying'])
        self.assertAlmostEqual(len(L), 0.4 * 0.2 * 1000, delta=2)
        self.assertTrue(np.allclose(L[:, 2], 0.55, atol=1e-4), 'on the top face, not the sides')
        self.assertTrue((np.abs(L[:, 0] - 1) <= 0.1 + 1e-6).all() and (np.abs(L[:, 1] - 2) <= 0.2 + 1e-6).all(), 'turned with the piece')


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
	for y in a.get_height():
		for x in a.get_width():
			var p := a.get_pixel(x, y); var q := b.get_pixel(x, y)
			if absf(p.r - q.r) + absf(p.g - q.g) + absf(p.b - q.b) > 0.03: n += 1
	return float(n) / (a.get_width() * a.get_height())
func go() -> void:
	view = SubViewport.new(); view.size = Vector2i(200, 120); view.own_world_3d = true; root.add_child(view)
	var cam := Camera3D.new(); cam.position = Vector3(0, 1.2, 4); cam.rotation_degrees = Vector3(-12, 0, 0); view.add_child(cam)
	var env := WorldEnvironment.new(); env.environment = Environment.new(); env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.2, 0.22, 0.25); view.add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-50, 30, 0); view.add_child(sun)
	var r: Node3D = load("res://rain.gd").new()
	r.size = 6.0; r.rate = 80.0; r.speed = 6.0; r.high = 3.0
	r.water = [[1.5, 0.0, 1.0, 0.0]]; r.lying = [[0.0, -1.0, 0.5, 0.004], [0.2, -1.0, 0.5, 0.003]]
	view.add_child(r)
	var out := {"drops": r.drops, "lying": (r.get_node("Lying") as MultiMeshInstance3D).multimesh.instance_count, "rings": r.has_node("Rings")}
	r.shot_time = 1.0; var a := await shot()
	r.shot_time = 1.04; var b := await shot()
	r.shot_time = 7.0; var c := await shot()
	r.shot_time = 1.0; var a2 := await shot()
	out["moves"] = apart(a, b); out["again"] = apart(a, a2); out["later"] = apart(a, c)
	print("RAIN ", JSON.stringify(out)); quit()
'''


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class InGodot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        shutil.copy(STUDIO / 'tools' / 'previz2godot' / 'godot_addon' / 'rain.gd', cls.tmp)
        (cls.tmp / 'go.gd').write_text(GD, encoding='utf-8')
        (cls.tmp / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n[rendering]\nrenderer/rendering_method="forward_plus"\n', encoding='utf-8')
        r = sp.run([str(godot()), '--path', str(cls.tmp), '--script', 'res://go.gd'], capture_output=True, timeout=180)
        cls.log = (r.stdout + r.stderr).decode('utf-8', 'replace')
        m = re.search(r'^RAIN (\{.*\})', cls.log, re.M)
        cls.got = json.loads(m[1]) if m else None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        if re.search(r'no GPU device|Unable to create|no display|Can.t open display', self.log, re.I):
            self.skipTest('no GPU or no window here')
        self.assertNotIn('SHADER ERROR', self.log, self.log[-1500:])
        self.assertIsNotNone(self.got, self.log[-2000:])

    def test_as_many_drops_as_fall_in_one_fall(self):
        self.assertEqual(self.got['drops'], int(80 * 36 * 3.0 / 6.0))
        self.assertEqual(self.got['lying'], 2); self.assertTrue(self.got['rings'])

    def test_it_falls_and_the_same_moment_looks_the_same(self):
        self.assertGreater(self.got['moves'], 0.002)
        self.assertGreater(self.got['later'], 0.002)
        self.assertEqual(self.got['again'], 0.0)


if __name__ == '__main__':
    unittest.main()
