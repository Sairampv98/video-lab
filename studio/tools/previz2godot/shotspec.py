"""Shot spec: one JSON file that describes a 3D shot (objects, keyframes, camera, events) for ANY video.

Both stages read it through this module, so they cannot disagree:
  * spec2cmg.py     -> a per-frame bake that a generic cpp-motion-guide film plays (the WHITEOUT previz)
  * previz2godot.py -> an equivalent Godot 4.8 scene (.tscn: nodes, Camera3D, AnimationPlayer tracks) + paths.json

Format (see FORMAT.md for the full table):
{
  "format": "shotspec/1", "id": "e01-01", "fps": 24, "duration_s": 28.9, "up": "z", "units": "m",
  "camera": {"keys": [{"t": 0, "position": [x,y,z], "target": [x,y,z], "lens": 50, "roll": 0, "easing": "in_out_sine"}]},
  "objects": [{"name": "Book", "parent": "Desk", "pos": [..], "rot": [rx,ry,rz], "scale": [..], "group": "lead",
               "shapes": [{"prim": "box|ball|cyl", "size": [..], "at": [..], "rot": [..], "color": "#rrggbb"}],
               "model": {"glb": "path.glb", "node": "NameInGlb"}, "stand_in_for": "Reader", "meta": {...}}],
  "tracks": [{"object": "Book", "prop": "pos|rot|scale|visible|clip", "keys": [[t, value, "easing"], ...]}],
  "events": [{"t": 0.4, "name": "book_lands"}]
}
Conventions (documented once, used everywhere):
  * Z up, metres, right-handed (the scripts' and sculta's convention). Godot and cpp-motion-guide are Y up:
    a point (x, y, z) becomes (x, z, -y); a scale (sx, sy, sz) becomes (sx, sz, sy); a rotation R becomes M R M^T.
  * rot is Euler degrees applied X, then Y, then Z, about the parent's axes (R = Rz Ry Rx, Blender's 'XYZ').
  * An object's origin is its pivot: rotations turn about it. Shapes are placed relative to it ('at', 'rot').
  * A key's easing shapes the move FROM that key TO the next one. 'step' holds the value until the next key
    (a cut). Values between keys are interpolated per component; rotations per Euler component.
  * lens is millimetres on a 36 mm-wide sensor, so the horizontal field of view is 2 atan(18 / lens).
  * Frame f (0-based) shows time f / fps.
"""
import json, math
from pathlib import Path

FORMAT = 'shotspec/1'
GROUPS = {'ground': 0, 'set': 1, 'prop': 2, 'lead': 4, 'second': 8, 'crowd': 9, 'fx': 10, 'backdrop': 11, 'cells': 12}


# ---------------------------------------------------------------- easing (same formulas as STYLE.md's motion grammar)
def ease(name, u):
    u = min(1.0, max(0.0, u))
    if name in (None, 'linear'):
        return u
    if name == 'step':
        return 0.0 if u < 1.0 else 1.0
    if name == 'in_out_sine':
        return -(math.cos(math.pi * u) - 1) / 2
    if name == 'in_out_cubic':
        return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2
    if name == 'in_out_quad':
        return 2 * u * u if u < 0.5 else 1 - (-2 * u + 2) ** 2 / 2
    if name == 'in_cubic':
        return u ** 3
    if name == 'out_cubic':
        return 1 - (1 - u) ** 3
    if name == 'out_back':   # overshoot 1.2 per STYLE.md
        c1 = 1.2; c3 = c1 + 1
        return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2
    if name == 'out_bounce':
        n1, d1 = 7.5625, 2.75
        if u < 1 / d1: return n1 * u * u
        if u < 2 / d1: u -= 1.5 / d1; return n1 * u * u + 0.75
        if u < 2.5 / d1: u -= 2.25 / d1; return n1 * u * u + 0.9375
        u -= 2.625 / d1; return n1 * u * u + 0.984375
    raise ValueError(f'unknown easing {name!r}')


EASINGS = ['linear', 'step', 'in_out_sine', 'in_out_cubic', 'in_out_quad', 'in_cubic', 'out_cubic', 'out_back', 'out_bounce']


def sample(keys, t):
    """keys: [[t, value, easing?], ...] sorted by t. value: number, list, bool or str. Returns the value at time t."""
    if t <= keys[0][0]:
        return keys[0][1]
    for i in range(len(keys) - 1):
        t0, v0 = keys[i][0], keys[i][1]
        t1, v1 = keys[i + 1][0], keys[i + 1][1]
        if t < t1:
            e = keys[i][2] if len(keys[i]) > 2 else 'linear'
            if isinstance(v0, (bool, str)) or v0 is None:
                return v0                        # discrete values hold until the next key
            k = ease(e, (t - t0) / (t1 - t0) if t1 > t0 else 1.0)
            if isinstance(v0, list):
                return [a + (b - a) * k for a, b in zip(v0, v1)]
            return v0 + (v1 - v0) * k
    return keys[-1][1]


# ---------------------------------------------------------------- small 3x3 / affine maths (no numpy needed)
def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def mat_vec(a, v):
    return [sum(a[i][k] * v[k] for k in range(3)) for i in range(3)]


def euler_xyz(r):
    """Degrees (rx, ry, rz) -> R = Rz @ Ry @ Rx."""
    x, y, z = (math.radians(v) for v in r)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    rx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    rz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    return mat_mul(rz, mat_mul(ry, rx))


def compose(parent, local):
    """Affine (B, o): world = parent o local."""
    pb, po = parent
    lb, lo = local
    return mat_mul(pb, lb), [a + b for a, b in zip(mat_vec(pb, lo), po)]


def trs(pos, rot, scale):
    r = euler_xyz(rot)
    b = [[r[i][j] * scale[j] for j in range(3)] for i in range(3)]
    return b, list(pos)


IDENT = ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], [0.0, 0.0, 0.0])

# Z up -> Y up: (x, y, z) -> (x, z, -y)
M_ZY = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]
M_ZY_T = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]


def p_zy(p):
    return [p[0], p[2], -p[1]]


def s_zy(s):
    return [s[0], s[2], s[1]]


def basis_zy(b):
    return mat_mul(M_ZY, mat_mul(b, M_ZY_T))


def mat_to_quat(m):
    """Rotation matrix (orthonormal) -> quaternion [x, y, z, w]."""
    tr = m[0][0] + m[1][1] + m[2][2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        w = 0.25 * s; x = (m[2][1] - m[1][2]) / s; y = (m[0][2] - m[2][0]) / s; z = (m[1][0] - m[0][1]) / s
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2
        w = (m[2][1] - m[1][2]) / s; x = 0.25 * s; y = (m[0][1] + m[1][0]) / s; z = (m[0][2] + m[2][0]) / s
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2
        w = (m[0][2] - m[2][0]) / s; x = (m[0][1] + m[1][0]) / s; y = 0.25 * s; z = (m[1][2] + m[2][1]) / s
    else:
        s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2
        w = (m[1][0] - m[0][1]) / s; x = (m[0][2] + m[2][0]) / s; y = (m[1][2] + m[2][1]) / s; z = 0.25 * s
    n = math.sqrt(x * x + y * y + z * z + w * w)
    return [x / n, y / n, z / n, w / n]


def quat_to_mat(q):
    """quaternion [x, y, z, w] (unit) -> rotation matrix"""
    x, y, z, w = q
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]


def blend_follow(worlds, weights, offset):
    """'follow' objects: weighted blend of anchor world transforms (Z up). Position: weighted mean, then + offset.
    Rotation: normalised weighted sum of the anchors' quaternions, each flipped to the hemisphere of the first
    anchor with weight > 0. Scale is dropped. follow_anchors.gd does exactly the same in Godot."""
    sw, p, q, q0 = 0.0, [0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], None
    for (b, o), w in zip(worlds, weights):
        if w <= 0:
            continue
        sc = [math.sqrt(sum(b[r][c] ** 2 for r in range(3))) or 1e-9 for c in range(3)]
        qa = mat_to_quat([[b[r][c] / sc[c] for c in range(3)] for r in range(3)])
        if q0 is None:
            q0 = qa
        elif sum(a * c for a, c in zip(q0, qa)) < 0:
            qa = [-v for v in qa]
        p = [a + w * c for a, c in zip(p, o)]
        q = [a + w * c for a, c in zip(q, qa)]
        sw += w
    if sw <= 0:
        return None
    n = math.sqrt(sum(v * v for v in q)) or 1.0
    return quat_to_mat([v / n for v in q]), [a / sw + d for a, d in zip(p, offset)]


def look_basis_yup(pos, target, roll_deg=0.0):
    """Godot camera basis (Y up): -Z looks at the target, +X right, +Y up; roll turns about the view axis."""
    f = [t - p for t, p in zip(target, pos)]
    n = math.sqrt(sum(v * v for v in f)); f = [v / n for v in f]
    up = [0.0, 1.0, 0.0]
    r = [f[1] * up[2] - f[2] * up[1], f[2] * up[0] - f[0] * up[2], f[0] * up[1] - f[1] * up[0]]
    rn = math.sqrt(sum(v * v for v in r)); r = [v / rn for v in r]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    if roll_deg:
        c, s = math.cos(math.radians(roll_deg)), math.sin(math.radians(roll_deg))
        r, u = [c * a + s * b for a, b in zip(r, u)], [-s * a + c * b for a, b in zip(r, u)]
    z = [-v for v in f]
    return [[r[0], u[0], z[0]], [r[1], u[1], z[1]], [r[2], u[2], z[2]]]   # columns x, y, z


def hfov_deg(lens_mm):
    return math.degrees(2 * math.atan(18.0 / lens_mm))


# ---------------------------------------------------------------- the spec
class Spec:
    def __init__(self, path):
        self.path = Path(path)
        self.d = json.loads(self.path.read_text(encoding='utf-8'))
        if self.d.get('format') != FORMAT:
            raise ValueError(f"{path}: format must be {FORMAT!r}")
        if self.d.get('up', 'z') != 'z':
            raise ValueError('only up = "z" specs are supported (convert Y-up data on the way in)')
        self.fps = int(self.d['fps'])
        self.duration = float(self.d['duration_s'])
        self.frames = int(round(self.duration * self.fps))
        self.objects = self.d['objects']
        self.by_name = {o['name']: o for o in self.objects}
        if len(self.by_name) != len(self.objects):
            raise ValueError('object names must be unique')
        for o in self.objects:
            if o.get('parent') and o['parent'] not in self.by_name:
                raise ValueError(f"{o['name']}: unknown parent {o['parent']}")
        self.tracks = {}
        for tr in self.d.get('tracks', []):
            if tr['object'] not in self.by_name:
                raise ValueError(f"track on unknown object {tr['object']}")
            keys = sorted(tr['keys'], key=lambda k: k[0])
            for k in keys:
                if len(k) > 2 and k[2] not in EASINGS:
                    raise ValueError(f"{tr['object']}.{tr['prop']}: unknown easing {k[2]}")
            self.tracks[(tr['object'], tr['prop'])] = keys
        self.cam_keys = sorted(self.d['camera']['keys'], key=lambda k: k['t'])
        # parents before children
        order, seen = [], set()

        def visit(o):
            if o['name'] in seen:
                return
            if o.get('parent'):
                visit(self.by_name[o['parent']])
            for a in (o.get('follow') or {}).get('anchors', []):     # anchors are placed before their follower
                if a not in self.by_name:
                    raise ValueError(f"{o['name']}: unknown follow anchor {a}")
                visit(self.by_name[a])
            seen.add(o['name']); order.append(o)
        for o in self.objects:
            visit(o)
        self.order = order
        self.shots = self.d.get('shots') or [{'name': self.d['id'], 'from_s': 0.0, 'to_s': self.duration}]

    # value of one property of one object at time t (falls back to the object's rest value)
    def prop(self, name, prop, t):
        o = self.by_name[name]
        keys = self.tracks.get((name, prop))
        if keys:
            return sample(keys, t)
        if prop.startswith('set:'):           # free values (Godot: node metadata), rest value from 'props'
            return o.get('props', {}).get(prop[4:], 0.0)
        return {'pos': o.get('pos', [0, 0, 0]), 'rot': o.get('rot', [0, 0, 0]), 'scale': o.get('scale', [1, 1, 1]),
                'visible': o.get('visible', True), 'clip': o.get('clip')}[prop]

    def animated(self, name, prop):
        return (name, prop) in self.tracks

    def local(self, name, t):
        return trs(self.prop(name, 'pos', t), self.prop(name, 'rot', t), self.prop(name, 'scale', t))

    def world_all(self, t):
        """{name: (B, o) world affine in Z up, visible}"""
        out = {}
        for o in self.order:
            loc = self.local(o['name'], t)
            vis = bool(self.prop(o['name'], 'visible', t))
            if o.get('parent'):
                pw, pv = out[o['parent']]
                out[o['name']] = (compose(pw, loc), vis and pv)
            else:
                out[o['name']] = (loc, vis)
            fo = o.get('follow')
            if fo:
                anchors = fo['anchors']
                bl = blend_follow([out[a][0] for a in anchors], [self.prop(o['name'], 'set:w_' + a, t) for a in anchors],
                                  self.prop(o['name'], 'set:offset', t) or [0.0, 0.0, 0.0])
                if bl is not None:
                    out[o['name']] = (bl, out[o['name']][1])
        return out

    def camera(self, t):
        keys = self.cam_keys
        ks = [[k['t'], k['position'] + k['target'] + [k.get('lens', 50), k.get('roll', 0)], k.get('easing', 'in_out_sine')] for k in keys]
        v = sample(ks, t)
        return {'position': v[0:3], 'target': v[3:6], 'lens': v[6], 'roll': v[7]}

    def focus(self, t):
        """(focus distance in metres, f-number) at t, or None when no camera key names a focus. A key's focus is `focus_on`
        (an object's name: the distance to it, `focus_up` metres above its origin, moving with it), else `focus_m`, else the
        distance to the camera's target; between two keys it goes from one to the other with the first key's easing, so a
        pull from one subject to another follows both while it happens. `f_stop` is sampled like a number (default 2.8)."""
        keys = self.cam_keys
        if not any(k.get('focus_on') or 'focus_m' in k for k in keys):
            return None
        cam = self.camera(t)
        here = None

        def dist(k):
            nonlocal here
            c = cam['position']
            if k.get('focus_on') in self.by_name:
                here = here or self.world_all(t)
                o = here[k['focus_on']][0][1]
                p = [o[0], o[1], o[2] + float(k.get('focus_up', 0.0))]
            elif 'focus_m' in k:
                return float(k['focus_m'])
            else:
                p = cam['target']
            return math.dist(c, p)
        if t <= keys[0]['t'] or len(keys) == 1:
            d = dist(keys[0])
        elif t >= keys[-1]['t']:
            d = dist(keys[-1])
        else:
            i = max(j for j in range(len(keys)) if keys[j]['t'] <= t)
            a, b = keys[i], keys[i + 1]
            u = ease(a.get('easing', 'in_out_sine'), (t - a['t']) / (b['t'] - a['t']) if b['t'] > a['t'] else 1.0)
            d = dist(a) + (dist(b) - dist(a)) * u
        last, fs = 2.8, []
        for k in keys:
            last = float(k.get('f_stop', last)); fs.append([k['t'], last, k.get('easing', 'in_out_sine')])
        return d, sample(fs, t)

    def events(self):
        return sorted(self.d.get('events', []), key=lambda e: e['t'])

    def group_id(self, o):
        g = o.get('group', 'prop')
        return GROUPS[g] if isinstance(g, str) else int(g)


def color_int(c):
    c = c.lstrip('#')
    return int(c[:6], 16)


def color_rgb(c):
    v = color_int(c)
    return [(v >> 16 & 255) / 255, (v >> 8 & 255) / 255, (v & 255) / 255]
