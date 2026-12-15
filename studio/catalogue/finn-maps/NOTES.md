---
title: Spin a 3D globe and narrow in on one city
summary: A three.js globe with glowing coastlines turns and dives to Nairobi while rings halve in size around it.
tool: finn-maps look (our code) skill read 2026-12
group: Styles (3D globe)
licence: Our code with three.js (MIT), d3 (ISC) and Natural Earth land (public domain). The skill has no licence; design reference only. No Esri imagery.
verdict: Strong opener; real geography from a tiny file. Weak spot: 1:110m coasts get soft when very close.
hero: guide/img/still_annotated.png
clip: finn-maps.mp4
repo: C:/Users/user/work/video-lab/skills/finn-maps
---

## What it is

finn-maps builds vertical geography shorts around a spinning 3D globe. We kept the globe, glow and badge ideas, in 16:9.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. Natural Earth land is drawn with d3 into a 4096 x 2048 equirectangular canvas (ocean, land, glowing coast) and used as the sphere's texture.
3. A city at (lon, lat) maps to the sphere point the texture puts it on; the globe turns by `-atan2(x, z)` so that point faces the camera.
4. A back-side shader shell adds the atmosphere rim. Labels are projected to the screen and drawn in a 2D canvas over the WebGL frame.

## Install

```bash
# source read in node_modules/ (or the skill folder) before use; no clone needed
npm install --ignore-scripts three d3 (already installed)
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/finn-maps/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: Globe spins in a star field, dives toward East Africa; five rings, each half the radius of the last, close on NAIROBI 1.3 S 36.8 E.

### 3. Render

```bash
python -I tools/make_browser_asset.py finn-maps --grab canvas --stills 2.0,8.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 9 s globe clip.

![Rings halve around one point - a search narrowing on a globe](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: finn-maps-gpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| finn-maps-gpu | 270 | 12.2 s | 0.045 | 1536 MB | 1.9 GB |
<!-- /timings -->

## What went wrong

- Canvas text drew in a serif fallback in the first frames: the 2D canvas does not wait for web fonts. `document.fonts.load()` for each face before the first frame fixed it.
- The SwiftShader (CPU) pass was refused by the free-RAM guard (under 3 GB free: other programs were using the memory), so only the GPU timing is recorded.
- The skill tells the agent to use edge-tts or ElevenLabs voices and Esri tiles; none were used.

## Licence

Our code with three.js (MIT), d3 (ISC) and Natural Earth land (public domain). The skill has no licence; design reference only. No Esri imagery.. Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: strong opener; real geography from a tiny file.
- Weaknesses: 1:110m coasts get soft when very close.
- Scene types: openers, where-in-the-world asides.
- Stage inputs and outputs: in `catalogue/finn-maps/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/finn-maps/` and
  `catalogue/finn-maps/finn-maps.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
