"""Trees in the wind (previz2godot/godot_addon/tree_wind.gd), looked at in a real render of a small tree."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools')); sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_tinynedo import godot                 # noqa: E402

LOOK = '''extends SceneTree
var view: SubViewport
func _initialize() -> void: go.call_deferred()
func shot() -> Image:
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	return view.get_texture().get_image()
## where the green is in a row, from 0 to 1 over the picture's width
func middle(im: Image, row: float) -> float:
	var sum := 0.0; var n := 0
	for x in im.get_width():
		var c := im.get_pixel(x, int(row * im.get_height()))
		if c.g > c.b + 0.05: sum += x; n += 1
	return sum / maxi(n, 1) / im.get_width() if n else -1.0
func apart(a: Image, b: Image) -> float:
	var worst := 0.0
	for y in range(0, a.get_height(), 2):
		for x in range(0, a.get_width(), 2):
			var p := a.get_pixel(x, y); var q := b.get_pixel(x, y)
			worst = maxf(worst, maxf(absf(p.r - q.r), maxf(absf(p.g - q.g), absf(p.b - q.b))))
	return worst
func go() -> void:
	view = SubViewport.new(); view.size = Vector2i(160, 160); view.own_world_3d = true; root.add_child(view)
	var cam := Camera3D.new(); cam.projection = Camera3D.PROJECTION_ORTHOGONAL; cam.size = 12.0; cam.position = Vector3(0, 5, 20); view.add_child(cam)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-40, 30, 0); view.add_child(sun)
	var env := WorldEnvironment.new(); env.environment = Environment.new(); env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.2, 0.2, 0.9); view.add_child(env)
	var im := Image.create(8, 8, false, Image.FORMAT_RGBA8)
	for y in 8:
		for x in 8: im.set_pixel(x, y, Color(0.3, 0.7, 0.2, 1.0) if x != 3 else Color(0.5, 0.8, 0.1, 1.0))
	var mat := StandardMaterial3D.new(); mat.albedo_texture = ImageTexture.create_from_image(im); mat.roughness = 0.8
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; mat.alpha_scissor_threshold = 0.4
	var box := BoxMesh.new(); box.size = Vector3(1, 10, 1); box.subdivide_height = 20
	var arrays := box.get_mesh_arrays(); var v: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	for i in v.size(): v[i].y += 5.0                              # its foot is at its origin, as a tree's
	arrays[Mesh.ARRAY_VERTEX] = v
	var mesh := ArrayMesh.new(); mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays); mesh.surface_set_material(0, mat)
	var tree := Node3D.new(); tree.name = "Tree"; var mi := MeshInstance3D.new(); mi.mesh = mesh; tree.add_child(mi); view.add_child(tree)
	var plain := await shot()
	var out := {}
	for speed in [0.0, 12.0]:
		var w: Node = load("res://tree_wind.gd").new(); w.wind = Vector3(speed, 0, 0); w.trees = [NodePath("../Tree")] as Array[NodePath]; view.add_child(w)
		var pics := []
		for t in [1.0, 2.0, 1.0]: w.shot_time = t; pics.append(await shot())
		out["still" if speed == 0.0 else "windy"] = {"from_plain": apart(plain, pics[0]), "again": apart(pics[0], pics[2]), "later": apart(pics[0], pics[1]),
			"top": middle(pics[0], 0.12) - middle(plain, 0.12), "foot": middle(pics[0], 0.9) - middle(plain, 0.9)}
		mi.set_surface_override_material(0, null); w.free()
	print("LOOK ", JSON.stringify(out)); quit()
'''


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class TreeWind(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        shutil.copy(STUDIO / 'tools' / 'previz2godot' / 'godot_addon' / 'tree_wind.gd', cls.tmp)
        (cls.tmp / 'look.gd').write_text(LOOK, encoding='utf-8')
        (cls.tmp / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n[display]\nwindow/size/viewport_width=160\nwindow/size/viewport_height=90\n', encoding='utf-8')
        r = subprocess.run([str(godot()), '--path', str(cls.tmp), '--script', 'res://look.gd'], capture_output=True, timeout=120)
        cls.log = (r.stdout + r.stderr).decode('utf-8', 'replace')
        m = re.search(r'^LOOK (\{.*\})', cls.log, re.M)
        cls.got = json.loads(m[1]) if m else None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        if re.search(r'no GPU device|Unable to create|no display|Can.t open display', self.log, re.I):
            self.skipTest('no GPU or no window here')
        self.assertNotIn('SHADER ERROR', self.log, self.log[-1500:])
        self.assertIsNotNone(self.got, self.log[-1500:])

    def test_without_wind_it_looks_as_with_godots_own_material(self):
        self.assertLess(self.got['still']['from_plain'], 0.03)

    def test_the_top_gives_way_and_the_foot_stays(self):
        g = self.got['windy']
        self.assertGreater(g['top'], 0.03)
        self.assertLess(abs(g['foot']), 0.01)

    def test_it_moves_and_the_same_moment_looks_the_same(self):
        g = self.got['windy']
        self.assertGreater(g['later'], 0.1)
        self.assertLess(g['again'], 0.005)


if __name__ == '__main__':
    unittest.main()
