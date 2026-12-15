---
title: S04 · three.js toon (headless Chrome)
summary: Episode 1 sample for method M04 (e01-03), 33.6 s, 1920x1080 at 30 fps.
tool: three.js 0.187 in headless Chrome (GPU), 2D canvas labels, capture.mjs
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: Quick 3D diagrams beside 2D labels in the browser pipeline
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/s04_m04_threejs.mp4
---

## What it is

three.js toon (headless Chrome). Best for: Quick 3D diagrams beside 2D labels in the browser pipeline.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py s04            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of e01-03 and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

- `bundle`: `npx.cmd esbuild samples/s04_m04_threejs/page.src.js --bundle --format=esm --log-level=warning --external:/tools/* --external:../kit/* --outfile=samples/s04_m04_threejs/page.js`
- `capture`: `node tools/capture.mjs --page samples/s04_m04_threejs/page.html --grab canvas --out {WORK}/video.mp4 --crf 14` (three.js WebGL on the GPU (ANGLE), 2D text canvas)

### 3. Audio

Voice (am_michael), Stable Audio music cues C1 and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)



## Measured

| stage | time | peak RAM |
|---|---|---|
| audio | 4.2 s | 107 MB |
| render:bundle | 1.1 s | 92 MB |
| render:capture | 30.3 s | 1213 MB |
| encode | 13.1 s | 660 MB |

![Frame at 80 percent](guide/img/still3.jpg)
