"""foot.py TAG [chars,comma] : close view of the left foot (front, side, back, below; colour and grey), in ab/TAG/CHAR/foot.png"""
import re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from dev_paths import STUDIO as studio, WORK as S
ALL = "walker doctor mannequin police woman sample person bhasuraka shashaka".split()
def one(c):
    o = S / "ab" / sys.argv[1] / c; t = (o / "model.sculpta").read_text(encoding="utf-8")
    line = next(l for l in t.splitlines() if 'name="leg_l"' in l); H = float(re.search(r"^H = ([\d.]+)", t, re.M)[1])
    x, y, z, r = [tuple(map(float, m)) for m in re.findall(r"\((-?[\d.]+), (-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\)", line)][-1]
    q = subprocess.run(["node", "tools/model_views.mjs", str(o / "model.glb"), "--out", str(o / "foot.png"), "--hand", "--centre", f"{x - 0.04 * H:.4f},{0.04 * H:.4f},{-y:.4f}"], cwd=studio, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=100)
    return c, q.returncode, (q.stderr or "")[-200:]
if __name__ == "__main__":
    ks = sys.argv[2].split(",") if len(sys.argv) > 2 else ALL
    with ThreadPoolExecutor(2) as ex:
        for r in ex.map(one, ks): print(*r)
