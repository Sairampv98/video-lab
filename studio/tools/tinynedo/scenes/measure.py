# measure.py DUMP...: how clothes lie on the body and on each other, from raw positions. Inside = winding number, poke = edge through triangle.
import os; os.environ["OPENBLAS_NUM_THREADS"] = "1"
import sys, json, time, collections, numpy as np
def pc(x, d=1): return round(100 * float(x), d)
def winding(P, A, B, C):
    out = np.zeros(len(P), np.float32); T = [x.T.astype(np.float32) for x in (A, B, C)]
    for k, p in enumerate(P.astype(np.float32)):
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = ((t[0] - p[0], t[1] - p[1], t[2] - p[2]) for t in T)
        la, lb, lc = np.sqrt(ax*ax + ay*ay + az*az), np.sqrt(bx*bx + by*by + bz*bz), np.sqrt(cx*cx + cy*cy + cz*cz)
        det = ax*(by*cz - bz*cy) + ay*(bz*cx - bx*cz) + az*(bx*cy - by*cx)
        out[k] = np.arctan2(det, la*lb*lc + (ax*bx + ay*by + az*bz)*lc + (bx*cx + by*cy + bz*cz)*la + (cx*ax + cy*ay + cz*az)*lb).sum() / (2 * np.pi)
    return np.abs(out)
def pierce(P, Q, A, B, C):                    # which edges P-Q go through a triangle
    if not len(P): return np.zeros(1, bool)
    low, high = np.minimum(P, Q).min(0), np.maximum(P, Q).max(0)
    near = ((np.minimum(np.minimum(A, B), C) <= high) & (np.maximum(np.maximum(A, B), C) >= low)).all(-1); A, B, C = A[near], B[near], C[near]
    hit = np.zeros(len(P), bool); e1, e2 = B - A, C - A; lo, hi = np.minimum(np.minimum(A, B), C), np.maximum(np.maximum(A, B), C)
    for k in range(0, len(P), 128):
        p, q = P[k:k+128, None], Q[k:k+128, None]
        i, j = np.nonzero(((np.minimum(p, q) <= hi) & (np.maximum(p, q) >= lo)).all(-1))
        if not len(i): continue
        o = P[k + i]; d = Q[k + i] - o; h = np.cross(d, e2[j]); det = (e1[j] * h).sum(-1); ok = np.abs(det) > 1e-14; det = np.where(ok, det, 1)
        s = o - A[j]; u = (s * h).sum(-1) / det; g = np.cross(s, e1[j]); v = (d * g).sum(-1) / det; t = (e2[j] * g).sum(-1) / det
        hit[k + i[ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < 1)]] = True
    return hit
for name in sys.argv[1:]:
    t0 = time.time(); info = json.load(open(name + '.json')); raw = np.fromfile(name + '.bin', np.float32).reshape(-1, 3); at = 0; G = info['garments']; G = {k: G[k] for k in info.get('order', ['skirt0', 'skirt1', 'skirt2', 'sleeve1', 'sleeve0', 'cape'])}; rest = {}
    for k, g in G.items():
        rest[k] = raw[at:at+g['n']]; at += g['n']; g['tris'] = np.array(g['tris']).reshape(-1, 3); g['links'] = np.array(g['links']).reshape(-1, 2)
    T = np.array(info['tris']).reshape(-1, 3); log = {k: collections.defaultdict(list) for k in G}; where = {k: collections.Counter() for k in G}; layers = collections.defaultdict(list)
    for s in range(info['samples']):
        skin = raw[at:at+info['skin']]; at += info['skin']; now = {}
        for k, g in G.items(): now[k] = raw[at:at+g['n']]; at += g['n']
        A, B, C = skin[T[:, 0]], skin[T[:, 1]], skin[T[:, 2]]
        for k, g in G.items():
            P = now[k]; L = g['links']; free = np.array(g['held'] or [0] * g['n']) == 0
            box = ((A.min(0) <= P) & (A.max(0) >= P)).all(-1) & free; idx = np.nonzero(box)[0][::6]
            w = winding(P[idx], A, B, C) if len(idx) else np.zeros(0); bad = idx[w > 0.5]; deep = 0.0
            if len(bad):
                D = np.sqrt(((P[bad][:, None] - skin[None]) ** 2).sum(-1)); n = D.argmin(1); deep = D.min(1).max()
                where[k].update(info['bone'][x] for x in n)
            l = np.linalg.norm(P[L[:, 0]] - P[L[:, 1]], axis=1) / np.linalg.norm(rest[k][L[:, 0]] - rest[k][L[:, 1]], axis=1) - 1
            both = free[L[:, 0]] & free[L[:, 1]]
            q = log[k]; q['in%'].append(pc( len(bad) / max(1, free.sum() / 6), 1)); q['deep'].append(round(1000 * float(deep)))
            q['poke%'].append(pc( pierce(P[L[both, 0]], P[L[both, 1]], A, B, C).mean(), 1)); q['str'].append(pc( float(np.abs(l).mean()), 1)); q['worst'].append(pc( float(l.max())))
        for l in (1, 2):
            a, b = f'skirt{l}', f'skirt{l-1}'; La = G[a]['links']; t = G[b]['tris']; Q = now[b]
            layers[f'{l}-{l-1}'].append(pc( pierce(now[a][La[:, 0]], now[a][La[:, 1]], Q[t[:, 0]], Q[t[:, 1]], Q[t[:, 2]]).mean(), 1))
    print(f"== {name.split('dump_')[-1]}: body {len(T)} triangles, {time.time()-t0:.0f} s to measure")
    for k in G: print(f"  {k:8s} " + ' '.join(f'{x}={v}' for x, v in log[k].items()) + f" where={dict(where[k].most_common(3))}")
    print('  edges of the outer skirt through the inner one, %:', dict(layers))
    print('SCORE', name.split('dump_')[-1], ' | '.join(f"{k} in {np.mean(v['in%']):.1f} deep {max(v['deep'])} poke {np.mean(v['poke%']):.1f} str {np.mean(v['str']):.1f} worst {max(v['worst']):.0f}" for k, v in log.items()), '| layers', ' '.join(f"{np.mean(v):.1f}" for v in layers.values()))
