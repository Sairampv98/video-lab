"""Batch 70: the shot check (tools/shot_check.py).

A small shot spec is made here: a person (a cylinder 1.8 m high) as the subject, a box on the floor, a camera 6 m away.
Its frames are drawn here too, from the same spec: moving stripes behind, each thing as a flat block where the camera
sees it. Then faults are made on purpose, each on its own:
- in the spec: the camera turned away, the camera far away, the camera so close that the person is cut off, a wall in
  front of the person, the box lifted off the floor, the person walking into the box, the person sunk into the floor,
  a camera that jumps from one place to another; and the same spec right, with a box standing on a table and a close
  shot that frames only head and shoulders, which are no faults;
- in the frames: one frame much brighter, one part of one frame brighter, a frame shown twice, a black frame, the
  picture jumping on;
each is found, in its own words, and nothing else is. The good shot gives no alarm.
On the lion and rabbit film in the repo (eight shots of a finished film, 62 s), the check finds one fault, which is real:
in s06 the rabbit walks behind the lion for about a second and can't be seen. A fault put into that film's s02 on
purpose (the camera turned away from the lion) is found too."""
import json, shutil, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools')); sys.path.insert(0, str(STUDIO / 'tools' / 'previz2godot'))
import shot_check as S  # noqa: E402
import shotspec as SS  # noqa: E402

FPS, SECONDS = 24, 2.0
W, H = 320, 180
LION = STUDIO / 'projects' / 'lion_and_rabbit'


def base_spec():
    return {'format': 'shotspec/1', 'id': 'test', 'fps': FPS, 'duration_s': SECONDS, 'up': 'z', 'units': 'm', 'floor': True,
            'camera': {'sensor_mm': 36, 'keys': [{'t': 0.0, 'position': [0, -6, 1.3], 'target': [0, 0, 0.9], 'lens': 35, 'easing': 'linear'},
                                                 {'t': SECONDS, 'position': [0.3, -6, 1.3], 'target': [0.3, 0, 0.9], 'lens': 35}]},
            'objects': [{'name': 'hero', 'pos': [0, 0, 0], 'rot': [0, 0, 0], 'group': 'lead',
                         'shapes': [{'prim': 'cyl', 'size': [0.5, 0.5, 1.8], 'at': [0, 0, 0.9], 'color': '#C08040'}]},
                        {'name': 'crate', 'pos': [1.5, 0.5, 0], 'rot': [0, 0, 20], 'group': 'prop',
                         'shapes': [{'prim': 'box', 'size': [0.6, 0.6, 0.6], 'at': [0, 0, 0.3], 'color': '#806040'}]}],
            'tracks': []}


def write(td, d, name='shot'):
    p = Path(td) / f'{name}.shotspec.json'
    p.write_text(json.dumps(d), encoding='utf-8')
    return p


def draw_frames(spec_path, folder, faults=()):
    """the shot drawn simply: stripes that move, each thing a block where the camera sees it. faults: names of picture faults"""
    spec = SS.Spec(spec_path)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    x = np.arange(W)
    frames = []
    for f in range(spec.frames):
        shift = f * 2 + (28 if 'jump' in faults and f >= 30 else 0)
        stripe = (110 + 60 * np.sin((x + shift) / 9.0)).astype(np.uint8)
        a = np.repeat(np.repeat(stripe[None, :, None], H, 0), 3, 2).copy()
        a[H // 2:] = (a[H // 2:] * 0.5 + 40).astype(np.uint8)              # the floor darker
        im = Image.fromarray(a)
        d = ImageDraw.Draw(im)
        t = f / FPS
        world = spec.world_all(t)
        cam = S.camera_of(spec, t, W / H)
        for o in sorted(spec.objects, key=lambda o: -np.linalg.norm(np.asarray(world[o['name']][0][1]) - cam['at'])):
            sh = S.shape_frames(spec, world, o['name'])
            if not sh:
                continue
            b = S.bbox(cam, S.points_of(sh))
            if b:
                d.rectangle([b[0] * W, b[1] * H, b[2] * W, b[3] * H], fill=o['shapes'][0].get('color', '#888888'))
        frames.append(np.asarray(im).copy())
    if 'flicker' in faults:
        frames[10] = np.clip(frames[10].astype(int) + 45, 0, 255).astype(np.uint8)
    if 'flicker_part' in faults:
        frames[20][:H // 6, :W // 8] = np.clip(frames[20][:H // 6, :W // 8].astype(int) + 70, 0, 255).astype(np.uint8)
    if 'stutter' in faults:
        frames[26] = frames[25].copy()
    if 'blank' in faults:
        frames[40] = np.zeros_like(frames[40])
    for f, a in enumerate(frames):
        Image.fromarray(a).save(folder / f'frame{f:04d}.png')
    return folder


def kinds(result):
    return sorted({(e['kind'], e['what']) for e in result['faults']})


class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = Path(tempfile.mkdtemp())

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.td, ignore_errors=True)

    def run_spec(self, d, name, shot=None):
        p = write(self.td, d, name)
        frames = draw_frames(p, self.td / name)
        return S.check_shot(p, frames, shot_type=shot)

    def test_the_good_shot_has_no_fault(self):
        self.assertEqual(kinds(self.run_spec(base_spec(), 'good')), [])

    def test_camera_turned_away(self):
        d = base_spec()
        for k in d['camera']['keys']:
            k['target'] = [k['position'][0], -12, 1.3]
        self.assertIn(('subject', 'hero is not in the picture'), kinds(self.run_spec(d, 'away')))

    def test_camera_far_away(self):
        d = base_spec()
        for k in d['camera']['keys']:
            k['position'][1] = -90
        r = kinds(self.run_spec(d, 'far'))
        self.assertTrue(any(k == 'subject' and 'too small' in w for k, w in r), r)

    def test_subject_cut_off(self):
        d = base_spec()
        for k in d['camera']['keys']:
            k['position'], k['target'] = [k['position'][0], -1.6, 0.4], [k['target'][0], 0, 0.3]
        self.assertIn(('subject', 'hero is cut off by the edge of the picture'), kinds(self.run_spec(d, 'cut')))

    def test_a_close_shot_frames_the_head_only(self):
        d = base_spec()
        for k in d['camera']['keys']:
            k['position'], k['target'] = [k['position'][0], -1.8, 1.55], [k['target'][0], 0, 1.5]
        self.assertTrue(any('cut off' in w for _, w in kinds(self.run_spec(d, 'close_any'))))      # as a plain shot: cut off
        self.assertEqual(kinds(self.run_spec(d, 'close', shot='close')), [])                     # as a close shot: right

    def test_hidden_behind_a_wall(self):
        d = base_spec()
        d['objects'].append({'name': 'wall', 'pos': [0, -2, 0], 'group': 'set',
                             'shapes': [{'prim': 'box', 'size': [3, 0.2, 2.5], 'at': [0, 0, 1.25]}]})
        self.assertIn(('subject', 'hero is hidden behind something'), kinds(self.run_spec(d, 'wall')))

    def test_a_box_that_floats(self):
        d = base_spec()
        d['objects'][1]['pos'][2] = 0.4
        self.assertEqual(kinds(self.run_spec(d, 'float')), [('float', 'crate floats above the ground')])

    def test_a_box_on_a_table_does_not_float(self):
        d = base_spec()
        d['objects'][1]['pos'][2] = 0.75
        d['objects'].append({'name': 'table', 'pos': [1.5, 0.5, 0], 'group': 'prop',
                             'shapes': [{'prim': 'box', 'size': [1.2, 0.8, 0.75], 'at': [0, 0, 0.375]}]})
        self.assertEqual(kinds(self.run_spec(d, 'table')), [])

    def test_walking_into_the_box(self):
        d = base_spec()
        d['tracks'] = [{'object': 'hero', 'prop': 'pos', 'keys': [[0.0, [0, 0, 0]], [SECONDS, [1.5, 0.5, 0]]]}]
        r = self.run_spec(d, 'through')
        self.assertEqual(kinds(r), [('through', 'hero and crate go through each other')])
        e = r['faults'][0]
        self.assertGreater(e['spans'][0][0], 24)          # only once the person has come near the box

    def test_sunk_into_the_floor(self):
        d = base_spec()
        d['objects'][0]['pos'][2] = -0.3
        self.assertIn(('sink', 'hero sinks into the ground'), kinds(self.run_spec(d, 'sink')))

    def test_the_camera_jumps(self):
        d = base_spec()
        d['camera']['keys'] = [{'t': 0.0, 'position': [0, -6, 1.3], 'target': [0, 0, 0.9], 'lens': 35, 'easing': 'linear'},
                               {'t': 1.0, 'position': [0.2, -6, 1.3], 'target': [0.2, 0, 0.9], 'lens': 35, 'easing': 'step'},
                               {'t': 1.05, 'position': [-1.5, -5.5, 1.3], 'target': [0, 0, 0.9], 'lens': 35, 'easing': 'linear'},
                               {'t': SECONDS, 'position': [-1.3, -5.5, 1.3], 'target': [0, 0, 0.9], 'lens': 35}]
        r = self.run_spec(d, 'camjump')
        self.assertTrue(any(k == 'camera' for k, _ in kinds(r)), kinds(r))


class Picture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = Path(tempfile.mkdtemp())
        cls.spec = write(cls.td, base_spec())

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.td, ignore_errors=True)

    def faults(self, fault):
        r = S.check_shot(self.spec, draw_frames(self.spec, self.td / fault, (fault,)))
        return [(e['kind'], e['what'], e['spans'][0][0]) for e in r['faults']]

    def test_one_bright_frame(self):
        self.assertEqual(self.faults('flicker'), [('flicker', 'the picture flickers for one frame', 10)])

    def test_one_part_flickers(self):
        self.assertEqual(self.faults('flicker_part'), [('flicker', 'a part of the picture flickers for one frame', 20)])

    def test_a_frame_shown_twice(self):
        self.assertEqual(self.faults('stutter'), [('stutter', 'a frame repeats while the picture moves (a stutter)', 26)])

    def test_a_black_frame(self):
        self.assertEqual(self.faults('blank'), [('blank', 'a blank frame', 40)])

    def test_the_picture_jumps(self):
        self.assertEqual(self.faults('jump'), [('jump', 'the picture jumps', 30)])

    def test_the_report_has_a_picture_for_each_fault(self):
        frames = draw_frames(self.spec, self.td / 'rep', ('flicker', 'blank'))
        r = S.check_shot(self.spec, frames)
        out = self.td / 'report'
        summary = S.report([r], lambda s, i: (frames, i), out, 'test')
        self.assertEqual(summary['faults'], 2)
        for it in summary['by_shot'][0]['faults']:
            self.assertTrue((out / it['picture']).exists())
        self.assertTrue((out / 'shot_check.html').exists() and (out / 'shot_check.png').exists())


@unittest.skipUnless((LION / 'linux_run' / 'lion_and_rabbit_720p.mp4').exists(), 'the lion and rabbit film is not here')
class LionAndRabbit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = Path(tempfile.mkdtemp())

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.td, ignore_errors=True)

    def test_the_good_film(self):
        s = S.film(LION / 'linux_run', out=self.td / 'good', log=lambda *_: None)
        self.assertEqual(s['shots'], 8)
        found = [(r['shot'], f['what']) for r in s['by_shot'] for f in r['faults']]
        # the one fault is real: in s06 the rabbit walks behind the lion and can't be seen for about a second
        self.assertEqual(found, [('s06', 'shashaka is hidden behind something')])

    def test_a_fault_put_in_on_purpose(self):
        run = self.td / 'run'
        (run / 'shots').mkdir(parents=True)
        shutil.copy(LION / 'linux_run' / 'timeline.json', run / 'timeline.json')
        shutil.copytree(LION / 'linux_run' / 'env', run / 'env')
        d = json.loads((LION / 'linux_run' / 'shots' / 's02.shotspec.json').read_text(encoding='utf-8'))
        for k in d['camera']['keys']:                      # the camera looks the other way
            p, t = k['position'], k['target']
            k['target'] = [2 * p[0] - t[0], 2 * p[1] - t[1], t[2]]
        (run / 'shots' / 's02.shotspec.json').write_text(json.dumps(d), encoding='utf-8')
        s = S.film(run, video=LION / 'linux_run' / 'lion_and_rabbit_720p.mp4', script=LION / 'script.json', out=self.td / 'bad',
                   only=['s02'], log=lambda *_: None)
        self.assertIn('bhasuraka is not in the picture', [f['what'] for f in s['by_shot'][0]['faults']])


if __name__ == '__main__':
    unittest.main()
