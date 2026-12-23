# setup.sh [PICTURES_REPO] : gets a fresh clone ready for the tools here, on Linux or in Git Bash on Windows. Safe to run again.
# PICTURES_REPO: a clone of the private repo video-lab-pictures (default: beside this repo). Nothing that exists is overwritten.
# The studio itself (Python packages, node, a browser) comes first: docs/GET_EVERYTHING.md, sections 6 and 7.
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"; bad=0; miss() { echo "MISSING $1"; bad=1; }
P="$(up "${1:-$REPO/../video-lab-pictures}")"
if [ -d "$P/studio" ] && [ -d "$P/dl" ]; then cp -rn "$P/studio" "$P/dl" "$REPO/"; echo "pictures ok"; else miss "pictures: clone the private repo video-lab-pictures to $P"; fi
for b in newbin oldbin; do mkdir -p "$S/$b"; cp -n "$REPO"/sheet3d/bin/$OS/* "$S/$b/" 2>/dev/null; done
[ -d "$S/sculpta-src" ] || { mkdir -p "$S/sculpta-src" && tar xzf "$REPO/sheet3d/engine-source/sculpta-src.tar.gz" -C "$S/sculpta-src"; }; echo "engine source ok"
C="$(sed -n 's/^sculpta upstream commit: *//p' "$REPO/sheet3d/engine-patches/BASE_COMMITS.txt" | tr -d '\r')"; U="$S/upstream/sculpta"
if [ ! -d "$U/.git" ]; then mkdir -p "$S/upstream"; git clone -q -c core.autocrlf=false https://github.com/klmz/sculpta "$U" && git -C "$U" checkout -q "$C" || miss "Sculpta at $C in $U (only pack_engine.sh needs it)"; fi
PY="${PYTHON:-}"; for q in "$REPO/.venv/Scripts/python.exe" "$REPO/.venv/bin/python" "${VL_ROOT:-$HOME/video-lab-linux}/venvs/main/bin/python"; do [ -n "$PY" ] || [ ! -x "$q" ] || PY="$q"; done
[ -n "$PY" ] && "$PY" -c "import numpy, scipy, PIL" 2>/dev/null && echo "python ok: $PY" || miss "Python with numpy, scipy and pillow (set PYTHON)"
(cd "$REPO/studio" && node -e "require('puppeteer-core'); require.resolve('three')" 2>/dev/null) && echo "node packages ok" || miss "node packages: npm ci in studio/"
{ command -v cargo || [ -x "$(up "${SHEET3D_RUST:-D:/video-studio-out/tools/rust}")/cargo/bin/cargo$EXE" ]; } >/dev/null 2>&1 && echo "rust ok" || miss "Rust (only mk.sh needs it)"
[ $bad = 0 ] && echo "ready" || { echo "not ready: see MISSING above"; exit 1; }
