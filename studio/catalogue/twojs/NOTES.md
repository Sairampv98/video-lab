---
title: Evaluate 2 + 3 x 4 with two stacks drawn by Two.js
summary: Episode 3's two-stack calculator: numbers and operators stack and combine to 14.
tool: Two.js 0.8.26
group: 2D vector
licence: MIT (Jono Brandel)
verdict: One API for SVG and canvas; simple. Weak spot: no built-in timeline.
hero: guide/img/still_annotated.png
clip: two_stacks.mp4
repo: https://github.com/jonobr1/two.js
---

## What it is

Two.js is a renderer-agnostic 2D drawing API: the same scene renders to SVG, canvas or WebGL.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. Shapes are created once; each frame sets their translation, opacity and text from `t`, then calls `two.update()`.
3. With the SVG renderer the output is crisp vector at any resolution; capture screenshots the page with the GPU off.

## Install

```bash
git clone --depth 1 https://github.com/jonobr1/two.js vendor/two.js   # read the source before running anything
npm install --ignore-scripts two.js
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/twojs/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: Two trays (numbers, operators), tiles dropping in as the expression is read, results combining.

### 3. Render

```bash
python -I tools/make_browser_asset.py twojs --stills 3.6,6.8,9.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 10.5 s clip ending on 14.

![Two stacks: numbers and operators](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: twojs-nogpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| twojs-nogpu | 315 | 17.5 s | 0.056 | 1008 MB | 4.92 GB |
<!-- /timings -->

## What went wrong

- The multiplication sign rendered as the letter x; it now uses the real glyph from Inter.
- A ghost of the previous expression stayed visible; it fades out now.

## Licence

MIT (Jono Brandel). Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: one API for SVG and canvas; simple.
- Weaknesses: no built-in timeline.
- Scene types: geometric diagrams, stacks, trees.
- Stage inputs and outputs: in `catalogue/twojs/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/twojs/` and
  `catalogue/twojs/two_stacks.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
