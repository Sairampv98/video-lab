"""Generate astra-hand's viewer geometry for one version with its own tools/browser/geometry.py and compile our driver natively.
Usage: python -I hand_build.py ASTRA_DIR WORK_DIR VERSION -> WORK_DIR/driver-vN"""
import importlib.util, subprocess, sys, time
from pathlib import Path
astra, work, v = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), int(sys.argv[3])
# astra-hand's own generator, loaded from the clone named on the command line (not a package; video-lab does not need it)
spec = importlib.util.spec_from_file_location("astra_geometry", astra / "tools" / "browser" / "geometry.py")
geometry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(geometry)
work.mkdir(parents=True, exist_ok=True)
gen = work / f"geometry-{v}.cpp"
gen.write_text(geometry.source(astra / "versions" / f"{v:02}", v))
t = time.time()
subprocess.run(["g++", "-std=c++20", "-O3", "-w", f'-DGEN="{gen}"', f"-I{astra / 'versions' / f'{v:02}'}", f"-I{astra / 'tools' / 'browser'}",
                str(Path(__file__).with_name("hand_driver.cpp")), "-o", str(work / f"driver-v{v}")], check=True)
print(f"driver-v{v} built in {time.time() - t:.0f} s")
