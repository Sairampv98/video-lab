"""armlines.py BINDIR [chars,comma] : only the skeleton of each character (--no-run): neck, head and arm heights as shares of the height, and the notes on them"""
from dev_paths import EXE
import re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from ab2 import C, S, S3
exe = (S / sys.argv[1]).resolve(); cs = sys.argv[2].split(",") if len(sys.argv) > 2 else list(C)
def one(k):
    d, pre, h, c = C[k]; o = S / "ab/bones" / k; o.parent.mkdir(parents=True, exist_ok=True)
    v = S3.find_views(d, pre) if pre else {n[0]: d / f"{n[0]}.jpg" for n, f, a in S3.VIEWS if (d / f"{n[0]}.jpg").exists()}
    cmd = [str(exe / f"sheet3d{EXE}"), "build", "--character", "--kind", "biped", "--height", f"{h:.3f}", "--no-run"]
    for n, f, a in S3.VIEWS:
        if n[0] in v: cmd += [f, f"{v[n[0]]}:{a}" if a is not None else str(v[n[0]])]
    if S3.grey_subject(v["front"]): cmd += ["--shadow", "4"]
    r = subprocess.run(cmd + ["--out", str(o)], capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=100)
    if r.returncode: return f"{k} FAILED {(r.stderr or r.stdout)[-300:]}"
    t = (o / "model.sculpta").read_text(encoding="utf-8"); H = float(re.search(r"^H = ([\d.]+)", t, re.M)[1])
    def j(n): l = next(l for l in t.splitlines() if f'name="{n}"' in l); return [tuple(float(x) / H for x in m) for m in re.findall(r"\((-?[\d.]+), (-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\)", l)]
    return f"{k:10} neck {j('neck')[0][2]:.3f} arm " + " ".join(f"({q[1]:.3f},{q[2]:.3f})" for q in j("arm_l")) + "".join("\n      " + l.strip()[:150] for l in (o / "report.txt").read_text(encoding="utf-8").splitlines() if re.search(r"shoulders placed|neck put|moved in", l))
if __name__ == "__main__":
    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(one, cs): print(r)
