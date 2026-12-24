"""tools/film.py: the checks of a film made from code (step 8b), on made-up probes, a made-up Godot shot with a rigged person,
pictures, and a page in the browser."""
import json
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
sys.path.insert(0, str(HERE))
import film as FM                 # noqa: E402
import rig_clips as RC            # noqa: E402
import test_retarget_clips as RT  # noqa: E402

FPS = 24


def probes(points, still=(), loop=False):
    return {'fps': FPS, 'loop': loop, 'probes': {'p': {'points': np.asarray(points, float), 'still': list(still)}}}


class Motion(unittest.TestCase):
    def test_an_even_ease_has_no_jump_and_a_sudden_stop_has_one(self):
        t = np.arange(48) / FPS
        ease = np.stack([3 * (t / 2) ** 2 - 2 * (t / 2) ** 3, 0 * t], 1) * 4          # smooth in and out over 2 s
        got, _ = FM.motion(probes(ease))
        self.assertEqual(got['p']['jumps'], [])
        stop = np.stack([np.minimum(t, 1.0) * 2.0, 0 * t], 1)                         # 2 m/s, then still at 1 s
        got, _ = FM.motion(probes(stop))
        self.assertEqual([j[0] for j in got['p']['jumps']], [1.0], got)

    def test_a_point_that_should_stand_and_moves_is_a_slide(self):
        t = np.arange(48) / FPS
        walk = np.stack([np.where(t < 1, t, 1.0 + 0.05 * (t - 1)), 0 * t], 1)        # creeps 5 cm a second after 1 s
        got, _ = FM.motion(probes(walk, still=[[1.0, 2.0]]), size=2.0)
        self.assertEqual(len(got['p']['slides']), 1)
        self.assertAlmostEqual(got['p']['slides'][0][2], 0.05 * 23 / 24, delta=0.003)
        flat = np.stack([np.minimum(t, 1.0), 0 * t], 1)
        self.assertEqual(FM.motion(probes(flat, still=[[1.0, 2.0]]), size=2.0)[0]['p']['slides'], [])

    def test_the_seam_of_a_loop(self):
        a = np.arange(48) / 48 * 2 * np.pi
        circle = np.stack([np.cos(a), np.sin(a)], 1)
        self.assertFalse(FM.motion(probes(circle, loop=True))[0]['p']['seam']['bad'])
        cut = circle[:40]                                                             # stops short of where it began
        self.assertTrue(FM.motion(probes(cut, loop=True))[0]['p']['seam']['bad'])


class Pictures(unittest.TestCase):
    def test_same_and_changed(self):
        with tempfile.TemporaryDirectory() as t:
            a, b, c = (Path(t) / f'{k}.png' for k in 'abc')
            im = Image.new('RGB', (40, 30), (90, 120, 30))
            im.save(a); im.save(b)
            im.putpixel((5, 5), (200, 0, 0)); im.save(c)
            self.assertEqual(FM.same_verdict(a, b)['same'], True)
            v = FM.same_verdict(a, c)
            self.assertFalse(v['same']); self.assertAlmostEqual(v['changed'], 1 / 1200, places=6); self.assertEqual(v['most'], 120)
            sheet, facts = FM.side(a, c, [0.0], width=40)
            self.assertEqual(sheet.size[0], 2 * 40 + 6); self.assertAlmostEqual(facts[0]['changed'], 1 / 1200, places=4)


class GodotShot(unittest.TestCase):
    """a rigged person in a Godot shot: moved by its node while it plays a clip"""

    @classmethod
    def setUpClass(cls):
        cls.keep = tempfile.TemporaryDirectory(); cls.tmp = Path(cls.keep.name)
        (cls.tmp / 'shots').mkdir(); (cls.tmp / 'assets').mkdir()
        RT.person_glb(cls.tmp / 'plain.glb')
        r = sp.run([sys.executable, '-I', str(Path(FM.__file__).with_name('rig_clips.py')), str(cls.tmp / 'plain.glb'), '--out', str(cls.tmp / 'assets' / 'sam.glb')],
                   capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        d, _ = RC.read_glb(cls.tmp / 'assets' / 'sam.glb')
        cls.speeds = d['extras']['clips']['walk_speeds_mps']

    @classmethod
    def tearDownClass(cls):
        cls.keep.cleanup()

    def shot(self, clip, speed, seconds=3.0):
        n = int(seconds * FPS)
        x = np.arange(n) / FPS * speed
        d = {'id': 's', 'fps': FPS, 'frames': n, 'duration': seconds, 'camera': {'pos': [0, 1.5, 6]},
             'nodes': [{'name': 'sam', 'parent': None, 'pos': [0, 0, 0], 'quat': [0, 0, 0, 1], 'scale': [1, 1, 1],
                        'model': {'glb': 'assets/sam.glb'}, 'clips': {clip: clip}, 'loop_clips': [clip]}],
             'tracks': [{'node': 'sam', 'type': 'position_3d', 'values': [[float(v), 0.0, 0.0] for v in x]}],
             'clip_tracks': [{'node': 'sam', 'keys': [[0.0, clip]]}]}
        p = self.tmp / 'shots' / f'{clip}_{speed}.godot.json'
        p.write_text(json.dumps(d))
        return p

    def test_feet_slide_when_it_moves_standing_and_hold_when_it_walks_at_its_pace(self):
        name, v = min(self.speeds.items(), key=lambda kv: abs(kv[1] - 1.2))
        clip = {'walk_slow': 'walk_slow', 'walk': 'walk', 'walk_fast': 'walk_fast'}.get(name, name)
        good = FM.feet(self.shot(clip, v))
        self.assertTrue(good['sam'], 'it has feet')
        worst = max((s[3] for f in good['sam'].values() for s in f), default=0.0)
        self.assertLess(worst, 10.0, f'walking at the clip\'s own pace the feet hold: {good}')
        bad = FM.feet(self.shot('idle', v))
        self.assertTrue(all(len(f) >= 1 for f in bad['sam'].values()), f'standing still while the node moves, both feet slide: {bad}')
        self.assertGreater(max(s[3] for f in bad['sam'].values() for s in f), 50.0)
        fast = FM.feet(self.shot(clip, 2.5 * v))
        self.assertGreater(max((s[3] for f in fast['sam'].values() for s in f), default=0.0), worst + 5.0, 'faster than its walk: they slide')

    def test_a_shot_gives_probes_with_standing_parts(self):
        name, v = next(iter(self.speeds.items()))
        d = FM.read_probes(self.shot('idle', 0.3))
        self.assertIn('sam', d['probes'])
        self.assertTrue(d['probes']['sam']['still'], 'an idle clip is a standing part')
        got, _ = FM.motion(d)
        self.assertTrue(got['sam']['slides'], 'moving 0.3 m/s while it stands is a slide')


@unittest.skipUnless(shutil.which('node'), 'no node')
class Page(unittest.TestCase):
    """capture.mjs --same and --probes on a page that keeps the rule, and one that does not"""

    PAGE = """<!doctype html><html><body style="margin:0;background:#123"><canvas id=c width=160 height=90></canvas><script>
    const c = document.getElementById('c'), g = c.getContext('2d'); let drift = 0;
    const where = (t) => [20 + 40 * t, 45];
    window.studio = { duration: 2, fps: 24, canvas: c,
      seek(t) { if (location.search.includes('bad')) drift += 1; const [x, y] = where(t);
        g.fillStyle = '#123'; g.fillRect(0, 0, 160, 90); g.fillStyle = '#fc3'; g.fillRect(x + (drift % 7), y, 10, 10); },
      probes(t) { return { dot: where(t) }; }, still: { dot: [[0.5, 1.0]] } };
    window.studioReady = Promise.resolve(true);
    </script></body></html>"""

    def run_capture(self, *args):
        studio = Path(FM.__file__).resolve().parent.parent
        return sp.run(['node', str(studio / 'tools' / 'capture.mjs'), *args], capture_output=True, text=True, cwd=studio, timeout=180)

    def test_same_time_twice_and_probes(self):
        studio = Path(FM.__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory(dir=studio) as t:
            page = Path(t) / 'p.html'; page.write_text(self.PAGE)
            r = self.run_capture('--page', str(page), '--res', '160x90', '--same', f'1.5:{Path(t, "ok").as_posix()}', '--probes', str(Path(t) / 'probes.json'), '--to', '24')
            if 'page not ready' in r.stdout or r.returncode not in (0,):
                self.skipTest(f'no browser here: {r.stdout[-400:]} {r.stderr[-400:]}')
            self.assertTrue(FM.same_verdict(Path(t) / 'ok' / 'seek.png', Path(t) / 'ok' / 'play.png')['same'])
            d = FM.read_probes(Path(t) / 'probes.json')
            self.assertEqual(len(d['probes']['dot']['points']), 24)
            got, _ = FM.motion(d)
            self.assertTrue(got['dot']['slides'], 'it moves while the page says it stands')
            r = self.run_capture('--page', str(page), '--res', '160x90', '--query', 'bad=1', '--same', f'1.5:{Path(t, "bad").as_posix()}', '--to', '1')
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertFalse(FM.same_verdict(Path(t) / 'bad' / 'seek.png', Path(t) / 'bad' / 'play.png')['same'],
                             'a page that keeps state between seeks draws another picture when it is played to the time')


if __name__ == '__main__':
    unittest.main()
