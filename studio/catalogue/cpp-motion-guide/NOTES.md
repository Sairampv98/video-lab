---
title: Block and time every shot in a C++ grey box first
summary: WHITEOUT previz for the DSA channel. A tiny C++ renderer draws simple shapes at 1080p in a few seconds, so you can fix cameras, lenses and cuts before any slow or styled render. Four passes (shaded, wire, depth, object IDs) then feed a style pass: a CPU one today, a GPU video model on Colab later.
tool: cpp-motion-guide (C++17, Direct3D 11 or software renderer, ffmpeg)
group: 3D blocking and previz
licence: MIT (tool and our film code)
verdict: Works on this laptop with MinGW g++, no Visual Studio. 0.02 s a frame; the fastest way to dial in a shot. Keep it as stage 1 of every 3D scene.
hero: guide/img/style_annotated.png
clip: find63_passes_grid.mp4
repo: https://github.com/cth9191/cpp-motion-guide
---

## What it is

`cpp-motion-guide` is a small motion-previz kit by Chase AI. You write a "film" in C++: a function that, for each frame number, puts boxes, tubes and balls into a scene and places a camera. A shared renderer draws it at 1920x1080 and pipes raw pixels into ffmpeg. The author's WHITEOUT workflow uses the grey video as a *motion reference*: it fixes framing, camera travel and cut timing; the look comes later from a separate stage.

For this channel it is **stage 1 of every 3D scene**: block the action, choose lenses, time the cuts in whole frames, check both sides of every cut. Only then spend time on toon shading, Blender or a video model.

## How it works from first principles

1. **A frame is a function of the frame number.** `stage(Scene&, Beat&)` gets the frame, the shot and the progress `u` (0 to 1) inside the shot. Nothing is stored between frames, so any frame can be rendered alone, in any order, by any of 4 worker threads.
2. **Everything is triangles.** `box`, `tube` and `ball` in `engine/scene.hpp` emit triangles in metres, Y up. The camera is a position, a look-at point and a lens in millimetres on a 36 mm-wide sensor, so `lens 28` is a wide shot and `lens 55` is a tight one, exactly like Blender.
3. **Rasterising.** `engine/cpu.cpp` moves each triangle into camera space (dot products with the camera's right, up and forward vectors), divides by depth to project it onto the screen, then fills the pixels inside it. A **depth buffer** keeps, for every pixel, the nearest surface seen so far (it stores 1/z, which is linear across the triangle on screen), so near objects hide far ones without sorting.
4. **Clipping.** A triangle that crosses the camera plane is cut against it *before* the divide, otherwise the divide by a tiny or negative depth would explode.
5. **Passes.** The same triangles are drawn four ways: *guide* (flat light, fog toward the horizon, cast shadows squashed onto the floor along the sun direction), *wire* (distance to the triangle's edges becomes a line), *depth* (white near, black far) and *ids* (one exact colour per object group). These are the AOVs (arbitrary output variables) of film production.
6. **Streaming.** Each worker owns one colour and one depth buffer; frames are written to stdout in order. Nothing is buffered, so a 10-minute film uses the same memory as a 1-second one.

The **style pass** (`style_pass.py`) is the second stage: for each pixel it knows *what* it is (ids), *how far* it is (depth) and *how lit* it is (guide). It paints the studio palette by group, quantises the light into two tones (cel shading), draws ink lines where the object or the depth jumps, fades distant things toward the sky colour and adds seeded paper grain.

## Install

Clone into its own folder and read the code before running it (we did: `engine/*.cpp`, `guide.py`, `doctor.py`, the two films).

```powershell
git clone --depth 1 https://github.com/cth9191/cpp-motion-guide.git vendor\cpp-motion-guide
```

The upstream launcher calls `engine/compile.cmd`, which needs Visual Studio's `cl`. This laptop has no MSVC, so `catalogue/cpp-motion-guide/cmg.py` does the same two builds with MinGW g++ 16.1 (already installed at `C:\mingw64`). MinGW ships `d3d11.h`, `d3dcompiler.h` and `wrl/client.h`, so the Direct3D 11 renderer builds too. Nothing else to install: ffmpeg is on PATH, and the venv Python runs the scripts.

## Steps

### 1. Write the shot list in whole frames

`films/ep01_find63/film.cpp` is Episode 1's "find 63" beat: 16 cells at `x = -7.5 + i` (the same layout as `ep01_binary_search.glb`), low, mid and high pointers, a range bar, and three shots at 30 fps: Establish (90 frames), Halve (120), Found (90). Each shot sets `s.camera(position, look_at, lens_mm, roll)`. Object groups choose the ID colour: low 9 (blue), high 2 (red), mid 4 (gold), live cells 12, dropped cells 1, found cell 8, range bar 10, value ticks 13.

### 2. Build the renderer and the film

```powershell
python catalogue/cpp-motion-guide/cmg.py info catalogue/cpp-motion-guide/films/ep01_find63 --renderer cpu
python catalogue/cpp-motion-guide/cmg.py info catalogue/cpp-motion-guide/films/ep01_find63 --renderer d3d
```

![Building both renderers with g++ and reading the shot list back from the film program](guide/img/term_build.png)

### 3. Render the four passes

```powershell
python catalogue/cpp-motion-guide/cmg.py render catalogue/cpp-motion-guide/films/ep01_find63 --pass guide --renderer cpu --out D:/video-studio-out/cmg/find63_guide.mp4
python catalogue/cpp-motion-guide/cmg.py render catalogue/cpp-motion-guide/films/ep01_find63 --pass wire  --out D:/video-studio-out/cmg/find63_wire.mp4
python catalogue/cpp-motion-guide/cmg.py render catalogue/cpp-motion-guide/films/ep01_find63 --pass depth --out D:/video-studio-out/cmg/find63_depth.mp4
python catalogue/cpp-motion-guide/cmg.py render catalogue/cpp-motion-guide/films/ep01_find63 --pass ids   --shot 2 --out D:/video-studio-out/cmg/find63_ids_shot2.mp4
```

![Each pass of 300 frames takes seconds; --shot renders one shot](guide/img/term_render.png)

### 4. Watch, fix one thing, render again

Watch the guide pass at normal speed with the sound off. Check the first, middle and last frame of each shot and both sides of each cut. Our first pass framed the establishing shot too tight (the low and high pointers were outside the frame), so we moved the camera from `(-1.5, 5.0, 14)` to `(-1.0, 5.6, 16.5)` and the lens from 34 to 30 mm, and rendered again in 7 seconds. That loop is the whole point of WHITEOUT.

### 5. Run the CPU style pass

```powershell
python catalogue/cpp-motion-guide/style_pass.py catalogue/cpp-motion-guide/films/ep01_find63 D:/video-studio-out/cmg/find63_style.mp4
```

![The style pass reads three passes at once, losslessly, and writes the toon video](guide/img/term_style.png)

### 6. Remake everything with one command

```powershell
bash catalogue/cpp-motion-guide/render_all.sh
```

## Result

![Style pass at 5 s: the pointers, the range bar and the dropped cells](guide/img/style_annotated.png)

![The four passes side by side (guide, wire, depth, CPU style pass)](find63_passes_grid.mp4)

## Timings and RAM

<!-- timings: cmg-guide-cpu, cmg-wire-cpu, cmg-depth-cpu, cmg-ids-cpu, cmg-guide-d3d, cmg-stylepass-cpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| cmg-guide-cpu | 300 | 7.8 s | 0.026 | 498 MB | 4.15 GB |
| cmg-wire-cpu | 300 | 8.1 s | 0.027 | 478 MB | 4.21 GB |
| cmg-depth-cpu | 300 | 39.7 s | 0.132 | 473 MB | 4.01 GB |
| cmg-ids-cpu | 300 | 5.1 s | 0.017 | 542 MB | 4.23 GB |
| cmg-guide-d3d | 300 | 5.8 s | 0.019 | 586 MB | 4.16 GB |
| cmg-stylepass-cpu | 300 | 124.7 s | 0.416 | 875 MB | 3.6 GB |
<!-- /timings -->

Seconds per frame include the ffmpeg H.264 encode. Peak RAM is the whole process tree (Python, the film program, ffmpeg). The depth pass is slower on the CPU because it calls `pow()` for every pixel.

## Where a style pass plugs in

| Stage | Input | Output | Where |
|---|---|---|---|
| 1. Blocking (this tool) | `film.cpp` | guide, wire, depth, ids passes | laptop, seconds |
| 2a. CPU style pass | depth + ids + guide | flat toon MP4 | laptop, 0.4 s a frame |
| 2b. three.js re-render | the same cameras, exported as keyframes | toon render of the real GLB models | laptop, 0.04 s a frame (see `threejs-toon`) |
| 2c. GPU style pass | depth video as the control signal, one styled keyframe | painterly or photoreal video | free Colab T4: Wan 2.2 (Apache-2.0) with a depth control model, keyframe from FLUX.1 Schnell (Apache-2.0); see `COLAB-PLAN.md` |

The contract between stage 1 and stage 2 is the pass videos plus the shot table (`cmg.py info`). Keep the frame count and the cameras fixed once a shot is approved; change only the look.

## Strengths

- Fastest 3D renderer in the studio: 0.015 to 0.025 s a frame at 1080p, so a whole episode's blocking renders in minutes.
- Deterministic, frame-addressable, streams to ffmpeg; frame ranges make long renders resumable.
- Gives the AOVs (depth, IDs) that any later style pass or AI video model needs.

## Weaknesses

- Only boxes, tubes, balls; no text, textures or imported models. Use it to block, not to finish.
- Films are C++: each change is a 1-second recompile.
- The CPU style pass is a flat look, not a painted one.

## Fits these scenes

Any 3D beat before it is styled: array walks, pointer moves, hook racks, plate stacks, camera fly-throughs, cut timing for a whole act.

## Pitfalls and fixes

- `compile.cmd` needs MSVC: replaced by `cmg.py` with g++.
- g++ refused `_mm_shuffle_epi8` in `renderer.cpp` ("target specific option mismatch"): MSVC enables SSE intrinsics by default, g++ needs `-mssse3 -msse4.1`.
- The D3D renderer loads `preview.hlsl` from its working folder: `cmg.py` copies it next to `Guide.dll` and runs from there.
- ID colours must be exact for the style pass, so it reads the film program's raw RGB output directly instead of decoding a compressed MP4.
- Only 8 distinct ID colours exist in `matte()`; plan the groups.

## Licence

cpp-motion-guide is MIT (copyright Chase AI). Our film code and the style pass are the owner's. No third-party assets. Upstream's README prompts mention HappyWan through Higgsfield (a paid service); we do not use it.
