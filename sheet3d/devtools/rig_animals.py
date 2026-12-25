"""How far sheet3d's joints of four-legged animals are from a skeleton made by hand.

    python rig_animals.py MESH2MOTION_ASSETS OUT_DIR [SHEET3D_EXE] [dog,fox,...] [--score]

Draws Mesh2Motion's animals (CC0, the commit in studio/pins/mesh2motion-shelf.json), builds them again from those
pictures and compares each leg joint with the true one, in percent of the body's largest size. The rule in skel.rs
(animal_leg) was made on dog, fox and horse; cat, panda and pony were only looked at afterwards. --score measures what is
already built. Our own joint by its name, then the nearest one of ours whatever it is called.
"""
import os, subprocess as sp, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / 'sheet3d/devtools'), str(REPO / 'studio/tools')]
WHO = {'dog': ('fox/variations/dog.glb', 0.6), 'fox': ('fox/variations/base.glb', 0.5), 'horse': ('horse/model.glb', 1.8),
       'cat': ('fox/variations/cat.glb', 0.4), 'panda': ('fox/variations/panda.glb', 0.9), 'pony': ('fox/variations/horse.glb', 1.3)}
JOINTS = {'hip': ('hleg_1', 'back_leg_upper'), 'knee': ('hleg_2', 'back_leg_lower'), 'hock': ('hleg_3', 'back_leg_ankle'), 'hind paw': ('hleg_4', 'back_leg_foot'),
          'shoulder': ('fleg_1', 'front_leg_upper'), 'elbow': ('fleg_2', 'front_leg_lower'), 'wrist': ('fleg_3', 'front_leg_ankle'), 'fore paw': ('fleg_4', 'front_leg_foot'),
          'hips': ('spine_1', 'hips')}


def build(assets, out, exe, who):
    import script3d as S
    (out / who).mkdir(parents=True, exist_ok=True)
    f, height = WHO[who]
    if not S.find_views(out, who):
        sp.run(['node', str(REPO / 'studio/tools/sheet_views.mjs'), str(assets / f), '--out', str(out / who), '--id', who, '--arms', '0'], cwd=REPO / 'studio', check=True, capture_output=True)
    v = S.find_views(out, who)
    cmd = [str(exe), 'build', '--character', '--kind', 'quadruped', '--height', str(height)]
    for names, flag, ang in S.VIEWS:
        if names[0] in v:
            cmd += [flag, f'{v[names[0]]}:{ang}' if ang is not None else str(v[names[0]])]
    r = sp.run(cmd + ['--out', str(out / who / 'out')], capture_output=True, text=True)
    if r.returncode:
        print(who, 'failed', (r.stdout + r.stderr)[-400:])


def score(assets, out, who):
    import rig_distance as R
    from scipy.spatial import cKDTree
    p, _, at, names, _ = R.rig(assets / WHO[who][0])
    q, _, ours, mine, _ = R.rig(out / who / 'out/model.glb')
    turn = lambda x: np.c_[x[:, 2], x[:, 1], -x[:, 0]]               # theirs faces +Z, ours +X
    k = np.ptp(q[:, 1]) / np.ptp(p[:, 1])
    p, at = turn(p) * k, turn(at) * k
    move = (q.max(0) + q.min(0)) / 2 - (p.max(0) + p.min(0)) / 2
    tree, some = cKDTree(q), p[::max(1, len(p) // 6000)]
    for _ in range(12):
        d, i = tree.query(some + move)
        keep = d < np.quantile(d, 0.8)
        move = move + np.median(q[i[keep]] - some[keep] - move, axis=0)
    size, near = np.ptp(p, axis=0).max() / 100, cKDTree(ours)
    row = {}
    for part, (a, b) in JOINTS.items():
        named, close = [], []
        for s in ('_l', '_r'):
            a2, b2 = (a, b) if part == 'hips' else (a + s, b + s)
            if b2 in names:
                t = at[names.index(b2)] + move
                close.append(near.query(t)[0] / size)
                if a2 in mine:
                    named.append(np.linalg.norm(ours[mine.index(a2)] - t) / size)
        row[part] = (np.mean(named) if named else None, np.mean(close))
    return np.median(d) / size, row


def main():
    a = [x for x in sys.argv[1:] if x != '--score']
    if len(a) < 2:
        print(__doc__)
        return 2
    assets, out = Path(a[0]).resolve(), Path(a[1]).resolve()
    exe = Path(a[2] if len(a) > 2 else os.environ.get('SHEET3D') or REPO / 'sheet3d/bin/windows/sheet3d.exe').resolve()
    who = a[3].split(',') if len(a) > 3 else list(WHO)
    if '--score' not in sys.argv:
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda w: build(assets, out, exe, w), who))
    print('percent of the largest size, by name / nearest')
    for w in who:
        surface, row = score(assets, out, w)
        print(f'{w:6} surface {surface:.2f} ', ', '.join(f'{k} {"-" if n is None else format(n, ".1f")}/{c:.1f}' for k, (n, c) in row.items()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
