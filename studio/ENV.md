# ENV: what is installed, where, and how to check it

Code and small files: `C:\Users\user\work\video-lab\studio\` (this folder). Frames, renders, caches, models and
downloaded tools: `D:\video-studio-out\`. Machine paths live in `studio.env` (no secrets in it); every script reads
paths from an environment variable first, then `studio.env`, then a portable default (`tools/paths.py`, `tools/paths.mjs`).

## studio.env keys

| Key | This laptop | Used by |
|---|---|---|
| STUDIO_OUT | D:/video-studio-out | every render (served to Chrome as /out/) |
| CHROME_PATH | C:/Program Files/Google/Chrome/Application/chrome.exe | tools/capture.mjs, guide PDFs |
| BASH_PATH | C:/Program Files/Git/bin/bash.exe | tools/guide/session.py |
| VENV_BIN | C:/Users/user/work/video-lab/.venv/Scripts | guide scripts, measure |
| BLENDER | C:/Program Files/Blender Foundation/Blender 5.3/blender.exe | models, stills |
| KOKORO_DIR | D:/video-studio-out/models/kokoro | tools/voice.py |
| SA_MUSIC_DIR, SA_SFX_DIR | D:/tins-lms/video-sample/stable-audio-3-small-*/fp16 (read only) | tools/sa_audio.py |
| GODOT | D:/video-studio-out/tools/godot-4.8/Godot_v4.8-stable_win64_console.exe | catalogue/godot/render_shot.py |
| NATRON_RENDERER | D:/video-studio-out/tools/natron-rb2.6/bin/NatronRenderer.exe | catalogue/flagship/comp.py |

On another machine (for example the cloud session) copy `studio.env`, change the paths, or set the same names as
environment variables.

## Versions

| Tool | Version | Licence | Notes |
|---|---|---|---|
| Windows 11 Pro | 10.0.22631 | | AMD Radeon iGPU |
| Node.js / npm | 24.22.1 / 11.19.1 | MIT | |
| Python (venv) | 3.12.10 | PSF | `C:\Users\user\work\video-lab\.venv` |
| ffmpeg | 9.0.2 essentials (gyan.dev) | GPL build, used as a tool | |
| Google Chrome | 159.0.8154.58 | | driven by puppeteer-core; no downloaded browser |
| Blender | 5.3.1 | GPL, tool | |
| Godot | 4.8 stable official (6b1d9928d) | MIT | SHA512 checked; `catalogue/godot/guide/raw/install.txt` |
| MinGW g++ / clang / cmake / ninja | 16.1 / 19.1.7 / 4.3.3 / 1.13.2 | GPL/Apache tools | cpp-motion-guide build |
| Git | 2.56 | GPL, tool | not used inside D:\tins-lms |
| Natron RB-2.6 weekly | 20261212-75d0ad9 | GPL-2.0, tool | sha256 matched the published .sha256; the stable 2.5.0 crashes in `NatronRenderer -t` here |
| Friction | 1.0.0 | GPL-3.0, tool | SHA256 and SHA512 checked; no headless render (GUI only) |

npm packages (`package.json`; installed with `npm install --ignore-scripts`): animejs 5.0.1, motion 15.0.2,
shifty 3.0.9, ola 1.2.2, konva 10.14.0, two.js 0.8.26, lume 0.3.0-alpha.46 (with `classy-solid` 0.4.3 pinned for
`@lume/element` only), lottie-web 5.13.0, gifenc 1.0.3, three 0.187.0, @motion-canvas/core and 2d 3.17.2, react and
react-dom 19.3.1, esbuild 0.28.2, puppeteer-core 26.1.0, d3 7.9.2, roughjs 4.6.6, katex 0.19.1, shiki 4.6.1,
shiki-magic-move 1.4.0, p5 2.4.0, @theatre/core 0.7.2 (Apache-2.0; Theatre Studio, which is AGPL, is not installed),
@fontsource inter, jetbrains-mono, caveat, fraunces (all OFL).

Python venv: kokoro-onnx 0.6.1, onnxruntime 1.32.0, onnx 1.23.2, phonemizer 3.6.0, espeakng-loader 0.2.4 (espeak-ng is
GPL, used as a tool), numpy 2.5.5, scipy 1.18.1, soundfile 0.14.0, pillow 13.0.0, psutil 7.2.2.

Manim venv (`D:\video-studio-out\venvs\manim`, kept apart so its pins do not touch the main venv): manim 0.19.2,
ManimPango 0.7.1, pycairo 1.29.2, numpy 2.5.5.

MoviePy venv (`D:\video-studio-out\venvs\moviepy`, wheels only): moviepy 2.2.1, imageio 2.38.2, imageio-ffmpeg 0.8.2
(its bundled ffmpeg is not used: set `IMAGEIO_FFMPEG_EXE` and `FFMPEG_BINARY` to the system ffmpeg), numpy 2.5.5,
pillow 11.3.0, proglog 0.1.12, decorator 5.3.2, tqdm 4.70.1, python-dotenv 1.2.4.

Fonts in `fonts/`: Inter (OFL) and JetBrains Mono (OFL, converted from the @fontsource WOFF by `tools/woff2sfnt.py`).
DejaVu was removed because it is not OFL (moved to `D:\video-studio-out\retired-fonts`).

## Models

| Model | Where | Licence |
|---|---|---|
| Kokoro 82M ONNX + voices | D:/video-studio-out/models/kokoro | Apache-2.0 |
| Stable Audio 3 small music and SFX, ONNX fp16 | D:/tins-lms/video-sample/... (read only) | Stability AI Community License (credit "Powered by Stability AI") |

## Install from nothing (laptop)

```bash
cd C:/Users/user/work/video-lab/studio
npm install --ignore-scripts                       # read any install script before allowing it
C:/Users/user/work/video-lab/.venv/Scripts/python -m pip install kokoro-onnx soundfile psutil pillow scipy
python -m venv D:/video-studio-out/venvs/manim && D:/video-studio-out/venvs/manim/Scripts/python -m pip install --prefer-binary manim
# Godot: download Godot_v4.8-stable_win64.exe.zip and SHA512-SUMS.txt from the official release, compare, unzip to D:/video-studio-out/tools/godot-4.8
```

## Smoke test (about 1 minute, no heavy step)

```bash
cd C:/Users/user/work/video-lab/studio
PY=C:/Users/user/work/video-lab/.venv/Scripts/python.exe
$PY -I tools/script_build.py scripts/src/ep01.py                                   # script stage: prints 17 scenes, 8:54
$PY -I tools/make_browser_asset.py animejs --name smoke --stills 2                  # browser path: writes catalogue/animejs/smoke.mp4
$PY -I catalogue/godot/render_shot.py --shot hero --look plain --to 24 --label smoke  # Godot path: 24 frames
```

Each command prints a `MEASURE` line with wall time and peak RAM and appends to `catalogue/timings.jsonl`.
Delete `smoke` outputs after the check.

## Round 3 tools (added 2026-12-16)

| Tool | What it does | Command |
|---|---|---|
| `tools/glb/glb_info.py` | size, triangles, meshes, skins and animations of GLB files | `python -I tools/glb/glb_info.py models-hi/*.glb` |
| `tools/serve_static.mjs` | static server on 127.0.0.1 only (Mesh2Motion, the web game, guides); `--compress none|gzip|br` compresses responses on the fly | `node tools/serve_static.mjs DIR --port 8770 [--compress br]` |
| `round3/e01-01/hipoly/build_hipoly.py` | builds the high-poly dictionary, desk and props in Blender (no window) | `blender -b --factory-startup --python round3/e01-01/hipoly/build_hipoly.py -- OUT_DIR` |
| `tools/previz2godot/godot_addon/contact_check.gd` | distance from each hand contact to its target, per frame (shots with a `rig` block) | `godot --headless --path PROJECT --script res://addons/previz2godot/contact_check.gd -- --scene res://shots/ID.tscn --every 12` |
| `round3/anim/make_handoff.py` | builds the hand-animation handoff file `round3/anim/e01-01_anim.blend` | see catalogue/hand-animation/NOTES.md, Part 3 step 3 |
| `tools/anim_preview.py` | the no-LLM preview loop: export from Blender, import, rebuild, bake, render, encode | `python -I tools/anim_preview.py` (or double-click `round3/anim/preview.cmd`) |

Blender GUI captures for guides use a private settings folder so the owner's own Blender settings stay untouched:
`BLENDER_USER_CONFIG=D:/video-studio-out/round3/blender-edit/config`.
