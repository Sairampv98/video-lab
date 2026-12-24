"""colab_qwen/qwen_jobs.py: the files for Qwen on Colab. Nothing is sent and no model runs here."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

TOOLS = Path(__file__).resolve().parent.parent / 'tools'
sys.path[:0] = [str(TOOLS), str(TOOLS / 'colab_qwen')]
import qwen_jobs as Q  # noqa: E402
import sheet_pictures as SP  # noqa: E402


class Jobs(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        (self.d / 'renders').mkdir()
        for v in SP.VIEWS:
            im = Image.new('RGB', (512, 512), 'white')
            ImageDraw.Draw(im).ellipse((150, 100, 360, 450), fill=(180, 40, 30))
            im.save(self.d / 'renders' / f'{v}.png')
        Image.new('RGB', (300, 600), 'white').save(self.d / 'design_front.jpg')

    def make(self, kind):
        (self.d / 'about.json').write_text(json.dumps({'about': 'a red test shape', 'kind': kind, 'prop': False}))
        with contextlib.redirect_stdout(io.StringIO()):
            Q.make(self.d)
        return json.loads((self.d / 'qwen/jobs.json').read_text(encoding='utf-8'))

    def test_every_view_has_its_own_guide_and_words(self):
        jobs = self.make('person')
        self.assertEqual(list(jobs), list(SP.VIEWS))
        self.assertEqual(len({j['words'] for j in jobs.values()}), 9)
        for v, j in jobs.items():
            self.assertIn('a red test shape', j['words'])
            self.assertNotIn('{', j['words'])
            for f in j['pics']:
                self.assertEqual(Image.open(self.d / 'qwen' / f).size, (1024, 1024), 'a smaller guide is not followed')

    def test_the_guide_is_grey_on_white(self):
        self.make('person')
        im = Image.open(self.d / 'qwen/guide_front.png')
        self.assertEqual(im.getpixel((5, 5)), (255, 255, 255))
        r, g, b = im.getpixel((512, 512))
        self.assertTrue(r == g == b < 236)

    def test_an_animal_gets_no_words_about_fingers(self):
        self.assertIn('four fingers', self.make('person')['front']['words'])
        self.assertNotIn('fingers', self.make('four_legs')['front']['words'])

    def test_take_names_the_missing_views(self):
        got = self.d / 'got'
        got.mkdir()
        for v in list(SP.VIEWS)[:-1]:
            Image.new('RGB', (768, 768), 'white').save(got / f'{v}.png')
        with self.assertRaisesRegex(SystemExit, list(SP.VIEWS)[-1]):
            Q.take(self.d, got)
        self.assertFalse((self.d / 'front.jpg').exists())


if __name__ == '__main__':
    unittest.main()
