"""Cloud batch 21: neon signs (godot_addon/neon_sign.gd, a place's "signs" in script3d.py) and the brush-lettering end card
(catalogue/brush-end-card/scene.html).

- In Godot, a pink sign in front of a grey wall in a dark room lights the wall below it, and pink; without the sign the wall is dark.
- The glyphs come from the seed alone (the same seed, the same strokes; another seed, others), and the flicker dims the sign for
  about the share of time asked, the same at the same time.
- script3d turns a place's signs into shot objects at the right height; previz2godot passes them on.
- The end card starts blank, each stroke's ink appears in its own box only once its time has come, in order, and the red seal is
  stamped last. It draws with no fonts.

Godot, Chrome and node are needed for their parts (skipped without).
Run: <venv python> -m unittest tests.test_neon_and_lettering
"""
import json, re, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools')); sys.path.insert(0, str(STUDIO / 'tools' / 'previz2godot'))
from test_tinynedo import godot  # noqa: E402
from test_pages import have_browser  # noqa: E402

ADDON = STUDIO / 'tools' / 'previz2godot' / 'godot_addon'

GD = '''extends SceneTree
func _initialize() -> void: go.call_deferred()
func shot(with_sign: bool, path: String) -> void:
	var view := SubViewport.new(); view.size = Vector2i(480, 270); view.own_world_3d = true; root.add_child(view)
	var env := WorldEnvironment.new(); env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR; env.environment.background_color = Color.BLACK
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.environment.ambient_light_color = Color(0.06, 0.06, 0.06)
	view.add_child(env)
	var cam := Camera3D.new(); cam.fov = 40.0; view.add_child(cam); cam.look_at_from_position(Vector3(0, 1.2, 4.5), Vector3(0, 1.2, 0), Vector3.UP)
	var wall := MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2(8, 5); wall.mesh = q
	var m := StandardMaterial3D.new(); m.albedo_color = Color(0.6, 0.6, 0.6); m.roughness = 0.9; wall.material_override = m
	wall.position = Vector3(0, 1.5, 0); view.add_child(wall)
	if with_sign:
		var s = load("res://neon_sign.gd").new()
		s.seed = 4; s.letters = 4; s.width = 1.6; s.colour = Color(1.0, 0.25, 0.6); s.flicker = 0.0
		s.position = Vector3(0, 1.5, 0.05); view.add_child(s); s.shot_time = 0.0
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	for k in 3: await RenderingServer.frame_post_draw
	view.get_texture().get_image().save_png(path)
	view.queue_free()
func go() -> void:
	var N = load("res://neon_sign.gd")
	var out := {"same": N.strokes(4, 4) == N.strokes(4, 4), "other": N.strokes(4, 4) != N.strokes(5, 4), "n": N.strokes(4, 4).size()}
	var dim := 0
	for k in 1200:
		if N.lit(4, 0.2, k / 12.0) < 1.0: dim += 1
	out["dim_share"] = dim / 1200.0
	out["repeat"] = N.lit(4, 0.2, 7.3) == N.lit(4, 0.2, 7.3)
	await shot(true, "sign.png")
	await shot(false, "none.png")
	print("NEON ", JSON.stringify(out)); quit()
'''


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class Sign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        shutil.copy(ADDON / 'neon_sign.gd', cls.tmp)
        (cls.tmp / 'go.gd').write_text(GD, encoding='utf-8')
        (cls.tmp / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n[rendering]\nrenderer/rendering_method="forward_plus"\n', encoding='utf-8')
        r = sp.run([str(godot()), '--path', str(cls.tmp), '--script', 'res://go.gd'], capture_output=True, timeout=300, cwd=cls.tmp)
        cls.log = (r.stdout + r.stderr).decode('utf-8', 'replace')
        m = re.search(r'^NEON (\{.*\})', cls.log, re.M)
        cls.got = json.loads(m[1]) if m else None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        if re.search(r'no GPU device|Unable to create|no display|Can.t open display', self.log, re.I):
            self.skipTest('no GPU or no window here')
        self.assertIsNotNone(self.got, self.log[-2500:])

    def test_glyphs_and_flicker(self):
        self.assertTrue(self.got['same'] and self.got['other'])
        self.assertGreaterEqual(self.got['n'], 8, 'two to four strokes for each of the four letters')
        self.assertAlmostEqual(self.got['dim_share'], 0.2, delta=0.05)
        self.assertTrue(self.got['repeat'])

    def test_the_sign_lights_its_wall(self):
        lit = np.asarray(Image.open(self.tmp / 'sign.png').convert('RGB')).astype(float)
        dark = np.asarray(Image.open(self.tmp / 'none.png').convert('RGB')).astype(float)
        below = (slice(122, 160), slice(190, 290))          # the wall under the sign, outside its glass
        a, b = lit[below].mean((0, 1)), dark[below].mean((0, 1))
        self.assertGreater(a.mean(), b.mean() + 15, f'lit {a}, without {b}')
        self.assertGreater(a[0], a[1] + 10, f'and pink: {a}')
        glass = lit[74:110, 173:307]
        self.assertGreater(glass.max(), 240, 'the tubes are bright')


class Plumbing(unittest.TestCase):
    def test_script_to_godot(self):
        import script3d as S3
        import previz2godot as PG
        objs = S3.sign_objects({'signs': [{'at': [1.0, 2.0], 'up_m': 3.0, 'color': '#33ddff', 'letters': 5}]}, lambda x, y: 0.5)
        self.assertEqual(len(objs), 1)
        o = objs[0]
        self.assertEqual(o['pos'], [1.0, 2.0, 3.5])
        self.assertEqual(o['sign']['letters'], 5)
        src = Path(PG.__file__).read_text(encoding='utf-8')
        self.assertIn("n['sign'] = o['sign']", src)
        self.assertIn('_signs(d["nodes"])', (ADDON / 'build_scene.gd').read_text(encoding='utf-8'))
        sch = json.loads((STUDIO / 'schemas' / 'video_script.v1.json').read_text(encoding='utf-8'))
        self.assertIn('signs', json.dumps(sch))


@unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
class EndCard(unittest.TestCase):
    def test_strokes_appear_in_order(self):
        r = sp.run(['node', str(HERE / 'end_card_page.mjs'), 'seed=5&letters=4'], capture_output=True, text=True, cwd=STUDIO, timeout=240)
        line = next((x for x in r.stdout.splitlines() if x.startswith('CARD ')), None)
        self.assertIsNotNone(line, r.stdout[-800:] + r.stderr[-800:])
        got = json.loads(line[5:])
        self.assertEqual(got['errors'], [])
        self.assertEqual(got['blank'], 0, 'the card starts as bare paper')
        st = got['strokes']
        self.assertGreaterEqual(len(st), 8)
        self.assertEqual([s['start'] for s in st], sorted(s['start'] for s in st))
        for s in st:
            self.assertGreater(s['after'], s['before'] + 500, f'stroke at {s["start"]} s draws its ink then: {s}')
        self.assertGreater(got['seal_t'], st[-1]['end'], 'the seal comes after the last stroke')
        self.assertGreater(got['seal_px'], 5000)
        page = (STUDIO / 'catalogue' / 'brush-end-card' / 'scene.html').read_text(encoding='utf-8')
        self.assertNotIn('fillText', page)
        self.assertNotIn('@font-face', page)


if __name__ == '__main__':
    unittest.main(verbosity=2)
