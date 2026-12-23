"""ablate.py CHAR VARIANT.. : build ab/f2a/CHAR again with one ingredient of the hull taken out, no colours -> ab/x_VARIANT/CHAR"""
import re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from dev_paths import EXE, STUDIO, WORK as S; c = sys.argv[1]
V = {"base": lambda t: t, "noangled": lambda t: re.sub(r', angled=\[\("angle.*?\)\](?=, round)', "", t), "alldown": lambda t: re.sub(r"angled_above=[\d.]+", "angled_above=0", t),
     "nosection": lambda t: re.sub(r", section_rows=\[.*?\]", "", t), "nolimbs": lambda t: re.sub(r", limbs=\[\[.*?\]\]", "", t)}
import os
E = {"z1": {}}
for k in E: V[k] = lambda t: t
def one(n):
    o = S / "ab" / f"x_{n}" / c; shutil.rmtree(o, ignore_errors=True); o.mkdir(parents=True)
    for f in (S / "ab/f2a" / c).glob("*_mask.png"): shutil.copy(f, o)
    t = (S / "ab/f2a" / c / "model.sculpta").read_text(encoding="utf-8"); u = V[n](t); assert n == "base" or n in E or u != t, n
    u = "\n".join(l for l in u.split("\n") if not l.startswith("  | paint_views(")); (o / "model.sculpta").write_text(u, encoding="utf-8")
    r = subprocess.run([str(S / f"newbin/sculpta{EXE}"), "eval", "--no-strict", "--out", "model.glb", "model.sculpta"], cwd=o, env={**os.environ, **E.get(n, {})}, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=200)
    q = subprocess.run(["node", "tools/model_views.mjs", str(o / "model.glb"), "--out", str(o / "body.png")], cwd=STUDIO, capture_output=True, stdin=subprocess.DEVNULL, timeout=100)
    import json, ab2
    d, pre = ab2.C[c][:2]
    subprocess.run([sys.executable, "-I", "tools/match_views.py", str(o / "model.glb"), "--pictures", str(d), "--json", str(o / "match.json")] + (["--id", pre] if pre else []), cwd=STUDIO, capture_output=True, stdin=subprocess.DEVNULL, timeout=200)
    m = json.load(open(o / "match.json"))["views"]; print(c, n, " ".join(f"{k} {x['outline']:.1f}" for k, x in m.items()))
    return n, r.returncode, q.returncode, (r.stderr or r.stdout)[-160:] if r.returncode else ""
with ThreadPoolExecutor(2) as ex:
    for r in ex.map(one, sys.argv[2:]): print(c, *r)
