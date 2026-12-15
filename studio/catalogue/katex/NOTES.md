---
title: Typeset the log2 n bound with KaTeX, one line at a time
summary: The proof that halving needs about log2 n questions, typeset with KaTeX and revealed line by line.
tool: KaTeX 0.19.1
group: Maths typesetting
licence: MIT (Khan Academy and contributors); fonts in the package are OFL
verdict: Fast and synchronous; exact TeX layout; no browser maths engine needed. Weak spot: no animation between formulas (use Manim for morphs).
hero: guide/img/still_annotated.png
clip: katex.mp4
repo: https://github.com/KaTeX/KaTeX
---

## What it is

KaTeX turns TeX maths into HTML and CSS. It does the layout itself, synchronously, so the formula is ready the moment the string is rendered.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. `katex.renderToString(tex)` parses the TeX into a tree, lays out boxes (fractions, superscripts, spacing) with TeX's own rules, and returns HTML spans with exact positions in em units.
3. It needs its CSS and its own fonts (KaTeX_Main, KaTeX_Math and others), which ship with the package.
4. Each line is a normal DOM element, so it can fade and rise like any other element; `\colorbox` highlights the key term.

## Install

```bash
# source read in node_modules/ (or the skill folder) before use; no clone needed
npm install --ignore-scripts katex
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/katex/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: "after k answers: at least n/2^k options left", then 2^k >= n, then k >= log2 n highlighted, then n = 10^6 gives k = 20.

### 3. Render

```bash
python -I tools/make_browser_asset.py katex --stills 8.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 9 s maths reveal on the paper palette.

![Each answer can rule out at most half - so k >= log2 n](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: katex-nogpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| katex-nogpu | 270 | 15.2 s | 0.056 | 1016 MB | 3.89 GB |
<!-- /timings -->

## What went wrong

- The thin space `\;` came through as a literal semicolon after a shell edit lost one backslash; `\quad`, checked in the bundle, fixed it.

## Licence

MIT (Khan Academy and contributors); fonts in the package are OFL. Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: fast and synchronous; exact TeX layout; no browser maths engine needed.
- Weaknesses: no animation between formulas (use Manim for morphs).
- Scene types: inequalities, cost formulas, small proofs.
- Stage inputs and outputs: in `catalogue/katex/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/katex/` and
  `catalogue/katex/katex.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
