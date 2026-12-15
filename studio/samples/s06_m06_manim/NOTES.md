---
title: S06 · Manim Community (Cairo, CPU)
summary: Episode 1 sample for method M06 (e01-08), 37.1 s, 1920x1080 at 30 fps.
tool: Manim CE 0.19.2 (Cairo), timeline-driven waits
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: Proofs, equations, trees and number lines
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/s06_m06_manim.mp4
---

## What it is

Manim Community (Cairo, CPU). Best for: Proofs, equations, trees and number lines.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py s06            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of e01-08 and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

- `manim`: `D:/video-studio-out/venvs/manim/Scripts/python.exe -I -m manim render -q h -r 1920,1080 --fps 30 --media_dir {WORK}/manim samples/s06_m06_manim/scene.py Limit` (Manim CE, Cairo, CPU)

### 3. Audio

Voice (am_michael), Stable Audio music cues C2 and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)



## Measured

| stage | time | peak RAM |
|---|---|---|
| audio | 4.4 s | 104 MB |
| render:manim | 35.3 s | 1463 MB |
| encode | 8.7 s | 671 MB |

![Frame at 80 percent](guide/img/still3.jpg)
