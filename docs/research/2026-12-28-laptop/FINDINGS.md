# Hands, faces, bodies, speech and motion: what we take

28 December 2026. Two researches of the cloud machine (branches `research-face-hand` and `research-gnm`) and Gemini's repair batch 2b, all run again or checked on SAI's laptop.

## Decided

| What | Use | Why |
|---|---|---|
| **astra-hand's mesh** (MIT) | **yes, for realistic people** (SAI's wish) | nails, knuckles, palm lines. On the woman it looks clearly better than sheet3d's hand, in all six poses tried. Batch 73 |
| astra-hand's 8 movements | yes, as finger clips | fist, open, scissors, squeeze, snap and pen read right in stills on our bones |
| sheet3d's own hands | stay | for drawings, cartoons, gloves, and when the new step is not used |
| face-3d-skill | no | Mac and Linux only, needs videos of a real person; we already have a face |
| GNM Head | stays as it is | in use since round 65 (`gnm_head.py`), refuses drawn faces |
| GNM Body | yes, as a hidden body under the clothes and for background people | the first fit works, see below. Batch 75. It does not replace the sheet3d model |
| GNM's named expressions and mapper | yes, as numbers made once | "happy" in a script becomes a face. Batch 76 |
| GNM's small landmark finder | stays, already used | 3.8 to 4.8 pixels off |
| GNM's mesh guesser (GMR), large finder, fitter | no | 5.7 GB and 5 s, 3.3 GB, 6.1 GB and 140 s a picture on the laptop; too heavy for what they add |
| Lips from Kokoro's phoneme times | yes, first | the voice already knows when m, b, p are spoken; no network needed. Batch 74 |
| Our network for speech, `t7_pca16` | wait | about level with Rhubarb on our voices. It enters only if it beats the line above |
| Our networks for motion (T9) | wait | promising, but every slide figure comes from one clip of 2 seconds |
| MediaPipe on drawn faces | no | misreads the drawn smile and the anger; GNM draws the right values correctly |

## How the hand goes on

`astra_on_character.py` here is the laptop's trial (woman, both hands; `hand_export.py` and the poses come from `research-face-hand`). A trial, not a tool.

1. Turn the hand so that wrist, middle knuckle and the line from index to little finger agree with the old hand's. Size: 0.108 of the person's height from wrist to middle fingertip (the astra hand has 190 mm).
2. **Give the character the hand's own finger bones:** keep our bone names, but move the rests of `thumb_1` to `pinky_3` to where the mesh has its joints, turned as the mesh has them, and write new inverse bind matrices.
   The first try bent the mesh to our old joints instead. They lie up to 22 mm away, and the thumb tore.
3. The movements then go over as they are: each finger bone's turn relative to its parent, the first one relative to the hand.
4. The left hand is the mirrored right one: turn the triangles round too, and mirror the bone turns.
5. Above the wrist it narrows to the old wrist's width (28 mm against 30) and is cut 45 mm up.

Still wrong in the trial: the hand's forearm shows through the sleeve; the skin between thumb and palm makes a sharp edge when the thumb crosses; the tendons are too strong for the woman; 66,600 triangles a hand are too many. Not looked at in motion.

## The body's first try

GNM Body on the woman's finished sheet3d model (not on her pictures directly): shape numbers and bone turns together, first towards 42 joints, then also towards the surface, 700 steps, 11 seconds on the CPU.

| | half of the points within | 90 % within |
|---|---|---|
| body, clothes included | 8.4 mm | 16.2 mm |
| hands | 4.5 and 4.7 mm | 13.1 and 13.6 mm |
| head | 5.0 mm | 12.2 mm |

Body joints 10.7 mm off on average, 21 at most. GNM's `index_1` is the knuckle, the same as ours. Faults: it takes clothes for body, lifts the shoulders, and tilts the feet because of the heels. Tried on one person only.
Without GNM's 24 twist helper bones a wrist turned 149 degrees pinches shut.

## The researches on Windows

- GNM: set up in 10.5 minutes, all 12 tests ran with the same errors as on the cloud machine. `run_glr.py` and `run_gmr.py` import `resource`, which Windows does not have; a small stand-in was needed. The fitter's overlay pictures failed (no `LLVM-C.dll`).
- Hand: both versions built with g++ on Windows, same deviations. `setup_research.sh` was never pushed, and the release has Linux packages only.

## Answered by SAI, 28 December

1. `research-gnm` and `research-face-hand` are merged into `linux-validation` once batch 77 has finished the face report.
2. One astra hand for all: a kit with presets for the kinds of the taxonomy, any number of hands, and sliders that still work after the hand is on the character (size, tendons, mesh). Batches 78 and 79.
3. The number of triangles is open. Batch 73 settles it by comparing pictures.

## SAI's decisions after the report, 28 December 2026

| part | answer |
|---|---|
| astra hand on realistic people (73) | yes |
| lips from the voice's timing (74) | yes |
| sliders after fitting (78) | yes |
| expressions by name (76) | yes |
| hand presets for every kind of character (79) | later; on 29 December: yes, after 76 |
| GNM Body under clothes (75) | later |
| webcam trial with SAI's own face | later, laptop only |
| face scanner (face-3d-skill) | later, laptop only; not a part of sheet3d now |

The face test repeated on the laptop (WSL, Ubuntu 24.04): half of the surface within 0.39 mm, 90 % within 0.91 mm, moods about 0.6 of their strength, the same as on the cloud machine. It was stopped once for lack of memory and continued from the skin step; the hair step and the viewing page were not run. All 16 hand figures are equal. `face_measure.py` and `face_glb.py` now follow `FACE3D_CACHE`.
