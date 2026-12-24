"""bestyaw.py TAGS CHARS : how well each build matches its pictures when every angled picture is compared at the angle it
fits best (30 degrees either side of its label, in 5 degree steps), not at its label. Drawn sheets often turn their "45
degree" views less, and a score at the label then blames the model for the drawing. Straight views count at their own angle.
Builds come from WORK/ab/TAG/CHAR (see ab2.py). Prints the mean outline overlap and colour match, and each view's own with an angled view's best angle."""
import subprocess as sp, sys, tempfile
from pathlib import Path
import numpy as np
from dev_paths import STUDIO as studio, WORK as S
sys.path.insert(0, str(studio / "tools")); import match_views as M
sys.argv = sys.argv[:1] + sys.argv[1:]; from ab2 import C
FIX = {'front': 0, 'back': 180, 'left': 90, 'right': -90}
for k in sys.argv[2].split(","):
    d, pre = C[k][0], C[k][1]
    pics = M.pictures(d, pre); pics.pop('top', None)
    for tag in sys.argv[1].split(","):
        glb = S / "ab" / tag / k / "model.glb"
        want = {v: [FIX[v]] if v in FIX else [int(v[1:]) + s for s in range(-30, 31, 5)] for v in pics}
        names = sorted({a for l in want.values() for a in l})
        with tempfile.TemporaryDirectory() as t:
            sp.run(["node", str(studio / "tools/sheet_views.mjs"), str(glb), "--out", t, "--id", "m", "--arms", "0", "--facing", "x", "--views", ",".join(f"y{a}" for a in names)], check=True, capture_output=True)
            got, at, col = {}, {}, {}
            for v, f in pics.items():
                P = M.subject(f)
                fits = [(M.compare(P, M.subject(Path(t) / f"m_y{a}.png")), a) for a in want[v]]
                best, at[v] = max(fits, key=lambda q: q[0]["outline"])
                got[v], col[v] = best["outline"], best["colour"]
        print(f"{k:10} {tag:8} mean {np.mean(list(got.values())):.2f} / {np.mean(list(col.values())):.2f}  " + "  ".join(f"{v} {got[v]:.1f} / {col[v]:.1f}" + (f"@{at[v]}" if v not in FIX else "") for v in pics))
