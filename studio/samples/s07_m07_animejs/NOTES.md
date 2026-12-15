---
title: S07 · anime.js timeline on DOM/SVG
summary: Episode 1 sample for method M07 (e01-04), 25.4 s, 1920x1080 at 30 fps.
tool: anime.js 5.0.1 (paused timeline, seek), capture.mjs (Chrome, GPU off)
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: Counters, pointer walks, callouts, step tables
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/s07_m07_animejs.mp4
---

## What it is

anime.js timeline on DOM/SVG. Best for: Counters, pointer walks, callouts, step tables.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py s07            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of e01-04 and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

- `bundle`: `npx.cmd esbuild samples/s07_m07_animejs/page.src.js --bundle --format=esm --log-level=warning --external:/tools/* --external:../kit/kit.js --outfile=samples/s07_m07_animejs/page.js`
- `capture`: `node tools/capture.mjs --page samples/s07_m07_animejs/page.html --out {WORK}/video.mp4 --crf 14` (anime.js DOM, Chrome GPU off)

### 3. Audio

Voice (am_michael), Stable Audio music cues C2 and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)



## Measured

| stage | time | peak RAM |
|---|---|---|
| render:bundle | 0.8 s | 89 MB |
| render:capture | 43.6 s | 1088 MB |
| audio | 3.4 s | 173 MB |
| encode | 6.6 s | 664 MB |

![Frame at 80 percent](guide/img/still3.jpg)
