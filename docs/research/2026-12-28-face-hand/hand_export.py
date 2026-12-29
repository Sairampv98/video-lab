"""astra-hand -> one skinned GLB with the bone names of our Mesh2Motion rig, and a table of joint angles.

    python -I hand_export.py WORK_DIR VERSION [--spacing 1.5] [--out hand-vN.glb]

Reads what hand_driver.cpp wrote into WORK_DIR (rest-vN-SPACING.bin, poses-vN-aK.bin) and writes:
  hand-vN.glb         skin of the open hand (the viewer's rest pose: action 2, frame 30), 17 bones, 8 animations of 96 frames at 24 fps,
                      metres, bones lowerarm_r > hand_r > thumb_01_r.. / index_01_r .. pinky_03_r (+ _04_leaf_r ends), no props
  angles-vN.csv       per action and frame, the bend of every finger joint against the open hand, in degrees
Weights: every point belongs to the link that owns it in astra's own field (the viewer's 'owners'), then they are smoothed over mesh edges
(a simpler version of the viewer's bindSkin). Plain linear skinning, as glTF and Godot do; the viewer uses dual quaternions.
"""
import argparse, json, struct, time
from pathlib import Path
import numpy as np

ACTIONS = ['wave', 'rps', 'snap', 'squeeze', 'flip', 'roll', 'pen', 'walk']
FINGER = ['index', 'middle', 'ring', 'pinky']
NAMES = ['hand_r'] + [f'{FINGER[i // 3]}_{i % 3 + 1:02d}_r' for i in range(12)] + ['thumb_01_r', 'thumb_02_r', 'thumb_03_r', 'lowerarm_r']
PARENT = [16] + [0 if i % 3 == 0 else i for i in range(12)] + [0, 13, 14, -1]   # by index in NAMES (bone k's parent)


def read_pose(buf, off):
    n = int(np.frombuffer(buf, np.float32, 1, off)[0])
    a = np.frombuffer(buf, np.float32, 12 + 20 * n, off + 4)
    return a[:12].copy(), a[12:].reshape(n, 20).copy(), off + 4 * (1 + 12 + 20 * n)


def ortho(f):
    """[origin, X, Y, Z] -> origin, 3x3 with columns X Y Z, orthonormal (Y kept)"""
    o, x, y = f[:3], f[3:6], f[6:9]
    y = y / np.linalg.norm(y)
    x = x - y * (x @ y)
    x /= np.linalg.norm(x)
    return o, np.stack([x, y, np.cross(x, y)], 1)


def bones(base, objs):
    """17 world frames (4x4, mm) in the order of NAMES, like the viewer's skin.js"""
    F = [None] * 17
    o, R = ortho(base)
    F[0] = (o, R)
    elbow = None
    for ob in objs:
        if ob[0] != 0:
            continue
        if 0 <= ob[1] < 15:
            F[1 + int(ob[1])] = ortho(ob[2:14])
        elif ob[15] > 200:
            elbow = ob
    if elbow is None:
        F[16] = F[0]
    else:                                         # pivot at the carpal tunnel, forearm along the arm capsule
        wrist = o - 2 * R[:, 2]
        y = wrist - elbow[2:5]
        y /= np.linalg.norm(y)
        x = R[:, 0] - y * (R[:, 0] @ y)
        x /= np.linalg.norm(x)
        F[16] = (wrist, np.stack([x, y, np.cross(x, y)], 1))
    out = np.zeros((17, 4, 4))
    for k, (oo, RR) in enumerate(F):
        out[k, :3, :3], out[k, :3, 3], out[k, 3, 3] = RR, oo, 1
    return out


def quat(R):
    w = np.sqrt(max(0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    x = np.sqrt(max(0, 1 + R[0, 0] - R[1, 1] - R[2, 2])) / 2
    y = np.sqrt(max(0, 1 - R[0, 0] + R[1, 1] - R[2, 2])) / 2
    z = np.sqrt(max(0, 1 - R[0, 0] - R[1, 1] + R[2, 2])) / 2
    x = np.copysign(x, R[2, 1] - R[1, 2])
    y = np.copysign(y, R[0, 2] - R[2, 0])
    z = np.copysign(z, R[1, 0] - R[0, 1])
    q = np.array([x, y, z, w])
    return q / np.linalg.norm(q)


def local(G):
    """world frames -> frames relative to the parent bone"""
    L = np.zeros_like(G)
    for k in range(17):
        L[k] = G[k] if PARENT[k] < 0 else np.linalg.inv(G[PARENT[k]]) @ G[k]
    return L


def weights(P, T, owner, objs):
    """4 bones and weights per point"""
    n = len(P)
    W = np.zeros((n, 17))
    for i, ob in enumerate(objs):
        sel = owner == i
        if 0 <= ob[1] < 15:                       # links and their nails
            W[sel, 1 + int(ob[1])] = 1
        elif ob[0] == 0 and ob[15] > 200:
            W[sel, 16] = 1
        else:
            W[sel, 0] = 1
    W[W.sum(1) == 0, 0] = 1
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    deg = np.bincount(e[:, 0], minlength=n).astype(float)
    for _ in range(8):                             # about 8 rings, 1.5 mm each, of blending across joints
        acc = np.zeros_like(W)
        np.add.at(acc, e[:, 0], W[e[:, 1]])
        W = .5 * W + .5 * acc / np.maximum(deg, 1)[:, None]
    idx = np.argsort(-W, 1)[:, :4]
    w = np.take_along_axis(W, idx, 1)
    w /= w.sum(1, keepdims=True)
    return idx.astype(np.uint16), w.astype(np.float32)


class Glb:
    def __init__(self):
        self.bin, self.views, self.acc = bytearray(), [], []

    def add(self, a, kind, target=None, mm=False):
        a = np.ascontiguousarray(a)
        while len(self.bin) % 4:
            self.bin.append(0)
        view = dict(buffer=0, byteOffset=len(self.bin), byteLength=a.nbytes)
        if target:
            view['target'] = target
        self.bin += a.tobytes()
        self.views.append(view)
        comp = {np.dtype(np.float32): 5126, np.dtype(np.uint16): 5123, np.dtype(np.uint32): 5125}[a.dtype]
        acc = dict(bufferView=len(self.views) - 1, componentType=comp, count=len(a), type=kind)
        if mm:
            acc['min'], acc['max'] = a.min(0).tolist() if a.ndim > 1 else [float(a.min())], a.max(0).tolist() if a.ndim > 1 else [float(a.max())]
        self.acc.append(acc)
        return len(self.acc) - 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('work')
    ap.add_argument('version', type=int)
    ap.add_argument('--spacing', default='1.5')
    ap.add_argument('--out')
    o = ap.parse_args()
    t0 = time.time()
    work, v = Path(o.work), o.version
    buf = (work / f'rest-v{v}-{o.spacing}.bin').read_bytes()
    n, ni = struct.unpack('<ii', buf[:8])
    pts = np.frombuffer(buf, np.float32, 7 * n, 8).reshape(n, 7)
    off = 8 + 28 * n
    T = np.frombuffer(buf, np.uint32, ni, off).reshape(-1, 3).astype(np.int64)
    off += 4 * ni
    owner = np.frombuffer(buf, np.uint8, n, off).astype(int)
    base, objs, _ = read_pose(buf, off + n)
    G0 = bones(base, objs)
    J, Wt = weights(pts[:, :3], T, owner, objs)
    mm = 1 / 1000
    P = (pts[:, :3] * mm).astype(np.float32)
    N = pts[:, 3:6].astype(np.float32)
    mat = pts[:, 6]
    nail = mat >= 2
    ao = np.clip(mat - np.floor(mat), .5, 1)
    col = np.where(nail[:, None], [.86, .66, .62], [.78, .55, .45]) * ao[:, None]
    col = np.c_[col, np.ones(n)].astype(np.float32)
    g = Glb()
    attrs = dict(POSITION=g.add(P, 'VEC3', 34962, True), NORMAL=g.add(N, 'VEC3', 34962), COLOR_0=g.add(col, 'VEC4', 34962),
                 JOINTS_0=g.add(J, 'VEC4', 34962), WEIGHTS_0=g.add(Wt, 'VEC4', 34962))
    idx = g.add(T.astype(np.uint32).ravel(), 'SCALAR', 34963)
    G0m = G0.copy()
    G0m[:, :3, 3] *= mm
    L0 = local(G0m)
    nodes = []
    for k in range(17):
        nodes.append(dict(name=NAMES[k], translation=L0[k, :3, 3].tolist(), rotation=quat(L0[k, :3, :3]).tolist()))
    for k in range(17):
        kids = [j for j in range(17) if PARENT[j] == k]
        if kids:
            nodes[k]['children'] = kids
    ibm = g.add(np.stack([np.linalg.inv(m).T.ravel() for m in G0m]).astype(np.float32), 'MAT4')
    mesh_node = len(nodes)
    nodes.append(dict(name='hand_skin', mesh=0, skin=0))
    anims, rows = [], ['action,frame,bone,bend_deg']
    times = g.add((np.arange(96) / 24).astype(np.float32), 'SCALAR', mm=True)
    for a, name in enumerate(ACTIONS, 1):
        pb = (work / f'poses-v{v}-a{a}.bin').read_bytes()
        off, Ls = 0, []
        for f in range(96):
            b, ob, off = read_pose(pb, off)
            G = bones(b, ob)
            G[:, :3, 3] *= mm
            L = local(G)
            Ls.append(L)
            for k in range(1, 16):
                Rrel = L0[k, :3, :3].T @ L[k, :3, :3]
                rows.append(f'{name},{f},{NAMES[k]},{np.degrees(np.arccos(np.clip((np.trace(Rrel) - 1) / 2, -1, 1))):.1f}')
        Ls = np.array(Ls)
        ch, sm = [], []
        for k in range(17):
            tr = g.add(Ls[:, k, :3, 3].astype(np.float32), 'VEC3')
            q = np.array([quat(m) for m in Ls[:, k, :3, :3]])
            for i in range(1, 96):                                       # keep quaternions on one side
                if q[i] @ q[i - 1] < 0:
                    q[i] = -q[i]
            ro = g.add(q.astype(np.float32), 'VEC4')
            sm += [dict(input=times, output=tr, interpolation='LINEAR'), dict(input=times, output=ro, interpolation='LINEAR')]
            ch += [dict(sampler=len(sm) - 2, target=dict(node=k, path='translation')), dict(sampler=len(sm) - 1, target=dict(node=k, path='rotation'))]
        anims.append(dict(name=name, samplers=sm, channels=ch))
    doc = dict(asset=dict(version='2.0', generator='video-lab research hand_export.py'), scene=0,
               scenes=[dict(nodes=[16, mesh_node])], nodes=nodes,
               meshes=[dict(name='hand', primitives=[dict(attributes=attrs, indices=idx, material=0)])],
               materials=[dict(name='skin', pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=0, roughnessFactor=.6))],
               skins=[dict(joints=list(range(17)), inverseBindMatrices=ibm, skeleton=16)],
               animations=anims, accessors=g.acc, bufferViews=g.views, buffers=[dict(byteLength=len(g.bin))])
    js = json.dumps(doc, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    while len(g.bin) % 4:
        g.bin.append(0)
    out = Path(o.out or work / f'hand-v{v}.glb')
    out.write_bytes(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(g.bin)) + struct.pack('<II', len(js), 0x4E4F534A) + js
                    + struct.pack('<II', len(g.bin), 0x004E4942) + bytes(g.bin))
    (work / f'angles-v{v}.csv').write_text('\n'.join(rows) + '\n')
    print(f'{out}: {n} points, {len(T)} triangles, 17 bones, 8 animations, {out.stat().st_size / 1e6:.1f} MB, {time.time() - t0:.1f} s')


if __name__ == '__main__':
    main()
