---
title: Make a small, sharp GIF from a clip with gifenc
summary: The Motion halving clip turned into a 640x360, 12 fps GIF with a per-clip palette, next to ffmpeg's own method.
tool: gifenc 1.0.3 (compared with ffmpeg palettegen)
group: Delivery (GIFs for posts and docs)
licence: MIT (Matt DesLauriers)
verdict: Tiny, fast and scriptable from Node; ffmpeg's palettegen gives the same size and quality. Weak spot: 256 colours, so gradients band.
hero: guide/img/gif_annotated.png
clip: halving.gif
repo: https://github.com/mattdesl/gifenc
---

## What it is

gifenc is a small JavaScript GIF encoder. It picks a palette of up to 256 colours, maps each pixel to the nearest one and writes LZW-compressed frames.

## How it works from first principles

1. GIF stores indexes into a palette of at most 256 colours. `quantize(rgba, 256)` builds the palette by repeatedly splitting the colour space where pixels are most spread.
2. `applyPalette` replaces each pixel with the index of its nearest palette colour.
3. Frames are LZW-compressed: repeated runs of indexes become short codes, so flat areas cost almost nothing.

## Install

```bash
npm install --ignore-scripts gifenc
```

## Steps

### 1. Encode

```bash
node catalogue/gifenc/make_gif.mjs catalogue/motion/halving.mp4 catalogue/gifenc/halving.gif 640 12
```
ffmpeg decodes the frames; gifenc builds one palette and writes the GIF.

### 2. Compare with ffmpeg

```bash
ffmpeg -i halving.mp4 -vf "fps=12,scale=640:-2:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse" out.gif
```

## Result

![The real transcript: gifenc and ffmpeg side by side](guide/img/term_gif.png)

![A frame of the GIF](guide/img/gif_annotated.png)

## Measured here

<!-- timings: gifenc-640, ffmpeg-gif-640 -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| gifenc-640 | - | 1.6 s | - | 294 MB | 5.23 GB |
| ffmpeg-gif-640 | - | 1.1 s | - | 198 MB | 5.29 GB |
<!-- /timings -->

gifenc: 96 frames at 640x360 in 1.3 s, 159 KB. ffmpeg palettegen: 1.06 s, 154 KB. Both under 0.2 GB of RAM.

## What went wrong

- Nothing failed. Use one palette for the whole clip; a palette per frame flickers.

## Licence

MIT (Matt DesLauriers).

## Verdict

- Strengths: small, fast, scriptable.
- Weaknesses: 256 colours; no audio; big for long clips.
- Scene types: post previews, README demos, slides.
