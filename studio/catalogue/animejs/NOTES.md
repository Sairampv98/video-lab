---
title: Walk a pointer cell by cell with an anime.js timeline
summary: Attempt one of Episode 1 (linear search) as a paused anime.js timeline that is seeked frame by frame.
tool: anime.js 5.0.1
group: 2D motion (DOM/SVG tweens)
licence: MIT (Julian Garnier)
verdict: Timelines with labels and stagger; tiny; seek is exact. Weak spot: DOM screenshots need the GPU off; no 3D.
hero: guide/img/still_annotated.png
clip: linear_search.mp4
repo: https://github.com/juliangarnier/anime
---

## What it is

anime.js is a small JavaScript animation engine. You describe what changes (CSS properties, SVG attributes, numbers) and when, on a timeline; the library computes every in-between value.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. A timeline is a list of tweens, each with a start time, a duration and an easing. `createTimeline({autoplay: false})` builds it without starting it.
3. `tl.seek(ms)` evaluates every tween at that time: before its start a tween holds its first value, after its end its last value, in between `from + (to - from) * ease(u)`.
4. Because `seek` is a pure function of time, seeking frames in any order gives the same picture.

## Install

```bash
git clone --depth 1 https://github.com/juliangarnier/anime vendor/anime   # read the source before running anything
npm install --ignore-scripts animejs
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/animejs/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: 16 cells, a pointer that steps right every 0.45 s, a counter of checks and the red verdict "1,000,000 items? Up to 1,000,000 checks."

### 3. Render

```bash
python -I tools/make_browser_asset.py animejs --stills 3.2,7.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 8 s clip of the linear search: the pointer checks 13 cells and finds 63; checked cells grey out.

![Attempt one - checked cells grey out and the counter climbs](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: animejs-nogpu, animejs-swiftshader -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| animejs-nogpu | 240 | 15.1 s | 0.063 | 990 MB | 5.28 GB |
| animejs-swiftshader | 240 | 45.0 s | 0.188 | 1095 MB | 4.96 GB |
<!-- /timings -->

## What went wrong

- The first render took 1.2 to 1.5 s a frame: Chrome on the GPU path stalls when a DOM screenshot is read back. With `--disable-gpu` the same page renders at 0.06 s a frame (now the default for DOM pages).

## Licence

MIT (Julian Garnier). Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: timelines with labels and stagger; tiny; seek is exact.
- Weaknesses: DOM screenshots need the GPU off; no 3D.
- Scene types: pointer walks, counters, step tables, callouts.
- Stage inputs and outputs: in `catalogue/animejs/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/animejs/` and
  `catalogue/animejs/linear_search.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
