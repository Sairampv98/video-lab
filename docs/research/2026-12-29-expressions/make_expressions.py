"""Batch 76, made once: GNM's expression sampler (gnm/shape/semantic_sampler.py at 69a73d4, Apache-2.0) gives each of its 20 named
expressions as 383 numbers of GNM's head; this turns several of each into ARKit's 52 weights and writes them as a small JSON
(studio/assets/faces/expressions.json), so that video-lab needs neither GNM nor any new package to use them.

    python -I make_expressions.py GNM_MODELS_V4_DIR GNM_REPO --out studio/assets/faces/expressions.json [--each 5] [--picture P.png]
(gnmlite.py, the numpy renderer, is in ../2026-12-29-mouth)

How: the sampler's decoder (a small network in expression_decoder_model.npz, run here with numpy as GNM runs it) makes the 383
numbers from a random latent and the class; gnm_head.npz turns them into how far each point of the head moves; the 52 ARKit
shapes are made from the 68 named shapes of gnm_openxr_head.npz (the same mesh) by the table of gen3d/adapters/gnm_fit.py,
as gnm_head.py puts them on a head; and the 44 weights (all but where the eyes look, which GNM's mapper leaves at 0 too), each from 0 to 1, that move the points closest to that are found by
bounded least squares (GNM's research: 1.08 mm against 0.95 for its TensorFlow mapper, which would need a new package).
"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
from scipy.optimize import lsq_linear

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[2] / 'studio'
sys.path[:0] = [str(HERE.parent / '2026-12-29-mouth'), str(STUDIO / 'tools'), str(STUDIO / 'gen3d' / 'adapters')]
import gnmlite as G  # noqa: E402
from gnm_fit import ARKIT as TABLE  # noqa: E402
import mouth as M  # noqa: E402  (ARKit's 52 names in their order)

CLASSES = ['surprise', 'disgust', 'suck', 'compress_face', 'stretch_face', 'happy', 'squint', 'platysma', 'blow', 'funneler',
           'smile_wide', 'corners_down', 'pucker', 'wink_left', 'wink_right', 'mouth_left', 'mouth_right', 'lips_roll_in', 'snarl',
           'tongue_center']          # semantic_sampler.Expression, in its order


RIDGE = .01


def decoder(path):
    z = np.load(path)
    n = len(z['activations'])

    def f(x):
        for i in range(n):
            x = x @ z[f'kernel_{i}'] + z[f'bias_{i}']
            if z['activations'][i] == 'relu':
                x = np.maximum(x, 0)
        return x
    return f, int(z['latent_dim']), int(z['condition_dim'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('models')
    ap.add_argument('gnm')
    ap.add_argument('--out', required=True)
    ap.add_argument('--each', type=int, default=5)
    ap.add_argument('--picture')
    o = ap.parse_args()
    H = G.Shape(f'{o.models}/gnm_head.npz')
    O = G.Shape(f'{o.models}/gnm_openxr_head.npz')
    dec, L, C = decoder(f'{o.gnm}/gnm/shape/data/semantic_sampler/expression_decoder_model.npz')
    assert C == len(CLASSES)
    U = np.zeros((len(M.ARKIT), *O.T.shape))
    for k, name in enumerate(M.ARKIT):
        for x in TABLE.get(name, []):
            U[k] += O.E[O.exn.index(x)]
    face = (O.groups['skin_exterior'] + O.groups['upper_lip'] + O.groups['lower_lip'] + O.groups['eye_exteriors'] + O.groups['tongue']
            + O.groups['teeth']) > .5
    use = [k for k, n in enumerate(M.ARKIT) if not n.startswith('eyeLook')]    # where the eyes look is not an expression
    A = U[use][:, face].reshape(len(use), -1).T                               # (GNM's mapper leaves gaze at 0 too)
    A = np.vstack([A, RIDGE * np.eye(len(use))])          # a little pull to 0, so that two shapes do not cancel each other
    rng = np.random.default_rng(76)
    out, errs, t0 = {}, [], time.time()
    for c, name in enumerate(CLASSES):
        out[name] = []
        z = rng.normal(size=(o.each, L)).astype(np.float32)
        E = dec(np.concatenate([z, np.repeat(np.eye(C, dtype=np.float32)[[c]], o.each, 0)], 1))
        for e in E:
            D = np.tensordot(e, H.E, 1)
            r = lsq_linear(A, np.r_[D[face].ravel(), np.zeros(len(use))], bounds=(0, 1))
            w = np.zeros(len(M.ARKIT))
            w[use] = np.round(r.x, 3)
            res = np.linalg.norm((A[:-len(use)] @ r.x - D[face].ravel()).reshape(-1, 3), axis=1)
            errs.append((float(res.mean() * 1000), float(np.linalg.norm(D[face], axis=1).mean() * 1000)))
            out[name].append({M.ARKIT[k]: float(w[k]) for k in np.flatnonzero(w >= .01)})
    doc = {'made_by': 'docs/research/2026-12-29-expressions/make_expressions.py: GNM 69a73d4 semantic sampler (Apache-2.0), '
                      'fitted to the 52 ARKit shapes of gnm_head.py by bounded least squares, seed 76',
           'names': CLASSES, 'expressions': out}
    Path(o.out).parent.mkdir(parents=True, exist_ok=True)
    Path(o.out).write_text(json.dumps(doc, indent=0, sort_keys=False), encoding='utf-8')
    e = np.array(errs)
    print(json.dumps({'made': sum(len(v) for v in out.values()), 'seconds': round(time.time() - t0, 1),
                      'fit_mm_mean': round(float(e[:, 0].mean()), 2), 'expression_mm_mean': round(float(e[:, 1].mean()), 2),
                      'size_kb': round(Path(o.out).stat().st_size / 1024, 1)}))
    if o.picture:
        from PIL import Image, ImageDraw
        col = O.colours()
        hide = (O.groups['eye_exteriors'][O.tris] > .5).all(1)
        size, ims = 240, []
        for name in CLASSES:
            w = np.zeros(len(M.ARKIT))
            for k, v in out[name][0].items():
                w[M.ARKIT.index(k)] = v
            im, _, _ = G.render(O.T + np.tensordot(w, U, 1), O.tris, col, size, hide=hide)
            ImageDraw.Draw(im).text((6, 6), name, fill=(0, 0, 0))
            ims.append(im)
        s = Image.new('RGB', (size * 5, size * 4), 'white')
        for i, im in enumerate(ims):
            s.paste(im, ((i % 5) * size, (i // 5) * size))
        s.save(o.picture)
        print(o.picture)


if __name__ == '__main__':
    main()
