"""Cloud batch 15: the anime look (previz2godot/godot_addon/anime_look.gd, `--look anime` in shot_look.gd).

Two orange balls under the pretty look's light: the left one is a character (under a Skeleton3D), the right one is not.
- Under the anime look the character shows at most three flat tones plus a small highlight (the pretty look shows dozens),
  and each of the three tones covers a real share of the ball.
- An ink ring goes round it, as wide in pixels as asked for a 1080-high picture, scaled with the picture's height.
- The ball that is not a character looks exactly as it does under the pretty look, so the look leaves the set alone.
- --pass mask (batch 16): the character and its ink white, the other ball and the background black.
- is_character follows the shot object's group (lead, second, crowd), a skeleton and the `cel` meta.

Needs Godot (GODOT in studio.env); about 20 s on the cloud machine's software renderer.
Run: <venv python> -m unittest tests.test_anime_look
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
func _initialize() -> void: go.call_deferred()
func one(w: int, h: int, look: String, args: Dictionary, path: String) -> void:
	var view := SubViewport.new(); view.size = Vector2i(w, h); view.own_world_3d = true; root.add_child(view)
	var shot := Node3D.new(); shot.name = "Shot"; view.add_child(shot)
	var cam := Camera3D.new(); cam.name = "ShotCamera"; cam.fov = 40.0; shot.add_child(cam)
	cam.position = Vector3(0, 0, 6.0)
	for i in 2:
		var mi := MeshInstance3D.new(); var m := SphereMesh.new(); m.radius = 0.9; m.height = 1.8
		m.radial_segments = 96; m.rings = 48; mi.mesh = m
		var mat := StandardMaterial3D.new(); mat.albedo_color = Color(0.85, 0.45, 0.25); mat.roughness = 0.6; mi.material_override = null
		m.material = mat
		if i == 0:
			var sk := Skeleton3D.new(); sk.name = "Hero"; shot.add_child(sk); sk.position = Vector3(-1.1, 0, 0); sk.add_child(mi)
		else:
			mi.name = "Ball"; shot.add_child(mi); mi.position = Vector3(1.1, 0, 0)
	var lk = load("res://shot_look.gd").new()
	root.add_child(lk); lk.look = look; lk.args = args    # after _ready, which reads the command line
	lk.apply(shot)
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	for k in 3: await RenderingServer.frame_post_draw
	view.get_texture().get_image().save_png(path)
	lk.queue_free(); view.queue_free()
func go() -> void:
	var a = load("res://anime_look.gd")
	var probe := Node3D.new(); var sk := Skeleton3D.new(); var mi := MeshInstance3D.new(); probe.add_child(sk); sk.add_child(mi)
	var plain := MeshInstance3D.new(); probe.add_child(plain)
	var out := {"skinned": a.is_character(mi), "plain": a.is_character(plain)}
	sk.set_meta("cel", false); out["skinned_off"] = a.is_character(mi)
	probe.set_meta("cel", true); out["plain_on"] = a.is_character(plain)
	var lead := Node3D.new(); var part := MeshInstance3D.new(); lead.add_child(part); lead.set_meta("shot_group", 4)
	out["lead"] = a.is_character(part); lead.set_meta("shot_group", 1); out["set"] = a.is_character(part)
	probe.free(); lead.free()
	var d := {"no-dof": "1", "glow": "0"}
	await one(480, 270, "pretty", d, "pretty.png")
	await one(480, 270, "anime", d, "anime.png")
	await one(480, 270, "anime", d.merged({"ink-px": "12"}), "ink_270.png")
	await one(960, 540, "anime", d.merged({"ink-px": "12"}), "ink_540.png")
	await one(480, 270, "anime", d.merged({"pass": "mask"}), "mask.png")
	print("ANIME ", JSON.stringify(out)); quit()
'''


def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.int32)


def luma(a):
    return (a[..., 0] * 299 + a[..., 1] * 587 + a[..., 2] * 114) // 1000


def ball(h, w, cx, r, inset):
    yy, xx = np.mgrid[0:h, 0:w]
    return (xx - cx) ** 2 + (yy - h / 2) ** 2 < (r - inset) ** 2


def tones(img, mask, share=0.01):
    v, n = np.unique(luma(img)[mask], return_counts=True)
    keep = n / n.sum() >= share
    return dict(zip(v[keep].tolist(), (n[keep] / n.sum()).round(3).tolist()))


def ink_width(img, h):
    """the dark run where the row through the character's centre first meets it, from the left"""
    row = luma(img)[h // 2]
    dark = np.where(row < 40)[0]
    if not len(dark):
        return 0
    start = dark[0]
    end = start
    while end + 1 < len(row) and row[end + 1] < 40:
        end += 1
    return end - start + 1


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class AnimeLook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        for f in ('shot_look.gd', 'anime_look.gd'):
            shutil.copy(ADDON / f, cls.tmp)
        (cls.tmp / 'go.gd').write_text(GD, encoding='utf-8')
        (cls.tmp / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n[rendering]\nrenderer/rendering_method="forward_plus"\n', encoding='utf-8')
        r = sp.run([str(godot()), '--path', str(cls.tmp), '--script', 'res://go.gd'], capture_output=True, timeout=300, cwd=cls.tmp)
        cls.log = (r.stdout + r.stderr).decode('utf-8', 'replace')
        m = re.search(r'^ANIME (\{.*\})', cls.log, re.M)
        cls.got = json.loads(m[1]) if m else None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        if re.search(r'no GPU device|Unable to create|no display|Can.t open display', self.log, re.I):
            self.skipTest('no GPU or no window here')
        self.assertIsNotNone(self.got, self.log[-2500:])

    def geometry(self, h, w):
        # the camera: fov 40 (vertical) at 6 m, balls of 0.9 m at x = -1.1 and 1.1
        f = (h / 2) / np.tan(np.radians(20))
        return w / 2 - 1.1 / 6 * f, w / 2 + 1.1 / 6 * f, 0.9 / 6 * f

    def test_who_is_a_character(self):
        self.assertEqual(self.got, {'skinned': True, 'plain': False, 'skinned_off': False, 'plain_on': True, 'lead': True, 'set': False})

    def test_three_flat_tones_on_the_character(self):
        pretty, anime = load(self.tmp / 'pretty.png'), load(self.tmp / 'anime.png')
        h, w = anime.shape[:2]
        cl, _, r = self.geometry(h, w)
        inside = ball(h, w, cl, r, 4)
        a, p = tones(anime, inside), tones(pretty, inside, share=0.002)
        self.assertLessEqual(len(a), 4, f'anime tones (luma: share) {a}')
        big = [s for s in a.values() if s >= 0.05]
        self.assertGreaterEqual(len(big), 3, f'three tones each on a real part of the ball: {a}')
        self.assertGreater(len(p), 15, f'the pretty look is smooth shading: {len(p)} tones')

    def test_an_ink_ring_as_wide_as_asked(self):
        w270 = ink_width(load(self.tmp / 'ink_270.png'), 270)
        w540 = ink_width(load(self.tmp / 'ink_540.png'), 540)
        self.assertAlmostEqual(w270, 12 * 270 / 1080, delta=1.5, msg=f'{w270} px at 270 high')
        self.assertAlmostEqual(w540, 12 * 540 / 1080, delta=1.5, msg=f'{w540} px at 540 high')
        self.assertEqual(ink_width(load(self.tmp / 'pretty.png'), 270), 0, 'no ink in the pretty look')

    def test_the_mask_pass(self):
        """batch 16: --pass mask draws the character and its ink white and the rest black, for tools/paint.py"""
        m = luma(load(self.tmp / 'mask.png'))
        h, w = m.shape
        cl, cr, r = self.geometry(h, w)
        self.assertGreaterEqual(int(m[ball(h, w, cl, r, 1)].min()), 250)
        self.assertLessEqual(int(m[ball(h, w, cr, r + 3, 0)].max()), 5, 'the ball that is not a character is black')
        self.assertLessEqual(int(m[:20].max()), 5, 'the background is black')
        ring = ball(h, w, cl, r + 1.5, 0) & ~ball(h, w, cl, r, 0)
        self.assertGreater(float(m[ring].mean()), 128, 'the ink line counts as character')

    def test_the_set_is_left_as_it_was(self):
        pretty, anime = load(self.tmp / 'pretty.png'), load(self.tmp / 'anime.png')
        h, w = anime.shape[:2]
        _, cr, r = self.geometry(h, w)
        right = ball(h, w, cr, r, 2)
        self.assertLessEqual(int(np.abs(pretty[right] - anime[right]).max()), 2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
