---
title: S05 · Motion Canvas (headless driver)
summary: Episode 1 sample for method M05 (e01-14), 35.8 s, 1920x1080 at 30 fps.
tool: Motion Canvas 3.17 (PlaybackManager + Stage driven per frame), capture.mjs
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: Step-by-step algorithm walks with state tables
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/s05_m05_motioncanvas.mp4
---

## What it is

Motion Canvas (headless driver). Best for: Step-by-step algorithm walks with state tables.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py s05            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of e01-14 and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

- `bundle`: `npx.cmd esbuild samples/s05_m05_motioncanvas/page.src.tsx --bundle --format=esm --log-level=warning --jsx=automatic --define:process.env.NODE_ENV="production" --external:/tools/* --external:../kit/* --outfile=samples/s05_m05_motioncanvas/page.js`
- `capture`: `node tools/capture.mjs --page samples/s05_m05_motioncanvas/page.html --grab canvas --out {WORK}/video.mp4 --crf 14` (Motion Canvas canvas, headless driver)

### 3. Audio

Voice (am_michael), Stable Audio music cues C5 and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)



## Measured

| stage | time | peak RAM |
|---|---|---|
| audio | 4.4 s | 107 MB |
| render:bundle | 1.1 s | 93 MB |
| render:capture | 29.5 s | 1173 MB |
| encode | 7.4 s | 660 MB |

![Frame at 80 percent](guide/img/still3.jpg)
