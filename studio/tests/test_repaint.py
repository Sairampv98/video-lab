"""sheet_pictures.py repaint: the pictures that come back are compared with the exact cameras' pictures, and a view whose
outline moved is named. No picture service is called: a stand-in gives a sheet back."""
import contextlib, io, json, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import sheet_pictures as sp   # noqa: E402
from PIL import Image, ImageDraw   # noqa: E402


def animal(v, wide=0):
    """a made-up animal, a different outline for each pair of opposite views, mirrored from the other side"""
    im = Image.new('RGB', (1024, 1024), 'white')
    d, k = ImageDraw.Draw(im), {'front': 0, 'back': 0, 'left': 1, 'right': 1, 'a45': 2, 'a-135': 2, 'a-45': 3, 'a135': 3, 'top': 4}[v]
    d.ellipse((300 - 40 * k - wide, 380, 700 + 30 * k, 640), fill=(200, 90, 40))
    d.rectangle((340, 600, 400, 860 - 20 * k), fill=(60, 40, 30))
    d.ellipse((620, 240, 800, 420), fill=(230, 220, 210))
    return im.transpose(Image.FLIP_LEFT_RIGHT) if v in ('back', 'right', 'a-135', 'a135') else im


class Repaint(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)
        self.pics, self.out, self.sent = Path(self.t.name) / 'first', Path(self.t.name) / 'over', []
        self.pics.mkdir()
        animal('front').save(self.pics / 'front.jpg')
        (self.pics / 'about.json').write_text(json.dumps({'about': 'a red test animal', 'tail': 'none', 'style': 'clay', 'prop': False, 'kind': 'four_legs'}))
        keep = sp.film, sp.ask
        self.addCleanup(lambda: (setattr(sp, 'film', keep[0]), setattr(sp, 'ask', keep[1])))
        sp.film = self.film

    def film(self, model, out, facing='x', turned=False):
        (out / 'renders').mkdir(parents=True)
        for v in sp.VIEWS:
            animal(v).save(out / 'renders' / f'{v}.png')

    def run_tool(self, *args):
        old, sys.argv, b = sys.argv, ['sheet_pictures.py', *map(str, args)], io.StringIO()
        try:
            with contextlib.redirect_stdout(b):
                self.assertEqual(sp.main(), 0)
        finally:
            sys.argv = old
        return b.getvalue()

    def answer(self, bad=()):
        def ask(model, parts, size):
            self.sent.append((parts, size))
            if size == '1K':
                b = io.BytesIO(); animal(self.view).save(b, 'JPEG', quality=95); return b.getvalue()
            for v in bad:                   # the picture model redrew this one: a longer body
                animal(v, wide=170).save(self.out / 'renders' / f'{v}.png')
            sp.rough_sheet(self.out)
            data = (self.out / 'rough_sheet.jpg').read_bytes()
            self.film_again()
            return data
        return ask

    def film_again(self):
        for v in sp.VIEWS:
            animal(v).save(self.out / 'renders' / f'{v}.png')

    def test_a_faithful_sheet_passes(self):
        sp.ask = self.answer()
        text = self.run_tool('repaint', 'm.glb', '--pictures', self.pics, '--out', self.out)
        g = json.loads((self.out / 'check.json').read_text())
        self.assertGreater(min(g['kept'].values()), 97)
        self.assertGreater(min(g['pairs'].values()), 97)
        self.assertNotIn('WARN', text)
        self.assertIn('BUILD sheet3d build --character --kind quadruped', text)
        parts, size = self.sent[0]
        self.assertEqual((size, len(parts)), ('4K', 3))        # the camera sheet, the front picture, the words; never the first sheet
        self.assertIn('a red test animal', parts[2]['text'])
        self.assertNotIn('{', parts[2]['text'])

    def test_a_view_that_moved_is_named_and_can_be_redone(self):
        sp.ask = self.answer(bad=('a135',))
        text = self.run_tool('repaint', 'm.glb', '--pictures', self.pics, '--out', self.out)
        self.assertIn('the outline moved, look at it and redo it: a135', text)
        self.view = 'a135'
        text = self.run_tool('redo', 'a135', '--out', self.out)
        self.assertNotIn('WARN', text)
        self.assertTrue((self.out / 'a135_before.jpg').exists())

    def test_nothing_is_sent_in_a_dry_run_and_the_first_drawings_are_safe(self):
        sp.ask = self.answer()
        self.run_tool('repaint', 'm.glb', '--pictures', self.pics, '--out', self.out, '--dry-run')
        self.assertEqual(self.sent, [])
        self.assertTrue((self.out / 'rough_sheet.jpg').exists())

    def test_the_answer_of_an_image_chat_is_checked_too(self):
        text = self.run_tool('repaint', 'm.glb', '--pictures', self.pics, '--out', self.out, '--dry-run')
        self.assertIn('design_front.jpg', text)               # what to attach
        self.assertIn('fingers', text)                        # what to look for
        self.assertIn(f'--out {self.out}', text)              # the next command, with this folder
        answer = Path(self.t.name) / 'answer.png'
        Image.open(self.out / 'rough_sheet.jpg').resize((2048, 2048)).save(answer)
        text = self.run_tool('cut', answer, '--out', self.out)
        self.assertIn('AGREE', text)
        self.assertNotIn('WARN', text)
        self.assertIn('BUILD', text)

    def test_the_first_drawings_are_safe(self):
        with self.assertRaises(SystemExit):
            self.run_tool('repaint', 'm.glb', '--pictures', self.pics, '--out', self.pics)


if __name__ == '__main__':
    unittest.main()
