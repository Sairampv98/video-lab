"""plate.py : an experiment of fault 4: the wrist joint and the arm built with parts left out"""
from dev_paths import EXE
import re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from rough import S
c, tag = sys.argv[1:3]; T = (S / "ab" / tag / c / "model.sculpta").read_text(encoding="utf-8"); T = "\n".join(l for l in T.split("\n") if not l.startswith("  | paint_views("))
V = {"base": (T, "newbin"), "notrunk": (re.sub(r", trunk=\([^)]*\)", "", T), "newbin"), "noangled": (re.sub(r', angled=\[\("angle[^\]]*?\)\]', "", T), "newbin"), "norows": (re.sub(r", section_rows=\[.*?\](?=[,)])", "", T), "newbin"),
     "noround": (re.sub(r"round=[\d.]+", "round=0", T), "newbin"), "nosoft": (re.sub(r"soften=[\d.]+", "soften=0", T), "newbin")}
def go(n):
    t, e = V[n]
    if n != "base" and t == T: return n, "not in script"
    o = S / "ab" / f"p_{n}" / c; shutil.rmtree(o, ignore_errors=True); o.mkdir(parents=True)
    for f in (S / "ab" / tag / c).glob("*_mask.png"): shutil.copy(f, o)
    (o / "model.sculpta").write_text(t, encoding="utf-8"); r = subprocess.run([str(S / e / f"sculpta{EXE}"), "eval", "--no-strict", "--out", "model.glb", "model.sculpta"], cwd=o, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=400); return n, r.returncode, r.stderr[-200:] if r.returncode else ""
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(go, V): print(*r, flush=True)
