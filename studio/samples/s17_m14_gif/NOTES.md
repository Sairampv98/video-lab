---
title: S17 · GIF loop cut from sample 7 (gifenc)
summary: Episode 1 sample for method M14 (cut from another sample), 11.5 s, 1920x1080 at 30 fps.
tool: gifenc 1.0.3 in Node (frame differencing)
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: Community posts, README loops
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/s17_m14_gif.mp4
---

## What it is

GIF loop cut from sample 7 (gifenc). Best for: Community posts, README loops.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py s17            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of the source sample and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

- `make`: `{PY} -I samples/s17_m14_gif/make.py` (cut from s07, gifenc 640 px 12 fps; no audio stage)

### 3. Audio

Voice (am_michael), Stable Audio music cues  and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)



## Measured

| stage | time | peak RAM |
|---|---|---|
| cut | 1.1 s | 841 MB |
| gifenc | 1.1 s | 314 MB |
| mp4 | 0.5 s | 369 MB |

![Frame at 80 percent](guide/img/still3.jpg)
