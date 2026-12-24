"""ab2.py TAG BINDIR [chars,comma [WORKERS]] : build, score, measure the armpit step. Results in WORK/ab/TAG/CHAR."""
import json, re, struct, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from dev_paths import EXE, ANIMATOR as A, PY as py, REPO as repo, STUDIO as studio, WORK as S
sys.path.insert(0, str(studio / "tools")); import script3d as S3
Z = studio / "projects/cc0_zoo"
zoo = {c["id"]: c for c in json.load(open(Z / "script.json", encoding="utf-8"))["characters"]}; an = {c["id"]: c for c in json.load(open(A / "script.json", encoding="utf-8"))["characters"]}
C = {"walker": (studio / "projects/cc0_sample/sample_pictures/walker", "walker", 1.78, {}), "sample": (repo / "studio/samples/sheet3d/two_legs/pictures", "", 1.75, {}), "person": (repo / "dl/sheet3d_tests/sheets/two_legs_new", "", 1.75, {})}
for c in ("doctor", "mannequin", "police", "woman"): C[c] = (Z / "pictures" / c, c, float(zoo[c]["height_m"]), zoo[c])
for c in ("bhasuraka", "shashaka"): C[c] = (A / "pictures" / c, c, float(an[c]["height_m"]), an[c])
def verts(p):
    b = p.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; g = json.loads(b[20:20 + n]); o = 28 + n; out = []
    for m in g["meshes"]:
        for pr in m["primitives"]:
            a = g["accessors"][pr["attributes"]["POSITION"]]; v = g["bufferViews"][a["bufferView"]]
            out.append(np.frombuffer(b, np.float32, a["count"] * 3, o + v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, 3))
    return np.concatenate(out)
def step(o):
    sc = (o / "model.sculpta").read_text(encoding="utf-8"); g = lambda k: float(re.search(rf"^{k} = ([\d.]+)", sc, re.M).group(1)); W, H = g("W"), g("H")
    arms = [[tuple(map(float, p.split(","))) for p in re.findall(r"\(([^()]*)\)", a)] for a in re.findall(r"\[(\([^\[\]]*)\]", re.search(r"limbs=\[(\[.*?\])\]", sc).group(1))]
    m = np.asarray(Image.open(o / "front_mask.png").convert("L")) > 127; h, w = m.shape; res = []; v = verts(o / "model.glb")
    ext = np.ptp(v, axis=0); up = int(np.argmin(abs(ext - H))); side = int(np.argmin(abs(ext - W))); dep = 3 - up - side; v = v - np.array([0 if i != up else v[:, up].min() for i in range(3)])
    for s in (1, -1):
        p = [q for q in arms[0]][len(arms[0]) // 2]; j = int((1 - p[2] / H) * h); px = lambda y: int((y / W + 0.5) * w); i = px(s * abs(p[1])); mid = w // 2
        def run(j, i):
            if not m[j, i]: return None
            a = b = i
            while a > 0 and m[j, a - 1]: a -= 1
            while b < w - 1 and m[j, b + 1]: b += 1
            return a, b
        r = run(j, i)
        if r is None: res.append(None); continue
        while j > 0:
            q = run(j - 1, (r[0] + r[1]) // 2)
            if q is None or q[0] <= mid <= q[1]: break
            r = q; j -= 1
        z = (1 - j / h) * H; ya, yb = [(k / w - 0.5) * W for k in r]; c, hw = 0.5 * (ya + yb), 0.5 * (yb - ya)
        best = 0
        for sgn in (1,):
            t = v[(abs(v[:, side] - c) < 0.35 * hw)]; bins = np.arange(z - 0.05 * H, z + 0.09 * H, 0.005 * H); e = []
            for b0 in bins:
                x = t[(t[:, up] >= b0) & (t[:, up] < b0 + 0.005 * H), dep]; e.append(np.ptp(x) if len(x) > 3 else np.nan)
            e = np.array(e); d = np.abs(np.diff(e)); best = float(np.nanmax(d) / H * 100)
        res.append(round(best, 2))
    return res, [round(float(x) / H * 100, 1) for x in e]
def one(k, tag, exe):
    d, pre, h, c = C[k]; o = S / "ab" / tag / k; o.parent.mkdir(parents=True, exist_ok=True); v = S3.find_views(d, pre) if pre else {n[0]: d / f"{n[0]}.jpg" for n, f, a in S3.VIEWS if (d / f"{n[0]}.jpg").exists()}
    cmd = [str(exe / f"sheet3d{EXE}"), "build", "--character", "--kind", "biped", "--height", f"{h:.3f}"]
    for n, f, a in S3.VIEWS:
        if n[0] in v: cmd += [f, f"{v[n[0]]}:{a}" if a is not None else str(v[n[0]])]
    if S3.grey_subject(v["front"]): cmd += ["--shadow", "4"]
    if c.get("finger_spread") is not None: cmd += ["--finger-spread", f'{float(c["finger_spread"]):g}']
    t = time.time(); r = subprocess.run(cmd + ["--out", str(o)], capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=300); t = round(time.time() - t)
    if r.returncode: return k, "FAIL", (r.stdout + r.stderr)[-500:]
    js = o / "match.json"; q = subprocess.run([py, "-I", "tools/match_views.py", str(o / "model.glb"), "--pictures", str(d), "--json", str(js)] + (["--id", pre] if pre else []), cwd=studio, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=200)
    m = json.load(open(js)); V = m["views"]; an_ = [V[a]["outline"] for a in V if a.startswith("a")]
    subprocess.run(["node", "tools/model_views.mjs", str(o / "model.glb"), "--out", str(o / "body.png")], cwd=studio, capture_output=True, stdin=subprocess.DEVNULL, timeout=200)
    try: st = step(o)
    except Exception as x: st = ("ERR " + repr(x), [])
    top = [l[:110] for l in (o / "report.txt").read_text(encoding="utf-8", errors="replace").splitlines() if "top view" in l and "turned" not in l]
    return k, f'{m["mean"]["outline"]:.2f}/{m["mean"]["colour"]:.2f}', f'true {m["true"]["mean"]["outline"]:.2f}/{m["true"]["mean"]["colour"]:.2f}', f'45s {np.mean(an_):.2f}' if an_ else "45s -", "front %.1f side %.1f" % (V["front"]["outline"], V.get("right", V.get("left"))["outline"]), "step", st[0], f"{t}s", "TOP " + top[0][23:75] if top else "", len(top) > 1 and "left out" or ""
if __name__ == "__main__":
    tag, exe = sys.argv[1], S / sys.argv[2]; ks = sys.argv[3].split(",") if len(sys.argv) > 3 else list(C); t0 = time.time(); (S / "ab" / tag).mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(int(sys.argv[4]) if len(sys.argv) > 4 else 4) as ex:
        for r in ex.map(lambda k: one(k, tag, exe), ks): print(tag, *r, flush=True)
    print("wall", round(time.time() - t0))
