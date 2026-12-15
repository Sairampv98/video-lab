---
title: Flagship look - Godot plates, an overlay layer and a Natron composite, with no clicks
summary: The channel's top-quality method. Godot renders lossless 3D plates, a seek-driven web page renders titles and callouts as PNG with alpha, and Natron (driven from Python, rendered headless) layers them and adds grade, glow, vignette, lens and grain. ffmpeg adds the mixed audio once at the end.
tool: Godot 4.8 + capture.mjs overlays (Friction for hand design) + Natron RB-2.6 + ffmpeg
group: Flagship method (3D + motion graphics + compositing)
licence: Godot MIT; Natron GPL-2.0 and Friction GPL-3.0, both run as tools; our scripts are ours
verdict: Works end to end headless. Natron costs 1.8 s a frame in its low-RAM mode (1.5 GB) or 0.56 s a frame at full speed (4.2 GB peak). Friction 1.0.0 cannot render without its window, so it is kept for hand-designed overlays only.
hero: guide/img/layers.png
clip: hero_comp_48f.mp4
repo: https://github.com/NatronGitHub/Natron
---

## What it is

Three tools, each doing one job:

- **Godot** renders the 3D plate of a shot (see `catalogue/godot`), as a PNG sequence: beauty, and if needed alpha and depth.
- **An overlay layer** holds the motion graphics: titles, callouts, lower thirds, kinetic type. The coordinator proposed
  **Friction** (a GPL 2D motion-graphics editor, a fork of enve). Its first official release cannot render from a command
  line (below), so the scripted overlays come from a seek-driven web page captured as **lossless PNG with alpha**
  (`tools/capture.mjs --png-dir`). Any 2D method of the studio can make that page (M05 Motion Canvas, M07 anime.js, M12 kinetic type).
- **Natron** is an open-source node compositor (like Nuke). It reads the layers, merges them, and adds the finish:
  grade, glow, vignette, lens distortion and film grain. Its graph is built by a Python script and rendered by
  `NatronRenderer`, with no window.
- **ffmpeg** muxes the mixed audio (`tools/mix.py`) and makes the only lossy file, the final MP4.

## How it works from first principles

1. **Layers.** A frame of the final video is a stack: the 3D plate at the back, motion graphics on top. Each layer pixel
   has a colour and a coverage (alpha). "A over B" is `A + (1 - alpha_A) * B` with premultiplied colours, which is what
   Natron's Merge node computes. Our overlay PNGs are straight alpha; Natron's PNG reader premultiplies them on read.
2. **Why separate tools.** The 3D renderer is good at light and shadow; a web page is good at text and layout; a
   compositor is good at the finish. Keeping them apart means a typo in a title re-renders only the overlay (0.06 s a
   frame), never the 3D plate.
3. **Lossless hand-offs.** Every file between tools is PNG. Each lossy encode throws detail away, and errors compound
   if a lossy file is decoded and encoded again; so only the last step is lossy.
4. **The finish, in order.** Grade (multiply per channel: slightly warm) and gamma, then a bloom (a blurred copy added
   back, mixed at 22 percent) for glow, then the overlays, then a vignette (a Grade through an inverted radial mask,
   darkening the corners 18 percent), a very small barrel distortion (`k1 = 0.006`), and film grain last so it sits on top
   of everything, like real film. All values live in `looks/warm.json`, so the comp look is swappable like the 3D look.
5. **Headless Natron.** `NatronRenderer -t natron_graph.py` runs a Python script inside Natron: it creates nodes
   (`app.createNode`), sets parameters, connects inputs (Merge input 0 is B, the back; input 1 is A, the front), saves a
   `.ntp` project, and quits. `NatronRenderer -w Write1 0-47 comp.ntp` then renders that project. The `.ntp` can also be
   opened in the Natron window to inspect or tweak the graph by hand.

## Install

Natron and Friction are run as tools (GPL); nothing is linked into our code.

```bash
# Friction 1.0.0 (official GitHub release): SHA512 and SHA256 both match the published files
curl -sSL -O https://github.com/friction2d/friction/releases/download/v1.0.0/friction-1.0.0-windows-x64.7z
curl -sSL -O https://github.com/friction2d/friction/releases/download/v1.0.0/friction-1.0.0-windows-x64.7z.sha512
sha512sum friction-1.0.0-windows-x64.7z
# Natron: the stable 2.5.0 Windows zip has no published checksum and crashed on this laptop (below);
# the official weekly build of the 2.6 branch publishes a .sha256 and works:
curl -sSL -O https://github.com/NatronGitHub/Natron/releases/download/natron-weekly/Natron-RB-2.6-Windows-x86_64-20261212-75d0ad9.zip
curl -sSL -O https://github.com/NatronGitHub/Natron/releases/download/natron-weekly/Natron-RB-2.6-Windows-x86_64-20261212-75d0ad9.zip.sha256
sha256sum Natron-RB-2.6-Windows-x86_64-20261212-75d0ad9.zip   # 4ff82942...e0008, same as the .sha256 file
```

Unzip each into its own folder under `D:\video-studio-out\tools\` and set `NATRON_RENDERER` in `studio.env`.

## Steps

### 1. Render the 3D plate as PNG

```bash
python -I catalogue/godot/render_shot.py --shot hero --look pretty --pass beauty --format png --from 100 --to 147
```

### 2. Render the overlay layer as PNG with alpha

```bash
node tools/capture.mjs --page catalogue/flagship/overlay_title.html --png-dir D:/video-studio-out/flagship/overlay --fps 24
```

The page has a transparent background; `--png-dir` tells Chrome to keep it transparent and writes one PNG per frame
(skipping frames already on disk, so a killed run resumes).

### 3. Build the comp in Python and render it headless

```bash
python -I catalogue/flagship/comp.py --plate "D:/video-studio-out/godot/hero_pretty_forward_plus_beauty/frame########.png" \
  --overlay "D:/video-studio-out/flagship/overlay/frame#####.png" --first 0 --last 47 \
  --out D:/video-studio-out/flagship/comp_test --mp4 D:/video-studio-out/flagship/comp_test.mp4
```

`comp.py` writes `comp.json`, runs `natron_graph.py` inside Natron to save `comp.ntp`, renders it with `-w Write1`, and
encodes the PNGs once. The `#` count in a file pattern is the frame-number padding.

![The whole chain in one transcript: plate, overlay, graph saved, Natron render](guide/img/term_run.png)

### 4. Add the audio and finish

`tools/mix.py` makes the mixed WAV at -14 LUFS; ffmpeg muxes it with the comp PNGs into the MP4 (phase 2).

## Result

`hero_comp_48f.mp4` is 48 frames of the hero shot with the "BINARY SEARCH" title, a lower third, warm grade, glow,
vignette and grain.

![Plate, overlay and the Natron result for the same frame](guide/img/layers.png)

## Measured here

<!-- timings: flagship-guide-plate, flagship-overlay-png, flagship-natron-hero48, flagship-natron-hero48-mid, flagship-natron-hero48-lowram -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| flagship-guide-plate | 12 | 2.1 s | 0.172 | 721 MB | 4.9 GB |
| flagship-overlay-png | 48 | 3.7 s | 0.076 | 505 MB | 5.16 GB |
| flagship-natron-hero48 | 48 | 27.0 s | 0.562 | 4158 MB | 1.4 GB |
| flagship-natron-hero48-mid | 48 | 72.8 s | 1.516 | 2071 MB | 3.67 GB |
| flagship-natron-hero48-lowram | 48 | 87.5 s | 1.823 | 1504 MB | 4.21 GB |
<!-- /timings -->

Per stage for one 1080p frame: Godot plate 0.11 s, overlay 0.06 s, Natron 0.56 s (fast, 4.2 GB peak, free RAM fell to
1.4 GB) or 1.52 s (2 parallel renders, 2.1 GB) or 1.82 s (low-RAM default, 1.5 GB). The bloom is the heaviest node.
A 34 s flagship scene (1,032 frames) is about 35 minutes in low-RAM mode, split into four chunks of under 10 minutes.

## What went wrong

- **Friction cannot render headless.** In Friction 1.0.0's `src/app/main.cpp` the renderer flag is hard-coded:
  `const bool isRenderer = false; // todo`. The only command-line argument is a project path, which opens the GUI.
  Its project files can in principle be generated (it imports XEV, a zip of XML files), but rendering still needs clicks.
  Friction stays a hand-design tool; for its designs to enter the pipeline without clicks, export them from Friction as
  animated SVG and capture them with a seek page (to test in phase 2).
- **Natron 2.5.0 crashed** (`NatronRenderer -t`, access violation) on this laptop, even with every OpenFX plug-in moved
  out and OpenGL disabled; its bundled Python 3.10 itself runs fine. The RB-2.6 weekly build works.
- **`-t` waits for input.** With a script, NatronRenderer then opens its interpreter; end scripts with `quit()` and run
  with stdin closed, or it hangs.
- **RAM.** Default settings render frames in parallel and peaked at 4.2 GB. `comp.py` passes
  `--setting nParallelRenders=1 --setting noRenderThreads=4 --setting maxRAMPercent=8` unless told otherwise.
- **Setting names** are not the labels in the GUI: list them with
  `NatronEngine.natron.getSettings().getParams()` (we did; see `dump_params.py` and `probe_plugins.py`).

## Licence

Godot MIT. Natron GPL-2.0 and Friction GPL-3.0 are used as separate programs; their output files carry no licence
obligation. The overlay page, fonts (OFL) and comp scripts are ours.

## Verdict

- Strengths: best finish of any method here; every stage is a command; the comp look is a JSON file; layers re-render separately.
- Weaknesses: Natron is CPU-only here and the slowest stage; the stable Natron release crashed; Friction needs clicks.
- Scene types: cold opens, title reveals, hero beats, end cards.
- Stage inputs and outputs: plate PNGs (Godot), overlay PNGs (capture.mjs), `looks/warm.json` in; `comp.json`,
  `comp.ntp`, comp PNGs and the MP4 out (`$STUDIO_OUT/flagship/`).
