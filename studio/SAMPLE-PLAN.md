# SAMPLE-PLAN: phase 2 (render one Episode 1 scene per method)

Goal: one finished sample per method, each a real scene of `scripts/ep01.scenes.json`, 20 to 45 s, 1920x1080 at 30 fps,
with Kokoro voice, Stable Audio music and SFX, mixed to -14 LUFS / -1 dBTP. The owner compares them side by side and picks
the methods for the full episodes. The flagship (M02) is the main sample and is built first.

Nothing in this file is rendered in phase 1.

## Order of work

1. Audio for all samples in one go (voice first, then music and SFX alone in memory).
2. Flagship sample (M02), because it exercises Godot, the overlay tool, Natron and the mix together.
3. The other samples, cheapest first, so a stop on the usage limit still leaves finished samples.
4. One comparison page `samples/index.html` with every sample, its method, timings and the owner's notes field.

## The samples

Times are machine time on this laptop, from measured seconds per frame (`catalogue/timings.jsonl`); "build" is the agent
time to write the page, scene or shot, which is the larger cost.

| # | Method | Ep1 scene | Length | Frames @30 | Render estimate | Build estimate | Notes |
|---|---|---|---|---|---|---|---|
| 1 | M02 Flagship (Godot + overlays + Natron) | e01-01 cold open + e01-02 title | 34.4 s | 1,032 | Godot beauty PNG 1,032 x 0.11 = 1.9 min; overlays (capture.mjs --png-dir) 1,032 x 0.06 = 1.0 min; Natron comp measured 1.82 s/f in low-RAM mode = 31 min in four chunks of 258 frames (or 0.56 s/f = 9.7 min in fast mode, which needs 4.5 GB free); encode 0.5 min. Total about 35 min (14 min in fast mode) | 3 h (dictionary shot, look tuning, comp graph) | the main sample |
| 2 | M01 Godot pretty | e01-13 find 63 | 41.5 s | 1,245 | PNG 1,245 x 0.11 = 2.3 min + encode 0.5 | 1 h (re-time find63 to the VO) | owner's round-2 shot, re-timed |
| 3 | M03 cpp-motion-guide + style pass | e01-06 guess the number | 26.3 s | 789 | 789 x (0.026 + 0.42) = 5.9 min | 1.5 h (film file) | CPU only; can run on the cloud box |
| 4 | M04 three.js toon | e01-03 the problem | 34.3 s | 1,029 | 1,029 x 0.044 = 0.8 min | 1.5 h | GLB loaded in three.js; or the finn-fern-3d look (0.036 s/f) |
| 5 | M05 Motion Canvas | e01-14 search 50 | 34.8 s | 1,044 | 1,044 x 0.035 = 0.6 min | 1.5 h | |
| 6 | M06 Manim | e01-08 first principle | 42.9 s | 1,287 | 1,287 x 0.058 = 1.2 min (warm cache, measured 0.037 to 0.058) | 1.5 h | run once cold before timing (cold peak 3.2 to 4.0 GB) |
| 7 | M07 anime.js | e01-04 attempt one | 27.2 s | 816 | 816 x 0.063 = 0.9 min | 0.5 h (extend existing page) | |
| 8 | M08 Konva | e01-07 halving table (canvas version) | 20.4 s | 612 | 612 x 0.032 = 0.3 min | 1 h | |
| 9 | M09 Two.js | e01-16 complexity (vector version) | 34.0 s | 1,020 | 1,020 x 0.056 = 1.0 min | 1 h | |
| 10 | M10 Lume CSS3D | e01-12 timeline, first 45 s | 45.0 s | 1,350 | 1,350 x 0.088 = 2.0 min | 1.5 h | |
| 11 | M11 Lottie | e01-09 + e01-10 (2D version) | 25.5 s | 765 | 765 x 0.066 = 0.8 min | 1.5 h | |
| 12 | M12 kinetic type | e01-17 closing, first 35 s | 35.0 s | 1,050 | 1,050 x 0.065 = 1.1 min | 1 h | |
| 13 | M13 code trace | e01-15 the code, first 45 s | 45.0 s | 1,350 | 1,350 x 0.052 = 1.2 min | 1 h | |
| 14 | M15 Rough.js whiteboard | e01-05 attempt two | 29.6 s | 888 | 888 x 0.056 = 0.8 min (measured) | 1 h (extend catalogue/roughjs) | licence MIT |
| 15 | M17 map | e01-12 opening: Philadelphia 1946 (20 s cut) | 20.0 s | 600 | 600 x 0.063 = 0.6 min (measured, paper map) | 1.5 h | Natural Earth, public domain; globe variant 0.039 s/f |
| 16 | M16 Blender EEVEE | thumbnail + end card stills | 3 stills | 3 | 3 x 24 s = 1.2 min (measured EEVEE still; Cycles CPU 80 s each) | 1 h (extend catalogue/blender/hero_still.py) | not a moving sample; runs alone (2.4 GB peak) |
| 17 | M14 GIF | 6 s loop cut from sample 7 | 6 s | 180 at 640 px | 2 s | 0.1 h | derivative |
| 18 | M18 Wan 2.2 b-roll | 2 clips for e01-01 on a free Colab T4 | 2 x 5 s | n/a | about 15 to 25 min of T4 time (see COLAB-PLAN) | 1 h | optional; needs the owner to connect Colab |

## Extra candidates measured in phase 1

These were rendered as short catalogue clips and can replace or join a sample above at almost no render cost
(all under 0.07 s a frame except the kurzgesagt-style zoom at 0.12):

| Tool | Ep1 scene it fits | Render for 30 s | Build |
|---|---|---|---|
| KaTeX lines | e01-08 first principle (static proof) | 900 x 0.053 = 0.8 min | 0.5 h |
| d3 chart | e01-16 complexity (n against log2 n) | 900 x 0.058 = 0.9 min | 0.5 h |
| Shiki magic-move | e01-15 the code (linear to binary) | 900 x 0.054 = 0.8 min | 0.5 h |
| finn-kurzgesagt look | e01-03 the problem (one word in a million) | 900 x 0.12 = 1.8 min | 1 h |
| tastecode end card | e01-17 closing, last 12 s | 360 x 0.054 = 0.3 min | 0.2 h |
| Blender Grease Pencil | e01-05 attempt two (ink version) | 900 x 0.6 = 9 min, in 48-frame pieces | 1 h |

Assembly of each sample (cuts, cross-fades, lower thirds, audio) can use `catalogue/moviepy/edit_demo.py` as the
template (0.21 s a frame, 1.7 GB peak) or plain ffmpeg `xfade` for speed.


## Audio for all samples

| Step | Tool | Work | Estimate |
|---|---|---|---|
| Voice | Kokoro (`tools/voice.py`) | about 1,000 words across the samples, 3x real time | 3 min |
| Music | Stable Audio music (`tools/sa_audio.py`) | 6 cues of 30 s, loop-crossfaded to length in the mix | 6 x 32 s + 8 s load = 3.5 min |
| SFX | Stable Audio SFX | about 30 events, batched in one process | 30 x 5 s + 8 s load = 2.7 min |
| Mix | `tools/mix.py` (ffmpeg loudnorm two-pass, sidechain) | 16 samples | 16 x 15 s = 4 min |

Stable Audio runs alone, only with at least 4.5 GB free, and never next to a render (it peaked at 3.8 GB).

## Total

- Machine time: renders about 60 min (the flagship comp alone about 31 min in low-RAM mode), audio about 13 min, encodes
  and mixes about 6 min: **about 1 hour 20 minutes**, in chunks under 10 minutes each (the flagship comp is split into
  258-frame ranges with `--first/--last`).
- Agent build time: about 22 hours of work in total, spread over several sessions; the flagship alone about 3 hours.
- Disk: PNG passes are about 2.5 MB a frame for beauty; the flagship's beauty + depth + overlays are about 6 GB on D:
  while it renders. Frame folders are deleted after the final encode.

## Flagship sample in detail (M02)

| Stage | Command (phase 2) | Input | Output |
|---|---|---|---|
| Script | `python -I tools/script_build.py scripts/src/ep01.py` | ep01.py | ep01.scenes.json |
| Voice | `python -I tools/voice.py --scenes scripts/ep01.scenes.json --ids e01-01,e01-02` | VO text | wav + word timing json |
| Music/SFX | `python -I tools/sa_audio.py --cue C1 --sfx book_thud,page_riffle,tick_soft,hit_soft` | prompts | wav |
| Shots | `python -I catalogue/godot/shots_from_scenes.py --scenes ... --ids e01-01,e01-02` (to write) | camera keys | shots_ep01.json entries |
| 3D plates | `python -I catalogue/godot/render_shot.py --shot dict_orbit --look pretty --pass beauty --format png --fps 30` and `--pass depth` | GLB, shots, look | PNG sequences |
| Overlays | `node tools/capture.mjs --page catalogue/flagship/overlay_e01-01.html --png-dir <out>/overlay` (Friction 1.0.0 has no headless render) | scenes text | PNG with alpha |
| Comp | `python -I catalogue/flagship/comp.py --plate <beauty>/frame########.png --overlay <overlay>/frame#####.png --first 0 --last 257 --out <comp>` (repeat per chunk) | PNG passes, look JSON | comp.ntp, PNG sequence |
| Finish | `python -I tools/mix.py ...` then ffmpeg encode | PNG + wav | mp4, -14 LUFS |

Checks before the owner sees it: frame count equals scene duration x 30, loudness report, a contact sheet of 12 frames,
no text smaller than 28 px, credits line present.
