---
title: S14 · Rough.js whiteboard
summary: Episode 1 sample for method M15 (e01-05), 27.4 s, 1920x1080 at 30 fps.
tool: Rough.js 4.6.6 on SVG (seeded wobble, stroke draw-on), Caveat font, capture.mjs
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: Naive attempts and sketches, crossings-out
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/s14_m15_roughjs.mp4
---

## What it is

Rough.js whiteboard. Best for: Naive attempts and sketches, crossings-out.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py s14            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of e01-05 and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

- `bundle`: `npx.cmd esbuild samples/s14_m15_roughjs/page.src.js --bundle --format=esm --log-level=warning --external:/tools/* --external:../kit/kit.js --outfile=samples/s14_m15_roughjs/page.js`
- `capture`: `node tools/capture.mjs --page samples/s14_m15_roughjs/page.html --out {WORK}/video.mp4 --crf 14` (Rough.js SVG, Chrome GPU off)

### 3. Audio

Voice (am_michael), Stable Audio music cues C2 and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)



## Measured

| stage | time | peak RAM |
|---|---|---|
| audio | 3.6 s | 118 MB |
| render:bundle | 0.8 s | 92 MB |
| render:capture | 54.6 s | 1089 MB |
| encode | 12.3 s | 668 MB |

![Frame at 80 percent](guide/img/still3.jpg)
