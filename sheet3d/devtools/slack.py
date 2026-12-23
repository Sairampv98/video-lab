"""slack.py : an experiment of fault 4, with an engine that reads TRY_SLACK (WORK/trybin_sculpta)"""
from dev_paths import EXE
import os, shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
from rough import S
def go(a):
    c, s, k = a; o = S / "ab" / f"z_{s}_{k}" / c; shutil.rmtree(o, ignore_errors=True); o.mkdir(parents=True)
    for f in (S / "ab" / s / c).glob("*_mask.png"): shutil.copy(f, o)
    t = (S / "ab" / s / c / "model.sculpta").read_text(encoding="utf-8"); (o / "model.sculpta").write_text("\n".join(l for l in t.split("\n") if not l.startswith("  | paint_views(")), encoding="utf-8")
    r = subprocess.run([str(S / f"trybin_sculpta{EXE}"), "eval", "--no-strict", "--out", "model.glb", "model.sculpta"], cwd=o, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=400, env={**os.environ, "TRY_SLACK": k}); return a, r.returncode, [l for l in r.stderr.splitlines() if "TRY" in l]
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(go, [("woman", s, k) for s in ("f3b", "f4c") for k in ("1", "3", "1e6")]): print(*r, flush=True)
