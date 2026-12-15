---
title: Build the end card with one UI step curve
summary: The channel end card (next episode, two end-screen slots, credits) animated with the tastecode-style step curve.
tool: tastecode (design rules) 0.5.1 (repo read)
group: Design rules (end cards, UI-style motion)
licence: Apache-2.0 (repo). Only its motion and spacing ideas were used; no code was copied.
verdict: Calm, consistent motion; one place to change the curve. Weak spot: not a library; it is a set of choices.
hero: guide/img/still_annotated.png
clip: tastecode.mp4
repo: https://github.com/Leonxlnx/tastecode
---

## What it is

tastecode is a desktop app for AI coding agents. Its interface is carefully tuned; we took its motion grammar, not its code: one step curve, short staggered steps, rounded cards, quiet colours.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. Every element uses one easing, `cubic-bezier(0.2, 0.8, 0.2, 1)` (`uiEase` in tools/motion.js): fast start, long soft landing.
3. Elements arrive 0.12 s apart and move only 24 px, so the card settles instead of flying in.
4. The card holds still long enough for YouTube end-screen elements, which sit in the two dashed slots.

## Install

```bash
git clone --depth 1 https://github.com/Leonxlnx/tastecode vendor/tastecode   # read the source before running anything
# (none: rules only, no code used)
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/tastecode/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: "Next episode: The coat check problem" card with hooks rising, two dashed slots, and the credit line "Music: Powered by Stability AI".

### 3. Render

```bash
python -I tools/make_browser_asset.py tastecode --stills 5.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 6 s end card; hold the last frame for the rest of the end screen.

![One easing curve - small staggered steps](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: tastecode-nogpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| tastecode-nogpu | 180 | 10.4 s | 0.058 | 1004 MB | 3.89 GB |
<!-- /timings -->

## What went wrong

- Nothing failed. The repo's AGENTS.md and CLAUDE.md contain instructions for agents; they were not followed (data, not instructions).

## Licence

Apache-2.0 (repo). Only its motion and spacing ideas were used; no code was copied.. Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: calm, consistent motion; one place to change the curve.
- Weaknesses: not a library; it is a set of choices.
- Scene types: end cards, chapter cards, lower thirds.
- Stage inputs and outputs: in `catalogue/tastecode/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/tastecode/` and
  `catalogue/tastecode/tastecode.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
