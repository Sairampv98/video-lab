"""armcut.py OUT CHAR SIDE DIR.. : cuts across the forearm of ab/DIR/CHAR at five places above the wrist (one row a DIR); the wrist capsule's circle in red"""
import re, sys
import numpy as np
from PIL import Image, ImageDraw
from rough import S, mesh
out, c, side, dirs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]; Q = 380; AT = (-0.055, -0.045, -0.035, -0.025, -0.012)
W = Image.new("RGB", (Q * len(AT), Q * len(dirs)), "white"); d = ImageDraw.Draw(W)
ref = (S / "ab" / dirs[0] / c / "model.sculpta").read_text(encoding="utf-8"); H = float(re.search(r"^H = ([\d.]+)", ref, re.M)[1])
cap = [[float(x) for x in re.findall(r"-?[\d.]+", l.split("capsule")[1])] for l in ref.splitlines() if "add(capsule(" in l and "k=0.0" in l]; cap = [q for q in cap if (q[1] > 0) == (side == "l") and abs(q[1]) > 0.1 * H][0]
a, b, ra, rb = np.array(cap[:3]), np.array(cap[3:6]), cap[6], cap[7]; u = (b - a) / np.linalg.norm(b - a); w = a + u * 0.05 * H
e1 = np.cross(u, [1.0, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(u, e1); sc = Q / (0.075 * H)
for i, n in enumerate(dirs):
    v, f = mesh(S / "ab" / n / c / "model.glb"); v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
    for k, t in enumerate(AT):
        o = w + u * t * H; g = (v - o) @ u; x, y = (v - o) @ e1, (v - o) @ e2
        near = (np.hypot(x, y) < 0.05 * H); s = f[near[f].all(1)]; m = np.sign(g[s]); s = s[np.abs(m.sum(1)) < 3]
        for tri in s:
            p = [(x[i0] + (x[i1] - x[i0]) * g[i0] / (g[i0] - g[i1]), y[i0] + (y[i1] - y[i0]) * g[i0] / (g[i0] - g[i1])) for i0, i1 in zip(tri, np.roll(tri, 1)) if (g[i0] > 0) != (g[i1] > 0)]
            if len(p) == 2: d.line([(k * Q + Q / 2 + q[0] * sc, i * Q + Q / 2 + q[1] * sc) for q in p], fill=(0, 0, 0), width=1)
        l = np.linalg.norm(b - a); q = np.clip((o - a) @ u / l, 0, 1); r = ra + (rb - ra) * q
        if (o - a) @ u >= 0: d.ellipse((k * Q + Q / 2 - r * sc, i * Q + Q / 2 - r * sc, k * Q + Q / 2 + r * sc, i * Q + Q / 2 + r * sc), outline=(230, 60, 60))
        d.text((k * Q + 4, i * Q + 4), f"{c} {n} {100 * t:+.1f}% of height from the wrist", fill=(200, 0, 0))
W.save(S / out)
