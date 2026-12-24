"""How closely a sheet3d model matches the pictures it was made from. The goal is 90 to 95% in every view.

  python -I tools/match_views.py MODEL.glb --pictures DIR [--id forest_deer] [--sheet OUT.png] [--json OUT.json]

DIR holds front, back, left, right, a45, a-45, a135, a-135 and top pictures (those that are there are used), named
front.png or <id>_front.png; the 45 degree ones may also be named front_left, front_right, back_left and back_right. The model is drawn from each of those angles and laid over the picture where it fits best:

outline  the overlap of the two outlines: shared area / area of both together
colour   the share of the shared area where the colour is close (Lab distance under 15, after a light blur and one
         overall brightness match, since the pictures have their own light)

A front and a side picture shape the model, so they score high by themselves; the 45 degree and top views say more.

Two means come out. "true": each angled picture against the model seen from the angle that picture fits best, up to 30
degrees from its label, because drawn "45 degree" pictures are often turned by 30; and without a top picture that sheet3d
left out of the shape itself (report.txt beside the model says so). That one is the goal. "labels": every picture at the
angle its name says, as all scores before round 55; no model can match a picture there that was drawn from elsewhere.
"""
import argparse, json, subprocess as sp, sys, tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
VIEWS = ['front', 'back', 'left', 'right', 'a45', 'a-45', 'a135', 'a-135', 'top']
EXT = ('.png', '.jpg', '.jpeg', '.webp')
H = 480             # both subjects are scaled to this many pixels
CLOSE = 15.0


def subject(path):
    """(colours, outline) of the subject cut out of its plain background and scaled so its longer side is H"""
    from PIL import Image
    from scipy import ndimage as ni
    im = Image.open(path).convert('RGBA')
    bg = Image.new('RGBA', im.size, 'white'); bg.alpha_composite(im)
    a = np.asarray(bg.convert('RGB')).astype(np.float32)
    edge = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    far = np.abs(a - np.median(edge, 0)).max(2) > 14
    lab, _ = ni.label(~far)                                     # background = what touches the picture's edge
    outside = np.isin(lab, np.setdiff1d(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])), [0]))
    m = ~outside
    big, n = ni.label(m)
    if not n:
        raise SystemExit(f'{path}: no subject on a plain background')
    size = ni.sum(m, big, range(1, n + 1))
    m = np.isin(big, 1 + np.flatnonzero(size > 0.002 * size.max()))
    ys, xs = np.where(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    k = H / max(y1 - y0, x1 - x0)
    wh = (max(1, round((x1 - x0) * k)), max(1, round((y1 - y0) * k)))
    col = np.asarray(Image.fromarray(a[y0:y1, x0:x1].astype(np.uint8)).resize(wh, Image.LANCZOS))
    return col, np.asarray(Image.fromarray((m[y0:y1, x0:x1] * 255).astype(np.uint8)).resize(wh, Image.BILINEAR)) > 127


def lab(rgb):
    c = rgb.astype(np.float32) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]], np.float32) / np.array([.9505, 1, 1.089], np.float32)
    t = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * t[..., 1] - 16, 500 * (t[..., 0] - t[..., 1]), 200 * (t[..., 1] - t[..., 2])], -1)


def place(img, h, w, dy, dx, fill):
    """img on an h x w canvas with its corner at (dy, dx); what falls outside is cut off"""
    out = np.full((h, w) + img.shape[2:], fill, img.dtype)
    y0, x0, y1, x1 = max(0, dy), max(0, dx), min(h, dy + img.shape[0]), min(w, dx + img.shape[1])
    if y1 > y0 and x1 > x0:
        out[y0:y1, x0:x1] = img[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
    return out


def resize(img, k):
    from PIL import Image
    wh = (max(1, round(img.shape[1] * k)), max(1, round(img.shape[0] * k)))
    if img.dtype == bool:
        return np.asarray(Image.fromarray((img * 255).astype(np.uint8)).resize(wh, Image.BILINEAR)) > 127
    return np.asarray(Image.fromarray(img).resize(wh, Image.LANCZOS))


def fit(pm, mm, quick=False):
    """(overlap, scale, dy, dx) that lays the outline mm over pm best: a lost ear tip should cost its own area, not
    shift the whole model. Scale within 15%, found small first and then refined; quick: the small fit alone."""
    best = (-1.0, 1.0, 0, 0)
    for small, scales, reach in ((0.2, np.arange(0.85, 1.16, 0.03), None), (1.0, None, 6)):
        P = resize(pm, small) if small < 1 else pm
        pad = max(P.shape) // 2
        P = np.pad(P, pad).astype(np.float32)
        FP = np.fft.rfft2(P)
        top = (-1.0, 1.0, 0, 0)
        for k in (scales if scales is not None else best[1] + np.arange(-0.02, 0.021, 0.01)):
            M = resize(mm, small * k)
            if M.shape[0] > P.shape[0] or M.shape[1] > P.shape[1]:
                continue
            F = np.zeros(P.shape, np.float32); F[:M.shape[0], :M.shape[1]] = M
            inter = np.fft.irfft2(FP * np.conj(np.fft.rfft2(F)), P.shape)
            if reach is not None:                               # near the small fit only
                keep = np.full(P.shape, -1.0); cy, cx = best[2] + pad, best[3] + pad
                a, b = slice(max(0, cy - 3 * reach), cy + 3 * reach + 1), slice(max(0, cx - 3 * reach), cx + 3 * reach + 1)
                keep[a, b] = inter[a, b]; inter = keep
            y, x = np.unravel_index(np.argmax(inter), inter.shape)
            if y + M.shape[0] > P.shape[0] or x + M.shape[1] > P.shape[1]:
                continue
            got = inter[y, x] / (P.sum() + M.sum() - inter[y, x])
            top = max(top, (float(got), float(k), int(y - pad), int(x - pad)))
        best = top if small == 1 else (top[0], top[1], round(top[2] / small), round(top[3] / small))
        if quick:
            break
    return best


def compare(pic, model):
    """{outline, colour} in percent for two subject() results, laid over each other"""
    from scipy import ndimage as ni
    (pc, pm), (mc, mm) = pic, model
    iou, k, dy, dx = fit(pm, mm)
    h, w = pm.shape
    both = pm & place(resize(mm, k), h, w, dy, dx, False)
    if both.sum() < 50:
        return {'outline': 100 * max(0.0, iou), 'colour': 0.0}
    soft = both.astype(np.float32)
    n = np.maximum(ni.gaussian_filter(soft, 2), 1e-3)[..., None]
    a, b = [(ni.gaussian_filter(lab(c) * soft[..., None], (2, 2, 0)) / n)[both] for c in (pc, place(resize(mc, k), h, w, dy, dx, 255))]
    b[:, 0] += np.median(a[:, 0]) - np.median(b[:, 0])
    return {'outline': 100 * iou, 'colour': 100 * float((np.linalg.norm(a - b, axis=1) < CLOSE).mean())}


ALSO = {'a45': 'front_left', 'a-45': 'front_right', 'a135': 'back_left', 'a-135': 'back_right'}     # the other names script3d.py takes


def pictures(folder, id=''):
    out = {}
    for v in VIEWS:
        names = [v] + ([ALSO[v]] if v in ALSO else [])
        for stem in [f'{id}_{n}' for n in names if id] + names:
            f = next((Path(folder) / (stem + e) for e in EXT if (Path(folder) / (stem + e)).exists()), None)
            if f:
                out[v] = f
                break
    return out


def score(model, pics, facing='x', sheet=None, downs=(0,)):
    """downs: heights of the camera to try, in degrees above level; the one that fits a picture's outline best counts"""
    from PIL import Image, ImageDraw
    with tempfile.TemporaryDirectory() as t:
        r = sp.run(['node', str(HERE / 'sheet_views.mjs'), str(model), '--out', t, '--id', 'm', '--arms', '0', '--facing', facing, '--views', ','.join(pics),
                    '--down', ','.join(str(d) for d in downs)],
                   capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180)
        if r.returncode:
            raise SystemExit('the model could not be drawn: ' + (r.stdout + r.stderr)[-300:])
        got, tiles = {}, []
        for v, f in pics.items():
            a, best = subject(f), None
            for d in (0,) if v == 'top' else downs:
                b = subject(Path(t) / (f'm_{v}_d{d}.png' if d else f'm_{v}.png'))
                g = {**compare(a, b), **({'down': d} if len(downs) > 1 else {})}
                if best is None or g['outline'] > best[0]['outline']:
                    best = (g, b)
            got[v], b = best
            tiles.append((v, a, b))
    if sheet:
        im = Image.new('RGB', (250 * len(tiles), 530), 'white'); d = ImageDraw.Draw(im)
        for i, (v, a, b) in enumerate(tiles):
            d.text((i * 250 + 4, 3), f'{v}  outline {got[v]["outline"]:.0f}  colour {got[v]["colour"]:.0f}', fill='red')
            for j, (c, m) in enumerate((a, b)):
                c = np.where(m[..., None], c, 255).astype(np.uint8)
                p = Image.fromarray(c); p.thumbnail((240, 240)); im.paste(p, (i * 250 + 5, 20 + j * 255))
        im.save(sheet)
    return got


def rejected_top(model):
    """whether sheet3d left the top picture out of the shape: then it can't say how good the shape is"""
    r = Path(model).with_name('report.txt')
    return r.exists() and 'so the top view was left out of the shape' in r.read_text(encoding='utf-8', errors='replace')


def true_score(model, pics, got, facing='x', reach=30, step=5):
    """got (the scores at the labels) with every angled picture scored from the angle it fits best, given as "at"; the
    outline alone decides the angle. A top picture that sheet3d rejected is left out."""
    out = {v: dict(g) for v, g in got.items() if not (v == 'top' and rejected_top(model))}
    want = {v: [int(v[1:]) + d for d in range(-reach, reach + 1, step)] for v in pics if v in ALSO}
    if not want:
        return out
    with tempfile.TemporaryDirectory() as t:
        r = sp.run(['node', str(HERE / 'sheet_views.mjs'), str(model), '--out', t, '--id', 'm', '--arms', '0', '--facing', facing,
                    '--views', ','.join(f'y{a}' for a in sorted({a for w in want.values() for a in w}))],
                   capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
        if r.returncode:
            raise SystemExit('the model could not be drawn: ' + (r.stdout + r.stderr)[-300:])
        for v, angles in want.items():
            pic, seen = subject(pics[v]), {a: subject(Path(t) / f'm_y{a}.png') for a in angles}
            likely = sorted(angles, key=lambda a: -fit(pic[1], seen[a][1], quick=True)[0])[:3]
            out[v] = max(({**compare(pic, seen[a]), 'at': a} for a in likely), key=lambda g: g['outline'])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model'); ap.add_argument('--pictures', required=True); ap.add_argument('--id', default='')
    ap.add_argument('--facing', choices=['x', 'z'], default='x'); ap.add_argument('--sheet'); ap.add_argument('--json')
    ap.add_argument('--look-down', action='store_true', help='also try cameras 8, 16 and 24 degrees above level: for pictures that were drawn from above')
    a = ap.parse_args()
    pics = pictures(a.pictures, a.id)
    if not pics:
        ap.error(f'no view pictures in {a.pictures}')
    got = score(a.model, pics, a.facing, a.sheet, (0, 8, 16, 24) if a.look_down else (0,))
    true = true_score(a.model, pics, got, a.facing)
    mean, best = [{k: sum(g[k] for g in q.values()) / len(q) for k in ('outline', 'colour')} for q in (got, true)]
    for v, g in got.items():
        t = true.get(v)
        print(f'MATCH {v:6} outline {g["outline"]:5.1f}%  colour {g["colour"]:5.1f}%' + (f'  from {g["down"]} degrees above' if g.get('down') else '')
              + ('  left out of the true mean: sheet3d rejected this picture' if t is None else
                 f'  true angle {t["at"]}: outline {t["outline"]:5.1f}%  colour {t["colour"]:5.1f}%' if t.get('at', int(v[1:]) if v in ALSO else 0) != (int(v[1:]) if v in ALSO else 0) else ''))
    print(f'MATCH mean   outline {best["outline"]:5.1f}%  colour {best["colour"]:5.1f}%  at the true angles (goal 90% or more)')
    print(f'MATCH labels outline {mean["outline"]:5.1f}%  colour {mean["colour"]:5.1f}%  at the angles the pictures are named after')
    if a.json:
        Path(a.json).write_text(json.dumps({'views': got, 'mean': mean, 'true': {'views': true, 'mean': best}}, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
