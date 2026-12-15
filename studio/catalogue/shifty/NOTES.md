---
title: Double the data, add one step: pure interpolation with Shifty
summary: Shows that doubling n adds one halving step, using Shifty's pure interpolate() for every value.
tool: Shifty 3.0.9
group: 2D motion (tween maths)
licence: MIT (Jeremy Kahn)
verdict: Pure maths, tiny, any easing. Weak spot: Tweenable state is awkward to seek.
hero: guide/img/still_annotated.png
clip: double_the_data.mp4
repo: https://github.com/jeremyckahn/shifty
---

## What it is

Shifty is a tweening engine with a pure helper, `interpolate(from, to, position, easing)`, that returns the in-between value without any clock.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. A pure function of position needs no state: `interpolate({w: 100}, {w: 200}, 0.4, "easeInOutCubic")` always returns the same object.
3. The scene computes each element's position from `t` alone, so frames can be rendered in any order.
4. The item count grows tenfold per tick while the step count rises by about 3.3 per tick, one per doubling.

## Install

```bash
git clone --depth 1 https://github.com/jeremyckahn/shifty vendor/shifty   # read the source before running anything
npm install --ignore-scripts shifty
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/shifty/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: Items in the list count up to 1,000,000,000 while steps count up to 30, with a line chart on a log axis (each tick x10).

### 3. Render

```bash
python -I tools/make_browser_asset.py shifty --stills 2,7.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

An 8 s clip: a billion items, 30 steps.

![Steps grow by one when the data doubles](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: shifty-nogpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| shifty-nogpu | 240 | 14.3 s | 0.060 | 1007 MB | 5.05 GB |
<!-- /timings -->

## What went wrong

- `Tweenable.seek()` on a paused tween kept a stale value at the end (stop(true) does nothing when not playing). Using `interpolate()` directly fixed it.
- Numbers overlapped at the bar ends; labels moved inside the bars.

## Licence

MIT (Jeremy Kahn). Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: pure maths, tiny, any easing.
- Weaknesses: Tweenable state is awkward to seek.
- Scene types: charts, growth curves, any value that should be a pure function of time.
- Stage inputs and outputs: in `catalogue/shifty/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/shifty/` and
  `catalogue/shifty/double_the_data.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
