"""wrists.py OUT chars,comma TAG.. : close views of the left wrist (front, outside, back, inside) of ab/TAG/CHAR, one row a build -> ab/OUT"""
import re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
from dev_paths import STUDIO, WORK as S


def view(job):
    o = S / "ab" / job[1] / job[0]; t = (o / "model.sculpta").read_text(encoding="utf-8")
    l = next((x for x in t.splitlines() if 'name="hand_l"' in x and "chain" in x), None)
    if l is None: return None                                                              # a drawn hand
    x, y, z = [float(v) for v in re.search(r"\((-?[\d.]+), (-?[\d.]+), (-?[\d.]+), -?[\d.]+\)", l).groups()]
    r = subprocess.run(["node", "tools/model_views.mjs", str(o / "model.glb"), "--out", str(o / "wrist.png"), "--hand", "--centre", f"{x:.4f},{z + 0.02:.4f},{-y:.4f}"], cwd=STUDIO, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=100)
    return Image.open(o / "wrist.png").convert("RGB").crop((0, 0, 1600, 400)) if r.returncode == 0 else sys.exit(r.stderr[-400:])


if __name__ == "__main__":
    jobs = [(c, t) for c in sys.argv[2].split(",") for t in sys.argv[3:]]
    with ThreadPoolExecutor(4) as ex: ims = [(j, i) for j, i in zip(jobs, ex.map(view, jobs)) if i]
    W = Image.new("RGB", (1600, 410 * len(ims)), "white"); d = ImageDraw.Draw(W)
    for k, ((c, t), im) in enumerate(ims): W.paste(im, (0, 410 * k)); d.text((4, 410 * k + 4), f"{c} {t}", fill=(200, 0, 0))
    W.save(S / "ab" / sys.argv[1])
