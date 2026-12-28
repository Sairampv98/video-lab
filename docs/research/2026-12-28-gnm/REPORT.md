# Google GNM, every part tested for video-lab, 28 December 2026

SAI asked to test how each part of https://github.com/google/GNM could be used in video-lab, and sent the 7 model files. Research only:
nothing in video-lab's tools or setup changed. Machine: the cloud computer, Ubuntu 24.04, 4 CPUs, 15 GB, no graphics card, Python 3.13.
Marks: **[measured]** here, **[read]** in their code or model cards only, **[guess]** my estimate.
Every test picture is a made-up GNM head or body: no photo or video of a real person was used (GNM's own sample photos and videos were left out).

## Summary

1. All 7 model files arrived whole (3.66 GB); the 3 that video-lab already uses match its sha256. The other 4 could not be checked against
   Google's copies, because Hugging Face is closed to this machine; their sha256 are kept in `setup_gnm.py`. [measured]
2. Head, OpenXR head and body make a new person or a new expression in 1 to 4 ms on the CPU; the body poses in 8.5 ms a frame. [measured]
3. The small landmark finder (33 MB) reads one face in 0.08 s; the large one (1.6 GB) in 7 s, 40 % more exact, with 3.4 GB of memory. [measured]
4. GMR guesses a whole head from one picture in 1.8 s (5.9 GB of memory): 1.8 mm from the truth on our test heads, against 3.1 mm for the
   average head. [measured]
5. GNM's own fitter takes 105 s a picture (7.6 GB) and was no closer than GMR alone on our test heads (1.9 to 2.3 mm against 1.5 to 1.6). [measured]
6. The expression mapper turns GNM's 383 expression numbers into 68 named OpenXR shapes in 0.3 ms, a little closer (0.95 mm) than the
   clipped least squares that does that job in video-lab today (1.08 mm). [measured]
7. The expression sampler (inside GNM's code, 1.5 MB) gives 20 named expressions, happy, surprise, wink and snarl among them, in 1.2 ms. [measured]
8. The body's 88-joint twist rig keeps a wrist round at a 149 degree twist where plain skinning pinches it to a thin neck. [measured]
9. Verdicts: head, OpenXR head, small landmark finder, mapper, expression sampler **USE**; body, large landmark finder, GMR **USE PARTS**;
   fitter **IDEAS ONLY**. The best new use: face tracking from a video of SAI's own face to drive the 52 ARKit shapes of our characters. [guess]
10. One command sets it all up (`setup_gnm.py`, measured 1 min 47 s here) and one runs every test (`run_all.py`); see "Run it yourself".

## The parts

| Part | File, size | What it gives | Runs here | Verdict |
|---|---|---|---|---|
| GNM Head | `gnm-v4 v4_0/gnm_head.npz`, 54 MB (150 MB in memory) | 17,821 points with eyeballs, teeth, tongue; 253 shape and 383 expression numbers; 4 joints (neck, head, 2 eyes) | yes, numpy only, 1.3 to 2.4 ms a head [measured] | **USE** (in use since 25 Dec) |
| GNM OpenXR Head | `gnm_openxr_head.npz`, 34 MB (55 MB) | the same mesh, 126 shape numbers, 68 named expressions (jaw_drop, lip_corner_puller_l ...) | yes, numpy only [measured] | **USE** (in use, for the ARKit names) |
| GNM Body (preview) | `gnm_body.npz`, 79 MB (373 MB) | body, head and hands, 37,105 points; 352 shape numbers (61 bone lengths), 383 expressions shared with the head; 64 joints, 4 per finger; 88-joint twist rig | yes, 3.5 ms a body, 8.5 ms posed [measured] | **USE PARTS** |
| GLR small | `glr-v4 .../glr_head_small`, 33 MB | 729 face points (663 face, 66 tongue) and how sure it is of each, from a 448 px crop | yes, 0.08 s a pass, 3.4 s with its own face search, 347 MB [measured] | **USE** (in use) |
| GLR large | `.../glr_head_large`, 1.59 GB | the same, more exact | yes, 7.0 s a pass, 3.4 GB; with its own face search about 4.8 min a picture [measured] | **USE PARTS** |
| GMR | `gmr-v4 .../gmr_head`, 1.87 GB | shape, expression, joint turns and place of a GNM head from a 252 px crop | yes, 1.8 s, 5.9 GB [measured] | **USE PARTS** |
| Expression mapper | `gnm-expression-mapper-v4 .../gnm_head_pca_to_openxr`, 2.7 MB | 383 GNM expression numbers to 68 OpenXR weights in 0 to 1; gaze always 0 | yes, 0.3 ms [measured] | **USE** |
| Expression sampler | in the code, `gnm/shape/data/semantic_sampler/expression_decoder_model.npz`, 1.5 MB | an expression for each of 20 named classes, different every time | yes, numpy only, 1.2 ms [measured] | **USE** |
| Identity sampler | in the code, `identity_decoder_model.npz`, 1.2 MB | a new face from 2 gender and 4 ethnicity classes | not run [read] | **IDEAS ONLY**: four coarse classes, none named South Asian |
| Fitter (code) | `gnm/prediction/fitter`, JAX | GLR + GMR + an optimiser with losses for lips, eyelids and eyeballs | yes, 105 s a picture, 7.6 GB [measured] | **IDEAS ONLY** |
| Renderers (code) | `gnm/shape/visualization`, `fitter/visualization`, Mitsuba on the CPU | pictures of a fit; an OpenXR avatar from any glTF with OpenXR shape names | the mesh overlay, 0.9 s [measured]; the avatar not run [read] | **IDEAS ONLY** |

## How they were tested

The test heads: 8 made-up GNM heads (random shape numbers at 0.9 of their spread), each with one expression from the sampler (neutral, happy,
surprise, wink, snarl, wide smile, corners down, pucker), drawn by our own small renderer (`scripts/gnmlite.py`, z-buffer, no texture, plain skin
colour) at 512 x 512 px, a narrow camera, turned 0, 30 and 60 degrees: 24 pictures. Because they are made from GNM, the right answer is known:
where every landmark point falls, and every shape and expression number. The face is about 254 px wide in them. Pictures with real hair, skin and
light are what GLR and GMR were trained on; ours are plain, so these numbers are likely worse than on photos. [guess]

Errors in mm are the mean distance over the 9,000 or so face points (vertex group `hockey_mask`) after the best move, turn and scale of the whole
face. "Expression" compares only what the expression numbers do to the face.

## Numbers [measured]

Landmark finders, all 663 face points, pixels of the 512 px picture:

| | turned 0 | 30 | 60 | how sure (crop px) | time |
|---|---|---|---|---|---|
| small, with its own face search, 24 pictures | 3.75 | 4.06 | 4.77 | 2.4 to 2.6 | 3.4 s |
| small, one pass, 6 pictures | 3.3 to 3.7 | 3.7 to 3.8 | 4.4 to 4.7 | 2.2 to 2.5 | 0.08 s |
| large, one pass, the same 6 | 2.1 to 2.2 | 2.3 to 2.5 | 2.3 to 2.7 | 1.0 to 1.4 | 7.0 s |

Google's own model cards give 2.4 px (small) and 1.8 px (large) on their 448 px crops of real people [read]; ours, in crop pixels, are about
4.7 and 2.8 [guess, from the crop scale]. The small one's uncertainty, 2.2 to 2.6, is well under the 4.5 at which `gnm_head.py` refuses a face,
so these plain heads count as human faces there.

GMR, 24 pictures: whole face 1.82 mm (1.84 / 1.74 / 1.88 at 0 / 30 / 60 degrees); the shape alone 1.92 mm, where the average head is 3.09 mm
away; expression 0.93 mm where the expressions themselves move the face 1.79 mm. Load 2.4 s, peak 5.9 GB.

Fitter (`presets.single_image_preset`, GLR small, GMR start, GNM's own pipeline as in `examples/fit_gnm_to_image.py`):

| picture | fitter, the right camera | GMR alone | fitter, its default camera |
|---|---|---|---|
| happy, 0 degrees | 1.99 mm | 1.65 mm | 2.98 mm |
| snarl, 30 | 1.90 | 1.46 | |
| corners down, 60 | 2.33 | 1.64 | |

105 s a picture, peak 7.6 GB. The fitter assumes a focal length equal to the picture's width unless told (`IntrinsicsFromImageSizeProcessor`);
ours is 2.5 times that, which alone cost 1 mm.

Expression mapper, 100 sampler expressions (5 of each class): 0.95 mm from GNM's own result, clipped least squares on the 68 OpenXR shapes
1.08 mm, the expressions themselves 2.58 mm. Weights came out between 0 and 0.68. The mapper uses `tf.lite.Interpreter`, which TensorFlow says it
will drop; it still runs in TensorFlow 2.22.1.

Body: heights 1.68 to 2.00 m for 5 made-up people with bone lengths at 1.5 times their spread (the template is 1.708 m); 8.5 ms a posed frame with
the 88-joint rig and the same without it; a wrist twisted 149 degrees stays round with the rig and pinches without it (picture 6). Load 0.75 s.

Sizes on disk: the models 3.66 GB; GNM's Python with its packages 3.7 GB; the pinned wheels 1.07 GB (Linux), 0.74 GB (Windows).

## For video-lab

- **Face tracking from video** [guess, not run]: GLR small at 0.08 s a frame reads a 10 s clip at 24 fps in about 20 s; video-lab's own
  least squares (`gen3d/adapters/gnm_fit.py`) or GMR gives the 383 expression numbers, the mapper gives 68 OpenXR weights, and `gnm_fit.py`'s
  table already turns those into the 52 ARKit shapes our characters carry, realistic or cartoon. SAI could act a scene into a webcam.
  GNM's video fitter (`examples/fit_gnm_to_video.py`) was read, not run; at the fitter's speed here it would be far slower.
- **Emotions by name**: the sampler's 20 classes give a different "happy" or "surprise" each time; with the mapper they become ARKit weights,
  so a script can say "happy" and get a face, not a fixed pose.
- **A better first guess for faces from pictures**: GMR's 1.8 s guess could start `gnm_fit.py`'s least squares, if the laptop has the memory
  (5.9 GB). The large landmark finder could read the one front picture where precision matters (7 s, 3.4 GB), not whole clips.
- **Made-up people**: the body gives any build, with hands of 4 joints a finger, and the same 383 face expressions; useful for background people
  and as a skinned base. It is bare (no hair, clothes or skin picture) and a preview without pose correctives. A glTF of it needs our own writer:
  the 64 joints go as bones; the 24 twist helpers either as extra bones keyed every frame or dropped (then wrists pinch, picture 6). [guess]
- **Not for us**: the fitter as it is (slow, no better here), identity sampling by ethnicity, anything biometric.

## Failures and surprises

- Hugging Face answers 403 here, so GNM's own downloads cannot work on this machine; every loader was pointed at local files
  (`from_custom_dir`, `from_custom_file`, `ExpressionMapper.from_path`), with the network shut for each test to prove it.
- SAI's `GNNmodels.zip` parts use Deflate64 (what Windows Explorer writes for big files), which Python's `zipfile` cannot open. `scripts/unzip64.py`
  unpacks them with the `inflate64` package (LGPL-2.1+), which is in the pinned list.
- `run_glr.py` with the large finder and its own face search took 4.8 min a picture and was stopped after 2; the large finder was then run
  once a picture, with the small one's face box.
- The first `run_all.py` ran its scripts with `python -I`, which ignores `PYTHONPATH`, so nothing found GNM; fixed by running them from the
  research folder without `-I`.
- GitHub refused this session creating a release in video-lab-pictures ("not permitted for this session type"), so the package bundle could not
  be put there; see below.
- The small and large landmark finders ship the same `metadata.json` (the same 729 points), as expected.

## Run it yourself

Everything stays outside video-lab, in `~/video-lab-gnm-research` unless `--dir` says otherwise. Python 3.12, 64-bit, Linux or Windows.

```
python docs/research/2026-12-28-gnm/setup_gnm.py          # models, GNM's code, a Python of its own with the pinned packages; checks every sha256
python docs/research/2026-12-28-gnm/run_all.py            # every test; --quick leaves out the large finder and the fitter
```

- Models: SAI's 4 `GNNmodels.zip` parts in the releases `part1` and `part2` of video-lab-pictures (Apache-2.0, allowed to pass on).
- Packages: `requirements-gnm.txt`, 155 pinned (GNM's own list for head, body and prediction, plus `inflate64`, `colorama` and `pywinpty` for
  Windows). The script takes them from the release `gnm-research-2026-12-28` of video-lab-pictures when it exists, in parts
  `gnm-research-wheels-<linux|windows>-cp312.zip.00N`; until then from PyPI at the same versions. Their licences (Apache-2.0, BSD, MIT, LGPL
  and similar) allow passing them on.
- GNM's code: `gnm-69a73d4-src.zip` from that release (its sample photos and videos left out), else GitHub's archive of commit 69a73d4.
- The bundle files are ready for that release; GitHub did not let this session make it (see failures).
- Tested here from an empty folder with Python 3.13 and `--wheels` (a folder of the same versions for 3.13): setup 1 min 47 s, then
  `run_all.py` ran all 12 tests in 10 min (the fitter 5 min of it) and gave the same errors to the last digit.

Files here: `scripts/` (the tests, our own code), `results/` (the numbers as json; `run_all.py` gave the same errors again from an empty folder), `requirements-gnm.txt`, `setup_gnm.py`, `run_all.py`.
Pictures: video-lab-pictures, branch research-gnm, folder `gnm-2026-12-28/`.

| # | Picture | Shows |
|---|---|---|
| 1 | `head_made_up.png` | 4 made-up GNM heads, front and turned |
| 2 | `openxr_named_expressions.png` | the OpenXR head's named shapes: jaw open, smile, eyes closed, frown, pucker, tongue, surprise |
| 3 | `sampler_expressions.png` | 8 of the sampler's 20 classes on the average head |
| 4 | `body_made_up.png` | 6 made-up bodies, 1.68 to 2.00 m |
| 5 | `body_posed.png` | one made-up body in 4 walking poses |
| 6 | `body_twist_rig_vs_plain.png` | wrist twisted 149 degrees: with the twist rig, without |
| 7 | `landmarks_small_large.png` | the right points, the small finder's, the large finder's, on a test head |
| 8 | `gmr_and_fit.png` | a test head, GMR's guess, the fitter's result |
| 9 | `fit_overlay.png` | GNM's own Mitsuba overlay of a fit |
