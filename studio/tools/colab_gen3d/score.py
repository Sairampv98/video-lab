"""Scores the fetched models against the true people, the way sheet3d and TRELLIS were scored before.

    python score.py RESULTS_DIR [--models triposr,hunyuan] [--truth more.json] [--jobs 3]

RESULTS_DIR/raw/MODEL/WHO.glb are the generators' files. Each is brought to the person's height with the feet on the ground and turned
about the upright axis, to its front and then at most 24 degrees further, to where it fits the true shape best; it is not stretched or tilted. The turned copy goes to
RESULTS_DIR/dl/sheet3d_tests/tools/ab/MODEL/WHO/model.glb, where sheet3d/devtools/true_distance.py measures it. Writes RESULTS_DIR/scores.json.

The true people (CC0, Mesh2Motion) lie in dl/ of the main clone, which is not in git: set VIDEO_LAB to that clone.
"""
import argparse, json, os, struct, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

LAB = Path(os.environ.get('VIDEO_LAB', Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(LAB / 'sheet3d/devtools'))
import true_distance as T  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

# the way each generator's models face, in degrees to turn them to +X; the search goes 20 degrees to either side, or it can take a slim person back to front
FACING = {'triposr': 0}

ARMS, LOAD = {}, T.load


def turn(d):
    a = np.radians(d); m = np.eye(4); m[:3, :3] = [[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]; return m


def moved(src, out, m):
    """the same file with one more node on top that carries the matrix, so shape, colours and textures stay as they are"""
    b = Path(src).read_bytes(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); s = j['scenes'][j.get('scene', 0)]
    j['nodes'].append({'name': 'placed', 'matrix': [float(x) for x in m.T.ravel()], 'children': s['nodes']}); s['nodes'] = [len(j['nodes']) - 1]
    if not j.get('materials'):                                  # without one, viewers take the model for metal and show it almost black
        j['materials'] = [{'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0, 'roughnessFactor': 0.8}, 'doubleSided': True}]
        for x in j['meshes']:
            for r in x['primitives']: r['material'] = 0
    q = json.dumps(j).encode(); q += b' ' * (-len(q) % 4); rest = b[20 + n:]
    out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(struct.pack('<4sII', b'glTF', 2, 20 + len(q) + len(rest)) + struct.pack('<I4s', len(q), b'JSON') + q + rest)


def add(truth):
    """more people than the four: {who: [model.glb, height in m, degrees its arms were lowered for the pictures]}"""
    for w, (f, h, arms) in truth.items():
        T.WHO[w] = (str(Path(f).with_suffix('')), h); ARMS[str(Path(f))] = arms


def true_shape(path, drop=0.0):
    return LOAD(path, ARMS.get(str(Path(path)), drop) if drop else 0.0)


def one(job):
    root, model, who, truth = job; add(truth); root = Path(root); src = root / 'raw' / model / f'{who}.glb'; name, H = T.WHO[who]
    T.load = true_shape; p, f, _ = T.load(T.SRC / f'{name}.glb', 50); p = np.c_[p[:, 2], p[:, 1], -p[:, 0]]; p *= H / np.ptp(p[:, 1]); p -= (p.max(0) + p.min(0)) / 2
    g, h, _ = T.load(src); k = H / np.ptp(g[:, 1]); mid = (g.max(0) + g.min(0)) / 2
    s, _ = T.sample(p, f, 6000); q, _ = T.sample((g - mid) * k, h, 6000, 2); A = cKDTree(s)

    def far(d, steps):                                          # how far apart at this angle, after moving to the best place
        x = q @ turn(d)[:3, :3].T; x = x - (x.max(0) + x.min(0)) / 2
        for _ in range(steps):
            e, i = A.query(x); o = e < np.quantile(e, 0.8); x = x - np.median(x[o] - s[i[o]], axis=0)
        a, _ = A.query(x); b, _ = cKDTree(x).query(s); return np.minimum(a, 0.1).mean() + np.minimum(b, 0.1).mean()
    to = FACING.get(model, 90); rough = min(range(to - 20, to + 21, 5), key=lambda d: far(d, 5)); best = min(range(rough - 4, rough + 5), key=lambda d: far(d, 8))
    S = np.diag([k, k, k, 1.]); C = np.eye(4); C[:3, 3] = -mid; G = np.eye(4); G[1, 3] = H / 2
    moved(src, root / 'dl/sheet3d_tests/tools/ab' / model / who / 'model.glb', G @ turn(best) @ S @ C)
    T.REPO = root; _, r = T.one((model, who)); return model, who, {'yaw': best % 360, 'triangles': len(h), **r}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dir'); ap.add_argument('--models'); ap.add_argument('--truth', help='a JSON file with more people, see add()'); ap.add_argument('--jobs', type=int, default=3); a = ap.parse_args(); root = Path(a.dir)
    truth = json.loads(Path(a.truth).read_text()) if a.truth else {}; add(truth)
    models = a.models.split(',') if a.models else sorted(d.name for d in (root / 'raw').iterdir() if d.is_dir())
    jobs = [(str(root), m, w, truth) for m in models for w in T.WHO if (root / 'raw' / m / f'{w}.glb').exists()]
    f = root / 'scores.json'; res = json.loads(f.read_text()) if f.exists() else {}
    print('half / 90% of the surface within ... mm: built to true, true to built')
    with ProcessPoolExecutor(a.jobs) as ex:
        for m, w, r in ex.map(one, jobs):
            res.setdefault(m, {})[w] = r; print(f'{m:11} {w:8} yaw {r["yaw"]:3} ' + '%5.1f /%5.1f   %5.1f /%5.1f' % tuple(r['all']) + f'   size {r["size_mm"]}', flush=True)
    f.write_text(json.dumps(res, indent=1), encoding='utf-8')
