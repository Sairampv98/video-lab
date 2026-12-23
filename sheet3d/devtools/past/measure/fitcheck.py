"""Is the 3% jump the score's placement? Same pictures, the tool's fit against one that refines every scale from 0.90 to 1.10."""
import subprocess, sys, tempfile
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(R / "studio/tools"))
import match_views as M
def wide(pm, mm):
    best = (-1,)
    pad = max(pm.shape) // 2; P = np.pad(pm, pad).astype(np.float32); FP = np.fft.rfft2(P)
    for k in np.arange(0.90, 1.101, 0.01):
        m = M.resize(mm, k); F = np.zeros(P.shape, np.float32)
        if m.shape[0] > P.shape[0] or m.shape[1] > P.shape[1]: continue
        F[:m.shape[0], :m.shape[1]] = m; i = np.fft.irfft2(FP * np.conj(np.fft.rfft2(F)), P.shape).max()
        best = max(best, (float(i / (P.sum() + m.sum() - i)), round(float(k), 2)))
    return best
c = sys.argv[1]; pics = M.pictures(R / "studio/projects/cc0_sample/sample_pictures" / c, c) if c == "walker" else None
if pics is None:
    sys.path.insert(0, str(R / "sheet3d/devtools")); import ab2
    pics = M.pictures(ab2.C[c][0], ab2.C[c][1])
for tag in ("round34", "f1_toe", "f1b"):
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["node", "tools/sheet_views.mjs", str(R / "dl/sheet3d_tests/tools/ab" / tag / c / "model.glb"), "--out", t, "--id", "m", "--arms", "0", "--facing", "x", "--views", "a45,a-135", "--down", "0"], capture_output=True, cwd=R / "studio", timeout=100)
        for v in ("a45", "a-135"):
            a, b = M.subject(pics[v])[1], M.subject(Path(t) / f"m_{v}.png")[1]
            f = M.fit(a, b); w = wide(a, b); print(c, tag, v, "sizes", a.shape, b.shape, f"tool {f[0]*100:.2f} at scale {f[1]:.2f} | all scales {w[0]*100:.2f} at {w[1]:.2f}")
