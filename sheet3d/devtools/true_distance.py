"""How far a build is from the model its pictures were filmed from, in millimetres, for each part of the body.

    python true_distance.py TAG [walker,doctor,mannequin,police,woman] [--json OUT.json]

TAG is a folder ab2.py wrote. The originals are the CC0 people of Mesh2Motion in dl/sheet3d_tests/m2m (see
studio/projects/cc0_zoo/README.md). The original is posed as sheet_views.mjs films it (arms 50 degrees down), brought to
the build's height and moved, not turned or stretched, to where it fits best. Only surface that can be seen from outside counts.
Two directions: "built" asks how far each built point is from the true surface (things that should not be there), "true"
how far each true point is from the build (things that are missing or filled in). Half / 90% of the surface lie within the two figures.
"""
import json, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from scipy.ndimage import maximum_filter
from scipy.spatial import cKDTree

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "studio/tools"))
from rig_clips import read_glb

SRC = REPO / "dl/sheet3d_tests/m2m/static/assets/human/variations"
WHO = {"walker": ("psx-10", 1.78), "doctor": ("psx-26-doctor", 1.8), "mannequin": ("mannequin-female", 1.75), "police": ("psx-17-female-police", 1.75), "woman": ("psx-female-08", 1.7)}
PARTS = ("head", "hands", "arms", "trunk", "legs", "feet")
KIND = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def part(name):
    n = name.lower()
    if re.search(r"thumb|index|middle|ring|pinky|hand|grip", n): return 1
    if re.search(r"foot|toe|ball|leg_3", n): return 5
    if re.search(r"head|neck|hair|eye|jaw", n): return 0
    if re.search(r"upperarm|lowerarm|forearm|arm_|elbow", n): return 2
    if re.search(r"thigh|calf|shin|leg|knee", n): return 4
    return 3


def load(path, drop=0.0):
    """Points, triangles and each point's part, skinned in the pose the pictures show."""
    d, b = read_glb(str(path)); nodes = d["nodes"]

    def acc(i):
        a = d["accessors"][i]; v = d["bufferViews"][a["bufferView"]]; t = np.dtype(KIND[a["componentType"]]); w = WIDE[a["type"]]
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0); s = v.get("byteStride") or t.itemsize * w
        r = np.lib.stride_tricks.as_strided(np.frombuffer(b, np.uint8, offset=o)[: s * (a["count"] - 1) + t.itemsize * w], (a["count"], t.itemsize * w), (s, 1))
        x = np.frombuffer(r.tobytes(), t).reshape(a["count"], w)
        return x / np.iinfo(t).max if a.get("normalized") else x

    def local(n):
        if "matrix" in n: return np.array(n["matrix"], float).reshape(4, 4).T
        x, y, z, w = n.get("rotation", (0, 0, 0, 1)); m = np.eye(4)
        m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get("scale", (1, 1, 1)))
        m[:3, 3] = n.get("translation", (0, 0, 0)); return m

    world = {}

    def walk(i, up):
        m = up @ local(nodes[i]); s = re.fullmatch(r"(?:upper_?arm[_.]?|arm_1_)([lr])", nodes[i].get("name", "").lower())
        if drop and s:
            a = np.radians(-drop if s[1] == "l" else drop); r = np.eye(3); r[:2, :2] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]; m[:3, :3] = r @ m[:3, :3]; turned.append(nodes[i]["name"])
        world[i] = m
        for c in nodes[i].get("children", ()): walk(c, m)

    turned = []
    for i in d["scenes"][d.get("scene", 0)]["nodes"]: walk(i, np.eye(4))
    if drop: assert len(turned) == 2, (path, turned)
    P, F, K, at = [], [], [], 0
    for i, n in enumerate(nodes):
        if "mesh" not in n or i not in world: continue
        for pr in d["meshes"][n["mesh"]]["primitives"]:
            p = np.c_[acc(pr["attributes"]["POSITION"]), np.ones(d["accessors"][pr["attributes"]["POSITION"]]["count"])].astype(float)
            f = acc(pr["indices"]).reshape(-1, 3).astype(int) if "indices" in pr else np.arange(len(p)).reshape(-1, 3)
            if "skin" in n and "JOINTS_0" in pr["attributes"]:
                s = d["skins"][n["skin"]]; J, W = acc(pr["attributes"]["JOINTS_0"]).astype(int), acc(pr["attributes"]["WEIGHTS_0"]).astype(float); W /= W.sum(1, keepdims=True)
                inv = acc(s["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1); M = np.array([world[j] @ inv[k] for k, j in enumerate(s["joints"])])
                q = np.einsum("nk,nkij,nj->ni", W, M[J], p)[:, :3]; k = np.array([part(nodes[j].get("name", "")) for j in s["joints"]])[J[np.arange(len(J)), W.argmax(1)]]
            else: q, k = (p @ world[i].T)[:, :3], np.full(len(p), part(n.get("name", "")))
            P.append(q); F.append(f + at); K.append(k); at += len(p)
    return np.concatenate(P), np.concatenate(F), np.concatenate(K)


def sample(p, f, n, seed=1):
    r = np.random.default_rng(seed); a, b, c = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]; ar = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    t = r.choice(len(f), n, p=ar / ar.sum()); u, v = r.random(n), r.random(n); o = u + v > 1; u[o], v[o] = 1 - u[o], 1 - v[o]
    return a[t] + u[:, None] * (b - a)[t] + v[:, None] * (c - a)[t], t


def outside(q, cell=0.004, ways=90):
    """Which points can be seen from outside, looking from many directions."""
    seen = np.zeros(len(q), bool); k = np.arange(ways) + 0.5; z = 1 - 2 * k / ways; az = np.pi * (1 + 5 ** 0.5) * k
    for w in np.c_[np.sqrt(1 - z * z) * np.cos(az), z, np.sqrt(1 - z * z) * np.sin(az)]:
        e = np.cross(w, (0, 1, 0) if abs(w[1]) < 0.9 else (1, 0, 0)); e /= np.linalg.norm(e); g = np.cross(w, e)
        i, j = ((q @ v / cell).astype(int) for v in (e, g)); i -= i.min(); j -= j.min(); far = q @ w
        top = np.full((i.max() + 3, j.max() + 3), -np.inf); np.maximum.at(top, (i + 1, j + 1), far)
        # the cells round it hide a point too: a cell holds about two samples, so one in eight is empty, and through those
        # gaps the skull under the hair counted as surface
        seen |= far > maximum_filter(top, 3)[i + 1, j + 1] - 0.006
    return seen


def near(q, p, f, s, st, tree):
    """Distance of the points q to the triangles behind their nearest samples."""
    best = np.full(len(q), np.inf); _, ids = tree.query(q, k=6)
    for i in ids.T:
        a, b, c = (p[f[st[i], k]] for k in range(3)); ab, ac = b - a, c - a; n = np.cross(ab, ac); nn = np.maximum((n * n).sum(1), 1e-18); w = q - a
        g = (np.cross(ab, w) * n).sum(1) / nn; be = (np.cross(w, ac) * n).sum(1) / nn; d = np.where((g >= 0) & (be >= 0) & (g + be <= 1), abs((w * n).sum(1)) / np.sqrt(nn), np.inf)
        for u, v in ((a, b), (b, c), (c, a)):
            e = v - u; t = np.clip(((q - u) * e).sum(1) / np.maximum((e * e).sum(1), 1e-18), 0, 1); d = np.minimum(d, np.linalg.norm(q - u - t[:, None] * e, axis=1))
        best = np.minimum(best, d)
    return best


def one(job):
    tag, c = job; name, H = WHO[c]
    return c, measure(SRC / f"{name}.glb", H, REPO / f"dl/sheet3d_tests/tools/ab/{tag}/{c}/model.glb", 50)


def measure(true_glb, H, built_glb, drop=0.0):
    """The figures for one build against its true model: the model is brought to height H (cloud batch 40: any posed model,
    pose_person.py's included, with drop 0)."""
    p, f, k = load(true_glb, drop); p = np.c_[p[:, 2], p[:, 1], -p[:, 0]]; p *= H / np.ptp(p[:, 1])
    m, g, _ = load(built_glb)
    p += (m.max(0) + m.min(0)) / 2 - (p.max(0) + p.min(0)) / 2
    N = 400000; s, st = sample(p, f, N); v = outside(s); s, st = s[v], st[v]; q, qt = sample(m, g, N, 2); w = outside(q); q, qt = q[w], qt[w]; A = cKDTree(q); r = np.random.default_rng(3)
    move = np.zeros(3)
    for _ in range(12):  # moved to the best fit, never turned or stretched
        x = s[r.choice(len(s), 20000)] + move; d, i = A.query(x); o = d < np.quantile(d, 0.8); step = np.median(q[i[o]] - x[o], axis=0); move += step
        if abs(step).max() < 1e-5: break
    p, s = p + move, s + move; T = cKDTree(s); a, b = r.choice(len(s), 60000), r.choice(len(q), 60000)
    true, built = near(s[a], m, g, q, qt, A), near(q[b], p, f, s, st, T)
    kt = k[f[st[a], 0]]; kb = k[f[st[T.query(q[b])[1]], 0]]; out = {"move_mm": [round(1000 * float(x), 1) for x in move], "size_mm": [round(1000 * float(x)) for x in np.ptp(m, axis=0) - np.ptp(p, axis=0)]}
    for n, i in [("all", None)] + [(n, i) for i, n in enumerate(PARTS)]:
        x, y = (built, true) if i is None else (built[kb == i], true[kt == i])
        out[n] = [round(1000 * float(np.quantile(z, e)), 1) for z in (x, y) for e in (0.5, 0.9)] if min(len(x), len(y)) > 50 else None
    # cloud batch 41 asks for the arms and the trunk together: crossed arms lie on the trunk
    x, y = built[(kb == 2) | (kb == 3)], true[(kt == 2) | (kt == 3)]
    out["arms+trunk"] = [round(1000 * float(np.quantile(z, e)), 1) for z in (x, y) for e in (0.5, 0.9)] if min(len(x), len(y)) > 50 else None
    out['far'] = {n: [round(100 * float(((z > 0.01) & (kk == i)).mean()), 1) for z, kk in ((built, kb), (true, kt))] for i, n in enumerate(PARTS)}
    return out


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; js = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None; a = [x for x in a if x != js]
    if not a: sys.exit(__doc__)
    who = a[1].split(",") if len(a) > 1 else list(WHO); res = {}
    print("half / 90% of the surface within ... mm: built to true, true to built")
    with ProcessPoolExecutor(min(3, len(who))) as ex:
        for c, o in ex.map(one, [(a[0], c) for c in who]):
            res[c] = o; print(f"{c:10} moved {o['move_mm']} size {o['size_mm']}"); [print(f"   {n:6} " + ("too little" if o[n] is None else "%5.1f /%5.1f    %5.1f /%5.1f" % tuple(o[n])) + ("" if n == "all" else "    over 10 mm: %4.1f  %4.1f %% of the whole surface" % tuple(o["far"][n]))) for n in ("all",) + PARTS]
    if js: Path(js).write_text(json.dumps(res, indent=1), encoding="utf-8")
