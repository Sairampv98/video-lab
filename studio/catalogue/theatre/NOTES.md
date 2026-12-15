---
title: Play hand-written keyframes with Theatre.js core
summary: Three plates pushed onto a stack and one popped, driven by Theatre.js keyframe JSON, with the keyframe lanes drawn under the stage.
tool: Theatre.js core 0.7.2
group: Keyframe timelines
licence: Apache-2.0 for @theatre/core. Theatre Studio (the editor) is AGPL-3.0 and is not installed or shipped.
verdict: Real keyframe curves without a timeline UI; tiny core. Weak spot: hand-written JSON is fiddly; the editor is AGPL.
hero: guide/img/still_annotated.png
clip: theatre.mp4
repo: https://github.com/theatre-js/theatre
---

## What it is

Theatre.js is a keyframe animation library. Its editor (Studio) saves a project state as JSON; the core library plays that JSON in any page.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. A track is a list of keyframes: position (seconds), value, and bezier handles for the curve to the next keyframe.
3. Between two keyframes the value is `left + (right - left) * bezier(u)`; with `connectedRight: false` it holds instead.
4. We write the JSON ourselves with a small `kf()` helper. `sheet.sequence.position = t` then `obj.value` gives the values for that frame, synchronously.

## Install

```bash
# source read in node_modules/ (or the skill folder) before use; no clone needed
npm install --ignore-scripts @theatre/core
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/theatre/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: Teal, blue and amber plates drop in turn, then the amber one lifts off and lands to the right under "pop()". Diamonds mark each keyframe and a red playhead moves.

### 3. Render

```bash
python -I tools/make_browser_asset.py theatre --stills 1.0,5.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

A 7 s stack clip with its own keyframe timeline.

![Keyframes in JSON - Theatre.js evaluates them at t](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: theatre-nogpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| theatre-nogpu | 210 | 13.6 s | 0.065 | 1002 MB | 3.91 GB |
<!-- /timings -->

## What went wrong

- The state format is not documented for hand-writing; its shape (`sheetsById.<sheet>.sequence.tracksByObject`, `definitionVersion 0.4.0`) was read from the core source.

## Licence

Apache-2.0 for @theatre/core. Theatre Studio (the editor) is AGPL-3.0 and is not installed or shipped.. Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: real keyframe curves without a timeline UI; tiny core.
- Weaknesses: hand-written JSON is fiddly; the editor is AGPL.
- Scene types: choreographed object moves, stacks, queues.
- Stage inputs and outputs: in `catalogue/theatre/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/theatre/` and
  `catalogue/theatre/theatre.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
