---
title: Render a toon-shaded 3D binary search with three.js
summary: Sixteen 3D tiles; binary search for 63 with toon (cel) shading and outlines, rendered frame by frame from a seek page.
tool: three.js 0.187.0 (WebGL2 in Chrome)
group: 3D in the browser
licence: MIT (three.js authors)
verdict: Fast 3D on the laptop GPU (0.035 s a frame) with a clean cartoon look. Weak spot: no global illumination; Godot is the main 3D method.
hero: guide/img/still_annotated.png
clip: find63_toon.mp4
repo: https://github.com/mrdoob/three.js
---

## What it is

three.js is a JavaScript 3D library on top of WebGL. It manages meshes, materials, lights and cameras, and renders them on the GPU.

## How it works from first principles

1. Toon shading: `MeshToonMaterial` looks up light intensity in a small gradient texture with 3 steps, so shading falls into flat bands instead of a smooth ramp.
2. Outlines: three.js `OutlineEffect` draws each mesh a second time, pushed out along its normals, with only back faces in a dark colour (the inverted hull trick).
3. seek(t) sets every position and colour from t, renders once, and capture.mjs reads the canvas.

## Install

```bash
npm install --ignore-scripts three
```

## Steps

### 1. Render

```bash
bash catalogue/threejs-toon/make.sh   # runs measure.py + capture.mjs --grab canvas
```

## Result

![The real render transcript](guide/img/term_render.png)

![Toon-shaded frame](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: threejs-toon-gpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| threejs-toon-gpu | 240 | 8.4 s | 0.035 | 1072 MB | 4.28 GB |
<!-- /timings -->

240 frames at 0.030 to 0.035 s a frame on the Radeon iGPU, 1.07 GB peak (Chrome and ffmpeg).

## What went wrong

- Nothing failed in the final run.

## Licence

MIT (three.js authors).

## Verdict

- Strengths: fast; simple; huge ecosystem.
- Weaknesses: lighting is basic without extra work.
- Scene types: 3D diagrams, objects in space, quick 3D.
