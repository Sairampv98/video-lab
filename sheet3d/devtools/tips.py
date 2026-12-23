"""tips.py OUT chars,comma TAG.. : close views of the fingertips on both sides (front, outside, back, inside; colour and grey) of ab/TAG/CHAR -> ab/OUT"""
import re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
from dev_paths import STUDIO, WORK as S
from seamjump import load


def view(job):
    c, t, side = job; o = S / "ab" / t / c; v = load(o / "model.glb")[0]; p = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
    H = float(re.search(r"^H = ([\d.]+)", (o / "model.sculpta").read_text(encoding="utf-8"), re.M)[1])
    q = p[(p[:, 1] * side > 0.8 * (p[:, 1] * side).max()) & (p[:, 2] > 0.25 * H)]; x, y, z = q[q[:, 2] < q[:, 2].min() + 0.03 * H].mean(0); out = o / f"tip_{'l' if side > 0 else 'r'}.png"
    r = subprocess.run(["node", "tools/model_views.mjs", str(o / "model.glb"), "--out", str(out), "--hand", "--centre", f"{x:.4f},{z + 0.02 * H:.4f},{-y:.4f}"], cwd=STUDIO, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=100)
    return Image.open(out).convert("RGB") if r.returncode == 0 else sys.exit(r.stderr[-400:])


if __name__ == "__main__":
    jobs = [(c, t, s) for c in sys.argv[2].split(",") for s in (1, -1) for t in sys.argv[3:]]
    with ThreadPoolExecutor(4) as ex: ims = list(ex.map(view, jobs))
    W = Image.new("RGB", (1600, 810 * len(ims)), "white"); d = ImageDraw.Draw(W)
    for k, ((c, t, s), im) in enumerate(zip(jobs, ims)): W.paste(im, (0, 810 * k)); d.text((4, 810 * k + 4), f"{c} {t} {'left' if s > 0 else 'right'}", fill=(200, 0, 0))
    W.save(S / "ab" / sys.argv[1])
