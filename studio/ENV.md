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
| SHOTCUT | D:/video-studio-out/tools/shotcut-26.11.15/Shotcut/shotcut.exe | tools/editor_export.py --open; tools/editor_bridge.py |
| MELT | D:/video-studio-out/tools/shotcut-26.11.15/Shotcut/melt.exe | tests/test_editor_bridge.py (validation and frame render of .mlt projects) |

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
| Shotcut + melt | 26.11.15 portable / melt 7.43.0 | GPL-3.0, tool | `D:/video-studio-out/tools/shotcut-26.11.15/Shotcut/`; zip sha256 `d704c12a…900b0d` matched the published `sha256sums.txt`; opens `.mlt` projects (editor timeline export); melt validates and renders frames headless |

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

## Join and finish tools (added 2026-12-16)

| Tool | What it does | Command |
|---|---|---|
| `tools/validate_scenes.py` | checks a scene list against `schemas/scenes.v1.json` and the rules a schema cannot say | `python -I tools/validate_scenes.py scripts/ep01.scenes.v1.json` |
| `tools/migrate_scenes.py` | free-text transitions to the closed list; writes `*.scenes.v1.json` next to the originals | `python -I tools/migrate_scenes.py scripts/ep0{1,2,3}.scenes.json --table map.md` |
| `tools/plan_timeline.py` | scenes + clip lengths -> `timeline.json` (starts, blend windows, cut times, J and L voice starts, optional BPM lock) | `python -I tools/plan_timeline.py scenes.v1.json --clips clips.json --out timeline.json` |
| `tools/handles.py` | hold a first or last frame to make a clip longer; the frame maths `join.py` uses | `python -I tools/handles.py extend in.mp4 out.mp4 --head 0.5 --tail 0.5` |
| `tools/join.py` | picture track: xfade or numpy blends on the overlap frames only, lossless master | `python -I tools/join.py timeline.json --out joined.mkv` |
| `tools/sfx_cuts.py` | procedural whoosh, riser, boom, impact stems on the cuts (48 kHz) | `python -I tools/sfx_cuts.py timeline.json --out DIR` |
| `tools/mix.py` | voice (J and L cuts) + music + stems, ducked, -14 LUFS / -1 dBTP, two-pass loudnorm | `python -I tools/mix.py --timeline timeline.json --voice-dir DIR --stems a.wav,b.wav --out mix.wav` |
| `tools/grade.py` | numpy grade: tone curve, grade, bloom, split-tone, vignette, grain, chroma, weave, fade; Natron look files work | `python -I tools/grade.py in.mkv look.json out.mkv --lossless` |
| `tools/bench_grade.py` | the numpy grade against Natron: speed, RAM, SSIM, PSNR, Delta E | `python -I tools/bench_grade.py --out D:/video-studio-out/join/bench` |
| `tools/captions.py` | SRT, VTT, ASS (burn-in), chapters, description with credit lines, from the script text and the Kokoro timing JSON | `python -I tools/captions.py --timeline t.json --timing-dir voice --out DIR` |
| `tools/deliver.py` | final encode, 720p copy, contact sheet, manifest with sha256, CMX3600 EDL | `python -I tools/deliver.py --video v.mkv --audio mix.wav --timeline t.json --out-dir DIR --name N` |
| `tools/image_source.py` | the picture source stage; "supplied" images copied, hashed, licence logged (ComfyUI path is an interface only until round 4) | `python -I tools/image_source.py supplied f.png --source "..." --licence CC0` |
| `tests/` | `python -I tests/test_plan_timeline.py`, `test_scenes_and_handles.py`, `test_join_golden.py` (21 transition frames at u = 0.5; `UPDATE_GOLDEN=1` rewrites `golden_u05.json`) | run each file with the venv python |

## Editor timeline tools (added 2026-12-19)

| Tool | What it does | Command |
|---|---|---|
| `tools/editor_export.py` | video-lab composition -> `NAME.editor.json` and Shotcut `NAME.mlt` (MLT XML: V1 scenes, V2 overlay, A1 voice, A2 music, A3 sfx, transitions as `shotcut:markers`); launches Shotcut on the project | `python -I tools/editor_export.py --scenes reel.scenes.v1.json --clips clips.json --out DIR --name reel [--voice-dir D --music F --sfx-dir D] [--no-open]` or `--sample-timeline samples/work/s07/timeline.json` |
| `tools/editor_import.py` | Shotcut-saved `.mlt` -> new `NAME.scenes.v1.json`, `clips.json`, `composition.json`, `import.report.json` (+ `timeline.json` with `--plan`; `--run` renders); context is read from the `shotcut:videolab_project` tractor property | `python -I tools/editor_import.py --project DIR/NAME.mlt --out OUT --plan --validate [--run]` |
| `tools/render_composition.py` | runs the recommended join-and-finish pipeline from `composition.json`: validate, plan, voice, join, sfx_cuts, mix, grade, captions, deliver | `python -I tools/render_composition.py --composition OUT/composition.json --out OUT/render --name NAME` |
| `tools/editor_bridge.py` | library: the `editor_timeline.v1` model, Shotcut/MLT XML writer + reader, compose back to scenes.v1 | imported by the scripts above |
| `tools/mcp/shotcut_mcp.py` | MCP server (stdio JSON-RPC) controlling the Shotcut window: `shotcut_open`, `shotcut_windows`, `shotcut_status`, `shotcut_capture`, `shotcut_activate`, `shotcut_click`, `shotcut_drag`, `shotcut_keys`, `shotcut_save`, `shotcut_close`. Registered as `shotcut` in `C:/Users/user/.cline/data/settings/cline_mcp_settings.json` | run by the MCP client (venv python `-I -B studio/tools/mcp/shotcut_mcp.py`) |
| `tests/test_editor_bridge.py` | 11 tests (17 s): builder, round trip, `shotcut:*` context survival, XML surgery (trim/lift/add/move/delete/marker/music), split, reorder, sample timeline, melt parse + 5-frame render + marker round trip, CLI end to end | `python -I tests/test_editor_bridge.py` |
| `tests/test_shotcut_mcp.py` | 4 tests (0.3 s): protocol handshake, tools/list, call shapes, helpers; with `SHOTCUT_MCP_GUI=1` one live test opens/saves/closes a tiny project in Shotcut through the MCP and translates the Shotcut-saved file back | `python -I tests/test_shotcut_mcp.py` |

Guide: `catalogue/editor-timeline/NOTES.md` (+ `guide/index.html`, `guide/guide.pdf`). Shotcut setup: portable zip from
`github.com/mltframework/shotcut/releases` (v26.11.15) unzipped to `D:/video-studio-out/tools/shotcut-26.11.15/`;
`SHOTCUT` and `MELT` in `studio.env` point at it. Shotcut drops non-`shotcut:*` tractor properties on save, so the
video-lab context lives in `shotcut:videolab_project` (chain-level `videolab:*` props survive as they are).

### ffmpeg under Windows: quoting notes

Ported from `D:/Generate_Videos/scripts/README.md` section 4 and checked again on ffmpeg 9.0.2 here:

1. A file path inside a filter argument is single-quoted AND its colon is escaped: `fontfile='C\:/Windows/Fonts/x.ttf'`. A bare `C\:/...` is rejected.
   Easier: run ffmpeg with the working directory set to the file's folder and name the file relatively (`ass=captions.ass`), as `tools/captions.py`
   does for subtitles; only the absolute `fontsdir='C\:/.../fonts'` still needs the quote and the escaped colon.
2. Colours are `0xRRGGBB`, never `#RRGGBB` (`color=0xFF5A1F`, `fade=...:color=0xF59E0B`); `#` breaks the filtergraph parser.
3. Text for `drawtext` goes through `textfile=`, never inline `text=` (`:`, `'` and `%` need escapes and renders fail silently). Better still: write an `.ass` file and use the `ass` filter.
4. Commas inside a filter expression need `\,` (`select='not(mod(n\,58))'`). In Python pass the filter as one list item and write `\\,`.
5. Windows paths in a concat list use forward slashes; a quote in a name is written `'\''` (`join.py` does it).
6. Renders longer than about 30 s are launched detached (a background task, or `Start-Process`, with a log file); otherwise the parent shell can take the child with it.
7. `-ss` before `-i` is fast and, when the video is re-encoded, frame accurate in ffmpeg 9; `-c copy` cuts only on key frames (so `join.py` re-encodes every cut, losslessly, and uses `-c copy` only for the final concat).
8. Pipe raw frames with `-f rawvideo -pix_fmt rgb24 -`; set `bufsize` to two frames. Read exactly `w*h*3` bytes per frame and close stdin to let the encoder finish.
9. `yuvj420p` (full range) sources must be normalised before they are mixed with `yuv420p` clips: `join.py` ends every clip chain in `format=yuv420p,setparams=...bt709...`.
10. `xfade` needs both inputs on the same size, frame rate and time base (`fps=30,...,settb=AVTB`) and a duration of at most the shorter input.
