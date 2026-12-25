"""Painted clothes as a light sheet of cloth for the Godot plugin's soft bodies.

    python -I tools/garment_sheet.py LAYERED.glb --out WITH_SHEETS.glb [--edge 0.03] [--report sheets.json] [--views views.png]

The input is a layered GLB as tools/layers.py writes it (studio/LAYERS.md): nodes "body", "clothes" (or "clothes_NAME") and
"hair" on one skeleton, metres, Y up, the character facing +X. A painted garment there is far too dense for cloth (100,000
triangles and more) and, cut from a closed shell, it is closed where the shell was: under a skirt, for example.

For every garment node the output gets one more skinned mesh, "sheet_NAME" ("sheet_clothes" for "clothes"):

* one layer of even triangles, edges of about --edge metres (2 to 4 cm; without it the length that gives 1,000 to 5,000
  points), open at the neck, sleeves, waist and hem, no loose bits, no edge with more than two triangles;
* lying on the outside of the painted garment, a few millimetres off, and never inside the body;
* the painted garment's colours in a texture of its own, with UVs (charts of triangles that face about the same way);
* the same skin; each point takes the bone weights of the place of the painted garment it was taken from;
* COLOR_0: red says how far a point may move, 0 held to 1 free; green and blue 0, alpha 1. The plugin's soft body reads it
  (max_distance in tools/tinynedo/godot_addon/soft_body.gd). Held: the top openings it hangs from (a collar, a waistband),
  places that lie close on the body (only when the body was built from base pictures), and places where a sleeve is one
  piece with the body (the weights mix arm and trunk). Free grows with the distance from the top opening along the cloth;
* in the GLB's extras, next to "layers": "sheets", one entry per sheet with its name, its number of points, the median and
  longest edge, and the bones that hold it.

The painted garment stays in the file as it was. The same input gives the same file, byte for byte. Points are counted as
places: a point on the border of two texture charts is written twice at the same place, and the plugin welds them (its
mesh_builder.gd weld()), as it does for any model split at its texture's seams.

How: the garment's vertices are welded, the closed underside of a skirt is opened (faces that look down, below the hips, on
no arm bone, where nothing of the garment hangs lower close by), bits are dropped, points are spread over it about one edge
apart (first along its open edges), evened out three times on the surface (Lloyd), and the sheet's triangles are where three
of those points' regions meet on the garment (the dual of a Voronoi diagram on the surface). Where it cannot make a proper
sheet it says so in one sentence and writes nothing.
"""
import argparse, io, json, re, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rig_clips import read_glb, write_glb  # noqa: E402
from layers import acc_read, acc_add, texture_colours  # noqa: E402

ARM = re.compile(r'arm|hand|elbow|wrist|shoulder|clavicle|finger|thumb|palm', re.I)
TRUNK = re.compile(r'spine|chest|hips|pelvis|root|torso|belly|waist|neck', re.I)
HIPS = re.compile(r'^(hips|pelvis|root)$', re.I)
LIMB = re.compile(r'arm|hand|elbow|wrist|finger|thumb|leg|thigh|shin|calf|knee|foot|ankle|toe', re.I)
CLEAR_BODY = 0.002          # the sheet stays this far outside the body
LIFT = 0.002                # and this far outside the painted garment


class Refuse(Exception):
    """one sentence: why no proper sheet can be made"""


class Closed(Refuse):
    """a belt, a buckle, a boot with a sole: no cloth, it stays the solid piece it is"""


# ---------------------------------------------------------------------------------------------- reading the garment

def garment_nodes(doc):
    return [(i, n['name']) for i, n in enumerate(doc.get('nodes', []))
            if 'mesh' in n and re.fullmatch(r'clothes(_[A-Za-z0-9_]+)?', n.get('name', ''))]


def sheet_name(node_name):
    return 'sheet_' + ('clothes' if node_name == 'clothes' else node_name[len('clothes_'):])


def read_piece(doc, binc, ni):
    """(position, normal, linear colour RGBA, joints, weights, triangles) of a node's mesh, its primitives joined"""
    mesh = doc['meshes'][doc['nodes'][ni]['mesh']]
    P, N, C, J, W, T, base = [], [], [], [], [], [], 0
    for pr in mesh['primitives']:
        a = pr['attributes']
        if 'POSITION' not in a or 'JOINTS_0' not in a or 'WEIGHTS_0' not in a:
            continue
        p = acc_read(doc, binc, a['POSITION']).astype(np.float64)
        n = len(p)
        col = texture_colours(doc, binc, pr, acc_read(doc, binc, a['TEXCOORD_0']) if 'TEXCOORD_0' in a else None)
        if 'COLOR_0' in a:
            vc = acc_read(doc, binc, a['COLOR_0']).astype(np.float32)
            vc = np.hstack([vc, np.ones((n, 1), np.float32)]) if vc.shape[1] == 3 else vc
            col = vc if col is None else col * vc
        if col is None:
            mats = doc.get('materials') or []
            f = ((mats[pr['material']] if 'material' in pr and pr['material'] < len(mats) else {})
                 .get('pbrMetallicRoughness') or {}).get('baseColorFactor', [0.7, 0.7, 0.7, 1])
            col = np.tile(np.asarray(f, np.float32), (n, 1))
        P.append(p); C.append(col.astype(np.float32))
        J.append(acc_read(doc, binc, a['JOINTS_0'], as_float=False).astype(np.int64))
        W.append(acc_read(doc, binc, a['WEIGHTS_0']).astype(np.float64))
        t = acc_read(doc, binc, pr['indices'], as_float=False).reshape(-1, 3).astype(np.int64) if 'indices' in pr \
            else np.arange(n).reshape(-1, 3)
        T.append(t + base); base += n
    if not P:
        raise Refuse('it has no skinned triangles')
    return np.concatenate(P), np.concatenate(C), np.concatenate(J), np.concatenate(W), np.concatenate(T)


def weld(pos, tris):
    """one vertex per place (to 0.01 mm); returns (index of the first vertex of each place, triangles on the places)"""
    key = np.round(pos * 1e5).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    t = inv.reshape(-1)[tris]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]
    _, keep = np.unique(np.sort(t, 1), axis=0, return_index=True)
    return first, t[np.sort(keep)]


def face_normals(pos, tris):
    c = np.cross(pos[tris[:, 1]] - pos[tris[:, 0]], pos[tris[:, 2]] - pos[tris[:, 0]])
    a = np.linalg.norm(c, axis=1)
    return c / np.maximum(a, 1e-20)[:, None], 0.5 * a


def vertex_normals(pos, tris):
    fn = np.cross(pos[tris[:, 1]] - pos[tris[:, 0]], pos[tris[:, 2]] - pos[tris[:, 0]])
    vn = np.zeros_like(pos)
    for k in range(3):
        np.add.at(vn, tris[:, k], fn)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-20)


def closest_on_triangles(p, a, b, c):
    """the closest point to each p on its triangle (a, b, c), all (n, 3) (Ericson, Real-Time Collision Detection 5.1.5)"""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = np.einsum('ij,ij->i', ab, ap), np.einsum('ij,ij->i', ac, ap)
    bp = p - b; d3, d4 = np.einsum('ij,ij->i', ab, bp), np.einsum('ij,ij->i', ac, bp)
    cp = p - c; d5, d6 = np.einsum('ij,ij->i', ab, cp), np.einsum('ij,ij->i', ac, cp)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    den = np.where(np.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc)
    v, w = vb / den, vc / den
    out = a + ab * v[:, None] + ac * w[:, None]                                  # inside the face
    with np.errstate(divide='ignore', invalid='ignore'):
        cases = [
            ((vc <= 0) & (d1 >= 0) & (d3 <= 0), a + ab * np.nan_to_num(d1 / (d1 - d3))[:, None]),
            ((vb <= 0) & (d2 >= 0) & (d6 <= 0), a + ac * np.nan_to_num(d2 / (d2 - d6))[:, None]),
            ((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0),
             b + (c - b) * np.nan_to_num((d4 - d3) / ((d4 - d3) + (d5 - d6)))[:, None]),
            ((d6 >= 0) & (d5 <= d6), c), ((d3 >= 0) & (d4 <= d3), b), ((d1 <= 0) & (d2 <= 0), a)]
    for m, q in cases:                                                           # the later ones win: corners, then edges
        out = np.where(m[:, None], q, out)
    return out


class Surface:
    """a closed shape: the signed distance of points to it (outside positive) and the way out at the nearest place"""
    def __init__(self, pos, tris):
        from scipy.spatial import cKDTree
        self.a, self.b, self.c = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
        self.n, _ = face_normals(pos, tris)
        self.vn = vertex_normals(pos, tris)
        self.pos, self.tris = pos, tris
        self.tree = cKDTree((self.a + self.b + self.c) / 3)

    def signed(self, p, k=12):
        _, cand = self.tree.query(p, k=min(k, len(self.a)))
        best_d = np.full(len(p), np.inf); best_q = np.zeros_like(p); best_f = np.zeros(len(p), int)
        for j in range(cand.shape[1]):
            f = cand[:, j]
            q = closest_on_triangles(p, self.a[f], self.b[f], self.c[f])
            d = np.linalg.norm(p - q, axis=1)
            better = d < best_d - 1e-12
            best_d[better], best_q[better], best_f[better] = d[better], q[better], f[better]
        # the way out at that place: the face's normal inside a face, the corners' normals blended on an edge or a corner
        L = np.stack([np.linalg.norm(np.cross(self.b[best_f] - best_q, self.c[best_f] - best_q), axis=1),
                      np.linalg.norm(np.cross(self.c[best_f] - best_q, self.a[best_f] - best_q), axis=1),
                      np.linalg.norm(np.cross(self.a[best_f] - best_q, self.b[best_f] - best_q), axis=1)], 1)
        L /= np.maximum(L.sum(1, keepdims=True), 1e-30)
        out = np.einsum('ij,ijk->ik', L, self.vn[self.tris[best_f]])
        out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-20)
        sign = np.where(np.einsum('ij,ij->i', p - best_q, out) < 0, -1.0, 1.0)
        return sign * best_d, out, best_q


def edges_of(tris):
    """(unique undirected edges (m,2), for every triangle side its edge number (n,3))"""
    e = np.stack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]], 1).reshape(-1, 2)
    u, inv = np.unique(np.sort(e, 1), axis=0, return_inverse=True)
    return u, inv.reshape(-1, 3)


def boundary_edges(tris):
    u, inv = edges_of(tris)
    cnt = np.bincount(inv.ravel(), minlength=len(u))
    return u[cnt == 1], u, cnt


def components(n_faces, tris):
    """component number of every triangle, triangles joined by a shared edge"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, inv = edges_of(tris)
    f = np.repeat(np.arange(n_faces), 3)
    e = inv.ravel()
    g = coo_matrix((np.ones(len(f)), (f, e + n_faces)), shape=(n_faces + inv.max() + 1,) * 2)
    _, lab = connected_components(g, directed=False)
    return lab[:n_faces]


def surface_graph(pos, tris):
    from scipy.sparse import coo_matrix
    u, _ = edges_of(tris)
    w = np.linalg.norm(pos[u[:, 0]] - pos[u[:, 1]], axis=1) + 1e-9
    n = len(pos)
    return coo_matrix((np.r_[w, w], (np.r_[u[:, 0], u[:, 1]], np.r_[u[:, 1], u[:, 0]])), shape=(n, n)).tocsr()


def loops(bedges):
    """the boundary as closed loops of vertices (each a list), in a fixed order"""
    nxt = {}
    for a, b in bedges.tolist():
        nxt.setdefault(a, []).append(b); nxt.setdefault(b, []).append(a)
    seen, out = set(), []
    for s in sorted(nxt):
        if s in seen:
            continue
        loop, prev, cur = [s], None, s
        seen.add(s)
        while True:
            nb = [x for x in sorted(nxt[cur]) if x != prev and (x not in seen or (x == s and len(loop) > 2))]
            if not nb or nb[0] == s:
                break
            prev, cur = cur, nb[0]
            seen.add(cur); loop.append(cur)
        out.append(loop)
    return out


# ---------------------------------------------------------------------------------------------- shaping the garment

def split_marked(tris, inv, mid):
    """triangles with the sides that have a middle point (mid[edge] >= 0) cut there: one cut side makes two triangles, two
    make three, three make four. inv: every triangle side's edge number"""
    out = []
    for f in range(len(tris)):
        m = mid[inv[f]]                          # the middles of sides 01, 12, 20
        v0, v1, v2 = tris[f]
        k = int((m >= 0).sum())
        if k == 0:
            out.append([v0, v1, v2])
        elif k == 3:
            out += [[v0, m[0], m[2]], [m[0], v1, m[1]], [m[2], m[1], v2], [m[0], m[1], m[2]]]
        else:
            r, s_ = [v0, v1, v2], list(m)
            if k == 1:                           # side j: from corner j to corner j+1
                j = next(x for x in range(3) if s_[x] >= 0)
                A, B, C = r[j], r[(j + 1) % 3], r[(j + 2) % 3]
                out += [[A, s_[j], C], [s_[j], B, C]]
            else:                                # two sides cut: side j stays
                j = next(x for x in range(3) if s_[x] < 0)
                A, B, C = r[(j + 1) % 3], r[(j + 2) % 3], r[j]
                mab, mbc = s_[(j + 1) % 3], s_[(j + 2) % 3]
                out += [[A, mab, mbc], [mab, B, mbc], [A, mbc, C]]
    return np.array(out)


def refine(pos, col, wj, ww, tris, longest):
    """split every edge longer than `longest` at its middle, until none is: a garment with long thin triangles (a step
    across a sleeve's end) gets vertices to put the sheet's points on. A new vertex takes the colour of the middle and the
    bones of the edge's first end."""
    for _ in range(10):
        u, inv = edges_of(tris)
        L = np.linalg.norm(pos[u[:, 0]] - pos[u[:, 1]], axis=1)
        cut = L > longest
        if not cut.any():
            break
        mid = -np.ones(len(u), int)
        mid[cut] = len(pos) + np.arange(cut.sum())
        a, b = u[cut, 0], u[cut, 1]
        pos = np.vstack([pos, 0.5 * (pos[a] + pos[b])]); col = np.vstack([col, 0.5 * (col[a] + col[b])])
        wj = np.vstack([wj, wj[a]]); ww = np.vstack([ww, ww[a]])
        tris = split_marked(tris, inv, mid)
    return pos, col, wj, ww, tris


def open_underside(pos, tris, joints_of, wj, ww, hips_y, height):
    """triangles to keep: without the closed underside of a skirt (they look down, lie below the hips, hang on no arm bone,
    and nothing of the garment hangs lower within a hand's width)"""
    fn, _ = face_normals(pos, tris)
    cen = pos[tris].mean(1)
    dom = wj[tris[:, 0], np.argmax(ww[tris[:, 0]], 1)]
    arm = np.array([bool(ARM.search(joints_of[j])) for j in dom])
    cand = np.where((fn[:, 1] < -0.5) & (cen[:, 1] < hips_y) & ~arm)[0]
    keep = np.ones(len(tris), bool)
    if len(cand):                                 # the lowest garment point in each square of a hand's width, and its neighbours
        r = 0.06 * height
        cell = np.floor(pos[:, [0, 2]] / r).astype(np.int64)
        lo = {}
        for (cx, cz), y in zip(map(tuple, cell.tolist()), pos[:, 1].tolist()):
            if y < lo.get((cx, cz), np.inf):
                lo[(cx, cz)] = y
        cc = np.floor(cen[cand][:, [0, 2]] / r).astype(np.int64)
        for f, (cx, cz) in zip(cand.tolist(), cc.tolist()):
            low = min(lo.get((cx + dx, cz + dz), np.inf) for dx in (-1, 0, 1) for dz in (-1, 0, 1))
            if low > cen[f, 1] - 0.02 * height:
                keep[f] = False
    return keep


def spread_points(pos, tris, graph, bloops, edge):
    """points about `edge` apart over the surface: first along the open edges, then the rest; then evened out (Lloyd).
    Returns (point vertices, region of every vertex)."""
    from scipy.sparse.csgraph import dijkstra
    from scipy.spatial import cKDTree
    chosen = []
    for lp in bloops:
        p = pos[lp + lp[:1]]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        k = max(3, int(round(s[-1] / edge)))
        chosen += [lp[int(np.argmin(np.abs(s[:-1] - x)))] for x in np.arange(k) * s[-1] / k]
    fixed = len(chosen)
    r = 0.88 * edge
    cell = r
    grid = {}

    def free(p):
        c = np.floor(p / cell).astype(int)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for q in grid.get((c[0] + dx, c[1] + dy, c[2] + dz), ()):
                        if np.sum((pos[q] - p) ** 2) < r * r:
                            return False
        return True

    for v in chosen:
        grid.setdefault(tuple(np.floor(pos[v] / cell).astype(int)), []).append(v)
    order = np.lexsort((pos[:, 2], pos[:, 0], pos[:, 1]))
    for v in order.tolist():
        if free(pos[v]):
            chosen.append(v); grid.setdefault(tuple(np.floor(pos[v] / cell).astype(int)), []).append(v)
    pts = np.array(sorted(set(chosen[:fixed]), key=chosen.index) + [v for v in chosen[fixed:] if v not in set(chosen[:fixed])])
    nfix = len(set(chosen[:fixed]))
    # vertex areas, for the centre of a region
    _, fa = face_normals(pos, tris)
    va = np.zeros(len(pos))
    for k in range(3):
        np.add.at(va, tris[:, k], fa / 3)
    for _ in range(3):
        _, _, src = dijkstra(graph, indices=pts, min_only=True, return_predecessors=True)
        reg = np.searchsorted(np.sort(pts), src)
        order_pts = np.argsort(pts)
        reg = order_pts[reg]                                    # region number = index into pts
        w = va[:, None] * pos
        cen = np.zeros((len(pts), 3)); np.add.at(cen, reg, w)
        ar = np.bincount(reg, va, len(pts))
        cen /= np.maximum(ar, 1e-20)[:, None]
        new = pts.copy()
        for i in range(nfix, len(pts)):
            members = np.where(reg == i)[0]
            if len(members):
                new[i] = members[np.argmin(np.sum((pos[members] - cen[i]) ** 2, 1))]
        if np.array_equal(new, pts):
            break
        pts = new
    _, _, src = dijkstra(graph, indices=pts, min_only=True, return_predecessors=True)
    order_pts = np.argsort(pts)
    reg = order_pts[np.searchsorted(pts[order_pts], src)]
    return pts, reg, nfix


def dual_triangles(tris, reg):
    """sheet triangles: where three regions meet on a garment triangle, oriented as that triangle"""
    c = reg[tris]
    ok = (c[:, 0] != c[:, 1]) & (c[:, 1] != c[:, 2]) & (c[:, 2] != c[:, 0])
    c = c[ok]
    key = np.sort(c, 1)
    u, first, support = np.unique(key, axis=0, return_index=True, return_counts=True)
    order = np.argsort(first)
    return c[first[order]], support[order]


def make_manifold(t, support):
    """drop triangles until no edge has more than two, keeping the best supported; then orient every component the same way"""
    t, support = t.copy(), support.copy()
    for _ in range(20):
        u, inv = edges_of(t)
        cnt = np.bincount(inv.ravel(), minlength=len(u))
        bad = np.where(cnt > 2)[0]
        if not len(bad):
            break
        drop = set()
        for e in bad.tolist():
            fs = np.where((inv == e).any(1))[0]
            fs = fs[np.lexsort((fs, -support[fs]))]
            drop.update(fs[2:].tolist())
        keep = np.array([i not in drop for i in range(len(t))])
        t, support = t[keep], support[keep]
    # consistent orientation inside each component: two triangles on an edge run it in opposite directions
    u, inv = edges_of(t)
    by_edge = {}
    for f in range(len(t)):
        for k in range(3):
            by_edge.setdefault(int(inv[f, k]), []).append(f)
    done = np.zeros(len(t), bool)
    for s in range(len(t)):
        if done[s]:
            continue
        done[s] = True
        stack = [s]
        while stack:
            f = stack.pop()
            for k in range(3):
                a, b = t[f, k], t[f, (k + 1) % 3]
                for g in by_edge[int(inv[f, k])]:
                    if g == f or done[g]:
                        continue
                    row = t[g].tolist()
                    i = row.index(a)
                    if row[(i + 1) % 3] == b:           # same direction: turn g round
                        t[g] = t[g][::-1]
                    done[g] = True
                    stack.append(g)
    return t, support


def bowties(t, n):
    """vertices whose triangles make more than one fan"""
    bad = []
    vf = [[] for _ in range(n)]
    for f, row in enumerate(t.tolist()):
        for v in row:
            vf[v].append(f)
    for v in range(n):
        fs = vf[v]
        if len(fs) < 2:
            continue
        adj = {f: set() for f in fs}
        for i, f in enumerate(fs):
            for g in fs[i + 1:]:
                if len(set(t[f]) & set(t[g])) == 2:
                    adj[f].add(g); adj[g].add(f)
        seen, stack = {fs[0]}, [fs[0]]
        while stack:
            for g in adj[stack.pop()]:
                if g not in seen:
                    seen.add(g); stack.append(g)
        if len(seen) != len(fs):
            bad.append((v, fs, seen))
    return bad


def fill_small_holes(t, P, garment_edge_pts, edge):
    """close the holes inside the sheet: loops the dual left away from the garment's own open edges, and loops shorter than 3.5
    edges anywhere (a spot of another colour part inside a garment cut by colour leaves one: cloth has no such holes)"""
    from scipy.spatial import cKDTree
    be, _, _ = boundary_edges(t)
    if not len(be):
        return t, 0
    near = cKDTree(garment_edge_pts) if len(garment_edge_pts) else None
    added, out = 0, [t]
    count = {}                                           # triangles on each edge: a patch must not bring a third one to any
    for f in t.tolist():
        for k in range(3):
            e = (min(f[k], f[(k + 1) % 3]), max(f[k], f[(k + 1) % 3]))
            count[e] = count.get(e, 0) + 1
    for lp in loops(be):
        if len(lp) < 3:
            continue
        d = near.query(P[lp])[0] if near is not None else np.full(len(lp), np.inf)
        perimeter = float(np.linalg.norm(P[lp] - P[lp[1:] + lp[:1]], axis=1).sum())
        if perimeter > 3.5 * edge and (np.mean(d < 0.6 * edge) > 0.5 or len(lp) > 12):
            continue                                     # a real opening (or too big to call a hole); a tiny one is a hole
        lp = list(lp)
        # orientation: the loop runs opposite to the triangles next to it
        a, b = lp[0], lp[1]
        has = np.where(((t == a).any(1)) & ((t == b).any(1)))[0]
        if len(has):
            row = t[has[0]].tolist(); i = row.index(a)
            if row[(i + 1) % 3] == b:
                lp = lp[::-1]
        patch, new = [], dict(count)
        while len(lp) > 3:                               # cut the ear with the shortest new side that is not an edge yet
            free = [i for i in range(len(lp)) if (min(lp[i - 1], lp[(i + 1) % len(lp)]), max(lp[i - 1], lp[(i + 1) % len(lp)])) not in new]
            if not free:
                break
            best = min(free, key=lambda i: (np.linalg.norm(P[lp[i - 1]] - P[lp[(i + 1) % len(lp)]]), i))
            patch.append([lp[best - 1], lp[best], lp[(best + 1) % len(lp)]])
            for a, b in ((0, 1), (1, 2), (2, 0)):
                e = (min(patch[-1][a], patch[-1][b]), max(patch[-1][a], patch[-1][b])); new[e] = new.get(e, 0) + 1
            del lp[best]
        patch.append(lp)
        for a, b in ((0, 1), (1, 2), (2, 0)) if len(lp) == 3 else ():
            e = (min(lp[a], lp[b]), max(lp[a], lp[b])); new[e] = new.get(e, 0) + 1
        if len(lp) > 3 or max(new.values()) > 2:         # it cannot be closed in one layer: it stays a small hole
            continue
        count = new
        out.append(np.array(patch)); added += len(patch)
    return np.concatenate(out), added


# ---------------------------------------------------------------------------------------------- texture charts

def charts(P, t, max_faces=400, cos_lim=0.64):
    """charts of triangles that face about the same way as their first triangle, each flat-projected without a fold"""
    fn, _ = face_normals(P, t)
    u, inv = edges_of(t)
    by_edge = {}
    for f in range(len(t)):
        for k in range(3):
            by_edge.setdefault(int(inv[f, k]), []).append(f)
    chart = -np.ones(len(t), int)
    out = []
    for s in range(len(t)):
        if chart[s] >= 0:
            continue
        n = fn[s]
        a = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0])
        bu = np.cross(n, a); bu /= np.linalg.norm(bu); bv = np.cross(n, bu)
        cid = len(out)
        members, queue = [s], [s]
        chart[s] = cid
        while queue and len(members) < max_faces:
            f = queue.pop(0)
            for k in range(3):
                for g in by_edge[int(inv[f, k])]:
                    if chart[g] >= 0 or fn[g] @ n < cos_lim:
                        continue
                    q = P[t[g]] @ np.stack([bu, bv], 1)
                    if (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[1, 1] - q[0, 1]) * (q[2, 0] - q[0, 0]) <= 0:
                        continue
                    chart[g] = cid; members.append(g); queue.append(g)
                    if len(members) >= max_faces:
                        break
        out.append((members, bu, bv))
    return out


def bake(P, t, g_pos, g_col):
    """(per corner UVs (n,3,2), the corner's chart vertex ids (n,3), chart vertex -> sheet point, PNG bytes)"""
    from PIL import Image
    from scipy.spatial import cKDTree
    tree = cKDTree(g_pos)
    ch = charts(P, t)
    total = sum(face_normals(P, t[m])[1].sum() for m, _, _ in ch)
    size = 1024 if total < 0.6 else 2048
    pad = 3
    texel = np.sqrt(total / (0.45 * size * size))         # metres a pixel: the charts take about half the picture
    for _ in range(12):                                   # shelf packing, tallest first; coarser until it fits
        boxes = []
        for m, bu, bv in ch:
            idx = np.unique(t[m])
            q = P[idx] @ np.stack([bu, bv], 1)
            lo = q.min(0)
            wh = np.ceil((q.max(0) - lo) / texel).astype(int) + 2 * pad
            boxes.append((idx, q, lo, wh))
        order = sorted(range(len(boxes)), key=lambda i: (-boxes[i][3][1], -boxes[i][3][0], i))
        x = y = shelf = 0
        place = {}
        for i in order:
            w, h = boxes[i][3]
            if x + w > size:
                x, y, shelf = 0, y + shelf, 0
            place[i] = (x, y); x += w; shelf = max(shelf, h)
        if y + shelf <= size:
            break
        texel *= 1.12
    else:
        raise Refuse('its texture charts do not fit in a 2048 picture')
    img = np.zeros((size, size, 4), np.float32)
    have = np.zeros((size, size), bool)
    corner_uv = np.zeros((len(t), 3, 2))
    corner_vid = np.zeros((len(t), 3), int)
    vert_of = []
    for ci, (m, bu, bv) in enumerate(ch):
        idx, q, lo, wh = boxes[ci]
        ox, oy = place[ci]
        pix = (q - lo) / texel + pad + np.array([ox, oy])         # pixel coordinates of this chart's points
        local = {v: k for k, v in enumerate(idx.tolist())}
        base = len(vert_of)
        vert_of += idx.tolist()
        for f in m:
            for k in range(3):
                v = int(t[f, k])
                corner_vid[f, k] = base + local[v]
                corner_uv[f, k] = pix[local[v]] / size
            tri = pix[[local[int(v)] for v in t[f]]]
            x0, y0 = np.floor(tri.min(0) - 1).astype(int); x1, y1 = np.ceil(tri.max(0) + 1).astype(int)
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            c = np.stack([gx.ravel() + 0.5, gy.ravel() + 0.5], 1)
            a, b, cc = tri
            den = (b[1] - cc[1]) * (a[0] - cc[0]) + (cc[0] - b[0]) * (a[1] - cc[1])
            if abs(den) < 1e-12:
                continue
            l1 = ((b[1] - cc[1]) * (c[:, 0] - cc[0]) + (cc[0] - b[0]) * (c[:, 1] - cc[1])) / den
            l2 = ((cc[1] - a[1]) * (c[:, 0] - cc[0]) + (a[0] - cc[0]) * (c[:, 1] - cc[1])) / den
            l3 = 1 - l1 - l2
            inside = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
            if not inside.any():
                continue
            L = np.clip(np.stack([l1, l2, l3], 1)[inside], 0, None)
            L /= L.sum(1, keepdims=True)
            p3 = L @ P[t[f]]
            gx_, gy_ = gx.ravel()[inside], gy.ravel()[inside]
            ok = (gx_ >= 0) & (gx_ < size) & (gy_ >= 0) & (gy_ < size)
            img[gy_[ok], gx_[ok]] = colour_at_tree(p3[ok], g_col, tree)
            have[gy_[ok], gx_[ok]] = True
    # spread colour into the padding, so the texture's filtering never takes the black around a chart
    for _ in range(pad + 1):
        acc = np.zeros_like(img); n = np.zeros(have.shape)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            acc += np.roll(np.roll(img * have[..., None], dy, 0), dx, 1)
            n += np.roll(np.roll(have, dy, 0), dx, 1)
        grow = ~have & (n > 0)
        img[grow] = acc[grow] / n[grow][:, None]
        have |= grow
    rgb = np.clip(img[..., :3], 0, 1)
    srgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - 0.055)
    a8 = np.dstack([np.round(srgb * 255), np.full(rgb.shape[:2] + (1,), 255)]).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(a8, 'RGBA').convert('RGB').save(buf, 'PNG', optimize=False, compress_level=6)
    return corner_uv, corner_vid, np.array(vert_of), buf.getvalue(), size, len(ch), round(float(texel) * 1000, 2)


def colour_at_tree(points, g_col, tree):
    d, i = tree.query(points, k=3)
    w = 1.0 / np.maximum(d, 1e-5)
    w /= w.sum(1, keepdims=True)
    return (g_col[i] * w[..., None]).sum(1)


# ---------------------------------------------------------------------------------------------- one garment

def goes_round(P, a, b, near, slab):
    """for each point: whether the cloth within `near` metres of the bone a-b goes round it at that place, in 7 of 8 directions at
    least. A sleeve and tights do. The flap of a coat lies as close, but only on the outer side of the leg."""
    ab = b - a
    L = float(np.linalg.norm(ab))
    out = np.zeros(len(P), bool)
    if L < 1e-9:
        return out
    ax = ab / L
    x = np.cross(ax, [0.0, 0.0, 1.0] if abs(ax[2]) < 0.9 else [1.0, 0.0, 0.0]); x /= np.linalg.norm(x)
    y = np.cross(ax, x)
    r = P - a
    along, u, v = r @ ax, r @ x, r @ y
    ok = (np.hypot(u, v) < near) & (along > -slab) & (along < L + slab)
    way = (np.floor((np.arctan2(v, u) / (2 * np.pi) + 0.5) * 8).astype(int)) % 8
    for i in np.where(ok)[0]:
        out[i] = len(np.unique(way[ok & (np.abs(along - along[i]) < slab)])) >= 7
    return out


def make_sheet(doc, binc, gi, body, joints_of, hips_y, mode, edge=None, bones=None):
    """everything of one sheet, or Refuse"""
    from scipy.spatial import cKDTree
    from scipy.sparse.csgraph import dijkstra
    pos0, col0, j0, w0, tris0 = read_piece(doc, binc, gi)
    first, tris = weld(pos0, tris0)
    pos, col, wj, ww = pos0[first], col0[first], j0[first], w0[first]
    height = max(float(np.ptp(body.pos[:, 1])) if body is not None else 0.0, float(np.ptp(pos[:, 1])), 0.3)
    # built by itself it is open where it should be: there is no underside to open
    keep = np.ones(len(tris), bool) if mode == 'separate' else open_underside(pos, tris, joints_of, wj, ww, hips_y, height)
    opened = int((~keep).sum())
    tris = tris[keep]
    if not len(tris):
        raise Refuse('nothing of the garment is left once its underside is opened')
    lab = components(len(tris), tris)
    _, fa = face_normals(pos, tris)
    area = np.bincount(lab, fa)
    big = area >= 0.15 * area.max()
    dropped = float(area[~big].sum())
    tris = tris[big[lab]]
    used, inv = np.unique(tris.ravel(), return_inverse=True)
    pos, col, wj, ww, tris = pos[used], col[used], wj[used], ww[used], inv.reshape(-1, 3)
    A = float(face_normals(pos, tris)[1].sum())
    if A < 0.02:
        raise Refuse(f'the garment is only {A * 1e4:.0f} square centimetres, too small for cloth')
    if edge is None:                              # 3 cm, or what gives 1,000 to 5,000 points, kept within 2 to 4 cm
        n_of = lambda e: 2 * A / (np.sqrt(3) * e * e)
        lo, hi = np.sqrt(2 * A / (np.sqrt(3) * 5000)), np.sqrt(2 * A / (np.sqrt(3) * 1000))
        edge = float(np.clip(np.clip(0.03, 1.03 * lo, 0.97 * hi), 0.02, 0.04))
    pos, col, wj, ww, tris = refine(pos, col, wj, ww, tris, edge / 3)
    gn = vertex_normals(pos, tris)
    graph = surface_graph(pos, tris)
    gb, _, _ = boundary_edges(tris)
    bl = [lp for lp in loops(gb) if len(lp) >= 3]
    target = edge
    for attempt in range(3):
        pts, reg, nfix = spread_points(pos, tris, graph, bl, target)
        t, support = dual_triangles(tris, reg)
        t, support = make_manifold(t, support)
        P = pos[pts]
        t, filled = fill_small_holes(t, P, pos[np.unique(gb)] if len(gb) else np.zeros((0, 3)), edge)
        u, _ = edges_of(t)
        med = float(np.median(np.linalg.norm(P[u[:, 0]] - P[u[:, 1]], axis=1)))
        if abs(med / edge - 1) < 0.1:
            break
        target *= edge / med
    # keep only the points the triangles use, and drop slivers of points that are no longer joined
    lab = components(len(t), t)
    cnt = np.bincount(lab)
    t = t[cnt[lab] >= 0.02 * len(t)]
    used, inv = np.unique(t.ravel(), return_inverse=True)
    t = inv.reshape(-1, 3)
    src = pts[used]
    P = pos[src].copy()
    # checks of the shape: one layer, two triangles at most on an edge, no fan touching another
    u, einv = edges_of(t)
    ecnt = np.bincount(einv.ravel(), minlength=len(u))
    if (ecnt > 2).any():
        raise Refuse(f'{int((ecnt > 2).sum())} edges of its sheet would belong to more than two triangles')
    bt = bowties(t, len(P))
    for v, fs, seen in bt:                        # a point where two fans touch: the smaller fan is dropped
        small = [f for f in fs if f not in seen] if len(seen) * 2 >= len(fs) else sorted(seen)
        t[small] = -1
    if bt:
        t = t[(t >= 0).all(1)]
        used, inv = np.unique(t.ravel(), return_inverse=True)
        t = inv.reshape(-1, 3); src = src[used]; P = pos[src].copy()
        if bowties(t, len(P)):
            raise Refuse('its sheet has points where two separate fans of triangles touch')
    # orientation: the triangles face as the garment does
    fn, _ = face_normals(P, t)
    if np.sum(np.einsum('ij,ij->i', fn, gn[src[t[:, 0]]])) < 0:
        t = t[:, ::-1]
    # on the outside of the garment, a few millimetres off
    P = P + gn[src] * LIFT
    gtree = cKDTree(pos)
    for _ in range(2):                            # a triangle's middle dips under a curved garment: lift its corners
        cen = P[t].mean(1)
        _, nn = gtree.query(cen)
        s = np.einsum('ij,ij->i', cen - pos[nn], gn[nn])
        need = np.zeros(len(P))
        for k in range(3):
            np.maximum.at(need, t[:, k], np.maximum(0, LIFT - s))
        P += gn[src] * need[:, None]
    # never inside the body
    pushed = 0
    crease = np.zeros(len(pos), bool)
    if body is not None:
        start, far = P.copy(), 0.4 * edge         # no point goes farther than this from the garment: at a ragged cuff the ways out
                                                  # of the body point in all directions, and flaps would stand off the wrist
        crease = body.signed(pos)[0] < CLEAR_BODY  # where the painted garment itself is in or on the body: an armpit, a sleeve
                                                  # pressed on the trunk. The sheet can only follow the garment there
        for _ in range(3):
            sd, out, _ = body.signed(P)
            bad = sd < CLEAR_BODY
            if not bad.any():
                break
            pushed += int(bad.sum())
            cand = P[bad] + out[bad] * (CLEAR_BODY - sd[bad])[:, None]
            ok = np.linalg.norm(cand - start[bad], axis=1) <= far
            P[np.where(bad)[0][ok]] = cand[ok]
        eu0, _ = edges_of(t)
        alone = np.arange(len(P))[:, None]
        for it in range(36):                      # the middles of edges and triangles too: lift their corners as far as the
            moved = False                         # deepest of them needs, the body's way out
            last = it >= 30                       # what is left may go farther, but not where the garment itself is in the body
            for q, owners in ((P[t].mean(1), t), (0.5 * (P[eu0[:, 0]] + P[eu0[:, 1]]), eu0), *([(P.copy(), alone)] if last else [])):
                sd, out, _ = body.signed(q)
                bad = np.where(sd < CLEAR_BODY)[0]
                if last and crease.any():
                    bad = bad[cKDTree(pos[crease]).query(q[bad], distance_upper_bound=0.5 * edge)[0] == np.inf]
                if not len(bad):
                    continue
                moved = True
                need = np.zeros(len(P))
                for k in range(owners.shape[1]):
                    np.maximum.at(need, owners[bad, k], CLEAR_BODY - sd[bad] + 0.0005)
                lifted = need > 0
                way = np.zeros_like(P)
                for k in range(owners.shape[1]):
                    np.add.at(way, owners[bad, k], out[bad])
                way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-20)
                cand = P[lifted] + way[lifted] * need[lifted, None]
                ok = body.signed(cand)[0] >= CLEAR_BODY            # a move that puts the point itself into the body is not made
                ok &= last | (np.linalg.norm(cand - start[lifted], axis=1) <= far)
                idx = np.where(lifted)[0][ok]
                P[idx] = cand[ok]
                pushed += int(len(bad))
            if not moved and last:
                break
    # how free each point is
    sg = surface_graph(P, t)
    be, eu, ec = boundary_edges(t)
    sl = [lp for lp in loops(be) if len(lp) >= 3]
    if not sl:
        raise Closed('its sheet has no open edge to hang from (a closed garment)')
    ys = np.array([P[lp, 1].mean() for lp in sl])
    top = [lp for lp, y in zip(sl, ys) if y >= np.quantile(P[:, 1], 0.75)] or [sl[int(np.argmax(ys))]]
    # the edge of an open coat is one loop: neck, fronts and hem. Only its top holds; hung from all of it, the hem could not swing
    tall = float(np.ptp(P[:, 1]))
    hang = sorted(set(v for lp in top for v in lp
                      if np.ptp(P[lp, 1]) < 0.5 * tall or P[v, 1] >= P[lp, 1].max() - 0.15 * tall))
    geo = dijkstra(sg, indices=hang, min_only=True)
    reach = max(0.10, 0.35 * float(np.ptp(P[:, 1])))
    red = np.clip(geo / reach, 0, 1)
    sj, sw = wj[src], ww[src]
    names = np.array([joints_of[j] for j in range(len(joints_of))])
    arm_w = (sw * np.vectorize(lambda j: bool(ARM.search(names[j])))(sj)).sum(1)
    trunk_w = (sw * np.vectorize(lambda j: bool(TRUNK.search(names[j])))(sj)).sum(1)
    fused = (arm_w >= 0.2) & (trunk_w >= 0.2)
    red[fused] = 0
    near_crease = np.zeros(len(P), bool)
    if crease.any():
        near_crease = cKDTree(pos[crease]).query(P, distance_upper_bound=0.5 * edge)[0] < np.inf
        red[near_crease] = 0
        fused = fused | near_crease
    # cloth that wraps one arm or leg closely (a sleeve, tights) is held; cloth far out from the limb it hangs on (a skirt's hem) is free
    tight = np.zeros(len(P), bool)
    if bones is not None:
        dom = sj[np.arange(len(P)), np.argmax(sw, 1)]
        limb = np.array([bool(LIMB.search(names[j])) for j in dom])
        H = height
        d = np.full(len(P), np.inf)
        wraps = np.zeros(len(P), bool)
        for j in np.unique(dom[limb]):
            m = limb & (dom == j)
            for a, b in bones.get(int(j), []):
                ab = b - a
                u = np.clip(((P[m] - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
                d[m] = np.minimum(d[m], np.linalg.norm(P[m] - (a + u[:, None] * ab), axis=1))
                wraps |= m & goes_round(P, a, b, 0.06 * H, 0.03 * H)
        limb &= wraps
        term = np.where(limb, np.clip((d - 0.055 * H) / (0.05 * H), 0, 1), 1.0)
        tight = limb & (term < 0.05)
        red = np.minimum(red, term)
    close = np.zeros(len(P), bool)
    if body is not None and mode in ('base', 'separate'):
        gap = np.abs(body.signed(P)[0])
        red = np.minimum(red, np.clip((gap - 0.015) / 0.06, 0, 1))
        close = gap < 0.015
    held = np.zeros(len(P), bool); held[hang] = True
    for _ in range(3):                            # smooth along the cloth, the held points stay held
        acc = np.zeros(len(P)); n = np.zeros(len(P))
        for a, b in eu.tolist():
            acc[a] += red[b]; acc[b] += red[a]; n[a] += 1; n[b] += 1
        red = np.where(held | fused, 0.0, 0.5 * red + 0.5 * acc / np.maximum(n, 1))
    red = np.round(red, 4)
    hold_bones = sorted({str(names[sj[i, np.argmax(sw[i])]]) for i in np.where(red < 0.05)[0]})
    lengths = np.linalg.norm(P[eu[:, 0]] - P[eu[:, 1]], axis=1)
    # how far off the painted garment: from the sheet's corners, middles of edges and of triangles
    probe = np.vstack([P, 0.5 * (P[eu[:, 0]] + P[eu[:, 1]]), P[t].mean(1)])
    off = gtree.query(probe)[0]
    inside_body = in_crease = 0
    if body is not None:
        sdp = body.signed(probe)[0]
        cr = np.zeros(len(probe), bool)
        if crease.any():                          # within half an edge of such a place
            cr = cKDTree(pos[crease]).query(probe, distance_upper_bound=0.5 * edge)[0] < np.inf
        in_crease = int(((sdp < 0) & cr).sum())
        ins = (sdp < 0) & ~cr
        inside_body = int(ins.sum()); make_sheet.inside = (probe[ins], sdp[ins], P, t)
    uv, cv, vert_of, png, size, nch, mm = bake(P, t, pos, col)
    info = {'edge_m': round(edge, 4), 'points': int(len(P)), 'triangles': int(len(t)),
            'median_edge_m': round(float(np.median(lengths)), 4), 'longest_edge_m': round(float(lengths.max()), 4),
            'shortest_edge_m': round(float(lengths.min()), 4),
            'open_edges': [int(len(lp)) for lp in sl], 'hang_from_edges': int(len(top)),
            'hold_bones': hold_bones, 'held_points': int((red < 0.05).sum()), 'free_points': int((red > 0.95).sum()),
            'sleeve_on_body_points': int(fused.sum()), 'close_on_body_points': int(close.sum()), 'close_on_a_limb_points': int(tight.sum()),
            'off_garment_m': {'median': round(float(np.median(off)), 4), 'max': round(float(off.max()), 4)},
            'points_pushed_out_of_body': pushed, 'places_in_a_crease': in_crease, 'points_by_a_crease': int(near_crease.sum()), 'probes_inside_body': inside_body,
            'underside_triangles_opened': opened, 'bits_dropped_m2': round(dropped, 4), 'holes_filled': int(filled),
            'texture': {'size': size, 'charts': nch, 'mm_a_pixel': mm}, 'garment_triangles': int(len(tris)), 'garment_area_m2': round(A, 3)}
    if inside_body:
        raise Refuse(f'{inside_body} places of its sheet would stay inside the body')
    return {'P': P.astype(np.float32), 't': t, 'red': red.astype(np.float32), 'J': sj, 'W': sw, 'uv': uv, 'cv': cv,
            'vert_of': vert_of, 'png': png, 'info': info}


# ---------------------------------------------------------------------------------------------- the file

def add_sheet(doc, binc, gi, name, s):
    n_pts = len(s['vert_of'])
    v = s['vert_of']
    P = s['P']
    nrm = vertex_normals(P.astype(np.float64), s['t']).astype(np.float32)
    uv = np.zeros((n_pts, 2), np.float32)
    uv[s['cv'].ravel()] = s['uv'].reshape(-1, 2)
    col = np.zeros((n_pts, 4), np.float32); col[:, 0] = s['red'][v]; col[:, 3] = 1
    W = s['W'][v].astype(np.float32)
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    J = s['J'][v]
    attrs = {'POSITION': acc_add(doc, binc, P[v], 'VEC3', target=34962),
             'NORMAL': acc_add(doc, binc, nrm[v], 'VEC3', target=34962),
             'TEXCOORD_0': acc_add(doc, binc, uv, 'VEC2', target=34962),
             'COLOR_0': acc_add(doc, binc, col, 'VEC4', target=34962),
             'JOINTS_0': acc_add(doc, binc, J, 'VEC4', 5123 if J.max() > 255 else 5121, target=34962),
             'WEIGHTS_0': acc_add(doc, binc, W, 'VEC4', target=34962)}
    idx = acc_add(doc, binc, s['cv'].reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125, target=34963)
    while len(binc) % 4:
        binc.append(0)
    doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(binc), 'byteLength': len(s['png'])})
    binc.extend(s['png'])
    doc.setdefault('images', []).append({'name': name, 'bufferView': len(doc['bufferViews']) - 1, 'mimeType': 'image/png'})
    doc.setdefault('samplers', []).append({'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071})
    doc.setdefault('textures', []).append({'sampler': len(doc['samplers']) - 1, 'source': len(doc['images']) - 1})
    doc.setdefault('materials', []).append({'name': name, 'doubleSided': True, 'pbrMetallicRoughness': {
        'baseColorTexture': {'index': len(doc['textures']) - 1}, 'metallicFactor': 0.0, 'roughnessFactor': 0.9}})
    doc['meshes'].append({'name': name, 'primitives': [{'attributes': attrs, 'indices': idx, 'material': len(doc['materials']) - 1}]})
    doc['nodes'].append({'name': name, 'mesh': len(doc['meshes']) - 1, 'skin': doc['nodes'][gi]['skin']})
    doc['scenes'][doc.get('scene', 0)]['nodes'].append(len(doc['nodes']) - 1)


def run(src, out, edge=None, report=None):
    """the sheets of every garment in src, written to out; returns the report. Raises Refuse (nothing written)."""
    doc, binc = read_glb(src)
    nodes = doc.get('nodes', [])
    lay = (doc.get('extras') or {}).get('layers') or {}
    if any(n.get('name', '').startswith('sheet_') for n in nodes):
        raise Refuse('it already has sheets; give it the layered GLB without them')
    gs = garment_nodes(doc)
    if not gs:
        raise Refuse('it has no garment: no node named "clothes" or "clothes_NAME" (studio/LAYERS.md)')
    if any('skin' not in nodes[i] for i, _ in gs):
        raise Refuse('its garment has no skeleton')
    if edge is not None and not 0.02 <= edge <= 0.04:
        raise Refuse(f'an edge of {edge} m is outside 0.02 to 0.04 m')
    skin = doc['skins'][nodes[gs[0][0]]['skin']]
    joints_of = [nodes[j].get('name', f'j{j}') for j in skin['joints']]
    bi = next((i for i, n in enumerate(nodes) if n.get('name') == 'body' and 'mesh' in n), None)
    body = None
    if bi is not None:
        bp, _, _, _, bt = read_piece(doc, binc, bi)
        first, bt = weld(bp, bt)
        bp = bp[first]
        body = Surface(bp, bt)
    mode = lay.get('mode') or ('base' if body is not None else 'none')
    from layers import joint_points
    jp = joint_points(doc, binc)
    hy = [p[1] for k, p in jp.items() if HIPS.match(k)]
    hips_y = float(hy[0]) if hy else float(min(p[1] for k, p in jp.items() if TRUNK.search(k))) if any(TRUNK.search(k) for k in jp) else 1e9
    # every joint's bone: from it to each of its children (a joint with none is a point)
    wpos = {j: jp.get(nodes[j].get('name', f'j{j}')) for j in skin['joints']}
    jidx = {j: k for k, j in enumerate(skin['joints'])}
    bones = {}
    for j in skin['joints']:
        kids = [c for c in nodes[j].get('children', []) if c in jidx]
        a = np.asarray(wpos[j], float)
        bones[jidx[j]] = [(a, np.asarray(wpos[c], float)) for c in kids] or [(a, a)]
    rep = {'model': Path(src).name, 'mode': mode, 'sheets': []}
    made, solid = [], []
    for gi, gname in gs:
        try:
            s = make_sheet(doc, binc, gi, body, joints_of, hips_y, mode, edge, bones)
        except Closed as e:
            if len(gs) == 1:
                raise Refuse(f'{gname}: {e}')
            solid.append(gi)
            continue
        except Refuse as e:
            raise Refuse(f'{gname}: {e}')
        made.append((gi, sheet_name(gname), s))
    if not made:
        raise Refuse('all its garments are closed: there is no cloth in it')
    for gi in solid:                              # a belt holds the cloth that it lies on
        from scipy.spatial import cKDTree
        tree = cKDTree(read_piece(doc, binc, gi)[0])
        for _, _, s in made:
            s['red'] = np.minimum(s['red'], np.clip((tree.query(s['P'])[0] - 0.015) / 0.06, 0, 1)).astype(np.float32)
            s['info']['held_points'], s['info']['free_points'] = int((s['red'] < 0.05).sum()), int((s['red'] > 0.95).sum())
    rep['solid'] = [nodes[gi]['name'] for gi in solid]
    for gi, name, s in made:
        add_sheet(doc, binc, gi, name, s)
        entry = {'name': name, 'from': nodes[gi]['name'], 'points': s['info']['points'],
                 'median_edge_m': s['info']['median_edge_m'], 'longest_edge_m': s['info']['longest_edge_m'],
                 'hold_bones': s['info']['hold_bones']}
        doc.setdefault('extras', {}).setdefault('sheets', []).append(entry)
        rep['sheets'].append({**entry, **s['info']})
    if mode not in ('base', 'separate'):
        rep['note'] = ('no body of its own under the clothes (split by colour parts): points are held at the top openings, where a '
                       'sleeve is one piece with the body and where cloth wraps an arm or a leg closely, but not where it lies close on the trunk')
    write_glb(out, doc, binc)
    if report:
        Path(report).write_text(json.dumps(rep, indent=1) + '\n', encoding='utf-8')
    return rep


# ---------------------------------------------------------------------------------------------- pictures to look at

def _raster(img, zb, P2, z, tris, cols, flat):
    """draw triangles (screen x, y in pixels, depth z: nearer is larger) with a colour per triangle, z-buffered"""
    h, w = zb.shape
    for f in np.argsort(-z[tris].mean(1), kind='stable'):
        a, b, c = P2[tris[f]]
        x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w - 1), min(y1, h - 1)
        if x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9:
            continue
        l1 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / den
        l2 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / den
        l3 = 1 - l1 - l2
        ins = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        zz = l1 * z[tris[f, 0]] + l2 * z[tris[f, 1]] + l3 * z[tris[f, 2]]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        win = ins & (zz > sub)
        sub[win] = zz[win]
        img[y0:y1 + 1, x0:x1 + 1][win] = cols[f] * flat[f]


def views(path, out, size=420):
    """front, left side and back of a GLB with sheets: the painted garments on the body (top), each sheet in its texture with
    its edges (middle), and each sheet coloured by how free its points are, blue held to red free (bottom)"""
    from PIL import Image, ImageDraw
    doc, binc = read_glb(path)
    nodes = doc['nodes']
    def piece(i):
        P, C, _, _, T = read_piece(doc, binc, i)
        return P, C, T
    meshes = [i for i, n in enumerate(nodes) if 'mesh' in n and 'skin' in n]
    garments = [i for i in meshes if re.fullmatch(r'clothes(_.+)?', nodes[i].get('name', ''))]
    sheets = [i for i in meshes if nodes[i].get('name', '').startswith('sheet_')]
    others = [i for i in meshes if i not in garments and i not in sheets]          # the body, drawn hands, hair
    parts = {i: piece(i) for i in others + garments}
    allp = np.vstack([parts[i][0] for i in others + garments])
    lo, hi = allp.min(0), allp.max(0)
    span = float(max(hi[1] - lo[1], hi[0] - lo[0], hi[2] - lo[2])) * 1.08
    mid = (lo + hi) / 2
    cams = [('front', np.array([1.0, 0, 0])), ('left side', np.array([0, 0, 1.0])), ('back', np.array([-1.0, 0, 0]))]
    light = np.array([0.5, 0.6, 0.62]); light /= np.linalg.norm(light)
    rows = []
    for row in ('garments', 'sheets', 'free'):
        tiles = []
        for title, d in cams:
            right = np.cross(np.array([0, 1.0, 0]), d)
            img = np.full((size, size, 3), 0.97); zb = np.full((size, size), -np.inf)
            def draw(P, T, cols, lift=0.0):
                fn, _ = face_normals(P, T)
                flat = (0.35 + 0.65 * np.abs(fn @ light))[:, None]
                Q = P + lift * d
                P2 = np.stack([(Q - mid) @ right / span * size + size / 2, size / 2 - ((Q - mid)[:, 1]) / span * size], 1)
                _raster(img, zb, P2, Q @ d, T, cols, flat)
                return P2
            for i in others:
                P, C, T = parts[i]
                draw(P, T, np.full((len(T), 3), 0.78) if row != 'garments' else np.clip(C[T, :3].mean(1), 0, 1) ** (1 / 2.2))
            if row == 'garments':
                for g in garments:
                    P, C, T = parts[g]
                    draw(P, T, np.clip(C[T, :3].mean(1), 0, 1) ** (1 / 2.2))
            else:
                for i in sheets:
                    pr = doc['meshes'][nodes[i]['mesh']]['primitives'][0]
                    P = acc_read(doc, binc, pr['attributes']['POSITION']).astype(np.float64)
                    T = acc_read(doc, binc, pr['indices'], as_float=False).reshape(-1, 3).astype(int)
                    if row == 'sheets':
                        from PIL import Image as I2
                        mat = doc['materials'][pr['material']]
                        im = doc['images'][doc['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
                        bv = doc['bufferViews'][im['bufferView']]
                        tex = np.asarray(I2.open(io.BytesIO(bytes(binc[bv['byteOffset']:bv['byteOffset'] + bv['byteLength']]))).convert('RGB')) / 255.0
                        uv = acc_read(doc, binc, pr['attributes']['TEXCOORD_0'])[T].mean(1)
                        cols = tex[np.clip((uv[:, 1] * tex.shape[0]).astype(int), 0, tex.shape[0] - 1),
                                   np.clip((uv[:, 0] * tex.shape[1]).astype(int), 0, tex.shape[1] - 1)]
                    else:
                        r = acc_read(doc, binc, pr['attributes']['COLOR_0'])[T, 0].mean(1)[:, None]
                        cols = (1 - r) * np.array([0.15, 0.35, 0.95]) + r * np.array([0.95, 0.2, 0.15])
                    P2 = draw(P, T, cols, lift=0.002)
                    # the edges that face the camera
                    fn, _ = face_normals(P, T)
                    seen = (fn @ d) > 0
                    u, _ = edges_of(T[seen])
                    pic = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
                    dr = ImageDraw.Draw(pic)
                    zc = (P @ d)
                    for a, b in u.tolist():
                        ya, xa = int(P2[a, 1]), int(P2[a, 0])
                        if 0 <= xa < size and 0 <= ya < size and zc[a] + 0.004 >= zb[ya, xa]:
                            dr.line([tuple(P2[a]), tuple(P2[b])], fill=(30, 30, 30), width=1)
                    img = np.asarray(pic) / 255.0
            pic = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
            ImageDraw.Draw(pic).text((6, 4), f'{row}: {title}', fill=(0, 0, 0))
            tiles.append(pic)
        rows.append(tiles)
    sheet = Image.new('RGB', (size * 3, size * 3), 'white')
    for r, tiles in enumerate(rows):
        for c, t in enumerate(tiles):
            sheet.paste(t, (c * size, r * size))
    sheet.save(out)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('glb'); ap.add_argument('--out', required=True)
    ap.add_argument('--edge', type=float, help='edge length in metres, 0.02 to 0.04 (default: what gives 1,000 to 5,000 points)')
    ap.add_argument('--report')
    ap.add_argument('--views', help='also save pictures of the result here (PNG): front, side, back')
    a = ap.parse_args(argv)
    if not Path(a.glb).is_file():
        print(f'SHEET: there is no file {a.glb}')
        return 2
    try:
        rep = run(a.glb, a.out, a.edge, a.report)
    except Refuse as e:
        print(f'SHEET: no sheet made, because {Path(a.glb).name} {e}.' if ':' not in str(e)
              else f'SHEET: no sheet made for {str(e).split(":", 1)[0]} in {Path(a.glb).name}:{str(e).split(":", 1)[1]}.')
        return 2
    for s in rep['sheets']:
        print(f'SHEET {s["name"]}: {s["points"]} points, {s["triangles"]} triangles, edges {s["median_edge_m"] * 100:.1f} cm '
              f'(longest {s["longest_edge_m"] * 100:.1f}), {s["off_garment_m"]["max"] * 1000:.1f} mm off the garment at most, '
              f'held by {", ".join(s["hold_bones"]) or "nothing"}')
    if rep['solid']:
        print(f'SOLID {", ".join(rep["solid"])}: closed, so no cloth; stays as it is and holds what it lies on')
    if rep.get('note'):
        print(f'NOTE {rep["note"]}')
    if a.views:
        print(f'VIEWS {views(a.out, a.views)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
