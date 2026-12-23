"""stage.py CHAR TAG : the body with one mesh stage changed -> ab/s_VARIANT/CHAR"""
from dev_paths import EXE
import re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from rough import S
V = {"base": "", "raw": ", smooth=0, tris=99999999", "nosmooth": ", smooth=0", "nodecim": ", tris=99999999"}
def go(n):
    c, tag = sys.argv[1:3]; o = S / "ab" / f"s_{n}" / c; shutil.rmtree(o, ignore_errors=True); o.mkdir(parents=True)
    for f in (S / "ab" / tag / c).glob("*_mask.png"): shutil.copy(f, o)
    t = "\n".join(l for l in (S / "ab" / tag / c / "model.sculpta").read_text(encoding="utf-8").split("\n") if not l.startswith("  | paint_views("))
    m = re.search(r"  \| mesh\(([^)]*)\)", t); a = m[1]
    for k in re.findall(r"(\w+)=", V[n]): a = re.sub(rf",? *\b{k}=[^,)]*", "", a)
    (o / "model.sculpta").write_text(t[:m.start(1)] + a + V[n] + t[m.end(1):], encoding="utf-8")
    r = subprocess.run([str(S / f"newbin/sculpta{EXE}"), "eval", "--no-strict", "--out", "model.glb", "model.sculpta"], cwd=o, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=400); return n, r.returncode, r.stderr[-200:] if r.returncode else ""
if __name__ == "__main__":
    with ThreadPoolExecutor(2) as ex:
        for r in ex.map(go, V): print(*r, flush=True)
