"""Put numbered red callouts on a 1920x1080 still: a rounded box on the part that matters and a
short label in a red tag, joined by a line. Same idea as the owner's guide/tools/annotate.py,
made general: boxes come from the command line, in the image's own pixel coordinates.

Usage:
  python -I annotate.py in.png out.png "x0,y0,x1,y1=Label text" ["...=..."] [--tag-side auto|left|right|top|bottom]
The output is always 1920x1080 (the input is fitted inside, letterboxed on paper colour).
"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parents[2] / 'fonts'
RED = (230, 57, 70); W, H = 1920, 1080
ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('boxes', nargs='*')
ap.add_argument('--tag-side', default='auto')
a = ap.parse_args()

src = Image.open(a.src).convert('RGB')
s = min(W / src.width, H / src.height)
im = Image.new('RGB', (W, H), (247, 243, 234))
ox, oy = (W - int(src.width * s)) // 2, (H - int(src.height * s)) // 2
im.paste(src.resize((int(src.width * s), int(src.height * s)), Image.LANCZOS), (ox, oy))
d = ImageDraw.Draw(im)
L = ImageFont.truetype(str(FONTS / 'Inter-SemiBold.otf'), 30)
for n, spec in enumerate(a.boxes, 1):
    xy, label = spec.split('=', 1)
    x0, y0, x1, y1 = [float(v) for v in xy.split(',')]
    x0, x1 = ox + x0 * s, ox + x1 * s; y0, y1 = oy + y0 * s, oy + y1 * s
    d.rounded_rectangle((x0, y0, x1, y1), 10, outline=RED, width=5)
    tw = L.getlength(label) + 80; th = 54
    side = a.tag_side
    if side == 'auto':
        side = 'right' if x1 + 40 + tw < W else ('left' if x0 - 40 - tw > 0 else ('top' if y0 - th - 30 > 0 else 'bottom'))
    if side == 'right': tx, ty = x1 + 40, (y0 + y1) / 2 - th / 2; ax, ay = x1, (y0 + y1) / 2; ex, ey = tx, ty + th / 2
    elif side == 'left': tx, ty = x0 - 40 - tw, (y0 + y1) / 2 - th / 2; ax, ay = x0, (y0 + y1) / 2; ex, ey = tx + tw, ty + th / 2
    elif side == 'top': tx, ty = max(10, min(W - tw - 10, (x0 + x1) / 2 - tw / 2)), y0 - th - 30; ax, ay = (x0 + x1) / 2, y0; ex, ey = tx + tw / 2, ty + th
    else: tx, ty = max(10, min(W - tw - 10, (x0 + x1) / 2 - tw / 2)), y1 + 30; ax, ay = (x0 + x1) / 2, y1; ex, ey = tx + tw / 2, ty
    tx = max(10, min(W - tw - 10, tx)); ty = max(10, min(H - th - 10, ty))
    d.line((ax, ay, ex, ey), fill=RED, width=4)
    d.rounded_rectangle((tx, ty, tx + tw, ty + th), 12, fill=RED)
    d.ellipse((tx + 10, ty + 9, tx + 46, ty + 45), fill='white')
    d.text((tx + 28, ty + th / 2), str(n), fill=RED, font=L, anchor='mm')
    d.text((tx + 60, ty + th / 2), label, fill='white', font=L, anchor='lm')
im.save(a.out)
print('annotated', a.out, len(a.boxes), 'callouts')
