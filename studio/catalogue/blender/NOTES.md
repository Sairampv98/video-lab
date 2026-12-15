---
title: Build and render a Blender scene from a script - an EEVEE hero still and a Grease Pencil sketch
summary: Two headless Blender 5.3 jobs written as Python scripts. One builds a thumbnail scene around the Episode 3 plate dispenser and renders it with EEVEE (and Cycles for a CPU-only timing). The other draws a binary search with Grease Pencil strokes that grow frame by frame.
tool: Blender 5.3.1 (EEVEE on the Radeon iGPU; Cycles on the CPU) run with -b
group: 3D render (stills) and 2D ink animation
licence: Blender is GPL-2.0-or-later and runs here as a tool; renders and our scripts are ours (Blender's licence does not cover its output)
verdict: Good for a few beautiful stills (thumbnails, end cards) and for ink-style sketches; too heavy for long shots on this laptop. Weak spot: 2.1 to 2.4 GB peak RAM, so it runs alone, and EEVEE needs a GPU.
hero: guide/img/engines.png
clip: gp_sketch.mp4
repo: https://projects.blender.org/blender/blender
---

## What it is

Blender is a free 3D suite. With `-b` (background) it opens no window and runs a Python script against its full API,
so a whole scene can be built, lit and rendered by code. Grease Pencil is Blender's 2D drawing system: strokes made of
points that live in 3D space and render as ink lines.

## How it works from first principles

1. **Everything is data.** `bpy.data` holds meshes, materials, lights, cameras. The script starts from an empty file
   (`read_factory_settings(use_empty=True)`), so nothing depends on the user's settings.
2. **The cyclorama.** The floor is one mesh whose profile curves up into the wall (a quarter circle), with smooth
   shading, so the background has no horizon line, like a photo studio.
3. **Three-point light.** A big warm key light at the front left, a weak cool fill on the right and a rim light behind
   the prop that outlines its edges. Each area light is aimed with `to_track_quat`.
4. **EEVEE** rasterises on the GPU and averages 32 jittered samples for soft edges and shadows. **Cycles** traces
   light paths on the CPU: more physically exact glass, much slower.
5. **AgX** tone mapping turns scene light into screen colour without harsh clipping of the bright plates.
6. **Grease Pencil strokes as data.** Each stroke is a list of points with a position and a radius. Frame k stores a
   copy of every stroke cut to the fraction drawn by time k, so lines grow. The wobble is two slow sine waves along the
   line with seeded phases, so it wavers like a hand and is identical on every render.
7. **Flat ink needs no lights.** Grease Pencil layers react to scene lights by default; with no lights the colours
   came out almost black. `layer.use_lights = False` keeps the ink colours exact.

## Install

```bash
# Blender 5.3.1 was already installed: BLENDER in studio.env points to blender.exe. No add-ons, no MCP server.
```

## Steps

### 1. Hero still (EEVEE)

```bash
bash catalogue/blender/make.sh still
```

It imports `catalogue/sculta/plate_dispenser.glb`, scales it to 2.4 m, adds the cyclorama, lights, an OFL 3D title
(Inter Bold), and renders `$STUDIO_OUT/blender/hero_ep03.png`.

### 2. Grease Pencil clip, in two resumable pieces

```bash
bash catalogue/blender/make.sh gp
```

Frames 1 to 48, then 49 to 96, each in its own Blender process (an earlier round saw Blender crash after about 139
frames, so long renders are split). Existing PNGs are skipped, so a killed run resumes. ffmpeg holds the last frame
for 2 s, encodes, and the frame folder is deleted.

![The real transcript, shortened where 45 identical "Saved" lines were](guide/img/term_blender.png)

## Result

![EEVEE and Cycles renders of the same scene](guide/img/engines.png)

![Grease Pencil frames: drawing and finished](guide/img/gp_frames.png)

## Measured here

<!-- timings: blender-eevee-still, blender-cycles-cpu-still, blender-gp-1-48, blender-gp-49-96 -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| blender-eevee-still | 1 | 23.9 s | 23.912 | 2427 MB | 1.24 GB |
| blender-cycles-cpu-still | 1 | 79.8 s | 79.847 | 1875 MB | 2.04 GB |
| blender-gp-1-48 | 48 | 28.4 s | 0.591 | 2129 MB | 1.67 GB |
| blender-gp-49-96 | 48 | 29.5 s | 0.614 | 2101 MB | 1.69 GB |
<!-- /timings -->

EEVEE: 21 s render for one 1080p still with 32 samples (24 s with start-up), 2.4 GB peak, and free RAM fell to 1.2 GB.
Cycles on 4 CPU threads: 77 s for the same still, 1.9 GB peak. Grease Pencil: 0.53 to 0.61 s a frame on EEVEE,
2.1 GB peak per piece. Most of each Grease Pencil frame is EEVEE's per-render overhead, not the strokes.

## What went wrong

- `bpy.path.abspath()` resolves paths against the .blend file, which does not exist in a scripted scene; the font failed
  to load. `os.path.abspath()` fixed it.
- Blender exited with code 0 even though the script had raised an error. `--python-exit-code 1` makes a script error fail
  the run, so the measure records it.
- Grease Pencil colours came out nearly black until the layer's lighting was turned off.
- The first wobble (random per point) looked jagged; two slow sine waves look hand-drawn.
- Free RAM fell to 1.2 GB during the EEVEE still: run Blender alone.

## Licence

Blender is GPL-2.0-or-later, used as a tool. Its output and our scripts are ours. Fonts are OFL. The model is our
sculta model.

## Verdict

- Strengths: photographic stills with little code; Cycles for the best glass; Grease Pencil ink with exact control.
- Weaknesses: heavy RAM; EEVEE needs a GPU (Cycles CPU is 3.7 times slower here); per-frame overhead.
- Scene types: thumbnails, end cards, a few hero frames, ink sketches over 3D.
- Stage inputs and outputs: in a GLB and an OFL font; out PNG stills and an MP4, timings in `catalogue/timings.jsonl`.
