"""SoundCraft in the review desk (decision 16): a sound's copy opens as a SoundCraft session, and a saved session is
bounced back to the copy the mix plays. Runs the real soundcraft-cli where SOUNDCRAFT_CLI is set, else checks only the
paths. TextureCraft is in tests/test_materials.py.

Run: <venv python> -m unittest tests.test_crafts
"""
import math, struct, sys, tempfile, unittest, wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import review_desk as D  # noqa: E402


def tone(path, seconds=1.0, rate=48000):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(b''.join(struct.pack('<h', int(8000 * math.sin(2 * math.pi * 440 * i / rate)))
                               for i in range(int(seconds * rate))))


class SoundCraft(unittest.TestCase):
    def test_session_path(self):
        mine = Path('/p/sound_edits/voice_s01.wav')
        self.assertEqual(D.soundcraft_session(mine).as_posix(), '/p/sound_edits/soundcraft/voice_s01/voice_s01.scraft')

    def test_make_and_bounce(self):
        if not D.soundcraft_cli():
            self.skipTest('soundcraft-cli is not set up (SOUNDCRAFT_CLI in studio.env)')
        with tempfile.TemporaryDirectory() as d:
            src, mine = Path(d) / 's01.wav', Path(d) / 'sound_edits' / 'voice_s01.wav'
            tone(src)
            session = D.soundcraft_session(mine)
            ok, msg = D.soundcraft_make(session, src, log=lambda *_: None)
            self.assertTrue(ok, msg)
            self.assertTrue((session.parent / 'Audio Files').is_dir())
            mine.parent.mkdir(parents=True, exist_ok=True)
            ok, msg = D.soundcraft_bounce(session, mine, log=lambda *_: None)
            self.assertTrue(ok, msg)
            with wave.open(str(mine)) as w:
                self.assertAlmostEqual(w.getnframes() / w.getframerate(), 1.0, places=2)
            self.assertEqual(list(mine.parent.glob('*.bounce.wav')), [])


if __name__ == '__main__':
    unittest.main()
