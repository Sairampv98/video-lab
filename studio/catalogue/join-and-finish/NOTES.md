---
title: Join and finish: scene format, transitions, sound, grade and delivery
summary: How separate scene clips become one finished video. A closed list of 21 transitions in one scene format, a planner that puts the overlap on the right scene, a join that re-encodes only the blended frames, procedural cut sounds, a mix with one ducking rule at -14 LUFS, a numpy grade measured against Natron, captions, chapters, a manifest and an EDL. Shown on a 62 second reel with one boundary per transition.
tool: ffmpeg 9.0.2 (xfade, loudnorm, libass; run as a program), numpy, Kokoro (voice, Apache-2.0), Natron RB-2.6 (benchmark only)
group: Edit and assembly
licence: scripts are ours; ffmpeg is GPL and Natron is GPL, both run only as separate programs; Kokoro-82M is Apache-2.0; the cut sounds are maths, so they need no credit line
verdict: Ready to use for any video, not only ours. Every stage has a command and a test, the reel runs end to end in 930 s on this laptop with no GPU, the final file measures -14.0 LUFS and -1.0 dBTP, and the numpy grade matches Natron's look to SSIM 0.9992 (without grain). Two things stay open: film grain can only match Natron statistically, and the lens barrel is not checked against Natron.
hero: guide/img/reel_sheet_annotated.png
repo: none (our own scripts in studio/tools)
---

## What it is

The studio makes scenes one at a time: a Godot shot, a Manim animation, a page drawn in the browser. This layer joins
them into one video and finishes it. It knows nothing about the subject, so it makes any video. The stages are
separate scripts that talk through files, so you can run one, check its file, and run the next:

| Stage | Script | In | Out |
|---|---|---|---|
| Scene format | `tools/validate_scenes.py`, `tools/migrate_scenes.py` | `*.scenes.json` | `*.scenes.v1.json` |
| Plan | `tools/plan_timeline.py` | scenes, clip lengths | `timeline.json` |
| Join | `tools/join.py` | timeline, clips | `joined.mkv` (lossless) |
| Cut sounds | `tools/sfx_cuts.py` | timeline | whoosh, riser, boom, impact stems |
| Mix | `tools/mix.py` | voice lines, music, stems | `mix.wav` at -14 LUFS |
| Grade | `tools/grade.py` | joined video, a look file | `graded.mkv` |
| Captions | `tools/captions.py` | script, Kokoro timing | SRT, VTT, ASS, chapters, description |
| Deliver | `tools/deliver.py` | all of the above | MP4, 720p copy, manifest, EDL |

You need a terminal and the studio Python. Nothing here uses the GPU.

## How it works from first principles

**A transition is the join into the next scene.** In scene format v1 the `transition` of a scene describes how it
leaves and meets the next one. On the last scene it is the outro. The list is closed, so a misspelling is an error and
not a surprise: `cut`, `fade`, `dissolve`, `slide-left`, `slide-right`, `slide-up`, `slide-down`, `wipe-left`,
`wipe-right`, `wipe-up`, `wipe-down`, `fadeblack`, `fadewhite`, `hblur`, `whip`, `zoomblur`, `glitch`, `luma`, `flash`,
`dip` (with a colour) and `match`. `cut` and `match` are hard joins. `continues_into_next: true` forces a match cut
with no blend, because the next scene is the same shot carried on.

**The overlap belongs to the incoming scene.** A blend needs picture from both clips at once. The planner starts the
next scene early by the blend length, so the total video is shorter than the sum of the clips. It clamps the blend to
80 percent of the shorter clip, and can snap cuts to a bar of the music (`--bpm`). The old pipeline put the overlap
on the wrong scene for two boundaries (s02 and s06); `tests/test_plan_timeline.py` reproduces that case and the new
planner gets all 8 of 8 boundaries right.

**Handles are spare frames.** To blend two clips you need frames before the start and after the end that the viewer
will not see otherwise. If a clip has none, the join holds its first or last frame during the blend. That is fine for
a short dissolve and ugly for a whip. A stage that can seek (Godot with `--from/--to`, any web page with a seek(t)
function) can render real handles cheaply; recorded footage already has them; Blender and the Natron flagship cost
too much to re-render for a handle. The validator warns for every boundary where a hold will be used.

**Only the blend is re-encoded.** The join cuts each scene into a solo piece and each boundary into a window, writes
them lossless (FFV1), and glues them with the concat demuxer and `-c copy`. In the reel 1506 of 1848 frames are copied
and 342 are blended. The single lossy encode is the last one, in `deliver.py`.

**Two tiers of blend.** Fifteen types map to an ffmpeg `xfade` filter. Six (`whip`, `zoomblur`, `glitch`, `luma`,
`flash`, `dip`) are made in numpy by `tools/transitions.py`. The golden test blends two synthetic frames at u = 0.5
for every type and compares a hash, so a change in any look is noticed.

**One rule for ducking.** The music drops under the voice with a 30 ms attack and a 400 ms release, stored once as
`DUCK` in `tools/mix.py`. On the e01-01 voice and music, 30/400 let the music climb 4.2 dB in a pause, against 5.4 dB
for 40/600, and still ducked speech by 7.8 dB. Then a two-pass `loudnorm` brings the whole mix to -14 LUFS and -1 dBTP.
A voice line can start early (`vo_lead_s`, a J cut) or run on (`vo_trail_s`, an L cut).

## Step by step

### 1. Check or migrate the scene file

```bash
python -I tools/validate_scenes.py scripts/ep01.scenes.v1.json
python -I tools/migrate_scenes.py scripts/ep01.scenes.json --table D:/video-studio-out/join_mapping_table.md
```

The migration never touches the original. It found 19 different spellings in 53 scenes of the three episode files, and
18 scenes were ambiguous (for example "dissolve to dark" could be a `dip` or a `fadeblack`); each keeps the old text in
`x_orig_transition` so a person can check.

![The tests of the layer, run for this guide](guide/img/term_tests.png)

### 2. Plan the timeline

```bash
python -I tools/plan_timeline.py reel.scenes.v1.json --clips clips.json --fps 30 --out timeline.json
```

The reel gives `22 scenes, 19 blends, 61.60 s @ 30 fps`.

### 3. Join the picture

```bash
python -I tools/join.py timeline.json --out joined.mkv
```

57 s for 1848 frames at 1080p. Look at `joined.mkv.report.json` for the window of every boundary.

### 4. Cut sounds and the mix

```bash
python -I tools/sfx_cuts.py timeline.json --out sfx
python -I tools/mix.py --timeline timeline.json --voice-dir voice --stems sfx --out mix.wav --report mix.report.json
```

The reel has 21 sounds on 21 cuts. The mix reports `-14.0 LUFS` and `-1.0 dBTP`, and a warning if a voice line runs
into the next one (the first run did; the lines were shortened).

### 5. Grade

```bash
python -I tools/grade.py joined.mkv samples/join_reel/reel_look.json graded.mkv
```

The look file drives both this grader and the Natron graph, so you can compare them. See the next section.

### 6. Captions, then deliver

```bash
python -I tools/captions.py --timeline timeline.json --timing-dir voice --out D:/video-studio-out/join
python -I tools/deliver.py --video graded.mkv --audio mix.wav --timeline timeline.json --ass captions.ass --out-dir D:/video-studio-out/join --name transition_reel
```

`captions.py` writes SRT, VTT and ASS (an OFL font from `studio/fonts` for the burn-in), YouTube chapters, and a
description with the credit lines the models need (for example "Powered by Stability AI" when Stable Audio is used; the
reel only uses Kokoro, so none is required). `deliver.py` encodes the final MP4 and a 720p copy, then writes a
manifest (sha256 of every source, ffprobe of the result, encoder settings, wall time), a contact sheet and a CMX3600
cuts-only EDL with the transition as a comment.

### 7. The whole reel in one go

```bash
python -I samples/join_reel/make_reel.py
```

![The stages of the reel and what each took](guide/img/term_stages.png)

![The reel's contact sheet: one boundary for every transition type](guide/img/reel_sheet_annotated.png)

## Grade: numpy against Natron

The grade was benchmarked on a 1080p plate (e01-01), with the full look: warm grade, bloom, 2D overlay, vignette and
grain. Natron renders it with a graph of nine nodes (`catalogue/flagship/natron_graph.py`).

| What | numpy | Natron |
|---|---|---|
| Time per frame, full look | 0.66 s with PNG read and write (0.41 s in the reel video path) | 1.87 s low-RAM mode, 0.58 s fast mode |
| Peak RAM | about 650 MB | 1.5 GB low-RAM, 3.2 GB fast |

Match to Natron, over 26 frames (every 24th from frame 60), 8-bit:

| Step | SSIM | PSNR dB | Colour difference (Delta E 2000, mean) |
|---|---|---|---|
| Grade only | 1.0000 | 54.6 | 0.29 |
| + bloom | 0.9994 | 45.1 | 0.46 |
| + overlay | 0.9994 | 45.1 | 0.46 |
| + vignette | 0.9992 | 45.2 | 0.48 |
| Full, without grain | 0.9992 | 45.3 | 0.47 |
| Full, with grain on both | 0.9771 | 38.8 | 1.65 |

A Delta E under 1 is not visible to most people, so everything but the grain is a match. Grain is random: even Natron
against itself with a different grain gives SSIM 0.9909 and Delta E 1.03. The numpy grain copies the size, the
correlation between neighbouring pixels (0.49 against 0.49) and the per-channel strength of Natron's SeGrain, so it
looks the same but its pixels differ.

![Left: Natron. Middle: numpy. Right: the difference, times 8](guide/img/grade_contact_annotated.png)

**Verdict.** numpy takes over the grade (multiply and gamma, exact to under 1/255), the overlay merge, the vignette and
the bloom (a fitted approximation of Natron's multi-scale blur). Grain is a statistical match only. Lens distortion was
not benchmarked: the look has `k1 = 0`, so `lens_barrel` in `grade.py` is unchecked. Heavy graphs (Roto, Transform,
the real CImg bloom, LensDistortion) stay in Natron. Friction cannot render without a window, so it is for hand work
only.

## Common problems

- **A voice line runs into the next one.** `mix.py` warns with the scene id. Shorten the line or set a larger
  `vo_trail_s`.
- **A blend looks frozen at one side.** The boundary has no handle. Render a longer clip, or use a `cut`.
- **Quoting an ffmpeg filter path on Windows.** A drive letter and a comma inside a filter break it. See "ffmpeg under
  Windows: quoting notes" in `studio/ENV.md`.
- **Natron crashes on start.** Use RB-2.6 (`D:/video-studio-out/tools/natron-rb2.6`); 2.5.0 crashes here.

## What went wrong

- The first mix of the reel had five lines that ran into the next scene. The reel text was too long for 2.8 s clips.
- A boxed title style was needed: plain white titles were unreadable over scenes that already contain text.
- The grade decoder asked ffmpeg for frames with its default timing, which repeats the last frame; `graded.mkv` of the
  reel has 1849 frames instead of 1848. `deliver.py` encodes only the timeline length (`-t`), so the delivered file has 1848.
  The decoder now passes `-fps_mode passthrough`.

## Licence

The scripts are ours. ffmpeg (GPL) and Natron (GPL) run as programs and nothing of them is linked or copied. The cut
sounds are synthesised, so they carry no credit. Kokoro-82M is Apache-2.0.

## Verdict

Use it. The numbers above are from this laptop (15.4 GB, CPU only), measured, not estimated.
