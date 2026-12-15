---
title: Race linear against binary search with smoothly changing numbers
summary: Two counters race: linear search checks climb to a million while binary search stops at 30. Ola smooths every number change.
tool: Ola 1.2.2
group: 2D motion (smooth numbers)
licence: MIT (Francisco Presencia)
verdict: One line per smooth number. Weak spot: needs the fake clock; forward-only.
hero: guide/img/still_annotated.png
clip: linear_vs_binary.mp4
repo: https://github.com/franciscop/ola
---

## What it is

Ola makes a number glide to its new value whenever you set it, with a smooth ease, using the clock to know how far along it is.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. Ola reads `performance.now()` itself, so on its own it would follow the wall clock and every render would differ.
3. `tools/vclock.js` replaces `performance.now`, `Date`, `requestAnimationFrame` and `setTimeout` with a clock that only moves when the page seeks; Ola then behaves deterministically.
4. Such pages are forward-only: to go back, capture reloads the page.

## Install

```bash
git clone --depth 1 https://github.com/franciscop/ola vendor/ola   # read the source before running anything
npm install --ignore-scripts ola
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/ola/scene.js` builds the scene and exposes `window.studio.seek(t)`: Two big counters, "check every item" against "halve each time", for n up to a billion.

### 3. Render

```bash
python -I tools/make_browser_asset.py ola --stills 3,7.9
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

An 8 s clip where one counter runs away and the other stays small.

![The same question, two very different counts](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: ola-nogpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| ola-nogpu | 240 | 14.8 s | 0.062 | 981 MB | 5.06 GB |
<!-- /timings -->

## What went wrong

- npm ships only `ola.min.js`, so the module import 404'd; the page imports the readable `vendor/ola/ola.js` instead.
- Digits overlapped while rolling; fixed with tabular figures.

## Licence

MIT (Francisco Presencia). Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: one line per smooth number.
- Weaknesses: needs the fake clock; forward-only.
- Scene types: counters, comparisons, scoreboards.
- Stage inputs and outputs: in `catalogue/ola/scene.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/ola/` and
  `catalogue/ola/linear_vs_binary.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
