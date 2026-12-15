---
title: S12 · Kinetic type (cinetic patterns on seek(t))
summary: Episode 1 sample for method M12 (e01-17), 35.0 s, 1920x1080 at 30 fps.
tool: our cinetic port (RiseLine, MarkPhrase, RollType), term-style card, capture.mjs
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: Titles, quotes, chapter cards, closings and end cards
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/s12_m12_kinetic.mp4
---

## What it is

Kinetic type (cinetic patterns on seek(t)). Best for: Titles, quotes, chapter cards, closings and end cards.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py s12            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of e01-17 and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

- `bundle`: `npx.cmd esbuild samples/s12_m12_kinetic/page.src.js --bundle --format=esm --log-level=warning --external:/tools/* --external:../kit/* --outfile=samples/s12_m12_kinetic/page.js`
- `capture`: `node tools/capture.mjs --page samples/s12_m12_kinetic/page.html --out {WORK}/video.mp4 --crf 14` (DOM type, Chrome GPU off)

### 3. Audio

Voice (am_michael), Stable Audio music cues C6 and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)



## Measured

| stage | time | peak RAM |
|---|---|---|
| audio | 4.5 s | 109 MB |
| render:bundle | 1.1 s | 85 MB |
| render:capture | 59.9 s | 1096 MB |
| encode | 7.7 s | 664 MB |

![Frame at 80 percent](guide/img/still3.jpg)
