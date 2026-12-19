# LINUX: video-lab's studio on Ubuntu 24.04, CPU only

Validated 19 Dec 2026 on branch `linux-validation` (based on `main` at 1895232), on a 4-core x86_64 cloud machine with
15 GB RAM and **no GPU** (Vulkan through Mesa lavapipe, Chrome through SwiftShader).

## Set up

```bash
bash studio/tools/linux/setup_linux.sh          # about 10 minutes; sudo once for apt
export STUDIO_ENV=$PWD/studio/studio.linux.env PATH=~/video-lab-linux/bin:$PATH GODOT_BIN=~/video-lab-linux/bin/godot-bin
```

The script installs the same pins as `VERSIONS.lock.json` where a Linux build exists and checks every download's
sha256. With `VL_BUNDLE=<folder>` it takes the files from the Linux release (`toolchain-linux-2026-12-19`) instead of
the internet: Node, Godot, Shotcut, ffmpeg, Kokoro, uv, Python 3.12.13, every pinned wheel and `node_modules`. Only
Chrome for Testing still comes from Google. From the release files, a clean setup took 40 s and all 7 test files passed.
`VL_STABLE_AUDIO=1` also fetches the Stable Audio models (2.8 GB) from the Windows toolchain release; the ONNX files
are the same on both systems.

| Tool | Windows pin | Linux, this branch | Note |
|---|---|---|---|
| Godot | 4.8 stable official | 4.8 stable official | SHA512 checked against the official list |
| Node / npm | 24.22.1 / 11.19.1 | 24.22.1 / 11.19.1 | |
| Python | 3.12.10 | 3.12.13 (uv) | same three pinned venvs from `pins/` |
| ffmpeg | 9.0.2 essentials (gyan.dev) | **9.1** GPL static (BtbN) | the only Linux 9.x build with libass; see fix 4 |
| Shotcut / melt | 26.11.15 / 7.43.0 | 26.11.15 / 7.43.0 (AppImage, unpacked) | |
| Chrome | 159.0.8154.58 | Chrome for Testing 159.0.8154.6 | |
| Kokoro | v1.0 ONNX | v1.0 ONNX | same files, sha256 recorded |
| Stable Audio 3 small | fp16 ONNX | **not installed** | Hugging Face was blocked on the test machine; see `VL_NO_MUSIC` |
| Blender, Natron, Friction | installed | **not installed** | not needed by the tests or the character reel |

## What passed

| Check | Result |
|---|---|
| `tests/test_*.py` (7 files) | all pass: editor bridge 11/11 including melt render, join golden, plan timeline, scenes and handles, stages, vector bridge; Shotcut MCP 2 pass, 2 skipped (Windows window control) |
| Smoke: `script_build.py scripts/src/ep01.py` | 17 scenes, 8:54, same as Windows |
| Smoke: `make_browser_asset.py animejs` | 240 frames, 0.061 s a frame |
| Smoke: `render_shot.py --shot hero` | 24 frames (needs the xvfb wrapper, fix 3) |
| `samples/run.py s06 s07 s11 s12` (Manim, anime.js, Lottie, kinetic type) | all four made, with `VL_NO_MUSIC=1` |
| `tools/pipeline.py run samples/character_reel/job.json` | **13/13 stages**, verify all true. The video and its project files are in `samples/character_reel/linux_run/` |

## Fixes on this branch

1. **`tools/mcp/shotcut_mcp.py` crashed on import off Windows** (`ctypes.windll`). It now loads everywhere; the
   window-control tools say plainly that they need Windows. The two tests that list real windows are skipped off Windows.
2. **`tests/test_editor_bridge.py` looked only for `melt.exe`.** It now also finds `melt` next to Shotcut or on PATH,
   so the melt render tests run on Linux.
3. **Godot exits 0 without rendering when there is no display.** `render_shot.py` reported success with 0 frames. It
   now fails with a clear message, and `tools/linux/godot-xvfb.sh` runs Godot inside a virtual screen when there is none.
4. **Captions need libass.** Shotcut's bundled ffmpeg 9.0.2 has no `ass` or `drawtext` filter, so `deliver.py` failed
   at the caption burn. Linux uses a full GPL ffmpeg 9.1 build.
5. **`samples/samples.json` hard-coded Windows programs** (`npx.cmd`, the Manim venv's `python.exe`, Blender's path).
   They are now `{NPX}`, `{MANIM_PY}` and `{BLENDER}`, filled from `studio.env`. Windows behaves as before.
6. **The character reel job hard-coded `D:/` paths.** `pipeline.py` now fills `{env:NAME}` from `studio.env` (or the
   environment), and the job uses `{env:STUDIO_OUT}` and `{env:CHARACTER_TEST_DIR}`. `studio.env` gained
   `CHARACTER_TEST_DIR` and `MANIM_PY` with the laptop's values.
7. **No music models:** `VL_NO_MUSIC=1` makes `samples/run.py` mix narration (and any SFX present) instead of
   skipping the mix. Without it, behaviour is unchanged.
8. Manim's `ManimPango` builds from source on Linux and needs `libpango1.0-dev` and `pkg-config` (in the setup script).

Nothing in the Windows paths or results changed: run artefacts from these tests (`catalogue/timings.jsonl`, sample
sheets and stats) were put back, and the Linux timings are kept in `samples/character_reel/linux_run/timings.linux.jsonl`.

## Speed with no GPU at all

| Method | Laptop (Radeon iGPU) | Linux cloud, CPU only |
|---|---|---|
| Browser pages (anime.js, Lottie, kinetic) | 0.03 to 0.09 s a frame | 0.057 to 0.065 s a frame |
| Manim | 0.04 to 0.06 s a frame warm | 0.024 s a frame |
| Godot Forward+, 1080p, `plain` look | 0.08 to 0.10 s a frame | 0.32 s a frame (24-frame smoke) |
| Godot Forward+, 1080p, `pretty` look | | 0.64 to 0.74 s a frame |
| Kokoro narration | 3.2x real time | 5 scenes in 28 s |
| numpy grade | 0.41 s a frame | about 0.42 s a frame (752 s for 1,800 frames) |

## Still Windows-only

- Driving the Shotcut window through the MCP (`shotcut_open`, clicks, keys, captures). The `.mlt` export and import
  bridge works on Linux.
- Friction (GUI only) and the Natron comp were not tested here.
