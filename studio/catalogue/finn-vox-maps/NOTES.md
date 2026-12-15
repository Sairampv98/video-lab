---
title: Binary search on a paper atlas map
summary: Find one country among 177 by asking east or west, north or south: each answer greys out half the map.
tool: finn-vox-maps look (our code) skill read 2026-12
group: Styles (editorial map)
licence: Our code with d3 (ISC) and Natural Earth 1:110m countries (public domain). The skill has no licence; it was a design reference only. Esri tiles and Wikimedia photos were not used.
verdict: Maps make halving visible; vector, sharp at any size. Weak spot: needs care with small countries at 1:110m.
hero: guide/img/still_annotated.png
clip: finn-vox-maps.mp4
repo: C:/Users/user/work/video-lab/skills/finn-vox-maps
---

## What it is

finn-vox-maps recreates an editorial documentary map look. We used its "printed atlas" mode: ivory paper, fine borders, a red dashed line and a word-by-word caption.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. d3-geo projects longitude and latitude with the Natural Earth projection; `geoPath` turns each country polygon into an SVG path.
3. Each question splits the remaining countries at the median centroid, which is a true halving, and keeps the side with the target.
4. Paper grain is an SVG `feTurbulence` noise layer over everything. The caption darkens word by word as if synced to the voice.

## Install

```bash
# source read in node_modules/ (or the skill folder) before use; no clone needed
npm install --ignore-scripts d3 (already installed)
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/finn-vox-maps/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: "Find one country: 177 to choose from", four questions (east, south, east, north style splits) down to about 11 countries, then a red pin on Kenya.

### 3. Render

```bash
python -I tools/make_browser_asset.py finn-vox-maps --stills 2.0,8.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 9 s map clip.

![Each question keeps half the map](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: finn-vox-maps-nogpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| finn-vox-maps-nogpu | 270 | 17.7 s | 0.066 | 1030 MB | 2.91 GB |
<!-- /timings -->

## What went wrong

- Natural Earth is public domain, not CC0. It is listed in ASSETS.md and raised as an open question.

## Licence

Our code with d3 (ISC) and Natural Earth 1:110m countries (public domain). The skill has no licence; it was a design reference only. Esri tiles and Wikimedia photos were not used.. Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: maps make halving visible; vector, sharp at any size.
- Weaknesses: needs care with small countries at 1:110m.
- Scene types: geography asides, partitions, regions.
- Stage inputs and outputs: in `catalogue/finn-vox-maps/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/finn-vox-maps/` and
  `catalogue/finn-vox-maps/finn-vox-maps.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
