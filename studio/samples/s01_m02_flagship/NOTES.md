---
title: S01 · Flagship: Godot plates + overlay layer + Natron comp
summary: Episode 1 sample for method M02 (e01-01, e01-02), 32.0 s, 1920x1080 at 30 fps.
tool: Godot 4.8 Forward+ (stage look: fog shafts, glossy grid floor, dust), seek page captured as RGBA PNG, Natron RB-2.6 (grade, glow, light leak, vignette, lens, grain), ffmpeg
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: Hero beats: cold opens, title reveals, the 'aha' shot of each episode
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/s01_m02_flagship.mp4
---

## What it is

Flagship: Godot plates + overlay layer + Natron comp. Best for: Hero beats: cold opens, title reveals, the 'aha' shot of each episode.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py s01            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of e01-01, e01-02 and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

- `shot`: `{PY} -I {HOME}/shot.py`
- `godot`: `{PY} -I catalogue/godot/render_shot.py --shot s01 --look stage --format png --fps 30 --out {WORK} --shots {HOME}/shots.json --extra=--no-post --label s01-godot` (Godot beauty PNG, stage look)
- `overlay`: `node tools/capture.mjs --page samples/s01_m02_flagship/overlay.html --png-dir {WORK}/overlay` (overlay RGBA PNG)
- `natron-graph`: `{PY} -I catalogue/flagship/comp.py --plate {WORK}/s01_stage_forward_plus_beauty/frame########.png --overlay {WORK}/overlay/frame#####.png --out {WORK}/comp --look catalogue/flagship/looks/stage_night.json --fps 30 --extra {HOME}/comp_extra.json --label s01-natron --first 0 --last 960 --build-only`
- `natron-0`: `{PY} -I catalogue/flagship/comp.py --plate {WORK}/s01_stage_forward_plus_beauty/frame########.png --overlay {WORK}/overlay/frame#####.png --out {WORK}/comp --look catalogue/flagship/looks/stage_night.json --fps 30 --extra {HOME}/comp_extra.json --label s01-natron --first 0 --last 199 --render-only` (Natron low-RAM chunk)
- `natron-200`: `{PY} -I catalogue/flagship/comp.py --plate {WORK}/s01_stage_forward_plus_beauty/frame########.png --overlay {WORK}/overlay/frame#####.png --out {WORK}/comp --look catalogue/flagship/looks/stage_night.json --fps 30 --extra {HOME}/comp_extra.json --label s01-natron --first 200 --last 399 --render-only` (Natron low-RAM chunk)
- `natron-400`: `{PY} -I catalogue/flagship/comp.py --plate {WORK}/s01_stage_forward_plus_beauty/frame########.png --overlay {WORK}/overlay/frame#####.png --out {WORK}/comp --look catalogue/flagship/looks/stage_night.json --fps 30 --extra {HOME}/comp_extra.json --label s01-natron --first 400 --last 599 --render-only` (Natron low-RAM chunk)
- `natron-600`: `{PY} -I catalogue/flagship/comp.py --plate {WORK}/s01_stage_forward_plus_beauty/frame########.png --overlay {WORK}/overlay/frame#####.png --out {WORK}/comp --look catalogue/flagship/looks/stage_night.json --fps 30 --extra {HOME}/comp_extra.json --label s01-natron --first 600 --last 799 --render-only` (Natron low-RAM chunk)
- `natron-800`: `{PY} -I catalogue/flagship/comp.py --plate {WORK}/s01_stage_forward_plus_beauty/frame########.png --overlay {WORK}/overlay/frame#####.png --out {WORK}/comp --look catalogue/flagship/looks/stage_night.json --fps 30 --extra {HOME}/comp_extra.json --label s01-natron --first 800 --last 960 --render-only` (Natron low-RAM chunk)

### 3. Audio

Voice (am_michael), Stable Audio music cues C1 and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)

### 5. Ideas taken from the owner's flythrough

From `inputs/owner-flythrough/` (flythrough.gd and natron/build_comp.py, read before use): volumetric fog with two
spot-light shafts (blue and amber), a glossy floor with a glowing grid and screen-space reflections, dust motes,
the post shader (colour fringe, vignette, grain), a hand-held drift with a little banking, and in Natron a glow built
from the brights only, overlays read as straight alpha, keyed fades and a light leak. Kept from our own pipeline: the
stage-script structure, word-timed beats, the overlay page and the chunked Natron render.

Not taken: the flythrough's bright orb glow, which washed out its titles on the contact sheet; here the glow starts
at 0.62 brightness and the leak is keyed only across the title.

### 6. Layout rules from the review

Book on the left third while the callouts use the right third; for the title the camera drops so the book sits
blurred in the upper half and the title owns the lower third. Dust was shrunk (0.03 to 0.013 m) after the first comp
frames showed it as snow.


## Measured

| stage | time | peak RAM |
|---|---|---|
| render:shot | 0.3 s | 6 MB |
| render:godot | 136.6 s | 887 MB |
| render:overlay | 49.7 s | 573 MB |
| render:natron-graph | 9.5 s | 248 MB |
| render:natron-0 | 463.3 s | 1539 MB |
| audio | 3.7 s | 99 MB |
| render:natron-200 | 499.3 s | 1541 MB |
| render:natron-400 | 492.6 s | 1539 MB |
| render:natron-600 | 495.8 s | 1533 MB |
| render:natron-800 | 358.8 s | 1540 MB |
| encode | 77.9 s | 698 MB |

![Frame at 80 percent](guide/img/still3.jpg)
