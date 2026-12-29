#!/usr/bin/env bash
# One command after a git clone of video-lab, to repeat the face and hand research of 28 December 2026 (REPORT.md in this folder):
#   bash docs/research/2026-12-28-face-hand/setup_research.sh [--from FOLDER]     then:  . ~/video-lab-research/env.sh
# --from FOLDER: the five zip files are already on this computer (for example downloaded from the release by hand); they are checked the same way.
# Linux x86-64 or WSL, Python 3.12, git, g++ (C++20), ffmpeg, and Ubuntu's libgles2 (MediaPipe needs it: sudo apt install libgles2 ffmpeg g++).
# It does not change video-lab's own setup. Everything goes to $VL_RESEARCH (default ~/video-lab-research) and the face skill's cache
# ($FACE3D_CACHE, default ~/.cache/face-3d).
#
# Where each part comes from (sha256 checked):
#   release research-face-hand-2026-12-28 of github.com/Sairampv98/video-lab-pictures:
#     wheels-face3d-cp312-linux.zip, wheels-gnm-cp312-linux.zip   pinned Python packages (requirements-*.txt here), permissive licences
#     models-face-hand.zip    MediaPipe Face Landmarker and selfie segmenter (Apache-2.0), ICT-FaceKit light head as ict.npz (MIT),
#                             Google GNM head, OpenXR head and landmark model v4 (Apache-2.0); licence texts inside
#     code-face-hand.zip      the three repos at the tested commits (MIT, MIT, Apache-2.0), used only when GitHub cannot be cloned
#     films-gnm-testhead.zip  our two test films of the made-up GNM head and its truth (saves 46 minutes of rendering)
#   pypi.org, because their wheels carry LGPL or GPL libraries that we do not pass on ourselves:
#     opencv-contrib-python and opencv-python 5.1.0.95 (FFmpeg inside), pillow-heif 1.9.0 (libheif, x265 inside)
#   github.com: face-3d-skill f2d8aeb, astra-hand 7be9bec, google/GNM 69a73d4 (git clone at that commit)
# Run it again after a failure: what is there and fits is not fetched twice.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
R="${VL_RESEARCH:-$HOME/video-lab-research}"; C="${FACE3D_CACHE:-$HOME/.cache/face-3d}"
TAG=research-face-hand-2026-12-28
SITE=https://github.com/Sairampv98/video-lab-pictures/releases/download/$TAG
PY="${PYTHON312:-$(command -v python3.12 || true)}"
mkdir -p "$R/bundle" "$C"; bad=()
need() { command -v "$1" >/dev/null || bad+=("$1 is missing: $2"); }
need git "sudo apt install git"; need g++ "sudo apt install g++"; need ffmpeg "sudo apt install ffmpeg"
[[ -n "$PY" ]] || bad+=("Python 3.12 is missing: sudo apt install python3.12 python3.12-venv (or set PYTHON312)")
ldconfig -p 2>/dev/null | grep -q libGLESv2.so.2 || bad+=("libGLESv2 is missing (MediaPipe needs it): sudo apt install libgles2")
if ((${#bad[@]})); then printf 'NOT READY %s\n' "${bad[@]}"; exit 1; fi

FROM=""; [[ "${1:-}" == --from ]] && FROM="$(cd "$2" && pwd)"
get() {   # get FILE: from --from FOLDER or the release into $R/bundle, checked against SHA256SUMS
  local want; want=$(grep " $1\$" "$HERE/SHA256SUMS" | cut -d' ' -f1)
  [[ -n "$FROM" && -s "$FROM/$1" && ! -s "$R/bundle/$1" ]] && cp "$FROM/$1" "$R/bundle/$1"
  [[ -s "$R/bundle/$1" ]] && echo "$want  $R/bundle/$1" | sha256sum -c --quiet 2>/dev/null && return 0
  curl -fsSL --retry 4 -o "$R/bundle/$1.part" "$SITE/$1" && echo "$want  $R/bundle/$1.part" | sha256sum -c --quiet \
    && mv "$R/bundle/$1.part" "$R/bundle/$1" || { echo "BLOCKED or damaged: $SITE/$1" >&2; return 1; }
}
for f in wheels-face3d-cp312-linux.zip wheels-gnm-cp312-linux.zip models-face-hand.zip code-face-hand.zip films-gnm-testhead.zip; do
  get "$f" || bad+=("$f could not be fetched")
done
for f in "$R"/bundle/*.zip; do [[ -d "${f%.zip}" ]] || (cd "$R/bundle" && unzip -q -o "$f" -d "${f%.zip}"); done

clone() {   # clone URL DIR COMMIT, or unpack the copy from code-face-hand.zip
  local url=$1 dir=$2 commit=$3 name; name=$(basename "$dir")
  if [[ "$(git -C "$dir" rev-parse HEAD 2>/dev/null)" == "$commit"* ]]; then return 0; fi
  rm -rf "$dir.part"
  if git clone -q "$url" "$dir.part" && git -C "$dir.part" checkout -q --detach "$commit"; then mv "$dir.part" "$dir"; return 0; fi
  rm -rf "$dir.part"; local z; z=$(ls "$R"/bundle/code-face-hand/"$name"-*.zip 2>/dev/null | head -1)
  [[ -n "$z" ]] && unzip -q -o "$z" -d "$(dirname "$dir")" && echo "$name: GitHub could not be cloned, the copy of the release is used" && return 0
  bad+=("$name could not be cloned"); return 1
}
clone https://github.com/f/face-3d-skill.git "$R/face-3d-skill" f2d8aeb45880bd6db8da3d07c8a6f8607aa48f6a
clone https://github.com/petergpt/astra-hand.git "$R/astra-hand" 7be9becab8ea78a50ce5594f9100606ff50e9790
clone https://github.com/google/GNM.git "$R/GNM" 69a73d4e70c0daacdb2af9e71cc8e52260868781

venv() {   # venv DIR WHEELS REQUIREMENTS EXTRA...: the full pinned list, from the bundle; EXTRA (LGPL/GPL inside) from PyPI; no other packages
  local d=$1 w=$2 req=$3; shift 3
  [[ -x "$d/bin/python" ]] || "$PY" -m venv "$d" || { bad+=("venv $d"); return 1; }
  [[ $# == 0 ]] || "$d/bin/python" -m pip install -q --disable-pip-version-check --no-deps "$@" || bad+=("from pypi.org into $d: $*")
  "$d/bin/python" -m pip install -q --disable-pip-version-check --no-deps --no-index --find-links "$w" -r <(grep -v '^opencv' "$req") \
    || { bad+=("packages from the bundle into $d"); return 1; }
}
venv "$C/venv" "$R/bundle/wheels-face3d-cp312-linux" "$HERE/requirements-face3d.txt" opencv-contrib-python==5.1.0.95 pillow-heif==1.9.0
venv "$R/gnm-venv" "$R/bundle/wheels-gnm-cp312-linux" "$HERE/requirements-gnm.txt" opencv-python==5.1.0.95

M="$R/bundle/models-face-hand"
mkdir -p "$R/gnm-cache" && cp -rn "$M/gnm/v4_0" "$M/gnm/prediction" "$R/gnm-cache/" 2>/dev/null
# the skill's own set-up, offline: it finds the venv made above, copies the models from the bundle and builds its small rasteriser
FACE3D_CACHE="$C" python3 -I "$R/face-3d-skill/scripts/face3d.py" setup --yes --from "$M/face3d" | tail -3 || bad+=("face3d.py setup")
(cd "$R/astra-hand" && python3 -I hand.py check --version 1 | tail -2) || bad+=("astra-hand version 1 does not build")

cat > "$R/env.sh" <<X
export VL_RESEARCH="$R" FACE3D="$R/face-3d-skill" FACE3D_CACHE="$C" ASTRA="$R/astra-hand"
export GNM_CACHE_DIR="$R/gnm-cache" GNM_PY="$R/gnm-venv/bin/python" GNM_SRC="$R/GNM" FILMS="$R/bundle/films-gnm-testhead"
X
for b in "${bad[@]}"; do echo "NOT READY $b"; done
[[ ${#bad[@]} == 0 ]] && echo "READY. Then: . $R/env.sh ; bash $HERE/run_research.sh"
exit ${#bad[@]}
