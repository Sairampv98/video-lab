"""Cloud batch 28: the mask follows what a shader moves (anime_look.gd, mask_pass).

An orange ball is a character; in front of it hangs a blue curtain whose own shader moves its points 1.2 m to the left, so the
picture shows the curtain over the ball's left half and the ball's right half bare. The mask (`--pass mask`) must agree: black
where the curtain hangs in the picture, white where the ball shows. Before, the curtain was drawn at rest in the mask, over the
right half, the other way round. The rewritten shader keeps its vertex(), drops light() and draws one flat colour.
Something dark lies over the ball, as over wet cloth: the mask stays white there. The hair of godot_tinynedo has fragment() and
light() in a file that its shader includes: that shader has to compile as well.

Needs Godot (GODOT in studio.env).
Run: <venv python> -m unittest tests.test_mask_moved
"""
import json, re, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))
from test_tinynedo import godot  # noqa: E402

ADDON = STUDIO / 'tools' / 'previz2godot' / 'godot_addon'

GD = '''extends SceneTree
const CURTAIN := """
shader_type spatial;
render_mode cull_disabled;
uniform float shift = -1.2;
uniform vec4 colour : source_color = vec4(0.1, 0.2, 0.9, 1.0);
void vertex() {
	VERTEX.x += shift;
}
void fragment() {
	ALBEDO = colour.rgb;
	if (UV.y > 0.98) { discard; }
}
void light() {
	DIFFUSE_LIGHT += ATTENUATION * LIGHT_COLOR;
}
"""
func _initialize() -> void: go.call_deferred()
func one(args: Dictionary, path: String) -> void:
	var view := SubViewport.new(); view.size = Vector2i(480, 270); view.own_world_3d = true; root.add_child(view)
	var shot := Node3D.new(); shot.name = "Shot"; view.add_child(shot)
	var cam := Camera3D.new(); cam.name = "ShotCamera"; cam.fov = 40.0; shot.add_child(cam); cam.position = Vector3(0, 0, 6.0)
	var sk := Skeleton3D.new(); sk.name = "Hero"; shot.add_child(sk)
	var ball := MeshInstance3D.new(); var m := SphereMesh.new(); m.radius = 0.9; m.height = 1.8; ball.mesh = m
	var mat := StandardMaterial3D.new(); mat.albedo_color = Color(0.85, 0.45, 0.25); m.material = mat; sk.add_child(ball)
	var wet := StandardMaterial3D.new(); wet.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; wet.albedo_color = Color(0, 0, 0, 0.3); ball.material_overlay = wet
	var curtain := MeshInstance3D.new(); curtain.name = "Curtain"; var q := QuadMesh.new(); q.size = Vector2(1.0, 3.0)
	curtain.mesh = q; curtain.position = Vector3(0.6, 0, 1.0); shot.add_child(curtain)
	var sh := Shader.new(); sh.code = CURTAIN; var cm := ShaderMaterial.new(); cm.shader = sh; curtain.material_override = cm
	curtain.extra_cull_margin = 4.0                # the shader moves it out of its own box
	var lk = load("res://shot_look.gd").new()
	root.add_child(lk); lk.look = "anime"; lk.args = args
	lk.apply(shot)
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	for k in 3: await RenderingServer.frame_post_draw
	view.get_texture().get_image().save_png(path)
	lk.queue_free(); view.queue_free()
func go() -> void:
	var a = load("res://anime_look.gd")
	var code := ""
	var hair := ShaderMaterial.new(); hair.shader = load("res://hair/hair.gdshader")
	var bun := MeshInstance3D.new(); bun.mesh = BoxMesh.new(); bun.material_override = a.mask_material(hair, Color.WHITE); root.add_child(bun)
	var eye := Camera3D.new(); eye.position.z = 3.0; root.add_child(eye)
	if a.get_script_method_list().any(func(x): return x["name"] == "mask_code"):
		code = a.mask_code(CURTAIN, Color.WHITE)
	var d := {"no-dof": "1", "glow": "0"}
	await one(d, "beauty.png")
	await one(d.merged({"pass": "mask"}), "mask.png")
	print("MASK ", JSON.stringify({"code": code, "hair": bun.material_override.shader.code})); quit()
'''


def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.int32)


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class MovedMask(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        for f in ('shot_look.gd', 'anime_look.gd'):
            shutil.copy(ADDON / f, cls.tmp)
        (cls.tmp / 'hair').mkdir()
        for f in (STUDIO / 'tools/tinynedo/godot_addon/fast').glob('hair*.gdshader*'):
            shutil.copy(f, cls.tmp / 'hair')
        (cls.tmp / 'go.gd').write_text(GD, encoding='utf-8')
        (cls.tmp / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n[rendering]\nrenderer/rendering_method="forward_plus"\n', encoding='utf-8')
        r = sp.run([str(godot()), '--path', str(cls.tmp), '--script', 'res://go.gd'], capture_output=True, timeout=300, cwd=cls.tmp)
        cls.log = (r.stdout + r.stderr).decode('utf-8', 'replace')
        m = re.search(r'^MASK (\{.*\})', cls.log, re.M)
        cls.got = json.loads(m[1]) if m else None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        if re.search(r'no GPU device|Unable to create|no display|Can.t open display', self.log, re.I):
            self.skipTest('no GPU or no window here')
        self.assertIsNotNone(self.got, self.log[-2500:])
        # where x = -0.6 and x = +0.6 at the ball's front (z = 0.9, 5.1 m from the camera) fall in the picture
        h, w = 270, 480
        f = (h / 2) / np.tan(np.radians(20))
        self.left = (h // 2, int(w / 2 - 0.6 / 5.1 * f))
        self.right = (h // 2, int(w / 2 + 0.6 / 5.1 * f))

    def patch(self, img, at):
        y, x = at
        return img[y - 4:y + 5, x - 4:x + 5].reshape(-1, 3)

    def test_the_picture_has_the_curtain_on_the_left(self):
        b = load(self.tmp / 'beauty.png')
        left, right = self.patch(b, self.left).mean(0), self.patch(b, self.right).mean(0)
        self.assertGreater(left[2], left[0] + 40, f'blue curtain on the left: {left}')
        self.assertGreater(right[0], right[2] + 40, f'orange ball on the right: {right}')

    def test_the_mask_agrees(self):
        m = load(self.tmp / 'mask.png').mean(-1)
        y, x = self.left
        self.assertLessEqual(float(m[y - 4:y + 5, x - 4:x + 5].max()), 5, 'black where the curtain hangs in the picture')
        y, x = self.right
        self.assertGreaterEqual(float(m[y - 4:y + 5, x - 4:x + 5].min()), 250, 'white where the ball shows')

    def test_the_rewritten_shader(self):
        c = self.got['code']
        self.assertIn('VERTEX.x += shift', c)
        self.assertIn('discard', c)
        self.assertNotIn('void light(', c)
        self.assertRegex(c, r'render_mode unshaded, cull_disabled;')
        self.assertIn('ALBEDO = vec3(1.0, 1.0, 1.0)', c)

    def test_a_shader_with_an_include_file(self):
        c = self.got['hair']
        self.assertNotIn('#include', c)
        self.assertNotIn('void light(', c)
        self.assertEqual(c.count('void fragment('), 1)
        self.assertNotRegex(self.log, 'SHADER ERROR|Shader compilation failed')


if __name__ == '__main__':
    unittest.main(verbosity=2)
