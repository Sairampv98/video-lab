---
title: Hang eleven bags on ten hooks with p5.js
summary: The pigeonhole principle for Episode 2: eleven bags fly to ten hooks and the eleventh has to share.
tool: p5.js 2.4.0
group: Creative coding (Canvas 2D)
licence: LGPL-2.1 (Processing Foundation). Used unmodified from npm as a library, which LGPL allows; our sketch stays ours.
verdict: Quick to sketch; huge community; deterministic with randomSeed. Weak spot: LGPL (fine as a library, keep it unmodified); 2D only here.
hero: guide/img/still_annotated.png
clip: p5.mp4
repo: https://github.com/processing/p5.js
---

## What it is

p5.js is the JavaScript version of Processing: a friendly drawing API (`rect`, `arc`, `text`) over the Canvas 2D API.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. Instance mode (`new p5(sketch)`) keeps p5 out of the global scope; `noLoop()` stops its own animation loop.
3. seek(t) stores t and calls `redraw()`, which runs `draw()` once. `randomSeed(7)` at the top of draw makes `random()` give the same numbers every frame.
4. Each bag flies on an arc: position mixes from start to hook with an eased u, minus `sin(pi u) * 140` for the hop.

## Install

```bash
# source read in node_modules/ (or the skill folder) before use; no clone needed
npm install --ignore-scripts p5
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/p5/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: Hooks 0 to 9, eleven numbered bags, bag 11 lands under hook 7 and turns red; "pigeonhole principle" appears.

### 3. Render

```bash
python -I tools/make_browser_asset.py p5 --grab canvas --cpu --stills 1.0,7.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

An 8 s sketch clip on the paper palette.

![Eleven bags and ten hooks - one hook must hold two](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: p5-gpu, p5-swiftshader -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| p5-gpu | 240 | 7.7 s | 0.032 | 1275 MB | 3.72 GB |
| p5-swiftshader | 240 | 27.3 s | 0.114 | 1304 MB | 3.71 GB |
<!-- /timings -->

## What went wrong

- Two 404 requests show in the log (a missing favicon-style request); they do not affect the frames.

## Licence

LGPL-2.1 (Processing Foundation). Used unmodified from npm as a library, which LGPL allows; our sketch stays ours.. Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: quick to sketch; huge community; deterministic with randomSeed.
- Weaknesses: LGPL (fine as a library, keep it unmodified); 2D only here.
- Scene types: quick explainers, counting arguments, simulations.
- Stage inputs and outputs: in `catalogue/p5/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/p5/` and
  `catalogue/p5/p5.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
