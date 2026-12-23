"""ears.py TAG [TAG ...] : how closely the hare's ears match its pictures, view by view: the outline's overlap (shared /
both) in the top 22% of the subject's height, after laying the whole model over each picture as tools/match_views.py does.
Builds come from WORK/ab/TAG/shashaka. A tab behind an ear shows in the 45 degree views as extra model outside the picture."""
import json, subprocess as sp, sys, tempfile
from pathlib import Path
import numpy as np
from dev_paths import ANIMATOR as A, STUDIO as studio, WORK as S
sys.path.insert(0, str(studio / "tools")); import match_views as M
pics = M.pictures(A / "pictures" / "shashaka", "shashaka"); pics.pop("top", None)
for tag in sys.argv[1:]:
    glb = S / "ab" / tag / "shashaka" / "model.glb"
    with tempfile.TemporaryDirectory() as t:
        r = sp.run(["node", str(studio / "tools" / "sheet_views.mjs"), str(glb), "--out", t, "--id", "m", "--arms", "0", "--facing", "x", "--views", ",".join(pics), "--down", "0"],
                   capture_output=True, text=True, timeout=180)
        if r.returncode: sys.exit(r.stdout + r.stderr)
        row, whole = [], []
        for v, f in pics.items():
            (pc, pm), (mc, mm) = M.subject(f), M.subject(Path(t) / f"m_{v}.png")
            iou, k, dy, dx = M.fit(pm, mm)
            h, w = pm.shape; mm2 = M.place(M.resize(mm, k), h, w, dy, dx, False)
            ys = np.where(pm.any(1))[0]; band = slice(ys[0], ys[0] + int(0.22 * (ys[-1] - ys[0])))
            a, b = pm[band], mm2[band]
            extra = (b & ~a).sum() / max(a.sum(), 1)
            row.append(f"{v} {100 * (a & b).sum() / max((a | b).sum(), 1):.1f} (+{100 * extra:.1f})"); whole.append(100 * iou)
    print(f"{tag:10} ears: " + "  ".join(row) + f"   whole mean {np.mean(whole):.2f}")
