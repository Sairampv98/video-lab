---
title: Trace binary search code line by line with an AffectUI CodeBlock
summary: The binary search function with a highlight that follows the walk-through and live values of low, mid and high.
tool: AffectUI main
group: Code walkthrough (React)
licence: MIT (Florian Hoeller)
verdict: Real React components; easy to restyle. Weak spot: React adds weight; one render per frame.
hero: guide/img/still_annotated.png
clip: code_trace.mp4
repo: https://github.com/adfects/affectui
---

## What it is

AffectUI is a React component library; its CodeBlock renders highlighted code. We use it as the code panel of the code beat.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. React renders the component tree for a given state; `flushSync` makes React finish rendering before the frame is grabbed.
3. The state for frame `t` (highlighted line, variable values) is computed from `t` alone.
4. esbuild bundles the JSX page (`--jsx=automatic`), so no React build tooling is needed.

## Install

```bash
git clone --depth 1 https://github.com/adfects/affectui vendor/affectui   # read the source before running anything
# (vendor source) + react 19.3.1
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/affectui/scene.src.jsx` builds the scene and exposes `window.studio.seek(t)`: Python `binary_search` on the left, low/mid/high values on the right, the three classic bugs pinned.

### 3. Render

```bash
python -I tools/make_browser_asset.py affectui --stills 3.0,7.6
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 10.6 s clip of the code trace for find 63.

![The highlight follows the walk-through; values update beside the code](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: affectui-nogpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| affectui-nogpu | 319 | 16.7 s | 0.052 | 974 MB | 4.95 GB |
<!-- /timings -->

## What went wrong

- Font ligatures turned `<=` into one glyph; ligatures are off for teaching code.
- Label widths and the highlight theme were adjusted for 1080p.

## Licence

MIT (Florian Hoeller). Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: real React components; easy to restyle.
- Weaknesses: React adds weight; one render per frame.
- Scene types: code beats, UI mock-ups.
- Stage inputs and outputs: in `catalogue/affectui/scene.src.jsx` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/affectui/` and
  `catalogue/affectui/code_trace.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
