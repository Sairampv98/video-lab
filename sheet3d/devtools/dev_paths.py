"""Where things are. The programs and pictures these tools make go to WORK, which is not in git (dl/ is ignored).
SHEET3D_WORK and SHEET3D_ANIMATOR set other folders."""
import os, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]; STUDIO = REPO / "studio"; PY = sys.executable
WORK = Path(os.environ.get("SHEET3D_WORK", REPO / "dl/sheet3d_tests/tools"))
ANIMATOR = Path(os.environ.get("SHEET3D_ANIMATOR", REPO / "dl/sheet3d_tests/animator"))          # the lion's and the hare's pictures
EXE = ".exe" if os.name == "nt" else ""
