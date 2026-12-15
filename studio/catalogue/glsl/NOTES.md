---
title: Paint a glowing binary search with one fragment shader
summary: Sixteen glowing cells; the live range narrows to the target, all drawn per pixel by a GLSL shader.
tool: GLSL fragment shader WebGL2 (GLSL ES 3.00)
group: Shader backgrounds
licence: No third-party code. GLSL is an open standard.
verdict: Rich light for almost no cost on the GPU; one file. Weak spot: hard to debug; text and layout belong elsewhere; slow on SwiftShader.
hero: guide/img/still_annotated.png
clip: glsl.mp4
repo: https://registry.khronos.org/OpenGL/specs/es/3.0/GLSL_ES_Specification_3.00.pdf
---

## What it is

A fragment shader is a small program the GPU runs once for every pixel. It gets the pixel position and a few numbers (uniforms) and returns a colour.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. One triangle covers the screen, so `main()` runs for all 1920x1080 pixels each frame.
3. Each cell is a rounded box measured with a signed distance function: negative inside, positive outside. `smoothstep` on the distance gives a clean edge; `exp(-40 d)` gives the glow.
4. The range `lo..hi` is a smooth function of the uniform `u_t`, so seek(t) only sets `u_t` and draws once. Grain uses a hash of pixel and frame number, so it is seeded too.

## Install

```bash
# source read in node_modules/ (or the skill folder) before use; no clone needed
# (none: plain WebGL2 in Chrome)
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/glsl/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: Find cell 12 of 16: lo moves 0 to 8 to 12, hi moves 15 to 12, the amber middle cell follows, and the found cell turns teal. Night palette, vignette, grain.

### 3. Render

```bash
python -I tools/make_browser_asset.py glsl --grab canvas --cpu --stills 3.0,7.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

An 8 s background plate. It has no text: titles go on top in another layer.

![The live range narrows - the found cell turns teal](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: glsl-gpu, glsl-swiftshader -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| glsl-gpu | 240 | 14.2 s | 0.059 | 1018 MB | 4.03 GB |
| glsl-swiftshader | 240 | 45.1 s | 0.188 | 1159 MB | 3.85 GB |
<!-- /timings -->

## What went wrong

- The "found" colour first never appeared: its time test was `u_t - 5.5 >= 4.6`, which is past the clip. Fixed to `u_t >= 6.3`.
- Strong glow clipped to flat yellow; the glow on the middle cell was reduced.

## Licence

No third-party code. GLSL is an open standard.. Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: rich light for almost no cost on the GPU; one file.
- Weaknesses: hard to debug; text and layout belong elsewhere; slow on SwiftShader.
- Scene types: backgrounds, glows, abstract transitions.
- Stage inputs and outputs: in `catalogue/glsl/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/glsl/` and
  `catalogue/glsl/glsl.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
