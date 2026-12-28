"""Our GNM head as a made-up person we know exactly, written for face_testhead.py --model gnm. Runs in GNM's own Python.

    GNM_CACHE_DIR=<gnm>/cache PYTHONPATH=<gnm>/GNM <gnm>/venv/bin/python -I gnm_testhead.py ICT_NPZ OUT.npz [--seed 21] [--spread .9]

A random identity of Google's GNM head (v4, Apache-2.0; model files given by SAI, not in any repo), centimetres, turned and moved so its eyes
sit where ICT's eyes sit (so the films use the same cameras as the ICT test). The faces of the recording guide are made of GNM's OpenXR
expression shapes under ARKit's names, mapped the way studio/gen3d/adapters/gnm_fit.py maps them. Writes:
V (n,3) rest points, tri (m,3) triangles to draw, col (n,3) linear albedo, hair (n,) 0/1, names, D (moods,n,3) offsets, groups of interest.
"""
import argparse, importlib.util, os
import numpy as np
from gnm.shape import gnm_numpy

HERE = os.path.dirname(os.path.abspath(__file__))


def arkit_map():
    """the ARKit -> OpenXR table of our own gnm_fit.py, read from the repo (the file needs GNM's Python, which this is)"""
    for p in (os.path.join(HERE, '..', '..', '..', 'studio', 'gen3d', 'adapters', 'gnm_fit.py'), os.environ.get('GNM_FIT', '')):
        if os.path.exists(p):
            spec = importlib.util.spec_from_file_location('gnm_fit', p)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            return m.ARKIT
    raise SystemExit('set GNM_FIT to studio/gen3d/adapters/gnm_fit.py')


FACES = [   # the same faces as face_testhead.py, in ARKit names; a name without Left/Right means both sides
    ('calm', {}),
    ('smile', dict(mouthSmile=.6, cheekSquint=.25, mouthClose=.1)),
    ('happy', dict(mouthSmile=1, jawOpen=.18, mouthUpperUp=.55, mouthLowerDown=.35, cheekSquint=.6, eyeSquint=.3)),
    ('shut', dict(eyeBlink=1)),
    ('laugh', dict(mouthSmile=.9, jawOpen=.55, mouthUpperUp=.35, cheekSquint=.7, eyeSquint=.5)),
    ('sad', dict(mouthFrown=.85, browInnerUp=.75, mouthShrugLower=.35)),
    ('angry', dict(browDown=.95, noseSneer=.45, mouthPress=.55, eyeSquint=.3)),
    ('surprised', dict(browInnerUp=.9, browOuterUp=.9, eyeWide=.8, jawOpen=.55)),
    ('worried', dict(browInnerUp=.85, mouthStretch=.35, mouthFrown=.25)),
    ('skeptical', dict(browOuterUpLeft=.95, browInnerUp=.45)),
    ('wink', dict(eyeBlinkLeft=1, cheekSquintLeft=.45, mouthSmileLeft=.3)),
    ('kiss', dict(mouthPucker=.95, mouthFunnel=.3)),
    ('sleepy', dict(eyeBlink=.55, browDown=.15)),
    ('open', dict(jawOpen=1, mouthStretch=.3)),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ict')
    ap.add_argument('out')
    ap.add_argument('--seed', type=int, default=21)
    ap.add_argument('--spread', type=float, default=.9)
    o = ap.parse_args()
    kw = dict(version=gnm_numpy.GNMMajorVersion.V4, cache_dir=os.environ['GNM_CACHE_DIR'])
    g = gnm_numpy.GNM.from_remote(variant=gnm_numpy.GNMVariant.HEAD, **kw)
    ox = gnm_numpy.GNM.from_remote(variant=gnm_numpy.GNMVariant.OPENXR_HEAD, **kw)
    p = (np.random.default_rng(o.seed).normal(0, 1, g.identity_dim) * o.spread).astype(np.float32)
    V = np.asarray(g(identity=p), float) * 100                    # cm
    names = list(g.vertex_group_names)
    G = np.asarray(g.vertex_groups) > .5
    grp = {n: G[i] for i, n in enumerate(names)}
    # OpenXR units on the same points (gnm_fit.py does the same)
    xn, rest = list(ox.expression_names), np.asarray(ox(), float)
    ARKIT = arkit_map()
    unit = {a: sum(np.asarray(ox(expression=np.eye(len(xn), dtype=np.float32)[xn.index(x)])) - rest for x in ARKIT[a]) * 100 for a in ARKIT}
    D = []
    for name, recipe in FACES:
        d = np.zeros_like(V)
        for k, w in recipe.items():
            keys = [k] if k in unit else [k + 'Left', k + 'Right']
            for kk in keys:
                d += w * unit[kk]
        D.append(d)
    # place: eyes where ICT has them
    ict = np.load(o.ict)
    ie = (ict['v'][21451:23021].mean(0) + ict['v'][23021:24591].mean(0)) / 2
    ge = (V[grp['left_eye']].mean(0) + V[grp['right_eye']].mean(0)) / 2
    V = V - ge + ie
    # paint
    n = len(V)
    col = np.tile([.46, .27, .19], (n, 1))
    brow_y = {}
    for side in ('left', 'right'):
        b = grp[f'{side}_brow_region']
        top = b & (V[:, 1] > np.percentile(V[b, 1], 62))
        col[top] = [.06, .04, .03]
        brow_y[side] = V[b, 1].max()
    col[grp['upper_lip'] | grp['lower_lip']] = [.40, .15, .13]
    col[grp['upper_lip_region'] & ~grp['upper_lip']] *= .97
    col[grp['gums']] = [.38, .11, .10]
    col[grp['tongue']] = [.42, .14, .13]
    col[grp['teeth']] = [.66, .6, .5]
    col[grp['mouth_sock']] = [.08, .03, .03]
    col[grp['scleras']] = [.62, .6, .57]
    col[grp['irises']] = [.12, .18, .10]
    col[grp['pupils']] = .005
    ear_low = V[grp['ears'], 1].min()
    face = grp['hockey_mask'] | grp['forehead_region'] | grp['ears'] | grp['left_temple_region'] | grp['right_temple_region']
    hairline = max(brow_y.values()) + 1.6
    hair = grp['skin_exterior'] & ~face & (V[:, 1] > ear_low + .5) & ((V[:, 1] > hairline - 2.5) | (V[:, 2] < V[grp['ears'], 2].mean()))
    hair |= grp['forehead_region'] & (V[:, 1] > hairline)
    col[hair] = [.045, .03, .02]
    tri = np.asarray(g.triangles).astype(np.int64)
    skip = grp['eye_exteriors']                                         # the clear cornea shell would hide the painted iris
    tri = tri[~np.any(skip[tri], 1)]
    np.savez(o.out, V=V.astype(np.float64), tri=tri, col=col, hair=hair.astype(float), names=np.array([f[0] for f in FACES]),
             D=np.stack(D), identity=p, skin=grp['skin_exterior'], front=grp['hockey_mask'], lips=grp['upper_lip'] | grp['lower_lip'],
             left_eye=grp['left_eye'], right_eye=grp['right_eye'], irises=grp['irises'])
    print(f'{o.out}: {n} points, {len(tri)} triangles, {hair.sum()} hair points, identity spread {o.spread}')


if __name__ == '__main__':
    main()
