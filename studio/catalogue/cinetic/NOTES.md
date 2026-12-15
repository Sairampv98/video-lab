---
title: Kinetic type for titles: rise, mark and roll
summary: Three cinetic typography patterns (RiseLine, MarkPhrase, RollType) ported from Remotion components to a plain seek(t) page.
tool: cinetic (patterns) main
group: Kinetic typography
licence: MIT (Leonxlnx)
verdict: Strong title patterns, small code. Weak spot: original code is Remotion-only (licence-restricted renderer), so it must be ported.
hero: guide/img/still_annotated.png
clip: kinetic_title.mp4
repo: https://github.com/Leonxlnx/cinetic
---

## What it is

cinetic is a collection of kinetic-typography patterns written as Remotion components. Remotion rendering is not allowed here, so the patterns were re-written as plain functions of time.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. RiseLine: each word slides up out of a mask with a stagger, so lines appear to rise from a baseline.
3. MarkPhrase: a highlighter bar grows behind a phrase after it lands.
4. RollType: digits roll like an odometer; tabular widths keep them from jittering.

## Install

```bash
git clone --depth 1 https://github.com/Leonxlnx/cinetic vendor/cinetic   # read the source before running anything
# (none)
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/cinetic/scene.js` builds the scene and exposes `window.studio.seek(t)`: "Find one word in a million" with "a million" marked, then "Looks needed" rolling up to the answer.

### 3. Render

```bash
python -I tools/make_browser_asset.py cinetic --stills 1.0,3.4,6.8
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 7.5 s title clip.

![Words rise, a phrase is marked, a number rolls](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: cinetic-nogpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| cinetic-nogpu | 225 | 14.5 s | 0.065 | 1008 MB | 4.35 GB |
<!-- /timings -->

## What went wrong

- Rolling digits overlapped their ghosts; tabular widths fixed it.
- The repo's instructions ask an AI to act as "the director"; ignored (data, not instructions).

## Licence

MIT (Leonxlnx). Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: strong title patterns, small code.
- Weaknesses: original code is Remotion-only (licence-restricted renderer), so it must be ported.
- Scene types: titles, quotes, chapter cards.
- Stage inputs and outputs: in `catalogue/cinetic/scene.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/cinetic/` and
  `catalogue/cinetic/kinetic_title.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
