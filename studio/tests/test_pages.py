"""pages.py and the story stages: page scenes (maps, words, strips, end cards), cards and layouts from a video script.

Covers: words are found in the narration timing (case and punctuation aside, the nth one when asked) and land in clip time
(head handle in, narration lead out); scenes on one map carry their pins, routes and camera into the next; a route to several
places gets one leg per place and word; cards get a size, a time and a place; check() accepts page and layout scenes without an
environment and refuses unknown page types and layout panels that are not scenes; a vo list keeps each speaker's voice;
with Chrome and node: a map page and a card are filmed (the card with a transparent background).
"""
import json
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
import pages as PG          # noqa: E402
import script3d as S        # noqa: E402
from paths import P         # noqa: E402


def timing(words):
    """a timing file with these (word, start) pairs in one sentence"""
    return {'voice': 'am_michael', 'duration': 9.0, 'sentences': [{'text': ' '.join(w for w, _ in words), 'start': 0.25, 'end': 8.0,
            'words': [{'w': w, 'start': t, 'end': t + 0.3} for w, t in words]}]}


SCRIPT = {'format': 'video_script.v1', 'id': 't', 'title': 'T', 'fps': 24, 'voice': 'am_michael', 'voices': {'Narrator': 'am_michael', 'Hare': 'af_nicole'},
          'places': {'India': [78.5, 23.0], 'Ctesiphon': [44.58, 33.09], 'Basra': [47.81, 30.51], 'Paris': [2.35, 48.86]},
          'scenes': [
              {'id': 'a', 'kind': 'page', 'vo': 'The book travelled.', 'page': {'type': 'map', 'map_id': 'r',
               'view': [{'at_s': 0, 'center': [60, 30], 'span_deg': 60}], 'pins': [{'place': 'India', 'on_word': 'book'}]}},
              {'id': 'b', 'kind': 'page', 'vo': 'It was brought to Persia, then on to Basra and Paris.', 'page': {'type': 'map', 'map_id': 'r',
               'view': [{'on_word': 'Persia,', 'center': [50, 33], 'span_deg': 70}],
               'routes': [{'from': 'India', 'to': 'Ctesiphon', 'on_word': 'brought'},
                          {'from': 'Ctesiphon', 'to': ['Basra', 'Paris'], 'on_word': ['Basra', 'Paris.']}],
               'labels': [{'text': 'about 570', 'at': 'Ctesiphon', 'on_word': 'Persia,', 'until_word': 'Paris.'}]},
               'cards': [{'text': 'Same story', 'on_word': 'then', 'at': 'top', 'width': 0.4}, {'text': 'Note', 'style': 'note_blue', 't': 0.5, 'for_s': 2}]},
              {'id': 'c', 'kind': 'layout', 'vo': [{'who': 'Narrator', 'text': 'Two places.'}, {'who': 'Hare', 'text': 'One trick.'}],
               'layout': {'type': 'split', 'panels': ['a', 'b']}}]}


class Words(unittest.TestCase):
    def setUp(self):
        self.td = Path(tempfile.mkdtemp())
        (self.td / 'voice').mkdir()
        (self.td / 'voice' / 'b.timing.json').write_text(json.dumps(timing(
            [('It', 0.3), ('was', 0.5), ('brought', 0.7), ('to', 1.1), ('Persia,', 1.3), ('then', 2.0), ('on', 2.3), ('to', 2.5),
             ('Basra', 2.7), ('and', 3.2), ('Paris.', 3.4)])))
        (self.td / 'voice' / 'a.timing.json').write_text(json.dumps(timing([('The', 0.3), ('book', 0.6), ('travelled.', 1.0)])))
        self.clip = {'in_s': 0.6, 'dur_s': 5.0, 'media_dur_s': 6.2}

    def tearDown(self):
        shutil.rmtree(self.td, ignore_errors=True)

    def test_words_land_in_clip_time(self):
        tm = PG.Timing(self.td, 'b', self.clip, lead=0.35)
        self.assertAlmostEqual(tm.word('persia'), 0.6 + 1.3 - 0.35, places=3)
        self.assertAlmostEqual(tm.word('to', 1), 0.6 + 2.5 - 0.35, places=3)
        self.assertAlmostEqual(tm.at({'t': 0.5}), 0.6 + 2.5, places=3)
        self.assertAlmostEqual(tm.at({'at_s': 1.0}), 1.6, places=3)
        self.assertAlmostEqual(tm.at({'on_word': {'word': 'to', 'nth': 2}}), 0.6 + 2.5 - 0.35, places=3)
        with self.assertRaises(SystemExit):
            tm.word('Rome')

    def test_one_map_across_scenes(self):
        s = S.Script.__new__(S.Script); s.d = SCRIPT; s.path = self.td / 'script.json'
        ctx = {}
        a = PG.page_spec(s, SCRIPT['scenes'][0], PG.Timing(self.td, 'a', self.clip, 0.0), ctx)
        b = PG.page_spec(s, SCRIPT['scenes'][1], PG.Timing(self.td, 'b', self.clip, 0.35), ctx)
        self.assertEqual([p['place'] for p in b['pins']], ['India'])
        self.assertLess(b['pins'][0]['t'], 0)                       # already there when scene b starts
        self.assertEqual(b['view'][0]['center'], [60, 30])          # the camera starts where scene a left it
        self.assertEqual([(r['from'], r['to']) for r in b['routes']], [('India', 'Ctesiphon'), ('Ctesiphon', 'Basra'), ('Ctesiphon', 'Paris')])
        self.assertAlmostEqual(b['routes'][2]['t'], 0.6 + 3.4 - 0.35, places=3)
        self.assertAlmostEqual(b['labels'][0]['until'], 0.6 + 3.4 - 0.35, places=3)
        self.assertEqual(a['type'], 'map'); self.assertEqual(b['duration'], 6.2)

    def test_cards(self):
        s = S.Script.__new__(S.Script); s.d = SCRIPT
        cs = PG.card_specs(s, SCRIPT['scenes'][1], PG.Timing(self.td, 'b', self.clip, 0.35))
        (n1, c1, p1), (n2, c2, p2) = cs
        self.assertEqual((c1['w'], c1['h']), (1600, 900)); self.assertEqual((c2['w'], c2['h']), (900, 900))
        self.assertAlmostEqual(p1['t_on'], 0.6 + 2.0 - 0.35 - 0.1, places=3)
        self.assertAlmostEqual(p1['t_on'] + p1['duration'], 0.6 + 5.0 + 0.05, places=2)   # to the end of the scene
        self.assertAlmostEqual(p2['duration'], 2.0, places=3)
        self.assertEqual(p1['at'], 'top')


class Check(unittest.TestCase):
    def write(self, d):
        td = Path(tempfile.mkdtemp()); p = td / 'script.json'; p.write_text(json.dumps(d)); self.addCleanup(shutil.rmtree, td, True)
        return S.Script(p)

    def test_pages_need_no_environment(self):
        self.assertEqual(self.write(SCRIPT).errors, [])

    def test_bad_page_and_panel(self):
        d = json.loads(json.dumps(SCRIPT))
        d['scenes'][0]['page']['type'] = 'poster'
        d['scenes'][2]['layout']['panels'] = ['a', 'zz']
        d['scenes'][2]['vo'][1]['who'] = 'Owl'
        e = ' '.join(self.write(d).errors)
        self.assertIn('page.type', e); self.assertIn('"zz"', e); self.assertIn('"Owl"', e)

    def test_vo_lines_keep_voices(self):
        s = self.write(SCRIPT)
        v = S.vo_lines(s, SCRIPT['scenes'][2])
        self.assertEqual([x['voice'] for x in v], ['am_michael', 'af_nicole'])
        self.assertEqual(S.vo_text(SCRIPT['scenes'][2]), 'Two places. One trick.')


def have_browser():
    try:
        return Path(P('CHROME_PATH')).exists() and shutil.which('node') and (STUDIO / 'node_modules' / 'puppeteer-core').exists()
    except SystemExit:
        return False


@unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
class Film(unittest.TestCase):
    def test_map_still_and_card_frames(self):
        out = Path(P('STUDIO_OUT')) / 'tmp' / 'test_pages'
        shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
        spec = {'type': 'map', 'fps': 24, 'duration': 3, 'places': SCRIPT['places'], 'view': [{'t': 0, 'center': [50, 33], 'span_deg': 70}],
                'pins': [{'place': 'India', 'label': 'India', 't': 0.2}], 'routes': [{'from': 'India', 'to': 'Ctesiphon', 't': 0.5, 'draw_s': 1}],
                'labels': [], 'rivers': []}
        (out / 'map.json').write_text(json.dumps(spec))
        PG.capture(STUDIO / 'tools' / 'story' / 'page.html', out / 'map.json', ['--still', f'2.0:{out / "map.png"}'])
        from PIL import Image
        im = Image.open(out / 'map.png').convert('RGB')
        self.assertEqual(im.size, (1920, 1080))
        px = im.load()
        self.assertTrue(any(px[x, y][0] > 100 and px[x, y][1] < 70 for x in range(900, 1500, 3) for y in range(300, 700, 3)))  # the red route
        card = {'id': 'k', 'text': 'Hello', 'w': 800, 'h': 450, 'style': 'cream', 'seed': 5, 'draw_s': 0.5, 'duration': 1, 'fps': 24}
        (out / 'card.json').write_text(json.dumps(card))
        PG.capture(STUDIO / 'tools' / 'story' / 'card.html', out / 'card.json', ['--png-dir', str(out / 'card'), '--fps', '24', '--dur', '1'], res='800x450')
        frames = sorted((out / 'card').glob('frame*.png'))
        self.assertEqual(len(frames), 24)
        last = Image.open(frames[-1]); self.assertEqual(last.mode, 'RGBA')
        self.assertEqual(last.getpixel((2, 2))[3], 0)               # transparent round the card
        self.assertEqual(last.getpixel((400, 225))[3], 255)         # the card itself
        shutil.rmtree(out, ignore_errors=True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
