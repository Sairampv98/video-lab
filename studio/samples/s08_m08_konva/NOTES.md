---
title: S08 · Konva canvas scene graph
summary: Episode 1 sample for method M08 (e01-07), 24.3 s, 1920x1080 at 30 fps.
tool: Konva 10.14 (Canvas 2D, toDataURL grab), capture.mjs (GPU)
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: Many moving objects, bars and tables that change fast
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/s08_m08_konva.mp4
---

## What it is

Konva canvas scene graph. Best for: Many moving objects, bars and tables that change fast.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py s08            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of e01-07 and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

- `bundle`: `npx.cmd esbuild samples/s08_m08_konva/page.src.js --bundle --format=esm --log-level=warning --external:/tools/* --external:../kit/kit.js --outfile=samples/s08_m08_konva/page.js`
- `capture`: `node tools/capture.mjs --page samples/s08_m08_konva/page.html --grab canvas --out {WORK}/video.mp4 --crf 14` (Konva canvas, GPU, toDataURL)

### 3. Audio

Voice (am_michael), Stable Audio music cues C2 and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)



## Measured

| stage | time | peak RAM |
|---|---|---|
| audio | 3.4 s | 114 MB |
| render:bundle | 1.1 s | 90 MB |
| render:capture | 23.9 s | 1236 MB |
| encode | 5.4 s | 655 MB |

![Frame at 80 percent](guide/img/still3.jpg)
