"""45 degree outline scores with enclosed gaps of pure background treated as open, in picture and model alike."""
import subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ni
R = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(R / "studio/tools"), str(R / "sheet3d/devtools")]
import match_views as M, ab2
def opened(path):
    a = np.asarray(Image.open(path).convert("RGB")).astype(int); bg = np.median(np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3)]), 0)
    col, m = M.subject(path); H, W = m.shape
    far = np.abs(a - bg).max(2) > 14; ys, xs = np.where(far); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    pure = np.abs(a - bg).max(2) <= 1; lab, n = ni.label(pure); size = ni.sum(pure, lab, range(1, n + 1))
    hole = np.isin(lab, 1 + np.flatnonzero(size > 0.002 * far.sum()))[y0:y1, x0:x1]
    return m & ~(np.asarray(Image.fromarray((hole * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)) > 127)
c = sys.argv[1]; pics = M.pictures(ab2.C[c][0], ab2.C[c][1]); vs = [v for v in pics if v != "top"]; res = {}
for tag in ("round34", "f1c"):
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["node", "tools/sheet_views.mjs", str(R / "dl/sheet3d_tests/tools/ab" / tag / c / "model.glb"), "--out", t, "--id", "m", "--arms", "0", "--facing", "x", "--views", ",".join(vs), "--down", "0"], capture_output=True, cwd=R / "studio", timeout=100)
        res[tag] = {v: 100 * M.fit(opened(pics[v]), opened(Path(t) / f"m_{v}.png"))[0] for v in vs}
print(c, " ".join(f"{v} {res['round34'][v]:.1f}>{res['f1c'][v]:.1f}" for v in vs), "| mean %.2f > %.2f" % tuple(np.mean(list(res[t].values())) for t in ("round34", "f1c")))
