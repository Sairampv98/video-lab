---
title: Render every 3D beat in Godot 4.8, frame by frame
summary: The main 3D method of the channel. A free MIT game engine loads the episode GLB and a shot list, then Movie Maker mode writes every frame at a fixed clock. Three looks are swappable folders; passes give beauty, alpha and depth for compositing.
tool: Godot 4.8 (Forward+ on Vulkan, Compatibility on OpenGL), Movie Maker mode
group: 3D render (main method)
licence: MIT (engine); our project, looks and scripts are ours
verdict: Best quality for the time on this laptop. The pretty look costs about 0.10 s a frame at 1080p, all-in, with 0.7 GB RAM. Use it for every 3D beat; keep cpp-motion-guide for previz.
hero: guide/img/looks_annotated.png
clip: hero_pretty.mp4
repo: https://github.com/godotengine/godot
---

## What it is

Godot is an open-source game engine (MIT licence). A game engine draws a 3D scene many times a second; Godot's
**Movie Maker mode** (`--write-movie`) turns that loop into a renderer: it advances the clock by exactly one frame
(`--fixed-fps 24`) and writes each frame to an AVI or a PNG sequence, however long the frame took. So a slow machine
never drops frames, and every run of the same shot gives the same pictures.

The owner's round-2 tests picked Godot as the main 3D method (0.08 to 0.48 s a frame on a 4-core cloud CPU). Their
Godot project was not supplied, so this entry rebuilds it from the description: it loads the GLB, plays
`shots_ep01.json`, and accepts the same options (`--shot`, `--look`, `--exposure`, `--ambient`, `--sun`, `--floor-y`, `--no-floor`).

## How it works from first principles

1. **A frame is a function of the frame number.** `main.gd` keeps a frame counter. In `_process` it computes the time
   `t = frame / fps`, sets every animated node and the camera for that time, and lets Godot draw. Movie Maker then saves
   the picture and calls `_process` again with exactly 1/fps of "time" passed.
2. **The shot list is data.** `shots_ep01.json` holds, per shot, the frame count, fps, keyed changes
   (`[node, dloc|scale|drot, value, frame]`), material changes and camera keys (`[frame, position, target, lens]`).
   Coordinates are Blender's (Z up); Godot is Y up, so `(x, y, z)` becomes `(x, z, -y)`. Values between keys use
   smoothstep, `3u² - 2u³`, so motion starts and stops gently.
3. **The lens.** A lens in millimetres on a 36 mm sensor becomes a horizontal field of view `2 atan(18 / lens)`, so
   `lens 32` here frames like 32 mm in Blender.
4. **The GLB is loaded at run time** with `GLTFDocument`, so a new model needs no editor import step.
5. **Looks are a swappable layer.** `--look pretty` reads `project/looks/pretty/look.json`, which names an
   `environment.tres` (sky, tone map, SSAO, glow), a `camera_attributes.tres` (depth of field), a sun, a floor material
   and material overrides by node-name pattern. Nothing about the look is in `main.gd`, so the owner's shading test is a
   new folder.
6. **The pretty look.** AgX tone mapping squeezes bright light into the screen range without neon colours; soft (PCSS)
   shadows widen with distance like a real sun; SSAO darkens creases; a little glow; a **shadow-catcher floor**
   (transparent except for shadows, `shadow_to_opacity`) fades into the background with distance; DOF focuses on the
   camera target.
7. **Passes for compositing.** `--pass alpha` renders with a transparent background (per-pixel transparency allowed in
   `project.godot`) and no floor; `--pass depth` draws a full-screen shader that turns the depth buffer into linear
   distance as grey (near bright). Both are written as lossless PNG.

## Install

Read the release notes, download the official build and its published sums, and compare:

```bash
curl -sSL -o Godot_v4.8-stable_win64.exe.zip https://github.com/godotengine/godot/releases/download/4.8-stable/Godot_v4.8-stable_win64.exe.zip
curl -sSL -o SHA512-SUMS.txt https://github.com/godotengine/godot/releases/download/4.8-stable/SHA512-SUMS.txt
sha512sum Godot_v4.8-stable_win64.exe.zip     # must equal the line in SHA512-SUMS.txt
```

Unzip into `D:\video-studio-out\tools\godot-4.8\` and set `GODOT` in `studio.env` to the `_console.exe` (it prints to
the terminal). No export templates and no editor plug-ins are needed. godot-mcp and blender-mcp were not installed.

## Steps

### 1. Check the download

`raw/install.txt` is the real transcript: the SHA512 matched the published sum, and `--version` prints `4.8.stable.official.6b1d9928d`.

![Download, compare the SHA512 with the published list, check the version](guide/img/term_install.png)

### 2. Render a shot

```bash
python -I catalogue/godot/render_shot.py --shot hero --look pretty --renderer forward_plus --to 216 --mp4
```

This is the owner's round-2 command wrapped as a stage: `godot --path project --rendering-method forward_plus
--write-movie <out>.avi --fixed-fps 24 --resolution 1920x1080 -- --shot hero --look pretty`. It records the GPU name,
GPU milliseconds per frame and encode milliseconds into `catalogue/timings.jsonl`.

![Compatibility uses OpenGL, Forward+ uses Vulkan, both on the Radeon; the alpha pass writes PNG](guide/img/term_render.png)

### 3. Compare the three looks

`--renderer gl_compatibility --look plain` (OpenGL 3.3), `--renderer forward_plus --look plain` and
`--renderer forward_plus --look pretty` (Vulkan).

![Frame 150 of the hero shot in each look, next to the owner's reference](guide/img/looks_annotated.png)

### 4. Render passes for compositing

```bash
python -I catalogue/godot/render_shot.py --shot hero --look pretty --pass beauty --format png --from 100 --to 147
python -I catalogue/godot/render_shot.py --shot hero --look pretty --pass alpha --format png --from 100 --to 147
python -I catalogue/godot/render_shot.py --shot hero --look pretty --pass depth --format png --from 100 --to 147
```

![One frame, three passes: beauty, alpha over a checkerboard, linear depth](guide/img/passes_annotated.png)

### 5. Free camera ("4D camera") in the editor

Open the project in the Godot editor, pause the scene, fly the editor camera to a better framing, and copy its
transform into the shot's camera keys. That is the one step that needs clicks; it changes data, never code.

## Result

The hero shot in the pretty look (216 frames, 9 s) is `hero_pretty.mp4`. The three passes of one frame are in the
guide. Compared with the owner's reference frame, our label "mid" sits higher and the floor shadows are fainter;
both are noted as open points.

## Measured here

<!-- timings: godot-gl_compatibility-plain-hero, godot-forward_plus-plain-hero, godot-forward_plus-pretty-hero, godot-gl_compatibility-plain-find63, godot-forward_plus-plain-find63, godot-forward_plus-pretty-find63, godot-forward_plus-pretty-hero-png, godot-forward_plus-pretty-hero-alpha, godot-forward_plus-pretty-hero-depth -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| godot-gl_compatibility-plain-hero | 216 | 23.1 s | 0.107 | 299 MB | 5.06 GB |
| godot-forward_plus-plain-hero | 216 | 17.9 s | 0.083 | 650 MB | 4.68 GB |
| godot-forward_plus-pretty-hero | 216 | 20.5 s | 0.095 | 721 MB | 4.87 GB |
| godot-gl_compatibility-plain-find63 | 96 | 10.2 s | 0.106 | 292 MB | 5.05 GB |
| godot-forward_plus-plain-find63 | 96 | 8.6 s | 0.089 | 648 MB | 4.68 GB |
| godot-forward_plus-pretty-find63 | 96 | 9.8 s | 0.103 | 719 MB | 4.62 GB |
| godot-forward_plus-pretty-hero-png | 48 | 5.7 s | 0.119 | 696 MB | 4.92 GB |
| godot-forward_plus-pretty-hero-alpha | 48 | 4.9 s | 0.103 | 680 MB | 4.94 GB |
| godot-forward_plus-pretty-hero-depth | 48 | 5.4 s | 0.113 | 736 MB | 4.88 GB |
<!-- /timings -->

Next to the owner's round-2 numbers (4-core cloud CPU, 1080p):

| Look | Round 2 cloud CPU, s/frame | This laptop (Radeon iGPU), s/frame all-in | GPU time per frame |
|---|---|---|---|
| Compatibility (plain) | 0.08 | 0.106 to 0.107 | 7 ms |
| Forward+ (plain) | 0.12 | 0.083 to 0.089 | 8 ms |
| Forward+ pretty | 0.48 | 0.096 to 0.103 | 23 ms |

Most of the laptop's time is not drawing: the MJPEG encoder takes 14 to 19 ms a frame and start-up about 1.5 s per run.
Compatibility is slower here than Forward+ because OpenGL's frame read-back is slower on this driver.

## What went wrong

- **The owner's project is missing**, so the look was tuned by eye against frame 150 of `hero_pretty.mp4`. Differences
  remain (label height, shadow strength).
- **Movie Maker names PNGs `<name>00000000.png`** and writes a `.wav` next to them; scripts must use 8-digit patterns.
- **Every run starts at frame 0 in the file names**, even with `--from 100`; keep chunk folders apart.
- **Alpha pass drops the shadow-catcher floor**, so shadows are lost when compositing 3D over 2D. Use the beauty pass
  with the floor when the background is the studio set.
- **A short guide run overwrote the full AVI** with the same name; `render_shot.py` now writes per shot/look/renderer/pass,
  so use `--out` to keep test runs apart.

## Licence

Godot is MIT: free for commercial use, no royalties, credit optional. Our project files, looks and the GLB are ours.

## Verdict

- Strengths: fast pretty look on an integrated GPU; deterministic; looks and passes are data; low RAM; runs on a
  GPU-less cloud box too (Compatibility 0.08 s/f in round 2).
- Weaknesses: Forward+ needs Vulkan; text in 3D must be meshes or Label3D; the editor free camera is a manual step.
- Scene types: every 3D beat; hero shots; object reveals; worked examples with dimming cells; plates for the flagship.
- Stage inputs and outputs: in `project/`, `shots_epNN.json`, the GLB, `looks/<look>/`; out AVI or PNG folders in
  `$STUDIO_OUT/godot/`, timings in `catalogue/timings.jsonl`.
