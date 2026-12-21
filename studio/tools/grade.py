"""Colour grade and finish in numpy: LUT curve, grade, bloom, split-tone, vignette, grain, chroma, gate weave, fade. CPU only.

Ported from the owner's earlier engine (D:/Generate_Videos/scripts/studio/fx.py:62-300: build_lut, apply_lut, saturate, split_tone,
bloom, vignette_mask, grain_bank/add_grain, gate_weave, chroma_aberration) and fitted to the Natron comp graph the studio already
uses (catalogue/flagship/natron_graph.py), so the same look file drives both. tools/bench_grade.py measures the match.

What the fit found about Natron (measured on the e01-01 high-poly plate, see METHODS.md "Join and finish"):
  * Natron works in LINEAR light: a PNG is converted sRGB -> linear on read and back on write, so a Grade multiply of 1.035 is a
    multiply in linear light. This file does the same for the Natron-style keys (space = "linear", the default).
  * CImgBloom (bloom_size, bloom_mix) is not a screened glow: it mixes the picture toward a multi-scale blur of itself. Fitted below.
  * Radial vignette: a measured profile (table VIGNETTE_E), applied in linear light.
  * SeGrain: zero-mean noise added in linear light, independent per channel, correlation about 0.5 at one pixel. Fitted statistically;
    a random texture can match its statistics but never its exact pixels.

Look file (JSON, every key optional):
  Natron-compatible : grade_multiply [r,g,b,a], grade_gamma [r,g,b,a], grade_black [r,g,b,a], grade_white [r,g,b,a],
                      bloom_size, bloom_mix, vignette (0..1 darkening at the corners), lens_k1, grain (1.0 = SeGrain default x 1)
  From the old engine: curve, contrast, gamma, lift, tint [r,g,b] (a tone LUT, in display space), saturation, split_tone {shadows, highlights,
                      amount}, glow {threshold, radius, strength} (screened highlight glow), chroma (lateral aberration), weave {dx, dy}
  fade : [[frame, multiply], ...] piecewise linear in time (video mode only)
  space: "linear" (default) or "display" for the Natron-style keys

Usage:
  python -I grade.py in.mkv look.json out.mkv [--crf 12 | --lossless] [--first 0 --last N] [--jobs N] [--draft]   # video through ffmpeg pipes
  --draft copies the picture through ungraded, for quick checks of edits; --jobs sets how many frames are graded at once.
  (as a library) grade_frame(rgb_float_or_u8, look, frame=0, overlay=None) -> float32 display RGB 0..1
"""
import argparse, json, subprocess as sp, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
_S2L = None
_L2S = None
# vignette: fraction of the corner darkening reached at radius r (r = 1 on the ellipse of 1120 x 800 px at 1080p), measured from Natron
VIGNETTE_R = np.array([0.0, 0.05, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95, 1.05, 1.5], dtype=np.float32)
VIGNETTE_E = np.array([0.0, 0.0, 0.057, 0.172, 0.287, 0.428, 0.572, 0.737, 0.85, 0.913, 0.995, 1.0, 1.0], dtype=np.float32)
# SeGrain fitted: per-channel std in linear light at grain=0.12 (R, G, B), and the blur that gives 0.5 correlation at one pixel
GRAIN_STD_AT_012 = np.array([0.0080, 0.0073, 0.0111], dtype=np.float32)
GRAIN_KERNEL = (0.18, 0.64)      # outer, centre weights of the 3-tap smoothing: lag-1 correlation 0.49, lag-2 0.07
# CImgBloom fitted: mix toward the mean of blurs at these multiples of bloom_size
BLOOM_SCALES = (0.25, 0.5, 1.0, 2.0, 4.0)
BLOOM_GAIN = 1.0


# ---------------------------------------------------------------------------- colour space
def _tables():
    global _S2L, _L2S
    if _S2L is None:
        x = np.arange(256, dtype=np.float32) / 255.0
        _S2L = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(np.float32)
        y = np.linspace(0, 1, 16385, dtype=np.float32)
        _L2S = np.where(y <= 0.0031308, y * 12.92, 1.055 * np.power(y, 1 / 2.4) - 0.055).astype(np.float32)
    return _S2L, _L2S


def to_linear(x):
    """uint8 -> linear float32 by table; float -> exact formula."""
    s2l, _ = _tables()
    if x.dtype == np.uint8:
        return s2l[x]
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(np.float32)


def to_display(x):
    _, l2s = _tables()
    idx = (np.clip(x, 0.0, 1.0) * 16384.0 + 0.5).astype(np.int32)
    return l2s[idx]


def luma(a):
    return (a[..., 0] * LUMA[0] + a[..., 1] * LUMA[1] + a[..., 2] * LUMA[2])[..., None]


# ---------------------------------------------------------------------------- blur (fast for large radii)
def blur(a, sigma):
    """Gaussian blur of (h,w,3) float32. Large sigmas run on a block-averaged copy and are scaled back up."""
    if sigma < 0.3:
        return a
    f = 1 if sigma < 2.5 else 2 if sigma < 6 else 4 if sigma < 14 else 8
    h, w = a.shape[:2]
    if f == 1:
        return gaussian_filter(a, (sigma, sigma, 0), mode='nearest')
    ph, pw = (-h) % f, (-w) % f
    p = np.pad(a, ((0, ph), (0, pw), (0, 0)), mode='edge') if (ph or pw) else a
    small = p.reshape(p.shape[0] // f, f, p.shape[1] // f, f, 3).mean(axis=(1, 3))
    small = gaussian_filter(small, (sigma / f, sigma / f, 0), mode='nearest')
    out = np.empty((p.shape[0], p.shape[1], 3), dtype=np.float32)
    for c in range(3):
        im = Image.fromarray(np.ascontiguousarray(small[..., c]), mode='F')
        out[..., c] = np.asarray(im.resize((p.shape[1], p.shape[0]), Image.BILINEAR), dtype=np.float32)
    return out[:h, :w]


# ---------------------------------------------------------------------------- the old engine's pieces (display space)
def build_lut(look):
    """256-entry tone curve: filmic S-curve, contrast, gamma, lift, tint (fx.py:62)."""
    curve = float(look.get('curve', 0.0)); contrast = float(look.get('contrast', 1.0))
    gamma = max(0.05, float(look.get('gamma', 1.0))); lift = min(0.4, max(0.0, float(look.get('lift', 0.0))))
    x = np.linspace(0.0, 1.0, 256, dtype=np.float32)
    y = x * (1.0 - curve) + (x * x * (3.0 - 2.0 * x)) * curve
    y = np.clip(0.5 + (y - 0.5) * contrast, 0.0, 1.0) ** (1.0 / gamma)
    y = y * (1.0 - lift) + lift
    lut = np.stack([y, y, y], axis=1)
    if look.get('tint'):
        lut = lut * np.array(look['tint'], dtype=np.float32).reshape(1, 3)
    return np.clip(lut, 0, 1).astype(np.float32)


def apply_lut(a, lut):
    idx = (np.clip(a, 0, 1) * 255.0 + 0.5).astype(np.uint8)
    out = np.empty_like(a)
    for c in range(3):
        out[..., c] = lut[:, c][idx[..., c]]
    return out


def saturate(a, amount):
    if abs(amount - 1.0) < 1e-3:
        return a
    g = luma(a)
    return np.clip(g + (a - g) * amount, 0.0, 1.0)


def _hex(c, default):
    if c is None:
        return np.array(default, dtype=np.float32)
    s = c.lstrip('#')
    return np.array([int(s[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def split_tone(a, shadows=None, highlights=None, amount=0.0):
    """Cool the shadows and warm the highlights (fx.py:109)."""
    if amount <= 0:
        return a
    g = luma(a)
    if shadows:
        a = a + _hex(shadows, (0.0, 0.10, 0.16)).reshape(1, 1, 3) * (1.0 - g) ** 2.2 * amount
    if highlights:
        a = a + _hex(highlights, (0.24, 0.11, 0.03)).reshape(1, 1, 3) * g ** 2.2 * amount
    return np.clip(a, 0.0, 1.0)


def glow(a, threshold=0.68, radius=26, strength=0.35):
    """Screen-blend a blurred copy of the highlights back on (fx.py:129 bloom)."""
    if strength <= 0:
        return a
    gate = np.clip((luma(a) - threshold) / max(1e-3, 1.0 - threshold), 0.0, 1.0)
    return np.clip(a + blur(a * gate, max(1.0, radius / 4.0) * 4) * strength, 0.0, 1.0)


def chroma_aberration(a, amount=0.0018):
    """Lateral CA: red pushed out, blue pulled in (fx.py:286), by scaling the channels about the centre."""
    if abs(amount) < 1e-5:
        return a
    h, w = a.shape[:2]
    out = a.copy()
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for ch, s in ((0, 1.0 + amount), (2, 1.0 - amount)):
        out[..., ch] = map_coordinates(a[..., ch], [(yy - h / 2) / s + h / 2, (xx - w / 2) / s + w / 2], order=1, mode='nearest')
    return out


def gate_weave(a, dx=0.0, dy=0.0):
    if abs(dx) < 0.5 and abs(dy) < 0.5:
        return a
    return np.roll(np.roll(a, int(round(dy)), axis=0), int(round(dx)), axis=1)


# ---------------------------------------------------------------------------- the Natron-fitted pieces (linear light)
def bloom_natron(L, size, mix):
    """Mix toward a multi-scale blur of the picture: L + mix * (mean_k blur(L, size * s_k) - L).
    The blurs run on a 4x block-averaged copy (all of them are wide), so this costs about 40 ms at 1080p instead of 460 ms."""
    if mix <= 0:
        return L
    h, w = L.shape[:2]
    f = 4
    ph, pw = (-h) % f, (-w) % f
    p = np.pad(L, ((0, ph), (0, pw), (0, 0)), mode='edge') if (ph or pw) else L
    small = p.reshape(p.shape[0] // f, f, p.shape[1] // f, f, 3).mean(axis=(1, 3))
    g = sum(gaussian_filter(small, (size * s / f, size * s / f, 0), mode='nearest') for s in BLOOM_SCALES) / len(BLOOM_SCALES)
    big = np.empty((p.shape[0], p.shape[1], 3), dtype=np.float32)
    for c in range(3):
        big[..., c] = np.asarray(Image.fromarray(np.ascontiguousarray(g[..., c]), mode='F').resize((p.shape[1], p.shape[0]), Image.BILINEAR), dtype=np.float32)
    return L + (mix * BLOOM_GAIN) * (big[:h, :w] - L)


_VIG_CACHE = {}


def vignette_gain(h, w, amount):
    key = (h, w, round(amount, 5))
    if key not in _VIG_CACHE:
        yy = (np.arange(h, dtype=np.float32) - h / 2.0 + 0.5) / (h * 800.0 / 1080.0)
        xx = (np.arange(w, dtype=np.float32) - w / 2.0 + 0.5) / (w * 1120.0 / 1920.0)
        r = np.sqrt(xx[None, :] ** 2 + yy[:, None] ** 2)
        e = np.interp(r, VIGNETTE_R, VIGNETTE_E).astype(np.float32)
        _VIG_CACHE.clear()
        _VIG_CACHE[key] = (1.0 - amount * e)[..., None].astype(np.float32)
    return _VIG_CACHE[key]


GRAIN_TILE = 1024
_GRAIN_BANK = []


def _grain_bank():
    """Four wrapped 1024 x 1024 tiles of the fitted noise, made once. A frame takes one tile at a random offset and flip,
    which is about 4x faster than drawing 6 million fresh normals per frame and looks the same (the noise has no pattern to repeat)."""
    if not _GRAIN_BANK:
        rng = np.random.default_rng(20261221)
        k0, k1 = np.float32(GRAIN_KERNEL[1]), np.float32(GRAIN_KERNEL[0])
        for _ in range(4):
            n = rng.standard_normal((GRAIN_TILE, GRAIN_TILE, 3), dtype=np.float32)
            t = n * k0 + (np.roll(n, 1, 1) + np.roll(n, -1, 1)) * k1          # wrapped, so the tile has no seam
            u = t * k0 + (np.roll(t, 1, 0) + np.roll(t, -1, 0)) * k1
            u /= max(1e-6, float(u.std()))
            _GRAIN_BANK.append(u.astype(np.float32))
    return _GRAIN_BANK


def grain_natron(L, amount, seed):
    """Zero-mean noise added in linear light, independent per channel, slightly soft (fitted to SeGrain: correlation 0.5 at one pixel, 0.07 at two)."""
    if amount <= 0:
        return L
    rng = np.random.default_rng(int(seed) & 0x7FFFFFFF)
    h, w = L.shape[:2]
    bank = _grain_bank()
    tile = bank[int(rng.integers(len(bank)))]
    if rng.integers(2):
        tile = tile[::-1]
    rows = (np.arange(h) + int(rng.integers(GRAIN_TILE))) % GRAIN_TILE
    cols = (np.arange(w) + int(rng.integers(GRAIN_TILE))) % GRAIN_TILE
    u = tile[rows][:, cols]
    return L + u * (GRAIN_STD_AT_012 * (amount / 0.12)).reshape(1, 1, 3)


def lens_barrel(a, k1):
    """Simple radial distortion r' = r (1 + k1 r^2), r measured from the centre in half-diagonals (approximation of Natron's Nuke model)."""
    if abs(k1) < 1e-6:
        return a
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy, nrm = w / 2.0, h / 2.0, float(np.hypot(w, h) / 2.0)
    dx, dy = (xx - cx) / nrm, (yy - cy) / nrm
    k = 1.0 + k1 * (dx * dx + dy * dy)
    return np.stack([map_coordinates(a[..., c], [dy * k * nrm + cy, dx * k * nrm + cx], order=1, mode='nearest') for c in range(3)], -1)


# ---------------------------------------------------------------------------- the stage
def _vec(look, key, default):
    v = look.get(key)
    return np.array(v[:3] if v else default, dtype=np.float32).reshape(1, 1, 3)


def grade_frame(img, look, frame=0, overlay=None, fade=1.0):
    """img: uint8 or float (h,w,3) display RGB. overlay: float (h,w,4) display RGBA, straight alpha (or None). -> float32 display RGB 0..1."""
    linear = look.get('space', 'linear') == 'linear'
    a = img.astype(np.float32) / 255.0 if img.dtype == np.uint8 else img.astype(np.float32)
    # old-engine pieces that live in display space
    if any(k in look for k in ('curve', 'contrast', 'gamma', 'lift', 'tint')):
        a = apply_lut(a, build_lut(look))
    if 'saturation' in look:
        a = saturate(a, float(look['saturation']))
    st = look.get('split_tone')
    if st:
        a = split_tone(a, st.get('shadows'), st.get('highlights'), float(st.get('amount', 0.0)))
    # Natron-style graph
    natron = any(k in look for k in ('grade_multiply', 'grade_gamma', 'grade_black', 'grade_white', 'bloom_mix', 'vignette', 'grain', 'lens_k1')) \
        or overlay is not None or fade != 1.0
    if natron:
        display_steps = any(k in look for k in ('curve', 'contrast', 'gamma', 'lift', 'tint', 'saturation', 'split_tone'))
        if linear:
            L = to_linear(img) if (img.dtype == np.uint8 and not display_steps) else to_linear(a)   # uint8 input uses the 256-entry table
        else:
            L = a
        mult = _vec(look, 'grade_multiply', (1, 1, 1)); gam = _vec(look, 'grade_gamma', (1, 1, 1))
        blk = _vec(look, 'grade_black', (0, 0, 0)); wht = _vec(look, 'grade_white', (1, 1, 1))
        if look.get('grade_black') or look.get('grade_white'):
            L = (L - blk) / np.maximum(wht - blk, 1e-6)
        L = L * mult
        if np.any(gam != 1.0):
            L = np.power(np.maximum(L, 0.0), 1.0 / gam)
        if look.get('bloom_mix', 0) > 0:
            L = bloom_natron(L, float(look.get('bloom_size', 14)), float(look['bloom_mix']))
        if overlay is not None:
            ov = overlay[..., :3]
            ov = to_linear(ov) if linear else ov
            al = overlay[..., 3:4]
            L = ov * al + L * (1.0 - al)
        if look.get('vignette', 0) > 0:
            L = L * vignette_gain(L.shape[0], L.shape[1], float(look['vignette']))
        if look.get('lens_k1'):
            L = lens_barrel(L, float(look['lens_k1']))
        if look.get('grain', 0) > 0:
            L = grain_natron(L, float(look['grain']), frame)
        if fade != 1.0:
            L = L * fade
        a = to_display(L) if linear else np.clip(L, 0.0, 1.0)
    g = look.get('glow')
    if g:
        a = glow(a, float(g.get('threshold', 0.68)), float(g.get('radius', 26)), float(g.get('strength', 0.35)))
    if look.get('chroma'):
        a = chroma_aberration(a, float(look['chroma']))
    wv = look.get('weave')
    if wv:
        a = gate_weave(a, float(wv.get('dx', 0)) * np.sin(frame * 0.7), float(wv.get('dy', 0)) * np.cos(frame * 1.3))
    return np.clip(a, 0.0, 1.0)


def fade_at(look, frame):
    pts = look.get('fade')
    if not pts:
        return 1.0
    fr = [p[0] for p in pts]; val = [p[1] for p in pts]
    return float(np.interp(frame, fr, val))


def to_u8(a):
    return np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8)


_LOOK = None


def _pool_init(look):
    global _LOOK
    _LOOK = look


def _pool_frame(job):
    i, h, w, buf = job
    fr = np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    return to_u8(grade_frame(fr, _LOOK, i, None, fade_at(_LOOK, i))).tobytes()


def default_jobs():
    """Frames graded side by side: one per core, leaving one core for ffmpeg, at most 4 (each worker holds about 150 MB at 1080p)."""
    import os
    return max(1, min(4, (os.cpu_count() or 2) - 1))


def grade_video(src, look, dst, size=None, lossless=False, crf=12, first=0, last=None, log=print, jobs=None):
    """Decode src with ffmpeg, grade every frame (several at once), encode to dst (FFV1 if lossless else x264 crf)."""
    pr = json.loads(sp.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate,nb_frames',
                            '-of', 'json', str(src)], capture_output=True, text=True).stdout)['streams'][0]
    w, h = size or (pr['width'], pr['height'])
    num, den = (int(x) for x in pr['r_frame_rate'].split('/'))
    jobs = jobs or default_jobs()
    dec = sp.Popen(['ffmpeg', '-hide_banner', '-v', 'error', '-i', str(src), '-fps_mode', 'passthrough', '-vf', f'scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                   stdout=sp.PIPE, stdin=sp.DEVNULL, bufsize=w * h * 3 * 2)
    codec = ['-c:v', 'ffv1', '-level', '3', '-g', '1', '-slicecrc', '1'] if lossless else ['-c:v', 'libx264', '-crf', str(crf), '-preset', 'medium']
    enc = sp.Popen(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', f'{num}/{den}', '-i', '-',
                    '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', *codec, '-pix_fmt', 'yuv420p', '-colorspace', 'bt709',
                    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-an', str(dst)], stdin=sp.PIPE)
    nb, t0, i, done = w * h * 3, time.time(), 0, 0
    pool = None
    if jobs > 1:
        import multiprocessing as mp
        pool = mp.get_context('spawn').Pool(jobs, _pool_init, (look,))
    else:
        _pool_init(look)
    batch_n = jobs * 3                    # read a few frames ahead only, so memory stays small however long the video is
    try:
        ended = False
        while not ended:
            batch = []
            while len(batch) < batch_n:
                if last is not None and i > last:
                    ended = True
                    break
                buf = dec.stdout.read(nb)
                if len(buf) < nb:
                    ended = True
                    break
                if i >= first and (last is None or i <= last):
                    batch.append((i, h, w, buf))
                i += 1
            outs = pool.map(_pool_frame, batch) if pool else [_pool_frame(b) for b in batch]
            for o in outs:
                enc.stdin.write(o)
            done += len(outs)
            if outs and done % (batch_n * 10) < batch_n:
                log(f'  {i} frames read, {done} graded, {(time.time() - t0) / max(1, done):.3f} s/frame ({jobs} at once)')
    finally:
        if pool:
            pool.close(); pool.join()
    enc.stdin.close(); enc.wait()
    dec.kill(); dec.wait()
    return {'frames': done, 'wall_s': round(time.time() - t0, 2), 's_per_frame': round((time.time() - t0) / max(1, done), 4), 'jobs': jobs}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('src'); ap.add_argument('look'); ap.add_argument('dst')
    ap.add_argument('--lossless', action='store_true'); ap.add_argument('--crf', type=int, default=12)
    ap.add_argument('--first', type=int, default=0); ap.add_argument('--last', type=int)
    ap.add_argument('--jobs', type=int, default=0, help='frames graded at once (default: cores - 1, at most 4; 1 = one at a time)')
    ap.add_argument('--draft', action='store_true', help='skip the grade: copy the picture through unchanged (fast, for checking edits)')
    a = ap.parse_args()
    if a.draft:
        codec = ['-c:v', 'ffv1', '-level', '3', '-g', '1'] if a.lossless else ['-c:v', 'libx264', '-crf', str(a.crf), '-preset', 'veryfast']
        sp.run(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-i', a.src, '-map', '0:v:0', *codec, '-an', a.dst], check=True)
        print(f'draft: copied {a.src} -> {a.dst} without grading (run again without --draft, or without the job\'s draft mode, for the look)')
        sys.exit(0)
    look = json.loads(Path(a.look).read_text(encoding='utf-8'))
    r = grade_video(a.src, look, a.dst, None, a.lossless, a.crf, a.first, a.last, jobs=a.jobs or None)
    print(f'graded {r["frames"]} frames in {r["wall_s"]} s ({r["s_per_frame"]} s/frame) -> {a.dst}')
