---
title: S16 · Blender EEVEE stills (thumbnail, end card)
summary: Episode 1 sample for method M16 (e01-17), 12.4 s, 1920x1080 at 30 fps.
tool: Blender 5.3 EEVEE (32 samples), ffmpeg zoompan
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: Thumbnails, end cards, rare hero stills
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/s16_m16_blender.mp4
---

## What it is

Blender EEVEE stills (thumbnail, end card). Best for: Thumbnails, end cards, rare hero stills.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py s16            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of e01-17 and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

- `thumb`: `C:/Program Files/Blender Foundation/Blender 5.3/blender.exe -b --factory-startup --python-exit-code 1 -P samples/s16_m16_blender/stills.py -- --mode thumb --out {OUT}/s16_thumbnail.png` (Blender EEVEE, 32 samples)
- `end`: `C:/Program Files/Blender Foundation/Blender 5.3/blender.exe -b --factory-startup --python-exit-code 1 -P samples/s16_m16_blender/stills.py -- --mode end --out {OUT}/s16_endcard.png` (Blender EEVEE, 32 samples)
- `video`: `{PY} -I {HOME}/make_video.py {OUT}/s16_thumbnail.png {OUT}/s16_endcard.png {WORK}/video.mp4` (ffmpeg zoompan + xfade)

### 3. Audio

Voice (am_michael), Stable Audio music cues C6 and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)



## Measured

| stage | time | peak RAM |
|---|---|---|
| audio | 1.6 s | 91 MB |
| render:thumb | 8.6 s | 1895 MB |
| render:end | 6.5 s | 1878 MB |
| render:video | 11.2 s | 938 MB |
| encode | 12.4 s | 654 MB |

![Frame at 80 percent](guide/img/still3.jpg)
