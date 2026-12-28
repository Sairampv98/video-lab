"""Render the example frame of all eight movements for some versions with astra-hand's hand.py, and time each frame.
Usage: python -I hand_frames.py ASTRA_DIR OUT_DIR WIDTH VERSION... -> OUT_DIR/times.csv"""
import subprocess, sys, time
from pathlib import Path
astra, out, width, versions = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4:]
ACT = {"wave": 19, "rps": 30, "snap": 13, "squeeze": 44, "flip": 30, "roll": 19, "pen": 70, "walk": 42}
out.mkdir(parents=True, exist_ok=True)
rows = ["version,action,frame,width,seconds"]
for v in versions:
    subprocess.run([sys.executable, "-I", str(astra / "hand.py"), "render", v, "wave", "0", "--width", "160", "--out", str(out / "warm"), "--force"], check=True)
    for a, f in ACT.items():
        t = time.time()
        subprocess.run([sys.executable, "-I", str(astra / "hand.py"), "render", v, a, str(f), "--width", width, "--out", str(out), "--force"], check=True,
                       stdout=subprocess.DEVNULL)
        rows.append(f"{v},{a},{f},{width},{time.time() - t:.2f}")
        print(rows[-1], flush=True)
(out / "times.csv").write_text("\n".join(rows) + "\n")
