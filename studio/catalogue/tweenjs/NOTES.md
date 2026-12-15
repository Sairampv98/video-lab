---
title: Push and pop plates on a canvas with TweenJS
summary: A stack of plates drawn on a canvas; TweenJS tweens are set to the frame time and the canvas is grabbed directly.
tool: TweenJS (CreateJS) 1.0
group: 2D canvas motion
licence: MIT (gskinner.com)
verdict: Mature, simple chaining, fast on canvas. Weak spot: old API style; the CreateJS suite is in maintenance mode.
hero: guide/img/still_annotated.png
clip: push_pop.mp4
repo: https://github.com/CreateJS/TweenJS
---

## What it is

TweenJS is the tweening part of the CreateJS suite: chained tweens on any object's properties, built for canvas games.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. `Tween.get(plate, {paused: true}).to({y: 300}, 400, Ease.cubicOut)` records the change; `tween.setPosition(ms)` evaluates it.
3. The page draws the plates to a 2D canvas each frame; capture reads `canvas.toDataURL` instead of a screenshot.
4. Canvas reads are cheap on the GPU path, so canvas pages use the GPU (0.03 s a frame) and DOM pages do not.

## Install

```bash
git clone --depth 1 https://github.com/CreateJS/TweenJS vendor/TweenJS   # read the source before running anything
# (vendor build)
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/tweenjs/scene.js` builds the scene and exposes `window.studio.seek(t)`: Three plates pushed onto a stack, then popped from the top, with push and pop labels.

### 3. Render

```bash
python -I tools/make_browser_asset.py tweenjs --grab canvas --stills 2.8,4.4,6.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 7 s clip of push, push, push, pop.

![Last in, first out on a canvas](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: tweenjs-gpu, tweenjs-swiftshader -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| tweenjs-gpu | 210 | 6.5 s | 0.031 | 1020 MB | 4.92 GB |
| tweenjs-swiftshader | 210 | 23.0 s | 0.109 | 1166 MB | 4.76 GB |
<!-- /timings -->

## What went wrong

- The pop path crossed the "pop" label; the label now sits on the other side.

## Licence

MIT (gskinner.com). Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: mature, simple chaining, fast on canvas.
- Weaknesses: old API style; the CreateJS suite is in maintenance mode.
- Scene types: many moving objects, stacks, queues.
- Stage inputs and outputs: in `catalogue/tweenjs/scene.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/tweenjs/` and
  `catalogue/tweenjs/push_pop.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
