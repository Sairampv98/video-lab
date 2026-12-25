"""Cloud batch 19: a small synth (tools/synth.py): a score and its sound effects made in code, no samples, no model.

- The same score makes the same WAV, byte for byte (seeded); another seed makes another file.
- A bell placed on a named event starts within 10 ms of the event's time.
- Notes: A4 is 440 Hz and C4 261.6 Hz; a piano A4 has its strongest pitch at 440 Hz.
- The sample score (samples/synth/rain_and_bells.synth.json) renders through the command line at 48 kHz stereo, peaked at -1 dBFS.

Run: <venv python> -m unittest tests.test_synth
"""
import json, subprocess as sp, sys, tempfile, unittest, wave
from pathlib import Path

import numpy as np

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import synth as SY  # noqa: E402

SAMPLE = STUDIO / 'samples' / 'synth' / 'rain_and_bells.synth.json'


class Synth(unittest.TestCase):
    def test_same_score_same_bytes(self):
        score = json.loads(SAMPLE.read_text(encoding='utf-8'))
        ev = {'drop_freezes': 7.25}
        with tempfile.TemporaryDirectory() as t:
            a, b, c = (Path(t) / f'{k}.wav' for k in 'abc')
            SY.write_wav(a, SY.render(score, ev)); SY.write_wav(b, SY.render(score, ev))
            SY.write_wav(c, SY.render(dict(score, seed=4), ev))
            self.assertEqual(a.read_bytes(), b.read_bytes())
            self.assertNotEqual(a.read_bytes(), c.read_bytes())

    def test_a_bell_lands_on_its_event(self):
        for at in (1.37, 2.501):
            score = {'format': 'synth_score.v1', 'length_s': 4, 'foley': [{'kind': 'bell', 'at': 'touch', 'note': 'G5'}]}
            x = SY.render(score, {'touch': at})[:, 0]
            onset = int(np.argmax(np.abs(x) > 0.1 * np.abs(x).max())) / SY.RATE
            self.assertLess(abs(onset - at), 0.010, f'bell at {onset:.4f} s, event at {at} s')

    def test_pitches(self):
        self.assertAlmostEqual(SY.hz('A4'), 440.0)
        self.assertAlmostEqual(SY.hz('C4'), 261.626, places=2)
        x = SY.piano(440.0, 1.0, 1.0, np.random.default_rng(0))[: SY.RATE]
        f = np.fft.rfftfreq(len(x), 1 / SY.RATE)[np.argmax(np.abs(np.fft.rfft(x)))]
        self.assertLess(abs(f - 440.0), 3.0)
        with self.assertRaises(ValueError):
            SY.hz('H2')

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as t:
            ev = Path(t) / 'events.json'
            ev.write_text(json.dumps([{'name': 'drop_freezes', 't': 7.25}]), encoding='utf-8')
            out = Path(t) / 'music.wav'
            r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'synth.py'), str(SAMPLE), '--out', str(out), '--events', str(ev)],
                       capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            with wave.open(str(out)) as w:
                self.assertEqual((w.getframerate(), w.getnchannels()), (48000, 2))
                self.assertAlmostEqual(w.getnframes() / 48000, 16.0, places=2)
                pcm = np.frombuffer(w.readframes(w.getnframes()), '<i2')
            self.assertAlmostEqual(20 * np.log10(np.abs(pcm).max() / 32767), -1.0, delta=0.1)
            r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'synth.py'), str(SAMPLE), '--out', str(out)], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("no event 'drop_freezes'", r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
