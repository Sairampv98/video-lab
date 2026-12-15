---
title: S02 · Godot 4.8 3D plate (stage look, HUD drawn by Godot)
summary: Episode 1 sample for method M01 (e01-13), 45.2 s, 1920x1080 at 30 fps.
tool: Godot 4.8 Forward+ Movie Maker, stage look, Godot CanvasLayer HUD, ffmpeg
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: Every 3D teaching beat: arrays, pointers, objects that move in space
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/s02_m01_godot.mp4
---

## What it is

Godot 4.8 3D plate (stage look, HUD drawn by Godot). Best for: Every 3D teaching beat: arrays, pointers, objects that move in space.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py s02            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of e01-13 and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

- `shot`: `{PY} -I {HOME}/shot.py`
- `godot`: `{PY} -I catalogue/godot/render_shot.py --shot s02 --look stage --format png --fps 30 --out {WORK} --shots {HOME}/shots.json --extra=--hud {HOME}/hud.json --label s02-godot` (Godot 4.8 Forward+, Movie Maker PNG)

### 3. Audio

Voice (am_michael), Stable Audio music cues C5 and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)



## Measured

| stage | time | peak RAM |
|---|---|---|
| audio | 5.5 s | 107 MB |
| render:shot | 0.3 s | 4 MB |
| render:godot | 302.5 s | 971 MB |
| encode | 127.1 s | 665 MB |

![Frame at 80 percent](guide/img/still3.jpg)
