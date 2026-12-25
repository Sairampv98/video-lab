"""How far a skeleton and its skin weights are from the hand-made ones of the free people our pictures were filmed from.

    python rig_distance.py TAG [walker,doctor,mannequin,police,woman] [--json OUT.json] [--nearest] [--axes]

TAG is a folder ab2.py wrote (ab/TAG/WHO/model.glb), or any rigged copy of those builds in the same place. Two measures, in millimetres:
  joints   distance of each joint from the true one
  bends    the true skin is bent by the true rig and by ours (elbow 90, shoulder 60 up, hip 60, knee 90 degrees): how far apart the
           two results are, half / 90% of the points that move; and the same with our joint put in the true place: what the weights add
--axes says which way the left joints are off (ours minus true). --nearest finds each joint by its place and not by its name, for skeletons of other programs.
The originals are the CC0 people of Mesh2Motion; see true_distance.py.
"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent))
from true_distance import KIND, REPO, SRC, WHO, WIDE, load, read_glb, sample

TRUE = {"pelvis": "spine_1", "neck_01": "neck", "head": "head"}
for s in "lr":
    TRUE.update({f"upperarm_{s}": f"arm_1_{s}", f"lowerarm_{s}": f"arm_2_{s}", f"hand_{s}": f"hand_{s}", f"thigh_{s}": f"leg_1_{s}", f"calf_{s}": f"leg_2_{s}", f"foot_{s}": f"leg_3_{s}"})
    TRUE.update({f"{f}_0{k}_{s}": f"{f}_{k}_{s}" for f in ("index", "middle", "ring", "pinky", "thumb") for k in (1, 2, 3)})
FINGERS = ("index", "middle", "ring", "pinky", "thumb")
# joint, axis and angle: the model faces +X and its left is -Z, so a turn about Z swings a limb forward or back
BENDS = {"elbow": ("lowerarm", (0, 0, 1), 90), "shoulder": ("upperarm", (1, 0, 0), 60), "hip": ("thigh", (0, 0, 1), 60), "knee": ("calf", (0, 0, 1), -90)}


def rig(path, drop=0.0):
    """points, their weights on the joints (dense), joint places, names and parents, posed as true_distance.load poses it"""
    d, b = read_glb(str(path)); nodes = d["nodes"]; up = {c: i for i, n in enumerate(nodes) for c in n.get("children", ())}

    def acc(i):
        a = d["accessors"][i]; v = d["bufferViews"][a["bufferView"]]; t = np.dtype(KIND[a["componentType"]]); w = WIDE[a["type"]]
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0); s = v.get("byteStride") or t.itemsize * w
        x = np.lib.stride_tricks.as_strided(np.frombuffer(b, np.uint8, offset=o)[: s * (a["count"] - 1) + t.itemsize * w], (a["count"], t.itemsize * w), (s, 1))
        x = np.frombuffer(x.tobytes(), t).reshape(a["count"], w); return x / np.iinfo(t).max if a.get("normalized") else x

    def local(n):
        if "matrix" in n: return np.array(n["matrix"], float).reshape(4, 4).T
        x, y, z, w = n.get("rotation", (0, 0, 0, 1)); m = np.eye(4)
        m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get("scale", (1, 1, 1)))
        m[:3, 3] = n.get("translation", (0, 0, 0)); return m
    world = {}

    def walk(i, m):
        m = m @ local(nodes[i]); name = nodes[i].get("name", "").lower()
        if drop and name in ("upperarm_l", "upperarm_r"):
            a = np.radians(-drop if name[-1] == "l" else drop); r = np.eye(3); r[:2, :2] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]; m[:3, :3] = r @ m[:3, :3]
        world[i] = m
        for c in nodes[i].get("children", ()): walk(c, m)
    for i in d["scenes"][d.get("scene", 0)]["nodes"]: walk(i, np.eye(4))
    js = sorted({j for s in d["skins"] for j in s["joints"]}); slot = {j: k for k, j in enumerate(js)}; P, W = [], []
    for i, n in enumerate(nodes):
        if "mesh" not in n or "skin" not in n or i not in world: continue
        s = d["skins"][n["skin"]]; inv = acc(s["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1); M = np.array([world[j] @ inv[k] for k, j in enumerate(s["joints"])])
        for pr in d["meshes"][n["mesh"]]["primitives"]:
            p = acc(pr["attributes"]["POSITION"]).astype(float); J, w = acc(pr["attributes"]["JOINTS_0"]).astype(int), acc(pr["attributes"]["WEIGHTS_0"]).astype(float); w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
            P.append(np.einsum("nk,nkij,nj->ni", w, M[J], np.c_[p, np.ones(len(p))])[:, :3]); D = np.zeros((len(p), len(js)), np.float32)
            np.add.at(D, (np.arange(len(p))[:, None], np.array([slot[j] for j in s["joints"]])[J]), w); W.append(D)

    def parent(j):
        j = up.get(j)
        while j is not None and j not in slot: j = up.get(j)
        return -1 if j is None else slot[j]
    return np.concatenate(P), np.concatenate(W), np.array([world[j][:3, 3] for j in js]), [nodes[j].get("name", "") for j in js], [parent(j) for j in js]


def bent(p, w, at, ups, j, axis, deg):
    """the points when joint j and all below it turn"""
    below = [k for k in range(len(ups)) if k == j or any(a == j for a in chain(ups, k))]; a = np.array(axis, float); t = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); R = np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
    return p + w[:, below].sum(1)[:, None] * ((p - at[j]) @ R.T + at[j] - p)


def chain(ups, k):
    while ups[k] >= 0: k = ups[k]; yield k


def one(job):
    tag, c, nearest = job; name, H = WHO[c]
    p, w, at, names, ups = rig(SRC / f"{name}.glb", 50); f = lambda x: np.c_[x[:, 2], x[:, 1], -x[:, 0]]; k = H / np.ptp(p[:, 1]); p, at = f(p) * k, f(at) * k
    path = REPO / f"dl/sheet3d_tests/tools/ab/{tag}/{c}/model.glb"; q, v, bt, nb, ub = rig(path); m, g, _ = load(path)
    move = (m.max(0) + m.min(0)) / 2 - (p.max(0) + p.min(0)) / 2; tree = cKDTree(sample(m, g, 80000)[0]); s = p[np.random.default_rng(3).choice(len(p), min(len(p), 6000), False)]
    pts = tree.data
    for _ in range(12):
        d, i = tree.query(s + move); o = d < np.quantile(d, .8); move = move + np.median(pts[i[o]] - s[o] - move, axis=0)
    p, at = p + move, at + move; near = cKDTree(bt); out, pair, off = {}, {}, {}
    for t, o in TRUE.items():
        if t not in names: continue
        j = names.index(t); i = int(near.query(at[j])[1]) if nearest else nb.index(o) if o in nb else None
        if i is not None: pair[t] = (j, i); out[t] = round(1000 * float(np.linalg.norm(at[j] - bt[i])), 1); off[t] = [round(1000 * float(x)) for x in (bt[i] - at[j]) * (1, 1, -1 if t.endswith("_l") else 1)]
    dist, idx = cKDTree(q).query(p, k=4); a = 1 / np.maximum(dist, 1e-5); a /= a.sum(1, keepdims=True); mine = np.einsum("nk,nkj->nj", a, v[idx]); bends = {}
    for b, (t, axis, deg) in BENDS.items():
        z, zw = [], []
        for side in "lr":
            if f"{t}_{side}" not in pair: continue
            j, i = pair[f"{t}_{side}"]; turn = deg * (1 if b != "shoulder" or side == "r" else -1) * (-1 if b == "shoulder" else 1)
            x, y = bent(p, w, at, ups, j, axis, turn), bent(p, mine, bt, ub, i, axis, turn); on = (np.linalg.norm(x - p, axis=1) > .01) | (np.linalg.norm(y - p, axis=1) > .01); z.append(np.linalg.norm(x - y, axis=1)[on])
            moved = bt.copy(); moved[i] = at[j]; y = bent(p, mine, moved, ub, i, axis, turn); zw.append(np.linalg.norm(x - y, axis=1)[on])       # our weights round the true joint
        z = np.concatenate(z) if z else np.array([np.nan]); zw = np.concatenate(zw) if zw else z; bends[b] = [round(1000 * float(np.quantile(y, e)), 1) for y in (z, zw) for e in (.5, .9)]
    return c, {"joints": out, "off": off, "bends": bends, "count": len(nb)}


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; js = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None; a = [x for x in a if x != js]
    if not a: sys.exit(__doc__)
    who = a[1].split(",") if len(a) > 1 else [c for c in WHO if (REPO / f"dl/sheet3d_tests/tools/ab/{a[0]}/{c}/model.glb").exists()]; res = {}
    with ProcessPoolExecutor(min(3, len(who))) as ex:
        for c, o in ex.map(one, [(a[0], c, "--nearest" in sys.argv) for c in who]):
            res[c] = o; J = o["joints"]; big = {k: [x for t, x in J.items() if t.startswith(k)] for k in ("pelvis", "neck", "head", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot")}; fin = [x for t, x in J.items() if t.startswith(FINGERS)]
            print(f"{c:10} {o['count']} bones; joints off by mm: " + ", ".join(f"{k} {np.mean(v):.0f}" for k, v in big.items() if v) + (f", fingers {np.mean(fin):.0f}" if fin else ""))
            print("           bends, half / 90% mm (in brackets: with the joint in the true place, so the weights alone): " + ", ".join(f"{b} {x[0]:.0f}/{x[1]:.0f} ({x[2]:.0f}/{x[3]:.0f})" for b, x in o["bends"].items()))
            if "--axes" in sys.argv: print("           forward, up, outward: " + ", ".join(f"{t[:-2]} {o['off'][t]}" for t in o["off"] if t.endswith("_l") and not t.startswith(FINGERS)))
    if js: Path(js).write_text(json.dumps(res, indent=1), encoding="utf-8")
