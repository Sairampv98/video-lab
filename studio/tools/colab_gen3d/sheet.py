"""One picture of all results, to look at: every model filmed from the front, 45 degrees, the left side and the back.

    python sheet.py RESULTS_DIR WHO OUT.png [--models triposr,hunyuan]

Uses the turned copies that score.py wrote and studio/tools/sheet_views.mjs of the clone in VIDEO_LAB (needs Node and its packages). The first row is the true person.
"""
import argparse, os, subprocess as sp
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

LAB = Path(os.environ.get('VIDEO_LAB', Path(__file__).resolve().parents[3])); VIEWS = ('front', 'a45', 'left', 'back'); CELL = (250, 400)


def film(glb, out, who):
    sp.run(['node', str(LAB / 'studio/tools/sheet_views.mjs'), str(glb), '--out', str(out), '--id', who, '--arms', '0', '--facing', 'x', '--views', ','.join(VIEWS)],
           check=True, capture_output=True, cwd=LAB / 'studio')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('dir'); ap.add_argument('who'); ap.add_argument('out'); ap.add_argument('--models'); a = ap.parse_args()
    root = Path(a.dir); ab = root / 'dl/sheet3d_tests/tools/ab'
    names = [m for m in (a.models.split(',') if a.models else sorted(d.name for d in ab.iterdir())) if (ab / m / a.who / 'model.glb').exists()]
    with ThreadPoolExecutor(3) as ex: list(ex.map(lambda m: film(ab / m / a.who / 'model.glb', root / 'views' / m, a.who), names))
    rows = [('true', root / 'in')] + [(m, root / 'views' / m) for m in names]
    per = 2; W = CELL[0] * 4 + 20; H = CELL[1] + 24; o = Image.new('RGB', (W * per, H * -(-len(rows) // per)), 'white'); d = ImageDraw.Draw(o); font = ImageFont.load_default(20)
    for i, (n, p) in enumerate(rows):
        x, y = i % per * W, i // per * H; d.text((x + 6, y), n, 'black', font)
        for k, v in enumerate(VIEWS):
            im = Image.open(p / f'{a.who}_{v}.png').convert('RGBA'); b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); h = im.height; w = round(h * CELL[0] / CELL[1])
            o.paste(b.convert('RGB').crop(((im.width - w) // 2, 0, (im.width + w) // 2, h)).resize(CELL, Image.LANCZOS), (x + k * CELL[0], y + 24))
    o.save(a.out); print(a.out, o.size)
