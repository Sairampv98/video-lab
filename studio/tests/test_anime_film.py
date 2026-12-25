"""Cloud batch 24: the 10 s anime test film (samples/anime, docs/ANIME_FROM_CODE.md A10).

- The video script passes `script3d.py check` and asks for the anime pieces: characters on twos, a neon sign, rain that stops.
- The rain stops in the sound too: in the score, the rain's hiss (sound above 4 kHz) is far quieter while the rain hangs than
  before it.

Run: <venv python> -m unittest tests.test_anime_film
"""
import json, subprocess as sp, sys, tempfile, unittest, wave
from pathlib import Path
import numpy as np

STUDIO = Path(__file__).resolve().parent.parent
SAMPLE = STUDIO / 'samples' / 'anime'


class TheScript(unittest.TestCase):
    def test_it_checks_and_asks_for_the_anime_pieces(self):
        with tempfile.TemporaryDirectory() as t:
            r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'script3d.py'), 'check', str(SAMPLE / 'rain_stops.json'),
                        '--out', t], capture_output=True, text=True, cwd=STUDIO, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
        d = json.loads((SAMPLE / 'rain_stops.json').read_text(encoding='utf-8'))
        self.assertTrue(d['on_twos'])
        self.assertTrue(d['environments'][0]['signs'])
        fz = d['scenes'][0]['rain']['freeze']
        self.assertLess(fz['at_s'], fz['thaw_s'])
        self.assertGreater(d['scenes'][0]['hold_s'], 0)


class TheScore(unittest.TestCase):
    def test_the_rain_falls_silent_while_it_hangs(self):
        score = json.loads((SAMPLE / 'rain_stops.synth.json').read_text(encoding='utf-8'))
        fz = json.loads((SAMPLE / 'rain_stops.json').read_text(encoding='utf-8'))['scenes'][0]['rain']['freeze']
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / 's.wav'
            sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'synth.py'), str(SAMPLE / 'rain_stops.synth.json'), '--out', str(out)],
                   check=True, capture_output=True, cwd=STUDIO, timeout=120)
            with wave.open(str(out)) as w:
                rate = w.getframerate()
                x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).mean(1) / 32768
        self.assertAlmostEqual(len(x) / rate, score['length_s'], places=1)

        def hiss(t0, t1):                                    # loudness of the part above 4 kHz between t0 and t1 seconds
            seg = x[int(t0 * rate):int(t1 * rate)]
            f = np.fft.rfft(seg * np.hanning(len(seg)))
            return float(np.sqrt((np.abs(f[np.fft.rfftfreq(len(seg), 1 / rate) > 4000]) ** 2).mean()))
        falling = hiss(0.5, fz['at_s'] - 0.5)
        hanging = hiss(fz['at_s'] + 1.5, fz['thaw_s'] - 0.5)
        again = hiss(fz['thaw_s'] + 0.3, score['length_s'] - 0.3)
        self.assertLess(hanging, falling / 4)
        self.assertGreater(again, falling / 2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
