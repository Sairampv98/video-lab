"""Faces and point colours in a shot (previz2godot/godot_addon/face_player.gd and vertex_colour.gd).

- A face without a jaw joint ("jaw": null) works: its lids and lips are moved by shapes, found by name on every mesh, and eyes
  that are painted on still blink. Such a face once stopped at a script error, and nobody noticed: the shot had no blinks.
- In the Compatibility renderer a surface painted with its points' colours looks like one with the same colour in a picture.
  It came out dark red: hands did not match the arms. The mesh keeps its numbers, and who switched the paint off is left alone.
- script3d.py says so when Godot met an error in a script.

Needs Godot (GODOT in studio.env) and a window for the picture.
Run: <venv python> -m unittest tests.test_godot_face
"""
import json, re, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path[:0] = [str(HERE), str(STUDIO / 'tools')]
from test_tinynedo import godot  # noqa: E402
import script3d as s3  # noqa: E402

ADDON = STUDIO / 'tools' / 'previz2godot' / 'godot_addon'
GD = '''extends SceneTree
const SKIN := Color(0.67, 0.52, 0.47)
func _initialize() -> void: go.call_deferred()
func ball(x: float, painted: bool, sk: Node) -> MeshInstance3D:
	var s := SphereMesh.new(); s.radius = 0.8; s.height = 1.6
	var a := s.get_mesh_arrays(); var m := ArrayMesh.new(); var mat := StandardMaterial3D.new(); mat.roughness = 0.8
	if painted:
		var c := PackedColorArray(); c.resize(a[Mesh.ARRAY_VERTEX].size()); c.fill(SKIN.srgb_to_linear()); a[Mesh.ARRAY_COLOR] = c
		mat.vertex_color_use_as_albedo = true
	else:
		var im := Image.create(4, 4, false, Image.FORMAT_RGB8); im.fill(SKIN); mat.albedo_texture = ImageTexture.create_from_image(im)
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); m.surface_set_material(0, mat)
	var mi := MeshInstance3D.new(); mi.mesh = m; mi.position.x = x; sk.add_child(mi); return mi
func picture(look: String, mend: bool, path: String) -> Dictionary:
	var view := SubViewport.new(); view.size = Vector2i(400, 200); view.own_world_3d = true; root.add_child(view)
	var shot := Node3D.new(); view.add_child(shot); var sk := Skeleton3D.new(); shot.add_child(sk)
	var cam := Camera3D.new(); cam.name = "ShotCamera"; cam.fov = 30.0; cam.position.z = 5.0; shot.add_child(cam)
	var p := ball(-1.0, true, sk); ball(1.0, false, sk); var data := ball(9.0, true, sk)
	data.mesh.surface_get_material(0).vertex_color_use_as_albedo = false       # cloth: these numbers say how free a point is
	if look != "":
		var lk = load("res://shot_look.gd").new(); root.add_child(lk); lk.look = look; lk.args = {"no-dof": "1", "glow": "0"}; lk.apply(shot)
	else:
		var l := DirectionalLight3D.new(); shot.add_child(l)
	var before: Color = p.mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR][0]
	var n: int = load("res://vertex_colour.gd").fix(shot) if mend else 0
	var again: int = load("res://vertex_colour.gd").fix(shot) if mend else 0
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	for k in 3: await RenderingServer.frame_post_draw
	view.get_texture().get_image().save_png(path)
	var out := {"changed": n, "again": again, "same_numbers": before == p.mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR][0], "data_alone": data.get_active_material(0) is StandardMaterial3D}
	view.queue_free(); return out
func face(meta: Dictionary) -> Array:
	var sk := Skeleton3D.new(); sk.add_bone("head"); sk.add_bone("eye_l"); root.add_child(sk); var got := []
	var parts := []
	for names in [["browUp", "eyeBlinkLeft", "jawOpen"], ["jawOpen"]]:         # the same shape has another number on the teeth
		var m := ArrayMesh.new()
		for x in names: m.add_blend_shape(x)
		var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3.ZERO, Vector3.RIGHT, Vector3.UP])
		var b := []; for x in names: var s := []; s.resize(3); s[0] = a[Mesh.ARRAY_VERTEX]; b.append(s)
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, b)
		var mi := MeshInstance3D.new(); mi.mesh = m; sk.add_child(mi); parts.append(mi)
	var f := Node.new(); f.set_script(load("res://face_player.gd")); f.set_meta("face", meta); root.add_child(f)
	f.skeleton_path = f.get_path_to(sk); f._ready()
	for t in [0.5, 1.09, 2.0]:
		f.shot_time = t
		got.append([parts[0].get_blend_shape_value(1), parts[0].get_blend_shape_value(2), parts[1].get_blend_shape_value(0), sk.get_bone_pose_scale(1).y, parts[0].get_blend_shape_value(0)])
	return got
func go() -> void:
	var talk := [[0.0, 0.0], [1.5, 0.0], [2.0, 1.0], [3.0, 0.0]]
	var out := {"shapes": face({"jaw": null, "eyes": [], "shapes": {"blink": ["eyeBlinkLeft", "eyeBlinkRight"], "jaw": "jawOpen"}, "mouth": talk, "blinks": [1.0]}),
		"painted": face({"jaw": null, "eyes": [{"bone": "eye_l", "closed_scale": 0.12}], "mouth": talk, "blinks": [1.0]})}
	if DisplayServer.get_name() != "headless":
		out["old"] = await picture("", false, "old.png")
		out["new"] = await picture("", true, "new.png")
		out["anime"] = await picture("anime", true, "anime.png")
	print("FACE ", JSON.stringify(out)); quit()
'''


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class InGodot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        for f in ('shot_look.gd', 'anime_look.gd', 'face_player.gd', 'vertex_colour.gd'):
            shutil.copy(ADDON / f, cls.tmp)
        (cls.tmp / 'go.gd').write_text(GD, encoding='utf-8')
        (cls.tmp / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n', encoding='utf-8')
        for more in ([], ['--headless']):                       # without a window the face can still be tried
            r = sp.run([str(godot()), *more, '--path', str(cls.tmp), '--script', 'res://go.gd'], capture_output=True, timeout=120, cwd=cls.tmp)
            cls.log = (r.stdout + r.stderr).decode('utf-8', 'replace')
            m = re.search(r'^FACE (\{.*\})', cls.log, re.M)
            if m:
                break
        cls.got = json.loads(m[1]) if m else None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        self.assertIsNotNone(self.got, self.log[-2500:])

    def colours(self, name):
        if name not in self.got:
            self.skipTest('no window here')
        a = np.asarray(Image.open(self.tmp / f'{name}.png').convert('RGB')).astype(int)
        out = []
        for half in (a[:, :200], a[:, 200:]):                    # the tone each ball shows most, in steps of 4; the most common one is the background
            u, n = np.unique(half.reshape(-1, 3) // 4 * 4, axis=0, return_counts=True)
            out.append(u[np.argsort(-n, kind='stable')[1]])
        return out

    def test_lids_and_lips_by_name(self):
        rest, shut, wide = self.got['shapes']
        self.assertEqual(rest[:3], [0, 0, 0])
        self.assertEqual(shut[0], 1)                                 # the lids at the blink
        self.assertAlmostEqual(wide[1], .45, 3)                      # the lips at the loudest syllable
        self.assertEqual(wide[1], wide[2])                           # and the teeth with them
        self.assertEqual({x[4] for x in self.got['shapes']}, {0})    # no other shape
        self.assertEqual({round(x[3], 3) for x in self.got['shapes']}, {1})

    def test_painted_eyes_blink_without_a_jaw(self):
        self.assertAlmostEqual(self.got['painted'][1][3], .12, 3)
        self.assertEqual(self.got['painted'][0][3], 1)
        self.assertNotIn('SCRIPT ERROR', self.log)

    def test_point_colours_look_like_a_picture(self):
        a, b = self.colours('old')
        self.assertGreater(abs(a - b).max(), 40)                     # what Compatibility does on its own; if this fails, Godot has mended it
        for name in ('new', 'anime'):
            a, b = self.colours(name)
            self.assertLess(abs(a - b).max(), 9, name)
        self.assertEqual(self.got['new'], {'changed': 1, 'again': 0, 'same_numbers': True, 'data_alone': True})


class Said(unittest.TestCase):
    def test_script_errors_are_told(self):
        log = 'Godot\nSCRIPT ERROR: Invalid call. A\n   at: x\nSCRIPT ERROR: Invalid call. A\nSCRIPT ERROR: B\nframes at 24'
        self.assertEqual(s3.script_errors(log), ['SCRIPT ERROR: Invalid call. A', 'SCRIPT ERROR: B'])
        self.assertEqual(s3.script_errors('all well'), [])


if __name__ == '__main__':
    unittest.main()
