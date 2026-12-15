---
title: S03 · cpp-motion-guide previz + CPU style pass
summary: Episode 1 sample for method M03 (e01-06), 25.2 s, 1920x1080 at 30 fps.
tool: cpp-motion-guide (C++, MinGW), style_pass.py (NumPy), ffmpeg
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: Previz and animatics of 3D scenes on any CPU; a paper-cut look
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/s03_m03_cppguide.mp4
---

## What it is

cpp-motion-guide previz + CPU style pass. Best for: Previz and animatics of 3D scenes on any CPU; a paper-cut look.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py s03            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of e01-06 and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

- `events`: `{PY} -I {HOME}/make_events.py`
- `style`: `{PY} -I catalogue/cpp-motion-guide/style_pass.py {HOME}/film {WORK}/style.mp4` (C++ grey box (MinGW g++, CPU rasteriser) + numpy style pass)
- `labels`: `{PY} -I {HOME}/labels.py {WORK}/style.mp4 {WORK}/video.mp4` (ffmpeg drawtext, Inter)

### 3. Audio

Voice (am_michael), Stable Audio music cues C2 and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)



## Measured

| stage | time | peak RAM |
|---|---|---|
| audio | 3.1 s | 105 MB |
| render:events | 0.3 s | 4 MB |
| render:style | 278.1 s | 883 MB |
| render:labels | 7.4 s | 876 MB |
| encode | 16.9 s | 662 MB |

![Frame at 80 percent](guide/img/still3.jpg)
