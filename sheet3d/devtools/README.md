# Tools for working on sheet3d and Sculpta

They build the programs, build the nine test characters, and measure and draw the results. Everything they make goes to the work
folder `dl/sheet3d_tests/tools`, which is not in git (`SHEET3D_WORK` sets another).

## A new machine

1. Clone `video-lab` (branch `linux-validation`) and, beside it, the private repo `video-lab-pictures`.
2. The whole way for Linux, command by command, is in `docs/HANDOVER_NEXT_SESSION.md`. Set up the studio: `docs/GET_EVERYTHING.md`, section 6 (Linux) or 7 (Windows). On Linux also its `export STUDIO_ENV=...` line.
3. Install Rust if you want to change the programs.
4. `bash sheet3d/devtools/setup.sh` puts the pictures, programs and engine source in place and names what is missing.
5. If the source in `sheet3d/src` or `engine-source` is newer than the programs in `sheet3d/bin`, run `bash sheet3d/devtools/mk.sh`.

## Use

Run with the studio's Python, from any folder. BINDIR is `newbin` or `oldbin` in the work folder, TAG a name you choose.

| Command | What |
|---|---|
| `bash mk.sh` | build both programs into `newbin` |
| `ab2.py TAG BINDIR [chars [WORKERS]]` | build characters into `ab/TAG` and score them against their pictures |
| `eyes_trial.py BUILD OUT.glb` | trial: eyeballs and lids of our own on a carved head (a cartoon, an animal), driven by `eyeBlinkLeft` and `eyeBlinkRight` |
| `true_distance.py TAG [chars] [--json OUT]` | how far a build is from the CC0 model its pictures show, in mm, for each part of the body |
| `bestyaw.py TAGS CHARS` | outline and colour, each angled view at the angle it fits best (drawn "45s" are often turned less) |
| `ears.py TAG..` | the hare's outline in the ears' band (top 22%), per view |
| `run_tests.py [K/N [WORKERS]]` | every test module in `studio/tests`, or part K of N |
| `seamjump.py`, `rough.py`, `shelves.py`, `moved.py`, `armlines.py` | measure seams, sharp edges, ledges, differences, skeletons |
| `bodies.py OUT BEFORE AFTER` | all characters before and after, on one sheet |
| `arms.py`, `wrists.py`, `tips.py`, `foot.py`, `trunksheet.py`, `tailsheet.py`, `armcut.py` | pictures for looking at |
| `prompt_lab.py guide, draw, score, table` | to compare words and picture models for the sheets; `draw` is PAID and stops at `--cap` dollars |
| `relief.py TAG CHAR ZLO ZHI GENTAG` | does a generated model (say `trellis8`) have finer relief that matches the true model, better than the build? |
| `bash pack_engine.sh [--write]` | after a change to Sculpta: make and check the source archive and the patch |

The other scripts here are experiments of single faults; their first line says what they do. They expect build folders (`ab/f2a`
and so on) that you have to build first.

`past/` keeps scripts of finished tests (Blender edits, model generators, the first Gemini sheets, single measurements) as a
record. They were not run again after the move, and several need a Colab GPU or folders that are gone.
