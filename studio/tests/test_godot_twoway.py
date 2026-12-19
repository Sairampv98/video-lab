"""Godot two-way editing: shot spec -> Godot scene with an EditKeys layer -> edited in Godot -> back into the spec.

Covers: an unchanged scene reads back as no changes (rotations unwrapped, so a 250 degree key stays 250); editing a camera
key, adding a camera key, moving and turning a still object, moving one key of a move and changing a lens all come back
as spec values; the edit file holds only those edits; script3d.apply_edits puts them back on a regenerated spec, with key
times scaled when the shot's length changed; a rebuild from the edited spec bakes the new camera. Needs Godot (GODOT in
studio.env); skipped without it.
"""
import json
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
sys.path.insert(0, str(STUDIO / 'tools' / 'previz2godot'))
from paths import P              # noqa: E402
import script3d                  # noqa: E402

PY = sys.executable
P2G = STUDIO / 'tools' / 'previz2godot' / 'previz2godot.py'
G2S = STUDIO / 'tools' / 'previz2godot' / 'godot2spec.py'

SPEC = {
    'format': 'shotspec/1', 'id': 'tw', 'title': 'two-way test', 'fps': 24, 'duration_s': 4.0, 'up': 'z', 'units': 'm',
    'source': {}, 'floor': True,
    'camera': {'sensor_mm': 36, 'keys': [
        {'t': 0.0, 'position': [0, -6, 1.6], 'target': [0, 0, 0.8], 'lens': 35, 'easing': 'in_out_sine'},
        {'t': 4.0, 'position': [1, -5, 1.4], 'target': [0, 0, 0.8], 'lens': 40, 'easing': 'in_out_sine'}]},
    'objects': [
        {'name': 'Walker', 'parent': None, 'pos': [-2, 0, 0], 'rot': [0, 0, -90], 'group': 'lead',
         'shapes': [{'prim': 'cyl', 'size': [0.4, 0.4, 1.6], 'at': [0, 0, 0.8], 'rot': [0, 0, 0], 'color': '#C9A66B'}]},
        {'name': 'Box', 'parent': None, 'pos': [2, 1, 0], 'rot': [0, 0, 0], 'group': 'set',
         'shapes': [{'prim': 'box', 'size': [1, 1, 1], 'at': [0, 0, 0.5], 'rot': [0, 0, 0], 'color': '#8899AA'}]}],
    'tracks': [
        {'object': 'Walker', 'prop': 'pos', 'keys': [[0.0, [-2, 0, 0], 'linear'], [1.0, [-2, 0, 0], 'in_out_sine'], [3.0, [1, 0, 0], 'linear']]},
        {'object': 'Walker', 'prop': 'rot', 'keys': [[0.0, [0, 0, -90], 'linear'], [3.5, [0, 0, 250], 'linear']]}],
    'labels': [], 'events': []}

EDIT = r'''extends SceneTree
func _init() -> void:
	var root: Node3D = (load("res://shots/tw.tscn") as PackedScene).instantiate()
	var cam: Node3D = root.get_node("EditKeys/Camera")
	(cam.get_node("K00") as Marker3D).position += Vector3(1.0, 0.5, 0.0)
	var k1: Marker3D = cam.get_node("K01")
	var key: Dictionary = k1.get_meta("key").duplicate()
	key["lens"] = 60.0
	k1.set_meta("key", key)
	var mid: Marker3D = k1.duplicate()
	mid.name = "Kmid"
	var mk: Dictionary = key.duplicate()
	mk["t"] = 2.0
	mk["lens"] = 50.0
	mid.set_meta("key", mk)
	cam.add_child(mid)
	mid.owner = root
	var box: Node3D = root.get_node("Box")
	box.position += Vector3(0.0, 0.0, 1.0)
	box.rotate_y(deg_to_rad(45))
	var pos: Node3D = root.get_node("EditKeys/Keys_Walker/pos")
	(pos.get_node("K02") as Marker3D).position += Vector3(0.0, 0.0, -2.0)
	var ps := PackedScene.new()
	ps.pack(root)
	ResourceSaver.save(ps, "res://shots/tw.tscn")
	root.free()
	quit(0)
'''

PROJECT = '''config_version=5
[application]
config/name="two-way test"
config/features=PackedStringArray("4.8", "Forward Plus")
[autoload]
ShotLook="*res://addons/previz2godot/shot_look.gd"
'''


def godot_ok():
    try:
        g = P('GODOT')
    except SystemExit:
        return False
    return shutil.which(g) is not None or Path(g).exists()


@unittest.skipUnless(godot_ok(), 'Godot is not set up (GODOT in studio.env)')
class TwoWay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.proj = cls.tmp / 'proj'
        cls.proj.mkdir()
        (cls.proj / 'project.godot').write_text(PROJECT, encoding='utf-8')
        cls.spec = cls.tmp / 'tw.shotspec.json'
        cls.spec.write_text(json.dumps(SPEC, indent=1), encoding='utf-8')
        cls.edits = cls.tmp / 'edits' / 'tw.json'
        r = sp.run([PY, '-I', P2G, cls.spec, '--project', cls.proj, '--edits', cls.edits], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def g2s(self, *extra):
        r = sp.run([PY, '-I', G2S, '--scene', 'res://shots/tw.tscn', '--project', self.proj, *extra], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def test_1_unchanged_scene_reads_back_as_no_change(self):
        self.assertIn('no changes', self.g2s('--dry-run'))

    def test_2_edits_come_back_and_survive_regeneration(self):
        (self.proj / 'edit.gd').write_text(EDIT, encoding='utf-8')          # what a person does in the editor, then Save
        r = sp.run([P('GODOT'), '--headless', '--path', self.proj, '--script', 'res://edit.gd'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        out = self.g2s('--rebuild')
        self.assertIn('camera: 3 keys (was 2)', out)
        spec = json.loads(self.spec.read_text(encoding='utf-8'))
        cam = spec['camera']['keys']
        self.assertEqual([k['t'] for k in cam], [0.0, 2.0, 4.0])
        self.assertEqual([k['lens'] for k in cam], [35.0, 50.0, 60.0])
        self.assertAlmostEqual(cam[0]['position'][0], 1.0, places=4)      # Godot +X is spec +X
        self.assertAlmostEqual(cam[0]['position'][2], 2.1, places=4)      # Godot +Y is spec +Z
        box = next(o for o in spec['objects'] if o['name'] == 'Box')
        self.assertAlmostEqual(box['pos'][1], 0.0, places=4)              # Godot +Z is spec -Y: 1 -> 0
        self.assertAlmostEqual(box['rot'][2], 45.0, places=3)             # turned about the up axis
        walker = {t['prop']: t['keys'] for t in spec['tracks']}
        self.assertAlmostEqual(walker['pos'][2][1][1], 2.0, places=4)     # last key moved 2 m toward +Y
        self.assertEqual(walker['rot'][1][1], [0, 0, 250])                # untouched rotation keeps its unwrapped angle
        ed = json.loads(self.edits.read_text(encoding='utf-8'))
        self.assertEqual(set(ed['objects']), {'Box'})
        self.assertEqual(set(ed['tracks']), {'Walker.pos'})
        # a fresh spec from the script, 8 s long now: the edits go back on top, key times scaled by 2
        fresh = json.loads(json.dumps(SPEC))
        fresh['duration_s'] = 8.0
        n = script3d.apply_edits(fresh, self.edits)
        self.assertEqual(n, 3)
        self.assertEqual([k['t'] for k in fresh['camera']['keys']], [0.0, 4.0, 8.0])
        self.assertAlmostEqual(next(o for o in fresh['objects'] if o['name'] == 'Box')['rot'][2], 45.0, places=3)
        # the rebuilt scene bakes the new camera: its first frame starts at the edited key
        built = json.loads((self.proj / 'shots' / 'tw.godot.json').read_text(encoding='utf-8'))
        self.assertAlmostEqual(built['camera']['pos'][0], 1.0, places=4)
        # and reading the rebuilt scene again finds nothing new
        self.assertIn('no changes', self.g2s('--dry-run'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
