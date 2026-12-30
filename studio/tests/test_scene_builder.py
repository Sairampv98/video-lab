"""Batch 65: the scene builder, step 1 (tools/scene_builder.py).

The three example layouts (an alley, a kitchen, a forest camp in samples/scene_builder) pass every check. Broken copies
of them get the plain sentence that says what is wrong: things going into each other, a thing floating or falling off,
a door closed off, the subject hidden, cut off or too small, a name that does not exist. The grey shot spec places each
thing where the layout says. With Godot on this computer the kitchen becomes a Godot scene and one picture, with the
cook in the middle of it."""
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
            self.assertEqual(len(s.objects), 8)
        o = {x['name']: x for x in spec['objects']}
        self.assertEqual(o['kettle']['pos'], [-0.2, 1.55, 0.9])          # on the counter's top
        self.assertEqual(o['cook']['group'], 'lead')
        self.assertEqual(o['fridge']['rot'], [0, 0, 90.0])
        self.assertEqual(o['counter']['shapes'][0]['size'], [2.4, 0.6, 0.9])
        np.testing.assert_allclose(spec['camera']['keys'][0]['target'], [-0.4, 0.95, 0.825])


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
