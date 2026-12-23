#!/usr/bin/env bash
# One command for a cloud machine that may reach little more than GitHub (Ubuntu 24.04, 4 CPUs, 16 GB, no GPU):
#   bash studio/tools/linux/cloud.sh        then, in every new shell:  . ~/video-lab-linux/env.sh
# It fetches our release files, installs the tools, the CC0 clips, Rust with the crates, and the pictures for sheet3d.
# Needs github.com and its release files; apt's Ubuntu servers for the system libraries. No Hugging Face, PyPI, npm or crates.io.
# Run it again after a failure: what is there and has the right sha256 is not fetched twice.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; REPO="$(cd "$HERE/../../.." && pwd)"
export VL_ROOT="${VL_ROOT:-$HOME/video-lab-linux}"; REL="$VL_ROOT/release"; mkdir -p "$REL"
SITE=https://github.com/Sairampv98/video-lab/releases/download
get() {   # get TAG FILE SHA256
  [[ -s "$REL/$2" ]] && echo "$3  $REL/$2" | sha256sum -c --quiet 2>/dev/null && return 0
  curl -fsSL --retry 4 -o "$REL/$2.part" "$SITE/$1/$2" && echo "$3  $REL/$2.part" | sha256sum -c --quiet && mv "$REL/$2.part" "$REL/$2" \
    || { echo "BLOCKED or damaged: $SITE/$1/$2" >&2; return 1; }
}
bad=(); L=toolchain-linux-2026-12-19; K=cloud-kit-2026-12-23
get $L SHA256SUMS.txt 377098466df7ef50e2412ed5b8b0d3db168ea96b35a4f5a161d24e653304cf6a &
get $L toolchain_manifest_linux.json 1d1fe63a6a2b5297971d303db17e532041de62fbf00bbbfa9d66ebfbd50c1678 &
get $L video-lab-linux-release-part1.zip 70fb420afa42849b506e22fb5e24ae8bcd51dcc225caaede28a995d8daad0fda &
get $L video-lab-linux-release-part2.zip 5db8fc375635576384e14ae01724bd7e9339481f1624fc0336aaf316bca18074 &
get $L video-lab-linux-release-part3.zip 4f24edd7b7d5dcbb4bb960ab0946002d208aa4ae0c29e787d91800240c4ec134 &
get $K vl-rust-linux.tar.xz 95dc011e76b1ad8ba94e534b777b238e0b811983c0be3cdfc011b7f049c5d168 & wait
VL_BUNDLE="$REL" bash "$HERE/setup_linux.sh" || bad+=("setup_linux.sh stopped: read its last lines")
git -C "$REPO" update-index --skip-worktree studio/studio.linux.env      # this machine's paths, never to be committed
[[ -d "$VL_ROOT/vl-rust" ]] || tar -xJf "$REL/vl-rust-linux.tar.xz" -C "$VL_ROOT" || bad+=("Rust: sheet3d cannot be rebuilt")
cat > "$VL_ROOT/env.sh" <<X
export STUDIO_ENV="$REPO/studio/studio.linux.env" GODOT_BIN="$VL_ROOT/bin/godot-bin" VL_ROOT="$VL_ROOT" PYTHONUTF8=1
export PATH="$VL_ROOT/venvs/main/bin:$VL_ROOT/bin:\$PATH" PY="$VL_ROOT/venvs/main/bin/python"
export MESH2MOTION_CLIPS="$REPO/dl/anim/cc0_clips" SHEET3D_RUST="$VL_ROOT/vl-rust"
X
. "$VL_ROOT/env.sh"
"$PY" "$REPO/studio/tools/get_clips.py" || bad+=("the CC0 clips are not complete")
[[ -d "$REPO/../video-lab-pictures" ]] || GIT_TERMINAL_PROMPT=0 git clone -q https://github.com/Sairampv98/video-lab-pictures.git "$REPO/../video-lab-pictures" \
  || bad+=("video-lab-pictures cannot be read: only the sheet3d faults need it")
if [[ -d "$REPO/../video-lab-pictures" ]]; then bash "$REPO/sheet3d/devtools/setup.sh" || bad+=("sheet3d/devtools/setup.sh is not ready"); fi
for b in "${bad[@]}"; do echo "NOT READY $b"; done
[[ ${#bad[@]} == 0 ]] && echo "READY. In every new shell: . $VL_ROOT/env.sh"
exit ${#bad[@]}
