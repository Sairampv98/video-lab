"""Cloud batch 26: the anime look on a textured character (previz2godot/godot_addon/anime_look.gd).

The Monster of the shelf (Mesh2Motion, CC0; tools/shelf.py), whose texture is busy, drawn with the anime look:
- Clean ink: inside the character, away from its outline, the ink adds no dark marks (folds, fingers, the inside of a hand). With
  the ink not pushed back (`--ink-depth 0`, as before) it does, so the test can tell.
- Calmer texture: the fine detail inside the character below the head (the mean step in brightness between neighbouring pixels) drops by a
  third or more against the texture as it is (`--cel-calm 0`); the calming is on by default for a textured character.
- The face is left as it is: painted eyes are small and dark, and calmed they were gone (found at the merge, 25 Dec 2026).
- A plain orange ball as a character: its shadow tone keeps the hue of its lit tone within a few degrees, and is no darker than
  half of it.
The old tests of the look are tests/test_anime_look.py.

Needs Godot (GODOT in studio.env) and the Monster on the shelf (`tools/shelf.py get monster`); about 30 s on the cloud machine.
Run: <venv python> -m unittest tests.test_anime_look_clean
"""
import colorsys, json, os, re, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(STUDIO / 'tools'))
from test_tinynedo import godot  # noqa: E402
import shelf as SH  # noqa: E402

ADDON = STUDIO / 'tools' / 'previz2godot' / 'godot_addon'
INK = np.array([26, 18, 18])           # the ink colour of anime_look.gd, 0..255

GD = '''extends SceneTree
func _initialize() -> void: go.call_deferred()
# turn one bone about an axis of the world, keeping where it starts
func turn(sk: Skeleton3D, bone: String, axis: Vector3, deg: float) -> void:
	var b := sk.find_bone(bone)
	if b < 0: return
	var g := sk.get_bone_global_pose(b)
	var p := sk.get_bone_parent(b)
	var pg := sk.get_bone_global_pose(p) if p >= 0 else Transform3D()
	var loc := pg.affine_inverse() * Transform3D(Basis(axis, deg_to_rad(deg)) * g.basis, g.origin)
	sk.set_bone_pose_rotation(b, loc.basis.get_rotation_quaternion())
	sk.force_update_all_bone_transforms()
# arms down and a little bent, fingers curled into fists: folds and the inside of a hand, but no arm across the body
func pose(sk: Skeleton3D) -> void:
	turn(sk, "upperarm_l", Vector3(0, 0, 1), -62); turn(sk, "upperarm_r", Vector3(0, 0, 1), 62)
	turn(sk, "lowerarm_l", Vector3(1, 0, 0), -35); turn(sk, "lowerarm_r", Vector3(1, 0, 0), -35)
	for side in ["l", "r"]:
		for f in ["index", "middle", "ring", "pinky"]:
			for k in ["01", "02", "03"]:
				turn(sk, "%s_%s_%s" % [f, k, side], Vector3(1, 0, 0), -45)
func one(what: String, args: Dictionary, path: String) -> void:
	var view := SubViewport.new(); view.size = Vector2i(540, 540); view.own_world_3d = true; root.add_child(view)
	var shot := Node3D.new(); shot.name = "Shot"; view.add_child(shot)
	var cam := Camera3D.new(); cam.name = "ShotCamera"; cam.fov = 30.0; shot.add_child(cam)
	if what == "monster":
		var doc := GLTFDocument.new(); var st := GLTFState.new()
		doc.append_from_file(ProjectSettings.globalize_path("res://monster.glb"), st)
		var body: Node3D = doc.generate_scene(st); shot.add_child(body)
		for sk in body.find_children("*", "Skeleton3D", true, false): pose(sk)
		var box := AABB(); var first := true
		for mi in body.find_children("*", "MeshInstance3D", true, false):
			var b: AABB = (mi as MeshInstance3D).global_transform * (mi as MeshInstance3D).get_aabb()
			box = b if first else box.merge(b); first = false
		var c := box.get_center() + Vector3(0, box.size.y * 0.18, 0); var h := box.size.y
		cam.position = c + Vector3(0, 0, h * 1.25); cam.look_at(c)      # head to thighs, the hands in the picture
		if path == "new.png":                                           # where the head begins in the picture
			var sk: Skeleton3D = body.find_children("*", "Skeleton3D", true, false)[0]
			var at := sk.global_transform * sk.get_bone_global_pose(sk.find_bone("head")).origin
			print("HEAD_ROW ", cam.unproject_position(at).y)
	else:
		var sk := Skeleton3D.new(); shot.add_child(sk)
		var mi := MeshInstance3D.new(); var m := SphereMesh.new(); m.radius = 0.9; m.height = 1.8; m.radial_segments = 96; m.rings = 48
		var mat := StandardMaterial3D.new(); mat.albedo_color = Color(0.85, 0.45, 0.25); m.material = mat; mi.mesh = m; sk.add_child(mi)
		cam.position = Vector3(0, 0, 4.5)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-30, -60, 0); sun.light_energy = 1.2; shot.add_child(sun)
	var lk = load("res://shot_look.gd").new()
	root.add_child(lk); lk.look = "anime"; lk.args = args    # after _ready, which reads the command line
	lk.apply(shot)
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	for k in 3: await RenderingServer.frame_post_draw
	view.get_texture().get_image().save_png(path)
	lk.queue_free(); view.queue_free()
func go() -> void:
	var d := {"no-dof": "1", "glow": "0", "ink-px": "6"}
	await one("monster", d, "new.png")
	await one("monster", d.merged({"ink-px": "0"}), "noink.png")
	await one("monster", d.merged({"ink-depth": "0"}), "oldink.png")
	await one("monster", d.merged({"cel-calm": "0"}), "sharp.png")
	await one("monster", d.merged({"pass": "mask", "ink-px": "0"}), "mask.png")
	await one("ball", {"no-dof": "1", "glow": "0"}, "ball.png")
	print("DONE"); quit()
'''


def monster():
    try:
        return SH.path('monster')
    except ValueError:
        return None


def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.int32)


def luma(a):
    return (a[..., 0] * 299 + a[..., 1] * 587 + a[..., 2] * 114) / 1000


def inky(a):
    return (np.abs(a - INK).max(-1) < 22) & (luma(a) < 40)


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
@unittest.skipUnless(monster(), 'the Monster is not on the shelf: python tools/shelf.py get monster')
class CleanLook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        for f in ('shot_look.gd', 'anime_look.gd'):
            shutil.copy(ADDON / f, cls.tmp)
        shutil.copy(monster(), cls.tmp / 'monster.glb')
        (cls.tmp / 'go.gd').write_text(GD, encoding='utf-8')
        (cls.tmp / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n[rendering]\nrenderer/rendering_method="forward_plus"\n', encoding='utf-8')
        r = sp.run([str(godot()), '--path', str(cls.tmp), '--script', 'res://go.gd'], capture_output=True, timeout=300, cwd=cls.tmp)
        cls.log = (r.stdout + r.stderr).decode('utf-8', 'replace')

    @classmethod
    def tearDownClass(cls):
        if not os.environ.get('KEEP_TMP'):                 # KEEP_TMP=1 keeps the pictures to look at
            shutil.rmtree(cls.tmp, ignore_errors=True)
        else:
            print('pictures in', cls.tmp)

    def setUp(self):
        if re.search(r'no GPU device|Unable to create|no display|Can.t open display', self.log, re.I):
            self.skipTest('no GPU or no window here')
        self.assertIn('DONE', self.log, self.log[-2500:])
        self.head_row = int(float(re.search(r'HEAD_ROW ([-0-9.e]+)', self.log).group(1)))
        self.body = luma(load(self.tmp / 'mask.png')) > 128
        self.inside = ndimage.binary_erosion(self.body, iterations=4)      # away from the outline
        self.assertGreater(self.inside.sum(), 4000, 'the character fills a real part of the picture')

    def ink_inside(self, name):
        """dark ink-coloured pixels inside the character that the texture alone doesn't have, as a share of its inside"""
        added = inky(load(self.tmp / name)) & ~inky(load(self.tmp / 'noink.png')) & self.inside
        return added.sum() / self.inside.sum()

    def test_no_ink_marks_inside_the_body(self):
        new, old = self.ink_inside('new.png'), self.ink_inside('oldink.png')
        self.assertLess(new, 0.002, f'ink inside: {new:.4f} of the body (it was {old:.4f} with the ink not pushed back)')
        self.assertGreater(old, 4 * max(new, 0.0005), f'the test can tell: {old:.4f} before, {new:.4f} now')

    def test_the_outline_is_still_inked(self):
        ring = self.body & ~ndimage.binary_erosion(self.body, iterations=1)
        ring = ndimage.binary_dilation(ring, iterations=1)
        share = inky(load(self.tmp / 'new.png'))[ring].mean()
        self.assertGreater(share, 0.5, f'{share:.2f} of the outline is ink')

    def test_a_calmer_texture(self):
        def detail(name):
            y = luma(load(self.tmp / name))
            m = self.inside[:, 1:] & self.inside[:, :-1]
            m[:self.head_row] = False                      # the face is left as it is
            return float(np.abs(np.diff(y, axis=1))[m].mean())
        calm, sharp = detail('new.png'), detail('sharp.png')
        self.assertLess(calm, sharp * 0.67, f'detail {calm:.2f} calmed, {sharp:.2f} as it is')

    def test_the_eyes_stay_on_the_face(self):
        sharp, new = luma(load(self.tmp / 'sharp.png')), luma(load(self.tmp / 'new.png'))
        fine = lambda y: ndimage.gaussian_filter(y, 8) - ndimage.gaussian_filter(y, 1)      # noqa: E731  small dark marks
        head = ndimage.binary_erosion(self.body, iterations=8)
        head[self.head_row:] = False
        self.assertGreater(head.sum(), 800, 'the head is in the picture')
        marks = head & (fine(sharp) >= np.quantile(fine(sharp)[head], 0.97))                # the eyes, the edge of the mouth
        kept = fine(new)[marks].mean() / fine(sharp)[marks].mean()
        self.assertGreater(kept, 0.9, f'{kept:.2f} of the dark marks of the face are left')

    def test_the_shadow_keeps_the_hue(self):
        a = load(self.tmp / 'ball.png')
        h, w = a.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        f = (h / 2) / np.tan(np.radians(15))
        r = 0.9 / 4.5 * f * 0.9
        ball = (xx - w / 2) ** 2 + (yy - h / 2) ** 2 < r ** 2
        y = luma(a)
        v, n = np.unique(np.round(y[ball]).astype(int), return_counts=True)
        big = v[n / n.sum() > 0.05]
        lit, shade = big.max(), big.min()
        hue = lambda px: colorsys.rgb_to_hsv(*(px.mean(0) / 255))[0] * 360     # noqa: E731
        hl = hue(a[ball & (np.abs(y - lit) < 1.5)])
        hs = hue(a[ball & (np.abs(y - shade) < 1.5)])
        self.assertLess(abs(hl - hs), 5, f'hue {hl:.1f} lit, {hs:.1f} in shadow')
        self.assertGreater(shade / lit, 0.5, f'shadow {shade} against lit {lit}')


if __name__ == '__main__':
    unittest.main(verbosity=2)
