"""rough.py DIR.. : sharp edges (the two faces turn by more than 50 degrees) on the forearms of ab/DIR/CHAR, per 1000 edges, elbow to wrist.
rough.py --try TAG CHAR VARIANT.. : ab/TAG/CHAR built again with one ingredient taken out -> ab/r_VARIANT/CHAR"""
import json, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from dev_paths import EXE, WORK as S; NAMES = "walker doctor mannequin police woman sample person bhasuraka shashaka".split()
def mesh(p):
    """the body's vertices, joined where they lie in the same place, and its triangles"""
    b = p.read_bytes(); n = int.from_bytes(b[12:16], "little"); d = json.loads(b[20:20 + n]); bi = b[28 + n:]
    q = max((q for m in d["meshes"] for q in m["primitives"]), key=lambda q: d["accessors"][q["attributes"]["POSITION"]]["count"])
    def acc(k):
        a = d["accessors"][k]; v = d["bufferViews"][a["bufferView"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        w, ty = {"VEC3": 3, "SCALAR": 1}[a["type"]], {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]; sz = int(ty[2])
        return np.ndarray((a["count"], w), ty, bi, o, (v.get("byteStride") or w * sz, sz))
    v = acc(q["attributes"]["POSITION"]).astype(float); f = acc(q["indices"]).reshape(-1, 3).astype(int)
    _, i, j = np.unique((v / 1e-5).round().astype(np.int64), axis=0, return_index=True, return_inverse=True); f = j.ravel()[f]; v = v[i]
    return v, f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
def rough(d):
    t = (d / "model.sculpta").read_text(encoding="utf-8"); v, f = mesh(d / "model.glb"); H = float(re.search(r"^H = ([\d.]+)", t, re.M)[1]); s = np.ptp(v[:, 1]) / H if "hand_l" not in t else 1.0
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); k = np.tile(np.arange(len(f)), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, k = e[o], k[o]
    m = np.flatnonzero((e[1:] == e[:-1]).all(1)); turn = (n[k[m]] * n[k[m + 1]]).sum(1) < np.cos(np.radians(50)); p = v[e[m]].mean(1); out = []
    for side in "lr":
        j = np.array([[float(x) for x in q] for q in re.findall(r"\((-?[\d.]+), (-?[\d.]+), (-?[\d.]+), -?[\d.]+\)", next(l for l in t.splitlines() if f'name="arm_{side}"' in l))])
        a, b = j[-2], j[-1]; c = re.findall(r"carve\(loft\(\[\((-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\)", t); w = np.array([float(x) for x in c["lr".index(side)]]) if c else b
        q = np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1); q[:, 2] += 0 if s == 1.0 else 0; u = (w - a) / np.linalg.norm(w - a); g = (q - a) @ u / np.linalg.norm(w - a); r = np.linalg.norm(q - a - ((q - a) @ u)[:, None] * u, axis=1)
        on = (g > 0) & (g < 1) & (r < 0.045 * H); h = np.histogram(g[on & turn], bins=5, range=(0, 1))[0]; out.append(f"{1000 * (on & turn).sum() / max(on.sum(), 1):5.1f} {h.tolist()}")
    return out
V = {"base": lambda t: t, "noangled": lambda t: re.sub(r', angled=\[\("angle[^\]]*?\)\](?=, round)', "", t), "nolimbs": lambda t: re.sub(r", limbs=\[\[.*?\]\]", "", t),
     "nocapsule": lambda t: re.sub(r"\n  \| add\(capsule\(.*", "", t), "nocarve": lambda t: re.sub(r"\n  \| carve\(loft.*", "", t), "nosoft": lambda t: re.sub(r"soften=[\d.]+", "soften=0", t),
     "soft3": lambda t: re.sub(r"soften=[\d.]+", "soften=3", t), "noarm": lambda t: re.sub(r"\n    chain\(.*name=\"arm_.\".*", "", t), "round0": lambda t: re.sub(r"round=[\d.]+", "round=0", t), "section0": lambda t: re.sub(r", section=[\d.]+", "", t)}
def cap(r, k):
    """the wrist capsules made slimmer (r) and joined over a shorter way (k)"""
    def f(t):
        def one(m): return f"{m[1]}{float(m[2]) * r:.4f}, {float(m[3]) * r:.4f}), k={float(m[4]) * k:.4f})"
        return re.sub(r"(\| add\(capsule\(\([^)]*\), \([^)]*\), )([\d.]+), ([\d.]+)\), k=([\d.]+)\)", one, t)
    return f
V.update(k3=cap(1, 0.33), slim=cap(0.9, 1), slimk3=cap(0.9, 0.33), slim8k3=cap(0.8, 0.33))
def one(tag, c, n):
    o = S / "ab" / f"r_{n}" / c; shutil.rmtree(o, ignore_errors=True); o.mkdir(parents=True)
    for f in (S / "ab" / tag / c).glob("*_mask.png"): shutil.copy(f, o)
    t = (S / "ab" / tag / c / "model.sculpta").read_text(encoding="utf-8"); u = V[n](t); assert n == "base" or u != t, n
    (o / "model.sculpta").write_text("\n".join(l for l in u.split("\n") if not l.startswith("  | paint_views(")), encoding="utf-8")
    r = subprocess.run([str(S / f"newbin/sculpta{EXE}"), "eval", "--no-strict", "--out", "model.glb", "model.sculpta"], cwd=o, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=200)
    if r.returncode: return n, (r.stderr or r.stdout)[-300:]
    if "arm_l" not in u: (o / "model.sculpta").write_text(t, encoding="utf-8")
    return n, *rough(o)
if __name__ == "__main__":
    if sys.argv[1] == "--try":
        with ThreadPoolExecutor(3) as ex:
            for r in ex.map(lambda n: one(sys.argv[2], sys.argv[3], n), sys.argv[4:]): print(f"{sys.argv[3]:10} {r[0]:10}", *r[1:], flush=True)
    else:
        for c in NAMES:
            for t in sys.argv[1:]:
                if (S / "ab" / t / c / "model.glb").exists(): print(f"{c:10} {t:6}", *rough(S / "ab" / t / c), flush=True)
