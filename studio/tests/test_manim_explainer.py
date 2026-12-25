"""Cloud batch 33: one explainer scene with Manim CE on the CPU (samples/m06_binary_search, METHODS.md M06).

- The scene's steps are binary search's own: for 21 in the sample array the looks are (low, mid, high) = (0, 7, 14), (0, 3, 6),
  (4, 5, 6), (4, 4, 4); for 22, which isn't there, the same four looks, and then low passes high.
- Rendered small from other params (a short array, 4 s), the clip is as long as asked and as big as asked.
- tools/plan_timeline.py and tools/join.py join it to another clip with a fade: one picture as long as both less the fade.
- METHODS.md says when to use it and what a second costs.

Needs MANIM_PY (studio.env); about 15 s.
Run: <venv python> -m unittest tests.test_manim_explainer
"""
import json, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P  # noqa: E402

SCENE = STUDIO / 'samples' / 'm06_binary_search' / 'scene.py'


def manim_py():
    try:
        p = P('MANIM_PY')
    except SystemExit:
        return None
    return p if p and Path(p).exists() else None


def probe(f):
    r = sp.run([P('FFPROBE', 'ffprobe'), '-v', 'error', '-show_entries', 'format=duration:stream=width,height', '-of', 'json', str(f)],
               capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    return float(d['format']['duration']), d['streams'][0]['width'], d['streams'][0]['height']


@unittest.skipUnless(manim_py(), 'Manim is not set up (MANIM_PY in studio.env)')
class Explainer(unittest.TestCase):
    def test_the_steps(self):
        code = (f'import importlib.util as u, json; s = u.spec_from_file_location("scene", r"{SCENE}"); m = u.module_from_spec(s); '
                f's.loader.exec_module(m); a = m.P["array"]; print("STEPS", json.dumps([m.steps(a, 21), m.steps(a, 22)]))')
        r = sp.run([manim_py(), '-c', code], capture_output=True, text=True, timeout=120, cwd=SCENE.parent)
        line = next((x for x in r.stdout.splitlines() if x.startswith('STEPS ')), None)
        self.assertIsNotNone(line, r.stdout[-500:] + r.stderr[-800:])
        found, missing = json.loads(line[6:])
        self.assertEqual(found, [[0, 7, 14], [0, 3, 6], [4, 5, 6], [4, 4, 4]])
        self.assertEqual(missing, [[0, 7, 14], [0, 3, 6], [4, 5, 6], [4, 4, 4]])     # then low passes high

    def test_rendered_and_joined(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / 'params.json').write_text(json.dumps({'array': [2, 5, 9, 14, 20, 27, 31], 'target': 27, 'length_s': 4.0}))
            r = sp.run([manim_py(), '-m', 'manim', 'render', '-r', '480,270', '--fps', '24', '--media_dir', str(t / 'm'), str(SCENE),
                        'BinarySearch'], capture_output=True, text=True, timeout=600, cwd=SCENE.parent,
                       env={**__import__('os').environ, 'PARAMS': str(t / 'params.json')})
            clip = next(iter((t / 'm').rglob('BinarySearch.mp4')), None)
            self.assertIsNotNone(clip, r.stdout[-800:] + r.stderr[-800:])
            dur, w, h = probe(clip)
            self.assertAlmostEqual(dur, 4.0, delta=0.15)
            self.assertEqual((w, h), (480, 270))
            other = t / 'other.mp4'
            sp.run([P('FFMPEG', 'ffmpeg'), '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=size=480x270:rate=24:duration=3', '-pix_fmt', 'yuv420p',
                    str(other)], check=True)
            (t / 'scenes.json').write_text(json.dumps({'format': 'scenes.v1', 'episode': 't', 'fps': 24, 'scenes': [
                {'id': 's01', 'duration_s': 3.9, 'transition': {'type': 'fade', 'length_s': 0.5}},
                {'id': 's02', 'duration_s': 2.5, 'transition': {'type': 'fade', 'length_s': 0.5}}]}))
            (t / 'clips.json').write_text(json.dumps({'s01': {'path': str(clip), 'in_s': 0, 'dur_s': 3.9, 'media_dur_s': dur},
                                                      's02': {'path': str(other), 'in_s': 0, 'dur_s': 2.5, 'media_dur_s': 3.0}}))
            py = sys.executable
            sp.run([py, '-I', str(STUDIO / 'tools' / 'plan_timeline.py'), str(t / 'scenes.json'), '--clips', str(t / 'clips.json'),
                    '--out', str(t / 'timeline.json')], check=True, capture_output=True)
            r = sp.run([py, '-I', str(STUDIO / 'tools' / 'join.py'), str(t / 'timeline.json'), '--out', str(t / 'joined.mkv'),
                        '--size', '480x270', '--workdir', str(t / 'jw')], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout[-600:] + r.stderr[-600:])
            dur2, w2, _ = probe(t / 'joined.mkv')
            self.assertAlmostEqual(dur2, 6.4, delta=0.1)
            self.assertEqual(w2, 480)

    def test_the_method_is_written(self):
        m = (STUDIO / 'METHODS.md').read_text(encoding='utf-8')
        self.assertIn('samples/m06_binary_search/scene.py', m)
        self.assertIn('Use it when', m)
        self.assertIn('for each second of', m)


if __name__ == '__main__':
    unittest.main(verbosity=2)
