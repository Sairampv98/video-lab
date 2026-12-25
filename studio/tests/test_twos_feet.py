"""Cloud batch 27: no sliding feet on twos (shot_driver.gd).

A tiny shot in Godot: a character ("Walker", with an AnimationTree) walks along x at 1 m/s on the shot's own path, and its clip
moves its foot back along x at the same speed while the foot is down, so in the world the foot stands still, as in a walk. The
camera slides along x on its own path. Stepped frame by frame on twos:
- the foot's world position is the same in both frames of each pair (it slid by 1/24 m every other frame before);
- the walker's body moves only between pairs, and the camera still moves in every frame;
- without twos everything moves every frame as before, and the foot still stands.

Needs Godot (GODOT in studio.env).
Run: <venv python> -m unittest tests.test_twos_feet
"""
import json, re, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))
from test_tinynedo import godot  # noqa: E402

ADDON = STUDIO / 'tools' / 'previz2godot' / 'godot_addon'

GD = '''extends SceneTree
func _initialize() -> void: go.call_deferred()
func shot(twos: bool) -> Dictionary:
	var drv: Node3D = load("res://shot_driver.gd").new()
	drv.fps = 24; drv.frames = 24; drv.shot_name = "shot"
	if twos: drv.set_meta("on_twos", true)
	var cam := Camera3D.new(); cam.name = "Cam"; drv.add_child(cam)
	var walker := Node3D.new(); walker.name = "Walker"; drv.add_child(walker)
	var foot := Node3D.new(); foot.name = "Foot"; walker.add_child(foot)
	var lib := AnimationLibrary.new()
	var a := Animation.new(); a.length = 1.0
	var tr := a.add_track(Animation.TYPE_POSITION_3D); a.track_set_path(tr, "Cam")
	a.position_track_insert_key(tr, 0.0, Vector3(0, 1, 5)); a.position_track_insert_key(tr, 1.0, Vector3(0.6, 1, 5))
	var tw := a.add_track(Animation.TYPE_POSITION_3D); a.track_set_path(tw, "Walker")
	a.position_track_insert_key(tw, 0.0, Vector3.ZERO); a.position_track_insert_key(tw, 1.0, Vector3(1, 0, 0))
	lib.add_animation("shot", a)
	var ap := AnimationPlayer.new(); ap.name = "ShotAnimation"; ap.add_animation_library("", lib); drv.add_child(ap)
	# the walk clip: the planted foot goes back at the walking speed (relative to the body), so it stands in the world
	var walk := Animation.new(); walk.length = 1.0
	var ft := walk.add_track(Animation.TYPE_POSITION_3D); walk.track_set_path(ft, "Walker/Foot")
	walk.position_track_insert_key(ft, 0.0, Vector3(0.3, 0, 0)); walk.position_track_insert_key(ft, 1.0, Vector3(-0.7, 0, 0))
	var lib2 := AnimationLibrary.new(); lib2.add_animation("walk", walk)     # its own library: two players sharing one confuse Godot
	var cp := AnimationPlayer.new(); cp.name = "Clips"; cp.add_animation_library("", lib2); drv.add_child(cp)
	var at := AnimationTree.new(); at.name = "AnimationTree"; walker.add_child(at)
	at.anim_player = at.get_path_to(cp)
	at.root_node = at.get_path_to(drv)
	var node := AnimationNodeAnimation.new(); node.animation = "walk"
	at.tree_root = node; at.active = true
	root.add_child(drv)
	var out := {"foot": [], "body": [], "cam": []}
	for f in 9:
		drv.apply_frame(f, false)
		out["foot"].append(snappedf(foot.global_position.x, 0.0001))
		out["body"].append(snappedf(walker.position.x, 0.0001))
		out["cam"].append(snappedf(cam.position.x, 0.0001))
	drv.queue_free()
	return out
func go() -> void:
	print("FEET ", JSON.stringify({"twos": shot(true), "ones": shot(false)})); quit()
'''


def steps(v):
    return [abs(b - a) > 1e-4 for a, b in zip(v, v[1:])]


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class Feet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        shutil.copy(ADDON / 'shot_driver.gd', cls.tmp)
        (cls.tmp / 'go.gd').write_text(GD, encoding='utf-8')
        (cls.tmp / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n', encoding='utf-8')
        r = sp.run([str(godot()), '--headless', '--path', str(cls.tmp), '--script', 'res://go.gd'], capture_output=True, timeout=180)
        cls.log = (r.stdout + r.stderr).decode('utf-8', 'replace')
        m = re.search(r'^FEET (\{.*\})', cls.log, re.M)
        cls.got = json.loads(m[1]) if m else None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        self.assertIsNotNone(self.got, self.log[-2000:])

    def test_the_foot_stands_in_each_pair(self):
        t = self.got['twos']
        for k in range(0, 8, 2):
            self.assertAlmostEqual(t['foot'][k], t['foot'][k + 1], places=3, msg=f'frames {k} and {k + 1}: {t["foot"]}')

    def test_the_body_steps_and_the_camera_moves(self):
        t = self.got['twos']
        self.assertEqual(steps(t['body']), [False, True] * 4, t['body'])
        self.assertEqual(steps(t['cam']), [True] * 8, t['cam'])

    def test_on_ones_as_before(self):
        o = self.got['ones']
        self.assertEqual(steps(o['body']), [True] * 8, o['body'])
        self.assertEqual(o['cam'], self.got['twos']['cam'])
        self.assertEqual(steps(o['foot']), [False] * 8, o['foot'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
