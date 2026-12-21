"""Narration: word times from Kokoro's own phoneme durations, and voice lines levelled by BS.1770 loudness."""
import os, sys, unittest
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import voice as V  # noqa: E402


@dataclass
class T:                       # what kokoro-onnx reports for one phoneme
    phoneme: str
    start: float
    end: float


def timed(ph, step=0.1, pause=0.3):
    """fake phoneme times: every phoneme `step` long, a mark `pause` long"""
    out, t = [], 0.0
    for c in ph:
        d = pause if c in V.MARKS else step
        out.append(T(c, t, t + d)); t += d
    return out


class FakeTok:
    def phonemize(self, word, lang='en-us'):
        return {'750': 'sˈɛvənhˈʌndɹɪd fˈɪfti'}.get(word, word.lower())


class FakeK:
    tokenizer = FakeTok()


class Loudness(unittest.TestCase):
    def test_full_scale_sine_is_minus_3_lufs(self):
        for sr in (24000, 48000):            # BS.1770: a 997 Hz sine at 0 dBFS reads -3.01 LUFS
            t = np.arange(sr * 3) / sr
            self.assertAlmostEqual(V.lufs(np.sin(2 * np.pi * 997 * t), sr), -3.01, delta=0.1)

    def test_gate_ignores_silence(self):
        sr = 24000
        t = np.arange(sr * 2) / sr
        a = 0.1 * np.sin(2 * np.pi * 997 * t)
        self.assertAlmostEqual(V.lufs(np.concatenate([a, np.zeros(sr * 4)]), sr), V.lufs(a, sr), delta=0.5)   # only the blocks at the edge differ


class WordTimes(unittest.TestCase):
    def test_words_are_timed_on_their_sounds_not_their_commas(self):
        sp = timed('jʊɹ ɹˈaɪvəl ðˈɛɹ, maɪ kˈɪŋ.')
        w = V.words_from_phonemes(FakeK(), 'Your rival there, my king.', sp, 1.0)
        self.assertEqual([x['w'] for x in w], ['Your', 'rival', 'there,', 'my', 'king.'])
        there, my = w[2], w[3]
        self.assertAlmostEqual(there['end'] - there['start'], 0.4, places=3)     # ð ˈ ɛ ɹ: 4 phonemes, the comma left out
        self.assertGreater(my['start'] - there['end'], 0.3)                      # the comma's pause is between words
        self.assertTrue(all(b['start'] >= a['end'] for a, b in zip(w, w[1:])))

    def test_a_number_spans_its_phoneme_words(self):
        sp = timed('ɚɹˈaʊnd sˈɛvənhˈʌndɹɪd fˈɪfti ɪt.')
        w = V.words_from_phonemes(FakeK(), 'Around 750 it.', sp, 0.0)
        self.assertEqual(len(w), 3)
        self.assertGreater(w[1]['end'] - w[1]['start'], 1.5)            # "seven hundred fifty", not squeezed into one word

    def test_counts_that_disagree_still_give_every_word_a_time_in_order(self):
        sp = timed('a b c d e f')
        w = V.words_from_phonemes(FakeK(), 'one two three', sp, 0.0)       # fake phonemes do not match the words
        self.assertEqual(len(w), 3)
        self.assertTrue(all(x['end'] > x['start'] for x in w))
        self.assertTrue(all(b['start'] >= a['end'] for a, b in zip(w, w[1:])))


MODEL = Path(os.environ.get('KOKORO_DIR') or V.MODELS or '') / 'kokoro-v1.0.onnx'


@unittest.skipUnless(MODEL.exists(), 'Kokoro model not set up (KOKORO_DIR in studio.env)')
class RealVoice(unittest.TestCase):
    def test_model_word_times_and_same_audio(self):
        k = V.load_kokoro()
        self.assertTrue(k.has_timings)
        a, tm = V.speak(k, 'Your rival lives down there, my king.', 'af_heart', 1.0)
        words = tm[0]['words']
        self.assertEqual(len(words), 7)
        lens = [w['end'] - w['start'] for w in words]
        self.assertTrue(all(0.05 < x < 1.0 for x in lens), lens)        # no word squeezed to nothing or stretched
        self.assertLess(words[-1]['end'], tm[0]['end'] + 1e-3)
        from kokoro_onnx import Kokoro
        plain = Kokoro(str(MODEL), str(MODEL.parent / 'voices-v1.0.bin'))
        b, _ = plain.create('Your rival lives down there, my king.', voice='af_heart', speed=1.0, lang='en-us')
        a2, _, _ = k.create_timed('Your rival lives down there, my king.', 'af_heart', 1.0, 'en-us',
                                  sentence_pause=0.0, clause_pause=0.0)
        self.assertEqual(len(a2), len(b))
        self.assertLess(float(np.abs(a2 - b).max()), 1e-6)               # the extra output leaves the sound alone

    def test_lines_are_levelled_to_the_same_loudness(self):
        k = V.load_kokoro()
        a, tm = V.speak_lines(k, [{'who': 'A', 'text': 'Your rival lives down there.', 'voice': 'af_nicole'},
                                  {'who': 'B', 'text': 'Then I will fight him!', 'voice': 'am_onyx'}], 'am_michael', 1.0)
        s1 = tm[0]; s2 = tm[1]
        l1 = V.lufs(a[int(s1['start'] * V.SR):int(s1['end'] * V.SR)])
        l2 = V.lufs(a[int(s2['start'] * V.SR):int(s2['end'] * V.SR)])
        self.assertLess(abs(l1 - l2), 1.0)


if __name__ == '__main__':
    unittest.main()
