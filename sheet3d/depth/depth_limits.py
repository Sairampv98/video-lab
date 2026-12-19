# depth_limits.py BUILD_DIR FRONT_DEPTH.png [BACK_DEPTH.png] : turns depth pictures into depth limits for the build
# limit maps in the build dir for sculpta's hull(depth_front=..., depth_back=..., depth_range=...)
import sys, re, numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from texrender import load_tex
bd = sys.argv[1]; fd = sys.argv[2]; bk = sys.argv[3] if len(sys.argv) > 3 else None
src = open(bd + '/model.sculpta').read()
L = float(re.search(r'^L = ([0-9.]+)', src, re.M).group(1)); W = float(re.search(r'^W = ([0-9.]+)', src, re.M).group(1)); H = float(re.search(r'^H = ([0-9.]+)', src, re.M).group(1))
T, C, UV, img = load_tex(bd + '/model.glb')
P = np.concatenate([T.reshape(-1, 3), T.mean(1)])
lo, hi = -L / 2 - 0.05, L / 2 + 0.05   # depth_range
MAXCUT = 0.06 * H / 1.8                 # never cut in more than this
def one(dpath, mpath, front):
    m = np.asarray(Image.open(mpath).convert('L')) > 127
    fh, fw = m.shape
    u = P[:, 1] / W + 0.5
    if not front: u = 1 - u
    i = np.floor(u * fw).astype(int); j = np.floor((1 - P[:, 2] / H) * fh).astype(int)
    ok = (i >= 0) & (i < fw) & (j >= 0) & (j < fh)
    zb = np.full((fh, fw), -np.inf)
    np.maximum.at(zb, (j[ok], i[ok]), P[ok, 0] if front else -P[ok, 0])
    # fill the gaps between splatted points
    zf = Image.fromarray(np.where(np.isfinite(zb), zb, -9).astype(np.float32), 'F').filter(ImageFilter.MaxFilter(5))
    zb = np.array(zf, np.float32); zb[zb < -8] = np.nan
    d = np.asarray(Image.open(dpath), np.float32) / 65535
    d = np.asarray(Image.fromarray(d, 'F').resize((fw, fh)), np.float32)
    # stay away from the outline, where the surface turns sideways and depth is unreliable
    inner = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(int(fw * 0.03) | 1))) > 127
    sel = inner & np.isfinite(zb)
    x, y = d[sel], zb[sel]
    keep = np.ones(len(x), bool)
    for _ in range(5):
        A = np.stack([x[keep], np.ones(keep.sum())], 1); a, b = np.linalg.lstsq(A, y[keep], rcond=None)[0]
        r = np.abs(a * x + b - y); keep = r <= np.percentile(r, 75)
    pred = a * d + b
    cut = np.where(sel, zb - pred, 0)
    cut = gaussian_filter(cut.astype(np.float32), fw * 0.006)
    cut = np.clip(cut - 0.008, 0, MAXCUT)          # ignore small differences
    # fade the cut out toward the outline
    fade = gaussian_filter(inner.astype(np.float32), fw * 0.015)
    cut = cut * np.clip(fade * 2 - 1, 0, 1)
    # keep the side outline: where this spot is what makes the side picture's profile at its
    # height (within 1.5 cm of the side outline's front, or back, edge), don't cut it
    sm = np.asarray(Image.open(bd + '/left_mask.png').convert('L')) > 127
    sh, sw = sm.shape
    rows = np.clip(((np.arange(fh) + 0.5) / fh * sh).astype(int), 0, sh - 1)
    xs = (np.arange(sw) + 0.5) / sw * L - L / 2      # left view: picture right = -X? decided below
    edge = np.full(fh, np.nan)
    for jj in range(fh):
        r = np.nonzero(sm[rows[jj]])[0]
        if len(r):
            xa, xb = xs[r[0]], xs[r[-1]]
            # the left view looks at the model's left side: its picture right is -X (the back)
            front_x, back_x = -xa, -xb
            edge[jj] = front_x if front else -back_x
    prof = np.isfinite(edge)[:, None] & (zb > edge[:, None] - 0.015)
    cut = np.where(prof, 0, cut)
    cut = gaussian_filter(cut.astype(np.float32), fw * 0.01)
    lim = zb - cut                                   # in "toward the camera" units
    valid = sel & (cut > 0)
    xs = lim if front else -lim
    v = np.clip((xs - lo) / (hi - lo), 0, 1) * 65535
    v = np.nan_to_num(v).astype(np.uint32)
    rgba = np.zeros((fh, fw, 4), np.uint8); rgba[..., 0] = v >> 8; rgba[..., 1] = v & 255; rgba[..., 3] = np.where(valid, 255, 0)
    name = 'depth_front.png' if front else 'depth_back.png'
    Image.fromarray(rgba, 'RGBA').save(bd + '/' + name)
    print(f'{name}: fit residual {np.median(np.abs(cut[sel]))*1000:.1f} mm median cut, {valid[m].mean()*100:.0f}% of the view cut in, max {cut.max()*100:.1f} cm')
one(fd, bd + '/front_mask.png', True)
if bk: one(bk, bd + '/back_mask.png', False)
print(f'depth_range=({lo:.4f}, {hi:.4f})')
