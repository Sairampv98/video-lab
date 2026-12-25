"""sfx_cuts, mix, captions, deliver (EDL), image_source and grade: short checks that need no big file."""
import json, subprocess as sp, sys, tempfile, unittest, wave
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / 'tools'))
import synth_clips as synth, plan_timeline as PT, sfx_cuts as S, captions as C, deliver as D, image_source as IS, grade as G, transitions as T   # noqa: E402


def timeline(types, **kw):
    doc = synth.scenes_doc(types, dur=3.0, length=0.6)
    for s in doc['scenes']:
        s.update(kw)
    return PT.plan(doc, fps=30), doc


class Sfx(unittest.TestCase):
    def test_events_follow_the_transition_type(self):
        tl, _ = timeline(['cut', 'whip', 'flash', 'fade', 'glitch'])
        kinds = [(e['why'].split()[0], e['kind']) for e in S.auto_events(tl)]
        self.assertNotIn('cut', [k for k, _ in kinds]); self.assertNotIn('fade', [k for k, _ in kinds])
        self.assertIn(('whip', 'whoosh'), kinds); self.assertIn(('flash', 'riser'), kinds); self.assertIn(('flash', 'boom'), kinds); self.assertIn(('glitch', 'impact'), kinds)

    def test_stems_are_48k_and_on_the_cut(self):
        tl, _ = timeline(['whip', 'flash'])
        ev = S.auto_events(tl)
        stems, placed = S.render(tl, ev)
        with tempfile.TemporaryDirectory() as d:
            S.write_wav(Path(d) / 'a.wav', stems['whoosh'])
            with wave.open(str(Path(d) / 'a.wav')) as w:
                self.assertEqual((w.getframerate(), w.getnchannels()), (48000, 2))
                self.assertAlmostEqual(w.getnframes() / 48000, tl['total_s'] + 2.5, places=2)
        whoosh = stems['whoosh']
        mid = (tl['boundaries'][0]['win_start_f'] + tl['boundaries'][0]['win_end_f']) / 2 / 30
        a, b = int((mid - 0.2) * 48000), int((mid + 0.2) * 48000)
        self.assertGreater(float(np.abs(whoosh[a:b]).max()), 0.05)             # sound at the blend
        self.assertLess(float(np.abs(whoosh[: int(0.5 * 48000)]).max()), 1e-6)   # silence at the start
        self.assertLessEqual(max(float(np.abs(s).max()) for s in stems.values()), 0.5)   # peaks stay under -6 dBFS

    def test_sfx_none_and_list(self):
        tl, _ = timeline(['whip', 'whip'], sfx_on_cut='none')
        self.assertEqual(S.auto_events(tl), [])
        tl, _ = timeline(['whip'], sfx_on_cut=[{'kind': 'boom', 'offset_s': 0.1, 'gain_db': -3}])
        ev = S.auto_events(tl)
        self.assertEqual([e['kind'] for e in ev], ['boom'])


    def test_cues_bed_and_nothing_past_the_end(self):
        tl, _ = timeline(['cut', 'cut', 'cut'])
        sid = tl['scenes'][1]['id']
        cues = {'scenes': {sid: [{'t': tl['scenes'][1]['clip']['in_s'] + 0.5, 'kind': 'pin'},
                                 {'t': tl['scenes'][1]['clip']['in_s'] + 1.0, 'kind': 'pen', 'dur': 1.2},
                                 {'t': 999.0, 'kind': 'pop'}]}}                 # outside the scene: dropped
        ev = S.cue_events(tl, cues)
        self.assertEqual([e['kind'] for e in ev], ['pin', 'pen'])
        t_pin = tl['scenes'][1]['start_f'] / tl['fps'] + 0.5
        self.assertAlmostEqual(ev[0]['t'], t_pin, places=3)
        stems, placed = S.render(tl, ev)
        a = int(t_pin * 48000)
        self.assertGreater(float(np.abs(stems['pin'][a:a + 4800]).max()), 0.05)
        self.assertLess(float(np.abs(stems['pin'][:a - 480]).max()), 1e-6)
        tl['outro'] = None
        late = [{'kind': 'boom', 't': tl['total_s'] - 0.2, 'dur': 1.6, 'up': True, 'pan': (0, 0), 'gain_db': 0.0}]
        stems, _ = S.render(tl, late)
        end = int(tl['total_s'] * 48000)
        self.assertLess(float(np.abs(stems['boom'][end:]).max()), 1e-6)       # nothing rings past the video
        b = S.bed(4.0, level_db=-48.0)
        rms = 20 * np.log10(np.sqrt(np.mean(b[48000:-96000] ** 2)))
        self.assertAlmostEqual(float(rms), -48.0, delta=1.5)
        self.assertLess(float(np.abs(b[-10:]).max()), 1e-3)                    # fades out with the video


    def test_library_samples_replace_the_synthesised_sounds(self):
        with tempfile.TemporaryDirectory() as d:
            t = np.arange(int(0.3 * 44100)) / 44100
            tap = (0.5 * np.sin(2 * np.pi * 700 * t) * np.exp(-t / 0.03)).astype(np.float32)
            import soundfile as sf
            sf.write(Path(d) / 'pin.wav', np.stack([tap, tap], 1), 44100)
            sf.write(Path(d) / 'pen.wav', np.stack([tap, tap], 1), 44100)
            sf.write(Path(d) / 'bed.wav', (0.1 * np.random.default_rng(1).standard_normal((44100 * 3, 2))).astype(np.float32), 44100)
            try:
                self.assertEqual(S.load_library(d), ['bed', 'pen', 'pin'])
                self.assertAlmostEqual(len(S.make('pin', 0.25, 1)) / 48000, 0.3, places=2)      # resampled to 48 kHz, own length
                self.assertEqual(len(S.make('pen', 1.7, 1)), int(1.7 * 48000))                   # looped to the line's length
                b = S.looped_bed(10.0, -48.0)
                self.assertEqual(b.shape, (480000, 2))
                rms = 20 * np.log10(np.sqrt(np.mean(b[48000:-96000] ** 2)))
                self.assertAlmostEqual(float(rms), -48.0, delta=2.0)
            finally:
                S.load_library(None)
            self.assertNotIn('pin', S.LIBRARY)


class Mix(unittest.TestCase):
    def test_mix_hits_the_target(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            t = np.arange(48000 * 6) / 48000
            voice = (0.3 * np.sin(2 * np.pi * 220 * t) * (np.sin(2 * np.pi * 1.5 * t) > 0)).astype(np.float32)
            with wave.open(str(d / 'a.wav'), 'wb') as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes((voice * 32767).astype('<i2').tobytes())
            r = sp.run([sys.executable, '-I', str(HERE.parent / 'tools' / 'mix.py'), '--voice', str(d / 'a.wav'), '--out', str(d / 'o.wav'), '--report', str(d / 'r.json')],
                       capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            rep = json.loads((d / 'r.json').read_text())
            self.assertLess(abs(rep['integrated_lufs'] + 14), 0.5); self.assertLessEqual(rep['true_peak_dbtp'], -1.45)
            self.assertAlmostEqual(rep['master']['duration_s'], 6.0, places=2)                    # exactly the voice's length
            self.assertEqual(rep['duck'], {'threshold': 0.03, 'ratio': 6, 'attack': 30, 'release': 400})   # the single source of truth

    def test_single_source_of_truth_for_ducking(self):
        txt = (HERE.parent / 'tools' / 'mix.py').read_text(encoding='utf-8')
        self.assertEqual(txt.count('attack=') , txt.count('attack={a.duck_attack}') + txt.count('attack=8'))   # only the voice compressor has a literal
        self.assertIn('30 ms', (HERE.parent / 'scripts' / 'STYLE.md').read_text(encoding='utf-8'))


class Captions(unittest.TestCase):
    TIMING = {'duration': 6.0, 'sentences': [{'text': 'Hello there, this is a test of the captions.', 'start': 0.25, 'end': 3.0,
              'words': [{'w': w, 'start': 0.25 + i * 0.3, 'end': 0.5 + i * 0.3} for i, w in enumerate('Hello there, this is a test of the captions.'.split())]}]}

    def test_srt_vtt_ass(self):
        cues = C.tidy(C.cues_from_timing(self.TIMING, 10.0))
        srt, vtt = C.srt(cues), C.vtt(cues)
        self.assertTrue(srt.startswith('1\n00:00:10,'))
        self.assertTrue(vtt.startswith('WEBVTT') and '00:00:10.' in vtt)
        for a, b in zip(cues, cues[1:]):
            self.assertLessEqual(a['end'], b['start'])
        ass = C.ass(cues, [{'start': 1, 'end': 3, 'text': 'TITLE', 'sub': 'sub'}], C.DEFAULT_STYLE)
        self.assertIn('Style: Default,Inter', ass); self.assertIn('Dialogue: 1,0:00:01.00', ass)

    def test_fonts_are_ofl_files_that_exist(self):
        for role, f in C.FONT_ROLES.items():
            self.assertTrue((C.FONT_DIR / f).exists(), f)
        self.assertTrue(all(f.startswith(('Inter', 'JetBrainsMono')) for f in C.FONT_ROLES.values()))
        for old in C.OLD_TO_ROLE: self.assertIn(C.OLD_TO_ROLE[old], C.FONT_ROLES)

    def test_chapters_and_credit(self):
        doc = {'scenes': [{'id': f's{i}', 'beat': f'Beat {i}', 'music': {'prompt': 'x'}} for i in range(5)]}
        tl = PT.plan({'scenes': [{'id': f's{i}', 'duration_s': 12.0, 'transition': {'type': 'cut', 'length_s': 0}} for i in range(5)]}, fps=30)
        ch = C.chapters(tl, doc)
        self.assertEqual(ch[0][0], 0.0); self.assertEqual(len(ch), 5)
        short = PT.plan({'scenes': [{'id': f's{i}', 'duration_s': 4.0, 'transition': {'type': 'cut', 'length_s': 0}} for i in range(6)]}, fps=30)
        self.assertTrue(all(b[0] - a[0] >= 10 for a, b in zip(C.chapters(short, None), C.chapters(short, None)[1:])))
        uses = C.detect_uses(doc, True)
        self.assertIn('stable-audio', uses)
        lines, req = C.credits(uses)
        self.assertTrue(any('Powered by Stability AI' in l for l in req))
        self.assertEqual(C.credits(['procedural-sfx'])[1], [])


class EdlAndImages(unittest.TestCase):
    def test_edl_is_cmx3600_cuts_with_transition_comments(self):
        tl, _ = timeline(['whip', 'match'])
        for s in tl['scenes']: s['clip']['path'] = 'x.mp4'
        e = D.edl(tl, 'T', 30)
        self.assertTrue(e.startswith('TITLE: T\nFCM: NON-DROP FRAME'))
        self.assertIn('001  S00', e); self.assertIn(' V     C        ', e)
        self.assertIn('* TRANSITION: whip 0.60s', e)
        self.assertIn('00:00:03:00', e)

    def test_supplied_image_is_hashed_and_licence_checked(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); Image.new('RGB', (64, 32), (200, 10, 10)).save(d / 'p.png')
            e, mp = IS.supplied(d / 'p.png', 'owner drawing', 'CC0', dest=d / 'out', manifest=d / 'm.json')
            self.assertEqual(len(e['sha256']), 64); self.assertEqual((e['width'], e['height']), (64, 32))
            self.assertTrue(Path(e['file']).exists())
            self.assertEqual(len(json.loads(mp.read_text())['images']), 1)
            IS.supplied(d / 'p.png', 'owner drawing', 'CC0', dest=d / 'out', manifest=d / 'm.json')
            self.assertEqual(len(json.loads(mp.read_text())['images']), 1)       # the same bytes are recorded once
            with self.assertRaises(SystemExit): IS.supplied(d / 'p.png', 's', 'CC-BY-NC-4.0', dest=d / 'o2', manifest=d / 'm2.json')
            with self.assertRaises(SystemExit): IS.supplied(d / 'p.png', 's', 'CC-BY-4.0', dest=d / 'o2', manifest=d / 'm2.json')   # attribution missing


class Grade(unittest.TestCase):
    def test_natron_style_look_is_deterministic_and_close_to_identity_when_empty(self):
        rng = np.random.default_rng(0)
        img = (rng.random((108, 192, 3)) * 255).astype(np.uint8)
        out = G.to_u8(G.grade_frame(img, {}, 0))
        self.assertTrue(np.array_equal(out, img))
        look = {'grade_multiply': [1.035, 1, 0.955, 1], 'bloom_size': 4, 'bloom_mix': 0.12, 'vignette': 0.06, 'grain': 0.12}
        a, b = G.grade_frame(img, look, 3), G.grade_frame(img, look, 3)
        self.assertTrue(np.array_equal(a, b))
        self.assertFalse(np.array_equal(G.grade_frame(img, look, 3), G.grade_frame(img, look, 4)))      # grain changes per frame

    def test_grade_multiply_is_in_linear_light(self):
        img = np.full((8, 8, 3), 128, np.uint8)
        lin = G.to_display(G.to_linear(img) * np.array([1.035, 1, 1], np.float32))
        out = G.grade_frame(img, {'grade_multiply': [1.035, 1, 1, 1]})
        self.assertTrue(np.allclose(out, np.clip(lin, 0, 1), atol=2e-3))


if __name__ == '__main__':
    unittest.main(verbosity=2)
