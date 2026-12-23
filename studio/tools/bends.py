"""Things that bend, written in a video script: capes, hair, flags, sheets and soft balls. Godot works them out on the GPU while it
renders, with our plugin for tinyNeDO (tools/tinynedo), so they need the Forward+ renderer; script3d.py takes it by itself.

    a character   "bends": {"cape": {"color": "#B3151F"}, "hair": {"color": "#3A2010", "length_m": 0.25}}
    a set piece   {"id": "banner", "at": [2, 1], "flag": {"size_m": [1.2, 0.7], "color": "#F2C230"}}
                  {"id": "cloth", "at": [0, 0], "sheet": {"size_m": [1.5, 1.5], "up_m": 1.4, "on": ["castle"]}}
                  {"id": "ball", "at": [1, 0], "soft_ball": {"size_m": 0.5, "up_m": 1.8, "drop_at": 0.3}}
    a place       "wind": {"mps": 5, "toward_deg": 90, "gusts": 0.4}

A cape is held at the shoulders and lies against the body; hair grows on the head. The body they lie against is a row of
capsules, measured here from the character's own model. `on` names set pieces and characters that a sheet or a ball falls on;
two-legged characters in the scene count without being named. With
`drop_at`, a part of the scene from 0 to 1, it is let go then; without it, it already lies there when the scene starts.

Contact goes one way: a sheet gives way to the castle, the castle does not give way to the sheet.
"""
import math
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rig_clips as rc     # noqa: E402

PIECES = ('flag', 'sheet', 'soft_ball')
KEYS = {'cape': {'color', 'length_m', 'width_m', 'weight'}, 'hair': {'color', 'length_m', 'strands'},
        'flag': {'color', 'size_m', 'pole_m', 'weight'}, 'sheet': {'color', 'size_m', 'up_m', 'on', 'drop_at', 'weight'},
        'soft_ball': {'color', 'size_m', 'up_m', 'on', 'drop_at', 'stiffness'}, 'wind': {'mps', 'toward_deg', 'gusts'}}
MOST = 32                  # capsules, the plugin's limit
FINGERS = re.compile(r'(index|middle|ring|pinky|thumb)_\d_([lr])')


# ------------------------------------------------ the script
def wanted(d):
    """does this script have anything that bends?"""
    return any(c.get('bends') for c in d.get('characters', [])) or any(k in p for e in d.get('environments', []) for p in e.get('set_pieces', []) for k in PIECES)


def number(v, lo=0.0, hi=math.inf):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and lo < v <= hi


def problems(d):
    """mistakes, in the words script3d.py check prints"""
    e = []

    def look(w, kind, x):
        if not isinstance(x, dict):
            e.append(f'{w}: "{kind}" must be a group of settings, {{}} for the usual ones'); return False
        for k in sorted(set(x) - KEYS[kind]):
            e.append(f'{w}: {kind} has no setting "{k}" (it has {", ".join(sorted(KEYS[kind]))})')
        if 'color' in x and not (isinstance(x['color'], str) and re.fullmatch(r'#[0-9a-fA-F]{6}', x['color'])):
            e.append(f'{w}: {kind}: color must be written like "#B3151F"')
        for k in ('length_m', 'width_m', 'weight', 'pole_m', 'up_m', 'stiffness', *(['size_m'] if kind == 'soft_ball' else [])):
            if k in x and not number(x[k]):
                e.append(f'{w}: {kind}: {k} must be a number above 0')
        if kind in ('flag', 'sheet') and 'size_m' in x and not (isinstance(x['size_m'], list) and len(x['size_m']) == 2 and all(number(v, 0, 6) for v in x['size_m'])):
            e.append(f'{w}: {kind}: size_m must be [width, height] in metres, each at most 6')
        if 'drop_at' in x and not (x['drop_at'] == 0 or number(x['drop_at'], 0, 1)):
            e.append(f'{w}: {kind}: drop_at must be a part of the scene from 0 to 1')
        if 'strands' in x and not (isinstance(x['strands'], int) and 10 <= x['strands'] <= 3000):
            e.append(f'{w}: {kind}: strands must be a whole number from 10 to 3000')
        return True

    for c in d.get('characters', []):
        b, w = c.get('bends'), f'character {c.get("id")}'
        if b is None:
            continue
        if not isinstance(b, dict) or not b or set(b) - {'cape', 'hair'}:
            e.append(f'{w}: bends must have "cape", "hair" or both'); continue
        for kind, x in b.items():
            look(w, kind, x)
        if c.get('kind') != 'biped':
            e.append(f'{w}: bends are for characters that walk on two legs (kind biped)')
    people = {c.get('id') for c in d.get('characters', [])}
    for env in d.get('environments', []):
        ids = {p.get('id') for p in env.get('set_pieces', [])}
        if 'wind' in env and look(f'environment {env.get("id")}', 'wind', env['wind']):
            v = env['wind']
            if not (v.get('mps') == 0 or number(v.get('mps'), 0, 20)):
                e.append(f'environment {env.get("id")}: wind: mps must be from 0 to 20')
            if not isinstance(v.get('toward_deg', 0), (int, float)):
                e.append(f'environment {env.get("id")}: wind: toward_deg must be a number of degrees')
            if not (v.get('gusts', 0) == 0 or number(v.get('gusts'), 0, 1)):
                e.append(f'environment {env.get("id")}: wind: gusts must be from 0 to 1')
        falls = {p.get('id'): p.get(k, {}).get('on', []) for p in env.get('set_pieces', []) for k in PIECES if isinstance(p.get(k), dict)}
        for p in env.get('set_pieces', []):
            for kind in PIECES:
                if kind not in p:
                    continue
                w = f'environment {env.get("id")}: set piece {p.get("id")}'
                if not look(w, kind, p[kind]):
                    continue
                on = p[kind].get('on', [])
                if not isinstance(on, list):
                    e.append(f'{w}: {kind}: on must be a list of ids'); continue
                for i in on:
                    if i == p.get('id') or (i not in ids and i not in people):
                        e.append(f'{w}: {kind}: on: "{i}" is not another set piece of this place or a character')
                    elif p.get('id') in falls.get(i, []):
                        e.append(f'{w}: {kind}: it cannot be on "{i}" while "{i}" is on it')
    if wanted(d) and d.get('renderer') == 'compatibility':
        e.append('renderer: capes, hair, flags, sheets and soft balls need "forward_plus" (or leave "renderer" out)')
    return e


# ------------------------------------------------ a body as capsules, in the model's own axes (Y up, it looks to +X)
def fit(P, axis, most=4):
    """capsules around points: along `axis` when they are about as wide as deep, else side by side. [(from, to, radius)]"""
    u = np.asarray(axis, float) / np.linalg.norm(axis)
    mid = 0.5 * (np.percentile(P, 2, 0) + np.percentile(P, 98, 0))
    Q = (P - mid) - np.outer((P - mid) @ u, u)
    wide = np.linalg.svd(Q - Q.mean(0), full_matrices=False)[2][0]
    deep = np.cross(u, wide)
    lo, hi = np.percentile(np.stack([P @ u, P @ wide, P @ deep], 1), [3, 97], 0)
    half = 0.5 * (hi - lo)
    r = float(min(half[1], half[2]))
    count = 1 if half[1] < 1.25 * r else min(most, 1 + math.ceil((half[1] - r) / (0.8 * r)))
    middle = np.stack([u, wide, deep], 1) @ (0.5 * (hi + lo))
    r = r if count > 1 else float(0.5 * (half[1] + half[2]))
    along = u * max(0.0, half[0] - r)
    return [(middle + wide * s * (half[1] - r) - along, middle + wide * s * (half[1] - r) + along, r)
            for s in (np.linspace(-1, 1, count) if count > 1 else [0.0])]


def trunk(parts, room, columns=4, bands=3):
    """capsules under the skin of the back: upright ones side by side, one above the other, each as far back as the skin is there.
    One round shape per bone leaves the shoulder blades out by 4 % of the height, and they show through a cape.
    parts: {bone: its points}. `room` is added all round, because skin moves a little against its bone. [(bone, from, to, radius)]"""
    P = np.concatenate(list(parts.values()))
    (y0, y1), (z0, z1) = np.percentile(P[:, 1], [1, 99]), np.percentile(P[:, 2], [2, 98])
    heights = np.linspace(y0 + 0.1 * (y1 - y0), y1 - 0.12 * (y1 - y0), bands + 1)
    step, gap = heights[1] - heights[0], (z1 - z0) / columns
    out = []
    for z in z0 + gap * (np.arange(columns) + 0.5):
        ends = []
        for y in heights:
            Q = P[(abs(P[:, 2] - z) < 0.6 * gap) & (abs(P[:, 1] - y) < 0.5 * step)]
            ends.append((*np.percentile(Q[:, 0], [2, 98]), y) if len(Q) > 7 else None)
        for low, high in zip(ends, ends[1:]):
            if low is None or high is None:
                continue
            r = 0.5 * min(low[1] - low[0], high[1] - high[0])
            y = 0.5 * (low[2] + high[2])
            bone = min(parts, key=lambda n: abs(np.clip(y, *np.percentile(parts[n][:, 1], [2, 98])) - y) + 1e-3 * abs(np.median(parts[n][:, 1]) - y))
            out.append((bone, np.array([low[0] + r, low[2], z]), np.array([high[0] + r, high[2], z]), float(r + room)))
    return out


def arm(P, start, end, pieces):
    """capsules from joint to joint, so that no gap is left at the elbow. [(from, to, radius)]"""
    along = end - start
    t = (P - start) @ along / (along @ along)
    out = []
    for k in range(pieces):
        lo, hi = k / pieces, (k + 1) / pieces
        Q = P[(t > (lo if k else -9)) & (t < (hi if k < pieces - 1 else 9))]
        if len(Q) < 8:
            continue
        off = Q - start - np.outer((Q - start) @ along / (along @ along), along)
        aside = 0.5 * (np.percentile(off, 5, 0) + np.percentile(off, 95, 0))
        out.append((start + lo * along + aside, start + hi * along + aside, float(np.percentile(np.linalg.norm(off - aside, axis=1), 85))))
    return out


def body(glb):
    """{'capsules': [{bone, a, b, r}], and what a cape and hair need to know}"""
    doc, b = rc.read_glb(glb)
    rig, skin = rc.Rig(doc), rc.skin_points(doc, b)
    if skin is None:
        raise ValueError(f'{Path(glb).name} has no skeleton')
    P, J, W = skin
    name = [n.get('name', '') for n in doc['nodes']]
    of = J[np.arange(len(J)), W.argmax(1)]
    groups = {}
    for j in np.unique(of):
        m = FINGERS.fullmatch(name[j])
        groups.setdefault(f'hand_{m.group(2)}' if m else re.sub(r'^grip_', 'hand_', name[j]), []).append(j)
    caps, points = [], {}
    for bone, js in groups.items():
        i = rig.idx(bone)
        Q = P[np.isin(of, js)]
        if i is None or len(Q) < 8:
            continue
        points[bone] = Q
        down = [k for k in doc['nodes'][i].get('children', []) if np.linalg.norm(rig.pos(k) - rig.pos(i)) > 0.02 * rig.height]
        if bone.startswith(('spine', 'clavicle')):          # trunk() has them
            continue
        size = Q.max(0) - Q.min(0)
        limb = re.match(r'(arm|leg)', bone)
        axis = rig.pos(down[0]) - rig.pos(i) if limb and down else np.eye(3)[1] if bone.startswith(('spine', 'neck', 'head')) else np.eye(3)[size.argmax()]
        if bone.startswith('hand'):                         # the way the fingers point, or their tips stick out
            axis = np.linalg.svd(Q[::max(1, len(Q) // 2000)] - Q.mean(0), full_matrices=False)[2][0]
        shapes = arm(Q, rig.pos(i), rig.pos(down[0]), 2 if bone.startswith('arm_1') else 1) if bone.startswith('arm') and down else fit(Q, axis)
        if bone.startswith('hand'):                         # fingers bend, the capsule does not
            shapes = [(a, z, r + 0.007 * rig.height) for a, z, r in shapes]
        caps += [{'bone': bone, 'a': a.round(4).tolist(), 'b': z.round(4).tolist(), 'r': round(r, 4)} for a, z, r in shapes]
    spine = {n: Q for n, Q in points.items() if n.startswith('spine')}
    caps += [{'bone': n, 'a': a.round(4).tolist(), 'b': z.round(4).tolist(), 'r': round(r, 4)} for n, a, z, r in (trunk(spine, 0.004 * rig.height) if spine else [])]
    if len(caps) > MOST:                                   # the smallest matter least
        caps = sorted(caps, key=lambda c: -c['r'])[:MOST]
    return {'capsules': caps, 'points': points, 'height': rig.height, 'floor': rig.floor,
            'joints': {n: rig.pos(i) for n, i in rig.by_name.items() if n}}


def edge(size, least=0.02):
    """the side of a triangle: fine enough to fold, and not more than about 2500 points"""
    return max(least, math.sqrt(size[0] * size[1] / 2400))


def cape(x, m):
    """a sheet behind the shoulders, held along its top"""
    H, J = m['height'], m['joints']
    if not all(k in J for k in ('arm_1_l', 'arm_1_r', 'spine_2')):
        raise ValueError('a cape needs the bones arm_1_l, arm_1_r and spine_2')
    top = float(0.5 * (J['arm_1_l'][1] + J['arm_1_r'][1])) + 0.01 * H
    wide = float(x.get('width_m') or 1.15 * abs(J['arm_1_l'][2] - J['arm_1_r'][2]))
    long = float(x.get('length_m') or 0.62 * (top - m['floor']))
    back = [Q[(abs(Q[:, 2]) < 0.5 * wide) & (Q[:, 1] > top - 0.25 * long)] for n, Q in m['points'].items() if n.startswith(('spine', 'neck', 'clavicle'))]
    back = np.concatenate([Q for Q in back if len(Q)] or [np.array([J['spine_2']])])
    middle = float(0.5 * (J['arm_1_l'][2] + J['arm_1_r'][2]))
    return {'kind': 'cape', 'bone': 'spine_2', 'size': [round(wide, 3), round(long, 3)], 'edge': round(edge((wide, long)), 4),
            'top': [round(float(back[:, 0].min()) - 0.012 - 0.006 * H, 4), round(top, 4), round(middle, 4)],
            'color': x.get('color', '#B3151F'), 'weight': x.get('weight', 0.4)}


def hair(x, m):
    """strands from the top and the back of the head, not from the face"""
    Q = m['points'].get('head')
    if Q is None:
        raise ValueError('hair needs a bone called head')
    lo, hi = Q.min(0), Q.max(0)
    s = hi - lo
    top = [[lo[0], lo[1] + 0.72 * s[1], lo[2]], [s[0], 0.3 * s[1], s[2]]]
    back = [[lo[0] - 0.01, lo[1] + 0.35 * s[1], lo[2]], [0.42 * s[0] + 0.01, 0.4 * s[1], s[2]]]
    return {'kind': 'hair', 'bone': 'head', 'comb': [-1.0, 0.0, 0.0], 'parts': [[[round(float(v), 4) for v in r] for r in p] for p in (top, back)],
            'length': round(float(x.get('length_m') or 0.13 * m['height']), 4), 'strands': int(x.get('strands', 500)), 'color': x.get('color', '#3A2010'),
            'half_width': round(float(max(0.0015, 0.0085 * s[2])), 5)}


# ------------------------------------------------ for the shot
def wind_of(env):
    """(the wind in Godot's axes, its gusts): toward_deg as face_deg, 0 comes to the camera, 90 goes to +X"""
    v = env.get('wind') or {}
    a = math.radians(float(v.get('toward_deg', 90)))
    return [round(float(v.get('mps', 0)) * math.sin(a), 4), 0.0, round(float(v.get('mps', 0)) * math.cos(a), 4)], float(v.get('gusts', 0.4))


def add(d, sc, env, objs, out, models, met, ground, head, dur, say=print):
    """puts everything that bends into the shot's objects. `env` is the place in the script, `met` the scene's contacts"""
    wind, gusts = wind_of(env)
    here = {o['name']: o for o in objs}
    people = {c['id']: c for c in d.get('characters', []) if c['id'] in here}
    seen, facts = {}, []
    if any(wind):
        for o in objs:
            if o.get('meta', {}).get('surface') == 'tree':
                o['sway'] = {'wind': wind, 'gusts': gusts}

    def measured(cid):
        if cid not in seen:
            seen[cid] = body(Path(out) / models[cid]['glb'])
            here[cid]['body'] = seen[cid]['capsules']
        return seen[cid]
    for cid, c in people.items():
        for kind, x in (c.get('bends') or {}).items():
            one = {'cape': cape, 'hair': hair}[kind](x, measured(cid))
            low = min((ground(*p[:2]) for p in [here[cid]['pos'], c.get('at', here[cid]['pos'])]), default=0.0)
            sits = [f'Set_{x_["on"]}' for x_ in sc.get('contacts', []) if met and x_.get('who') == cid and x_.get('do') == 'bounce'] if kind == 'cape' else []
            settle = 1.5 if kind == 'hair' else 1.0        # some tips of hair need 1.3 s to come down
            one.update(floor=round(low - 0.02, 4), wind=wind, gusts=gusts, on=sits, settle=settle)
            here[cid].setdefault('bends', []).append(one)
            facts.append(f'{cid} {kind}')
    pieces = [(p, k) for p in env.get('set_pieces', []) for k in PIECES if k in p]
    for p, kind in pieces:
        x, (px, py) = p[kind], p['at']
        z = round(ground(px, py), 3)
        one = {'kind': kind, 'color': x.get('color', {'flag': '#F2C230', 'sheet': '#C8283A', 'soft_ball': '#2F86D6'}[kind]), 'floor': z, 'wind': wind, 'gusts': gusts, 'on': []}
        obj = {'name': f'Set_{p["id"]}', 'parent': None, 'pos': [px, py, z], 'rot': [0, 0, p.get('face_deg', 0)], 'group': 'set', 'shapes': [], 'bends': [one]}
        if kind == 'flag':
            w, h = x.get('size_m', [1.2, 0.7])
            pole = float(x.get('pole_m') or 2.2 + h)
            obj['shapes'] = [{'prim': 'cyl', 'size': [0.05, 0.05, pole], 'at': [0, 0, pole / 2], 'rot': [0, 0, 0], 'color': '#C9CDD2'}]
            one.update(size=[w, h], edge=round(edge((w, h)), 4), up=round(pole - h / 2 - 0.03, 4), weight=x.get('weight', 0.08), settle=1.0)
        else:
            dropped = 'drop_at' in x
            one.update(up=float(x.get('up_m', 1.2 if kind == 'sheet' else 1.0)), settle=0.0 if dropped else 2.5,
                       start=round(head + float(x['drop_at']) * dur, 4) if dropped else 0.0)
            # who walks on two legs counts without being named: a ball that goes through somebody is never what is meant
            for i in dict.fromkeys([*x.get('on', []), *(i for i, c in people.items() if c.get('kind') == 'biped')]):
                if i in people:
                    measured(i)
                    one['on'].append(i)
                elif i not in {c['id'] for c in d.get('characters', [])}:           # a character that is not in this scene is left out
                    one['on'].append(f'Set_{i}')
            if kind == 'sheet':
                size = x.get('size_m', [1.4, 1.4])
                one.update(size=size, edge=round(edge(size), 4), weight=x.get('weight', 0.2))
            else:
                one.update(size=float(x.get('size_m', 0.5)), stiffness=float(x.get('stiffness', 20000)))
        objs.append(obj)
        facts.append(f'{p["id"]} ({kind})')
    if facts:
        say(f'BENDS {sc["id"]}: ' + ', '.join(facts) + (f'; wind {math.hypot(wind[0], wind[2]):.1f} m/s' if any(wind) else ''))
    return bool(facts)
