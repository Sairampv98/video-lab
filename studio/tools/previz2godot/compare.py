"""Equivalence check: does the Godot scene show the same thing as the previz, frame for frame?

    python -I tools/previz2godot/compare.py SPEC.json --project GODOT_PROJECT [--every 6] [--out DIR] [--keep]

1. cpp-motion-guide renders the ID pass (flat colour per group, no anti-aliasing) of every Nth frame as raw PNGs
   (spec2cmg.py frames).
2. Godot renders the same shot with --look ids (shot_look.gd): stand-in shapes unshaded in the same group colours,
   models, labels and floor hidden, no anti-aliasing (render.py, Movie Maker, all frames).
3. For each sampled frame and each matte colour: IoU = pixels both renders give that colour / pixels either gives it.
   Pixels within 2 px of a colour edge in the previz are ignored (the two rasterisers disagree on edge pixels).
Writes compare.json and a side-by-side diff strip (previz | Godot | difference) for the worst frame.
"""
import argparse, json, subprocess as sp, sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools'))
import shotspec as ss  # noqa: E402
from paths import out_dir  # noqa: E402

MATTE = {'background': (0, 0, 0), 'set': (26, 38, 51), 'prop': (219, 71, 43), 'lead': (255, 203, 108),
         'second': (41, 217, 212), 'crowd': (46, 120, 189), 'fx': (130, 76, 163), 'cells': (82, 148, 171),
         'other': (240, 117, 33)}


def classify(img):
    a = img.astype(np.int32)             # int16 would overflow: a squared channel difference reaches 65025
    cols = np.array(list(MATTE.values()), dtype=np.int32)
    d = ((a[:, :, None, :] - cols[None, None, :, :]) ** 2).sum(-1)
    return d.argmin(-1).astype(np.uint8)


def edges(lab, r=2):
    e = np.zeros(lab.shape, bool)
    e[:, 1:] |= lab[:, 1:] != lab[:, :-1]; e[1:, :] |= lab[1:, :] != lab[:-1, :]
    out = e.copy()
    for _ in range(r):
        g = out.copy()
        g[1:, :] |= out[:-1, :]; g[:-1, :] |= out[1:, :]; g[:, 1:] |= out[:, :-1]; g[:, :-1] |= out[:, 1:]
        out = g
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec'); ap.add_argument('--project', required=True)
    ap.add_argument('--every', type=int, default=6); ap.add_argument('--out', default=None)
    ap.add_argument('--skip-render', action='store_true')
    a = ap.parse_args()
    spec = ss.Spec(a.spec)
    sid = spec.d['id']
    out = Path(a.out) if a.out else out_dir('round3', 'compare', sid)
    frames = list(range(0, spec.frames, a.every))
    py = sys.executable
    if not a.skip_render:
        sp.run([py, '-I', str(HERE / 'spec2cmg.py'), 'frames', a.spec, '--pass', 'ids', '--renderer', 'd3d',
                '--frames', ','.join(map(str, frames)), '--out-dir', str(out / 'previz')], check=True, capture_output=True)
        sp.run([py, '-I', str(HERE / 'render.py'), '--project', a.project, '--shot', sid, '--look', 'ids', '--format', 'png',
                '--out', str(out), '--name', 'godot', '--label', f'r3-compare-{sid}'], check=True)
    names = list(MATTE)
    per_class = {n: [] for n in names[1:]}
    rows, worst = [], (2.0, None)
    for f in frames:
        A = classify(np.asarray(Image.open(out / 'previz' / f'cmg_ids_{f:05d}.png').convert('RGB')))
        B = classify(np.asarray(Image.open(out / 'godot' / f'frame{f:08d}.png').convert('RGB')))
        keep = ~(edges(A) | edges(B))         # edge pixels of either render: anti-aliasing and raster rules differ
        ious, inter, union = {}, 0, 0
        for k, n in enumerate(names):
            if k == 0:
                continue
            ia, ib = (A == k) & keep, (B == k) & keep
            i_, u = int((ia & ib).sum()), int((ia | ib).sum())
            inter += i_; union += u
            if ia.sum() > 500:               # score a class only where the previz shows a real area of it
                ious[n] = i_ / u
                per_class[n].append(ious[n])
        agree = float(((A == B) | ~keep).mean())
        mean = float(np.mean(list(ious.values()))) if ious else 1.0
        rows.append({'frame': f, 'pixel_agreement': round(agree, 5), 'mean_iou': round(mean, 4),
                     'area_iou': round(inter / max(union, 1), 4), 'iou': {k: round(v, 4) for k, v in ious.items()}})
        if mean < worst[0]:
            worst = (mean, f)
    summary = {'shot': sid, 'frames_compared': len(frames), 'every': a.every,
               'mean_iou': round(float(np.mean([r['mean_iou'] for r in rows])), 4),
               'mean_area_iou': round(float(np.mean([r['area_iou'] for r in rows])), 4),
               'min_frame_iou': round(worst[0], 4), 'worst_frame': worst[1],
               'mean_pixel_agreement': round(float(np.mean([r['pixel_agreement'] for r in rows])), 5),
               'per_class_mean_iou': {n: round(float(np.mean(v)), 4) for n, v in per_class.items() if v}, 'frames': rows}
    (out / 'compare.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    f = worst[1]
    if f is not None:
        pa = Image.open(out / 'previz' / f'cmg_ids_{f:05d}.png').convert('RGB')
        pb = Image.open(out / 'godot' / f'frame{f:08d}.png').convert('RGB')
        diff = (np.abs(np.asarray(pa, np.int16) - np.asarray(pb, np.int16)).sum(-1) > 30).astype(np.uint8) * 255
        strip = Image.new('RGB', (1920 * 3 // 2, 1080 // 2))
        strip.paste(pa.resize((960, 540)), (0, 0)); strip.paste(pb.resize((960, 540)), (960, 0))
        strip.paste(Image.fromarray(diff).convert('RGB').resize((960, 540)), (1920, 0))
        strip.save(out / f'worst_{f:05d}.png')
    print(json.dumps({k: v for k, v in summary.items() if k != 'frames'}))
