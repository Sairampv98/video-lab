"""Turn each hero render into a 1280x720 YouTube thumbnail: dark band on the left, two lines of big text."""
import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
KIT = _os.environ.get('DSA_KIT', _os.path.dirname(_HERE))          # the youtube-dsa folder
WORK = _os.environ.get('DSA_WORK', _os.path.join(KIT, 'work'))     # in-between files
MODELS = _os.environ.get('DSA_MODELS', _os.path.join(KIT, 'models'))  # Kokoro model files
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
F = _os.path.join(KIT, 'fonts', 'Inter-{}.otf')
def font(s, w='Black'): return ImageFont.truetype(F.format(w), s)
ORANGE = (245, 158, 60); WHITE = (255, 255, 255); BAND = (16, 38, 36)
EPS = [('ep01', ['1 MILLION', 'ITEMS,'], ['20 LOOKS'], 'Binary search'),
       ('ep02', ['FIND IT', 'IN'], ['1 STEP'], 'Hash tables'),
       ('ep03', ['20', 'OR'], ['14?'], 'Stacks')]
_os.makedirs(f'{KIT}/thumbnails', exist_ok=True)
for ep, white, orange, topic in EPS:
    im = Image.open(f'{WORK}/thumbs/{ep}_hero.png').convert('RGB').resize((1280, 720))
    im = ImageEnhance.Contrast(im).enhance(1.25); im = ImageEnhance.Color(im).enhance(1.3)
    base = Image.new('RGB', (1280, 720), BAND); cx = {'ep01': 260, 'ep02': 330, 'ep03': 160}[ep]; base.paste(im.crop((cx, 0, cx + 680, 720)), (600, 0))
    band = Image.new('RGBA', (1280, 720), (0, 0, 0, 0)); d = ImageDraw.Draw(band)
    for x in range(600, 760):
        d.line([(x, 0), (x, 720)], fill=BAND + (int(255 * (760 - x) / 160),))
    im = Image.alpha_composite(base.convert('RGBA'), band).convert('RGB'); d = ImageDraw.Draw(im)
    rows = white + orange; size = 220
    while size > 60 and (max(d.textlength(t, font=font(size)) for t in rows) > 520 or size * len(rows) > 560): size -= 4
    f = font(size); y = 50 + (560 - size * len(rows)) // 2
    for t in white:
        d.text((60, y), t, font=f, fill=WHITE); y += int(size * 1.0)
    for t in orange:
        d.text((60, y), t, font=f, fill=ORANGE); y += int(size * 1.0)
    d.rounded_rectangle([60, 640, 60 + d.textlength(topic, font=font(40, 'Bold')) + 40, 700], 12, fill=ORANGE)
    d.text((80, 646), topic, font=font(40, 'Bold'), fill=BAND)
    im.save(f'{KIT}/thumbnails/thumbnail_{ep}.png')
print('ok')
