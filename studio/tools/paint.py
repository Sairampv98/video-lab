"""Paint the background of a frame like a gouache background painting, and leave the characters clean (cloud batch 16,
docs/ANIME_FROM_CODE.md A2). CPU only: numpy and scipy.

A frame comes as two pictures: the beauty (the anime look, `--look anime`) and its mask (the same frame with `--extra "--pass
mask"`: characters and their ink white, everything else black). Where the mask is black the beauty is painted:
  1. A Kuwahara filter, the generalized kind with eight soft sectors round each pixel: for each sector the mean colour and how
     much the colour varies in it; the sectors that vary least count most. Flat parts become flat patches of colour with clean
     edges between them, and fine detail (texture, leaves, noise) goes, as in a brush painting.
  2. Pigment: a slow, seeded wobble in brightness and saturation, so a flat band is not one flat colour.
  3. Paper: a seeded paper grain over the painted part.
The paper and pigment are the same on every frame of a shot (screen-anchored; following the world as the camera moves is for later).
Where the mask is white the beauty stays exactly as it was; mask values in between blend the two.

    python -I tools/paint.py --beauty DIR --mask DIR --out DIR [--radius 8] [--paper 0.06] [--pigment 0.05] [--seed 7]
    (as a library) paint_frame(rgb_u8, mask_u8, radius=8, paper=0.06, pigment=0.05, seed=7) -> rgb_u8

--radius is in pixels of a 1080-high picture and scales with the picture's height. Frames in the folders pair up by sorted name.
"""
import argparse, sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import fft as sfft
from scipy import ndimage

SECTORS = 8
SHARPNESS = 8          # how strongly the calmest sectors win (q in the literature)


def sector_kernels(r):
    """Eight soft sector kernels of radius r, each normalized to sum 1."""
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float64)
    ang = np.arctan2(y, x)
    rad = np.exp(-(x * x + y * y) / (2 * (r / 2.0) ** 2)) * ((x * x + y * y) <= r * r + 0.5)
    ks = []
    for i in range(SECTORS):
        d = np.angle(np.exp(1j * (ang - 2 * np.pi * i / SECTORS)))
        w = np.exp(-d * d / (2 * (np.pi / SECTORS) ** 2)) * rad
        w[r, r] = rad[r, r]
        ks.append(w / w.sum())
    return ks


def kuwahara(img, r):
    """Generalized Kuwahara on a float image (h, w, 3) in 0..1, by FFT convolution."""
    h, w, _ = img.shape
    ks = sector_kernels(r)
    pad = r
    src = np.pad(img, ((pad, pad), (pad, pad), (0, 0)), mode='reflect')
    H, W = src.shape[:2]
    shape = (H + 2 * r, W + 2 * r)
    planes = [src[..., c] for c in range(3)] + [src[..., c] ** 2 for c in range(3)]
    F = [sfft.rfft2(p, s=shape, workers=-1) for p in planes]
    means, vars_ = [], []
    for k in ks:
        K = sfft.rfft2(k, s=shape, workers=-1)
        conv = [sfft.irfft2(f * K, s=shape, workers=-1)[2 * r:2 * r + h, 2 * r:2 * r + w] for f in F]
        means.append(np.stack(conv[:3], -1).astype(np.float32))
        vars_.append(np.clip(sum(conv[3 + c] - conv[c] ** 2 for c in range(3)) / 3.0, 0, None).astype(np.float32))
    calm = np.minimum.reduce(vars_) + 1e-4
    num = np.zeros((h, w, 3)); den = np.zeros((h, w))
    for mean, var in zip(means, vars_):
        wgt = (calm / (var + 1e-4)) ** (SHARPNESS / 2.0)   # the calmest sector weighs 1, the others less
        num += mean * wgt[..., None]; den += wgt
    return num / den[..., None]


def noise(h, w, seed, scale, octaves=4):
    """Seeded value noise in 0..1, `scale` px for the largest grain."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w)); amp = 1.0; tot = 0.0
    for o in range(octaves):
        s = max(2.0, scale / 2 ** o)
        gh, gw = int(np.ceil(h / s)) + 2, int(np.ceil(w / s)) + 2
        g = rng.random((gh, gw))
        z = ndimage.zoom(g, (s, s), order=1)[:h, :w]
        out += amp * z; tot += amp; amp *= 0.5
    out /= tot
    return (out - out.min()) / (np.ptp(out) + 1e-9)


def paint_frame(rgb, mask, radius=8, paper=0.06, pigment=0.05, seed=7):
    rgb = np.asarray(rgb)
    h, w = rgb.shape[:2]
    m = np.asarray(mask)
    m = (m[..., :3].mean(-1) if m.ndim == 3 else m).astype(np.float64) / 255.0
    r = max(2, int(round(radius * h / 1080.0)))
    img = rgb[..., :3].astype(np.float64) / 255.0
    p = kuwahara(img, r)
    if pigment:
        n = noise(h, w, seed, scale=h / 6.0, octaves=2) - 0.5
        lum = p.mean(-1, keepdims=True)
        p = lum + (p - lum) * (1.0 + 2.0 * pigment * n[..., None])     # saturation
        p = p * (1.0 + pigment * n[..., None])                          # value
    if paper:
        g = noise(h, w, seed + 1, scale=max(3.0, h / 180.0), octaves=3) - 0.5
        p = p * (1.0 + 2.0 * paper * g[..., None])
    p = np.clip(p, 0, 1)
    out = p * (1.0 - m[..., None]) + img * m[..., None]
    res = np.round(out * 255.0).astype(np.uint8)
    keep = m >= 1.0
    res[keep] = rgb[..., :3][keep]                                       # characters exactly as they were
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--beauty', required=True); ap.add_argument('--mask', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--radius', type=float, default=8); ap.add_argument('--paper', type=float, default=0.06)
    ap.add_argument('--pigment', type=float, default=0.05); ap.add_argument('--seed', type=int, default=7)
    a = ap.parse_args(argv)
    bs = sorted(Path(a.beauty).glob('*.png')); ms = sorted(Path(a.mask).glob('*.png'))
    if not bs or len(bs) != len(ms):
        print(f'PAINT: {len(bs)} beauty frames and {len(ms)} mask frames; they must pair up'); return 1
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for b, m in zip(bs, ms):
        res = paint_frame(np.asarray(Image.open(b).convert('RGB')), np.asarray(Image.open(m).convert('L')), a.radius, a.paper, a.pigment, a.seed)
        Image.fromarray(res).save(out / b.name)
    print(f'PAINT {len(bs)} frames -> {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
