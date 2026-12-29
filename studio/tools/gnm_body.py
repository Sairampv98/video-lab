"""A bare body under the clothes: Google's GNM Body fitted to a built sheet3d person, as a rigged GLB of its own (batch 75).

    python -I tools/gnm_body.py fit --model person.glb --out body.glb [--picture fit.png] [--report fit.json]
    python -I tools/gnm_body.py twist --model body.glb --out body.glb     keys the twist bones for every clip in the file
    python -I tools/gnm_body.py check                                     is the body model on this computer, and where
    python -I tools/gnm_body.py setup                                     get it: 79 MB from our own release, no packages

The use: feet, forearms and necks under clothes, and people for the background. It does not replace the sheet3d model, and
nothing calls it on its own: without this step every model stays as it was, byte for byte. Numpy and scipy only, about 10 s.

What it does
1. The model's joints first: GNM's 64 joints are turned, parent before child, so that each bone points where the person's
   bone points (hips to chest, shoulder to elbow, knuckle to knuckle ...). The shoulders are never lifted above GNM's own line,
   and each foot is turned so that its sole lies on the person's sole: flat, or from the heel's height down to the ball.
2. Then the build: GNM's skeleton, body and hand numbers (169 of them, with GNM's own spread as the measure of what is likely)
   are solved for, linearly, so that the joints land on the person's and the skin lies inside the person's surface. Clothes
   lie outside the body, so a point of the body inside the surface costs little and one outside costs much (200 times as
   much). The soles sit on the person's floor. Steps 1 and 2 go round five times.
3. The GLB: the body in that pose as its rest, the 64 joints under our bone names (bones the person does not have keep GNM's
   names: spine_1b, index_4_l ...), and GNM's 24 twist helpers as extra bones (arm_1_twist_1_l .. leg_2_twist_3_r) under the
   bone they follow. A wrist turned far pinches shut without them: `twist` keys them for every clip that turns arms or legs
   (GNM's own rule: a share of the turn of a bone about the bone's own line).

The body model: gnm_body.npz of gnm-v4 (Apache-2.0), 37,105 points, 64 joints and an 88-joint deformation rig. Where:
GNM_BODY, else <GNM_DIR or GEN3D_DIR/gnm>/body/gnm_body.npz, else the GNM research folder (~/video-lab-gnm-research).
GNM space is metres, Y up, facing +Z, its left at +X; ours faces +X with the left at -Z.
"""
import argparse, json, os, struct, sys, time, urllib.request
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import P  # noqa: E402
import bones as BB  # noqa: E402
import rig_clips as rc  # noqa: E402

SHA = '262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353'      # gnm_body.npz, as tested
# Where the file lies inside SAI's GNNmodels.zip.001-004 (release assets of video-lab-pictures; the four parts are one zip)
SITE = 'https://github.com/Sairampv98/video-lab-pictures/releases/download/part2/GNNmodels.zip.004'
PART4_START, ENTRY_AT, PACKED, NAME = 3 * (1 << 30), 3240429584, 78090854, b'GNNmodels/gnm_body.npz'
G2O = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)      # GNM's axes to ours

OUTSIDE, INSIDE = 1.0, 0.005        # the weight of a body point outside the person's surface, and inside it
DEPTH = 0.002                       # metres: a point inside the surface by this much costs nothing more
SIGMA = 0.01                        # metres: an error of this size weighs as much as one spread of a GNM number
SURFACE, SOLE = 1.0, 0.2            # the weight of each surface point, of each sole point (a joint weighs 1 or less)
BUILD = 8.0                         # the body and hand numbers are held 3 times closer to the average than the skeleton
FAR = 0.10                          # metres: a point further out than this weighs less, so that a few cannot bend the whole
SIDE = {'left': 'l', 'right': 'r'}
OURS = {'hips': 'spine_1', 'spine_1': 'spine_1b', 'spine_2': 'spine_1c', 'spine_3': 'spine_2', 'neck': 'neck', 'head': 'head',
        'shoulder': 'clavicle', 'arm': 'arm_1', 'elbow': 'arm_2', 'hand': 'hand', 'leg': 'leg_1', 'knee': 'leg_2', 'foot': 'leg_3',
        'toe_base': 'toe', 'eye': 'eye'}
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
TARGETS = {'spine_1': .1, 'spine_2': .1, 'neck': .2, 'head': .5, 'clavicle': .3, 'arm_1': 1, 'arm_2': 1, 'hand': 1, 'leg_1': 1,
           'leg_2': 1, 'leg_3': 1, 'toe': .5, 'thumb_1': .3, 'thumb_2': .5, 'thumb_3': .5}
TARGETS.update({f'{f}_{k}': .5 for f in FINGERS[1:] for k in (1, 2, 3)})


def our_name(g):
    """GNM's joint name under our names: left_elbow -> arm_2_l, left_hand_index_4 -> index_4_l, right_arm_twist_2 -> arm_1_twist_2_r"""
    side = ''
    for s in SIDE:
        if g.startswith(s + '_'):
            side, g = SIDE[s], g[len(s) + 1:]
    if g.startswith('hand_'):
        g = g[5:]
    elif '_twist_' in g:
        base, k = g.split('_twist_')
        g = f'{OURS[base]}_twist_{k}'
    else:
        g = OURS.get(g, g)
    return f'{g}_{side}' if side else g


# ---------------------------------------------------------------- the model file
def folder():
    base = os.environ.get('GEN3D_DIR') or P('GEN3D_DIR', '') or Path(P('STUDIO_OUT')) / 'models' / 'gen3d'
    return Path(os.environ.get('GNM_DIR') or P('GNM_DIR', '') or Path(base) / 'gnm') / 'body'


def find():
    """the body model on this computer, or None"""
    for p in (os.environ.get('GNM_BODY'), folder() / 'gnm_body.npz',
              Path.home() / 'video-lab-gnm-research' / 'models' / 'GNNmodels' / 'gnm_body.npz'):
        if p and Path(p).is_file():
            return Path(p)
    return None


def setup(log=print):
    """takes gnm_body.npz alone out of the zip in our release: 78 MB of the 3.4 GB, read by range, unpacked here"""
    import deflate64, hashlib
    out = folder() / 'gnm_body.npz'
    if out.is_file() and hashlib.sha256(out.read_bytes()).hexdigest() == SHA:
        log(f'GNM BODY: already in {out}')
        return out

    def read(a, n):
        r = urllib.request.Request(SITE, headers={'Range': f'bytes={a - PART4_START}-{a - PART4_START + n - 1}'})
        with urllib.request.urlopen(r, timeout=600) as f:
            b = f.read()
        if len(b) != n:
            raise SystemExit(f'GNM BODY: the release gave {len(b)} bytes where {n} were asked for')
        return b
    log('GNM BODY: fetching gnm_body.npz (78 MB) from the release of video-lab-pictures')
    head = read(ENTRY_AT, 30 + len(NAME))
    if head[:4] != b'PK\x03\x04' or head[30:] != NAME or struct.unpack('<H', head[8:10])[0] != 9:
        raise SystemExit('GNM BODY: the release does not hold gnm_body.npz where it was; nothing written')
        # the zip was replaced: find the entry in its central directory again and change ENTRY_AT and PACKED
    n, m = struct.unpack('<HH', head[26:30])
    data = deflate64.inflate(read(ENTRY_AT + 30 + n + m, PACKED))
    if hashlib.sha256(data).hexdigest() != SHA:
        raise SystemExit('GNM BODY: the unpacked file is not the tested one (another sha256); nothing written')
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix('.part')
    tmp.write_bytes(data)
    tmp.replace(out)
    log(f'GNM BODY: ready in {out}')
    return out


def rot(v):
    """axis-angle (..., 3) to matrices (..., 3, 3)"""
    v = np.asarray(v, float)
    a = np.linalg.norm(v, axis=-1, keepdims=True)
    k = v / np.maximum(a, 1e-12)
    K = np.zeros(v.shape[:-1] + (3, 3))
    K[..., 0, 1], K[..., 0, 2], K[..., 1, 0] = -k[..., 2], k[..., 1], k[..., 2]
    K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -k[..., 0], -k[..., 1], k[..., 0]
    s, c = np.sin(a)[..., None], np.cos(a)[..., None]
    return np.eye(3) + s * K + (1 - c) * K @ K


def between(a, b):
    """the smallest turn that takes direction a to direction b"""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    c = np.cross(a, b)
    s, d = np.linalg.norm(c), float(a @ b)
    if s < 1e-9:
        if d > 0:
            return np.eye(3)
        o = np.cross(a, [1, 0, 0] if abs(a[0]) < .9 else [0, 1, 0])
        return rot(np.pi * o / np.linalg.norm(o))
    return rot(c / s * np.arctan2(s, d))


def frame(a, b):
    """a turn that takes the pair of directions (a0, b0) to (a1, b1): a exactly, b as near as it goes"""
    def basis(x, y):
        x = x / np.linalg.norm(x)
        z = np.cross(x, y)
        z /= np.linalg.norm(z)
        return np.stack([x, np.cross(z, x), z], 1)
    return basis(*b) @ basis(*a).T


def twist_angle(r, axis):
    """GNM's twist of the axis-angle turn r about the unit axis (swing-twist split)"""
    h = np.linalg.norm(r) / 2
    w = np.cos(h)
    v = (np.sin(h) / (2 * h) if h > 1e-8 else .5) * np.asarray(r)
    return 2 * np.arctan2(v @ axis, w)


class Body:
    """GNM Body in our space, with the 169 numbers that the fit solves for"""

    def __init__(self, path):
        z = np.load(path, allow_pickle=False)
        g = lambda k: np.asarray(z[k], float)
        self.names = [str(x) for x in z['joint_names']]
        self.parents = [int(p) if i else -1 for i, p in enumerate(z['joint_parent_indices'])]
        idn = [str(x) for x in z['identity_names']]
        skel = [i for i, n in enumerate(idn) if n.startswith('skel_')]
        body = [i for i, n in enumerate(idn) if n.startswith(('body_', 'hand_'))]
        S = g('skeletal_pca_mapping')                                   # numbers of unit spread to skeleton numbers
        Bv, Bj = g('vertex_identity_basis'), g('joint_identity_basis')
        self.Bv = np.concatenate([np.tensordot(S, Bv[skel], 1), Bv[body]]) @ G2O.T
        self.Bj = np.concatenate([np.tensordot(S, Bj[skel], 1), Bj[body]]) @ G2O.T
        self.T, self.JT = g('template_vertex_positions') @ G2O.T, g('template_joint_positions') @ G2O.T
        self.K = len(self.Bv)
        self.tris = np.asarray(z['triangles'], np.int64)
        self.groups = {str(n): np.asarray(z['vertex_groups'][i]) for i, n in enumerate(z['vertex_group_names'])}
        self.orient = np.einsum('ab,jbc->jac', G2O, g('bone_aligned_template_joint_orientations'))
        self.rig = {'names': [str(x) for x in z['deformation_rig/joint_names']],
                    'weights': g('deformation_rig/skinning_weights'),
                    'control': np.asarray(z['deformation_rig/control_joint_indices']),
                    'driver': np.asarray(z['deformation_rig/twist_driver_indices']),
                    'fraction': g('deformation_rig/twist_fractions')}
        W = self.rig['weights'][:64].copy()
        for d in range(64, len(self.rig['names'])):
            W[self.rig['control'][d]] += self.rig['weights'][d]
        self.W = W                                                      # the rig with no twist: 64 joints
        self.children = {i: [k for k, p in enumerate(self.parents) if p == i] for i in range(64)}
        self.ix = {n: i for i, n in enumerate(self.names)}

    def rest(self, x):
        return self.T + np.tensordot(x, self.Bv, 1), self.JT + np.tensordot(x, self.Bj, 1)

    def fk(self, J, R, t=np.zeros(3)):
        """world turns and places of the joints: R are turns in world axes, each relative to its parent (GNM's FK)"""
        Rw, Pw = np.zeros((64, 3, 3)), np.zeros((64, 3))
        for j, p in enumerate(self.parents):
            if p < 0:
                Rw[j], Pw[j] = R[j], J[j] + t
            else:
                Rw[j], Pw[j] = Rw[p] @ R[j], Pw[p] + Rw[p] @ (J[j] - J[p])
        return Rw, Pw

    def skin(self, V, J, Rw, Pw, W=None, sel=None):
        W = self.W if W is None else W
        if sel is not None:
            V, W = V[sel], W[:, sel]
        Tb = Pw - np.einsum('jab,jb->ja', Rw, J)
        return np.einsum('jv,jab,vb->va', W, Rw, V) + W.T @ Tb

    def linear(self, Rw, sel):
        """for fixed turns, the posed joints and points are linear in the numbers x: d(joints)/dx (K, 64, 3), d(points)/dx (K, n, 3)"""
        Bj = self.Bj
        A = np.zeros_like(Bj)
        for j, p in enumerate(self.parents):
            A[:, j] = Bj[:, j] if p < 0 else A[:, p] + np.einsum('ab,kb->ka', Rw[p], Bj[:, j] - Bj[:, p])
        W = self.W[:, sel]
        Rv = np.einsum('jv,jab->vab', W, Rw)
        Tk = A - np.einsum('jab,kjb->kja', Rw, Bj)
        return A, np.einsum('vab,kvb->kva', Rv, self.Bv[:, sel]) + np.einsum('jv,kja->kva', W, Tk)

    def sole(self, side):
        """the underside of one foot: points of the foot and toes that lie within 12 mm of the floor at GNM's rest"""
        n = 'left' if side == 'l' else 'right'
        foot = self.W[self.ix[n + '_foot']] + self.W[self.ix[n + '_toe_base']]
        return np.flatnonzero((foot > .5) & (self.T[:, 1] < .012))


# ---------------------------------------------------------------- the person
class Person:
    def __init__(self, doc, binc):
        self.doc, self.binc = doc, binc
        nodes = doc['nodes']
        world, parent = {}, {}
        for i, n in enumerate(nodes):
            for c in n.get('children', []):
                parent[c] = i

        def at(i):
            if i not in world:
                m = np.eye(4)
                n = nodes[i]
                if 'matrix' in n:
                    m = np.array(n['matrix'], float).reshape(4, 4).T
                else:
                    if 'rotation' in n:
                        x, y, z, w = n['rotation']
                        m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                                              [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
                    m[:3, :3] *= np.array(n.get('scale', [1, 1, 1]))
                    m[:3, 3] = n.get('translation', [0, 0, 0])
                world[i] = (at(parent[i]) if i in parent else np.eye(4)) @ m
            return world[i]
        skin = doc['skins'][0]
        self.joints = {nodes[j]['name']: at(j)[:3, 3] for j in skin['joints']}
        V, F, off = [], [], 0
        for i, n in enumerate(nodes):
            if 'mesh' not in n:
                continue
            m = at(i) if 'skin' not in n else np.eye(4)
            for pr in doc['meshes'][n['mesh']]['primitives']:
                v = BB.read_acc(doc, binc, pr['attributes']['POSITION']).astype(float)
                f = BB.read_acc(doc, binc, pr['indices']).astype(np.int64).reshape(-1, 3)
                V.append(v @ m[:3, :3].T + m[:3, 3])
                F.append(f + off)
                off += len(v)
        self.V, self.F = np.concatenate(V), np.concatenate(F)
        fn = np.cross(self.V[self.F[:, 1]] - self.V[self.F[:, 0]], self.V[self.F[:, 2]] - self.V[self.F[:, 0]])
        N = np.zeros_like(self.V)
        for k in range(3):
            np.add.at(N, self.F[:, k], fn)
        self.N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        self.tree = cKDTree(self.V)
        self.floor_y = float(self.V[:, 1].min())
        self.height = float(self.V[:, 1].max() - self.floor_y)
        # the floor under the person: the lowest point in every 1 cm square
        self.cell = .01
        key = np.floor(self.V[:, [0, 2]] / self.cell).astype(np.int64)
        self.low = {}
        for (a, b), y in zip(map(tuple, key), self.V[:, 1]):
            if y - self.floor_y < .2 * self.height and y < self.low.get((a, b), 1e9):     # shoes, not a coat's hem
                self.low[(a, b)] = y

    def shoe(self, ankle, fwd):
        """the person's sole under one ankle: a point near the back and one near the front, (x, z) and height each"""
        q = self.V[(self.V[:, 1] < ankle[1]) & (np.abs((self.V - ankle) @ np.cross(fwd, [0, 1, 0])) < .07)
                   & (np.abs((self.V - ankle) @ fwd) < .3)]
        along = (q - ankle) @ fwd
        back, front = along.min(), along.max()
        out = []
        for a in (back + .15 * (front - back), front - .15 * (front - back)):
            near = q[np.abs(along - a) < .015]
            out.append(near[:, 1].min() if len(near) else self.floor_y)
        return (ankle + fwd * (back + .15 * (front - back)))[[0, 2]], (ankle + fwd * (front - .15 * (front - back)))[[0, 2]], out[0], out[1]

    def floor_at(self, xz):
        """the lowest point of the person within 2 cm of each (x, z): the sole there"""
        out = []
        for x, z in xz:
            a, b = int(np.floor(x / self.cell)), int(np.floor(z / self.cell))
            ys = [self.low[(a + i, b + k)] for i in (-2, -1, 0, 1, 2) for k in (-2, -1, 0, 1, 2) if (a + i, b + k) in self.low]
            out.append(min(ys) if ys else self.floor_y)
        return np.array(out)

    def signed(self, X, n):
        """distance of each point outside the surface (negative inside), against the surface whose normal agrees with n"""
        d, k = self.tree.query(X, 8)
        q, m = self.V[k], self.N[k]
        ok = (m * n[:, None]).sum(2) > .2
        pick = np.where(ok.any(1), ok.argmax(1), 0)
        q, m = q[np.arange(len(X)), pick], m[np.arange(len(X)), pick]
        return ((X - q) * m).sum(1), m


# ---------------------------------------------------------------- the fit
def directions(body, person, J):
    """step 1: the turns of GNM's joints that make its bones point along the person's"""
    pj = person.joints
    ix = body.ix
    R = np.tile(np.eye(3), (64, 1, 1))
    Rw = np.zeros((64, 3, 3))
    aim = {}
    for s, side in (('l', 'left'), ('r', 'right')):
        aim[f'{side}_shoulder'] = (f'{side}_arm', f'clavicle_{s}', f'arm_1_{s}')
        aim[f'{side}_arm'] = (f'{side}_elbow', f'arm_1_{s}', f'arm_2_{s}')
        aim[f'{side}_elbow'] = (f'{side}_hand', f'arm_2_{s}', f'hand_{s}')
        aim[f'{side}_leg'] = (f'{side}_knee', f'leg_1_{s}', f'leg_2_{s}')
        aim[f'{side}_knee'] = (f'{side}_foot', f'leg_2_{s}', f'leg_3_{s}')
        for f in FINGERS:
            for k in (1, 2):
                aim[f'{side}_hand_{f}_{k}'] = (f'{side}_hand_{f}_{k + 1}', f'{f}_{k}_{s}', f'{f}_{k + 1}_{s}')
    aim['neck'] = ('head', 'neck', 'head')
    soles = {}
    for j, p in enumerate(body.parents):
        Rp = np.eye(3) if p < 0 else Rw[p]
        name = body.names[j]
        side = 'l' if name.startswith('left') else 'r'
        if name in ('spine_1', 'spine_2') and {'spine_1', 'spine_2'} <= set(pj):
            # half of the trunk's lean each, from the hips to the chest
            d0 = J[ix['spine_3']] - J[ix['hips']]
            d1 = Rp.T @ (pj['spine_2'] - pj['spine_1'])
            t = between(d0, d1)
            ang = np.arccos(np.clip(np.trace(t) / 2 - .5, -1, 1))
            if ang > 1e-6:
                ax = np.array([t[2, 1] - t[1, 2], t[0, 2] - t[2, 0], t[1, 0] - t[0, 1]]) / (2 * np.sin(ang))
                R[j] = rot(ax * ang / 2)
        elif name.endswith('_hand') and all(f'{x}_{side}' in pj for x in ('hand', 'middle_1', 'index_1', 'pinky_1')):
            d0 = (J[ix[name + '_middle_1']] - J[j], J[ix[name + '_pinky_1']] - J[ix[name + '_index_1']])
            d1 = (Rp.T @ (pj[f'middle_1_{side}'] - pj[f'hand_{side}']), Rp.T @ (pj[f'pinky_1_{side}'] - pj[f'index_1_{side}']))
            R[j] = frame(d0, d1)
        elif name.endswith('_foot') and f'toe_{side}' in pj and f'leg_3_{side}' in pj:
            # the sole of the foot on the person's sole: heel and ball as the person's floor has them, the toes' way
            f = body.sole(side)
            ln = J[ix[name.replace('foot', 'toe_base')]] - J[j]
            heel0, ball0 = soles_rest(body, J, f, ln)
            ah, at = pj[f'leg_3_{side}'], pj[f'toe_{side}']
            fwd = (at - ah) * [1, 0, 1]
            fwd /= np.linalg.norm(fwd)
            hxz, bxz, yh, yb = person.shoe(ah, fwd)
            d1 = np.array([bxz[0] - hxz[0], yb - yh, bxz[1] - hxz[1]])
            side_dir = np.cross(fwd, [0, 1, 0])
            R[j] = frame((ball0 - heel0, np.cross(ball0 - heel0, [0, 1, 0])), (Rp.T @ d1, Rp.T @ side_dir))
            soles[side] = (f, np.array([hxz[0], yh, hxz[1]]), np.array([bxz[0], yb, bxz[1]]))
        elif name in aim and aim[name][1] in pj and aim[name][2] in pj:
            c, a, b = aim[name]
            d0 = J[ix[c]] - J[j]
            d1 = Rp.T @ (pj[b] - pj[a])
            if name.endswith('_shoulder'):                          # never lift the shoulders above GNM's own line
                d1 = d1 / np.linalg.norm(d1) * np.linalg.norm(d0)
                if d1[1] > d0[1]:
                    d1[1] = d0[1]
            R[j] = between(d0, d1)
        Rw[j] = Rp @ R[j]
    return R, soles


def soles_rest(body, J, f, ln):
    """GNM's heel and ball at rest: the back and front quarters of its sole points along the foot"""
    T = body.T[f]
    along = (T - T.mean(0)) @ (ln * [1, 0, 1] / np.linalg.norm(ln * [1, 0, 1]))
    lo, hi = np.quantile(along, [.15, .85])
    return T[along <= lo].mean(0), T[along >= hi].mean(0)


def fit(body, person, rounds=5, log=print):
    """steps 1 and 2: the turns, then the numbers; returns x, the turns, the root's move and the figures"""
    t0 = time.time()
    pj = person.joints
    pairs = [(body.ix[g], our_name(g), TARGETS[our_name(g)[:-2] if our_name(g)[-2:] in ('_l', '_r') else our_name(g)])
             for g in body.names if our_name(g) in pj and (our_name(g)[:-2] if our_name(g)[-2:] in ('_l', '_r') else our_name(g)) in TARGETS]
    jI = np.array([p[0] for p in pairs])
    jT = np.array([pj[p[1]] for p in pairs])
    jw = np.sqrt(np.array([p[2] for p in pairs]))
    skin = (body.groups['skin_exterior'] > .5) & (body.groups['eyes'] < .5)
    sel = np.flatnonzero(skin)[::5]
    hands = (body.groups['left_hand'] + body.groups['right_hand'])[sel] > .5
    x, t = np.zeros(body.K), np.zeros(3)
    for r in range(rounds):
        V0, J0 = body.rest(x)
        R, soles = directions(body, person, J0)
        Rw, Pw = body.fk(J0, R)
        A, M = body.linear(Rw, sel)
        base_j, base_v = Pw - np.tensordot(x, A, 1), body.skin(V0, J0, Rw, Pw, sel=sel) - np.tensordot(x, M, 1)
        for it in range(3):
            V0, J0 = body.rest(x)
            Pnow = base_j + np.tensordot(x, A, 1) + t
            Vnow = base_v + np.tensordot(x, M, 1) + t
            Vall = body.skin(V0, J0, Rw, Pnow)
            fn = np.cross(Vall[body.tris[:, 1]] - Vall[body.tris[:, 0]], Vall[body.tris[:, 2]] - Vall[body.tris[:, 0]])
            Nall = np.zeros_like(Vall)
            for k in range(3):
                np.add.at(Nall, body.tris[:, k], fn)
            nrm = Nall[sel] / np.maximum(np.linalg.norm(Nall[sel], axis=1, keepdims=True), 1e-12)
            d, m = person.signed(Vnow, nrm)
            w = np.where(d > 0, OUTSIDE * np.minimum(1, FAR / np.maximum(d, 1e-9)), INSIDE) * np.where(hands, .3, 1.0)
            w = np.where((d < 0) & (d > -DEPTH), 0, w)
            rows, rhs = [], []
            # joints
            Aj = A[:, jI]                                               # (K, n, 3)
            rows.append((np.concatenate([Aj, np.broadcast_to(np.eye(3), (len(jI), 3, 3)).transpose(2, 0, 1)]) * jw[None, :, None]
                         ).reshape(body.K + 3, -1).T / SIGMA)
            rhs.append(((jT - base_j[jI]) * jw[:, None]).reshape(-1) / SIGMA)
            # the surface, along its normal
            sw = np.sqrt(w * SURFACE) / SIGMA
            Mv = np.einsum('kva,va->vk', M, m)
            rows.append(np.c_[Mv, m] * sw[:, None])
            target = Vnow - (d + DEPTH)[:, None] * m                    # the surface, a little inside it
            rhs.append(((target - base_v) * m).sum(1) * sw)
            # the soles on the person's floor
            for side, (f, heel, ball) in soles.items():
                Af, Mf = body.linear(Rw, f)
                bf = body.skin(V0, J0, Rw, Pnow - t, sel=f) - np.tensordot(x, Mf, 1)
                low = bf[:, 1] < np.quantile(bf[:, 1], .5)
                yt = person.floor_at(bf[low][:, [0, 2]] + t[[0, 2]])
                rows.append(np.c_[Mf[:, low, 1].T, np.tile([0, 1, 0], (low.sum(), 1))] * np.sqrt(SOLE) / SIGMA)
                rhs.append((yt - bf[low, 1]) * np.sqrt(SOLE) / SIGMA)
            Amat, bvec = np.concatenate(rows), np.concatenate(rhs)
            reg = np.r_[np.ones(61), np.full(body.K - 61, BUILD), [0, 0, 0]]
            sol = np.linalg.solve(Amat.T @ Amat + np.diag(reg), Amat.T @ bvec)
            x, t = sol[:body.K], sol[body.K:]
        if log:
            log(f'GNM BODY: round {r + 1}, {time.time() - t0:.1f} s')
    V0, J0 = body.rest(x)
    R, soles = directions(body, person, J0)
    return x, R, t, soles, time.time() - t0


def figures(body, person, x, R, t, soles, seconds):
    V0, J0 = body.rest(x)
    Rw, Pw = body.fk(J0, R, t)
    V = body.skin(V0, J0, Rw, Pw)
    fn = np.cross(V[body.tris[:, 1]] - V[body.tris[:, 0]], V[body.tris[:, 2]] - V[body.tris[:, 0]])
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, body.tris[:, k], fn)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    skin = np.flatnonzero((body.groups['skin_exterior'] > .5) & (body.groups['eyes'] < .5))
    d, _ = person.signed(V[skin], N[skin])
    head = body.groups['head'][skin] > .5
    out = {}
    for g in ('arm_1', 'arm_2', 'hand', 'leg_1', 'leg_2', 'leg_3', 'neck', 'head'):
        for s in ('_l', '_r', ''):
            n = g + s
            k = [i for i, b in enumerate(body.names) if our_name(b) == n]
            if k and n in person.joints:
                out[n] = float(np.linalg.norm(Pw[k[0]] - person.joints[n]))
    errs = np.array(list(out.values()))
    sole = []
    for side, (f, heel, ball) in soles.items():
        y = V[f, 1]
        sole.append(float(np.abs(np.sort(y)[:20].mean() - person.floor_at(V[f][np.argsort(y)[:20]][:, [0, 2]]).mean())))
    arm = {s: float(Pw[body.ix[f'{s}_arm'], 1] - person.joints[f'arm_1_{s[0]}'][1]) for s in ('left', 'right')
           if f'arm_1_{s[0]}' in person.joints}
    return {'seconds': round(seconds, 1), 'height_m': round(float(V[:, 1].max() - V[:, 1].min()), 3),
            'person_height_m': round(person.height, 3),
            'joints_mm_mean': round(1000 * errs.mean(), 1), 'joints_mm_max': round(1000 * errs.max(), 1),
            'skin_out_over_5mm_pct': round(100 * float((d > .005).mean()), 2),
            'skin_out_over_15mm_pct': round(100 * float((d > .015).mean()), 2),
            'below_the_head_out_over_5mm_pct': round(100 * float((d[~head] > .005).mean()), 2),
            'head_out_over_5mm_pct': round(100 * float((d[head] > .005).mean()), 2),
            'skin_inside_median_mm': round(-1000 * float(np.median(d[d < 0])), 1),
            'soles_off_mm': [round(1000 * s, 1) for s in sole],
            'shoulder_above_person_mm': {k: round(1000 * v, 1) for k, v in arm.items()}}


# ---------------------------------------------------------------- the GLB
def write(body, x, R, t, path=None):
    """the fitted body as a rigged GLB: the fitted pose is its rest; bones without turns at rest, as sheet3d's"""
    V0, J0 = body.rest(x)
    Rw, Pw = body.fk(J0, R, t)
    V = body.skin(V0, J0, Rw, Pw)
    rig = body.rig
    D = len(rig['names'])
    pos = np.concatenate([Pw, Pw[rig['control'][64:]]])
    axis = np.einsum('jab,jb->ja', Rw, body.orient[:, :, 2])                  # each bone's own line, in the fitted rest
    doc = {'asset': {'version': '2.0', 'generator': 'video-lab gnm_body.py'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
           'nodes': [], 'meshes': [], 'materials': [], 'accessors': [], 'bufferViews': [], 'skins': []}
    binc = bytearray()
    parent = list(body.parents) + list(rig['control'][64:])
    for d in range(D):
        name = our_name(rig['names'][d])
        p = parent[d]
        n = {'name': name, 'translation': [round(float(v), 6) for v in (pos[d] - (pos[p] if p >= 0 else 0))]}
        if d >= 64:
            c = int(rig['control'][d])
            n['extras'] = {'twist': {'follows': our_name(rig['names'][c]), 'driver': our_name(body.names[rig['driver'][d]]),
                                     'share': round(float(rig['fraction'][d]) - float(rig['driver'][d] == c), 6),
                                     'axis': [round(float(v), 6) for v in axis[c]]}}
        doc['nodes'].append(n)
    for d in range(D):
        if parent[d] >= 0:
            doc['nodes'][parent[d]].setdefault('children', []).append(d)
    skin_tris = body.tris
    Wd = rig['weights']
    top = np.argsort(-Wd, axis=0)[:8].T                                        # 8 bones a point: two sets of four
    wt = np.take_along_axis(Wd.T, top, 1)
    wt /= wt.sum(1, keepdims=True)
    col = np.tile([.78, .58, .48, 1.], (len(V), 1))
    for g, c in (('scleras', (.93, .93, .9)), ('irises', (.3, .2, .12)), ('pupils', (.03, .03, .03)), ('teeth', (.92, .9, .84)),
                 ('gums', (.75, .4, .42)), ('tongue', (.72, .36, .38)), ('upper_lip', (.66, .38, .36)), ('lower_lip', (.66, .38, .36))):
        a = body.groups[g][:, None]
        col[:, :3] = col[:, :3] * (1 - a) + np.array(c) * a
    fn = np.cross(V[skin_tris[:, 1]] - V[skin_tris[:, 0]], V[skin_tris[:, 2]] - V[skin_tris[:, 0]])
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, skin_tris[:, k], fn)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    acc = lambda a, typ, ct=5126, target=None: add(doc, binc, a, typ, ct, target)
    attr = {'POSITION': acc(V.astype(np.float32), 'VEC3', target=34962), 'NORMAL': acc(N.astype(np.float32), 'VEC3', target=34962),
            'COLOR_0': acc(col.astype(np.float32), 'VEC4', target=34962),
            'JOINTS_0': acc(top[:, :4].astype(np.uint16), 'VEC4', 5123, 34962), 'WEIGHTS_0': acc(wt[:, :4].astype(np.float32), 'VEC4', target=34962),
            'JOINTS_1': acc(top[:, 4:].astype(np.uint16), 'VEC4', 5123, 34962), 'WEIGHTS_1': acc(wt[:, 4:].astype(np.float32), 'VEC4', target=34962)}
    doc['materials'].append({'name': 'gnm_skin', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0,
                                                                          'roughnessFactor': .6}})
    doc['meshes'].append({'name': 'gnm_body', 'primitives': [{'attributes': attr, 'material': 0,
                                                             'indices': acc(skin_tris.astype(np.uint32).reshape(-1), 'SCALAR', 5125, 34963)}]})
    ibm = np.tile(np.eye(4), (D, 1, 1))
    ibm[:, :3, 3] = -pos
    doc['skins'].append({'name': 'gnm_body', 'joints': list(range(D)), 'skeleton': 0,
                         'inverseBindMatrices': acc(ibm.transpose(0, 2, 1).reshape(D, 16).astype(np.float32), 'MAT4')})
    doc['nodes'].append({'name': 'gnm_body', 'mesh': 0, 'skin': 0})
    doc['scenes'][0]['nodes'].append(len(doc['nodes']) - 1)
    doc['extras'] = {'gnm_body': {'model': 'gnm-v4 gnm_body.npz', 'licence': 'Apache-2.0',
                                  'numbers': [round(float(v), 5) for v in x]}}
    if path:
        rc.write_glb(path, doc, binc)
    return doc, binc


def add(doc, binc, a, typ, ct=5126, target=None):
    while len(binc) % 4:
        binc.append(0)
    a = np.ascontiguousarray(a)
    v = {'buffer': 0, 'byteOffset': len(binc), 'byteLength': a.nbytes}
    if target:
        v['target'] = target
    doc['bufferViews'].append(v)
    binc += a.tobytes()
    acc = {'bufferView': len(doc['bufferViews']) - 1, 'componentType': ct, 'count': int(a.shape[0]), 'type': typ}
    if typ == 'VEC3' and ct == 5126:
        acc['min'], acc['max'] = [float(m) for m in a.min(0)], [float(m) for m in a.max(0)]
    doc['accessors'].append(acc)
    return len(doc['accessors']) - 1


# ---------------------------------------------------------------- twist keys
def quat_to_rotvec(q):
    q = np.asarray(q, float)
    q = q / np.linalg.norm(q, axis=-1, keepdims=True)
    w = q[..., 3]
    v = q[..., :3]
    s = np.linalg.norm(v, axis=-1)
    ang = 2 * np.arctan2(s, w)
    return v * (ang / np.maximum(s, 1e-12))[..., None]


def rotvec_to_quat(r):
    a = np.linalg.norm(r, axis=-1, keepdims=True)
    return np.concatenate([np.sin(a / 2) * r / np.maximum(a, 1e-12), np.cos(a / 2)], -1)


def twist(doc, binc):
    """keys the twist bones in every clip that turns a bone they follow: GNM's rule, a share of the driver's turn about the
    followed bone's own line. Returns how many channels were written."""
    nodes = doc['nodes']
    byname = {n.get('name'): i for i, n in enumerate(nodes)}
    helpers = [(i, n['extras']['twist']) for i, n in enumerate(nodes) if 'twist' in n.get('extras', {})]
    done = 0
    for anim in doc.get('animations', []):
        anim['channels'] = [c for c in anim['channels'] if not (c['target'].get('node') in {h for h, _ in helpers}
                                                                and c['target']['path'] == 'rotation')]
        rots = {}
        for c in anim['channels']:
            if c['target']['path'] == 'rotation':
                s = anim['samplers'][c['sampler']]
                rots[c['target']['node']] = (BB.read_acc(doc, binc, s['input']), BB.read_acc(doc, binc, s['output']),
                                             s.get('interpolation', 'LINEAR'), s['input'])
        for h, tw in helpers:
            k = byname.get(tw['driver'])
            if k not in rots:
                continue
            times, q, interp, inp = rots[k]
            q = np.asarray(q, float).reshape(-1, 4)
            if interp == 'CUBICSPLINE':
                q = q[1::3]
            axis = np.array(tw['axis'])
            ang = np.array([twist_angle(r, axis) for r in quat_to_rotvec(q)]) * tw['share']
            out = rotvec_to_quat(ang[:, None] * axis).astype(np.float32)
            anim['samplers'].append({'input': inp, 'output': add(doc, binc, out, 'VEC4'), 'interpolation': 'LINEAR'})
            anim['channels'].append({'sampler': len(anim['samplers']) - 1, 'target': {'node': h, 'path': 'rotation'}})
            done += 1
    return done


def add_clip(doc, binc, name, turns, seconds=1.0):
    """a clip from rest to `turns` ({bone: axis-angle in world axes}), keyed at 0 and `seconds`"""
    byname = {n.get('name'): i for i, n in enumerate(doc['nodes'])}
    times = add(doc, binc, np.array([0, seconds], np.float32), 'SCALAR')
    doc['accessors'][times].update({'min': [0.0], 'max': [float(seconds)]})
    anim = {'name': name, 'samplers': [], 'channels': []}
    for b, r in turns.items():
        q = np.stack([[0, 0, 0, 1], rotvec_to_quat(np.asarray(r, float))]).astype(np.float32)
        anim['samplers'].append({'input': times, 'output': add(doc, binc, q, 'VEC4'), 'interpolation': 'LINEAR'})
        anim['channels'].append({'sampler': len(anim['samplers']) - 1, 'target': {'node': byname[b], 'path': 'rotation'}})
    doc.setdefault('animations', []).append(anim)
    return anim


def pose_glb(doc, binc, anim=None, at=None, keys=True):
    """the mesh of the GLB posed by a clip at a time (or at rest), as a glTF viewer would show it: nodes, skin, weights"""
    nodes = doc['nodes']
    local = {}
    for i, n in enumerate(nodes):
        m = np.eye(4)
        m[:3, 3] = n.get('translation', [0, 0, 0])
        local[i] = m
    if anim is not None:
        for c in anim['channels']:
            if c['target']['path'] != 'rotation' or (not keys and 'twist' in nodes[c['target']['node']].get('extras', {})):
                continue
            s = anim['samplers'][c['sampler']]
            tt, q = BB.read_acc(doc, binc, s['input']).reshape(-1), np.asarray(BB.read_acc(doc, binc, s['output']), float).reshape(-1, 4)
            i = min(np.searchsorted(tt, at), len(tt) - 1)
            r0 = quat_to_rotvec(q[max(i - 1, 0)])
            r1 = quat_to_rotvec(q[i])
            f = 1.0 if i == 0 else float(np.clip((at - tt[i - 1]) / max(tt[i] - tt[i - 1], 1e-9), 0, 1))
            local[c['target']['node']][:3, :3] = rot(r0 * (1 - f) + r1 * f)
    world = {}
    parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}

    def wm(i):
        if i not in world:
            world[i] = (wm(parent[i]) if i in parent else np.eye(4)) @ local[i]
        return world[i]
    mesh_node = next(i for i, n in enumerate(nodes) if 'skin' in n)
    sk = doc['skins'][nodes[mesh_node]['skin']]
    ibm = np.asarray(BB.read_acc(doc, binc, sk['inverseBindMatrices']), float).reshape(-1, 4, 4).transpose(0, 2, 1)
    Mj = np.stack([wm(j) @ ibm[k] for k, j in enumerate(sk['joints'])])
    pr = doc['meshes'][nodes[mesh_node]['mesh']]['primitives'][0]
    V = np.asarray(BB.read_acc(doc, binc, pr['attributes']['POSITION']), float)
    out = np.zeros_like(V)
    for s in ('0', '1'):
        if 'JOINTS_' + s not in pr['attributes']:
            continue
        J = np.asarray(BB.read_acc(doc, binc, pr['attributes']['JOINTS_' + s]), np.int64)
        W = np.asarray(BB.read_acc(doc, binc, pr['attributes']['WEIGHTS_' + s]), float)
        for k in range(4):
            M = Mj[J[:, k]]
            out += W[:, k, None] * (np.einsum('vab,vb->va', M[:, :3, :3], V) + M[:, :3, 3])
    F = np.asarray(BB.read_acc(doc, binc, pr['indices']), np.int64).reshape(-1, 3)
    return out, F


# ---------------------------------------------------------------- pictures
def draw(meshes, size=420, yaw=0.0, centre=None, half=None):
    """flat-lit pictures of several meshes in one camera: [(V, F, rgb, alpha)]; later ones over earlier ones by depth,
    a mesh with alpha < 1 is laid over what lies behind it"""
    import gnm_head as GH
    allv = np.concatenate([m[0] for m in meshes])
    c, s = np.cos(yaw), np.sin(yaw)
    Rm = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])                     # the camera looks along -X at yaw 0 (at the face)
    if centre is None:
        lo, hi = allv.min(0), allv.max(0)
        centre, half = (lo + hi) / 2, (hi - lo)[1] * .54
    img = np.ones((size, size, 3))
    layers = []
    for V, F, rgb, alpha in meshes:
        p = (V - centre) @ Rm.T
        xy = np.c_[(-p[:, 2]) / half * size / 2 + size / 2, -p[:, 1] / half * size / 2 + size / 2]
        ids, bary, deep = GH.raster(xy, F, size, size, z=p[:, 0])
        fn = np.cross(p[F[:, 1]] - p[F[:, 0]], p[F[:, 2]] - p[F[:, 0]])
        fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
        L = np.array([.7, .5, -.3]) / np.linalg.norm([.7, .5, -.3])
        shade = np.clip(np.abs(fn @ L), 0, 1) * .7 + .3
        layers.append((ids, deep, np.where(ids[..., None] >= 0, shade[np.maximum(ids, 0)][..., None] * np.array(rgb), 0), alpha))
    solid = [l for l in layers if l[3] >= 1]
    best = np.full((size, size), -np.inf)
    for ids, deep, colr, _ in solid:
        m = (ids >= 0) & (deep > best)
        img[m], best[m] = colr[m], deep[m]
    for ids, deep, colr, alpha in layers:
        if alpha < 1:
            m = ids >= 0
            img[m] = img[m] * (1 - alpha) + colr[m] * alpha
    from PIL import Image
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))


def picture(body_doc, body_bin, person, path, title=''):
    """the person see-through with the body inside, front and side; the body alone; what pokes out marked red"""
    from PIL import Image, ImageDraw
    V, F = pose_glb(body_doc, body_bin)
    skin = np.ones(len(V), bool)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, F[:, k], fn)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    d, _ = person.signed(V, N)
    out = d > .005
    tri_out = out[F].all(1)
    ims = []
    for yaw in (0.0, np.pi / 2):
        ims.append(draw([(V, F[~tri_out], (.85, .62, .5), 1), (V, F[tri_out], (.9, .1, .1), 1),
                         (person.V, person.F, (.55, .6, .7), .35)], yaw=yaw,
                        centre=(person.V.min(0) + person.V.max(0)) / 2, half=person.height * .54))
    ims.append(draw([(V, F, (.85, .62, .5), 1)], yaw=0.0, centre=(person.V.min(0) + person.V.max(0)) / 2, half=person.height * .54))
    ims.append(draw([(person.V, person.F, (.75, .75, .78), 1)], yaw=0.0, centre=(person.V.min(0) + person.V.max(0)) / 2,
                    half=person.height * .54))
    w, h = ims[0].size
    sheet = Image.new('RGB', (w * len(ims), h + 22), 'white')
    for i, im in enumerate(ims):
        sheet.paste(im, (i * w, 22))
    ImageDraw.Draw(sheet).text((6, 4), title + '   front and side see-through (red: body outside the clothes by 5 mm+), the body, the person',
                               fill=(0, 0, 0))
    sheet.save(path)


def turned(body_doc, body_bin, side='l', degrees=120.0):
    """the forearm turned about its own line by `degrees` at the wrist, with the twist bones keyed and without them (as if the
    body had GNM's 64 joints only); returns pictures and the thinnest section of the forearm as a share of its rest thickness"""
    nodes = body_doc['nodes']
    byname = {n['name']: i for i, n in enumerate(nodes)}
    parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}

    def at(i):
        return np.array(nodes[i].get('translation', [0, 0, 0]), float) + (at(parent[i]) if i in parent else 0)
    wrist, elbow = at(byname[f'hand_{side}']), at(byname[f'arm_2_{side}'])
    ax = (wrist - elbow) / np.linalg.norm(wrist - elbow)
    name = f'turn_forearm_{side}_{int(degrees)}'
    anim = next((a for a in body_doc.get('animations', []) if a['name'] == name), None)
    if anim is None:
        add_clip(body_doc, body_bin, name, {f'hand_{side}': ax * np.radians(degrees)})
        twist(body_doc, body_bin)
        anim = next(a for a in body_doc['animations'] if a['name'] == name)
    V0, F = pose_glb(body_doc, body_bin)
    L = np.linalg.norm(wrist - elbow)
    tpos = (V0 - elbow) @ ax / L
    radial = lambda V: np.linalg.norm((V - elbow) - np.outer((V - elbow) @ ax, ax), axis=1)
    r0 = radial(V0)
    bins = [np.flatnonzero((tpos > a) & (tpos < a + .05) & (r0 < .06)) for a in np.arange(.5, 1.0, .05)]
    res, ims = {}, []
    for keys in (True, False):
        V, _ = pose_glb(body_doc, body_bin, anim, 1.0, keys=keys)
        rv = radial(V)
        res['with_twist_bones' if keys else 'without'] = round(100 * min(rv[b].mean() / r0[b].mean() for b in bins if len(b)), 1)
        ims.append(draw([(V, F, (.85, .62, .5), 1)], size=320, yaw=0.0, centre=elbow + ax * L * .8, half=.13))
    return ims, res


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    a.add_argument('cmd', choices=['fit', 'twist', 'check', 'setup'])
    a.add_argument('--model')
    a.add_argument('--out')
    a.add_argument('--picture')
    a.add_argument('--report')
    o = a.parse_args(argv)
    if o.cmd == 'setup':
        setup()
        return 0
    if o.cmd == 'check':
        p = find()
        print(f'GNM BODY: {p}' if p else f'GNM BODY: not on this computer; run: python -I tools/gnm_body.py setup')
        return 0 if p else 1
    if o.cmd == 'twist':
        doc, binc = rc.read_glb(o.model)
        n = twist(doc, binc)
        rc.write_glb(o.out or o.model, doc, binc)
        print(f'GNM BODY: {n} twist channels')
        return 0
    path = find()
    if not path:
        raise SystemExit('GNM BODY: the body model is not on this computer; run: python -I tools/gnm_body.py setup')
    body = Body(path)
    doc, binc = rc.read_glb(o.model)
    person = Person(doc, binc)
    x, R, t, soles, sec = fit(body, person)
    bdoc, bbin = write(body, x, R, t, o.out)
    rep = figures(body, person, x, R, t, soles, sec)
    if o.picture:
        picture(bdoc, bbin, person, o.picture, Path(o.model).stem)
    if o.report:
        Path(o.report).write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep))
    return 0


if __name__ == '__main__':
    sys.exit(main())
