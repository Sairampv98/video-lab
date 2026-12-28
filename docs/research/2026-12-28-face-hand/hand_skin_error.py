"""How far the skinned GLB (hand_export.py) is from astra-hand's own surface of the same frame, in mm.

    python -I hand_skin_error.py WORK_DIR VERSION      -> WORK_DIR/skin_error-vN.csv and a summary line per action

For frames 0, 24, 48, 72 of each action: the rest mesh is moved by the GLB's own bones and weights (linear skinning, as Godot does),
then every moved point is looked up on the true surface of that frame (driver frame ...), and the other way round.
Half / 90 % / worst of the points lie within the figures. Props are not in either mesh.
"""
import struct, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).parent))
import hand_export as hx


def read_mesh(path):
    b = Path(path).read_bytes()
    n, ni = struct.unpack('<ii', b[:8])
    p = np.frombuffer(b, np.float32, 7 * n, 8).reshape(n, 7)
    return p[:, :3].astype(float), np.frombuffer(b, np.uint32, ni, 8 + 28 * n).reshape(-1, 3).astype(np.int64)


def main():
    work, v = Path(sys.argv[1]), int(sys.argv[2])
    buf = (work / f'rest-v{v}-1.5.bin').read_bytes()
    n, ni = struct.unpack('<ii', buf[:8])
    P = np.frombuffer(buf, np.float32, 7 * n, 8).reshape(n, 7)[:, :3].astype(float)
    off = 8 + 28 * n
    T = np.frombuffer(buf, np.uint32, ni, off).reshape(-1, 3).astype(np.int64)
    owner = np.frombuffer(buf, np.uint8, n, off + 4 * ni).astype(int)
    base, objs, _ = hx.read_pose(buf, off + 4 * ni + n)
    G0 = hx.bones(base, objs)
    J, W = hx.weights(P, T, owner, objs)
    inv0 = np.linalg.inv(G0)
    Ph = np.c_[P, np.ones(n)]
    rows = ['action,frame,skin_to_true_p50,skin_to_true_p90,skin_to_true_max,true_to_skin_p50,true_to_skin_p90']
    for a, name in enumerate(hx.ACTIONS, 1):
        pb = (work / f'poses-v{v}-a{a}.bin').read_bytes()
        off2, poses = 0, []
        for f in range(96):
            b, ob, off2 = hx.read_pose(pb, off2)
            poses.append(hx.bones(b, ob))
        per = []
        for f in (0, 24, 48, 72):
            M = np.einsum('kij,kjl->kil', poses[f], inv0)            # rest -> this frame, per bone
            moved = np.zeros((n, 3))
            for c in range(4):
                moved += W[:, c, None] * np.einsum('nij,nj->ni', M[J[:, c]], Ph)[:, :3]
            TV, _ = read_mesh(work / 'true' / f'v{v}-a{a}-f{f}.bin')
            d1 = cKDTree(TV).query(moved)[0]
            d2 = cKDTree(moved).query(TV)[0]
            q = np.percentile(d1, [50, 90]).tolist() + [d1.max()] + np.percentile(d2, [50, 90]).tolist()
            rows.append(f'{name},{f},' + ','.join(f'{x:.2f}' for x in q))
            per.append(q)
        per = np.array(per)
        print(f'v{v} {name:8s} skin to true: half {per[:, 0].mean():.2f} mm, 90% {per[:, 1].mean():.2f} mm, worst {per[:, 2].max():.1f} mm; '
              f'true to skin 90% {per[:, 4].mean():.2f} mm', flush=True)
    (work / f'skin_error-v{v}.csv').write_text('\n'.join(rows) + '\n')


if __name__ == '__main__':
    main()
