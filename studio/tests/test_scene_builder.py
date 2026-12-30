"""Batch 65: the scene builder, step 1 (tools/scene_builder.py).

Batches 65 and 66. The three example layouts (an alley, a kitchen, a forest camp in samples/scene_builder) pass every check. Broken copies
of them get the plain sentence that says what is wrong: things going into each other, a thing floating or falling off,
a door closed off, the subject hidden, cut off or too small, a name that does not exist. The grey shot spec places each
thing where the layout says. With Godot on this computer the kitchen becomes a Godot scene and one picture, with the
cook in the middle of it.
Batch 66: things find their models (sample props, shelf characters) by name or as the layout says, and stand in their
boxes; the rest stays grey with a note; light and camera come from the script's own words; with Godot (and sculta), the
kitchen is dressed, and a table moved, a kettle put on it and the cook turned in Godot come back into the layout file."""
import copy, json, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
sys.path.insert(0, str(STUDIO / 'tools' / 'previz2godot'))
import scene_builder as SB  # noqa: E402

EX = STUDIO / 'samples' / 'scene_builder'


def load(name):
    return json.loads((EX / f'{name}.layout.json').read_text(encoding='utf-8'))


def thing(d, name):
    return next(t for t in d['things'] if t['name'] == name)


def problems(d):
    return SB.Layout(d).check()


class Checks(unittest.TestCase):
    def test_the_three_examples_are_right(self):
        for n in ('alley', 'kitchen', 'forest_camp'):
            self.assertEqual(problems(load(n)), [], n)

    def test_things_going_into_each_other(self):
        d = load('kitchen')
        thing(d, 'table')['at'] = [-0.6, 1.2]
        p = problems(d)
        self.assertTrue(any('counter and table go' in x and 'into each other' in x for x in p), p)

    def test_floating_and_falling_off(self):
        d = load('kitchen')
        thing(d, 'kettle')['at'] = [1.2, 1.55]           # past the counter's end
        p = problems(d)
        self.assertIn('kettle stands on counter, but its middle is not over counter: it would fall off', p)
        d = load('kitchen')
        thing(d, 'table')['lift_m'] = 0.3
        self.assertIn('table floats 30 cm above the ground with nothing under it', problems(d))
        d = load('alley')
        thing(d, 'lamp')['at'] = [1.2, 0.5]              # hung from the wall, but 15 cm off it
        p = problems(d)
        self.assertTrue(any(x.startswith('lamp hangs from right_wall but does not touch it') for x in p), p)

    def test_a_door_closed_off(self):
        d = load('kitchen')
        d['things'].append({'name': 'shelves', 'kind': 'furniture', 'size_m': [1.6, 0.5, 2.0], 'at': [1.7, 1.0]})
        p = problems(d)
        self.assertTrue(any(x.startswith('back_door cannot be reached on foot from cook') and 'shelves' in x for x in p), p)
        d = load('kitchen')
        thing(d, 'back_wall')['size_m'][0] = 5.0
        self.assertEqual(problems(d), [])                # the door in the wall opens it

    def test_the_camera_and_the_subject(self):
        d = load('kitchen')
        d['things'].append({'name': 'screen', 'kind': 'block', 'size_m': [2.0, 0.1, 2.2], 'at': [0.2, -1.2]})
        p = problems(d)
        self.assertTrue(any(x.startswith('cook is hidden from the camera: screen') for x in p), p)
        d = load('kitchen')
        d['camera']['look_at'] = [2.4, 1.0, 1.0]
        d['camera']['lens'] = 60
        p = problems(d)
        self.assertTrue(any('cook is cut off by the edge of the picture' in x for x in p), p)
        d = load('forest_camp')
        d['camera'] = {'at': [4.9, -4.9, 1.6], 'look_at': 'camper', 'lens': 14}
        thing(d, 'camper')['size_m'] = [0.1, 0.1, 0.3]
        p = problems(d)
        self.assertTrue(any(x.startswith('camper is too small in the picture') for x in p), p)
        d = load('forest_camp')
        d['camera'] = {'at': [-0.6, 2.0, 1.0], 'look_at': [-0.6, 4.0, 1.0]}
        self.assertIn('the camera looks away from camper: camper is behind it', problems(d))

    def test_names_and_sizes(self):
        d = load('alley')
        thing(d, 'crate_2')['on'] = 'crate_9'
        d['things'].append(copy.deepcopy(thing(d, 'lamp')))
        thing(d, 'runner')['size_m'] = [0.45, 0, 1.75]
        p = problems(d)
        self.assertIn("crate_2 is on 'crate_9', and there is no thing of that name", p)
        self.assertIn("the name 'lamp' is used twice", p)
        self.assertIn('runner: "size_m" must be [across, deep, high] in metres, all above zero', p)
        d = load('alley')
        thing(d, 'crate_1')['on'] = 'crate_2'
        self.assertTrue(any('stands on itself' in x for x in problems(d)))
        d = load('kitchen')
        thing(d, 'fridge')['at'] = [-2.4, 0.5]
        self.assertTrue(any(x.startswith('fridge reaches past the edge of the ground') for x in problems(d)))

    def test_the_format_command_says_what_to_write(self):
        r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'scene_builder.py'), 'format'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('"format": "layout/1"', r.stdout)
        self.assertIn('nothing floats', r.stdout)
        r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'scene_builder.py'), 'check', str(EX / 'alley.layout.json')],
                   capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_the_grey_shot_spec(self):
        import shotspec as ss
        lay = SB.Layout(load('kitchen'))
        spec = lay.shotspec()
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 's.json'
            p.write_text(json.dumps(spec), encoding='utf-8')
            s = ss.Spec(p)
            self.assertEqual(len(s.objects), 9)
        o = {x['name']: x for x in spec['objects']}
        self.assertEqual(o['kettle']['pos'], [-0.2, 1.55, 0.9])          # on the counter's top
        self.assertEqual(o['cook']['group'], 'lead')
        self.assertEqual(o['fridge']['rot'], [0, 0, 90.0])
        self.assertEqual(o['counter']['shapes'][0]['size'], [2.4, 0.6, 0.9])
        np.testing.assert_allclose(spec['camera']['keys'][0]['target'], [-0.4, 0.95, 0.825])


class Dressing(unittest.TestCase):
    def test_which_model_each_thing_gets(self):
        self.assertEqual(SB.choose('lamp', {'kind': 'prop'}), ('prop', 'lantern'))
        self.assertEqual(SB.choose('stool', {'kind': 'furniture'}), ('prop', 'stool'))
        self.assertEqual(SB.choose('bottle_2', {'kind': 'prop', 'look': 'a green potion bottle'}), ('prop', 'potion_bottle'))
        self.assertEqual(SB.choose('cook', {'kind': 'person', 'shelf': 'female_8'}), ('shelf', 'female_8'))
        self.assertEqual(SB.choose('dog', {'kind': 'animal'}), ('shelf', 'dog'))
        src, note = SB.choose('crate_1', {'kind': 'prop'})
        self.assertIsNone(src)
        self.assertIn('nothing like crate_1', note)
        src, note = SB.choose('runner', {'kind': 'person'})
        self.assertIsNone(src)
        self.assertIn('no character chosen: give it "shelf"', note)
        self.assertIn('set piece', SB.choose('back_wall', {'kind': 'wall'})[1])
        self.assertIn('no sample prop "anvil"', SB.choose('x', {'prop': 'anvil'})[1])

    def test_a_model_stands_in_its_box(self):
        # a model 2 m wide, 1 m deep, 0.5 m high, its middle at (1, 0.5) and its bottom at 0.2 (Y up: x, y=up, z=-deep)
        lo, hi = np.array([0.0, 0.2, -1.0]), np.array([2.0, 0.7, 0.0])
        s, off, real = SB.fit({'kind': 'furniture', 'size_m': [1.0, 1.0, 1.0]}, lo, hi)
        self.assertAlmostEqual(s, 0.5)
        np.testing.assert_allclose(off, [0.5, 0.25, 0.1])
        np.testing.assert_allclose(real, [1.0, 0.5, 0.25])
        s, _, real = SB.fit({'kind': 'person', 'size_m': [0.4, 0.3, 1.0]}, lo, hi)
        self.assertAlmostEqual(real[2], 1.0)                          # people by their height, even when wider than the box
        lay = SB.Layout(load('kitchen'))
        spec = lay.shotspec(dressing={'table': {'glb': 'models/x.glb', 'scale': 0.5, 'offset': off}})
        o = next(x for x in spec['objects'] if x['name'] == 'table')
        np.testing.assert_allclose(np.array(o['pos']) + np.array([off[0], off[1], off[2]]), [0.6, -0.4, 0.0], atol=1e-4)
        self.assertEqual(o['model'], {'glb': 'models/x.glb', 'scale': 0.5})
        np.testing.assert_allclose(o['shapes'][0]['at'], [off[0], off[1], off[2] + 0.375], atol=1e-5)

    def test_light_and_camera_from_the_script_words(self):
        d = load('alley')
        lay = SB.Layout(d)
        self.assertEqual(lay.place(), 'city_street')
        pal = lay.light()
        self.assertEqual(pal['sun_energy'], 0.8)                      # night
        self.assertGreater(pal['sun_dir'][2], 0)                      # sun from the back: toward the camera (Godot +Z)
        at, tgt, lens = lay.camera()
        self.assertEqual(lens, 45)                                    # a medium shot
        self.assertAlmostEqual(tgt[0], 0.1, places=3)
        self.assertLess(at[1], tgt[1])                                # in front of the runner
        d['shot'] = {'shot': 'close'}
        self.assertEqual(SB.Layout(d).camera()[2], 60)
        self.assertEqual(problems(d), [])
        d['time_of_day'] = 'teatime'
        with self.assertRaises(SystemExit):
            SB.Layout(d).light()
        self.assertIsNone(SB.Layout(load('kitchen')).place())
        spec = SB.Layout(load('kitchen')).shotspec(light=True)
        self.assertEqual(spec['floor_color'], '#B9B1A4')              # indoors: a floor, not the grass of the open air
        self.assertIn('sun_dir', spec['palette']['outdoor'])


def godot_ok():
    from paths import P
    try:
        g = P('GODOT')
    except SystemExit:
        return False
    return shutil.which(g) is not None or Path(g).exists()


@unittest.skipUnless(godot_ok(), 'Godot is not set up (GODOT in studio.env)')
class Grey(unittest.TestCase):
    def test_the_kitchen_in_godot(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            pic = Path(td) / 'kitchen.png'
            scene = SB.grey(EX / 'kitchen.layout.json', Path(td) / 'proj', pic, res='480x270', log=lambda *_: None)
            text = scene.read_text(encoding='utf-8')
            for n in ('counter', 'kettle', 'back_door', 'cook'):
                self.assertIn(f'[node name="{n}"', text)
            im = np.asarray(Image.open(pic).convert('RGB'), np.float32)
            self.assertEqual(im.shape, (270, 480, 3))
            mid = im[100:170, 215:265].reshape(-1, 3)          # the middle of the picture: the cook's warm grey
            warm = (mid[:, 0] - mid[:, 2] > 18).mean()
            self.assertGreater(warm, 0.5, warm)
        with self.assertRaises(SystemExit) as e:
            d = load('kitchen')
            thing(d, 'kettle')['at'] = [1.2, 1.55]
            with tempfile.TemporaryDirectory() as td:
                f = Path(td) / 'bad.layout.json'
                f.write_text(json.dumps(d), encoding='utf-8')
                SB.grey(f, Path(td) / 'proj')
        self.assertIn('kettle stands on counter', str(e.exception))


if __name__ == '__main__':
    unittest.main()


EDIT = r'''extends SceneTree
func _init() -> void:
	var root: Node3D = (load("res://shots/layout_kitchen_dressed.tscn") as PackedScene).instantiate()
	(root.get_node("table") as Node3D).position += Vector3(0.3, 0.0, 0.0)
	(root.get_node("kettle") as Node3D).position = Vector3(0.9, 0.75, 0.4) - (root.get_node("kettle") as Node3D).transform.basis * Vector3.ZERO
	(root.get_node("cook") as Node3D).rotate_y(deg_to_rad(30))
	var ps := PackedScene.new()
	ps.pack(root)
	ResourceSaver.save(ps, "res://shots/layout_kitchen_dressed.tscn")
	root.free()
	quit(0)
'''


@unittest.skipUnless(godot_ok(), 'Godot is not set up (GODOT in studio.env)')
class DressAndLearn(unittest.TestCase):
    def test_dressed_then_moved_in_godot(self):
        from paths import P
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            lay = td / 'kitchen.layout.json'
            shutil.copyfile(EX / 'kitchen.layout.json', lay)
            proj = td / 'proj'
            rep = {n: (what, note) for n, what, note in SB.dress(lay, proj, log=lambda *_: None)}
            self.assertEqual(rep['stool'][0], 'the sample prop stool')
            self.assertEqual(rep['back_door'][0], 'the sample prop door')
            self.assertEqual(rep['counter'][0], 'grey')
            self.assertIn('nothing like counter', rep['counter'][1])
            scene = (proj / 'shots' / 'layout_kitchen_dressed.tscn').read_text(encoding='utf-8')
            self.assertIn('prop_stool.glb', scene)
            (proj / 'edit.gd').write_text(EDIT, encoding='utf-8')         # what a person does in the editor, then Save
            r = sp.run([P('GODOT'), '--headless', '--path', proj, '--script', 'res://edit.gd'], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            changes, probs = SB.learn(lay, proj, log=lambda *_: None)
            d = json.loads(lay.read_text(encoding='utf-8'))
            self.assertEqual(thing(d, 'table')['at'], [0.9, -0.4])
            self.assertEqual(thing(d, 'kettle')['on'], 'table')
            np.testing.assert_allclose(thing(d, 'kettle')['at'], [0.9, -0.4], atol=1e-3)
            self.assertAlmostEqual(thing(d, 'cook')['turn_deg'], 30.0, places=2)
            self.assertIn('kettle now stands on table', changes)
            self.assertIn('table and stool go 30 cm into each other', probs)
