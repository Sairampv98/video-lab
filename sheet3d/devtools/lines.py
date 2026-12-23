"""woman and lion: f3b script with only the arm bones, or only the wrist capsules, of f4c; old engine"""
from dev_paths import EXE
import shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
from rough import S
def go(a):
    c, w = a; A, B = ((S / "ab" / s / c / "model.sculpta").read_text(encoding="utf-8").split("\n") for s in ("f3b", "f4c")); assert len(A) == len(B)
    hit = {"bones": 'name="arm_', "caps": "| add(capsule("}[w]; o = S / "ab" / f"y_{w}" / c; shutil.rmtree(o, ignore_errors=True); o.mkdir(parents=True)
    for f in (S / "ab/f3b" / c).glob("*_mask.png"): shutil.copy(f, o)
    (o / "model.sculpta").write_text("\n".join(b if hit in b else a for a, b in zip(A, B) if not a.startswith("  | paint_views(")), encoding="utf-8")
    return a, subprocess.run([str(S / f"oldbin/sculpta{EXE}"), "eval", "--no-strict", "--out", "model.glb", "model.sculpta"], cwd=o, capture_output=True, stdin=subprocess.DEVNULL, timeout=300).returncode
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(go, [(c, w) for c in ("woman", "bhasuraka") for w in ("bones", "caps")]): print(*r)
