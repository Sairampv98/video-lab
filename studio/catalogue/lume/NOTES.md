---
title: Lift the live half of an array in 3D with Lume cards
summary: Binary search halving shown as HTML cards in 3D perspective: the dead half sinks, the live half lifts.
tool: Lume 0.3.0-alpha.46
group: 2.5D (CSS 3D cards)
licence: MIT (LUME authors)
verdict: HTML text in 3D; no 3D engine. Weak spot: alpha-stage library; dependency pin needed.
hero: guide/img/still_annotated.png
clip: halve_3d.mp4
repo: https://github.com/lume/lume
---

## What it is

Lume provides custom HTML elements for 3D scenes (`lume-scene`, `lume-element3d`) that can render with CSS 3D transforms or WebGL.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. Each card is an HTML element placed in 3D with a CSS `matrix3d` transform; the browser composites it in perspective.
3. Lume updates on animation frames, so the page runs on `tools/vclock.js` and seeks forward only.
4. Cards are real HTML, so text is sharp and uses the channel fonts.

## Install

```bash
git clone --depth 1 https://github.com/lume/lume vendor/lume   # read the source before running anything
npm install --ignore-scripts lume
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/lume/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: 16 number cards on a table; each of three halvings sinks and dims the dead half until 63 lifts.

### 3. Render

```bash
python -I tools/make_browser_asset.py lume --stills 2.0,8.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 9 s clip of three halvings in perspective, ending on 63.

![The dead half sinks and dims in 3D](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: lume-nogpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| lume-nogpu | 270 | 23.8 s | 0.088 | 1072 MB | 4.94 GB |
<!-- /timings -->

## What went wrong

- `classy-solid` 0.4.4 broke `@lume/element` and 0.4.3 broke lume; an npm override pins 0.4.3 for `@lume/element` only.
- The WebGL box version looked wrong; the CSS3D cards replaced it. Cards clipped through the floor until lifted by a small z offset.

## Licence

MIT (LUME authors). Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: HTML text in 3D; no 3D engine.
- Weaknesses: alpha-stage library; dependency pin needed.
- Scene types: timelines in depth, cards, 2.5D arrays.
- Stage inputs and outputs: in `catalogue/lume/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/lume/` and
  `catalogue/lume/halve_3d.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
