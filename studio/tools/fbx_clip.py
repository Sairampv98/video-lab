"""Reads a binary FBX animation with numpy only: open_clip(path) gives every bone's turns and places at any time, in our axes.

Made for Mixamo's exports (one skeleton, one baked take, Y up, facing +Z, centimetres). It reads each bone's rest place and
turn (Lcl Translation, PreRotation) and its translation and rotation curves; scaling, pivots and meshes are left out.
"""
import struct
import zlib

import numpy as np

import retarget_clips as R

TICKS = 46186158000                                        # FBX time units in a second
SIMPLE = {'Y': 'h', 'C': '?', 'I': 'i', 'F': 'f', 'D': 'd', 'L': 'q'}
ARRAY = {'f': '<f4', 'd': '<f8', 'i': '<i4', 'l': '<i8', 'b': '?'}


def parse(b):
    """the file as nested (name, values, children)"""
    if b[:20] != b'Kaydara FBX Binary  ':
        raise ValueError('not a binary FBX file')
    head = '<QQQB' if struct.unpack_from('<I', b, 23)[0] >= 7500 else '<IIIB'
    size = struct.calcsize(head)

    def node(p):
        end, count, _, n = struct.unpack_from(head, b, p)
        p += size
        if not end:
            return None, p
        name, p, vals, kids = b[p:p + n].decode('latin1'), p + n, [], []
        for _ in range(count):
            t, p = chr(b[p]), p + 1
            if t in SIMPLE:
                vals.append(struct.unpack_from('<' + SIMPLE[t], b, p)[0]); p += struct.calcsize('<' + SIMPLE[t])
            elif t in 'SR':
                k = struct.unpack_from('<I', b, p)[0]
                vals.append(b[p + 4:p + 4 + k]); p += 4 + k
            elif t in ARRAY:
                k, packed, length = struct.unpack_from('<III', b, p)
                raw = b[p + 12:p + 12 + length]; p += 12 + length
                vals.append(np.frombuffer(zlib.decompress(raw) if packed else raw, ARRAY[t], k))
            else:
                raise ValueError(f'FBX value of unknown kind {t!r}')
        while p < end:
            kid, p = node(p)
            if kid is None:
                break
            kids.append(kid)
        return (name, vals, kids), end
    out, p = [], 27
    while p < len(b):
        n, p = node(p)
        if n is None:
            break
        out.append(n)
    return out


def euler(deg):
    """XYZ angles in degrees (T, 3) -> turns (T, 3, 3), X first"""
    x, y, z = np.radians(np.asarray(deg, float).reshape(-1, 3)).T
    o, i = np.zeros_like(x), np.ones_like(x)
    m = lambda *v: np.stack(v, 1).reshape(-1, 3, 3)
    return m(np.cos(z), -np.sin(z), o, np.sin(z), np.cos(z), o, o, o, i) @ m(np.cos(y), o, np.sin(y), o, i, o, -np.sin(y), o, np.cos(y)) \
        @ m(i, o, o, o, np.cos(x), -np.sin(x), o, np.sin(x), np.cos(x))


def open_clip(path):
    """(play_at(times) -> {bone: (turns (T, 3, 3), places (T, 3))}, the same at rest, seconds) in our axes and metres;
    bone names without their namespace"""
    top = {n[0]: n[2] for n in parse(open(path, 'rb').read())}
    bones, nodes, curves = {}, {}, {}
    for kind, vals, kids in top['Objects']:
        props = {c[1][0].decode(): c[1][4:] for k in kids if k[0] == 'Properties70' for c in k[2]}
        if kind == 'Model':
            if props.get('RotationOrder', [0])[0]:
                raise ValueError(f'{path}: a rotation order other than XYZ')
            v3 = lambda k: np.array(props.get(k) or [0, 0, 0], float)[:3]
            bones[vals[0]] = {'name': vals[1].split(b'\0')[0].decode().split(':')[-1], 'T': v3('Lcl Translation'), 'R': v3('Lcl Rotation'),
                              'pre': euler(v3('PreRotation'))[0], 'post': euler(v3('PostRotation'))[0].T}
        elif kind == 'AnimationCurveNode':
            nodes[vals[0]] = {a: float(props[f'd|{a}'][0]) for a in 'XYZ' if f'd|{a}' in props}
        elif kind == 'AnimationCurve':
            d = {k[0]: k[1][0] for k in kids if k[1]}
            curves[vals[0]] = np.asarray(d['KeyTime'], float) / TICKS, np.asarray(d['KeyValueFloat'], float)
    parent, moves, along = {}, {}, {}
    for _, vals, _ in top['Connections']:
        a, b = vals[1], vals[2]
        if a in bones and b in bones:
            parent[a] = b
        elif a in nodes and b in bones and vals[3] in (b'Lcl Translation', b'Lcl Rotation'):
            moves[b, chr(vals[3][4])] = a
        elif a in curves and b in nodes:
            along[b, chr(vals[3][-1])] = curves[a]
    if not along:
        raise ValueError(f'{path}: no animation in it')
    t0, t1 = min(t[0] for t, _ in along.values()), max(t[-1] for t, _ in along.values())

    def track(b, what, ts):
        base, node = np.repeat(bones[b][what][None], len(ts), 0), moves.get((b, what))
        for k, a in enumerate('XYZ'):
            if (node, a) in along:
                base[:, k] = np.interp(ts, *along[node, a])
            elif node is not None and a in nodes[node]:
                base[:, k] = nodes[node][a]
        return base

    def world(b, ts, done):
        if b not in done:
            x = bones[b]
            turn = x['pre'] @ (euler(track(b, 'R', ts)) if ts is not None else np.eye(3)[None]) @ x['post']
            place = track(b, 'T', ts) if ts is not None else x['T'][None]
            if b in parent:
                r, p = world(parent[b], ts, done)
                turn, place = r @ turn, p + np.einsum('tij,tj->ti', r, place)
            done[b] = turn, place
        return done[b]

    def pose(ts):
        done = {}
        for b in bones:
            world(b, ts, done)
        return {bones[b]['name']: (np.einsum('ji,tjk,kl->til', R.TO_SOURCE, r, R.TO_SOURCE), p @ R.TO_SOURCE / 100) for b, (r, p) in done.items()}
    return lambda times: pose(np.asarray(times, float) + t0), pose(None), t1 - t0
