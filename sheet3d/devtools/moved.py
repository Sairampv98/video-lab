"""moved.py TAGA TAGB [chars] : where the body of TAGB lies more than 0.4% of the height off the body of TAGA (forearms left out), and the largest armpit step of both, read from whole triangles"""
import re, sys
import numpy as np
from ab2 import step
from rough import S, NAMES, mesh
def cloud(t, c, m=7):
    v, f = mesh(S / "ab" / t / c / "model.glb"); H = np.ptp(v[:, 1]); v = np.stack([v[:, 0], -v[:, 2], v[:, 1] - v[:, 1].min()], 1) * 100 / H
    a, b, d = (v[f[:, i]] for i in range(3)); n = np.ceil(np.sqrt(np.linalg.norm(np.cross(b - a, d - a), axis=1)) / 0.12).clip(1, m).astype(int); out = [v]
    for k in range(1, m + 1):
        g = n == k; uv = [(i / k, j / k) for i in range(k + 1) for j in range(k + 1 - i)]
        out += [a[g] + (b - a)[g] * p + (d - a)[g] * q for p, q in uv]
    return v, np.concatenate(out)
def off(p, q, r=0.4):
    """points of p with nothing of q within about r"""
    key = lambda x: (x[:, 0] + 500) * 1_000_000 + (x[:, 1] + 500) * 1000 + x[:, 2] + 100
    have = np.unique(key(np.floor(q / r).astype(np.int64))); c = np.floor(p / r).astype(np.int64); near = np.zeros(len(p), bool)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for k in (-1, 0, 1): near |= np.isin(key(c + [i, j, k]), have)
    return p[~near]
def pit(q, c, t):
    L = re.search(r"limbs=\[(\[.*?\])\]", (S / "ab" / t / c / "model.sculpta").read_text(encoding="utf-8"))
    y = np.abs(q[:, 1]); out = []
    for z in np.arange(60, 80, 0.5):
        r = q[(q[:, 2] >= z) & (q[:, 2] < z + 0.5) & (y > 8) & (y < 13)]; out.append(np.ptp(r[:, 0]) if len(r) > 20 else np.nan)
    return float(np.nanmax(np.abs(np.diff(out))))
if __name__ == "__main__":
    A, B = sys.argv[1:3]
    for c in sys.argv[3].split(",") if len(sys.argv) > 3 else NAMES:
        (va, qa), (vb, qb) = cloud(A, c), cloud(B, c); o = off(vb, qa); u = off(va, qb); arm = lambda x: x[~((np.abs(x[:, 1]) > 14) & (x[:, 2] < 62))]; o, u = arm(o), arm(u)
        f = lambda x: [] if not len(x) else [(int(n), k.tolist()) for k, n in sorted(zip(*np.unique((x / 4).round().astype(int) * 4, axis=0, return_counts=True)), key=lambda e: -e[1])[:4]]
        print(f"{c:10} new places {len(o):4} {f(o)} | gone {len(u):4} {f(u)} | armpit step {pit(qa, c, A):.2f} to {pit(qb, c, B):.2f}", flush=True)
