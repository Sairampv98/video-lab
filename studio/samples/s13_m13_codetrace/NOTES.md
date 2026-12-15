---
title: S13 · Code trace (Shiki colours, line highlight, live variables)
summary: Episode 1 sample for method M13 (e01-15), 45.1 s, 1920x1080 at 30 fps.
tool: Shiki 4.6 (editor-exact tokens), our trace page, capture.mjs
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: Code beats: the line the voice names is the line that lights
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/s13_m13_codetrace.mp4
---

## What it is

Code trace (Shiki colours, line highlight, live variables). Best for: Code beats: the line the voice names is the line that lights.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py s13            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of e01-15 and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

- `bundle`: `npx.cmd esbuild samples/s13_m13_codetrace/page.src.js --bundle --format=esm --log-level=warning --external:/tools/* --external:../kit/* --outfile=samples/s13_m13_codetrace/page.js`
- `capture`: `node tools/capture.mjs --page samples/s13_m13_codetrace/page.html --out {WORK}/video.mp4 --crf 14` (Shiki DOM, Chrome GPU off)

### 3. Audio

Voice (am_michael), Stable Audio music cues C5 and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)



## Measured

| stage | time | peak RAM |
|---|---|---|
| audio | 5.0 s | 98 MB |
| render:bundle | 0.8 s | 89 MB |
| render:capture | 80.0 s | 1094 MB |
| encode | 11.0 s | 655 MB |

![Frame at 80 percent](guide/img/still3.jpg)
