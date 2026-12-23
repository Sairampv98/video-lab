"""armbone.py TAG.. : how far the forearm bone lies from the arm's middle line, front to back and sideways, in % of the height, against the arm's half width there"""
import re, sys
import numpy as np
from PIL import Image
from shelves import S
for c in [c for c in "walker doctor mannequin police woman sample person bhasuraka shashaka".split() if all((S / "ab" / t / c / "model.sculpta").exists() for t in sys.argv[1:])]:
    for tag in sys.argv[1:]:
        t = (S / "ab" / tag / c / "model.sculpta").read_text(encoding="utf-8"); H = float(re.search(r"^H = ([\d.]+)", t, re.M)[1])
        P = lambda s, n: np.array([[float(x) for x in m] for m in re.findall(r"\(" + ", ".join([r"(-?[\d.]+)"] * n) + r"\)", s)]) / H
        for side in "lr":
            bones = [P(l, 4) for l in t.splitlines() if f'name="arm_{side}"' in l][0]; limb = P(re.search(r"limbs=\[(\[.*?\]), (\[.*?\])\]", t)[1 if side == "l" else 2], 3); out = []
            for a, b in zip(bones[:-1], bones[1:]):
                for s in (0.25, 0.5, 0.75, 1.0):
                    p = a + (b - a) * s; o = np.argsort(limb[:, 2]); x, y = (np.interp(p[2], limb[o, 2], limb[o, k]) for k in (0, 1)); out.append(f"{100 * (p[0] - x):+.1f}/{100 * (abs(p[1]) - abs(y)):+.1f}")
            print(f"{c:10} {tag:5} {side} r {100 * bones[-1][3]:.1f} | upper", " ".join(out[:4]), "| fore", " ".join(out[4:8]), "" if len(bones) == 3 else f"({len(bones)} joints)")
