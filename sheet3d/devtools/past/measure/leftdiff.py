"""The score tool's own left-view outlines: picture, before, after, and their difference."""
import subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image
R = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(R / "studio/tools"), str(R / "sheet3d/devtools")]
import match_views as M, ab2
out = []
for c, v in (("woman", "left"), ("mannequin", "a45")):
    pics = M.pictures(ab2.C[c][0], ab2.C[c][1]); pm = M.subject(pics[v])[1]; ms = []
    for tag in ("f1c", "f2y"):
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["node", "tools/sheet_views.mjs", str(R / "dl/sheet3d_tests/tools/ab" / tag / c / "model.glb"), "--out", t, "--id", "m", "--arms", "0", "--facing", "x", "--views", v, "--down", "0"], capture_output=True, cwd=R / "studio", timeout=100)
            m = M.subject(Path(t) / f"m_{v}.png")[1]; ms.append(m); print(c, v, tag, "size", m.shape, "area", int(m.sum()), "picture", pm.shape, int(pm.sum()), "fit", [round(float(x), 4) for x in M.fit(pm, m)[:2]])
    h, w = max(m.shape[0] for m in ms), max(m.shape[1] for m in ms)
    a, b = [np.pad(m, ((h - m.shape[0], 0), (0, w - m.shape[1]))) for m in ms]
    d = np.zeros((h, w, 3), np.uint8); d[a & b] = 255; d[a & ~b] = (255, 0, 0); d[b & ~a] = (0, 0, 255); rows = np.where((a ^ b).sum(1) > 3)[0]
    print("   only before", int((a & ~b).sum()), "only after", int((b & ~a).sum()), "rows (height %)", [round(100 * (1 - r / h)) for r in rows[::max(1, len(rows) // 12)]])
    out += [np.repeat((pm * 255).astype(np.uint8)[..., None], 3, 2), d]
W = Image.new("RGB", (sum(o.shape[1] + 10 for o in out), max(o.shape[0] for o in out)), (90, 90, 90)); x = 0
for o in out: W.paste(Image.fromarray(o), (x, 0)); x += o.shape[1] + 10
W = W.resize((W.width * 2, W.height * 2)); W.save(R / "dl/sheet3d_tests/tools/ab/f2y/leftdiff.png")
