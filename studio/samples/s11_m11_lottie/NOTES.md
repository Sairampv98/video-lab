---
title: S11 · Lottie JSON generated in Python, played by lottie-web
summary: Episode 1 sample for method M11 (e01-09, e01-10), 20.8 s, 1920x1080 at 30 fps.
tool: make_lottie.py (our generator), lottie-web 5.13 (SVG renderer, goToAndStop per frame), capture.mjs
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: Reusable vector assets (icons, lower thirds, reveals) that also play on the web
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/s11_m11_lottie.mp4
---

## What it is

Lottie JSON generated in Python, played by lottie-web. Best for: Reusable vector assets (icons, lower thirds, reveals) that also play on the web.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py s11            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of e01-09, e01-10 and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

- `lottie`: `{PY} -I samples/s11_m11_lottie/make_anim.py {HOME}/timeline.json samples/s11_m11_lottie/anim.json`
- `capture`: `node tools/capture.mjs --page samples/s11_m11_lottie/page.html --out {WORK}/video.mp4 --crf 14` (lottie-web SVG, Chrome GPU off)

### 3. Audio

Voice (am_michael), Stable Audio music cues C2, C3 and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)



## Measured

| stage | time | peak RAM |
|---|---|---|
| audio | 3.1 s | 117 MB |
| render:lottie | 0.3 s | 4 MB |
| render:capture | 33.2 s | 1084 MB |
| encode | 4.2 s | 660 MB |

![Frame at 80 percent](guide/img/still3.jpg)
