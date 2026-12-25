"""Cloud batch 34: a room from measurements (tools/room.py, a set piece's "room" in a video script).

- The sample room (samples/room/script.json) passes `script3d.py check`; a copy with impossible numbers fails, and each one is
  named in a plain sentence: a window wider than its wall, a window up through the ceiling, a door too low to walk through,
  two openings on top of each other, a bookcase taller than the room, a table poking through a wall, a negative width.
- The GLB has its walls, floor, ceiling and each piece of furniture as a named node, and the walls leave the window open.
- Light comes in through the window: in Godot, a sun behind the room lights a patch inside, and the same room with no window
  stays dark there.

Run: <venv python> -m unittest tests.test_room
"""
import copy, json, re, shutil, struct, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools'))
import room as RM  # noqa: E402
from test_tinynedo import godot  # noqa: E402

SAMPLE = STUDIO / 'samples' / 'room' / 'script.json'


def sample_room():
    d = json.loads(SAMPLE.read_text(encoding='utf-8'))
    return d, d['environments'][0]['set_pieces'][0]['room']


def glb_nodes(path):
    b = Path(path).read_bytes()
    n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n])
    binc = b[20 + n + 8:]
    out = {}
    for node in j['nodes']:
        prim = j['meshes'][node['mesh']]['primitives'][0]
        acc = j['accessors'][prim['attributes']['POSITION']]
        bv = j['bufferViews'][acc['bufferView']]
        out[node['name']] = np.frombuffer(binc, np.float32, acc['count'] * 3, bv.get('byteOffset', 0) + acc.get('byteOffset', 0)).reshape(-1, 3)
    return out


class Numbers(unittest.TestCase):
    def test_the_sample_checks(self):
        with tempfile.TemporaryDirectory() as t:
            r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'script3d.py'), 'check', str(SAMPLE), '--out', t],
                       capture_output=True, text=True, cwd=STUDIO, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout[-800:])

    def test_impossible_numbers_are_named(self):
        d, room = sample_room()
        bad = copy.deepcopy(room)
        bad['openings'] = [
            {'kind': 'window', 'wall': 'back', 'at_m': 1.0, 'width_m': 3.8, 'height_m': 1.0, 'sill_m': 0.9},
            {'kind': 'window', 'wall': 'right', 'at_m': 1.0, 'width_m': 1.0, 'height_m': 1.5, 'sill_m': 1.4},
            {'kind': 'door', 'wall': 'front', 'at_m': 0.5, 'width_m': 0.9, 'height_m': 1.2},
            {'kind': 'door', 'wall': 'front', 'at_m': 1.0, 'width_m': 0.9, 'height_m': 2.0}]
        bad['furniture'] = [{'name': 'bookcase', 'size_m': [0.4, 1.0, 3.0], 'at': [0, 0]},
                            {'name': 'table', 'size_m': [1.2, 0.8, 0.75], 'at': [1.9, 0]},
                            {'name': 'rug', 'size_m': [-1, 1, 0.01], 'at': [0, 0]}]
        d['environments'][0]['set_pieces'][0]['room'] = bad
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / 'script.json'
            f.write_text(json.dumps(d), encoding='utf-8')
            r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'script3d.py'), 'check', str(f), '--out', t],
                       capture_output=True, text=True, cwd=STUDIO, timeout=120)
        self.assertNotEqual(r.returncode, 0)
        for words in ('past the end of its 4.2 m wall', 'not below the 2.6 m ceiling', 'too low to walk through',
                      'overlaps opening 3', 'bookcase: it is 3.0 m high, taller than the 2.6 m room', 'table: at [1.9, 0]',
                      'pokes through a wall', 'rug: size_m [-1, 1, 0.01] has a side of 0 or less'):
            self.assertIn(words, r.stdout, r.stdout[-1500:])
        e = RM.problems({'width_m': 0.5, 'length_m': 4, 'height_m': 2.5})
        self.assertEqual(e, ['room: room width_m is 0.5 m; a room needs 1.0 to 100.0 m'])

    def test_the_glb(self):
        _, room = sample_room()
        with tempfile.TemporaryDirectory() as t:
            rep = RM.build(room, Path(t) / 'room.glb')
            nodes = glb_nodes(Path(t) / 'room.glb')
        self.assertEqual(set(nodes), {'walls', 'floor', 'ceiling', 'table', 'bench', 'shelf', 'bed'})
        self.assertEqual(rep['openings'], 2)
        boxes = [(b.min(0), b.max(0)) for b in nodes['walls'].reshape(-1, 24, 3)]
        inside = lambda p: any((lo - 1e-6 <= p).all() and (p <= hi + 1e-6).all() for lo, hi in boxes)    # noqa: E731
        W, L, t, lift = room['width_m'], room['length_m'], room['wall_m'], RM.LIFT
        win = room['openings'][0]                         # back wall, measured from the inside left
        centre = np.array([-W / 2 + win['at_m'] + win['width_m'] / 2, lift + win['sill_m'] + win['height_m'] / 2, -L / 2 - t / 2])
        self.assertFalse(inside(centre), 'the window is open')
        self.assertTrue(inside(centre + [0, 0, 0] + np.array([0, -win['height_m'] / 2 - 0.3, 0])), 'the wall below the sill')
        self.assertTrue(inside(np.array([W / 2 - 0.3, lift + 1.0, -L / 2 - t / 2])), 'the wall beside the window')


GD = '''extends SceneTree
func _initialize() -> void: go.call_deferred()
func one(glb: String, path: String) -> void:
	var view := SubViewport.new(); view.size = Vector2i(480, 270); view.own_world_3d = true; root.add_child(view)
	var w := Node3D.new(); view.add_child(w)
	var env := WorldEnvironment.new(); env.environment = Environment.new(); env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.6, 0.7, 0.9); env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.1, 0.1, 0.1); w.add_child(env)
	var doc := GLTFDocument.new(); var st := GLTFState.new()
	doc.append_from_file(ProjectSettings.globalize_path(glb), st); w.add_child(doc.generate_scene(st))
	var sun := DirectionalLight3D.new(); sun.shadow_enabled = true; sun.light_energy = 2.0; w.add_child(sun)
	sun.look_at_from_position(Vector3(0, 6, -9), Vector3(0, 0, 1))      # behind the back wall, low, shining in
	var cam := Camera3D.new(); cam.fov = 75; w.add_child(cam); cam.look_at_from_position(Vector3(1.6, 1.6, 2.2), Vector3(-0.2, 0.3, -0.5))
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	for k in 4: await RenderingServer.frame_post_draw
	view.get_texture().get_image().save_png(path)
	view.queue_free()
func go() -> void:
	await one("res://open.glb", "open.png")
	await one("res://shut.glb", "shut.png")
	print("ROOM done"); quit()
'''


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class Light(unittest.TestCase):
    def test_light_through_the_window(self):
        _, room = sample_room()
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            RM.build(room, t / 'open.glb')
            RM.build(dict(room, openings=[o for o in room['openings'] if o['kind'] != 'window']), t / 'shut.glb')
            (t / 'go.gd').write_text(GD, encoding='utf-8')
            (t / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n[rendering]\nrenderer/rendering_method="forward_plus"\n', encoding='utf-8')
            r = sp.run([str(godot()), '--path', str(t), '--script', 'res://go.gd'], capture_output=True, timeout=300, cwd=t)
            log = (r.stdout + r.stderr).decode('utf-8', 'replace')
            if re.search(r'no GPU device|Unable to create|no display', log, re.I):
                self.skipTest('no GPU or no window here')
            self.assertIn('ROOM done', log, log[-2000:])
            from PIL import Image
            lum = lambda p: np.asarray(Image.open(p).convert('L')).astype(float)     # noqa: E731
            a, b = lum(t / 'open.png'), lum(t / 'shut.png')
        lit = (a - b) > 40                                       # much brighter with the window than without
        self.assertGreater(lit.mean(), 0.01, f'{lit.mean():.4f} of the picture lit through the window')
        self.assertLess(float(np.percentile(b, 50)), 90, 'with no window the room is dim')


if __name__ == '__main__':
    unittest.main(verbosity=2)
