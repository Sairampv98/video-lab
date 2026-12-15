---
title: Write the find-63 walk as a Motion Canvas scene and render it headless
summary: Motion Canvas scenes are TypeScript generators; we drive its player headless so every frame is seeked and grabbed.
tool: Motion Canvas 3.17.2
group: 2D motion (code-first scenes)
licence: MIT
verdict: Scene code reads like the algorithm; signals; fast canvas. Weak spot: headless rendering is not an official path.
hero: guide/img/still_annotated.png
clip: find63_mc.mp4
repo: https://github.com/motion-canvas/motion-canvas
---

## What it is

Motion Canvas is a library for programmatic animation: a scene is a generator function that yields animations in order.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. A generator pauses at each `yield`; the player advances it frame by frame, so time is always counted in frames.
3. We bundle the scene with esbuild and drive `PlaybackManager` and `Stage` ourselves instead of the editor, then read the stage canvas.
4. Signals tie values together (a pointer's x follows an index), so the scene code reads like the algorithm.

## Install

```bash
git clone --depth 1 https://github.com/motion-canvas/motion-canvas vendor/motion-canvas   # read the source before running anything
npm install --ignore-scripts @motion-canvas/core @motion-canvas/2d
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/motion-canvas/scene.src.tsx` builds the scene and exposes `window.studio.seek(t)`: 16 cells, low, mid and high pointers, find 63 in four checks.

### 3. Render

```bash
python -I tools/make_browser_asset.py motion-canvas --grab canvas --stills 2.5,9.0
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 8 s clip of the find-63 walk.

![The algorithm written as a generator, one yield per step](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: motion-canvas-gpu, motion-canvas-swiftshader -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| motion-canvas-gpu | 243 | 8.4 s | 0.035 | 1325 MB | 4.11 GB |
| motion-canvas-swiftshader | 243 | 29.9 s | 0.123 | 1291 MB | 4.19 GB |
<!-- /timings -->

## What went wrong

- The editor is the normal way to render; the headless driver needed `ReadOnlyTimeEvents` from `@motion-canvas/core/lib/scenes/timeEvents`.

## Licence

MIT. Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: scene code reads like the algorithm; signals; fast canvas.
- Weaknesses: headless rendering is not an official path.
- Scene types: algorithm walks, tables, overlays with alpha.
- Stage inputs and outputs: in `catalogue/motion-canvas/scene.src.tsx` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/motion-canvas/` and
  `catalogue/motion-canvas/find63_mc.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
