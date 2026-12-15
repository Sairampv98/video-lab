---
title: Hash names onto hooks with a Konva scene graph
summary: Episode 2's letter-sum recipe: names go through the hash box onto hooks 0 to 9, and ASHA collides with SAI. Konva shapes on a canvas, grabbed per frame.
tool: Konva 10.14.0
group: 2D canvas scene graph
licence: MIT
verdict: Scene graph, groups, fast canvas. Weak spot: own tweens follow the wall clock (avoided).
hero: guide/img/still_annotated.png
clip: hash_hooks.mp4
repo: https://github.com/konvajs/konva
---

## What it is

Konva is a 2D canvas library with a scene graph: groups, shapes, text, hit detection and its own tween class.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. Shapes are objects in a tree; `layer.draw()` paints them to a canvas in order.
3. Instead of Konva's own wall-clock tweens, each frame sets positions from `t` and calls `draw()` once.
4. The canvas is read with `toDataURL` on the GPU path (0.03 s a frame).

## Install

```bash
git clone --depth 1 https://github.com/konvajs/konva vendor/konva   # read the source before running anything
npm install --ignore-scripts konva
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/konva/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: Ten hooks 0 to 9 and a hash box; RAVI, DEV, MEERA, ANU and SAI land on their hooks; ASHA also sums to 29 and hangs below SAI (chaining).

### 3. Render

```bash
python -I tools/make_browser_asset.py konva --grab canvas --stills 3.0,7.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

An 8.5 s clip ending on the first collision.

![A name becomes its own token - ASHA collides with SAI](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: konva-gpu, konva-swiftshader -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| konva-gpu | 255 | 8.1 s | 0.032 | 1076 MB | 4.88 GB |
| konva-swiftshader | 255 | 26.0 s | 0.102 | 1228 MB | 4.73 GB |
<!-- /timings -->

## What went wrong

- A flash on arrival hid the hook number; the flash now sits behind it.
- A note overflowed the frame edge at 1080p; it was moved inside the safe area.

## Licence

MIT. Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: scene graph, groups, fast canvas.
- Weaknesses: own tweens follow the wall clock (avoided).
- Scene types: hash tables, many labelled objects, physics-like stacking.
- Stage inputs and outputs: in `catalogue/konva/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/konva/` and
  `catalogue/konva/hash_hooks.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
