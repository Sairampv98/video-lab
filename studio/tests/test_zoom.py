"""Zoom through scales (step 8c): tools/zoom.py checks and renders a spec, tools/zoom/zoom.gd draws it with a scale bar that is
always right and with no gap between two levels."""
import json
import math
import re
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools')); sys.path.insert(0, str(HERE))
import zoom as Z                 # noqa: E402
from test_tinynedo import godot  # noqa: E402

LEVELS = [{'kind': 'forest', 'width_m': 200}, {'kind': 'leaf', 'width_m': 0.08}, {'kind': 'cells', 'width_m': 4e-4},
          {'kind': 'molecules', 'width_m': 2e-8}, {'kind': 'atom', 'width_m': 5e-10}]


def sweep():
    return [400 * (5e-10 / 400) ** (k / 400) for k in range(401)]


class TheSpec(unittest.TestCase):
    def test_mistakes_are_named(self):
        e = Z.problems({'format': 'zoom.v1', 'levels': [{'kind': 'tree', 'width_m': 1}, {'kind': 'leaf', 'width_m': 2}], 'keys': [[0, 1]]})
        self.assertTrue(any('kind' in x for x in e) and any('smaller' in x for x in e) and any('keys' in x for x in e), e)
        self.assertEqual(Z.problems({'format': 'zoom.v1', 'levels': LEVELS, 'keys': [[0, 400], [10, 5e-10]]}), [])

    def test_the_width_moves_in_log_space(self):
        ks = [[0, 100], [10, 1]]
        self.assertAlmostEqual(Z.width_at(ks, 5), 10.0, places=9)          # half way in time is half way in log space
        self.assertEqual(Z.width_at(ks, -1), 100); self.assertEqual(Z.width_at(ks, 11), 1)

    def test_the_bar_is_one_two_or_five_of_a_unit_and_at_most_a_fifth_of_the_view(self):
        self.assertEqual(Z.nice_bar(400), (50.0, '50 m'))
        self.assertEqual(Z.nice_bar(5e-10)[1], '100 pm')
        self.assertEqual(Z.nice_bar(2e-6)[1], '200 nm')
        for w in sweep():
            m, words = Z.nice_bar(w)
            self.assertLessEqual(m, w / 5 * 1.0001)
            self.assertGreater(m, w / 5 / 2.5 * 0.999, w)                  # never less than 40% of a fifth
            n, unit = words.split()
            self.assertIn(float(n), (1, 2, 5, 10, 20, 50, 100, 200, 500), words)
            scale = dict((u, f) for f, u in Z.UNITS)[unit]
            self.assertAlmostEqual(float(n) * scale, m, delta=m * 1e-6)


GD = '''extends SceneTree
func _initialize() -> void:
	var Zs = load("res://zoom.gd")
	var ws := [200.0, 0.08, 0.0004, 2e-8, 5e-10]
	var ks := [[0.0, 100.0], [10.0, 1.0]]
	var out := {"w5": Zs.width_at(ks, 5.0), "bars": [], "gaps": [], "alpha": [Zs.floor_alpha(1.0, 30.0), Zs.floor_alpha(1.0, 1.5), Zs.floor_alpha(1.0, 6.0)]}
	for k in 401:
		var w := 400.0 * pow(5e-10 / 400.0, k / 400.0)
		out["bars"].append(Zs.nice_bar(w))
		var full := false
		for i in ws.size():
			if Zs.shown(ws, i, w) and (ws[i] >= w * 0.999 or i == 0): full = true    # the outermost floor is 6 of its widths
		if not full: out["gaps"].append(w)
	var z: Node3D = Zs.new()
	var rng := RandomNumberGenerator.new()
	out["built"] = {}
	for kind in ["forest", "leaf", "cells", "molecules", "atom", "drop", "water"]:
		var n: Node3D = z._level({"kind": kind, "width_m": 1.0, "colour": "#4f8a32"}, rng)
		out["built"][kind] = n.get_child_count()
		n.free()
	z.free()
	print("ZOOM ", JSON.stringify(out)); quit()
'''


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class InGodot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        shutil.copy(STUDIO / 'tools' / 'zoom' / 'zoom.gd', cls.tmp)
        (cls.tmp / 'go.gd').write_text(GD, encoding='utf-8')
        (cls.tmp / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n', encoding='utf-8')
        r = sp.run([str(godot()), '--headless', '--path', str(cls.tmp), '--script', 'res://go.gd'], capture_output=True, timeout=180)
        cls.log = (r.stdout + r.stderr).decode('utf-8', 'replace')
        m = re.search(r'^ZOOM (\{.*\})', cls.log, re.M)
        cls.got = json.loads(m[1]) if m else None

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        self.assertNotIn('SCRIPT ERROR', self.log, self.log[-1500:])
        self.assertIsNotNone(self.got, self.log[-2000:])

    def test_godot_works_out_the_same_width_and_bar_as_python(self):
        self.assertAlmostEqual(self.got['w5'], 10.0, places=6)
        for w, (m, words) in zip(sweep(), self.got['bars']):
            pm, pwords = Z.nice_bar(w)
            self.assertAlmostEqual(m, pm, delta=pm * 1e-6); self.assertEqual(words, pwords)

    def test_some_level_always_fills_the_view(self):
        self.assertEqual(self.got['gaps'], [], 'between two levels the picture would be empty')

    def test_every_kind_builds_something(self):
        self.assertEqual(sorted(self.got['built']), sorted(Z.KINDS))
        self.assertTrue(all(v > 0 for v in self.got['built'].values()), self.got['built'])

    def test_a_floor_fades_in_only_as_it_comes_to_fill_the_view(self):
        far, near, between = self.got['alpha']
        self.assertEqual(far, 0.0); self.assertEqual(near, 1.0); self.assertTrue(0 < between < 1)


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class TheBarInThePicture(unittest.TestCase):
    def test_the_bar_drawn_is_as_long_as_its_words_say(self):
        import numpy as np
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            spec = {'format': 'zoom.v1', 'id': 'bar', 'fps': 24, 'fov': 50, 'levels': LEVELS[2:], 'keys': [[0, 3e-4], [1, 3e-4]]}
            (t / 'spec.json').write_text(json.dumps(spec), encoding='utf-8')
            try:
                Z.render(t / 'spec.json', t / 'out', '320x180', 0, 2, keep_frames=True)
            except SystemExit as e:
                if re.search(r'no GPU device|Unable to create|no display|Can.t open display', str(e), re.I):
                    self.skipTest('no GPU or no window here')
                raise
            frames = sorted((t / 'out' / 'frames').glob('frame*.png'))
            self.assertEqual(len(frames), 3, 'the warm-up frame is dropped')
            a = np.asarray(Image.open(frames[-1]).convert('RGB')).astype(int)
        white = max((a[y, 160:].min(axis=1) > 235).sum() for y in range(120, 180))     # the bar: the widest white row low on the right
        m, words = Z.nice_bar(3e-4)
        self.assertEqual(words, '50 µm')
        self.assertAlmostEqual(white, m / 3e-4 * 320, delta=2.5)


if __name__ == '__main__':
    unittest.main()
