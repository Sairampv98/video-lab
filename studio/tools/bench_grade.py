"""Benchmark the numpy grade (grade.py) against Natron on the e01-01 high-poly plate: speed, RAM, and how much of Natron's look it matches.

Needs the Natron frames already rendered (see METHODS.md "Join and finish" for the commands): the full comp (every frame, from the
round-3 render, which a fresh render reproduces bit for bit) and four cumulative variants rendered for this test:
    v1 grade only | v2 + bloom | v3 + overlay | v4 + vignette (= everything except grain and fade).
Frames sampled: 60, 84, ... 660 (26 frames, every 24th). The look is round3/e01-01/comp_look.json.

Metrics per frame, numpy output vs Natron output (both 8-bit display RGB):
  SSIM  luma, 11x11 gaussian window sigma 1.5 (Wang et al.), PSNR (dB, all channels), Delta E 2000 (CIE, D65, mean and 95th percentile).

Usage:
  python -I bench_grade.py --out D:/video-studio-out/join/bench [--sheet sheet.jpg]
"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grade as G   # noqa: E402

PLATE = 'D:/video-studio-out/round3/e01-01-hi/plate/frame%08d.png'
OVER = 'D:/video-studio-out/round3/e01-01/overlay/frame%05d.png'
FULL = 'D:/video-studio-out/round3/e01-01-hi/comp/comp%04d.png'
FRAMES = list(range(60, 661, 24))
ABL = [60, 180, 300, 420, 540, 660]


def load(p, mode='RGB'):
    return np.asarray(Image.open(p).convert(mode))


# ---------------------------------------------------------------------------- metrics
def ssim_luma(a, b):
    """Mean SSIM of the luma of two uint8 RGB images."""
    ya = (a.astype(np.float64) @ [0.2126, 0.7152, 0.0722]); yb = (b.astype(np.float64) @ [0.2126, 0.7152, 0.0722])
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    f = lambda x: gaussian_filter(x, 1.5, truncate=3.5)
    ma, mb = f(ya), f(yb)
    saa, sbb, sab = f(ya * ya) - ma * ma, f(yb * yb) - mb * mb, f(ya * yb) - ma * mb
    s = ((2 * ma * mb + c1) * (2 * sab + c2)) / ((ma * ma + mb * mb + c1) * (saa + sbb + c2))
    return float(s.mean())


def psnr(a, b):
    mse = float(((a.astype(np.float64) - b.astype(np.float64)) ** 2).mean())
    return 99.0 if mse == 0 else float(10 * np.log10(255.0 ** 2 / mse))


def srgb_to_lab(u8):
    x = u8.astype(np.float64) / 255.0
    lin = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
    xyz = lin @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 216 / 24389, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def delta_e2000(l1, l2):
    L1, a1, b1 = l1[..., 0], l1[..., 1], l1[..., 2]; L2, a2, b2 = l2[..., 0], l2[..., 1], l2[..., 2]
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2); Cb = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p = np.degrees(np.arctan2(b1, a1p)) % 360; h2p = np.degrees(np.arctan2(b2, a2p)) % 360
    dL, dC = L2 - L1, C2p - C1p
    dh = h2p - h1p; dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh)); dh = np.where(C1p * C2p == 0, 0, dh)
    dH = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh) / 2)
    Lb, Cpb = (L1 + L2) / 2, (C1p + C2p) / 2
    hs = h1p + h2p
    hb = np.where(C1p * C2p == 0, hs, np.where(np.abs(h1p - h2p) <= 180, hs / 2, np.where(hs < 360, (hs + 360) / 2, (hs - 360) / 2)))
    T = 1 - 0.17 * np.cos(np.radians(hb - 30)) + 0.24 * np.cos(np.radians(2 * hb)) + 0.32 * np.cos(np.radians(3 * hb + 6)) - 0.20 * np.cos(np.radians(4 * hb - 63))
    dth = 30 * np.exp(-(((hb - 275) / 25) ** 2))
    Rc = 2 * np.sqrt(Cpb ** 7 / (Cpb ** 7 + 25 ** 7))
    Sl = 1 + 0.015 * (Lb - 50) ** 2 / np.sqrt(20 + (Lb - 50) ** 2); Sc = 1 + 0.045 * Cpb; Sh = 1 + 0.015 * Cpb * T
    Rt = -np.sin(np.radians(2 * dth)) * Rc
    return np.sqrt((dL / Sl) ** 2 + (dC / Sc) ** 2 + (dH / Sh) ** 2 + Rt * (dC / Sc) * (dH / Sh))


def compare(a, b):
    de = delta_e2000(srgb_to_lab(a), srgb_to_lab(b))
    return {'ssim': ssim_luma(a, b), 'psnr_db': psnr(a, b), 'de2000_mean': float(de.mean()), 'de2000_p95': float(np.percentile(de, 95)),
            'mean_abs_err_8bit': float(np.abs(a.astype(np.int16) - b.astype(np.int16)).mean())}


def avg(rows):
    return {k: round(float(np.mean([r[k] for r in rows])), 4) for k in rows[0]}


# ---------------------------------------------------------------------------- the numpy side
def run_numpy(f, look, with_overlay, **kw):
    plate = load(PLATE % f)
    ov = None
    if with_overlay:
        ov = np.asarray(Image.open(OVER % f).convert('RGBA'), dtype=np.float32) / 255.0
    return G.to_u8(G.grade_frame(plate, look, f, ov, kw.get('fade', 1.0)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True); ap.add_argument('--sheet')
    a = ap.parse_args()
    B = Path(a.out)
    look_full = json.loads(Path(__file__).resolve().parents[1].joinpath('round3/e01-01/comp_look.json').read_text(encoding='utf-8'))
    base = {k: look_full[k] for k in ('grade_multiply', 'grade_gamma', 'bloom_size')}
    steps = {'v1 grade': (dict(base), False), 'v2 +bloom': (dict(base, bloom_mix=look_full['bloom_mix']), False),
             'v3 +overlay': (dict(base, bloom_mix=look_full['bloom_mix']), True),
             'v4 +vignette': (dict(base, bloom_mix=look_full['bloom_mix'], vignette=look_full['vignette']), True)}
    res = {'frames_sampled': FRAMES, 'look': look_full, 'per_effect': {}, 'full': {}, 'speed': {}}
    # per-effect ablation on the 6 frames (every variant exists for them)
    names = {'v1 grade': 'nat_v1', 'v2 +bloom': 'nat_v2', 'v3 +overlay': 'nat_v3', 'v4 +vignette': 'nat_v4'}
    for label, (look, ovl) in steps.items():
        rows = []
        for f in ABL:
            nat = load(B / names[label] / f'comp{f:04d}.png')
            rows.append(compare(run_numpy(f, look, ovl), nat))
        res['per_effect'][label] = avg(rows)
    # no-grain full chain on all sampled frames and the full look (grain + fade) on all sampled frames
    rows4, rows5, rows5_grainless_ref = [], [], []
    ok_overlay = lambda f: True
    for f in FRAMES:
        n4 = load(B / 'nat_v4' / f'comp{f:04d}.png'); n5 = load(FULL % f)
        l4 = steps['v4 +vignette'][0]
        rows4.append(compare(run_numpy(f, l4, True), n4))
        rows5.append(compare(run_numpy(f, look_full, True), n5))
        rows5_grainless_ref.append(compare(n4, n5))        # Natron without grain against Natron with grain: the ceiling a grain-less match can reach
    res['full']['no_grain_vs_natron_no_grain'] = avg(rows4)
    res['full']['with_grain_vs_natron_with_grain'] = avg(rows5)
    res['full']['natron_no_grain_vs_natron_with_grain (ceiling for any look without the exact grain)'] = avg(rows5_grainless_ref)
    res['full']['per_frame_with_grain'] = {str(f): {k: round(v, 3) for k, v in r.items()} for f, r in zip(FRAMES, rows5)}
    # numpy with the grain amplitude set to 0 against Natron WITH grain: does adding the (random) grain help or hurt the numbers?
    res['full']['no_grain_vs_natron_with_grain'] = avg([compare(run_numpy(f, steps['v4 +vignette'][0], True), load(FULL % f)) for f in FRAMES[:8]])

    # ---- speed and RAM of numpy: PNG read -> grade -> PNG write, as Natron does; plus the grade alone
    import psutil, os
    proc = psutil.Process(os.getpid())
    def timed(look, ovl, n=10):
        ts, ts_core = [], []
        for f in FRAMES[:n]:
            t0 = time.perf_counter(); plate = load(PLATE % f); ov = np.asarray(Image.open(OVER % f).convert('RGBA'), dtype=np.float32) / 255.0 if ovl else None
            t1 = time.perf_counter(); out = G.to_u8(G.grade_frame(plate, look, f, ov)); t2 = time.perf_counter()
            Image.fromarray(out).save(B / '_tmp_out.png', compress_level=1); t3 = time.perf_counter()
            ts.append(t3 - t0); ts_core.append(t2 - t1)
        return round(float(np.mean(ts)), 3), round(float(np.mean(ts_core)), 3)
    timed(look_full, True, 2)    # warm up caches (vignette table, grain)
    full_io, full_core = timed(look_full, True)
    res['speed']['numpy_full_look_s_per_frame_with_png_io'] = full_io
    res['speed']['numpy_full_look_s_per_frame_grade_only'] = full_core
    parts = {}
    plate = load(PLATE % 300); L = G.to_linear(plate)
    def t(fn, n=3):
        fn(); t0 = time.perf_counter()
        for _ in range(n): fn()
        return round((time.perf_counter() - t0) / n, 3)
    parts['png_read_1080p'] = t(lambda: load(PLATE % 300))
    parts['srgb_to_linear'] = t(lambda: G.to_linear(plate))
    parts['bloom'] = t(lambda: G.bloom_natron(L, 14.0, 0.12))
    parts['vignette'] = t(lambda: L * G.vignette_gain(1080, 1920, 0.06))
    parts['grain'] = t(lambda: G.grain_natron(L, 0.12, 5))
    parts['linear_to_srgb'] = t(lambda: G.to_display(L))
    parts['u8_and_png_write'] = t(lambda: Image.fromarray(G.to_u8(L)).save(B / '_tmp_out.png', compress_level=1))
    res['speed']['numpy_per_node_s'] = parts
    res['speed']['numpy_peak_ram_mb_this_process'] = round(proc.memory_info().peak_wset / 2 ** 20)
    # Natron numbers from the timings log (written by tools/measure.py during the benchmark)
    log = Path(__file__).resolve().parents[1] / 'catalogue' / 'timings.jsonl'
    nat = {}
    for line in log.read_text(encoding='utf-8').splitlines():
        try:
            j = json.loads(line)
        except Exception:
            continue
        if str(j.get('label', '')).startswith('bench-natron'):
            nat[j['label']] = {k: j.get(k) for k in ('wall_s', 's_per_frame', 'peak_tree_ram_mb', 'min_free_sys_gb')}
    res['speed']['natron_measured'] = nat
    (B / '_tmp_out.png').unlink(missing_ok=True)
    (B / 'bench_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: res[k] for k in ('per_effect', 'full', 'speed') if k != 'full'}, indent=1))
    print(json.dumps({k: v for k, v in res['full'].items() if k != 'per_frame_with_grain'}, indent=1))

    # ---- contact sheet: Natron | numpy | difference x8, six frames, plus the per-effect strip
    if a.sheet:
        W, H = 640, 360
        pick = [60, 180, 300, 420, 540, 660]
        sheet = Image.new('RGB', (W * 3, H * len(pick) + 30), (20, 20, 20))
        d = ImageDraw.Draw(sheet)
        for c, label in enumerate(('Natron (full look)', 'numpy grade.py (full look)', 'difference x8')):
            d.text((c * W + 8, 8), label, fill=(240, 240, 240))
        for r, f in enumerate(pick):
            n5 = load(FULL % f); m5 = run_numpy(f, look_full, True)
            diff = np.clip(np.abs(n5.astype(np.int16) - m5.astype(np.int16)) * 8, 0, 255).astype(np.uint8)
            for c, im in enumerate((n5, m5, diff)):
                sheet.paste(Image.fromarray(im).resize((W, H), Image.LANCZOS), (c * W, 30 + r * H))
            d.text((6, 34 + r * H), f'frame {f}', fill=(255, 220, 80))
        sheet.save(a.sheet, quality=88)
        print('sheet', a.sheet)


if __name__ == '__main__':
    main()
