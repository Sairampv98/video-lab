---
title: Generate a Lottie file in Python and play it frame by frame
summary: The hash machine of Episode 2 as a Lottie JSON written by a Python script and played by lottie-web.
tool: lottie-web 5.13.0
group: Vector animation files
licence: MIT (Airbnb / Bodymovin)
verdict: Portable files, small, crisp. Weak spot: hand-writing the JSON is verbose.
hero: guide/img/still_annotated.png
clip: hash_machine.mp4
repo: https://github.com/airbnb/lottie-web
---

## What it is

Lottie is a JSON format for vector animation (layers, shapes, keyframes). lottie-web plays it in a browser; the same file plays in apps.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. A Lottie file lists layers; each property is either static or a list of keyframes with Bezier easing handles.
3. `make_lottie.py` writes that JSON directly (no After Effects): shapes for the machine, text layers for names and hook numbers.
4. `anim.goToAndStop(frame, true)` shows any frame exactly.

## Install

```bash
git clone --depth 1 https://github.com/airbnb/lottie-web vendor/lottie-web   # read the source before running anything
npm install --ignore-scripts lottie-web
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/lottie-web/make_lottie.py` builds the scene and exposes `window.studio.seek(t)`: Names drop into the machine; the display shows the letter sum; the hook number comes out of the chute.

### 3. Render

```bash
python -I tools/make_browser_asset.py lottie-web --stills 1.2,4.5,6.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 7 s clip of SAI, RAVI and ANU going through the machine.

![A generated Lottie: name in, hook number out](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: lottie-web-nogpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| lottie-web-nogpu | 210 | 13.9 s | 0.066 | 991 MB | 4.84 GB |
<!-- /timings -->

## What went wrong

- Text layers were hidden behind their shape layer; in Lottie the first layer is on top, so text layers must come first.
- The page used top-level await and was "not ready"; `studioReady` is now a promise set synchronously.

## Licence

MIT (Airbnb / Bodymovin). Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: portable files, small, crisp.
- Weaknesses: hand-writing the JSON is verbose.
- Scene types: lower thirds, icons, reusable machines.
- Stage inputs and outputs: in `catalogue/lottie-web/make_lottie.py` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/lottie-web/` and
  `catalogue/lottie-web/hash_machine.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
