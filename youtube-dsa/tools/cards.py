"""Whiteboard-style cards (title, lists, tables, timelines, code) drawn with Pillow at 1920x1080."""
import os as _os
KIT = _os.environ.get('DSA_KIT', _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from PIL import Image, ImageDraw, ImageFont
from pygments import lex
from pygments.lexers import PythonLexer
from pygments.token import Token

W, H = 1920, 1080
BG = (245, 245, 242); INK = (30, 30, 30); SOFT = (110, 110, 110)
TEAL = (31, 122, 110); ORANGE = (224, 138, 46); RED = (214, 69, 65); PALE = (226, 236, 233)
F = _os.path.join(KIT, 'fonts') + _os.sep
def font(size, w='SemiBold'): return ImageFont.truetype(F + f'Inter-{w}.otf', size)
MONO = _os.path.join(KIT, 'fonts', 'DejaVuSansMono.ttf')
def mono(size, bold=False): return ImageFont.truetype(MONO.replace('.ttf', '-Bold.ttf') if bold else MONO, size)

def canvas():
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    for x in range(0, W, 48):
        for y in range(0, H, 48): d.point((x, y), fill=(222, 222, 218))
    return im, d

def center(d, y, text, f, fill=INK):
    w = d.textlength(text, font=f); d.text(((W - w) / 2, y), text, font=f, fill=fill)

def heading(d, text, sub=None):
    d.text((120, 90), text, font=font(64, 'Bold'), fill=INK)
    d.rectangle((120, 178, 120 + 140, 186), fill=ORANGE)
    if sub: d.text((120, 205), sub, font=font(34, 'Medium'), fill=SOFT)

def title(path, big, sub):
    im, d = canvas()
    f = font(150, 'ExtraBold'); center(d, 380, big, f, TEAL)
    center(d, 580, sub, font(44, 'Medium'), SOFT)
    im.save(path)

def lines(path, head, items, sub=None, size=56, start_y=300, gap=1.55):
    """items: list of str or (str, colour, strike)"""
    im, d = canvas(); heading(d, head, sub)
    y = start_y
    for it in items:
        if isinstance(it, str): it = (it, INK, False)
        text, col, strike = (list(it) + [False])[:3]
        f = font(size, 'SemiBold'); d.text((160, y), text, font=f, fill=col)
        if strike:
            w = d.textlength(text, font=f); d.line((150, y + size * 0.6, 170 + w, y + size * 0.55), fill=RED, width=8)
        y += int(size * gap)
    im.save(path)

def table(path, head, rows, sub=None, col_w=None, size=46, highlight_last=False):
    im, d = canvas(); heading(d, head, sub)
    ncol = len(rows[0]); col_w = col_w or [int(1600 / ncol)] * ncol
    x0, y = 160, 300; rh = int(size * 2.0)
    for r, row in enumerate(rows):
        x = x0
        if r == 0: d.rounded_rectangle((x0 - 20, y - 14, x0 + sum(col_w), y + rh - 24), 14, fill=PALE)
        for c, cell in enumerate(row):
            col = TEAL if r == 0 else (ORANGE if (highlight_last and c == ncol - 1) else INK)
            d.text((x, y), str(cell), font=font(size, 'Bold' if r == 0 else 'SemiBold'), fill=col); x += col_w[c]
        y += rh
    im.save(path)

def timeline(path, head, events, sub=None):
    im, d = canvas(); heading(d, head, sub)
    y = 560; x0, x1 = 170, 1750
    d.line((x0, y, x1, y), fill=INK, width=6)
    n = len(events); step = (x1 - x0) / max(1, n - 1)
    for i, (yr, label) in enumerate(events):
        x = x0 + i * step
        d.ellipse((x - 18, y - 18, x + 18, y + 18), fill=ORANGE, outline=INK, width=4)
        f = font(48, 'Bold'); w = d.textlength(yr, font=f)
        up = i % 2 == 0
        d.text((x - w / 2, y - 110 if up else y + 40), yr, font=f, fill=TEAL)
        fl = font(30, 'Medium'); yy = y - 190 if up else y + 110
        for k, part in enumerate(label.split('\n')):
            w = d.textlength(part, font=fl)
            d.text((min(max(x - w / 2, 40), W - 40 - w), yy + k * 38 - (38 * (len(label.split('\n')) - 1) if up else 0)), part, font=fl, fill=INK)
    im.save(path)

COLORS = {Token.Keyword: (167, 29, 93), Token.Name.Function: (31, 122, 110), Token.Literal.Number: (190, 100, 20),
          Token.Comment: (130, 130, 130), Token.Literal.String: (60, 120, 40), Token.Operator: (80, 80, 80), Token.Name.Builtin: (31, 90, 160)}
def tok_color(t):
    while t not in COLORS and t.parent is not None: t = t.parent
    return COLORS.get(t, (35, 35, 35))

def code(path, head, src, hl=(), note=None, sub=None, size=None):
    im, d = canvas(); heading(d, head, sub or note)  # the note sits under the heading, clear of any caption
    nlines = src.count('\n') + 1
    size = size or min(40, int(475 / nlines / 1.5))  # the box ends above even a three-line caption
    f = mono(size); lh = int(size * 1.5)
    x0, y0 = 170, 300
    d.rounded_rectangle((x0 - 40, y0 - 30, W - 130, y0 + nlines * lh + 30), 24, fill=(252, 252, 250), outline=(210, 210, 205), width=3)
    for ln in hl:
        yy = y0 + (ln - 1) * lh
        d.rounded_rectangle((x0 - 24, yy - 6, W - 150, yy + lh - 4), 10, fill=(255, 236, 205))
    x, y = x0, y0
    for ttype, val in lex(src, PythonLexer()):
        for k, part in enumerate(val.split('\n')):
            if k > 0: y += lh; x = x0
            if part:
                d.text((x, y), part, font=f, fill=tok_color(ttype)); x += d.textlength(part, font=f)
    im.save(path)

def end_card(path, line1, line2):
    im, d = canvas()
    center(d, 360, line1, font(60, 'Medium'), SOFT)
    center(d, 460, line2, font(96, 'ExtraBold'), TEAL)
    center(d, 680, 'DSA from first principles', font(40, 'SemiBold'), ORANGE)
    center(d, 770, 'Music and sound effects: Powered by Stability AI', font(28, 'Medium'), SOFT)
    im.save(path)
