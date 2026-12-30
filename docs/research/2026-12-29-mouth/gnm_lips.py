"""Batch 74 on a real face: tools/mouth.py's curves on GNM's OpenXR head (Apache-2.0, not in video-lab), with ARKit's 52 made from
its 68 shapes by the table of gen3d/adapters/gnm_fit.py. Measures the lips themselves, not the numbers: the gap between upper
and lower lip within 6 mm of the middle (0.5 mm at rest), at the middle of every m, b, p and every a; and draws the strip.

    python -I gnm_lips.py GNM_OPENXR_HEAD.npz SCENE.phonemes.json SCENE.wav --out DIR [--from 0 --frames 60 --fps 24]

Shut: gap under 1.5 mm. Open: gap over 5 mm (jawOpen 0.3 alone gives 7.6 mm). gnmlite.py is the numpy renderer of the GNM research.
"""
import argparse, json, sys
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[2] / 'studio'
sys.path[:0] = [str(HERE), str(STUDIO / 'tools'), str(STUDIO / 'gen3d' / 'adapters')]
import gnmlite as G  # noqa: E402
import mouth as M  # noqa: E402
from gnm_fit import ARKIT as TABLE  # noqa: E402

SHUT_MM, OPEN_MM = 1.5, 5.0
ASCII = dict(zip('æɑɪʌəɚɹɾðθʃʒŋɡɔʊɛɜɐ', 'ae aa I V @ @r r t dh th sh zh ng g O U E 3 6'.split()))


def head(path):
    S = G.Shape(path)
    unit = np.zeros((len(M.ARKIT), *S.T.shape))
    for k, name in enumerate(M.ARKIT):
        for x in TABLE.get(name, []):
            unit[k] += S.E[S.exn.index(x)]
    return S, unit


def lip_gap(S, V):
    up, lo = S.groups['upper_lip'] > .5, S.groups['lower_lip'] > .5
    mid = np.abs(V[:, 0]) < .006
    return float(cKDTree(V[up & mid]).query(V[lo & mid])[0].min())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('npz')
    ap.add_argument('phonemes')
    ap.add_argument('wav')
    ap.add_argument('--out', required=True)
    ap.add_argument('--start', type=float, default=None)
    ap.add_argument('--frames', type=int, default=60)
    ap.add_argument('--fps', type=float, default=24)
    ap.add_argument('--video', type=float, default=0, help='also a video of this many seconds from --start, with its sound')
    o = ap.parse_args()
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    S, unit = head(o.npz)
    sounds = M.read(o.phonemes)
    T, W = M.curves(sounds)
    face = lambda w: S.T + np.tensordot(w, unit, 1)
    at = lambda t: W[np.argmin(np.abs(T - t))]
    res = {'mbp': [], 'a': []}
    for p, s, e in sounds:
        if p in ('m', 'b', 'p'):
            res['mbp'].append(lip_gap(S, face(at((s + e) / 2))) * 1000)
        elif p[:1] in 'aɑæ':
            res['a'].append(lip_gap(S, face(at((s + e) / 2))) * 1000)
    mbp, a = np.array(res['mbp']), np.array(res['a'])
    rest = lip_gap(S, S.T) * 1000
    rep = dict(rest_gap_mm=round(rest, 2), mbp=len(mbp), mbp_shut=int((mbp < SHUT_MM).sum()), mbp_gap_mm_max=round(float(mbp.max()), 2),
               a=len(a), a_open=int((a > OPEN_MM).sum()), a_gap_mm_median=round(float(np.median(a)), 2))
    print(json.dumps(rep))
    (out / 'gnm_lips.json').write_text(json.dumps(rep, indent=1))
    # the strip: 60 pictures of the mouth beside the sound and its sounds
    start = o.start if o.start is not None else sounds[0][1] - .1
    ts = start + np.arange(o.frames) / o.fps
    mouth = (S.groups['upper_lip_region'] + S.groups['lower_lip_region'] + S.groups['chin_region'] + S.groups['nose_region']) > .5
    near = S.groups['upper_lip'] + S.groups['lower_lip'] + S.groups['teeth'] + S.groups['tongue']
    hide = ~(mouth | (near > .5))[S.tris].any(1)
    c = S.T[(S.groups['upper_lip'] + S.groups['lower_lip']) > .5].mean(0)
    col = S.colours()
    size, cols = 160, 12
    rows = (o.frames + cols - 1) // cols
    sheet = Image.new('RGB', (size * cols, size * rows + 120), (255, 255, 255))
    for i, t in enumerate(ts):
        im, _, _ = G.render(face(at(t)), S.tris, col, size=size, fit=(c, .035), hide=hide)
        d = ImageDraw.Draw(im)
        sound = next((p for p, s, e in sounds if s <= t < e), '')
        d.text((4, 2), f'{t:.2f} {ASCII.get(sound, sound)}', fill=(0, 0, 0))
        sheet.paste(im, ((i % cols) * size, (i // cols) * size))
    a_, sr = sf.read(o.wav)
    a_ = a_ if a_.ndim == 1 else a_.mean(1)
    seg = a_[int(ts[0] * sr):int((ts[-1] + 1 / o.fps) * sr)]
    d = ImageDraw.Draw(sheet)
    y0, w = size * rows + 10, size * cols
    env = np.abs(seg[:len(seg) // w * w].reshape(w, -1)).max(1)
    for x, v in enumerate(env):
        d.line([(x, y0 + 50 - v * 50 / max(env.max(), 1e-9)), (x, y0 + 50 + v * 50 / max(env.max(), 1e-9))], fill=(60, 60, 160))
    span = ts[-1] + 1 / o.fps - ts[0]
    for p, s, e in sounds:
        if s >= ts[0] and s < ts[-1]:
            x = (s - ts[0]) / span * w
            d.line([(x, y0), (x, y0 + 100)], fill=(200, 200, 200))
            d.text((x + 2, y0 + 88 if M.kind(p) not in ('shut', 'teeth') else y0), ASCII.get(p, p), fill=(200, 0, 0) if M.kind(p) == 'shut' else (0, 0, 0))
    sheet.save(out / 'strip_60.png')
    print(out / 'strip_60.png')
    if o.video:
        import shutil, subprocess, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            n = int(o.video * o.fps)
            for i in range(n):
                t = start + i / o.fps
                im, _, _ = G.render(face(at(t)), S.tris, col, size=360, fit=(c + [0, .01, 0], .05), hide=hide)
                im.save(Path(tmp) / f'f{i:04d}.png')
            sf.write(Path(tmp) / 'a.wav', a_[int(start * sr):int((start + o.video) * sr)], sr)
            subprocess.run([shutil.which('ffmpeg') or 'ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(o.fps), '-i', str(Path(tmp) / 'f%04d.png'),
                            '-i', str(Path(tmp) / 'a.wav'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest',
                            str(out / 'talking.mp4')], check=True)
        print(out / 'talking.mp4')


if __name__ == '__main__':
    main()
