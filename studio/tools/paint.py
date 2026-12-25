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

For action (cloud batch 20, A6):
  smear   the painted background smeared along a direction (--smear DX,DY, the way the background streams past, length
          --smear-px at 1080p) or out from the middle (--smear radial, a dash toward the camera); the characters stay sharp.
  impact  on the frames listed by --impact-frames (counted from 0 in the folder) the whole picture becomes two colours: ink
          and one flat colour (--impact-colour), the character a solid ink shape: the "impact frame" of a hit or a landing.

    python -I tools/paint.py --beauty DIR --mask DIR --out DIR [--radius 8] [--paper 0.06] [--pigment 0.05] [--seed 7]
                             [--smear DX,DY | --smear radial] [--smear-px 40] [--impact-frames 12,13] [--impact-colour #f2e6d0]
    (as a library) paint_frame(rgb_u8, mask_u8, radius=8, paper=0.06, pigment=0.05, seed=7, smear=None, smear_px=40) -> rgb_u8
                   impact_frame(rgb_u8, mask_u8, colour=(242, 230, 208), ink=(24, 18, 18)) -> rgb_u8

--radius is in pixels of a 1080-high picture and scales with the picture's height. Frames in the folders pair up by sorted name.
"""
import argparse, math, sys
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


SMEAR_TAPS = 16


def smear_along(img, dx, dy, length):
    """a trailing smear: the mean of the picture shifted back along (dx, dy) by 0..length pixels"""
    n = math.hypot(dx, dy) or 1.0
    ux, uy = dx / n, dy / n
    acc = np.zeros_like(img)
    for k in range(SMEAR_TAPS):
        d = length * k / (SMEAR_TAPS - 1)
        acc += ndimage.shift(img, (-uy * d, -ux * d, 0), order=1, mode='nearest')
    return acc / SMEAR_TAPS


def smear_radial(img, amount):
    """a zoom smear out from the middle: the mean of the picture scaled by 1 .. 1 - amount about its centre"""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    cy, cx = (h - 1) / 2.0, (w - 1) / 2.0
    acc = np.zeros_like(img)
    for k in range(SMEAR_TAPS):
        s = 1.0 - amount * k / (SMEAR_TAPS - 1)
        coords = [cy + (yy - cy) * s, cx + (xx - cx) * s]
        for c in range(img.shape[2]):
            acc[..., c] += ndimage.map_coordinates(img[..., c], coords, order=1, mode='nearest')
    return acc / SMEAR_TAPS


def impact_frame(rgb, mask, colour=(242, 230, 208), ink=(24, 18, 18)):
    """two colours only: ink where the picture is dark and wherever the characters are, the flat colour everywhere else"""
    rgb = np.asarray(rgb)[..., :3]
    m = np.asarray(mask)
    m = (m[..., :3].mean(-1) if m.ndim == 3 else m) > 127
    luma = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    dark = luma < np.percentile(luma[~m], 30) if (~m).any() else np.zeros_like(m)
    out = np.empty_like(rgb)
    out[:] = np.array(colour, np.uint8)
    out[dark | m] = np.array(ink, np.uint8)
    return out


def hex_rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def paint_frame(rgb, mask, radius=8, paper=0.06, pigment=0.05, seed=7, smear=None, smear_px=40):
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
    if smear is not None:
        # fill the characters' place with the background round it first, so the smear streams background only and no
        # character colour bleeds into it
        keep = 1.0 - m
        sig = max(4.0, smear_px * h / 1080.0)
        near = ndimage.gaussian_filter(p * keep[..., None], (sig, sig, 0)) / (ndimage.gaussian_filter(keep, sig)[..., None] + 1e-6)
        p = p * keep[..., None] + near * m[..., None]
        if smear == 'radial':
            p = smear_radial(p, smear_px / 1080.0 * 2.0)
        else:
            p = smear_along(p, smear[0], smear[1], smear_px * h / 1080.0)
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
    ap.add_argument('--smear', default=None, help='DX,DY (the way the background streams) or radial')
    ap.add_argument('--smear-px', type=float, default=40); ap.add_argument('--impact-frames', default='')
    ap.add_argument('--impact-colour', default='#f2e6d0')
    a = ap.parse_args(argv)
    smear = None if not a.smear else 'radial' if a.smear == 'radial' else tuple(float(v) for v in a.smear.split(','))
    impacts = {int(v) for v in a.impact_frames.split(',') if v.strip()}
    bs = sorted(Path(a.beauty).glob('*.png')); ms = sorted(Path(a.mask).glob('*.png'))
    if not bs or len(bs) != len(ms):
        print(f'PAINT: {len(bs)} beauty frames and {len(ms)} mask frames; they must pair up'); return 1
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for i, (b, m) in enumerate(zip(bs, ms)):
        rgb, mk = np.asarray(Image.open(b).convert('RGB')), np.asarray(Image.open(m).convert('L'))
        if i in impacts:
            res = impact_frame(rgb, mk, hex_rgb(a.impact_colour))
        else:
            res = paint_frame(rgb, mk, a.radius, a.paper, a.pigment, a.seed, smear, a.smear_px)
        Image.fromarray(res).save(out / b.name)
    print(f'PAINT {len(bs)} frames -> {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
