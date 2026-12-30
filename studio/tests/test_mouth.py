"""tools/mouth.py (batch 74): the mouth from the voice's timing. The 20 sentences of docs/research/2026-12-29-mouth/sentences.txt were
spoken once by Kokoro (am_michael); mouth_twenty.phonemes.json is the plain list voice.py wrote, so this test needs no voice.
Godot and GNM are not needed either (gnm_lips.py there measures the same on GNM's real face).

Run: <venv python> -I tests/test_mouth.py
"""
import copy, json, sys, unittest
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import mouth as M  # noqa: E402
import rig_clips as rc  # noqa: E402
import voice  # noqa: E402

TWENTY = HERE / 'mouth_twenty.phonemes.json'


def head(names, jaw=False):
    """a made-up head: one triangle with a shape for each name; with jaw, a skinned triangle on a jaw joint as bones.py marks it"""
    doc = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name='root', children=[])], meshes=[],
               accessors=[], bufferViews=[], buffers=[dict(byteLength=0)])
    binc = bytearray()
    P = np.array([[0, 0, 0], [.01, 0, 0], [0, .01, 0]], np.float32)
    tg = [dict(POSITION=rc.add_accessor(doc, binc, P * 0 + [0, -.001 * (k + 1), 0], 'VEC3')) for k in range(len(names))]
    prim = dict(attributes=dict(POSITION=rc.add_accessor(doc, binc, P, 'VEC3')), targets=tg) if names else \
        dict(attributes=dict(POSITION=rc.add_accessor(doc, binc, P, 'VEC3')))
    doc['meshes'].append(dict(name='head', primitives=[prim], weights=[0.] * len(names), extras=dict(targetNames=names)))
    doc['nodes'].append(dict(name='head', mesh=0))
    doc['nodes'][0]['children'].append(1)
    if jaw:
        doc['nodes'].append(dict(name='jaw', translation=[0, 1.5, 0], extras=dict(face=dict(kind='jaw', open_deg=10))))
        doc['nodes'][0]['children'].append(2)
        ibm = np.linalg.inv(np.array([[1, 0, 0, 0], [0, 1, 0, 1.5], [0, 0, 1, 0], [0, 0, 0, 1.]])).T.reshape(1, 16)
        doc['skins'] = [dict(joints=[2], inverseBindMatrices=rc.add_accessor(doc, binc, ibm.astype(np.float32), 'MAT4'))]
    doc['buffers'][0]['byteLength'] = len(binc)
    return doc, binc


class Mouth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sounds = M.read(TWENTY)
        cls.T, cls.W = M.curves(cls.sounds)

    def test_the_mark(self):
        """batch 74: on 20 sentences with at least 100 m, b, p the lips are shut on 95 % of them, the jaw open on 90 % of a"""
        r = M.check(self.sounds)
        (s, n), (a, m) = r['mbp'], r['a']
        self.assertGreaterEqual(n, 100)
        self.assertGreaterEqual(s / n, .95, r)
        self.assertGreaterEqual(a / m, .90, r)

    def test_round_and_teeth(self):
        at = lambda t: self.W[np.argmin(np.abs(self.T - t))]
        g = lambda w, n: w[M.ARKIT.index(n)]
        fv = [at((s + e) / 2) for p, s, e in self.sounds if p in ('f', 'v')]
        self.assertTrue(fv and all(g(w, 'mouthRollLower') > .4 for w in fv))
        uw = [at((s + e) / 2) for p, s, e in self.sounds if p in ('u', 'w', 'o')]
        self.assertGreater(np.mean([g(w, 'mouthPucker') + g(w, 'mouthFunnel') for w in uw]), .5)

    def test_still_in_silence_and_soft_between(self):
        """between sentences (0.28 s without a sound) the mouth rests; at 60 keys a second no shape jumps by more than 0.35"""
        S = self.sounds
        gaps = [(S[i][2], S[i + 1][1]) for i in range(len(S) - 1) if S[i + 1][1] - S[i][2] > .25]
        self.assertGreaterEqual(len(gaps), 15)
        for a, b in gaps:
            mid = (self.T > a + .1) & (self.T < b - .1)
            if mid.any():
                self.assertLess(np.abs(self.W[mid]).max(), .02)
        f = ((self.T - self.T[0]) * 60) % 1
        grid = (f < 1e-3) | (f > 1 - 1e-3)
        self.assertGreater(grid.sum(), 3000)
        self.assertLess(np.abs(np.diff(self.W[grid], axis=0)).max(), .35)

    def test_no_frame_rate_skips_a_closed_lip(self):
        """every m, b, p has a key at its middle, so a film at 24 frames a second sees the lips meet"""
        for p, s, e in self.sounds:
            if p in ('m', 'b', 'p'):
                self.assertTrue(np.isclose(self.T, (s + e) / 2, atol=1e-4).any())

    def test_any_voice_that_writes_the_list(self):
        """the lips read only the plain list: Kokoro's stress and length marks fold into the sounds, spaces and commas leave
        silence; a list written by another voice with its own symbols for the same sounds gives the same mouth"""
        x = lambda p, s, e: NS(phoneme=p, start=s, end=e)
        spoken = [x('m', 0, .05), x('ˈ', .05, .1), x('æ', .1, .15), x('ː', .15, .2), x('p', .2, .25), x(' ', .25, .3), x(',', .3, .5)]
        got = voice.sounds_of(spoken, 1.0)
        self.assertEqual(got, [dict(sound='m', start=1.0, end=1.05), dict(sound='æ', start=1.05, end=1.2), dict(sound='p', start=1.2, end=1.25)])
        other = [('m', 1.0, 1.05), ('æ', 1.05, 1.2), ('p', 1.2, 1.25)]
        T1, W1 = M.curves([(d['sound'], d['start'], d['end']) for d in got])
        T2, W2 = M.curves(other)
        np.testing.assert_allclose(W1, W2)
        np.testing.assert_allclose(T1, T2)

    def test_put_on_heads(self):
        """a head with ARKit's shapes gets the mouth's shapes; one with jawOpen only, the jaw; a jaw joint turns"""
        T, W = self.T[:200], self.W[:200]
        doc, binc = head(M.ARKIT)
        drove = M.put(doc, binc, T, W)
        self.assertEqual(drove, [('head', 'shapes')])
        an = doc['animations'][-1]
        self.assertEqual(an['name'], 'lips')
        w = rc.accessor(doc, binc, an['samplers'][0]['output']).reshape(len(T), -1)
        np.testing.assert_allclose(w, W, atol=1e-6)
        doc, binc = head(['jawOpen', 'eyeBlinkLeft'])
        self.assertEqual(M.put(doc, binc, T, W), [('head', 'jawOpen')])
        w = rc.accessor(doc, binc, doc['animations'][-1]['samplers'][0]['output']).reshape(len(T), -1)
        np.testing.assert_allclose(w[:, 0], W[:, M.ARKIT.index('jawOpen')], atol=1e-6)
        self.assertEqual(np.abs(w[:, 1]).max(), 0)
        doc, binc = head([], jaw=True)
        self.assertEqual(M.put(doc, binc, T, W), [('jaw', 'jaw joint')])
        self.assertEqual(doc['animations'][-1]['channels'][0]['target']['path'], 'rotation')
        doc, binc = head(['eyeBlinkLeft'])
        self.assertEqual(M.put(doc, binc, T, W), [])
        self.assertNotIn('animations', doc)


if __name__ == '__main__':
    unittest.main()
