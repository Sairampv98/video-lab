"""slab.py CHAR ZLO ZHI SIDE : fine-grid depth along the middle, with hull ingredients taken out (new engine, script f4c)"""
from dev_paths import EXE
import re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from rough import S
from moved import cloud
c, lo, hi, sd = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
T = "\n".join(l for l in (S / "ab/f4c" / c / "model.sculpta").read_text(encoding="utf-8").split("\n") if not l.startswith("  | paint_views(")).replace("| mesh(crumbs=0.04)", "| mesh(crumbs=0.04, voxel=0.0035, smooth=0)", 1)
V = {"base": T, "nolimbs": re.sub(r", limbs=\[\[.*?\]\]", "", T), "notrunk": re.sub(r", trunk=\([^)]*\)", "", T), "noangled": re.sub(r', angled=\[\("angle[^\]]*?\)\]', "", T), "norows": re.sub(r", section_rows=\[.*?\](?=[,)])", "", T), "nosection": re.sub(r", section_rows=\[.*?\](?=[,)])", "", re.sub(r", section=[\d.]+", "", T))}
def go(n):
    o = S / "ab" / f"w_{n}" / c; shutil.rmtree(o, ignore_errors=True); o.mkdir(parents=True)
    for f in (S / "ab/f4c" / c).glob("*_mask.png"): shutil.copy(f, o)
    (o / "model.sculpta").write_text(V[n], encoding="utf-8"); r = subprocess.run([str(S / f"newbin/sculpta{EXE}"), "eval", "--no-strict", "--out", "model.glb", "model.sculpta"], cwd=o, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=500)
    if r.returncode: return n, V[n] != T, r.stderr[-200:]
    _, q = cloud(f"w_{n}", c); q = q[(np.abs(q[:, 1]) < 1.5) & (q[:, 0] * sd > 0)]
    return n, V[n] != T, " ".join(f"{w.max():.1f}" if len(w) else "-" for z in np.arange(lo, hi, 0.2) for w in [q[(q[:, 2] >= z) & (q[:, 2] < z + 0.2)][:, 0] * sd])
with ThreadPoolExecutor(2) as ex:
    for r in ex.map(go, V): print(*r, flush=True)
