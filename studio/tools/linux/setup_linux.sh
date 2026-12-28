#!/usr/bin/env bash
# Set up video-lab's studio on Ubuntu 24.04 (x86_64), CPU only, with the same pins as the Windows toolchain.
#
#   bash studio/tools/linux/setup_linux.sh                # everything under ~/video-lab-linux
#   VL_ROOT=/data/vl bash studio/tools/linux/setup_linux.sh
#   VL_BUNDLE=/path/to/release/files bash ...             # use the Linux release (its three zips, or the files unpacked)
#   VL_STABLE_AUDIO=1 bash ...                             # also fetch the Stable Audio models (2.8 GB) from the toolchain release
#
# Every download is checked against the sha256 below before it is used. A file in $VL_BUNDLE with the same name is
# used first (the Linux release ships these exact files), so a later upstream change cannot alter the setup.
# Needs sudo once, for the apt packages. Writes studio/studio.linux.env; then:
#   export STUDIO_ENV=$PWD/studio/studio.linux.env PATH=$VL_ROOT/bin:$PATH
set -euo pipefail

STUDIO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ROOT="${VL_ROOT:-$HOME/video-lab-linux}"
BUNDLE="${VL_BUNDLE:-}"
mkdir -p "$ROOT"/{bin,dl,tools,venvs,out/models/kokoro}
# Without VL_BUNDLE our own release is fetched (1.2 GB): the programs' own pages can change a file, as ffmpeg's "latest" build did.
# VL_BUNDLE=none takes every file from those pages instead.
if [[ -z "$BUNDLE" ]]; then
  BUNDLE="$ROOT/release"; mkdir -p "$BUNDLE"
  while read -r sha name; do
    f="$BUNDLE/$name"
    if ! echo "$sha  $f" | sha256sum -c --status - 2>/dev/null; then
      curl -fL --retry 5 -sS -o "$f" "https://github.com/Sairampv98/video-lab/releases/download/toolchain-linux-2026-12-19/$name" \
        && echo "$sha  $f" | sha256sum -c --status - || { echo "could not fetch $name from our release; start again, or use VL_BUNDLE" >&2; exit 1; }
    fi
    echo "ok $name"
  done <<'PARTS'
70fb420afa42849b506e22fb5e24ae8bcd51dcc225caaede28a995d8daad0fda video-lab-linux-release-part1.zip
5db8fc375635576384e14ae01724bd7e9339481f1624fc0336aaf316bca18074 video-lab-linux-release-part2.zip
4f24edd7b7d5dcbb4bb960ab0946002d208aa4ae0c29e787d91800240c4ec134 video-lab-linux-release-part3.zip
PARTS
elif [[ "$BUNDLE" == none ]]; then BUNDLE=""; fi
# The published release (toolchain-linux-2026-12-19) ships its files inside three zips: unpack them first.
if [[ -n "$BUNDLE" ]] && compgen -G "$BUNDLE/video-lab-linux-release-part*.zip" >/dev/null; then
  mkdir -p "$ROOT/bundle"
  for z in "$BUNDLE"/video-lab-linux-release-part*.zip; do unzip -o -q "$z" -d "$ROOT/bundle"; done
  ( cd "$ROOT/bundle" && sha256sum -c --quiet SHA256SUMS.txt ) || { echo "release files do not match SHA256SUMS.txt" >&2; exit 1; }
  BUNDLE="$ROOT/bundle"
fi
log() { printf '\n== %s\n' "$*"; }

fetch() {  # fetch NAME URL SHA256 -> $ROOT/dl/NAME, checked
  local name="$1" url="$2" sha="$3" dst="$ROOT/dl/$1"
  if [[ -n "$BUNDLE" && -f "$BUNDLE/$name" ]]; then cp -f "$BUNDLE/$name" "$dst"
  elif [[ ! -f "$dst" ]]; then curl -fsSL -o "$dst.part" "$url" && mv "$dst.part" "$dst"; fi
  echo "$sha  $dst" | sha256sum -c - >/dev/null || { echo "sha256 mismatch for $name: refusing to use it" >&2; exit 1; }
  echo "ok $name"
}

log "apt packages (software Vulkan, a virtual screen for Godot, cairo/pango for Manim, libraries Chrome and melt need on a server)"
SUDO=sudo; [[ $(id -u) == 0 ]] && SUDO=
WARNED=(); warn() { WARNED+=("$*"); echo "WARN $*" >&2; }      # said again at the end
$SUDO apt-get update -qq || warn "apt-get update failed; the packages come from the lists that are there"
$SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq mesa-vulkan-drivers libvulkan1 vulkan-tools xvfb \
  libcairo2-dev libpango1.0-dev pkg-config curl unzip xz-utils git python3-venv \
  libnss3 libnspr4 libatk1.0-0t64 libatk-bridge2.0-0t64 libatspi2.0-0t64 libcups2t64 libasound2t64 \
  libxcomposite1 libxdamage1 libxfixes3 libxi6 libegl1 \
  libxcursor1 libxinerama1 libxi6 libxrandr2 libxkbcommon0 libwayland-egl1 libwayland-cursor0 libopengl0 libva2 libva-drm2 libva-x11-2 libgdk-pixbuf-2.0-0 libjack-jackd2-0 \
  || warn "some apt packages are missing: Godot, Chrome or melt may not start"

log "Node 24.22.1"
fetch node-v24.22.1-linux-x64.tar.xz https://nodejs.org/dist/v24.22.1/node-v24.22.1-linux-x64.tar.xz \
  6c172a9ab6718f7b801fb5a7bd486af2ee5e32758086a04b84fcce2aa77095e6
tar -xf "$ROOT/dl/node-v24.22.1-linux-x64.tar.xz" -C "$ROOT/tools"
for x in node npm npx; do ln -sf "$ROOT/tools/node-v24.22.1-linux-x64/bin/$x" "$ROOT/bin/$x"; done

log "Godot 4.8 stable (official build)"
fetch Godot_v4.8-stable_linux.x86_64.zip \
  https://github.com/godotengine/godot-builds/releases/download/4.8-stable/Godot_v4.8-stable_linux.x86_64.zip \
  df6cc1aa1dab73ae61bfe9607a4cbcd8e9d8312f1c2792bc7234c2c3bb3b8893
unzip -o -q "$ROOT/dl/Godot_v4.8-stable_linux.x86_64.zip" -d "$ROOT/tools"
ln -sf "$ROOT/tools/Godot_v4.8-stable_linux.x86_64" "$ROOT/bin/godot-bin"

log "Shotcut 26.11.15 + melt 7.43 (AppImage, unpacked)"
fetch shotcut-linux-x86_64-26.11.15.AppImage \
  https://github.com/mltframework/shotcut/releases/download/v26.11.15/shotcut-linux-x86_64-26.11.15.AppImage \
  5e2324f32eafc72de0cbd5f1882c54b058ec94efd6973e3f197b844ca4311c4a
( cd "$ROOT/tools" && rm -rf squashfs-root shotcut-26.11.15 && chmod +x "$ROOT/dl/shotcut-linux-x86_64-26.11.15.AppImage" \
  && "$ROOT/dl/shotcut-linux-x86_64-26.11.15.AppImage" --appimage-extract >/dev/null && mv squashfs-root shotcut-26.11.15 )
SC="$ROOT/tools/shotcut-26.11.15/usr/bin"
printf '#!/bin/sh\nexport LD_LIBRARY_PATH=%s/../lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}\nexec %s/melt "$@"\n' "$SC" "$SC" > "$ROOT/bin/melt"
chmod +x "$ROOT/bin/melt"

log "ffmpeg 9.1 GPL static (BtbN). Shotcut's bundled ffmpeg 9.0.2 has no libass, so captions need this build"
fetch ffmpeg-n9.1-latest-linux64-gpl-9.1.tar.xz \
  https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-n9.1-latest-linux64-gpl-9.1.tar.xz \
  a1097ff783206ef68ba7870c73831bbf8c266484d575247d44b2739a9c6bab00
tar -xf "$ROOT/dl/ffmpeg-n9.1-latest-linux64-gpl-9.1.tar.xz" -C "$ROOT/tools"
for x in ffmpeg ffprobe; do ln -sf "$ROOT/tools/ffmpeg-n9.1-latest-linux64-gpl-9.1/bin/$x" "$ROOT/bin/$x"; done

log "EffectCraft 0.26.0 (the vfx step: tools/vfx.py drives effectcraft-cli; MIT OR Apache-2.0)"
fetch effectcraft-0.26.0-linux-x86_64.tar.gz \
  https://github.com/storytold/effectcraft/releases/download/v0.26.0/effectcraft-0.26.0-linux-x86_64.tar.gz \
  d176035efd5abb0a8b55e387504aa9cf71d00b4fbd562d20f68fadf6fec73757
tar -xzf "$ROOT/dl/effectcraft-0.26.0-linux-x86_64.tar.gz" -C "$ROOT/tools"
ln -sf "$ROOT/tools/effectcraft-0.26.0-linux-x86_64/bin/effectcraft-cli" "$ROOT/bin/effectcraft-cli"
ln -sf "$ROOT/tools/effectcraft-0.26.0-linux-x86_64/bin/effectcraft" "$ROOT/bin/effectcraft"

log "Chrome for Testing 159.0.8154.6 (puppeteer-core drives it; always downloaded from Google, not in the release)"
CFT=https://storage.googleapis.com/chrome-for-testing-public/159.0.8154.6/linux64
# On a machine that may not reach Google's storage: a Chrome or Chromium that is already there does the same work.
if ( fetch chrome-linux64.zip "$CFT/chrome-linux64.zip" 370601106c1b5619aae5f06f7a3fdc60836486135934779461e2a208d777f596 ); then
  unzip -o -q "$ROOT/dl/chrome-linux64.zip" -d "$ROOT/tools/chrome-159"
  ln -sf "$ROOT/tools/chrome-159/chrome-linux64/chrome" "$ROOT/bin/chrome"
else
  OTHER="${VL_CHROME:-$(command -v google-chrome || command -v chromium || ls -d "$HOME"/.cache/ms-playwright/chromium-*/chrome-linux*/chrome /opt/pw-browsers/chromium-*/chrome-linux*/chrome 2>/dev/null | tail -1 || true)}"
  UC=ungoogled-chromium-159.0.8154.112-1-x86_64_linux            # Chromium of the same version line, from GitHub (BSD)
  if [[ -z "$OTHER" ]] && ( fetch $UC.tar.xz https://github.com/ungoogled-software/ungoogled-chromium-portablelinux/releases/download/159.0.8154.112-1/$UC.tar.xz \
      d80a20197637712e6d93d28803e7dc24fff72e567571284d6c6c5a5f3bceff1c ); then
    tar -xJf "$ROOT/dl/$UC.tar.xz" -C "$ROOT/tools"; OTHER="$ROOT/tools/$UC/chrome"
  fi
  if [[ -n "$OTHER" && -x "$OTHER" ]]; then ln -sf "$OTHER" "$ROOT/bin/chrome"; warn "Chrome 159 could not be fetched; $OTHER is used, so pictures of pages can differ a little"
  else warn "no Chrome: page scenes, the review desk's tests and model_views.mjs do not work. Set VL_CHROME to a Chrome or Chromium and run this again"; fi
fi

log "Python 3.12 and the three pinned venvs (main, manim, moviepy)"
# From the Linux release: uv, a standalone CPython 3.12.13 and every pinned wheel, so this step works offline.
if [[ -n "$BUNDLE" && -f "$BUNDLE/vl-linux-uv-0.11.32.tar.gz" ]]; then
  tar -xzf "$BUNDLE/vl-linux-uv-0.11.32.tar.gz" -C "$ROOT/bin"
fi
export PATH="$ROOT/bin:$HOME/.local/bin:$PATH"
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
PYBIN=3.12
if [[ -n "$BUNDLE" && -f "$BUNDLE/vl-linux-python-3.12.13.tar.xz" ]]; then
  tar -xJf "$BUNDLE/vl-linux-python-3.12.13.tar.xz" -C "$ROOT/tools"
  PYBIN="$ROOT/tools/cpython-3.12.13-linux-x86_64-gnu/bin/python3.12"
else
  uv python install 3.12
fi
WHEELS=()
if [[ -n "$BUNDLE" && -f "$BUNDLE/vl-linux-wheels-py312.tar" ]]; then
  mkdir -p "$ROOT/wheels" && tar -xf "$BUNDLE/vl-linux-wheels-py312.tar" -C "$ROOT/wheels"
  WHEELS=(--offline --no-index --find-links "$ROOT/wheels")
fi
for v in main manim moviepy; do
  uv venv -q --allow-existing -p "$PYBIN" "$ROOT/venvs/$v"
  uv pip install -q "${WHEELS[@]}" -p "$ROOT/venvs/$v/bin/python" -r "$STUDIO/pins/requirements-venv-$v.lock.txt"
done

log "npm packages (scripts not run)"
if [[ -n "$BUNDLE" && -f "$BUNDLE/vl-linux-node-modules.tar.gz" ]]; then
  tar -xzf "$BUNDLE/vl-linux-node-modules.tar.gz" -C "$STUDIO"
else
  ( cd "$STUDIO" && PATH="$ROOT/bin:$PATH" npm ci --ignore-scripts --no-audit --no-fund )
fi

if [[ "${VL_STABLE_AUDIO:-0}" == "1" ]]; then
  log "Stable Audio 3 Small music + SFX (ONNX, the same files as the Windows toolchain release; 2.8 GB)"
  TR=https://github.com/Sairampv98/video-lab/releases/download/toolchain-2026-12-19
  fetch vl-models-stable-audio-music.zip "$TR/vl-models-stable-audio-music.zip" 99a42521b56c7018329d267ac267f39270006f78ce6d14ec3c6365b4fa738805
  fetch vl-models-stable-audio-sfx.zip "$TR/vl-models-stable-audio-sfx.zip" 657c4707862cfc2ff8df942253767690f55312e3c7db65fd2aeaf1c2f2c0efe1
  for k in music sfx; do                       # unpack to the folder names studio.linux.env uses (below)
    rm -rf "$ROOT/out/models/sa_tmp" "$ROOT/out/models/stable-audio-3-small-$k"
    mkdir -p "$ROOT/out/models/sa_tmp"
    unzip -o -q "$ROOT/dl/vl-models-stable-audio-$k.zip" -d "$ROOT/out/models/sa_tmp"
    mv "$ROOT/out/models/sa_tmp/"*/ "$ROOT/out/models/stable-audio-3-small-$k"
    rm -rf "$ROOT/out/models/sa_tmp" "$ROOT/out/models/stable-audio-3-small-$k/fp16/__pycache__"   # no compiled files from a download
  done
fi

log "Kokoro-82M ONNX model and voices"
KR=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
fetch kokoro-v1.0.onnx "$KR/kokoro-v1.0.onnx" 7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5
fetch voices-v1.0.bin "$KR/voices-v1.0.bin" bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d
cp -f "$ROOT/dl/kokoro-v1.0.onnx" "$ROOT/dl/voices-v1.0.bin" "$ROOT/out/models/kokoro/"

log "studio.linux.env"
cat > "$STUDIO/studio.linux.env" <<EOF
# Written by tools/linux/setup_linux.sh. Use it with: export STUDIO_ENV=$STUDIO/studio.linux.env
# No keys, passwords or tokens belong here.
STUDIO_OUT=$ROOT/out
CHROME_PATH=$ROOT/bin/chrome
BASH_PATH=/bin/bash
VENV_BIN=$ROOT/venvs/main/bin
BLENDER=blender
KOKORO_DIR=$ROOT/out/models/kokoro
SA_MUSIC_DIR=$ROOT/out/models/stable-audio-3-small-music/fp16
SA_SFX_DIR=$ROOT/out/models/stable-audio-3-small-sfx/fp16
GODOT=$STUDIO/tools/linux/godot-xvfb.sh
NATRON_RENDERER=NatronRenderer
SHOTCUT=$SC/shotcut
MELT=$ROOT/bin/melt
CHARACTER_TEST_DIR=$ROOT/out/character-test
MANIM_PY=$ROOT/venvs/manim/bin/python
FFMPEG=$ROOT/bin/ffmpeg
FFPROBE=$ROOT/bin/ffprobe
EFFECTCRAFT_CLI=$ROOT/bin/effectcraft-cli

# Review desk (tools/review_desk.py): the programs its Edit buttons open (unset = not set up).
EFFECTCRAFT=$ROOT/bin/effectcraft
EOF
# Optional extras from docs/GET_EVERYTHING.md section 3: written only when they are set or already installed.
BPY="${BLENDER_PY:-$ROOT/venvs/bpy/bin/python}"
if [[ -x "$BPY" ]]; then echo "BLENDER_PY=$BPY" >> "$STUDIO/studio.linux.env"; fi
FCC="${FILMCRAFT_CLI:-$ROOT/tools/filmcraft/target/release/filmcraft-cli}"
if [[ -x "$FCC" ]]; then echo "FILMCRAFT_CLI=$FCC" >> "$STUDIO/studio.linux.env"; fi
if command -v audacity >/dev/null 2>&1; then echo "AUDACITY=$(command -v audacity)" >> "$STUDIO/studio.linux.env"; fi

# start-video-lab.sh finds the setup through this file (cloud.sh writes a longer one over it)
cat > "$ROOT/env.sh" <<EOF
export STUDIO_ENV="$STUDIO/studio.linux.env" GODOT_BIN="$ROOT/bin/godot-bin" VL_ROOT="$ROOT" PYTHONUTF8=1
export PATH="$ROOT/venvs/main/bin:$ROOT/bin:\$PATH" PY="$ROOT/venvs/main/bin/python"
EOF
git -C "$STUDIO" update-index --skip-worktree studio.linux.env 2>/dev/null || true      # this machine's paths, never to be committed

for w in "${WARNED[@]}"; do echo "WARN $w"; done
log "done. Next:"
cat <<EOF
  export STUDIO_ENV=$STUDIO/studio.linux.env PATH=$ROOT/bin:\$PATH GODOT_BIN=$ROOT/bin/godot-bin
  cd $STUDIO && $ROOT/venvs/main/bin/python tests/run_all.py
  Stable Audio models: rerun with VL_STABLE_AUDIO=1 (2.8 GB from the toolchain release), or run the
  samples with VL_NO_MUSIC=1 for narration-only mixes.
EOF
