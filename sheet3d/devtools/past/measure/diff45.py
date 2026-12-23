"""Where do two builds' 45 degree outlines differ? White both, red only first, blue only second."""
import subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image
R = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(R / "studio/tools"))
import match_views as M
out = []
for c, v in (("doctor", "a45"), ("walker", "a45")):
    ms = []
    for tag in ("f1_toe", "f1b"):
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["node", "tools/sheet_views.mjs", str(R / "dl/sheet3d_tests/tools/ab" / tag / c / "model.glb"), "--out", t, "--id", "m", "--arms", "0", "--facing", "x", "--views", v, "--down", "0"], capture_output=True, cwd=R / "studio", timeout=100)
            col, m = M.subject(Path(t) / f"m_{v}.png"); ms.append(m); out.append(np.where(m[..., None], col, 200).astype(np.uint8))
    a, b = ms; print(c, v, "only f1_toe", int((a & ~b).sum()), "only f1b", int((b & ~a).sum()), "of", int(a.sum()), "rows", np.unique(np.where(a ^ b)[0])[[0, -1]])
    d = np.zeros(a.shape + (3,), np.uint8); d[a & b] = 255; d[a & ~b] = (255, 0, 0); d[b & ~a] = (0, 0, 255); out.append(d)
W = Image.new("RGB", (sum(o.shape[1] + 10 for o in out), 480)); x = 0
for o in out: W.paste(Image.fromarray(o), (x, 0)); x += o.shape[1] + 10
W.save(R / "dl/sheet3d_tests/tools/ab/f1b/diff45.png")
