"""vox.py CHAR ZLO ZHI [side -1 back, 1 front] : the body's depth along the middle for several voxel sizes, scripts f3b and f4c, committed engine (no paint)"""
from dev_paths import EXE
import re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from rough import S
from moved import cloud
c, lo, hi = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); sd = int(sys.argv[4]) if len(sys.argv) > 4 else -1
def go(a):
    s, x = a; tag = f"v_{s}_{x}"; o = S / "ab" / tag / c; shutil.rmtree(o, ignore_errors=True); o.mkdir(parents=True)
    for f in (S / "ab" / s / c).glob("*_mask.png"): shutil.copy(f, o)
    t = "\n".join(l for l in (S / "ab" / s / c / "model.sculpta").read_text(encoding="utf-8").split("\n") if not l.startswith("  | paint_views("))
    if x != "auto": t = t.replace("| mesh(crumbs=0.04)", f"| mesh(crumbs=0.04, voxel={x})", 1)
    (o / "model.sculpta").write_text(t, encoding="utf-8"); r = subprocess.run([str(S / f"newbin/sculpta{EXE}"), "eval", "--no-strict", "--out", "model.glb", "model.sculpta"], cwd=o, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=500)
    if r.returncode: return a, r.stderr[-200:]
    _, q = cloud(tag, c); q = q[(np.abs(q[:, 1]) < 1.5) & (q[:, 0] * sd > 0)]; out = []
    for z in np.arange(lo, hi, 0.4):
        w = q[(q[:, 2] >= z) & (q[:, 2] < z + 0.4)][:, 0] * sd; out.append(f"{w.max():.1f}" if len(w) else "-")
    return a, " ".join(out)
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(go, [(s, x) for s in ("f3b", "f4c") for x in ("auto", "0.0071", "0.0074", "0.0077", "0.0080")]): print(*r, flush=True)
