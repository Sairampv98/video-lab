"""How true are the sides that a network drew? python views_score.py RESULTS_DIR [--models qwen,ideogram] [--truth more.json]

Compares RESULTS_DIR/t4/out/MODEL/WHO_VIEW.png with the true view RESULTS_DIR/in/WHO_VIEW.png and with the true 3D model, and writes RESULTS_DIR/views_scores.json:
  cover   share of the two outlines together that both fill, in percent (100: the same outline), after bringing both to one height
  colour  mean colour difference (CIE76) where both have the body; about 2 is just visible
  head    cover for the head alone, the top 13 percent, moved into place by itself
  angle   from which angle the true model's outline fits the drawn one best, less the angle asked for, in degrees (0: exact). The true pictures come out within 3.
          It does not see a side that faces the wrong way: sides.py finds that.
The true people as in score.py. Set VIDEO_LAB to the main clone."""
import argparse, json, os, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ni

LAB = Path(os.environ.get('VIDEO_LAB', Path(__file__).resolve().parents[3])); sys.path.insert(0, str(LAB / 'sheet3d/devtools'))
import true_distance as T  # noqa: E402

VIEWS = {'left': 90, 'back': 180, 'right': 270}; H, W = 240, 300; DROP = 50


def lab(a):
    a = a / 255.; a = np.where(a > .04045, ((a + .055) / 1.055) ** 2.4, a / 12.92) @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]]) / [.9505, 1, 1.089]
    f = np.where(a > .008856, np.cbrt(a), 7.787 * a + 16 / 116); return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def picture(f):
    """outline and colours, H high, in the middle of W"""
    im = Image.open(f).convert('RGBA'); im = im.crop(im.getchannel('A').point(lambda v: 255 * (v > 128)).getbbox()); w = min(W, max(1, round(im.width * H / im.height)))
    a = np.asarray(im.resize((w, H), Image.LANCZOS)); o = np.zeros((H, W, 4), np.uint8); x = (W - w) // 2; o[:, x:x + w] = a; return o[..., 3] > 128, o[..., :3].astype(float)


def outline(p, d):
    """the true model's outline from d degrees: 0 the front, 90 the person's left side"""
    a = np.radians(d); x = p[:, 0] * np.cos(a) - p[:, 2] * np.sin(a); y = p[:, 1]; k = (H - 1) / np.ptp(y); x = (x - (x.max() + x.min()) / 2) * k + W / 2; y = (y.max() - y) * k
    m = np.zeros((H, W), bool); ok = (x >= 0) & (x < W - 1); m[np.round(y[ok]).astype(int), np.round(x[ok]).astype(int)] = True; return ni.binary_fill_holes(ni.binary_closing(np.pad(m, 4), iterations=2))[4:-4, 4:-4]


def cover(a, b, reach=24):
    """the best share over sideways shifts, and that shift"""
    best = (0, 0)
    for s in range(-reach, reach + 1, 1):
        c = np.roll(b, s, 1); best = max(best, ((a & c).sum() / (a | c).sum(), s))
    return best


def one(job):
    root, models, who, src, arms = job; root = Path(root); p, f, _ = T.load(src, arms); p, _ = T.sample(p, f, 150000); shapes = {d: outline(p, d) for d in range(0, 360, 3)}; out = {}

    def angle(m, want):
        near = [d for d in shapes if abs((d - want + 180) % 360 - 180) <= 90]; best = max(near, key=lambda d: cover(m, shapes[d], 12)[0]); return (best - want + 180) % 360 - 180
    for m in models:
        for v, want in VIEWS.items():
            g = root / 'in' / f'{who}_{v}.png'; f = g if m == 'true' else root / 't4/out' / m / f'{who}_{v}.png'
            if not f.exists() or not g.exists(): continue
            (A, a), (B, b) = picture(g), picture(f); c, s = cover(A, B); B, b = np.roll(B, s, 1), np.roll(b, s, 1); both = ni.binary_erosion(A & B, iterations=2)
            out.setdefault(m, {})[v] = {'cover': round(100 * c, 1), 'colour': round(float(np.linalg.norm(lab(ni.gaussian_filter(a, (2, 2, 0)))[both] - lab(ni.gaussian_filter(b, (2, 2, 0)))[both], axis=1).mean()), 1), 'angle': angle(B, want),
                                       'head': round(100 * cover(A[:round(.13 * H)], B[:round(.13 * H)])[0], 1)}
    return who, out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('dir'); ap.add_argument('--models', default='true,qwen,qwen21,ideogram,qwen21_b,ideogram_b'); ap.add_argument('--truth'); a = ap.parse_args(); root = Path(a.dir)
    who = {w: (str(Path(T.SRC) / f'{n}.glb'), DROP) for w, (n, h) in T.WHO.items()} | ({w: (f, d) for w, (f, h, d) in json.loads(Path(a.truth).read_text()).items()} if a.truth else {})
    jobs = [(str(root), a.models.split(','), w, *x) for w, x in who.items() if (root / 'in' / f'{w}_left.png').exists() and Path(x[0]).exists()]; f = root / 'views_scores.json'; res = json.loads(f.read_text()) if f.exists() else {}
    with ProcessPoolExecutor(3) as ex:
        for w, r in ex.map(one, jobs):
            for m, x in r.items(): res.setdefault(m, {})[w] = x; print(f'{m:11} {w:7}', '   '.join(f'{v}: {s["cover"]:5.1f} %  colour {s["colour"]:4.1f}  {s["angle"]:+4} deg' for v, s in x.items()), flush=True)
    f.write_text(json.dumps(res, indent=1) + '\n')
