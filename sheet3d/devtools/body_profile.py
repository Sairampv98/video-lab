"""body_profile.py TAG CHAR LO HI : front and back depth (% of height) on the middle line and at half width, by height, next to the side mask's edges"""
import sys, re
import numpy as np
from PIL import Image
from shelves import verts, S
tag, c, lo, hi = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
v = verts(S / "ab" / tag / c / "model.glb"); t = (S / "ab/f1c" / c / "model.sculpta").read_text(encoding="utf-8")
L, H = (float(re.search(rf"^{k} = ([\d.]+)", t, re.M)[1]) for k in "LH")
def m(n): return np.array(Image.open(S / "ab/f1c" / c / f"{n}_mask.png").convert("L")) > 127
side, front = m("left"), m("front")
def runs(r): r = np.where(r)[0]; return [(int(s[0]), int(s[-1])) for s in np.split(r, np.where(np.diff(r) > 1)[0] + 1)] if len(r) else []
for z in np.arange(hi, lo, -0.4):
    s = v[np.abs(v[:, 1] / H * 100 - z) < 0.15]; out = []
    for y0 in (0, 0.05, 0.08):
        q = s[np.abs(s[:, 2] / H - y0) < 0.004][:, 0] / H * 100; out.append(f"{q.max():6.2f} {q.min():6.2f}" if len(q) else "   -      -  ")
    h, w = side.shape; a = [f"{(0.5 - p / w) * L / H * 100:.1f}..{(0.5 - q / w) * L / H * 100:.1f}" for p, q in runs(side[int((1 - z / 100) * h)])]
    print(f"{z:5.1f}", " | ".join(out), " side", a, " front", runs(front[int((1 - z / 100) * front.shape[0])]))
