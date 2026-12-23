"""shelves.py TAG.. [--chars a,b] : level steps on the trunk that the side outline does not have. For the front and the back
surface, the depth (x) in 5 mm cells; a step = the depth changes by more than 0.35% of the height within two rows, while the
side outline at that height changes by less than half of it. Prints steps per 1000 cells and the heights with the most."""
import json, sys
from pathlib import Path
import numpy as np
from dev_paths import WORK as S
def verts(p):
    """the body's surface as points: every triangle sampled at 15 places, so no cell is missed"""
    b = p.read_bytes(); n = int.from_bytes(b[12:16], "little"); d = json.loads(b[20:20 + n]); bi = b[28 + n:]; best = None
    for m in d["meshes"]:
        for q in m["primitives"]:
            if best is None or d["accessors"][q["attributes"]["POSITION"]]["count"] > d["accessors"][best["attributes"]["POSITION"]]["count"]: best = q
    def acc(k):
        a = d["accessors"][k]; v = d["bufferViews"][a["bufferView"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        w, ty = {"VEC3": 3, "SCALAR": 1}[a["type"]], {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]; sz = int(ty[2])
        return np.ndarray((a["count"], w), ty, bi, o, (v.get("byteStride") or w * sz, sz))
    v = acc(best["attributes"]["POSITION"]).astype(np.float32); f = v[acc(best["indices"]).reshape(-1, 3).astype(int)]
    k = [(a / 4, e / 4, (4 - a - e) / 4) for a in range(5) for e in range(5 - a)]
    return np.concatenate([f[:, 0] * a + f[:, 1] * e + f[:, 2] * g for a, e, g in k]).astype(float)
def trunk(c):
    """crotch and neck as shares of the height, from the bones (the same for every tag)"""
    import re
    t = (S / "ab/f2a" / c / "model.sculpta").read_text(encoding="utf-8"); lo, hi = map(float, re.search(r"trunk=\(([\d.]+), ([\d.]+)\)", t).groups())
    H = float(re.search(r"^H = ([\d.]+)", t, re.M)[1]); arm = next(l for l in t.splitlines() if 'name="arm_l"' in l)
    return lo, min(hi, float(re.search(r"\(-?[\d.]+, -?[\d.]+, (-?[\d.]+)", arm)[1]) / H)      # the tops of the shoulders slope: not a ledge
def shelves(p, tr=(0.33, 0.80)):
    v = verts(p); H = v[:, 1].max(); c = 0.0028 * H; nz = int(H / c) + 1; ny = 2 * int(0.6 * H / c) + 1
    i = (v[:, 1] / c).astype(int).clip(0, nz - 1); j = (v[:, 2] / c + ny / 2).astype(int).clip(0, ny - 1); tot = bad = 0; rows = np.zeros(nz)
    for sg in (1, -1):
        D = np.full((nz, ny), -np.inf); np.maximum.at(D, (i, j), sg * v[:, 0]); D[~np.isfinite(D)] = np.nan
        z0, z1 = int((tr[0] + 0.02) * nz), int((tr[1] - 0.02) * nz)
        for z in range(z0, z1):
            f = np.isfinite(D[z]); m = ny // 2; a = b = m      # the run that holds the middle = the trunk
            while a > 0 and f[a - 3:a].any(): a -= 1
            while b < ny - 3 and f[b + 1:b + 4].any(): b += 1
            w = min(m - a, b - m); k = slice(m - int(0.8 * w), m + int(0.8 * w) + 1)
            s = np.abs(D[z + 2, k] - D[z, k]); own = abs(np.nanmax(D[z + 2, k]) - np.nanmax(D[z, k])) if np.isfinite(D[z, k]).any() and np.isfinite(D[z + 2, k]).any() else 0
            ok = np.isfinite(s); st = ok & (s > 0.0035 * H) & (own < 0.5 * np.nan_to_num(s)); tot += ok.sum(); bad += st.sum(); rows[z] += st.sum()
    top = np.argsort(-rows)[:40]; hs = []
    for t in top:
        if rows[t] and all(abs(t - u) > 5 for u, _ in hs): hs.append((t, int(rows[t])))
    return 1000 * bad / max(tot, 1), [(round(t / nz, 3), n) for t, n in hs[:6]]
if __name__ == "__main__":
    a = sys.argv[1:]; cs = "walker doctor mannequin police woman sample person bhasuraka shashaka".split()
    if "--chars" in a: k = a.index("--chars"); cs = a[k + 1].split(","); del a[k:k + 2]
    for c in cs:
        for t in a:
            p = S / "ab" / t / c / "model.glb"
            if p.exists(): r = shelves(p, trunk(c)); print(f"{c:10} {t:12} {r[0]:6.1f}  at " + " ".join(f"{100 * h:.1f}%:{n}" for h, n in r[1]))
