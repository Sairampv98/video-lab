"""tools/expressions.py (batch 76): expressions by name. The numbers in assets/faces/expressions.json were made once from GNM's
sampler (docs/research/2026-12-29-expressions); this test needs neither GNM nor Godot.

Run: <venv python> -I tests/test_expressions.py
"""
import sys, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
sys.path.insert(0, str(HERE))
import expressions as X  # noqa: E402
import rig_clips as rc  # noqa: E402
from mouth import ARKIT  # noqa: E402
from test_mouth import head  # noqa: E402


class Expressions(unittest.TestCase):
    def test_the_twenty_names(self):
        d = X.data()
        self.assertEqual(len(d['names']), 20)
        for n in d['names']:
            sets = d['expressions'][n]
            self.assertGreaterEqual(len(sets), 3, n)
            for s in sets:
                self.assertTrue(s, n)
                self.assertTrue(all(k in ARKIT and 0 < v <= 1 for k, v in s.items()), n)
        self.assertLess(X.DATA.stat().st_size, 100_000)

    def test_they_differ_as_they_should(self):
        g = lambda t, n: X.weights(t)[ARKIT.index(n)]
        self.assertGreater(g('wink left', 'eyeBlinkLeft'), g('wink left', 'eyeBlinkRight') + .3)
        self.assertGreater(g('wink_right', 'eyeBlinkRight'), g('wink_right', 'eyeBlinkLeft') + .3)
        self.assertGreater(g('happy', 'mouthSmileLeft') + g('happy', 'mouthSmileRight'), .3)
        self.assertGreater(g('surprise', 'jawOpen'), .1)
        self.assertGreater(g('pucker', 'mouthPucker'), .3)
        self.assertGreater(g('tongue out', 'tongueOut'), .05)
        self.assertFalse(any(k.startswith('eyeLook') for s in X.data()['expressions'].values() for v in s for k in v))

    def test_words_and_amounts(self):
        np.testing.assert_allclose(X.weights('surprised, 0.6'), .6 * X.weights('surprise'))
        np.testing.assert_allclose(X.weights('Surprise 0.6'), .6 * X.weights('surprise'))
        np.testing.assert_allclose(X.weights('smile'), X.weights('happy'))
        self.assertFalse(X.weights('neutral').any())
        self.assertFalse(np.allclose(X.weights('happy#1'), X.weights('happy#2')))
        for bad in ('grumpy', 'happy, 1.5', ''):
            with self.assertRaises(ValueError):
                X.weights(bad)

    def test_two_with_a_passage_between(self):
        """happy, then surprise 0.6 at 1.5 s: held, then eased over 0.3 s, never past either face"""
        T, W = X.curves(X.timeline('happy; surprised, 0.6 @1.5'), passage=.3, fps=30)
        a, b = X.weights('happy'), X.weights('surprise 0.6')
        np.testing.assert_allclose(W[T < 1.2 - 1e-6], np.tile(a, ((T < 1.2 - 1e-6).sum(), 1)))
        np.testing.assert_allclose(W[T > 1.5 + 1e-6], np.tile(b, ((T > 1.5 + 1e-6).sum(), 1)))
        mid = (T > 1.2) & (T < 1.5)
        self.assertGreater(mid.sum(), 5)
        lo, hi = np.minimum(a, b) - 1e-9, np.maximum(a, b) + 1e-9
        self.assertTrue(((W[mid] >= lo) & (W[mid] <= hi)).all())
        x = (W[mid] - a) @ (b - a) / ((b - a) @ (b - a))
        self.assertTrue((np.diff(x) > 0).all())
        self.assertLess(np.abs(np.diff(W, axis=0)).max(), .25)

    def test_put_on_a_head(self):
        T, W = X.curves(X.timeline('happy; snarl @1'))
        doc, binc = head(ARKIT)
        self.assertEqual(X.put(doc, binc, T, W), ['head'])
        an = doc['animations'][-1]
        self.assertEqual(an['name'], 'face')
        w = rc.accessor(doc, binc, an['samplers'][0]['output']).reshape(len(T), -1)
        np.testing.assert_allclose(w, W, atol=1e-6)
        doc, binc = head(['jawOpen'])
        self.assertEqual(X.put(doc, binc, T, W), [])


if __name__ == '__main__':
    unittest.main()
