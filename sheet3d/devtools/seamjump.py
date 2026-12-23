"""seamjump.py TAG.. : colour jump (0 to 255, mean of the channels) across the edges on the arms where two pictures meet, at the edge and averaged over 2% of the height along the seam"""
import io, json, re, sys
import numpy as np
from PIL import Image
from rough import S, NAMES
def load(p):
    b = p.read_bytes(); n = int.from_bytes(b[12:16], "little"); d = json.loads(b[20:20 + n]); bi = b[28 + n:]
    q = max((q for m in d["meshes"] for q in m["primitives"]), key=lambda q: d["accessors"][q["attributes"]["POSITION"]]["count"])
    def acc(k):
        a = d["accessors"][k]; v = d["bufferViews"][a["bufferView"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); w = {"VEC3": 3, "VEC2": 2, "SCALAR": 1}[a["type"]]; ty = {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]; sz = int(ty[2])
        return np.ndarray((a["count"], w), ty, bi, o, (v.get("byteStride") or w * sz, sz))
    v = d["bufferViews"][d["images"][0]["bufferView"]]; o = v.get("byteOffset", 0); im = np.array(Image.open(io.BytesIO(bi[o:o + v["byteLength"]])).convert("RGB")).astype(float)
    return acc(q["attributes"]["POSITION"]).astype(float), acc(q["attributes"]["TEXCOORD_0"]).astype(float), acc(q["indices"]).reshape(-1, 3).astype(int), im
def jumps(glb, zone):
    """zone(points as x forward, y side, z up) -> which edges count; returns the edges' places and the colours on both sides"""
    v, uv, f, im = load(glb); p = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1); _, j = np.unique((v / 1e-5).round().astype(np.int64), axis=0, return_inverse=True); j = j.ravel()
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); g = j[e]; s = g[:, 0] > g[:, 1]; e[s] = e[s][:, ::-1]; g = np.sort(g, 1); o = np.lexsort((g[:, 1], g[:, 0])); e, g = e[o], g[o]
    m = np.flatnonzero((g[1:] == g[:-1]).all(1)); a, b = e[m], e[m + 1]; far = np.abs(uv[a] - uv[b]).max((1, 2)) > 1e-6; a, b = a[far], b[far]; mid = p[a].mean(1); on = zone(mid); a, b, mid = a[on], b[on], mid[on]
    def col(k):
        q = uv[k].mean(1) * [im.shape[1], im.shape[0]]; x, y = (q[:, i].astype(int).clip(0, im.shape[1 - i] - 1) for i in (0, 1)); return im[y, x]
    return mid, col(a), col(b), uv[a].mean(1)[:, 0], uv[b].mean(1)[:, 0]
if __name__ == "__main__":
    for c in NAMES:
        for t in sys.argv[1:]:
            d = S / "ab" / t / c
            if not (d / "model.glb").exists(): continue
            H = float(re.search(r"^H = ([\d.]+)", (d / "model.sculpta").read_text(encoding="utf-8"), re.M)[1]); L = np.array([[float(x) for x in q] for q in re.findall(r"\((-?[\d.]+), (-?[\d.]+), (-?[\d.]+), -?[\d.]+\)", next(l for l in (d / "model.sculpta").read_text(encoding="utf-8").splitlines() if 'name="arm_l"' in l))])
            def zone(p):
                y = np.interp(p[:, 2], L[::-1, 2], L[::-1, 1]); return (p[:, 2] < L[0, 2]) & (p[:, 2] > L[-1, 2]) & (np.abs(np.abs(p[:, 1]) - y) < 0.06 * H) & (np.abs(p[:, 1]) > 0.09 * H)
            mid, a, b, ua, ub = jumps(d / "model.glb", zone)
            if not len(mid): print(c, t, "no seams"); continue
            sw = ua > ub; a[sw], b[sw] = b[sw].copy(), a[sw].copy(); w = a - b; run = np.array([w[np.linalg.norm(mid - q, axis=1) < 0.02 * H].mean(0) for q in mid])
            print(f"{c:10} {t:5} seams {len(mid):5}  jump at the edge {np.abs(w).mean():5.1f}  along the seam {np.abs(run).mean():5.1f}", flush=True)
