"""Toe bone against the shoe's outline in the side mask, for each character."""
import re, sys
from pathlib import Path
import numpy as np
from PIL import Image
base = Path(sys.argv[1])
for c in "walker doctor mannequin police woman sample person bhasuraka shashaka".split():
    d = base / c
    t = (d / "model.sculpta").read_text(encoding="utf-8")
    L, H = (float(re.search(rf"^{k} = ([\d.]+)", t, re.M)[1]) for k in "LH")
    line = next(l for l in t.splitlines() if 'name="leg_l"' in l)
    q = [tuple(map(float, m)) for m in re.findall(r"\((-?[\d.]+), (-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\)", line)]
    im = Image.open(d / "left_mask.png")
    a = np.array(im.convert("L")) > 127
    ys, xs = np.where(a)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = a.shape
    def top(x, flip):
        i = int(np.clip((x / L + 0.5) * w, 0, w - 1))
        col = a[:, w - 1 - i if flip else i]
        r = np.where(col[int(h * 0.8):])[0]
        return (h - (r.min() + int(h * 0.8))) / h * H if len(r) else float("nan")
    ank, toe = q[-2], q[-1]
    pts = [tuple(ank[k] + (toe[k] - ank[k]) * s for k in range(4)) for s in (0.25, 0.5, 0.75, 1)]
    for flip in (True,):
        print(f"{c:10} toe z {toe[2]:.4f} r {toe[3]:.4f}  over shoe at 25,50,75,100%: " + " ".join(f"{(p[2] + p[3] - top(p[0], flip)) / H * 100:6.2f}" for p in pts))
