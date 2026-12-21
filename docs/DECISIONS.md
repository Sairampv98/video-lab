# Open choices for SAI

Every choice Claude has put to SAI that is not settled yet, so none is forgotten. When one is settled, move it to
"Settled" at the end with the date and the answer. Keep this file up to date at the end of every round.

Last updated: 2026-12-21.

## Now

| # | Choice | Options | Suggested | Asked |
|---|---|---|---|---|
| 1 | Next group of expert-review fixes (`docs/review/reports/2026-12-21/merged.md`) | **Smaller, faster video** (being done), then **Fuller sound** (fixes 6 and 7: ambience bed, cue sounds, fade-out, limiter and -1.5 dBTP) and **Labels, voices and desk traps** (fixes 8, 9, 10) | Fuller sound next, it is what a viewer notices most | 2026-12-21 |
| 2 | Three reviewers installed `google-genai` and sent audio to the Gemini API, against their prompt | Remove that package on the PC; tighten the prompt wording | SAI checks the PC | 2026-12-21 |

## Pictures still needed (SAI makes them with an image model)

| # | What | Why | Prompt |
|---|---|---|---|
| 3 | Forest deer, full set | stand-in in lion_and_rabbit | the run's `OUT/pictures/forest_deer.md` |
| 4 | Hare with its green vest and sash (optional) | SAI's hare pictures are grey clay, so the hare is grey | normal character prompt |

## Waiting on SAI's yes (not started)

| # | Choice | What it costs or needs | Asked |
|---|---|---|---|
| 5 | TripoSR (open-source picture-to-3D, CPU) as a second way to build models in sheet3d | a PyTorch install and a model download on the PC | 2026-12-18 |
| 6 | UniMate text-to-motion on the CPU, as a test script | SAI downloads the weights; they are CC BY-NC 4.0 (non-commercial only) | 2026-12-20 |
| 7 | Comic-lab start: page size (print A4, web vertical scroll, or both), colour or black and white, motion comics or not | answers in `comic-lab/docs/PLAN.md` | 2026-12-20 |
| 8 | Game-lab start: first kind of game (third-person story, 2.5D side-scroller, top-down), and whether it runs in a browser too | answers in `game-lab/docs/PLAN.md` | 2026-12-20 |

## Offered as next steps (pick any time)

| # | Area | Idea |
|---|---|---|
| 9 | Clothes | Build the step that splits clothes and hair from the base body (the bare cyclops set is now complete) |
| 10 | Textures | MaterialCraft (MIT or Apache-2.0) for floor, wall and prop textures |
| 11 | Pipeline | An LLM driver for the review stops; a thumbnail stage; a grade per scene |
| 12 | Animation | Turn-in-place steps; better walk clips; BoneDry for cloth once joint names map |
| 13 | Shots | A camera shot that shows the well in s07 |
| 14 | sheet3d | Finger spread option; a head-shape rule; wrist colour blend; floor plan to walls; rounder cross-sections; a face template for relief; colour from grazing views retried |
| 15 | Editors | Read FilmCraft's own transitions back (not only markers); try SoundCraft, PhotoCraft and TextureCraft |
| 16 | Review leftovers | Stale help text ("loverocks"), editor_import keeps markers at old times, bones.py exit codes, a sample with real pictures |
| 17 | loverocks | Commit the headless export script (it only exports from its window) |

## SAI's own tests still open

| # | Test | Steps |
|---|---|---|
| 18 | Head joint, mouth and hand edits in Blender on Windows | `docs/plan/PHASE3_STEP13_HEAD_JOINT_AND_HAND_EDITS.md` |
| 19 | The new desk: draft box, light copies of the masters, mix.json edit | open the desk, tick "draft", Run on |

## Settled

| Date | Choice | Answer |
|---|---|---|
| 2026-12-21 | Which expert fixes first | Smaller, faster video |
| 2026-12-21 | Lion crown pictures | Sent (5 views); the crown is now built from them |
| 2026-12-21 | Cyclops bare back redone | Sent; 87% match with the clothed back (was 74%) |
| 2026-12-20 | Run the expert reviews before more features | Yes, in Antigravity (six reports in `docs/review/reports/2026-12-21`) |
| 2026-12-20 | SoundCraft or Audacity for sound edits | Audacity |
| 2026-12-20 | Godot renderer | Compatibility by default |
| 2026-12-20 | humanoit | Not used (needs Epic MetaHuman files); its MIT eye-motion and retarget code can be reused |
| 2026-12-19 | Depth Anything V2 Small | Used in sheet3d (Small only; Base and Large are non-commercial) |
| 2026-12-19 | Phase 2 order | Script template, sheet3d stage, environments, Godot two-way, VFX, story-channel stages (all done) |
