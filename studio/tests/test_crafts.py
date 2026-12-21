"""SoundCraft and TextureCraft in the review desk (decision 16): a sound's copy opens as a SoundCraft session and a
saved session is bounced back to the copy the mix plays; a model's textured pieces open in TextureCraft and the painted
colours come back on the same UVs. Runs the real CLIs where SOUNDCRAFT_CLI and TEXTURECRAFT_CLI are set, else checks
only the paths and the parts that need no CLI.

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


class TextureCraft(unittest.TestCase):
    """tools/texture_paint.py: the model's textured pieces go to TextureCraft starting from their picture texture, and
    the painted base colours come back onto the same UVs"""

    def model(self, d):
        sys.path.insert(0, str(HERE))
        from test_layers import skinned_glb, clothed, textured
        skinned_glb(d / 'plain.glb', [('body', *clothed())])
        textured(d / 'model.glb', d / 'plain.glb')
        return d / 'model.glb'

    def test_paint_input_keeps_the_textured_pieces(self):
        import texture_paint as TP
        from rig_clips import read_glb
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            pngs = TP.paint_input(self.model(d), d / 'in.glb', d / 'img')
            self.assertEqual(sorted(pngs), ['body'])
            self.assertTrue(pngs['body'].read_bytes().startswith(b'\x89PNG'))
            with self.assertRaises(SystemExit):              # vertex colours only: nothing to paint
                TP.paint_input(d / 'plain.glb', d / 'in2.glb', d / 'img2')

    def test_round_trip(self):
        import texture_paint as TP
        from rig_clips import read_glb
        if not TP.cli():
            self.skipTest('texturecraft-cli is not set up (TEXTURECRAFT_CLI in studio.env)')
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            model = self.model(d)
            rep = TP.make_project(model, d / 'paint' / 'm.tcraft')
            self.assertEqual(rep['pieces'], ['body'])
            got = TP.export(d / 'paint' / 'm.tcraft', d / 'paint' / 'textures')
            self.assertEqual(sorted(got), ['body'])
            self.assertEqual(TP.apply(model, d / 'paint' / 'textures'), ['body'])
            doc, _ = read_glb(model)
            self.assertEqual(doc['images'][-1].get('name'), 'body_painted')
