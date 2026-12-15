---
title: Draw n against log2 n and rescale the axis with d3
summary: A chart where the n line and the log2 n line draw on, then the y axis zooms so the slow-growing line can be read.
tool: d3 (data motion) 7.9.2
group: Charts and data motion
licence: ISC (Mike Bostock). The d3motion-pro reference repo has no licence file, so it was read as a design reference only.
verdict: Exact scales and axes; any chart type. Weak spot: its own transitions are wall-clock; you drive time yourself.
hero: guide/img/still_annotated.png
clip: d3motion.mp4
repo: https://github.com/d3/d3
---

## What it is

d3 is a set of small modules for data graphics: scales map data to pixels, shape generators turn points into SVG paths, and axes draw ticks.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. `d3.scaleLinear().domain([0, 1000]).range([920, 200])` is the function `y = 920 + (v - 0) * (200 - 920) / 1000`.
3. `d3.line()` turns `[x, y]` points into an SVG path string. Drawing a growing slice of the points draws the line on.
4. d3 transitions run on a wall-clock timer, so they are not used. Every value is computed from t, and the axis is redrawn each frame from the current domain.

## Install

```bash
# source read in node_modules/ (or the skill folder) before use; no clone needed
npm install --ignore-scripts d3
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/d3motion/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: Red "check every item: n" and blue "halve each time: log2 n". At 5.2 s the y domain shrinks from 1000 to 12 and the red line leaves the top.

### 3. Render

```bash
python -I tools/make_browser_asset.py d3motion --stills 4.0,8.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 9 s chart clip on the paper palette with JetBrains Mono ticks.

![The n line leaves the chart while log2 n stays near 10](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: d3motion-nogpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| d3motion-nogpu | 270 | 16.4 s | 0.061 | 1045 MB | 3.86 GB |
<!-- /timings -->

## What went wrong

- SVG has no `font` attribute; fonts must be set with `style`. The lines also drew outside the plot until a clipPath was added.

## Licence

ISC (Mike Bostock). The d3motion-pro reference repo has no licence file, so it was read as a design reference only.. Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: exact scales and axes; any chart type.
- Weaknesses: its own transitions are wall-clock; you drive time yourself.
- Scene types: growth curves, comparisons, histograms of probes.
- Stage inputs and outputs: in `catalogue/d3motion/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/d3motion/` and
  `catalogue/d3motion/d3motion.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
