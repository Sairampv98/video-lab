---
title: Assemble a cut in Python with MoviePy - cuts, cross-fades, a lower third and the mix
summary: The edit stage as one Python script. Three catalogue clips are trimmed and cross-faded, a lower third is laid on top, and the mixed hook audio is added, giving a 9.4 s 1080p MP4 at -14 LUFS.
tool: MoviePy 2.2.1 (own venv), system ffmpeg 9.0.2 through IMAGEIO_FFMPEG_EXE
group: Edit and assembly
licence: MoviePy MIT; its dependencies are MIT or BSD (imageio, imageio-ffmpeg, numpy, pillow, proglog, decorator, tqdm, python-dotenv)
verdict: The easiest way to script an edit with overlaps and titles. Weak spot: slow (0.21 s a frame on the CPU) and 1.7 GB peak, so long episodes are better joined with ffmpeg's concat and xfade directly.
hero: guide/img/edit_frames.png
clip: edit_demo.mp4
repo: https://github.com/Zulko/moviepy
---

## What it is

MoviePy is a Python library for video editing. It treats every clip as a function from time to an image, and every
edit as a new function built from old ones.

## How it works from first principles

1. **A clip is `get_frame(t)`.** Reading a file decodes frame t with ffmpeg; a text clip draws text with Pillow.
2. **Cutting** is `subclipped(a, b)`: the new clip's frame t is the old clip's frame a + t.
3. **A cross-fade** is a weighted mix: during the overlap, `frame = (1 - u) * A(t) + u * B(t)` with u going from 0 to 1.
   `concatenate_videoclips(..., padding=-0.5)` makes the clips overlap by 0.5 s; `CrossFadeIn(0.5)` sets u.
4. **Compositing** draws clips in order, each at its position and start time (the lower third starts at 0.4 s).
5. **Writing** asks the final clip for every frame t = n / 30 and pipes raw frames to ffmpeg with the audio track.

## Install

```bash
python -m venv D:/video-studio-out/venvs/moviepy
D:/video-studio-out/venvs/moviepy/Scripts/python -m pip install --only-binary :all: moviepy==2.2.1   # wheels only, no build scripts
```

MoviePy reads two settings from the environment: `FFMPEG_BINARY` and `IMAGEIO_FFMPEG_EXE` both point to the system
ffmpeg, so the ffmpeg binary bundled in the imageio-ffmpeg wheel is never run. MoviePy also calls python-dotenv,
which looks for a `.env` file in the folders above its own package; there is none on that path.

## Steps

### 1. Write the edit

`catalogue/moviepy/edit_demo.py`: the kurzgesagt-style zoom (0 to 3.2 s), the Rough.js whiteboard (4.4 to 8.0 s) and
the KaTeX proof (5.4 to 9.0 s), joined with 0.5 s cross-fades; the lower third "Episode 1 - The dictionary problem";
the hook mix from the audio-mix guide, faded in and out.

### 2. Render

```bash
IMAGEIO_FFMPEG_EXE=<ffmpeg.exe> FFMPEG_BINARY=<ffmpeg.exe> python -I tools/measure.py --label moviepy-edit -- \
  D:/video-studio-out/venvs/moviepy/Scripts/python.exe -I catalogue/moviepy/edit_demo.py --out $STUDIO_OUT/moviepy/edit_demo.mp4
```

![The real transcript](guide/img/term_edit.png)

## Result

![Three moments of the cut](guide/img/edit_frames.png)

The output is H.264 1920x1080 at 30 fps with AAC audio; ffmpeg's ebur128 measures it at -14.0 LUFS integrated.

## Measured here

<!-- timings: moviepy-edit -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| moviepy-edit | - | 61.7 s | - | 1701 MB | 2.22 GB |
<!-- /timings -->

282 frames in 58 s (0.21 s a frame), 1.7 GB peak. Each frame decodes up to two source videos, mixes them in numpy and
draws the text, all on the CPU.

## What went wrong

Nothing failed. The first plan used the bundled ffmpeg; it was switched to the system ffmpeg so only one ffmpeg build
is in use and no downloaded binary runs.

## Licence

MIT. Our script is ours.

## Verdict

- Strengths: readable edit scripts; overlaps, titles and audio in a few lines; pure Python.
- Weaknesses: slow and memory-hungry for long timelines; no GPU path.
- Scene types: sample reels, short promos, assembling 20 to 45 s samples in phase 2. For full episodes, ffmpeg concat
  with `xfade` and `acrossfade` is faster.
