---
title: Halve a range with Motion springs and tweens
summary: The guess-the-number halving (100, 50, 25 ...) with Motion animations paused and driven by the frame clock.
tool: Motion 15.0.2
group: 2D motion (DOM/SVG tweens)
licence: MIT (Motion B.V.)
verdict: Springs, good defaults, controls API. Weak spot: the paused-controls pattern is not documented as a renderer use.
hero: guide/img/still_annotated.png
clip: halving.mp4
repo: https://github.com/motiondivision/motion
---

## What it is

Motion (formerly the vanilla core of Framer Motion) animates DOM, SVG and plain values with tweens or physical springs.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. `animate(element, keyframes, options)` returns controls; we pause them and set `controls.time = t` for each frame.
3. A spring has no fixed duration: Motion solves `x'' = -k (x - target) - c x'` ahead of time and samples it, so a seeked spring is still deterministic.
4. Each answer shrinks the next bar to half; the question count is a separate number animation.

## Install

```bash
git clone --depth 1 https://github.com/motiondivision/motion vendor/motion   # read the source before running anything
npm install --ignore-scripts motion
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/motion/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: Bars for 100, 50, 25, 13, 7, 4, 2, 1 shrink one answer at a time, and the count "7 questions, always".

### 3. Render

```bash
python -I tools/make_browser_asset.py motion --stills 2.5,7.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

An 8 s clip of the halving game: seven guesses, the bar halves each time.

![Each guess halves the live range](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: motion-nogpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| motion-nogpu | 240 | 13.5 s | 0.056 | 1003 MB | 5.05 GB |
<!-- /timings -->

## What went wrong

- Long labels wrapped at 1080p; fixed with `white-space: nowrap` and a measured width.

## Licence

MIT (Motion B.V.). Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: springs, good defaults, controls API.
- Weaknesses: the paused-controls pattern is not documented as a renderer use.
- Scene types: halving, range bars, springs on pointers.
- Stage inputs and outputs: in `catalogue/motion/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/motion/` and
  `catalogue/motion/halving.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
