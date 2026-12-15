---
title: Animate the bracket checker with Manim
summary: Episode 3's bracket checker: each open bracket drops a plate on a stack, each close bracket takes the top plate off; ( [ { } ] ) passes and ( ] fails.
tool: Manim Community 0.19.2 (Cairo renderer, CPU)
group: Maths and algorithm animation
licence: MIT (Manim Community); fonts OFL (Inter, JetBrains Mono)
verdict: The best tool here for exact, morphing diagrams and code-step animations; CPU only and slow to start cold. Weak spot: 3D and photoreal looks.
hero: guide/img/still_annotated.png
clip: brackets.mp4
repo: https://github.com/ManimCommunity/manim
---

## What it is

Manim is a Python library for mathematical animation. A scene is a Python class; `self.play(...)` animates objects (shapes and text) between states.

## How it works from first principles

1. Every object is a set of Bezier curves. An animation interpolates the curve points from the start shape to the end shape: `points(u) = start + (end - start) * rate(u)`.
2. The Cairo renderer draws each frame on the CPU and pipes raw frames to ffmpeg, so frame n is always the same picture.
3. `obj.animate.move_to(...)` turns a change of position into an animation; the stack is a Python list of plate objects, so the drawing and the algorithm share one data structure.
4. Text uses Pango with our OFL fonts; there is no LaTeX on this machine, so maths uses KaTeX pages instead.

## Install

```bash
python -m venv D:/video-studio-out/venvs/manim
D:/video-studio-out/venvs/manim/Scripts/pip install manim==0.19.2   # wheels only; ManimPango 0.7.1
```

## Steps

### 1. Write the scene

`catalogue/manim/brackets.py` defines `BracketCheck`: the input string, a cursor, a plate stack, and a verdict for `([{}])` and then `(]`.

### 2. Render

```bash
python -I tools/measure.py --label manim-cairo-cpu --frames 291 --res 1920x1080 -- \
  manim render -r 1920,1080 --fps 30 catalogue/manim/brackets.py BracketCheck
```

## Result

![The real render transcript](guide/img/term_render.png)

![Mid-check: the stack holds what is still open](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: manim-cairo-cpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| manim-cairo-cpu | 291 | 16.8 s | 0.058 | 641 MB | 4.42 GB |
<!-- /timings -->

Warm cache: 291 frames in 16.8 s (0.037 to 0.058 s a frame, 0.64 GB peak). A cold first render after a font change took 62 s and peaked at 3.2 GB, because Manim rebuilds its text cache.

## What went wrong

- DejaVu Sans Mono was the default code font but is not OFL; the scene now uses JetBrains Mono (OFL), converted from WOFF to TTF with tools/woff2sfnt.py.
- The cold render peaked at 3.2 GB and left 2.4 GB free; run Manim alone.

## Licence

MIT (Manim Community); fonts OFL (Inter, JetBrains Mono).

## Verdict

- Strengths: exact geometry and morphs; Python; deterministic.
- Weaknesses: CPU only (Cairo); cold start is heavy; no LaTeX installed.
- Scene types: algorithm steps, stacks, trees, proofs.
