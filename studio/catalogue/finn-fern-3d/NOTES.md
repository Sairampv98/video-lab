---
title: Show the coat check room as a dark 3D cutaway with callout tags
summary: A slow dolly into a cut-away cloakroom: bags land on hooks 9, 0 and 1, each with a tag that shows the letter sum.
tool: finn-fern-3d look (our code) skill read 2026-12
group: Styles (dark 3D cutaway documentary)
licence: Our code with three.js (MIT). The skill has no licence; design reference only. No satellite imagery or archival photos.
verdict: Cinematic with simple geometry; tags stay locked to 3D points. Weak spot: plain boxes need good light to look rich.
hero: guide/img/still_annotated.png
clip: finn-fern-3d.mp4
repo: C:/Users/user/work/video-lab/skills/finn-fern-3d
---

## What it is

finn-fern-3d recreates a dark investigative 3D documentary look: cutaway buildings, glowing pill titles, tags pinned to 3D points.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. The room is boxes in three.js with a warm spot light (soft shadows) and a cool rim light, fog and ACES tone mapping.
3. Callout tags are pinned to 3D points: `vector.project(camera)` gives the screen position every frame (worldToScreen).
4. The WebGL frame is copied into a 2D canvas and the pill title, tags and vignette are drawn on top, so capture grabs one canvas.

## Install

```bash
# source read in node_modules/ (or the skill folder) before use; no clone needed
npm install --ignore-scripts three (already installed)
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/finn-fern-3d/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: "THE COAT CHECK PROBLEM" pill, then ASHA to hook 9 (1+19+8+1 = 29), RAVI to hook 0 (50), DEV to hook 1 (31), and the rule "sum of letters, remainder after dividing by 10".

### 3. Render

```bash
python -I tools/make_browser_asset.py finn-fern-3d --grab canvas --cpu --stills 1.0,8.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 9 s cinematic cutaway.

![Each name goes straight to one hook](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: finn-fern-3d-gpu, finn-fern-3d-swiftshader -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| finn-fern-3d-gpu | 270 | 13.6 s | 0.050 | 1191 MB | 2.56 GB |
| finn-fern-3d-swiftshader | not run yet | | | | |
<!-- /timings -->

## What went wrong

- The skill asks for night satellite imagery and archival photos from the web; not used (licences unclear).

## Licence

Our code with three.js (MIT). The skill has no licence; design reference only. No satellite imagery or archival photos.. Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: cinematic with simple geometry; tags stay locked to 3D points.
- Weaknesses: plain boxes need good light to look rich.
- Scene types: rooms, machines, cutaways.
- Stage inputs and outputs: in `catalogue/finn-fern-3d/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/finn-fern-3d/` and
  `catalogue/finn-fern-3d/finn-fern-3d.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
