"""sidediff.py OUT TAGA TAGB CHARS : side view of both builds over the side mask: white both, red = mask only (A left, B right), blue = model only"""
import re, sys
import numpy as np
from PIL import Image
from shelves import verts, S
out, ta, tb, cs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(",")
W = Image.new("RGB", (len(cs) * 620, 900), "white")
for i, c in enumerate(cs):
    t = (S / "ab/f1c" / c / "model.sculpta").read_text(encoding="utf-8"); L, H = (float(re.search(rf"^{k} = ([\d.]+)", t, re.M)[1]) for k in "LH")
    n = 880; w = int(n * L / H); m = np.array(Image.open(S / "ab/f1c" / c / "left_mask.png").convert("L").resize((w, n))) > 127
    for k, tag in enumerate((ta, tb)):
        v = verts(S / "ab" / tag / c / "model.glb"); a = np.zeros((n, w), bool)
        x = ((0.5 - v[:, 0] / L) * w).astype(int).clip(0, w - 1); y = ((1 - v[:, 1] / H) * n).astype(int).clip(0, n - 1); a[y, x] = True
        r = np.arange(w)[None]; f = np.maximum.accumulate(a, 1) & np.maximum.accumulate(a[:, ::-1], 1)[:, ::-1]
        d = np.zeros((n, w, 3), np.uint8); d[m & f] = 255; d[m & ~f] = (255, 0, 0); d[f & ~m] = (0, 0, 255)
        rows = [(round(100 * (1 - z / n)), int((m & ~f)[z:z + 22].sum()), int((f & ~m)[z:z + 22].sum())) for z in range(0, n, 22)]
        print(c, tag, "missing", int((m & ~f).sum()), "extra", int((f & ~m).sum()), "| worst rows (height%, missing, extra):", sorted(rows, key=lambda q: -q[1] - q[2])[:5])
        W.paste(Image.fromarray(d), (i * 620 + k * 305, 10))
W.save(S / "ab" / out)
