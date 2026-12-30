"""The shot check (batch 70): for each shot of a finished film, does it show what the script says, and does anything float, go
through something, flicker or jump. A report in plain sentences with small pictures.

    python -I tools/shot_check.py film RUN [--video FILM.mp4] [--script SCRIPT.json] [--out DIR] [--only s01,s02]
        a film made by script3d: RUN holds timeline.json, shots/<id>.shotspec.json and the film (the .mp4 in RUN, or --video);
        the script (default: the one the shot specs name, next to RUN or above it) names each scene's subject and shot
    python -I tools/shot_check.py shot SPEC.json --frames DIR|VIDEO [--subject a,b] [--shot close] [--ground env.json] [--out DIR]
        one shot spec and its frames (PNG files in order, or a video that starts at the spec's frame 0)

Writes OUT/shot_check.json, OUT/shot_check.html (the faults with a small picture each) and OUT/shot_check.png (one picture of
every shot with its subject outlined, and every fault). Exit code 1 when something is wrong.

What is checked, frame by frame. Where things are comes from the shot spec (previz2godot/shotspec.py), the same file the
film was drawn from; how it looks comes from the film's own frames.
- The subject (the scene camera's "on", else its cast; with no script the shot spec's "lead" objects): its shape (the
  stand-in shapes of the shot spec) put through the camera. It is NOT IN THE PICTURE when no part of it is; CUT OFF when
  more than CUT of it is outside the picture, counted from the height the shot type frames from (a close shot shows head
  and shoulders, a medium one from the knees: FRAMED_FROM); TOO SMALL when what is in the picture is less high than
  SMALL of the picture (an establishing or wide shot may show it smaller); HIDDEN when more than HIDE of it is behind
  another thing's shapes or behind the ground.
- Floats: a thing with shapes (not the set, the ground or effects) whose lowest point is more than FLOAT above what is
  under it, the ground or the top of another thing, while nothing holds it (no parent). Sinks: more than SINK under the
  ground. Goes through: two things whose shapes overlap more than THROUGH (neither the other's parent).
- Picture: a blank frame (all black or all white); a stutter (a frame that repeats while the picture moves); a jump (one
  frame far from the one before, more than JUMP times the usual change, and the picture carries on from there); a flicker
  (one frame that differs and the next comes back: the whole picture, or a part of it, the picture cut in TILES); the
  camera's own path jumping (a change of speed as film.py motion counts it). The frames next to a cut or a cross-fade of
  the timeline are not checked.
A fault is reported once for each stretch of frames it lasts; the subject's faults only when they last MIN_S or longer.
The ground: the place's env.json (script3d's ground heights) when the shot spec names an environment and it is found,
else a flat floor at 0 when the spec has a floor; else no float or sink check, and the report says so.
"""
import argparse, html, json, math, subprocess as sp, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / 'previz2godot'))
import shotspec as SS  # noqa: E402

CUT = 0.2            # share of the subject outside the picture
SMALL = {'establishing': 0.03, 'wide': 0.05, 'orbit': 0.05}   # share of the picture's height; any other shot 0.1
SMALL_ELSE = 0.1
HIDE = 0.5
FRAMED_FROM = {'close': 0.6, 'medium': 0.15, 'over_shoulder': 0.4}
MIN_S = 0.25
FLOAT, SINK, THROUGH = 0.05, 0.08, 0.05      # metres
JUMP = 4.0           # times the usual change from frame to frame
JUMP_MIN = 8.0       # and at least this (mean |difference| of 0..255)
FLICKER = 12.0       # a frame this far (mean of 0..255) from both neighbours, whole picture
FLICKER_TILE = 10.0  # the same for one tile of the picture
TILES = (8, 6)
BLANK_STD = 2.0
STILL = 0.25         # a step between frames (mean |difference| of 0..255) this small is no change
MOVE = 1.0           # the picture moves when the steps around a frame are larger than this
WIDTH = 160          # the picture checks read every frame at this width
THUMB = 320
SKIP_GROUPS = ('ground', 'set', 'fx', 'backdrop', 'cells')


# ------------------------------------------------------------------ geometry
class Ground:
    """heights of the land (script3d's env.json 'ground'), bilinear; or flat"""

    def __init__(self, grid=None, flat=None):
        self.g, self.flat = grid, flat

    @classmethod
    def of(cls, spec_path, spec, env=None):
        if env:
            return cls(json.loads(Path(env).read_text(encoding='utf-8'))['ground'])
        name = (spec.d.get('source') or {}).get('environment')
        if name:
            for root in (Path(spec_path).resolve().parent.parent, Path(spec_path).resolve().parent):
                p = root / 'env' / name / 'env.json'
                if p.exists():
                    return cls(json.loads(p.read_text(encoding='utf-8'))['ground'])
        if spec.d.get('floor', True):
            return cls(flat=0.0)
        return None

    def at(self, x, y):
        if self.g is None:
            return np.full(np.shape(x), self.flat, float)
        g = self.g
        z = np.asarray(g['z'], float)
        fx = np.clip((np.asarray(x, float) - g['x0']) / g['cell'], 0, g['nx'] - 1.001)
        fy = np.clip((np.asarray(y, float) - g['y0']) / g['cell'], 0, g['ny'] - 1.001)
        ix, iy = fx.astype(int), fy.astype(int)
        u, v = fx - ix, fy - iy
        a = z[iy, ix] * (1 - u) + z[iy, ix + 1] * u
        b = z[iy + 1, ix] * (1 - u) + z[iy + 1, ix + 1] * u
        return a * (1 - v) + b * v


def unit_points(prim, n=5):
    """points spread through a shape of size 1 (from -0.5 to 0.5): a box's grid, a cylinder's or a ball's part of it"""
    g = np.linspace(-0.5, 0.5, n)
    p = np.array([[x, y, z] for x in g for y in g for z in g])
    if prim == 'cyl':
        p = p[(p[:, 0] ** 2 + p[:, 1] ** 2) <= 0.25 + 1e-9]
    elif prim == 'ball':
        p = p[(p ** 2).sum(1) <= 0.25 + 1e-9]
    return p


UNIT = {k: unit_points(k) for k in ('box', 'cyl', 'ball')}


def shape_frames(spec, world, name):
    """[(prim, 3x3 axes scaled by size, centre)] of an object's shapes in the world"""
    o = spec.by_name[name]
    B, org = world[name][0]
    B, org = np.asarray(B, float), np.asarray(org, float)
    out = []
    for s in o.get('shapes') or []:
        R = np.asarray(SS.euler_xyz(s.get('rot', [0, 0, 0])), float)
        A = B @ R @ np.diag(np.asarray(s['size'], float))
        c = B @ np.asarray(s.get('at', [0, 0, 0]), float) + org
        out.append((s.get('prim', 'box'), A, c))
    return out


def points_of(shapes, low=0.0):
    """world points of the shapes; low: leave out the points under that share of the height (a close shot frames the top)"""
    pts = []
    for prim, A, c in shapes:
        pts.append(UNIT.get(prim, UNIT['box']) @ A.T + c)
    if not pts:
        return np.zeros((0, 3))
    p = np.concatenate(pts)
    if low > 0 and len(p):
        z0, z1 = p[:, 2].min(), p[:, 2].max()
        p = p[p[:, 2] >= z0 + low * (z1 - z0) - 1e-9]
    return p


def camera_of(spec, t, aspect):
    c = spec.camera(t)
    at, tgt = np.asarray(c['position'], float), np.asarray(c['target'], float)
    f = tgt - at
    f /= max(np.linalg.norm(f), 1e-9)
    r = np.cross(f, [0, 0, 1.0])
    r = r / np.linalg.norm(r) if np.linalg.norm(r) > 1e-6 else np.array([1.0, 0, 0])
    u = np.cross(r, f)
    if c.get('roll'):
        a = math.radians(c['roll'])
        r, u = math.cos(a) * r + math.sin(a) * u, -math.sin(a) * r + math.cos(a) * u
    th = 18.0 / float(c['lens'])
    return {'at': at, 'f': f, 'r': r, 'u': u, 'th': th, 'tv': th / aspect}


def project(cam, p):
    """(x, y in the picture from 0 to 1, y down; depth); points behind the camera get depth <= 0"""
    rel = p - cam['at']
    z = rel @ cam['f']
    zz = np.maximum(z, 1e-6)
    x = (rel @ cam['r']) / zz / cam['th']
    y = (rel @ cam['u']) / zz / cam['tv']
    return np.stack([(x + 1) / 2, (1 - y) / 2], -1), z


def ray_hits(o, d, L, shapes):
    """for rays from o along unit directions d (n, 3), up to lengths L: does any shape block it before its end"""
    hit = np.zeros(len(d), bool)
    for prim, A, c in shapes:
        inv = np.linalg.inv(A)
        oo = inv @ (o - c)
        dd = d @ inv.T
        lo, hi = np.zeros(len(d)), L - 0.03
        for k in range(3):
            ok = np.abs(dd[:, k]) > 1e-12
            t1 = np.where(ok, (-0.5 - oo[k]) / np.where(ok, dd[:, k], 1), -np.inf)
            t2 = np.where(ok, (0.5 - oo[k]) / np.where(ok, dd[:, k], 1), np.inf)
            inside = np.abs(oo[k]) <= 0.5
            lo = np.where(ok, np.maximum(lo, np.minimum(t1, t2)), np.where(inside, lo, np.inf))
            hi = np.where(ok, np.minimum(hi, np.maximum(t1, t2)), hi)
        hit |= lo < hi
    return hit


def under_ground(o, d, L, ground, n=24):
    if ground is None:
        return np.zeros(len(d), bool)
    s = np.linspace(0.05, 0.97, n)
    P = o + d[:, None, :] * (L[:, None, None] * s[None, :, None])
    gz = ground.at(P[..., 0], P[..., 1])
    return (P[..., 2] < gz - 0.05).any(1)


def obb_overlap(a, b):
    """how deep two shapes (prim, A, centre) go into each other, in metres (<= 0: apart). Upright cylinders by their circles"""
    (pa, A, ca), (pb, Bm, cb) = a, b
    if pa == 'cyl' and pb == 'cyl' and abs(A[2, 0]) + abs(A[2, 1]) < 1e-6 and abs(Bm[2, 0]) + abs(Bm[2, 1]) < 1e-6:
        ra = 0.5 * max(np.linalg.norm(A[:2, 0]), np.linalg.norm(A[:2, 1]))
        rb = 0.5 * max(np.linalg.norm(Bm[:2, 0]), np.linalg.norm(Bm[:2, 1]))
        side = ra + rb - np.linalg.norm((ca - cb)[:2])
        ha, hb = 0.5 * abs(A[2, 2]), 0.5 * abs(Bm[2, 2])
        up = ha + hb - abs(ca[2] - cb[2])
        return float(min(side, up))
    axes = []
    for M in (A, Bm):
        for k in range(3):
            v = M[:, k]
            if np.linalg.norm(v) > 1e-9:
                axes.append(v / np.linalg.norm(v))
    for i in range(3):
        for j in range(3):
            v = np.cross(A[:, i], Bm[:, j])
            if np.linalg.norm(v) > 1e-9:
                axes.append(v / np.linalg.norm(v))
    depth = np.inf
    for ax in axes:
        ra = 0.5 * np.abs(A.T @ ax).sum()
        rb = 0.5 * np.abs(Bm.T @ ax).sum()
        depth = min(depth, ra + rb - abs((cb - ca) @ ax))
        if depth <= 0:
            return float(depth)
    return float(depth)


def spans(frames, fps, min_frames=1):
    """[[first, last]] of the runs of consecutive frame numbers, at least min_frames long"""
    out, run = [], []
    for f in sorted(frames):
        if run and f == run[-1] + 1:
            run.append(f)
        else:
            if len(run) >= min_frames:
                out.append([run[0], run[-1]])
            run = [f]
    if len(run) >= min_frames:
        out.append([run[0], run[-1]])
    return out


def geometry(spec, frames, subjects, shot_type, ground, aspect, every=1):
    """the faults of the shot spec in the given spec frames: [{kind, what, frames: [f, ...], names, boxes: {f: [...]}}]"""
    fps = spec.fps
    low = FRAMED_FROM.get(shot_type, 0.0)
    small = SMALL.get(shot_type, SMALL_ELSE)
    things = [o['name'] for o in spec.objects if o.get('shapes') and o.get('group', 'prop') not in SKIP_GROUPS]
    blockers = [o['name'] for o in spec.objects if o.get('shapes')]
    found = {}

    def add(kind, key, f, sentence, box=None):
        e = found.setdefault((kind, key), {'kind': kind, 'what': sentence, 'frames': [], 'names': list(key) if isinstance(key, tuple) else [key],
                                          'boxes': {}, 'worst': 0.0})
        e['frames'].append(f)
        if box is not None:
            e['boxes'][f] = box
        return e

    view = {}
    for f in frames[::every]:
        t = f / fps
        world = spec.world_all(t)
        cam = camera_of(spec, t, aspect)
        shp = {n: shape_frames(spec, world, n) for n in blockers if world[n][1]}
        for s in subjects:
            if s not in shp or not shp[s]:
                continue
            pts = points_of(shp[s], low)
            xy, z = project(cam, pts)
            front = z > 0.05
            inside = front & (xy[:, 0] >= 0) & (xy[:, 0] <= 1) & (xy[:, 1] >= 0) & (xy[:, 1] <= 1)
            box = None
            if front.any():
                q = np.clip(xy[front], 0, 1)
                box = [float(q[:, 0].min()), float(q[:, 1].min()), float(q[:, 0].max()), float(q[:, 1].max())]
            view.setdefault(s, {})[f] = box
            if not inside.any():
                add('subject', (s, 'out'), f, f'{s} is not in the picture')
                continue
            share_out = 1 - inside.mean()
            if share_out > CUT:
                e = add('subject', (s, 'cut'), f, f'{s} is cut off by the edge of the picture', box)
                e['worst'] = max(e['worst'], share_out)
            q = xy[inside]
            high = q[:, 1].max() - q[:, 1].min()
            if high < small:
                e = add('subject', (s, 'small'), f, f'{s} is too small in the picture (under {100 * small:.0f}% of its height)', box)
                e['worst'] = max(e['worst'], 1 - high / small)
            P = pts[inside]
            d = P - cam['at']
            L = np.linalg.norm(d, axis=1)
            d = d / L[:, None]
            others = [x for n, v in shp.items() if n != s and n not in subjects_parents(spec, s) for x in v]
            hid = ray_hits(cam['at'], d, L, others) | under_ground(cam['at'], d, L, ground)
            if hid.mean() > HIDE:
                e = add('subject', (s, 'hidden'), f, f'{s} is hidden behind something', box)
                e['worst'] = max(e['worst'], float(hid.mean()))
        # float, sink, through
        lows = {}
        for n in things:
            if n not in shp or not shp[n]:
                continue
            p = points_of(shp[n])
            lows[n] = p
            o = spec.by_name[n]
            if ground is None or o.get('parent'):
                continue
            bottom = p[:, 2].min()
            foot = p[p[:, 2] <= bottom + 0.02]
            gz = float(np.max(ground.at(foot[:, 0], foot[:, 1])))
            if bottom < gz - SINK:
                e = add('sink', n, f, f'{n} sinks into the ground', bbox(cam, p))
                e['worst'] = max(e['worst'], gz - bottom)
                continue
            gap = bottom - gz
            if gap > FLOAT:
                held = False
                for m, v in shp.items():          # standing on another thing's top
                    if m == n:
                        continue
                    for prim, A, c in v:
                        top = c[2] + 0.5 * np.abs(A[2]).sum()
                        if abs(top - bottom) <= FLOAT:
                            lo_ = c[:2] - 0.5 * np.abs(A[:2]).sum(1)
                            hi_ = c[:2] + 0.5 * np.abs(A[:2]).sum(1)
                            mid = foot[:, :2].mean(0)
                            if (mid >= lo_).all() and (mid <= hi_).all():
                                held = True
                if not held:
                    e = add('float', n, f, f'{n} floats above the ground', bbox(cam, p))
                    e['worst'] = max(e['worst'], gap)
        for i, a in enumerate(things):
            for b in things[i + 1:]:
                if a not in shp or b not in shp or related(spec, a, b):
                    continue
                deep = max((obb_overlap(x, y) for x in shp[a] for y in shp[b]), default=-1)
                if deep > THROUGH:
                    e = add('through', (a, b), f, f'{a} and {b} go through each other', bbox(cam, np.concatenate([lows[a], lows[b]])))
                    e['worst'] = max(e['worst'], deep)
    out = []
    for e in found.values():
        need = max(1, int(round(MIN_S * fps / every))) if e['kind'] == 'subject' else 1
        runs = spans(e['frames'], fps)
        runs = [r for r in runs if (r[1] - r[0]) // every + 1 >= need] if every == 1 else \
            [r for r in spans([f // every for f in e['frames']], fps, need)]
        if every > 1:
            runs = [[a * every, b * every] for a, b in runs]
        if runs:
            e['spans'] = runs
            out.append(e)
    return out, view


def bbox(cam, p):
    xy, z = project(cam, p)
    front = z > 0.05
    if not front.any():
        return None
    q = np.clip(xy[front], 0, 1)
    return [float(q[:, 0].min()), float(q[:, 1].min()), float(q[:, 0].max()), float(q[:, 1].max())]


def ancestors(spec, n):
    out = []
    while spec.by_name[n].get('parent'):
        n = spec.by_name[n]['parent']
        out.append(n)
    return out


def subjects_parents(spec, s):
    return set(ancestors(spec, s)) | {o['name'] for o in spec.objects if s in ancestors(spec, o['name'])}


def related(spec, a, b):
    return a in ancestors(spec, b) or b in ancestors(spec, a)


def camera_path(spec, frames):
    """speed jumps of the camera (its place and the point it looks at), as film.py motion counts them"""
    import film as FM
    P = np.array([spec.camera(f / spec.fps)['position'] for f in frames], float)
    T = np.array([spec.camera(f / spec.fps)['target'] for f in frames], float)
    d = {'fps': spec.fps, 'loop': False, 'probes': {'camera': {'points': P, 'still': []}, 'camera target': {'points': T, 'still': []}}}
    size = float(max(np.ptp(np.concatenate([P, T]), 0).max(), 1.0))
    res, _ = FM.motion(d, size)
    out = []
    for name, r in res.items():
        js = [frames[0] + int(round(j[0] * spec.fps)) for j in r['jumps']]
        if js:
            out.append({'kind': 'camera', 'what': f'the {name} jumps (its speed changes at once)', 'frames': js, 'names': [name],
                        'boxes': {}, 'worst': 0.0, 'spans': spans(js, spec.fps)})
    return out


# ------------------------------------------------------------------ the picture
def read_frames(src, first=0, count=None, width=WIDTH):
    """(n, h, w, 3) uint8: a folder of pictures (in name order) or a video, from frame `first`"""
    p = Path(src)
    if p.is_dir():
        files = sorted(x for x in p.iterdir() if x.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp'))
        files = files[first:first + count if count else None]
        out = []
        for x in files:
            im = Image.open(x).convert('RGB')
            out.append(np.asarray(im.resize((width, max(1, round(im.height * width / im.width))), Image.BILINEAR)))
        return np.stack(out) if out else np.zeros((0, 1, 1, 3), np.uint8)
    import review as RV
    info = RV.probe(p)
    fps = float(info.get('fps') or 24)
    h = int(round(info['height'] * width / info['width'] / 2)) * 2
    cmd = [RV.FFMPEG, '-v', 'error', '-ss', f'{first / fps:.6f}', '-i', str(p)]
    if count:
        cmd += ['-frames:v', str(count)]
    cmd += ['-vf', f'scale={width}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    r = sp.run(cmd, capture_output=True, timeout=3600)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, h, width, 3)


def thumb(src, i, width=THUMB):
    """frame i of a folder of pictures or a video, `width` wide"""
    p = Path(src)
    if p.is_dir():
        files = sorted(x for x in p.iterdir() if x.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp'))
        im = Image.open(files[min(i, len(files) - 1)]).convert('RGB')
        return im.resize((width, round(im.height * width / im.width)), Image.BILINEAR)
    a = read_frames(p, i, 1, width)
    return Image.fromarray(a[0]) if len(a) else Image.new('RGB', (width, width * 9 // 16))


def picture_faults(fr, fps, skip=()):
    """faults in frames (n, h, w, 3): [{kind, what, frames, tile}]; frame numbers are indices into fr; `skip`: indices not to judge"""
    n = len(fr)
    out = []
    if n < 3:
        return out
    f = fr.astype(np.float32)
    luma = f[..., 0] * 0.299 + f[..., 1] * 0.587 + f[..., 2] * 0.114
    skip = set(skip)
    step = np.abs(np.diff(f, axis=0)).mean((1, 2, 3))                # step[i]: frame i to i + 1
    moving = step[step > STILL]
    usual = float(np.median(moving)) if len(moving) else 0.0
    for i in range(n):
        if i not in skip and luma[i].std() < BLANK_STD and (luma[i].mean() < 8 or luma[i].mean() > 247):
            out.append({'kind': 'blank', 'what': 'a blank frame', 'frames': [i]})
    # a frame far from both neighbours that come back to each other: a flicker. Far from the one before only: a jump
    back = np.abs(f[2:] - f[:-2]).mean((1, 2, 3))                     # back[i - 1]: frame i - 1 to i + 1
    blanks = {e['frames'][0] for e in out}
    popped = set()
    for i in range(1, n - 1):
        if i in skip or i - 1 in skip or i + 1 in skip or {i - 1, i, i + 1} & blanks:
            continue
        a, b = step[i - 1], step[i]
        if a > max(JUMP * usual, JUMP_MIN) and i - 1 not in popped:
            if b > 0.5 * a and back[i - 1] < 0.5 * a:
                out.append({'kind': 'flicker', 'what': 'the picture flickers for one frame', 'frames': [i]})
                popped.add(i)
            elif b < 0.5 * a and back[i - 1] > 0.5 * a:
                out.append({'kind': 'jump', 'what': 'the picture jumps', 'frames': [i]})
                popped.add(i)
    seen = {e['frames'][0] for e in out} | {b + d for b in blanks for d in (-1, 1)}
    # a part of the picture: tiles, by their brightness
    tx, ty = TILES
    h, w = luma.shape[1:]
    T = luma[:, :h // ty * ty, :w // tx * tx].reshape(n, ty, h // ty, tx, w // tx).mean((2, 4))
    whole = luma.mean((1, 2))
    for i in range(1, n - 1):
        if i in skip or i - 1 in skip or i + 1 in skip or i in seen:
            continue
        spike = T[i] - (T[i - 1] + T[i + 1]) / 2
        settle = np.abs(T[i + 1] - T[i - 1])
        big = (np.abs(spike) > FLICKER_TILE) & (settle < 0.4 * np.abs(spike)) & \
            (np.sign(T[i] - T[i - 1]) == np.sign(T[i] - T[i + 1]))
        sw = whole[i] - (whole[i - 1] + whole[i + 1]) / 2
        if abs(sw) > FLICKER and abs(whole[i + 1] - whole[i - 1]) < 0.4 * abs(sw):
            out.append({'kind': 'flicker', 'what': 'the picture flickers for one frame', 'frames': [i]})
        elif big.any():
            yy, xx = np.unravel_index(np.argmax(np.abs(spike) * big), big.shape)
            out.append({'kind': 'flicker', 'what': 'a part of the picture flickers for one frame', 'frames': [i],
                        'tile': [xx / tx, yy / ty, (xx + 1) / tx, (yy + 1) / ty]})
    # a stutter: a frame that repeats while the picture around it clearly moves
    for i in range(1, n - 1):
        if i in skip or i + 1 in skip or i - 1 in skip or {i - 1, i, i + 1, i + 2} & blanks:
            continue
        near = np.concatenate([step[max(0, i - 4):i], step[i + 1:i + 5]])
        local = float(np.median(near)) if len(near) else 0.0
        if local > MOVE and step[i] <= max(STILL, 0.15 * local):
            out.append({'kind': 'stutter', 'what': 'a frame repeats while the picture moves (a stutter)', 'frames': [i + 1]})
    for e in out:
        e.setdefault('names', [])
        e['spans'] = [[e['frames'][0], e['frames'][-1]]]
    return out


# ------------------------------------------------------------------ one shot
def check_shot(spec_path, src, first_film=0, spec_frames=None, subjects=None, shot_type=None, env=None, fps=None,
               skip_film=(), film_offset=0):
    """the faults of one shot. src: its frames (folder or video); the shot's spec frame k is frame (first_film + k - spec_frames[0])
    of src. Returns {id, subjects, shot, faults: [...], view}"""
    spec = SS.Spec(spec_path)
    frames = list(spec_frames if spec_frames is not None else range(spec.frames))
    if not subjects:
        subjects = [o['name'] for o in spec.objects if o.get('group') == 'lead' and o.get('shapes')]
    subjects = [s for s in subjects if s in spec.by_name]
    ground = Ground.of(spec_path, spec, env)
    fr = read_frames(src, first_film, len(frames))
    n = min(len(fr), len(frames))
    fr, frames = fr[:n], frames[:n]
    aspect = fr.shape[2] / fr.shape[1] if n else 16 / 9
    geo, view = geometry(spec, frames, subjects, shot_type, ground, aspect)
    geo += camera_path(spec, frames)
    pic = picture_faults(fr, spec.fps, skip=[k for k in range(n) if first_film + k in set(skip_film)])
    for e in pic:                                  # picture faults count in spec frames too
        e['frames'] = [frames[k] for k in e['frames']]
        e['spans'] = [[frames[a], frames[b]] for a, b in e['spans']]
    faults = geo + pic
    for e in faults:
        e['film_frames'] = [[first_film + (a - frames[0]) + film_offset, first_film + (b - frames[0]) + film_offset] for a, b in e['spans']]
        e['seconds'] = round(sum(b - a + 1 for a, b in e['spans']) / spec.fps, 2)
    return {'id': spec.d['id'], 'subjects': subjects, 'shot': shot_type, 'frames': [frames[0], frames[-1]] if frames else [],
            'film_first': first_film + film_offset, 'ground': 'none' if ground is None else ('land' if ground.g is not None else 'floor'),
            'faults': faults, 'view': view, 'spec': spec}


# ------------------------------------------------------------------ the report
COLOUR = {'subject': (220, 40, 40), 'float': (240, 160, 20), 'sink': (240, 160, 20), 'through': (200, 40, 200),
          'flicker': (40, 120, 240), 'jump': (40, 120, 240), 'stutter': (40, 120, 240), 'blank': (40, 120, 240), 'camera': (40, 120, 240)}


def draw_box(im, box, colour, width=2):
    if not box:
        return im
    d = ImageDraw.Draw(im)
    W, H = im.size
    d.rectangle([box[0] * W, box[1] * H, box[2] * W, box[3] * H], outline=colour, width=width)
    return im


def label(im, text, colour=(255, 255, 255)):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, im.width, 14], fill=(0, 0, 0))
    d.text((3, 1), text[:60], fill=colour)
    return im


def report(shots, src_of, out, title):
    """shots: results of check_shot; src_of(shot, film frame) -> (src, index) for a thumbnail"""
    out = Path(out)
    (out / 'thumbs').mkdir(parents=True, exist_ok=True)
    rows, tiles, total = [], [], 0
    for s in shots:
        spec = s['spec']
        mid = (s['frames'][0] + s['frames'][1]) // 2 if s['frames'] else 0
        film_mid = s['film_first'] + mid - s['frames'][0] if s['frames'] else 0
        im = thumb(*src_of(s, film_mid))
        for subj in s['subjects']:
            draw_box(im, (s['view'].get(subj) or {}).get(mid), (40, 200, 60))
        label(im, f"{s['id']} {s['shot'] or ''}: {', '.join(s['subjects'])} (green)")
        name = f"{s['id']}_whole.jpg"
        im.save(out / 'thumbs' / name, quality=88)
        tiles.append(im)
        items = []
        for k, e in enumerate(s['faults']):
            total += 1
            a, b = e['spans'][0]
            worst = (a + b) // 2                   # the middle of its first stretch
            ff = s['film_first'] + worst - s['frames'][0]
            im = thumb(*src_of(s, ff))
            box = (e.get('boxes') or {}).get(worst) or e.get('tile')
            if not box and e.get('boxes'):
                box = next((v for v in e['boxes'].values() if v), None)
            if e['kind'] == 'subject' and not box:
                box = (s['view'].get(e['names'][0]) or {}).get(worst)
            draw_box(im, box, COLOUR.get(e['kind'], (255, 0, 0)), 3)
            when = ', '.join(f'{x / spec.fps:.2f}' + (f' to {y / spec.fps:.2f}' if y > x else '') for x, y in e['spans'][:4]) + \
                (' ...' if len(e['spans']) > 4 else '')
            label(im, f"{s['id']} {worst / spec.fps:.2f} s: {e['what']}", (255, 220, 120))
            fn = f"{s['id']}_{k:02d}_{e['kind']}.jpg"
            im.save(out / 'thumbs' / fn, quality=88)
            tiles.append(im)
            items.append({'what': e['what'], 'kind': e['kind'], 'when_s': when, 'seconds': e['seconds'], 'film_frames': e['film_frames'],
                          'worst': round(float(e.get('worst', 0.0)), 3), 'picture': f'thumbs/{fn}'})
        rows.append({'shot': s['id'], 'subjects': s['subjects'], 'shot_type': s['shot'], 'ground': s['ground'],
                     'spec_frames': s['frames'], 'picture': f'thumbs/{name}', 'faults': items})
    summary = {'title': title, 'shots': len(rows), 'faults': total, 'ok': total == 0, 'by_shot': rows,
               'rules': {'cut_off_share': CUT, 'small_share': SMALL, 'small_else': SMALL_ELSE, 'hidden_share': HIDE,
                         'framed_from': FRAMED_FROM, 'min_s': MIN_S, 'float_m': FLOAT, 'sink_m': SINK, 'through_m': THROUGH,
                         'jump_times_usual': JUMP, 'flicker': FLICKER, 'flicker_tile': FLICKER_TILE}}
    (out / 'shot_check.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    page = [f'<!doctype html><meta charset="utf-8"><title>{html.escape(title)}</title>',
            '<style>body{font:14px sans-serif;margin:16px;background:#fafafa}img{width:320px;margin:4px;border:1px solid #ccc}'
            '.f{display:inline-block;vertical-align:top;width:330px;margin:4px}</style>',
            f'<h1>Shot check: {html.escape(title)}</h1><p>{total} faults in {len(rows)} shots.</p>']
    for r in rows:
        page.append(f"<h2>{html.escape(r['shot'])}: {html.escape(', '.join(r['subjects']) or 'no subject')}"
                    f"{' (' + html.escape(r['shot_type']) + ')' if r['shot_type'] else ''}</h2>")
        page.append(f"<div class=f><img src='{r['picture']}'><br>the middle of the shot, the subject outlined in green"
                    f"{'' if r['ground'] != 'none' else '; no ground known, floating not checked'}</div>")
        for it in r['faults']:
            page.append(f"<div class=f><img src='{it['picture']}'><br>{html.escape(it['what'])}, at {html.escape(it['when_s'])} s "
                        f"({it['seconds']} s in all)</div>")
        if not r['faults']:
            page.append('<p>Nothing wrong found.</p>')
    (out / 'shot_check.html').write_text('\n'.join(page), encoding='utf-8')
    cols = 4
    w, h = THUMB, tiles[0].height if tiles else 180
    sheet = Image.new('RGB', (cols * (w + 4), ((len(tiles) + cols - 1) // cols) * (h + 4)), 'white')
    for k, im in enumerate(tiles):
        sheet.paste(im, ((k % cols) * (w + 4), (k // cols) * (h + 4)))
    sheet.save(out / 'shot_check.png')
    return summary


def print_summary(summary, log=print):
    for r in summary['by_shot']:
        if not r['faults']:
            log(f"SHOT {r['shot']}: right ({', '.join(r['subjects'])})")
        for it in r['faults']:
            log(f"SHOT {r['shot']}: {it['what']} at {it['when_s']} s")
    log(f"SHOT CHECK: {summary['faults']} faults in {summary['shots']} shots")


# ------------------------------------------------------------------ a film
def film(run, video=None, script=None, out=None, only=None, log=print):
    run = Path(run)
    tl = json.loads((run / 'timeline.json').read_text(encoding='utf-8'))
    video = Path(video) if video else next(iter(sorted(run.glob('*.mp4'))))
    fps = tl['fps']
    sc = {}
    specs = {s['id']: run / 'shots' / f"{s['id']}.shotspec.json" for s in tl['scenes']}
    if script is None:
        first = json.loads(next(iter(specs.values())).read_text(encoding='utf-8'))
        name = (first.get('source') or {}).get('script', 'script.json')
        for root in (run, run.parent):
            if (root / name).exists():
                script = root / name
                break
    if script:
        for s in json.loads(Path(script).read_text(encoding='utf-8')).get('scenes', []):
            sc[s['id']] = s
    blend = set()
    for s in tl['scenes']:                       # the frames of a cross-fade and the frame either side of a cut
        a, b = s['present_f']
        sa, sb = s['solo_f']
        blend |= set(range(a, sa)) | set(range(sb, b)) | {s['start_f'] - 1, s['start_f']}
    o = tl.get('outro') or {}
    if o.get('length_f'):                        # the fade at the end
        blend |= set(range(int(o['start_f']), int(o['start_f']) + int(o['length_f'])))
    results = []
    for s in tl['scenes']:
        if only and s['id'] not in only:
            continue
        scene = sc.get(s['id'], {})
        cam = scene.get('camera') or {}
        subj = list(cam.get('on') or [])
        if not subj:
            cast = scene.get('cast') or []
            subj = [c if isinstance(c, str) else c.get('id') for c in cast]
        spec = SS.Spec(specs[s['id']])
        leads = {o['name'] for o in spec.objects if o.get('shapes')}
        subj = [x for x in subj if x in leads] or None
        sa, sb = s['solo_f']
        sa = max(sa, s['start_f'])
        k0 = s['clip']['in_f'] + (sa - s['start_f'])
        n = sb - sa
        r = check_shot(specs[s['id']], video, first_film=sa, spec_frames=range(k0, k0 + n), subjects=subj,
                       shot_type=cam.get('shot'), skip_film=blend)
        results.append(r)
    summary = report(results, lambda s, f: (video, f), out or run / 'shot_check', tl.get('title') or run.name)
    print_summary(summary, log)
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    f = sub.add_parser('film'); f.add_argument('run'); f.add_argument('--video'); f.add_argument('--script'); f.add_argument('--out')
    f.add_argument('--only')
    s = sub.add_parser('shot'); s.add_argument('spec'); s.add_argument('--frames', required=True); s.add_argument('--subject')
    s.add_argument('--shot'); s.add_argument('--ground'); s.add_argument('--out')
    a = ap.parse_args(argv)
    if a.cmd == 'film':
        summary = film(a.run, a.video, a.script, a.out, a.only.split(',') if a.only else None)
    else:
        r = check_shot(a.spec, a.frames, subjects=a.subject.split(',') if a.subject else None, shot_type=a.shot, env=a.ground)
        summary = report([r], lambda s, i: (a.frames, i), a.out or Path(a.spec).with_suffix('').with_suffix('').name + '_check',
                         r['id'])
        print_summary(summary)
    return 0 if summary['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
