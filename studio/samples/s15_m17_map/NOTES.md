---
title: S15 · Paper atlas map (Natural Earth + d3-geo)
summary: Episode 1 sample for method M17 (e01-12), 19.0 s, 1920x1080 at 30 fps.
tool: d3-geo 3 + Natural Earth 1:110m (public domain), capture.mjs
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: Origin stories: places and dates
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/s15_m17_map.mp4
---

## What it is

Paper atlas map (Natural Earth + d3-geo). Best for: Origin stories: places and dates.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py s15            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of e01-12 and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

- `bundle`: `npx.cmd esbuild samples/s15_m17_map/page.src.js --bundle --format=esm --log-level=warning --external:/tools/* --external:../kit/* --outfile=samples/s15_m17_map/page.js`
- `capture`: `node tools/capture.mjs --page samples/s15_m17_map/page.html --out {WORK}/video.mp4 --crf 14` (d3-geo SVG, Chrome GPU off)

### 3. Audio

Voice (am_michael), Stable Audio music cues C4 and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)



## Measured

| stage | time | peak RAM |
|---|---|---|
| audio | 2.4 s | 97 MB |
| render:bundle | 0.8 s | 91 MB |
| render:capture | 142.4 s | 1203 MB |
| encode | 10.0 s | 656 MB |

![Frame at 80 percent](guide/img/still3.jpg)
