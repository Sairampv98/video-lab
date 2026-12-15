---
title: Zoom from one word to a million in the flat illustrated style
summary: A continuous log-space zoom from the word "zebra" out to 2,500 pages, in a deep-violet flat style with rim light and a cyan callout.
tool: finn-kurzgesagt look (our code) skill read 2026-12
group: Styles (flat illustrated explainer)
licence: Our code. The finn skill has no licence file, so it was a design reference only; its AI-generated plates were not used.
verdict: Big sense of scale with simple shapes; no assets. Weak spot: flat look needs a good illustrator eye; CPU rendering is slow.
hero: guide/img/still_annotated.png
clip: finn-kurzgesagt.mp4
repo: C:/Users/user/work/video-lab/skills/finn-kurzgesagt
---

## What it is

finn-kurzgesagt is an agent skill that recreates a famous flat illustrated explainer look. We kept its visual grammar and wrote our own engine.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. Camera scale uses `logLerp(260, 1.3, u)`: equal times give equal zoom ratios, so the zoom never seems to speed up or crawl.
3. Every page is drawn only if it is on screen, and its detail (lines, rim light, shadow) fades with its size on screen (level of detail).
4. Shapes are flat fills with a lighter top edge (rim light) and an offset dark copy (long soft shadow). The callout is drawn in screen space so it stays readable while the world zooms.

## Install

```bash
# source read in node_modules/ (or the skill folder) before use; no clone needed
# (none: plain Canvas 2D)
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/finn-kurzgesagt/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: "YOUR WORD" leader on the zebra entry, pull back through its page to a 50 x 50 grid of pages while the counter runs 1 word to 1,000,000 words, then "Find yours in 20 looks."

### 3. Render

```bash
python -I tools/make_browser_asset.py finn-kurzgesagt --grab canvas --cpu --stills 0.5,4.0,8.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 9 s zoom clip.

![One word - one page - 2,500 pages in one unbroken zoom](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: finn-kurzgesagt-gpu, finn-kurzgesagt-swiftshader -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| finn-kurzgesagt-gpu | 270 | 32.2 s | 0.119 | 1398 MB | 2.43 GB |
| finn-kurzgesagt-swiftshader | 270 | 458.5 s | 1.698 | 1473 MB | 1.92 GB |
<!-- /timings -->

## What went wrong

- SwiftShader (CPU) was far slower than the GPU here (1.7 s against 0.11 s a frame): thousands of rounded rectangles per frame.
- Canvas text first drew in a serif fallback; loading each font face with `document.fonts.load()` before the first frame fixed it.
- The skill demands AI image plates and edge-tts or ElevenLabs voices; none were used (rules: open models, Kokoro only).

## Licence

Our code. The finn skill has no licence file, so it was a design reference only; its AI-generated plates were not used.. Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: big sense of scale with simple shapes; no assets.
- Weaknesses: flat look needs a good illustrator eye; CPU rendering is slow.
- Scene types: scale reveals, counts, cold opens.
- Stage inputs and outputs: in `catalogue/finn-kurzgesagt/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/finn-kurzgesagt/` and
  `catalogue/finn-kurzgesagt/finn-kurzgesagt.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
