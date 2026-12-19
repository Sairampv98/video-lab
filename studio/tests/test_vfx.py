"""vfx.py: script cues -> EffectCraft layers placed on the 3D shot, and people's EffectCraft edits kept on the next run.

Covers: the screen position of a 3D point agrees with the Godot camera basis (shotspec.look_basis_yup), roll included,
and a metre is the right number of pixels; a splash cue keys its emitter every frame and stops emitting; the layer hash
ignores ids; with EffectCraft present: its particle units still match the constants vfx.py uses, and a scene built, then
edited (one auto_ layer changed, one deleted, one layer added), then built again keeps all three edits, and --reset
brings the script's layers back. Needs ffmpeg for the test clip and EFFECTCRAFT_CLI for the EffectCraft tests.
"""
import json
import math
import os
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools')); sys.path.insert(0, str(STUDIO / 'tools' / 'previz2godot'))
import vfx as V            # noqa: E402
import shotspec as ss      # noqa: E402
from paths import P        # noqa: E402


def find(cmd):
    try:
        exe = P(cmd)
    except SystemExit:
        return None
    return exe if (Path(exe).exists() or shutil.which(exe)) else None


EC = find('EFFECTCRAFT_CLI')
FF = find('FFMPEG') or shutil.which('ffmpeg')


def spec_doc(roll=0.0, dur=2.0):
    return {'format': 'shotspec/1', 'id': 't01', 'title': 'test', 'fps': 24, 'duration_s': dur, 'up': 'z', 'units': 'm',
            'source': {'head_s': 0.0, 'use_s': dur}, 'floor': False,
            'camera': {'sensor_mm': 36, 'keys': [{'t': 0.0, 'position': [1.0, -6.0, 1.6], 'target': [0.0, 0.0, 0.8], 'lens': 35, 'roll': roll},
                                                 {'t': dur, 'position': [-1.0, -5.5, 1.7], 'target': [0.0, 0.0, 0.8], 'lens': 40, 'roll': roll}]},
            'objects': [{'name': 'Set_well', 'parent': None, 'pos': [0.0, 0.0, 0.0], 'rot': [0, 0, 0], 'group': 'set', 'shapes': []},
                        {'name': 'hare', 'parent': None, 'pos': [-1.0, 0.0, 0.0], 'rot': [0, 0, 0], 'group': 'lead', 'shapes': []}],
            'tracks': [{'object': 'hare', 'prop': 'pos', 'keys': [[0.0, [-1.0, 0.0, 0.0]], [dur, [1.0, 0.5, 0.0]]]}],
            'labels': [], 'events': []}


def write_spec(d, folder):
    p = Path(folder) / 'shotspec.json'
    p.write_text(json.dumps(d), encoding='utf-8')
    return p


class Projection(unittest.TestCase):
    def test_matches_the_godot_camera_basis(self):
        with tempfile.TemporaryDirectory() as td:
            for roll in (0.0, 12.0):
                shot = V.Shot(write_spec(spec_doc(roll), td))
                for t in (0.0, 0.7, 2.0):
                    cam = shot.spec.camera(t)
                    py, ty = ss.p_zy(cam['position']), ss.p_zy(cam['target'])
                    B = ss.look_basis_yup(py, ty, cam['roll'])
                    th = 18.0 / cam['lens']
                    for p in ([0, 0, 0.6], [0.7, 0.4, 1.3], [-1.2, 1.5, 0.1]):
                        q = [a - b for a, b in zip(ss.p_zy(p), py)]
                        x = sum(q[i] * B[i][0] for i in range(3)); y = sum(q[i] * B[i][1] for i in range(3)); z = -sum(q[i] * B[i][2] for i in range(3))
                        want = (960 * (1 + x / z / th), 540 - y / z / th * 960)
                        got = V.project(cam, p)
                        self.assertAlmostEqual(got[0], want[0], places=3)
                        self.assertAlmostEqual(got[1], want[1], places=3)

    def test_target_is_the_centre_and_a_metre_is_ppm_pixels(self):
        with tempfile.TemporaryDirectory() as td:
            shot = V.Shot(write_spec(spec_doc(), td))
            cam = shot.spec.camera(0.0)
            x, y, z, ppm, _ = V.project(cam, cam['target'])
            self.assertAlmostEqual(x, 960, places=3); self.assertAlmostEqual(y, 540, places=3)
            d = math.dist(cam['position'], cam['target'])
            self.assertAlmostEqual(z, d, places=6)
            self.assertAlmostEqual(ppm, 960 / (d * 18.0 / 35), places=4)

    def test_behind_the_camera_is_none(self):
        with tempfile.TemporaryDirectory() as td:
            shot = V.Shot(write_spec(spec_doc(), td))
            self.assertIsNone(V.project(shot.spec.camera(0.0), [2.0, -12.0, 1.0]))


class Cues(unittest.TestCase):
    def test_splash_keys_its_emitter_every_frame_and_stops(self):
        with tempfile.TemporaryDirectory() as td:
            shot = V.Shot(write_spec(spec_doc(), td))
            steps, note = V.cue_commands(shot, {'type': 'splash', 'at': 'well', 'up_m': 0.6, 't': 0.25}, 'auto_splash_1', seed=7)
            pos = [s for s in steps if s['params'].get('path', '').endswith('producer/position')]
            times = [s['params']['time'] for s in pos]
            self.assertGreater(len(pos), 20)
            self.assertTrue(all(abs((b - a) * 24 - 1) < 0.01 for a, b in zip(times, times[1:])))
            rate = [s['params']['value'] for s in steps if s['params'].get('path', '').endswith('birthRate')]
            self.assertEqual(rate[-1], 0.0); self.assertGreater(max(rate), 0)
            self.assertTrue(any(s['params'].get('effect') == 'ec.transition.linearwipe' for s in steps))
            self.assertNotIn('OFF SCREEN', note)

    def test_a_moving_anchor_is_followed(self):
        with tempfile.TemporaryDirectory() as td:
            shot = V.Shot(write_spec(spec_doc(), td))
            tr = shot.track('hare', 0.0, 0.0, 2.0)
            self.assertGreater(tr[-1][1] - tr[0][1], 100)        # walks 2 m to screen right

    def test_hash_ignores_ids(self):
        a = {'id': 3, 'name': 'x', 'comment': 'c', 'props': {'uid': 9, 'value': 1, 'children': [{'uid': 10, 'v': 2}]}}
        b = {'id': 4, 'name': 'x', 'comment': '', 'props': {'uid': 19, 'value': 1, 'children': [{'uid': 11, 'v': 2}]}}
        self.assertEqual(V.layer_hash(a), V.layer_hash(b))
        b['props']['value'] = 2
        self.assertNotEqual(V.layer_hash(a), V.layer_hash(b))


@unittest.skipUnless(EC and FF, 'needs EFFECTCRAFT_CLI and ffmpeg')
class WithEffectCraft(unittest.TestCase):
    def setUp(self):
        self.td = Path(tempfile.mkdtemp())
        self.ec = V.EC(EC)

    def tearDown(self):
        shutil.rmtree(self.td, ignore_errors=True)

    def lit(self, png):
        from PIL import Image
        im = Image.open(png).convert('L')
        w, h = im.size
        px = im.load()
        pts = [(x, y) for y in range(0, h, 2) for x in range(0, w, 2) if px[x, y] > 60]
        return pts

    def test_particle_units(self):
        E = V.PS
        steps = [V.cmd('comp.new', name='c', width=1920, height=1080, frameRate=24, duration=2, open=True, background=[0, 0, 0]),
                 V.cmd('layer.newSolid', name='p', color='#000000'), V.cmd('effect.apply', effect='ec.sim.ccparticlesystems2', layers=['p'])]
        for k, v in {'birthRate': 0.3, 'longevity': 5, 'producer/position': [960, 900], 'physics/animation': 1, 'physics/velocity': 1.0,
                     'physics/gravity': 0.0, 'physics/direction': 0.0, 'physics/extra': 0.0, 'particle/particleType': 2,
                     'particle/birthSize': 0.2, 'particle/deathSize': 0.2, 'particle/maxOpacity': 100, 'particle/birthColor': [1, 1, 1, 1],
                     'particle/deathColor': [1, 1, 1, 1]}.items():
            steps.append(V.setp('p', E + k, v))
        proj = self.td / 'u.ecproj'
        self.ec.run(steps, save_as=proj)
        self.ec.render(proj, 'c', self.td / 'u.png', frame_t=1.0)
        top = min(y for _, y in self.lit(self.td / 'u.png'))
        self.assertAlmostEqual((900 - top) / V.VEL_PX, 1.0, delta=0.15)

    def test_edits_are_kept_and_reset_brings_them_back(self):
        clip = self.td / 't01.mp4'
        sp.run([FF, '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=size=1920x1080:rate=24:duration=2', '-pix_fmt', 'yuv420p', clip], check=True)
        shot = V.Shot(write_spec(spec_doc(), self.td))
        sc = {'id': 't01', 'on_screen_text': 'Hello', 'vfx': [{'type': 'splash', 'at': 'well', 'up_m': 0.6, 't': 0.2},
                                                              {'type': 'flash', 't': 0.8}]}
        vd = self.td / 'vfx'; vd.mkdir()
        logs = []
        proj, comp = V.build_scene(self.ec, shot, sc, vd, clip, log=logs.append)
        names = lambda: [L['name'] for L in V.comp_of(json.loads(proj.read_text()), comp)['kind']['layers']]
        self.assertEqual(sorted(names()), ['auto_flash_1', 'auto_splash_1', 'auto_text', 't01.mp4'])
        first = json.loads((vd / 't01.auto.json').read_text())['layers']
        # someone edits in EffectCraft: recolours the splash, deletes the flash, adds a title
        self.ec.run([V.cmd('comp.open', comp=comp), V.setp('auto_splash_1', V.PS + 'particle/birthColor', [1, 0.3, 0.3, 1]),
                     V.cmd('edit.clear', layers=['auto_flash_1']), V.cmd('layer.newText', text='Mine', name='my_title', position=[960, 200])],
                    project=proj)
        sc['on_screen_text'] = 'Hello again'
        for _ in range(2):                                    # twice: the second run must not bring the flash back either
            logs.clear()
            V.build_scene(self.ec, shot, sc, vd, clip, log=logs.append)
            self.assertEqual(sorted(names()), ['auto_splash_1', 'auto_text', 'my_title', 't01.mp4'])
            self.assertTrue(any('kept as you changed them' in x and 'auto_splash_1' in x for x in logs), logs)
            self.assertTrue(any('stay out' in x and 'auto_flash_1' in x for x in logs), logs)
        doc = json.loads(proj.read_text())
        text = next(L for L in V.comp_of(doc, comp)['kind']['layers'] if L['name'] == 'auto_text')
        self.assertIn('Hello again', json.dumps(text))       # an untouched auto_ layer follows the script
        V.build_scene(self.ec, shot, sc, vd, clip, reset=['all'], log=logs.append)
        self.assertEqual(sorted(names()), ['auto_flash_1', 'auto_splash_1', 'auto_text', 'my_title', 't01.mp4'])
        self.assertEqual(json.loads((vd / 't01.auto.json').read_text())['layers']['auto_splash_1'], first['auto_splash_1'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
