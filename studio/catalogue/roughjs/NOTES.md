---
title: Draw a whiteboard explanation that sketches itself with Rough.js
summary: Attempt two of Episode 1 (jump ten pages, overshoot, step back) drawn as a hand-sketched whiteboard.
tool: Rough.js 4.6.6
group: 2D look (hand-drawn whiteboard)
licence: MIT (Preet Shihn)
verdict: Instantly friendly look; seeded so it is stable; tiny. Weak spot: dense shapes look messy; hachure fills are slow on large areas.
hero: guide/img/still_annotated.png
clip: roughjs.mp4
repo: https://github.com/rough-stuff/rough
---

## What it is

Rough.js draws lines, rectangles, ellipses and paths so they look sketched by hand. It outputs SVG paths or draws on a canvas.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. Each shape is drawn as two slightly different strokes. Every point is nudged by a random offset scaled by `roughness`, and curves bow a little, so lines look hand-made.
3. The random numbers come from a seeded generator. With a fixed `seed` per shape the wobble is the same on every frame, so the drawing does not shimmer.
4. Strokes "draw on" by setting `stroke-dasharray` to the path length and moving `stroke-dashoffset` from the length to 0.

## Install

```bash
# source read in node_modules/ (or the skill folder) before use; no clone needed
npm install --ignore-scripts roughjs
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/roughjs/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: 100 page boxes, five blue jump arcs that overshoot page 47, four red steps back, a teal circle on the answer and the line "5 jumps + 4 steps back = 9 looks, not 47".

### 3. Render

```bash
python -I tools/make_browser_asset.py roughjs --stills 3.0,8.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 9 s whiteboard clip in Caveat and Inter on paper.

![Jump ten at a time - overshoot - then step back](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: roughjs-nogpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| roughjs-nogpu | 270 | 16.0 s | 0.059 | 1001 MB | 3.2 GB |
<!-- /timings -->

## What went wrong

- Nothing failed. Without a seed every frame drew new wobble and the whole board shimmered; a fixed seed per shape is required.

## Licence

MIT (Preet Shihn). Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: instantly friendly look; seeded so it is stable; tiny.
- Weaknesses: dense shapes look messy; hachure fills are slow on large areas.
- Scene types: whiteboard asides, first-attempt sketches, recaps.
- Stage inputs and outputs: in `catalogue/roughjs/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/roughjs/` and
  `catalogue/roughjs/roughjs.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
