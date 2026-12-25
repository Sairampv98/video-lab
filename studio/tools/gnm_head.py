"""A real face for a person built from pictures: Google's GNM head, fitted to the same pictures, in place of the carved one.

    python -I tools/gnm_head.py put --build BUILD_DIR --out person.glb [--model rigged.glb]
    python -I tools/gnm_head.py check            is GNM on this computer, and where
    python -I tools/gnm_head.py setup            get it: the program, its packages and the models (about 0.9 GB); needs git and Python 3.12 or newer

BUILD_DIR is the folder a `sheet3d build --character` wrote (front.png, its mask, the other views, model.sculpta, model.glb).
--model takes another version of that model, for example the one with edited bones; it must stand in the same place.
Takes about 25 seconds, on the CPU.

What it does
1. gen3d/adapters/gnm_fit.py finds the face in the pictures and fits the head to it, in GNM's own Python. Realistic people only: when the
   landmarks are not sure of the front picture (over 4.5; people have 1.5 to 3, a cartoon 6.7, a drawing 37) it stops with exit 4 and
   the model stays as it is, with its carved head.
2. The skull is kept under the hair, in space.
3. Skin texture from the front, angled, side and back pictures, each where it sees the skin best. What no picture shows (behind the hair,
   the closed lids, inside the lips) takes the colour of the skin around it.
4. The carved head is cut off along a plane under the jaw, where the neck is bare, and the new one is sewn to that very edge: the same
   points, normals and bone weights on both sides, so nothing opens when the neck bends.
5. New nodes on the model's own skeleton: head (skin), teeth, tongue, eye_l and eye_r on bones of their own, with ARKit's 52 face shapes (eyeBlinkLeft,
   jawOpen ...) on head, teeth and tongue. The iris has the colour of the picture.

GNM and its models are Apache-2.0. Folder: GNM_DIR, else <GEN3D_DIR>/gnm; in it GNM (the repo), venv and cache.
"""
import argparse, io, json, os, re, subprocess as sp, sys, tempfile, time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter1d, map_coordinates, maximum_filter
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import P  # noqa: E402
import bones as BB  # noqa: E402
import rig_clips as rc  # noqa: E402

REFUSE_OVER, LEAVE_OUT_OVER = 4.5, 6.5         # the landmarks' uncertainty: on the front picture, on the others
UNDER_HAIR = .004                              # metres from the outside of the hair down to the skull
BLEND = .05                                    # metres of skin, from the seam up, that take the old neck's form
VERSION = 1                      # one more when the same pictures give another head: the studio builds it again then
REPO, COMMIT = 'https://github.com/google/GNM.git', '69a73d4e70c0daacdb2af9e71cc8e52260868781'
PACKAGES = ('absl-py==2.5.1 ai-edge-litert==2.5.0 etils==1.15.0 immutabledict==4.3.1 jax==0.12.2 jaxlib==0.12.2 jaxtyping==0.3.11 numpy==2.5.5 opencv-python==5.1.0.95 '
            'opt_einsum==3.4.0 pillow==13.0.0 scipy==1.18.1 tqdm==4.70.2 typeguard==2.13.3 typing_extensions==4.16.0 importlib_resources').split()
FACE = ('orbital_region', 'brow_region', 'upper_lip', 'lower_lip', 'chin_region', 'nose_region', 'cheek_region', 'infraorbital_region', 'zygomatic_region')


def setup(log=print):
    """the program at the tested commit, a Python of its own with the tested packages, and the models it fetches itself (from Hugging Face)"""
    d = folder()
    d.mkdir(parents=True, exist_ok=True)

    def do(what, cmd, **kw):
        log(f'GNM HEAD: {what}')
        r = sp.run([str(x) for x in cmd], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=3600, **kw)
        if r.returncode:
            raise SystemExit(f'GNM HEAD: {what} failed\n{(r.stdout + r.stderr)[-1200:]}')
    if not (d / 'GNM' / 'gnm').is_dir():
        do(f'fetching {REPO}', ['git', 'clone', '--filter=blob:none', '--no-checkout', REPO, d / 'GNM'])
        do(f'taking the tested state {COMMIT[:7]}', ['git', '-C', d / 'GNM', 'checkout', '--detach', COMMIT])
    if not gnm_python():
        if sys.version_info < (3, 12):
            raise SystemExit('GNM HEAD: GNM needs Python 3.12 or newer; run this command with one')
        do('making its own Python', [sys.executable, '-m', 'venv', d / 'venv'])
    do('installing its packages', [gnm_python(), '-m', 'pip', 'install', '--quiet', '--disable-pip-version-check', *PACKAGES])
    (d / 'cache').mkdir(exist_ok=True)
    env = {**os.environ, 'GNM_CACHE_DIR': str(d / 'cache'), 'PYTHONPATH': str(d / 'GNM'), 'TF_CPP_MIN_LOG_LEVEL': '3'}
    do('fetching the models', [gnm_python(), HERE.parent / 'gen3d' / 'adapters' / 'gnm_fit.py', '--fetch'], env=env)
    log(f'GNM HEAD: ready in {d}')


class Refused(Exception):
    """this character keeps the head it has"""


# ---------------------------------------------------------------- GNM on this computer
def folder():
    base = os.environ.get('GEN3D_DIR') or P('GEN3D_DIR', '') or Path(P('STUDIO_OUT')) / 'models' / 'gen3d'
    return Path(os.environ.get('GNM_DIR') or P('GNM_DIR', '') or Path(base) / 'gnm')


def gnm_python():
    d = folder() / 'venv'
    return next((p for p in (d / 'Scripts' / 'python.exe', d / 'bin' / 'python') if p.exists()), None)


def ready():
    return bool(gnm_python() and (folder() / 'GNM' / 'gnm').is_dir() and (folder() / 'cache').is_dir())


# ---------------------------------------------------------------- the build and the fit
def read_build(build):
    """the height and the pictures of a sheet3d build: [{name, picture, mask, yaw}]"""
    build = Path(build)
    src = build / 'model.sculpta'
    if not src.exists():
        raise SystemExit(f'GNM HEAD: {build} is no sheet3d build (no model.sculpta)')
    t = src.read_text(encoding='utf-8')
    height = float(re.search(r'^H = ([\d.]+)', t, re.M)[1])
    views = [('front', 0.), ('left', 90.), ('right', -90.), ('back', 180.)]
    paint = re.search(r'paint_views\(.*?angled=\[(.*?)\]', t)
    views += [(n, float(a)) for n, a in re.findall(r'\("(\w+)\.png", "[^"]*", (-?[\d.]+)\)', paint[1])] if paint else []
    out = [{'name': n, 'yaw': a, 'picture': str(build / f'{n}.png'), 'mask': str(build / f'{n}_mask.png')} for n, a in views]
    return height, [v for v in out if Path(v['picture']).exists() and Path(v['mask']).exists()]


def fit(job, out, log=print):
    """runs gnm_fit.py in GNM's own Python; the fitted head as a dict"""
    if not ready():
        raise SystemExit(f'GNM HEAD: GNM is not in {folder()}; run: python -I tools/gnm_head.py setup')
    jf = Path(out).with_suffix('.json')
    jf.write_text(json.dumps(job), encoding='utf-8')
    env = {**os.environ, 'GNM_CACHE_DIR': str(folder() / 'cache'), 'PYTHONPATH': str(folder() / 'GNM'), 'TF_CPP_MIN_LOG_LEVEL': '3',
           'OMP_NUM_THREADS': os.environ.get('OMP_NUM_THREADS', '3')}
    r = sp.run([str(gnm_python()), str(HERE.parent / 'gen3d' / 'adapters' / 'gnm_fit.py'), str(jf), str(out)], capture_output=True, text=True,
               encoding='utf-8', errors='replace', env=env, timeout=900)
    said = [x for x in r.stdout.splitlines() if x.startswith('GNM')]
    for x in said[:-1] if r.returncode == 4 else said:
        log(x)
    if r.returncode == 4:
        raise Refused(said[-1] if said else 'GNM refused')
    if r.returncode or not Path(out).exists():
        raise SystemExit(f'GNM HEAD: the fit failed (exit {r.returncode})\n{(r.stdout + r.stderr)[-1500:]}')
    with np.load(out) as z:
        return {k: z[k] for k in z.files}


class Head:
    """the fitted head: points, triangles, named groups"""
    def __init__(self, z):
        self.V, self.look = z['neutral'].astype(float), z['look'].astype(float)
        self.F, self.uv = z['triangles'], z['uv'].astype(float)
        self.names, self.G = [str(x) for x in z['group_names']], z['groups']
        self.shapes, self.shape_names = z['shapes'].astype(float), [str(x) for x in z['shape_names']]
        self.joints = dict(zip([str(x) for x in z['joint_names']], z['joints'].astype(float)))
        self.shift = {str(n): (float(y), s) for n, y, s in zip(z['views'], z['view_yaw'], z['view_shift'])}

    def g(self, *names):
        """points in any group with one of these names, or whose name ends so (cheek_region: left and right)"""
        m = np.zeros(len(self.V), bool)
        for i, n in enumerate(self.names):
            if n in names or any(n.endswith('_' + x) for x in names):
                m |= self.G[i]
        return m


# ---------------------------------------------------------------- small geometry
def raster(xy, tri, W, H, z=None):
    """which triangle covers the middle of each pixel (-1: none), where in it, and the depth there; the largest z wins"""
    q = xy[tri]
    lo = np.clip(np.ceil(q.min(1) - .5), 0, (W, H)).astype(np.int64)
    n = np.maximum(np.clip(np.floor(q.max(1) - .5), -1, (W - 1, H - 1)).astype(np.int64) - lo + 1, 0)
    e1, e2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
    area = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    use = np.flatnonzero((n.prod(1) > 0) & (abs(area) > 1e-12))
    ids, bary, deep = np.full(W * H, -1, np.int64), np.zeros((W * H, 3)), np.full(W * H, -np.inf)
    zt = np.zeros((len(tri), 3)) if z is None else z[tri]
    m = n[use].prod(1)
    for part in np.split(use, np.flatnonzero(np.diff(np.cumsum(m) // 3_000_000)) + 1):
        if not len(part):
            continue
        c = n[part].prod(1)
        t = np.repeat(part, c)
        k = np.arange(c.sum()) - np.repeat(np.cumsum(c) - c, c)
        x, y = lo[t, 0] + k % n[t, 0], lo[t, 1] + k // n[t, 0]
        dx, dy = x + .5 - q[t, 0, 0], y + .5 - q[t, 0, 1]
        b = (dx * e2[t, 1] - dy * e2[t, 0]) / area[t]
        a = (dy * e1[t, 0] - dx * e1[t, 1]) / area[t]
        ok = (a >= -1e-6) & (b >= -1e-6) & (a + b <= 1 + 1e-6)
        t, at, a, b = t[ok], (y * W + x)[ok], a[ok], b[ok]
        w = np.stack([1 - a - b, b, a], 1)
        d = (w * zt[t]).sum(1)
        o = np.argsort(d, kind='stable')
        o = o[d[o] >= deep[at[o]]]
        ids[at[o]], bary[at[o]], deep[at[o]] = t[o], w[o], d[o]
    return ids.reshape(H, W), bary.reshape(H, W, 3), deep.reshape(H, W)


def normals(V, F):
    n = np.zeros_like(V)
    c = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for k in range(3):
        np.add.at(n, F[:, k], c)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


def edges(F):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    return np.unique(e, axis=0)


def soft(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def split(A, F, s):
    """a mesh cut where s (one value for each point) is 0, without a gap: points with all their values A, triangles, and s; every triangle is on
    one side of the cut afterwards"""
    s = np.where(abs(s) < 1e-7, 1e-7, s)
    mixed = np.ptp(np.sign(s[F]), axis=1) > 0
    T = F[mixed]
    if not len(T):
        return A, F, s
    lone = np.argmax(np.sign(s[T]) != np.sign(np.sign(s[T]).sum(1))[:, None], axis=1)      # the corner that is alone on its side
    T = np.stack([T[np.arange(len(T)), (lone + k) % 3] for k in range(3)], 1)
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [0, 2]]]), 1)
    u, at = np.unique(e, axis=0, return_inverse=True)
    at = at.ravel() + len(A)
    f = (s[u[:, 0]] / (s[u[:, 0]] - s[u[:, 1]]))[:, None]
    ab, ac = at[:len(T)], at[len(T):]
    new = np.concatenate([np.stack([T[:, 0], ab, ac], 1), np.stack([ab, T[:, 1], T[:, 2]], 1), np.stack([ab, T[:, 2], ac], 1)])
    return np.concatenate([A, A[u[:, 0]] * (1 - f) + A[u[:, 1]] * f]), np.concatenate([F[~mixed], new]), np.r_[s, np.zeros(len(u))]


def weld(V):
    """for each point the number of its place: points that lie on one another share it"""
    return np.unique(np.round(V / 1e-6).astype(np.int64), axis=0, return_inverse=True)[1].ravel()


def loops(F, on, w):
    """the closed lines of the edges that only one of these triangles has and whose ends are both on the cut, in the triangles' own direction: lists of point
    numbers. w: place numbers from weld()"""
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    e = e[on[e].all(1) & (w[e[:, 0]] != w[e[:, 1]])]
    k = w[e]
    both = {(a, b) for a, b in k.tolist()}
    step = {a: (b, p) for (a, b), p in zip(k.tolist(), e[:, 0].tolist()) if (b, a) not in both}
    out = []
    while step:
        a, (b, p) = next(iter(step.items()))
        line = []
        while a in step:
            b, p = step.pop(a)
            line.append(p)
            a = b
        if len(line) > 8:
            out.append(np.array(line))
    return out


class Cut:
    """a plane under the jaw, higher behind than in front; angles and radii in it are taken around the neck"""
    def __init__(self, tilt, level, centre):
        t = np.radians(tilt)
        self.tilt, self.level, self.n = tilt, level, np.array([np.sin(t), np.cos(t), 0])
        self.a, self.b = np.array([np.cos(t), -np.sin(t), 0]), np.array([0, 0, 1.])
        self.c = centre + self.n * (level - centre @ self.n)

    def above(self, V):
        return V @ self.n - self.level

    def polar(self, V):
        x, y = (V - self.c) @ self.a, (V - self.c) @ self.b
        return np.arctan2(y, x), np.hypot(x, y)

    def ring(self, V, F):
        """the outline of a mesh in the plane, as a radius for each of 360 degrees (the outermost), or None"""
        s = self.above(V)
        e = edges(F)
        e = e[(s[e[:, 0]] > 0) != (s[e[:, 1]] > 0)]
        if len(e) < 12:
            return None
        f = (s[e[:, 0]] / (s[e[:, 0]] - s[e[:, 1]]))[:, None]
        return ring_of(*self.polar(V[e[:, 0]] * (1 - f) + V[e[:, 1]] * f))


def ring_of(th, r):
    o = np.argsort(th)
    return np.interp(np.radians(np.arange(360) - 180.), th[o], r[o], period=2 * np.pi)


def at_angle(ring, th):
    return np.interp(np.degrees(th) + 180, np.arange(361), np.r_[ring, ring[:1]])


# ---------------------------------------------------------------- the model as it came
class Old:
    """the mesh `body` of the model: its first part with a colour for each point, and the hair"""
    def __init__(self, path):
        self.m = BB.Model(str(path))
        d = self.m.doc
        self.node = next((i for i, n in enumerate(d['nodes']) if n.get('name') == 'body' and 'mesh' in n), None)
        if self.node is None:
            raise SystemExit('GNM HEAD: the model has no node "body"; this tool is for a person built with sheet3d')
        if any(n.get('name') in ('teeth', 'eye_l') for n in d['nodes']):
            raise SystemExit('GNM HEAD: this model has a face of its own already')
        self.prim = d['meshes'][d['nodes'][self.node]['mesh']]['primitives'][0]
        a = self.prim['attributes']
        self.V, self.N = self.get(a['POSITION']), self.get(a['NORMAL'])
        self.F = self.get(self.prim['indices']).astype(np.int64).reshape(-1, 3)
        self.uv = self.get(a['TEXCOORD_0']) if 'TEXCOORD_0' in a else np.zeros((len(self.V), 2))
        self.col = self.get(a['COLOR_0'])[:, :3] if 'COLOR_0' in a else np.ones((len(self.V), 3))
        nj = len(d['skins'][0]['joints'])
        self.W = np.zeros((len(self.V), nj))
        J, W = self.get(a['JOINTS_0']).astype(int), self.get(a['WEIGHTS_0'])
        for k in range(4):
            np.add.at(self.W, (np.arange(len(J)), J[:, k]), W[:, k])
        self.hair = [(self.get(p['attributes']['POSITION']), self.get(p['indices']).astype(np.int64).reshape(-1, 3))
                     for n in d['nodes'] if n.get('name') == 'hair' and 'mesh' in n for p in d['meshes'][n['mesh']]['primitives']]
        self.seen = self.colours()

    def get(self, i):
        return np.array(rc.accessor(self.m.doc, self.m.binc, i), float)

    def colours(self):
        """what colour each point of the body is on the screen (sRGB, 0..1): texture times point colour"""
        d = self.m.doc
        mat = d['materials'][self.prim['material']]['pbrMetallicRoughness'] if 'material' in self.prim else {}
        c = self.col * np.array(mat.get('baseColorFactor', [1, 1, 1, 1]))[:3]
        if 'baseColorTexture' in mat:
            im = d['images'][d['textures'][mat['baseColorTexture']['index']]['source']]
            v = d['bufferViews'][im['bufferView']]
            o = v.get('byteOffset', 0)
            t = np.asarray(Image.open(io.BytesIO(bytes(self.m.binc[o:o + v['byteLength']]))).convert('RGB')) / 255.
            x = np.clip((self.uv * (t.shape[1], t.shape[0])).astype(int), 0, (t.shape[1] - 1, t.shape[0] - 1))
            c = c * linear(t[x[:, 1], x[:, 0]])
        return srgb(c)


def linear(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


# ---------------------------------------------------------------- 2. the skull under the hair
def outside_of_hair(old, c, steps=2):
    """for directions p - c: how far out the hair reaches there (0: no hair), and the same with the edges of the hair widened by 6 degrees"""
    u = np.array([-.5, .85, 0]) / np.hypot(.5, .85)            # the map's middle is the back of the crown, its rim the throat, where no hair is
    a = np.array([u[1], -u[0], 0])

    def spot(p):
        d = p - c
        r = np.maximum(np.linalg.norm(d, axis=1), 1e-9)
        x, y, z = d @ a, d[:, 2], d @ u
        ang = np.degrees(np.arccos(np.clip(z / r, -1, 1))) / np.maximum(np.hypot(x, y), 1e-9)
        return np.c_[x * ang + 180, y * ang + 180] * steps, r, z / r
    far = np.zeros((360 * steps, 360 * steps))
    for V, F in old.hair:
        q, r, z = spot(V)
        f = F[(z[F] > -.87).all(1) & (r[F] < .25).all(1)]
        got = raster(q, f, 360 * steps, 360 * steps, r)[2]
        far = np.maximum(far, np.where(np.isfinite(got), got, 0))
    away, at = distance_transform_edt(far == 0, return_indices=True)
    wide = np.where(away < 6 * steps, far[at[0], at[1]], 0)

    def look(p):
        q, r, _ = spot(p)
        i, j = np.clip(q[:, 1].astype(int), 0, len(far) - 1), np.clip(q[:, 0].astype(int), 0, len(far) - 1)
        return far[i, j], wide[i, j], r
    return look


def spread(F, n, known, value, weight=1e6):
    """values at some points, run out smoothly over the mesh to all the others"""
    E = edges(F)
    A = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n))
    A = (A + A.T).tocsr()
    hold = weight * known + 1e-9
    v = value * known if value.ndim == 1 else value * np.reshape(known, (-1, 1))
    return splu((diags(np.asarray(A.sum(1)).ravel() + hold) - A).tocsc()).solve(weight * v)


def tuck_skull(h, old, log=print):
    """points of the skull that would come through the hair go under it, and the skin around gives way softly"""
    if not old.hair:
        return
    skin = h.g('skin_exterior')
    ears = h.g('ears')
    c = np.array([h.V[skin & ~h.g('hockey_mask')][:, 0].mean(), h.V[ears][:, 1].mean() + .02, h.V[skin][:, 2].mean()])
    far, wide, r = outside_of_hair(old, c)(h.V)
    up = skin & (h.V[:, 1] > c[1] - .05) & ~h.g(*FACE)
    for side in (-1, 1):                                       # an ear that the hair covers goes under it too; one that shows stays as it is
        ear = ears & (np.sign(h.V[:, 2] - c[2]) == side)
        if (far[ear] > r[ear] - .015).mean() < .85:
            up &= ~ear
    room = np.where(far > 0, far - UNDER_HAIR, np.where(wide > 0, wide - .001, np.inf))      # beside the hair's edge no higher than the hair
    push = np.where(up, np.clip(r - room, 0, .04), 0)
    F = h.F[skin[h.F].all(1)]
    near = cKDTree(h.V[push > 0]).query(h.V)[0] if (push > 0).any() else np.full(len(r), 1.)
    x = np.maximum(spread(F, len(r), (push > 0) | ~up | (near > .045), push), push)
    h.V -= (h.V - c) / r[:, None] * x[:, None]
    far, _, r = outside_of_hair(old, c)(h.V)
    log(f'GNM HEAD: the skull went under the hair by up to {1000 * x.max():.0f} mm; {int((up & (far > 0) & (r > far)).sum())} points still come through')


def lids_over_eyes(h, log=print):
    """the shapes were made for the average head: on this one a lid that shuts can cut through the eyeball. Each point of the lids
    keeps .6 mm from the eye, at every strength of a shape"""
    worst = 0
    for side in ('left', 'right'):
        ball = h.V[h.g(f'{side}_eye') & h.g('eye_exteriors')]
        c = h.joints[f'{side}_eye']
        lid = np.flatnonzero(h.g('skin_exterior', 'eye_sockets') & (np.linalg.norm(h.V - c, axis=1) < .034) & (h.V[:, 0] > c[0]))
        r_ball = np.linalg.norm(ball - c, axis=1)
        tree = cKDTree((ball - c) / r_ball[:, None])

        def lack(p):
            """how far points must go out to clear the eye, and which way"""
            r = np.linalg.norm(p - c, axis=1)
            d = (p - c) / r[:, None]
            x, k = tree.query(d, k=4)
            w = 1 / np.maximum(x, 1e-4)
            return np.maximum((w * r_ball[k]).sum(1) / w.sum(1) + .0006 - r, 0), d
        out = h.g('skin_exterior')[lid]                        # the skin outside must clear the eye, the lining behind it need not
        own = lack(h.V[lid])[0]
        for i in range(len(h.shapes)):
            d = h.shapes[i][lid]
            if abs(d).max() < 1e-4:
                continue
            for s in (.35, .5, .65, .8, 1.):
                gap, way = lack(h.V[lid] + s * h.shapes[i][lid])
                more = np.where(out & (np.linalg.norm(d, axis=1) > 1e-4), np.maximum(gap - own * (1 - s), 0), 0)
                h.shapes[i][lid] += way * (more / s)[:, None]
                worst = max(worst, float(more.max()))
    log(f'GNM HEAD: lids lifted off the eyes by up to {1000 * worst:.1f} mm where a shape went through')


# ---------------------------------------------------------------- 3. the skin texture
class Painter:
    """the colour the pictures show at a point of the skin, and how much that is worth"""
    def __init__(self, h, old, views, height, cut):
        self.h, self.cams = h, []
        self.S = h.V + h.look                                  # the face as it looks in the pictures
        skin, eyes = h.g('skin_exterior'), h.g('eye_exteriors')
        n = len(self.S)
        # what stands in the way of the skin: the head itself, the eyes, the hair, the clothes under the cut
        below = old.F[(cut.above(old.V)[old.F] < -.004).all(1)]
        V, F, kind = [self.S], [h.F[skin[h.F].all(1) | eyes[h.F].all(1)]], [np.where(eyes[h.F[skin[h.F].all(1) | eyes[h.F].all(1)]].all(1), 1, 0)]
        for v, f, k in [(old.V, below, 2)] + [(v, f, 3) for v, f in old.hair]:
            F.append(f + sum(len(x) for x in V)), V.append(v), kind.append(np.full(len(f), k))
        V, F, kind = np.concatenate(V), np.concatenate(F), np.concatenate(kind)
        whole = np.concatenate([old.V] + [v for v, _ in old.hair])
        nose = self.S[h.g('nose_region')][:, 0].max()
        tones, hair = [], []
        for v in views:
            im = Image.open(v['picture']).convert('RGB')
            W, H = im.size
            m = height / H
            yaw, shift = h.shift.get(v['name'], (np.radians(v['yaw']), None))
            right, ahead = np.array([-np.sin(yaw), 0, -np.cos(yaw)]), np.array([np.cos(yaw), 0, -np.sin(yaw)])
            if shift is None:                                  # no face in this picture: the model's outline lies on the picture's
                x = np.flatnonzero((np.asarray(Image.open(v['mask']).convert('L').resize(im.size)) > 127).any(0))
                u = whole @ right
                shift = np.array([((x[0] + x[-1] + 1) / 2 - W / 2) * m - (u.min() + u.max()) / 2, 0.])
            k, top = 2, min(H, int(np.ceil((height - self.S[skin][:, 1].min() + .02) / m)))         # finer than the picture, and only the head's part of it
            put = lambda p, r=right, s=shift, m=m, W=W: np.c_[(p @ r + s[0]) / m + W / 2, (height - p[:, 1] - s[1]) / m]
            seen, _, deep = raster(put(V) * k, F, W * k, top * k, V @ ahead)
            mask = np.pad(np.asarray(Image.open(v['mask']).convert('L').resize(im.size))[:top] > 127, ((3, 0), (3, 3)))
            edge = distance_transform_edt(mask)[3:, 3:-3]
            sort = np.where(seen >= 0, kind[seen], -1)
            pic = np.asarray(im.crop((0, 0, W, top)).resize((W * 3, top * 3), Image.LANCZOS)) / 255.
            raw = np.asarray(im)[:top] / 255.
            if abs(v['yaw']) <= 90:
                hair.append(raw[(sort[::k, ::k] == 3) & (edge > 3)])
            self.cams.append(dict(put=put, ahead=ahead, deep=maximum_filter(deep, 3), pic=pic, edge=edge, k=k, m=m, yaw=yaw, name=v['name'],
                                  eye=distance_transform_edt(sort != 1) / k if (sort == 1).any() else None))
        self.hair = np.median(np.concatenate(hair), 0) if hair and sum(map(len, hair)) > 50 else None
        near = h.g('left_cheek_region', 'right_cheek_region', 'nose_region')
        c, w = self.look(self.S[near], normals(self.S, h.F[skin[h.F].all(1)])[near])
        self.tone = np.median(c[w > .2], 0) if (w > .2).any() else np.array([.8, .6, .5])
        self.nose = nose

    def look(self, p, n):
        """colour (sRGB) and worth of points p with normals n"""
        col, sure = np.zeros((len(p), 3)), np.zeros(len(p))
        for c in self.cams:
            q = c['put'](p)
            face = np.clip(n @ c['ahead'], 0, 1)
            H, W = c['edge'].shape
            i, j = np.clip(q[:, 0].astype(int), 0, W - 1), np.clip(q[:, 1].astype(int), 0, H - 1)
            a, b = np.clip((q[:, 0] * c['k']).astype(int), 0, W * c['k'] - 1), np.clip((q[:, 1] * c['k']).astype(int), 0, H * c['k'] - 1)
            free = c['deep'][b, a] <= p @ c['ahead'] + .003
            inside = (q[:, 1] >= 0) & (q[:, 1] < H) & (q[:, 0] >= 0) & (q[:, 0] < W)
            w = face ** 6 * free * inside * np.clip((c['edge'][j, i] - 1) / 2, 0, 1)
            if c['eye'] is not None:                           # the eye's white and its lashes stay off the lids
                w = w * np.clip(c['eye'][b, a] - max(1.2, .0015 / c['m']), 0, 1)
            x = np.stack([map_coordinates(c['pic'][:, :, k], [q[:, 1] * 3 - .5, q[:, 0] * 3 - .5], order=1, mode='nearest') for k in range(3)], 1)
            col += x * w[:, None]
            sure += w
        return col / np.maximum(sure, 1e-9)[:, None], sure


def bake(h, old, views, height, cut, size, log=print):
    """the skin's picture (size x size, sRGB 0..1), laid out as GNM's own UVs have it"""
    paint = Painter(h, old, views, height, cut)
    skin = h.g('skin', 'skin_exterior', 'mouth_sock', 'eye_sockets') & ~h.g('eyes', 'teeth', 'gums', 'tongue')
    F, uv = h.F[skin[h.F].all(1)], h.uv[skin[h.F].all(1)]
    N = normals(paint.S, F)
    calm = h.g(*FACE, 'parotid_region')
    out = h.g('skin_exterior')
    # one colour for each point first; where no picture sees the skin it flows in from around
    col, sure = paint.look(paint.S, N)
    sure = np.where(out, sure, 0)
    known = soft((sure - .02) / .2)
    under = np.zeros(len(h.V), bool)
    if old.hair and paint.hair is not None:                    # the scalp has the hair's colour
        d = np.full(len(h.V), 1.)
        for V, _ in old.hair:
            d = np.minimum(d, cKDTree(V).query(h.V, distance_upper_bound=.05)[0])
        ear = h.V[h.g('ears')]
        under = out & ~calm & ~h.g('ears') & (d < .014) & ((h.V[:, 1] > ear[:, 1].max()) | (h.V[:, 0] < ear[:, 0].min()))
        col[under], known[under] = .85 * paint.hair + .15 * paint.tone * paint.hair.mean(), 1
    want = col.copy()
    pull = np.maximum(known, 3e-6)
    want[known < 1e-5] = paint.tone
    for s in ('left', 'right'):                                # a shut lid is as light as the skin under the eye, not as dark as the brow over it
        c = h.joints[f'{s}_eye']
        under_eye = h.g(f'{s}_infraorbital_region') & (known > .5)
        lid = (np.linalg.norm(h.V - c, axis=1) < .024) & (h.V[:, 0] > c[0]) & (known < .3)
        if under_eye.any():
            want[lid], pull[lid] = .93 * np.median(col[under_eye], 0), .02
    fill = spread(F, len(h.V), pull, want, 30.)
    fill[h.g('mouth_sock') & ~out] = (.36, .13, .13)
    # then every texel
    ids, b, _ = raster(uv.reshape(-1, 2) * (size, -size) + (0, size), np.arange(len(F) * 3).reshape(-1, 3), size, size)
    y, x = np.nonzero(ids >= 0)
    t, w = F[ids[y, x]], b[y, x]
    mix = lambda A: np.einsum('ij,ij...->i...', w, A[t])
    n = mix(N)
    c, s = paint.look(mix(paint.S), n / np.linalg.norm(n, axis=1)[:, None])
    k = (soft((s - .02) / .2) * (mix(out.astype(float)) > .99) * (1 - mix(under.astype(float))))[:, None]
    img = np.zeros((size, size, 3))
    img[y, x] = c * k + mix(fill) * (1 - k)
    img[y, x] *= lash_line(h, mix(h.V))[:, None]
    gone = distance_transform_edt(ids < 0, return_distances=False, return_indices=True)       # colour runs over the edges of the layout
    log(f'GNM HEAD: skin texture {size} x {size}; {100 * (k > .5).mean():.0f}% of it seen in a picture')
    return img[gone[0], gone[1]], paint


def lash_line(h, p):
    """the skin is darker along the lids' edges, more on the upper one"""
    out = np.ones(len(p))
    for s in ('left', 'right'):
        rim, up = lid_rims(h, s)
        for r, dark in ((rim[up], .5), (rim[~up], .25)):
            if len(r):
                out *= 1 - dark * (1 - soft(cKDTree(h.V[r]).query(p, distance_upper_bound=.004)[0] / .0016))
    return out


def lid_rims(h, side):
    """the points along the edges of an eye's lids, where the skin outside turns into the socket, and which of them are on the upper lid"""
    eye = h.V[h.g(f'{side}_eye') & h.g('eye_exteriors')]
    c, r = eye.mean(0), np.ptp(eye[:, 1]) / 2
    a, b = h.g('skin_exterior') & ~h.g('eye_sockets'), h.g('eye_sockets')
    e = edges(h.F)
    e = np.concatenate([e, e[:, ::-1]])
    rim = np.unique(e[a[e[:, 0]] & b[e[:, 1]]][:, 0])
    rim = rim[np.linalg.norm(h.V[rim] - c, axis=1) < 2.2 * r]
    if not len(rim):
        return rim, np.zeros(0, bool)
    v = h.V[rim]
    z = v[:, 2]
    lo, hi = np.argmin(z), np.argmax(z)                        # the two corners: what is over the line between them is the upper lid
    line = v[lo, 1] + (z - z[lo]) / max(z[hi] - z[lo], 1e-6) * (v[hi, 1] - v[lo, 1])
    return rim, v[:, 1] > line


# ---------------------------------------------------------------- the eyes
def iris_colour(h, paint):
    """the colour of the lower half of the iris in the front picture (the lid shades the upper half), between the pupil and the white"""
    cam = next(c for c in paint.cams if c['name'] == 'front')
    got = []
    for s in ('left', 'right'):
        i = h.g(f'{s}_eye') & h.g('irises')
        c, r = paint.S[i].mean(0), np.ptp(h.V[i][:, 1]) / 2
        a, d = np.meshgrid(np.radians(np.arange(180, 361, 10)), r * np.array([.55, .65, .75]))
        p = c + np.stack([np.zeros(a.size), (np.sin(a) * d).ravel(), (np.cos(a) * d).ravel()], 1)
        q = cam['put'](p)
        got.append(np.stack([map_coordinates(cam['pic'][:, :, k], [q[:, 1] * 3 - .5, q[:, 0] * 3 - .5], order=1, mode='nearest') for k in range(3)], 1))
    c = np.median(np.concatenate(got), 0)
    lum = c.mean()
    c = np.clip(lum + (c - lum) * 1.35, .02, 1)                # small in the picture, so skin and shade are mixed in: a little more colour
    return c * np.clip(lum, .2, .5) / max(lum, 1e-3)


def eye_mesh(h, side):
    """points, triangles, UVs of one eyeball (the clear surface, painted), its centre and the sizes of iris and pupil as angles"""
    use = h.g(f'{side}_eye') & h.g('eye_exteriors')
    F = h.F[use[h.F].all(1)]
    ids = np.unique(F)
    V, F = h.V[ids], np.searchsorted(ids, F)
    c = h.joints[f'{side}_eye']
    iris, pupil = h.V[h.g(f'{side}_eye') & h.g('irises')], h.V[h.g(f'{side}_eye') & h.g('pupils')]
    axis = iris.mean(0) - c
    axis /= np.linalg.norm(axis)
    d = V - c
    d /= np.linalg.norm(d, axis=1)[:, None]
    up = np.array([0, 1., 0]) - axis[1] * axis
    up /= np.linalg.norm(up)
    ang = np.arccos(np.clip(d @ axis, -1, 1))
    x, y = d @ np.cross(axis, up), d @ up
    r = ang / np.pi / np.maximum(np.hypot(x, y), 1e-9) * .5
    size = lambda p: float(np.quantile(np.arccos(np.clip((p - c) @ axis / np.linalg.norm(p - c, axis=1), -1, 1)), .98))
    return V, F, np.c_[.5 + x * r, .5 - y * r], c, size(iris), size(pupil)


def eye_picture(colour, iris, pupil, tone, size=512):
    """the eye laid flat, the pupil in the middle: iris with fibres and a dark edge, a white that is not white and darker under the lids"""
    y, x = (np.mgrid[:size, :size] + .5) / size * 2 - 1
    a, th = np.hypot(x, y) * np.pi, np.arctan2(y, x)
    rng = np.random.default_rng(5)
    fibre = np.interp(th, np.linspace(-np.pi, np.pi, 721), gaussian_filter1d(rng.random(721), 1.2, mode='wrap') - .5)
    u = np.clip((a - pupil) / (iris - pupil), 0, 1)
    c = colour * (1.15 - .25 * u + .9 * fibre * (1 - .5 * u))[..., None]
    c = c * (1 - .65 * soft((u - .78) / .22))[..., None]
    white = np.array([.80, .775, .755]) * .85 + tone * .15 * .9
    white = white * (1 - .30 * soft((abs(y) * np.pi - .32) / .5) - .22 * soft((abs(x) * np.pi - .55) / .6))[..., None]
    white = white * (1, .985, .975)
    k = soft((a - iris) / (.12 * iris) + .5)[..., None]
    out = c * (1 - k) + white * k
    p = soft((a - pupil) / (.12 * pupil) + .5)[..., None]
    return np.clip(np.array([.015, .013, .012]) * (1 - p) + out * p, 0, 1)


# ---------------------------------------------------------------- 4. the cut and the seam
def choose_cut(h, old, tone):
    """the plane under the jaw where most of the old neck's outline is bare skin"""
    jaw = h.V[h.g('chin_region', 'parotid_region', 'cheek_region')]
    skin = h.g('skin_exterior')
    F = h.F[skin[h.F].all(1)]
    neck = h.joints['neck'] * (1, 1, 0) + (0, 0, h.V[skin][:, 2].mean())
    tint = lambda c: c / np.maximum(c.sum(-1, keepdims=True), 1e-6)
    best = None
    for tilt in (15, 20, 10, 25, 5, 30, 0):
        c = Cut(tilt, 0., neck)
        cut = Cut(tilt, float((jaw @ c.n).min()) - .008, neck)
        ring = cut.ring(h.V, F)
        if ring is None or ring.max() > .11:
            continue
        near = (abs(cut.above(old.V)) < .004) & (cut.polar(old.V)[1] < 1.35 * at_angle(ring, cut.polar(old.V)[0]))
        if near.sum() < 40:
            continue
        x = old.seen[near]
        bare = (np.linalg.norm(tint(x) - tint(tone), axis=1) < .075) & (x.sum(1) > .35 * tone.sum())
        th = ((np.degrees(cut.polar(old.V[near])[0]) + 180) // 10).astype(int) % 36
        share = np.mean([bare[th == k].mean() for k in range(36) if (th == k).any()])
        if best is None or share > best[0] + .03:
            best = (share, cut, ring)
    if best is None:
        raise Refused('GNM HEAD refused: no place under the jaw where the neck can be cut')
    return best


def behead(old, cut, ring):
    """the old model without its head: cut open along the plane. All values of its points, triangles, the line of the cut (point numbers, in turn)"""
    A = np.concatenate([old.V, old.N, old.uv, old.col, old.W, old.seen], 1)
    A, F, s = split(A, old.F, cut.above(old.V))
    w = weld(A[:, :3])
    up = s[F].max(1) > 1e-9
    on = s == 0
    lines = loops(F[~up], on, w)
    inside = []
    for line in lines:
        th, r = cut.polar(A[line, :3])
        if abs(np.unwrap(np.r_[th, th[:1]])[-1] - th[0]) > 6:   # once around the neck
            inside.append((float(np.median(r / at_angle(ring, th))), line))
    if not inside:
        raise Refused('GNM HEAD refused: the cut under the jaw does not go around the neck')
    line = min(inside, key=lambda x: abs(np.log(x[0])))[1]
    # everything above the plane that hangs on this line goes; a collar that stands by itself stays
    U = w[F[up]]
    n = w.max() + 1
    g = coo_matrix((np.ones(2 * len(U)), (np.r_[U[:, 0], U[:, 1]], np.r_[U[:, 1], U[:, 2]])), (n, n))
    part = connected_components(g, directed=False)[1]
    gone = np.isin(part[U[:, 0]], np.unique(part[w[line]]))
    head = np.unique(F[up][gone])
    F = np.concatenate([F[~up], F[up][~gone]])
    return A, F, line, A[head, :3]


def to_neck(h, cut, mine, theirs):
    """the skin near the cut takes the form of the old neck; the distance of each point from the cut, along the skin"""
    skin = h.g('skin_exterior')
    F = h.F[skin[h.F].all(1)]
    E = edges(F)
    s = cut.above(h.V)
    L = np.linalg.norm(h.V[E[:, 0]] - h.V[E[:, 1]], axis=1)
    n = len(h.V)
    A = coo_matrix((np.r_[L, abs(s) + 1e-9], (np.r_[E[:, 0], np.full(n, n)], np.r_[E[:, 1], np.arange(n)])), (n + 1, n + 1)).tolil()
    cross = np.zeros(n, bool)
    c = E[(s[E[:, 0]] > 0) != (s[E[:, 1]] > 0)]
    cross[c.ravel()] = True
    A[n, np.flatnonzero(~cross)] = 0                           # only the points at the cut start at their height over it
    far = dijkstra(A.tocsr(), directed=False, indices=n)[:n]
    far = np.where(s <= 0, 0, far)
    far[~np.isfinite(far)] = 1
    th, _ = cut.polar(h.V)
    d = (theirs - mine)
    d = gaussian_filter1d(d, 2, mode='wrap')
    d = at_angle(d, th) * soft(1 - far / BLEND) * skin
    h.V += (np.cos(th)[:, None] * cut.a + np.sin(th)[:, None] * cut.b) * d[:, None]
    return far


def sew(th_a, th_b):
    """triangles between two closed lines with n and m points, both in rising angle: pairs (line, point)"""
    n, m = len(th_a), len(th_b)
    i = j = 0
    out = []
    a, b = np.r_[th_a, th_a[0] + 2 * np.pi], np.r_[th_b, th_b[0] + 2 * np.pi]
    while i < n or j < m:
        if j == m or (i < n and a[i + 1] <= b[j + 1]):
            out.append(((0, i % n), (0, (i + 1) % n), (1, j % m)))
            i += 1
        else:
            out.append(((1, (j + 1) % m), (1, j % m), (0, i % n)))
            j += 1
    return out


# ---------------------------------------------------------------- 5. the model
def four(W):
    """the four strongest bones of each point"""
    j = np.argsort(-W, 1, kind='stable')[:, :4]
    w = np.take_along_axis(W, j, 1)
    w = np.where(w > 1e-4, w, 0)
    w /= np.maximum(w.sum(1), 1e-9)[:, None]
    return np.where(w > 0, j, 0), w


class Writer:
    def __init__(self, doc, binc):
        self.doc, self.binc = doc, binc
        self.skin = doc['nodes'][next(i for i, n in enumerate(doc['nodes']) if n.get('name') == 'body' and 'mesh' in n)]['skin']

    def raw(self, a, kind, target=None):
        a = np.ascontiguousarray(a)
        while len(self.binc) % 4:
            self.binc.append(0)
        self.doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(self.binc), 'byteLength': a.nbytes, **({'target': target} if target else {})})
        self.binc.extend(a.tobytes())
        code = {np.dtype(np.float32): 5126, np.dtype(np.uint32): 5125, np.dtype(np.uint8): 5121, np.dtype(np.uint16): 5123}[a.dtype]
        self.doc['accessors'].append({'bufferView': len(self.doc['bufferViews']) - 1, 'componentType': code, 'count': len(a), 'type': kind})
        if kind == 'VEC3' and code == 5126 and len(a):
            self.doc['accessors'][-1].update(min=[float(x) for x in a.min(0)], max=[float(x) for x in a.max(0)])
        return len(self.doc['accessors']) - 1

    def moved(self, d):
        """a face shape: only the points that move are stored"""
        at = np.flatnonzero(abs(d).max(1) > 2e-6)
        self.doc['accessors'].append({'componentType': 5126, 'count': len(d), 'type': 'VEC3', 'min': np.minimum(d.min(0), 0).tolist(), 'max': np.maximum(d.max(0), 0).tolist()})
        i = len(self.doc['accessors']) - 1
        if len(at):
            spots, vals = [], []
            for a, into in ((at.astype(np.uint32), spots), (d[at].astype(np.float32), vals)):
                into.append(self.raw(a.reshape(len(a), -1), 'SCALAR' if a.ndim == 1 else 'VEC3'))
            # the two helper accessors only served to write their bytes
            iv, vv = (self.doc['accessors'][k[0]]['bufferView'] for k in (spots, vals))
            self.doc['accessors'] = self.doc['accessors'][:i + 1]
            self.doc['accessors'][i]['sparse'] = {'count': len(at), 'indices': {'bufferView': iv, 'componentType': 5125}, 'values': {'bufferView': vv}}
        return i

    def attributes(self, V, N, W, uv=None, col=None):
        j, w = four(W)
        a = {'POSITION': self.raw(V.astype(np.float32), 'VEC3', 34962), 'NORMAL': self.raw(N.astype(np.float32), 'VEC3', 34962)}
        if uv is not None:
            a['TEXCOORD_0'] = self.raw(uv.astype(np.float32), 'VEC2', 34962)
        if col is not None:
            a['COLOR_0'] = self.raw(col.astype(np.float32), 'VEC3', 34962)
        a['JOINTS_0'], a['WEIGHTS_0'] = self.raw(j.astype(np.uint8), 'VEC4', 34962), self.raw(w.astype(np.float32), 'VEC4', 34962)
        return a

    def material(self, name, rough, picture=None):
        pbr = {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0, 'roughnessFactor': rough}
        if picture is not None:
            b = io.BytesIO()
            Image.fromarray((np.clip(picture, 0, 1) * 255 + .5).astype(np.uint8)).save(b, 'PNG')
            while len(self.binc) % 4:
                self.binc.append(0)
            self.doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(self.binc), 'byteLength': len(b.getvalue())})
            self.binc.extend(b.getvalue())
            self.doc.setdefault('images', []).append({'bufferView': len(self.doc['bufferViews']) - 1, 'mimeType': 'image/png'})
            self.doc.setdefault('samplers', []).append({'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071})
            self.doc.setdefault('textures', []).append({'source': len(self.doc['images']) - 1, 'sampler': len(self.doc['samplers']) - 1})
            pbr['baseColorTexture'] = {'index': len(self.doc['textures']) - 1}
        self.doc['materials'].append({'name': name, 'pbrMetallicRoughness': pbr})
        return len(self.doc['materials']) - 1

    def node(self, name, F, attrs, material, shapes=None, shape_names=()):
        prim = {'attributes': attrs, 'indices': self.raw(F.reshape(-1, 1).astype(np.uint32), 'SCALAR', 34963), 'material': material}
        mesh = {'name': name, 'primitives': [prim]}
        if shapes is not None:
            prim['targets'] = [{'POSITION': self.moved(d)} for d in shapes]
            mesh['weights'] = [0.0] * len(shapes)
            mesh['extras'] = {'targetNames': list(shape_names)}
        self.doc['meshes'].append(mesh)
        self.doc['nodes'].append({'name': name, 'mesh': len(self.doc['meshes']) - 1, 'skin': self.skin})
        self.doc['scenes'][self.doc.get('scene', 0)]['nodes'].append(len(self.doc['nodes']) - 1)


def put(z, model, views, height, out, size=1024, log=print):
    """the fitted head z (what gnm_fit.py wrote) into a model"""
    t0 = time.time()
    h, old = Head(z), Old(model)
    names = old.m.names()
    if 'head' not in names or 'neck' not in names:
        raise SystemExit('GNM HEAD: the model has no bones "neck" and "head"')
    x = old.V[(old.V[:, 1] > h.V[h.g('chin_region')][:, 1].min()) & (abs(old.V[:, 2] - h.V[:, 2].mean()) < .05)]
    if not len(x) or abs(x[:, 0].max() - h.V[:, 0].max()) > .04:
        raise SystemExit('GNM HEAD: the model does not stand where its pictures are; --model must be a version of the same build')
    tuck_skull(h, old, log)
    lids_over_eyes(h, log)
    tone = Painter(h, old, [v for v in views if v['yaw'] == 0], height, Cut(15, -9., np.zeros(3))).tone
    share, cut, mine = choose_cut(h, old, tone)
    A, BF, line, head = behead(old, cut, mine)
    nj = old.W.shape[1]
    cV, cN, cU, cC, cW, cS = np.split(A, np.cumsum([3, 3, 2, 3, nj]), 1)
    log(f'GNM HEAD: neck cut {cut.tilt} degrees higher behind, at {cut.c[1]:.3f} m; {100 * share:.0f}% of the edge is bare skin')
    img, paint = bake(h, old, views, height, cut, size, log)
    th, r = cut.polar(cV[line])
    theirs = ring_of(th, r)
    far = to_neck(h, cut, mine, theirs)
    h.shapes *= np.where(h.g('skin'), soft((far - .002) / .03), 1)[None, :, None]        # no shape moves the neck's edge, it would open

    # the head's skin as a mesh with one point for each UV, cut along the plane
    skin = h.g('skin', 'skin_exterior', 'mouth_sock', 'eye_sockets') & ~h.g('eyes', 'teeth', 'gums', 'tongue')
    keep = skin[h.F].all(1)
    F0 = h.F[keep]
    corner = np.c_[F0.reshape(-1), np.round(h.uv[keep].reshape(-1, 2) * 1e6)].astype(np.int64)
    u, at = np.unique(corner, axis=0, return_inverse=True)
    of, F = u[:, 0], at.ravel().reshape(-1, 3)
    up = names.index('head')
    # near the seam the bones move the skin as they moved the old neck, further up all of it is the head
    near = cKDTree(old.V).query(h.V)[1]
    k = soft(far / .07)[:, None]
    W = old.W[near] * (1 - k) + np.eye(nj)[up] * k
    full = np.concatenate([h.V[of], u[:, 1:] / 1e6 * (1, -1) + (0, 1), W[of], h.shapes[:, of].transpose(1, 0, 2).reshape(len(of), -1)], 1)
    full, F, s = split(full, F, cut.above(h.V)[of])
    full[s == 0, 5 + nj:] = 0                                  # a point made on the cut lies between a still one and one that moves
    F = F[s[F].max(1) > 1e-9]
    w = weld(full[:, :3])
    ring = max(loops(F, s == 0, w), key=len)
    # sewn to the points of the old neck's edge
    ta, tb = cut.polar(full[ring, :3])[0], cut.polar(cV[line])[0]
    turn = lambda t: np.unwrap(np.r_[t, t[:1]])[-1] - t[0] > 0
    if not turn(ta):
        ring, ta, flip = ring[::-1], ta[::-1], True
    else:
        flip = False
    if not turn(tb):
        line, tb = line[::-1], tb[::-1]
    ring, ta = np.roll(ring, -np.argmin(ta)), np.roll(ta, -np.argmin(ta))
    line, tb = np.roll(line, -np.argmin(tb)), np.roll(tb, -np.argmin(tb))
    ta, tb = np.maximum.accumulate(ta), np.maximum.accumulate(tb)
    n0 = len(full)
    # exactly onto the old line, so that the strip between them has no width; one normal along it, half of each side
    o = np.r_[np.arange(len(line)), 0]
    x, y = (np.interp(ta, np.r_[tb, tb[0] + 2 * np.pi], ((cV[line] - cut.c) @ v)[o], period=2 * np.pi) for v in (cut.a, cut.b))
    twin = weld(full[:, :3])
    same = {k: i for i, k in enumerate(twin[ring])}
    also = np.flatnonzero((s == 0) & np.isin(twin, twin[ring]))      # the same places again, where the texture's layout is cut
    full[also, :3] = (cut.c + x[:, None] * cut.a + y[:, None] * cut.b)[[same[k] for k in twin[also]]]
    first = np.unique(twin, return_index=True)[1]
    n = normals(full[first, :3], twin[F])[twin]
    n_old = np.stack([np.interp(ta, np.r_[tb, tb[0] + 2 * np.pi], cN[line][o, k], period=2 * np.pi) for k in range(3)], 1)
    m = n[ring] + n_old / np.linalg.norm(n_old, axis=1)[:, None]
    m /= np.linalg.norm(m, axis=1)[:, None]
    ring_at, ring_turn = full[ring, :3].copy(), m - n[ring]
    edge_n = np.stack([np.interp(tb, np.r_[ta, ta[0] + 2 * np.pi], m[np.r_[np.arange(len(ring)), 0], k], period=2 * np.pi) for k in range(3)], 1)
    edge_n /= np.linalg.norm(edge_n, axis=1)[:, None]
    near_ring = np.abs((tb[:, None] - ta[None] + np.pi) % (2 * np.pi) - np.pi).argmin(1)
    extra = full[ring][near_ring]
    extra[:, :3], extra[:, 5:5 + nj] = cV[line], cW[line]
    full, n = np.concatenate([full, extra]), np.concatenate([n, edge_n - ring_turn[near_ring]])
    strip = np.array([[ring[i] if k == 0 else n0 + i for k, i in t] for t in sew(ta, tb)])
    # the line runs with the head's own triangles, so the strip runs against it
    strip = strip[:, ::-1] if not flip else strip
    F = np.concatenate([F, strip])
    k = weld(full[:, :3])[F]
    F = F[(k[:, 0] != k[:, 1]) & (k[:, 1] != k[:, 2]) & (k[:, 2] != k[:, 0])]
    used = np.unique(F)
    full, F, n = full[used], np.searchsorted(used, F), n[used]
    V, uv, W = full[:, :3], full[:, 3:5], full[:, 5:5 + nj]
    S = full[:, 5 + nj:].reshape(len(V), -1, 3).transpose(1, 0, 2)
    for P, N, tree, want in ((cV, cN, cKDTree(cV[line]), edge_n - cN[line] / np.linalg.norm(cN[line], axis=1)[:, None]), (V, n, cKDTree(ring_at), ring_turn)):
        near, at = tree.query(P, distance_upper_bound=.012)    # both sides bend toward the shared normal over 12 mm
        use = np.isfinite(near)
        m = N[use] / np.linalg.norm(N[use], axis=1)[:, None] + want[at[use]] * soft(1 - near[use] / .012)[:, None]
        N[use] = m / np.linalg.norm(m, axis=1)[:, None]
    cN[line] = edge_n
    img = match_colour(img, h, cut, far, cS[line], tb, size, F0, h.uv[keep])

    doc, binc = old.m.doc, old.m.binc
    wr = Writer(doc, binc)
    ids = np.unique(BF)
    old.prim['attributes'] = wr.attributes(cV[ids], cN[ids], cW[ids], cU[ids] if 'TEXCOORD_0' in old.prim['attributes'] else None, cC[ids])
    old.prim['indices'] = wr.raw(np.searchsorted(ids, BF).reshape(-1, 1).astype(np.uint32), 'SCALAR', 34963)
    eyes = {}
    for side, name in (('left', 'eye_l'), ('right', 'eye_r')):
        eyes[name] = eye_mesh(h, side)
        old.m.add_joint(name, 'head', eyes[name][3], {'face': {'kind': 'eye', 'closed_scale': 1, 'lids': 'shapes'}})
    bind(doc, wr, old.m)
    nb = nj + 2
    pad = lambda W: np.c_[W, np.zeros((len(W), nb - nj))]
    wr.node('head', F, wr.attributes(V, n, pad(W), uv), wr.material('head', doc['materials'][old.prim['material']]['pbrMetallicRoughness'].get('roughnessFactor', .75), img),
            S, h.shape_names)
    iris = iris_colour(h, paint)
    for k, (name, (eV, eF, eU, _, big, small)) in enumerate(eyes.items()):
        wr.node(name, eF, wr.attributes(eV, normals(eV, eF), np.tile(np.eye(nb)[nj + k], (len(eV), 1)), eU), wr.material(name, .08, eye_picture(iris, big, small, paint.tone)))
    for name, groups, rough in (('teeth', ('teeth', 'gums'), .3), ('tongue', ('tongue',), .4)):
        use = h.g(*groups)
        f = h.F[use[h.F].all(1)]
        i = np.unique(f)
        wr.node(name, np.searchsorted(i, f), wr.attributes(h.V[i], normals(h.V, f)[i], np.tile(np.eye(nb)[up], (len(i), 1)), None, linear(mouth_colour(h, i))),
                wr.material(name, rough), h.shapes[:, i], h.shape_names)
    doc.setdefault('asset', {}).setdefault('extras', {})['head'] = {'made_by': 'GNM Head 3.0 (Google, Apache-2.0), fitted to the pictures', 'uncertainty': json.loads(str(z['uncertainty']))}
    binc = rc.compact(doc, binc)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rc.write_glb(out, doc, binc)
    log(f'GNM HEAD wrote {out}: head {len(F)} triangles, {len(h.shape_names)} face shapes, iris {tuple(int(255 * x) for x in iris)}, '
        f'{Path(out).stat().st_size / 1e6:.1f} MB, {time.time() - t0:.0f} s')
    return doc


def bind(doc, wr, m):
    """the skin's inverse bind matrices, with the new bones"""
    s = m.skin
    s['inverseBindMatrices'] = wr.raw(np.stack([np.linalg.inv(m.world(j)).T.reshape(-1) for j in s['joints']]).astype(np.float32), 'MAT4')


def mouth_colour(h, i):
    """teeth, gums and tongue, darker further back in the mouth"""
    c = np.tile([.72, .38, .37], (len(h.V), 1))
    c[h.g('teeth')] = (.86, .82, .74)
    c[h.g('tongue')] = (.70, .35, .35)
    front = h.V[h.g('teeth')][:, 0].max()
    return (c * (1 - .65 * soft((front - h.V[:, 0]) / .045))[:, None])[i]


def match_colour(img, h, cut, far, colours, th, size, F, uv):
    """the skin at the seam has the colour of the old neck there, and goes over into its own within 3 cm"""
    ids, b, _ = raster(uv.reshape(-1, 2) * (size, -size) + (0, size), np.arange(len(F) * 3).reshape(-1, 3), size, size)
    y, x = np.nonzero(ids >= 0)
    t, w = F[ids[y, x]], b[y, x]
    d = (w * far[t]).sum(1)
    use = d < .03
    y, x, t, w, d = y[use], x[use], t[use], w[use], d[use]
    at = np.einsum('ij,ijk->ik', w, h.V[t])
    a = cut.polar(at)[0]
    edge = (d < .004) & (abs(cut.above(at)) < .004)            # not the skin below the cut, which is thrown away
    o, img = np.argsort(th), img.copy()
    for k in range(3):
        want = gaussian_filter1d(ring_of(th[o], colours[o, k]), 3, mode='wrap')
        bins = ((np.degrees(a[edge]) + 180) // 1).astype(int) % 360
        n = np.bincount(bins, minlength=360)
        have = np.bincount(bins, img[y[edge], x[edge], k], minlength=360) / np.maximum(n, 1)
        have = gaussian_filter1d(np.interp(np.arange(360), np.flatnonzero(n), have[n > 0], period=360), 3, mode='wrap')
        img[y, x, k] += at_angle(want - have, a) * soft(1 - d / .03)
    return np.clip(img, 0, 1)


def put_head(build, out, model=None, log=print, keep=None):
    """fit and put in, for a build folder. Raises Refused when this character keeps the head it has. keep: a folder for the fit; one that is there already is used"""
    build = Path(build)
    model = Path(model or build / 'model.glb')
    height, views = read_build(build)
    m = BB.Model(str(model))
    if m.node('neck') is None or m.node('head') is None:
        raise Refused('GNM HEAD refused: no neck and head bones, this is no person')
    kept = Path(keep) / 'gnm_fit.npz' if keep else None
    job = {'height': height, 'head': height - float(m.pos(m.need('neck'))[1]), 'views': views, 'refuse_over': REFUSE_OVER, 'leave_out_over': LEAVE_OUT_OVER}
    if kept and kept.exists():
        with np.load(kept) as f:
            z = {k: f[k] for k in f.files}
    else:
        with tempfile.TemporaryDirectory() as tmp:
            z = fit(job, Path(keep or tmp) / 'gnm_fit.npz', log)
    with Image.open(next(v['picture'] for v in views if v['yaw'] == 0)) as im:
        m_px = height / im.size[1]
    return put(z, model, views, height, out, 1024 if m_px > .001 else 2048, log)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('put')
    p.add_argument('--build', required=True); p.add_argument('--out', required=True); p.add_argument('--model')
    p.add_argument('--keep', help='a folder that keeps the fit (gnm_fit.npz); a fit that is there already is used')
    sub.add_parser('check'); sub.add_parser('setup')
    a = ap.parse_args(argv)
    if a.cmd == 'check':
        print(f'GNM HEAD: {"ready" if ready() else "not there"} in {folder()}')
        return 0 if ready() else 1
    if a.cmd == 'setup':
        setup()
        return 0
    try:
        put_head(a.build, a.out, a.model, keep=a.keep)
    except Refused as e:
        print(f'{e}\nGNM HEAD: the model keeps the head it has')
        return 4
    return 0


if __name__ == '__main__':
    sys.exit(main())
