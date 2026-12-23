"""cross.py CHARS : scripts of ab/f3b and ab/f4c, each built with the old and the new engine -> ab/x_SCRIPT_ENGINE/CHAR"""
from dev_paths import EXE
import shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from rough import S
def go(a):
    c, s, e = a; o = S / "ab" / f"x_{s}_{e}" / c; shutil.rmtree(o, ignore_errors=True); o.mkdir(parents=True)
    for f in (S / "ab" / s / c).glob("*_mask.png"): shutil.copy(f, o)
    t = (S / "ab" / s / c / "model.sculpta").read_text(encoding="utf-8"); (o / "model.sculpta").write_text("\n".join(l for l in t.split("\n") if not l.startswith("  | paint_views(")), encoding="utf-8")
    r = subprocess.run([str(S / e / f"sculpta{EXE}"), "eval", "--no-strict", "--out", "model.glb", "model.sculpta"], cwd=o, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300); return a, r.returncode
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(go, [(c, s, e) for c in sys.argv[1].split(",") for s in ("f3b", "f4c") for e in ("oldbin", "newbin")]): print(*r)
