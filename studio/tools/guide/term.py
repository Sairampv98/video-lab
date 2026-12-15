"""Draw captured terminal output as a 1920x1080 terminal-window image, with optional red callouts.

Never screenshots the real desktop: the text comes from a file the command wrote (tee), and this
script draws it. Lines starting with '$' or 'PS>' are drawn green (the command), the rest white.

Usage:
  python -I term.py session.txt out.png "Title" [--mark "regex=>label" ...] [--max-lines 34]
Each --mark draws a red box around every line matching the regex and a numbered red tag with
the label on the right-hand side, joined by a line.
"""
import argparse, re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parents[2] / 'fonts'
RED = (230, 57, 70); BG = (24, 26, 32); BAR = (46, 49, 58); W, H = 1920, 1080

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('title', nargs='?', default='Terminal')
ap.add_argument('--mark', action='append', default=[]); ap.add_argument('--max-lines', type=int, default=34)
a = ap.parse_args()

lines = Path(a.src).read_text(encoding='utf-8', errors='replace').rstrip('\n').split('\n')
if len(lines) > a.max_lines:                     # keep the start and the end, mark the cut
    keep = a.max_lines - 1
    lines = lines[:keep // 2] + ['   ...'] + lines[-(keep - keep // 2):]
marks = [(re.compile(m.split('=>')[0]), m.split('=>')[1]) for m in a.mark]
tag_w = 470 if marks else 0
win_w = W - 80 - tag_w
size = 28                                       # large enough to read in a PDF; long lines wrap instead of shrinking
F = ImageFont.truetype(str(FONTS / 'JetBrainsMono-Regular.ttf'), size)
per = int((win_w - 56) / F.getlength('M'))
wrapped = []
for l in lines:
    cmd = l.lstrip().startswith(('$', 'PS>', '>', 'PS '))
    first = True
    while True:
        wrapped.append(('' if first else '    ') + l[:per - (0 if first else 4)] if first else '    ' + l[:per - 4])
        l = l[per - (0 if first else 4):]
        if cmd and not first: wrapped[-1] = '\x01' + wrapped[-1]
        first = False
        if not l: break
lines = wrapped
while size > 16 and (size * 1.45) * len(lines) > H - 150:
    size -= 1
F = ImageFont.truetype(str(FONTS / 'JetBrainsMono-Regular.ttf'), size)
T = ImageFont.truetype(str(FONTS / 'Inter-SemiBold.otf'), 24)
lh = int(size * 1.45)
win_h = min(H - 80, len(lines) * lh + 100)
im = Image.new('RGB', (W, H), (238, 240, 236)); d = ImageDraw.Draw(im)
x0, y0 = 40, (H - win_h) // 2
d.rounded_rectangle((x0, y0, x0 + win_w, y0 + win_h), 14, fill=BG)
d.rounded_rectangle((x0, y0, x0 + win_w, y0 + 46), 14, fill=BAR); d.rectangle((x0, y0 + 30, x0 + win_w, y0 + 46), fill=BAR)
for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
    d.ellipse((x0 + 18 + i * 26, y0 + 15, x0 + 34 + i * 26, y0 + 31), fill=c)
d.text((x0 + win_w // 2, y0 + 23), a.title, fill=(210, 210, 214), font=T, anchor='mm')
ty = y0 + 66; n = 0; tags = []; used = set()
for i, l in enumerate(lines):
    cont = l.startswith('\x01'); l = l.lstrip('\x01')
    col = (127, 220, 140) if cont or l.lstrip().startswith(('$', 'PS>', '>', 'PS ')) else (232, 232, 236)
    d.text((x0 + 28, ty + i * lh), l, fill=col, font=F)
    for mi, (rx, label) in enumerate(marks):
        if mi not in used and rx.search(l):
            used.add(mi)
            n += 1
            bx1 = x0 + 28 + F.getlength(l) + 10
            d.rounded_rectangle((x0 + 18, ty + i * lh - 4, min(bx1, x0 + win_w - 8), ty + i * lh + lh - 2), 6, outline=RED, width=3)
            tags.append((n, label, ty + i * lh + lh // 2, min(bx1, x0 + win_w - 8)))
            break
L = ImageFont.truetype(str(FONTS / 'Inter-SemiBold.otf'), 22)
tx = W - tag_w + 10
for n, label, cy, bx in tags:
    words, rows, cur = label.split(), [], ''
    for w_ in words:
        if L.getlength(cur + ' ' + w_) > tag_w - 90 and cur: rows.append(cur); cur = w_
        else: cur = (cur + ' ' + w_).strip()
    rows.append(cur)
    th = 18 + 30 * len(rows)
    d.line((bx, cy, tx, cy), fill=RED, width=3)
    d.rounded_rectangle((tx, cy - th // 2, W - 30, cy + th // 2), 10, fill=RED)
    d.ellipse((tx + 10, cy - 16, tx + 42, cy + 16), fill='white')
    d.text((tx + 26, cy), str(n), fill=RED, font=L, anchor='mm')
    for k, r in enumerate(rows):
        d.text((tx + 54, cy - th // 2 + 10 + 30 * k), r, fill='white', font=L)
im.save(a.out)
print('term image', a.out, f'{len(lines)} lines at {size}px, {n} callouts')
