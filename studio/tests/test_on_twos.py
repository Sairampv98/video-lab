"""Cloud batch 17: characters on twos (shot_driver.gd `on_twos` / --twos, from the script's on_twos).

A tiny shot in Godot: the shot's own animation slides the camera along x every frame, and an AnimationTree turns a "character"
part all the time. Stepped frame by frame with shot_driver.gd:
- on twos, the part's turn is the same in frames 2k and 2k+1 and changes between 2k+1 and 2k+2, while the camera moves every frame;
- without it the part turns on every frame, as before.
And the setting travels: script3d writes on_twos into the shotspec (a scene can turn it off), previz2godot passes it to Godot.

Needs Godot (GODOT in studio.env) for the first part.
Run: <venv python> -m unittest tests.test_on_twos
"""
import json, re, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools')); sys.path.insert(0, str(STUDIO / 'tools' / 'previz2godot'))
from test_tinynedo import godot  # noqa: E402

ADDON = STUDIO / 'tools' / 'previz2godot' / 'godot_addon'

GD = '''extends SceneTree
func _initialize() -> void: go.call_deferred()
func shot(twos: bool) -> Dictionary:
	var drv: Node3D = load("res://shot_driver.gd").new()
	drv.fps = 24; drv.frames = 12; drv.shot_name = "shot"
	if twos: drv.set_meta("on_twos", true)
	var cam := Camera3D.new(); cam.name = "Cam"; drv.add_child(cam)
	var part := Node3D.new(); part.name = "Part"; drv.add_child(part)
	var lib := AnimationLibrary.new()
	var a := Animation.new(); a.length = 0.5
	var tr := a.add_track(Animation.TYPE_POSITION_3D); a.track_set_path(tr, "Cam")
	a.position_track_insert_key(tr, 0.0, Vector3.ZERO); a.position_track_insert_key(tr, 0.5, Vector3(1, 0, 0))
	lib.add_animation("shot", a)
	var spin := Animation.new(); spin.length = 1.0; spin.loop_mode = Animation.LOOP_LINEAR
	var rt := spin.add_track(Animation.TYPE_ROTATION_3D); spin.track_set_path(rt, "Part")
	spin.rotation_track_insert_key(rt, 0.0, Quaternion.IDENTITY)
	spin.rotation_track_insert_key(rt, 0.5, Quaternion(Vector3.UP, PI * 0.999))
	spin.rotation_track_insert_key(rt, 1.0, Quaternion(Vector3.UP, PI * 1.998))
	var ap := AnimationPlayer.new(); ap.name = "ShotAnimation"; ap.add_animation_library("", lib); drv.add_child(ap)
	var lib2 := AnimationLibrary.new(); lib2.add_animation("spin", spin)    # its own library: two players sharing one confuse Godot
	var cp := AnimationPlayer.new(); cp.name = "Clips"; cp.add_animation_library("", lib2); drv.add_child(cp)
	var at := AnimationTree.new(); at.name = "Tree"; drv.add_child(at)
	at.anim_player = at.get_path_to(cp)
	var node := AnimationNodeAnimation.new(); node.animation = "spin"
	at.tree_root = node; at.active = true
	root.add_child(drv)
	var out := {"part": [], "cam": [], "hold": []}
	for f in 7:
		drv.apply_frame(f, false)
		out["part"].append(snappedf(part.quaternion.get_euler().y, 0.0001))
		out["cam"].append(snappedf(cam.position.x, 0.0001))
		out["hold"].append(get_meta("tinynedo_hold"))
	drv.queue_free()
	return out
func go() -> void:
	print("TWOS ", JSON.stringify({"twos": shot(true), "ones": shot(false)})); quit()
'''


def steps(v):
    return [abs(b - a) > 1e-4 for a, b in zip(v, v[1:])]


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class InGodot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        shutil.copy(ADDON / 'shot_driver.gd', cls.tmp)
        (cls.tmp / 'go.gd').write_text(GD, encoding='utf-8')
        (cls.tmp / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n', encoding='utf-8')
        r = sp.run([str(godot()), '--headless', '--path', str(cls.tmp), '--script', 'res://go.gd'], capture_output=True, timeout=180)
        cls.log = (r.stdout + r.stderr).decode('utf-8', 'replace')
        m = re.search(r'^TWOS (\{.*\})', cls.log, re.M)
        cls.got = json.loads(m[1]) if m else None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        self.assertIsNotNone(self.got, self.log[-2000:])

    def test_on_twos_the_pose_holds_two_frames(self):
        t = self.got['twos']
        self.assertEqual(steps(t['part']), [False, True, False, True, False, True], t['part'])
        self.assertEqual(steps(t['cam']), [True] * 6, 'the camera moves every frame')
        self.assertEqual(t['hold'], [False, True] * 3 + [False], 'clothes and hair are told to wait')

    def test_on_ones_as_before(self):
        o = self.got['ones']
        self.assertEqual(steps(o['part']), [True] * 6, o['part'])
        self.assertEqual(o['cam'], self.got['twos']['cam'])
        self.assertFalse(any(o['hold']))


class Travels(unittest.TestCase):
    """script3d writes on_twos into the shotspec only when it is on; previz2godot passes it to the scene file Godot builds from"""

    def spec(self, d, **extra):
        doc = {'format': 'shotspec/1', 'id': 'x', 'title': 'x', 'fps': 24, 'duration_s': 1.0, 'up': 'z', 'units': 'm', 'floor': False,
               'camera': {'sensor_mm': 36, 'keys': [{'t': 0.0, 'position': [0, -4, 1], 'target': [0, 0, 1], 'lens': 45}]},
               'objects': [], 'tracks': [], 'labels': [], 'events': [], **extra}
        p = Path(d) / 'x.shotspec.json'
        p.write_text(json.dumps(doc), encoding='utf-8')
        import shotspec as SS
        return SS.Spec(p)

    def test_previz2godot_passes_it_on(self):
        import previz2godot as PG
        with tempfile.TemporaryDirectory() as t:
            self.assertTrue(PG.build_json(self.spec(t, on_twos=True), {}, Path(t))['on_twos'])
            self.assertNotIn('on_twos', PG.build_json(self.spec(t), {}, Path(t)), 'a shot without it is built as before')
        self.assertIn('set_meta("on_twos", true)', (ADDON / 'build_scene.gd').read_text(encoding='utf-8'))

    def test_schema_takes_it(self):
        sch = json.loads((STUDIO / 'schemas' / 'video_script.v1.json').read_text(encoding='utf-8'))
        self.assertEqual(sch['properties']['on_twos']['type'], 'boolean')


if __name__ == '__main__':
    unittest.main(verbosity=2)
