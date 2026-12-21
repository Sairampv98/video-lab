# Open choices for SAI

Every choice Claude has put to SAI that is not settled yet, so none is forgotten. When one is settled, move it to
"Settled" at the end with the date and the answer. Keep this file up to date at the end of every round.

Last updated: 2026-12-21 (round 17).

## Now

Nothing is waiting on a build. The rows below are SAI's to read and decide.

## Parked: specific to one video, not to video-lab

| # | Choice | Options | Suggested | Asked |
|---|---|---|---|---|
| 1b | A camera shot that shows the well in s07 of how_it_travelled | build it when the video itself is finished | build it then | 2026-12-21 |

## Pictures still needed (SAI makes them with an image model)

| # | What | Why | Prompt |
|---|---|---|---|
| 4 | Forest deer, full set | stand-in in lion_and_rabbit | sent to SAI 21 Dec (`phase2/forest_deer_prompt.md` in the project files; any run's `OUT/pictures/forest_deer.md`); waiting for the pictures |
| 5 | Hare with its green vest and sash (optional) | SAI's hare pictures are grey clay, so the hare is grey | normal character prompt |

## Waiting on SAI's yes (not started)

| # | Choice | What it costs or needs | Asked |
|---|---|---|---|
| 6 | TripoSR (open-source picture-to-3D, CPU) as a second way to build models in sheet3d | a PyTorch install and a model download on the PC | 2026-12-18 |
| 7 | UniMate text-to-motion on the CPU, as a test script | SAI downloads the weights; they are CC BY-NC 4.0 (non-commercial only) | 2026-12-20 |
| 8 | Comic-lab start: page size (print A4, web vertical scroll, or both), colour or black and white, motion comics or not | answers in `comic-lab/docs/PLAN.md` | 2026-12-20 |
| 9 | Game-lab start: first kind of game (third-person story, 2.5D side-scroller, top-down), and whether it runs in a browser too | answers in `game-lab/docs/PLAN.md` | 2026-12-20 |

## Offered as next steps (pick any time)

| # | Area | Idea |
|---|---|---|
| 10 | Clothes | Build the step that splits clothes and hair from the base body (the bare cyclops set is now complete) |
| 11 | Textures | MaterialCraft (MIT or Apache-2.0) for floor, wall and prop textures |
| 12 | Pipeline | An LLM driver for the review stops; a grade per scene; a thumbnail check against YouTube's small sizes (how the words read at 168x94) |
| 13 | Animation | Turn-in-place steps; better walk clips; BoneDry for cloth once joint names map |
| 14 | Shots | A camera shot that shows the well in s07 (parked, 1b) |
| 15 | sheet3d | Finger spread option; a head-shape rule; wrist colour blend; floor plan to walls; rounder cross-sections; a face template for relief; colour from grazing views retried |
| 16 | Editors | Read FilmCraft's own transitions back (not only markers); try SoundCraft and TextureCraft (PhotoCraft left out: SAI, 21 Dec, VectorCraft suits the thumbnails better) |
| 17 | Review leftovers | A sample with real pictures that may be shared (a CC0 character), so the face, bone and Blender steps can be tried on the sample |
| 18 | loverocks | Commit the headless export script (it only exports from its window) |

## SAI's own tests still open

| # | Test | Steps |
|---|---|---|
| 19 | Head joint, mouth and hand edits in Blender on Windows | `docs/plan/PHASE3_STEP13_HEAD_JOINT_AND_HAND_EDITS.md` |
| 20 | The new desk: draft box, light copies of the masters, mix.json edit | open the desk, tick "draft", Run on |
| 21 | Everything on Windows, once the open choices are built (SAI, 21 Dec), the thumbnails in VectorCraft included | `studio/THUMBNAILS.md`; Windows uses the toolchain bundle's `vectorcraft-cli.exe` |

## Settled

| Date | Choice | Answer |
|---|---|---|
| 2026-12-21 | Thumbnail design, voices and pacing (choices 1, 1a, 2) | Taste, so they stay the user's: the review desk's **Choices** page picks the thumbnail design at once, and sets each speaker's voice (with a sample to hear) and the pause after each scene in `script.json`, tried with Run on / re-render. See `docs/plan/PHASE3_STEP18_DESK_CHOICES.md` |
| 2026-12-21 | Reviewers who installed `google-genai` and sent audio to Gemini (choice 3) | Not a test: the reviewers broke their rules. The reviewer prompt now forbids any `pip install` and any online AI service by name, and says sound is private too. The package sits only in those reviewers' scratch folders; removing it is optional |
| 2026-12-21 | Well shot in s07 (choice 1b) | Parked until the video itself is finished: it is specific to one video |
| 2026-12-21 | What to build next (choice 1) | The thumbnail stage, then, at SAI's word, designed thumbnails from the title and plot instead of only a frame: 3 or 4 layered SVGs drawn with the video's own tools, editable in VectorCraft and synced back to code. Done: see `docs/plan/PHASE3_STEP17_THUMBNAIL_DESIGNS.md` |
| 2026-12-21 | Review leftovers, the desk and the picture | Done: see `docs/plan/PHASE3_STEP16_REVIEW_LEFTOVERS.md` |
| 2026-12-21 | Which expert fixes third | Labels, voices and desk traps (fixes 8, 9, 10): done, see `docs/plan/PHASE3_STEP15_LABELS_VOICES_DESK.md` |
| 2026-12-21 | Which expert fixes first | Smaller, faster video |
| 2026-12-21 | Which expert fixes second | Fuller sound (bed, sounds on things that appear, limiter at -1.5 dBTP, clean end) |
| 2026-12-21 | Music and sound effects | Stable Audio 3 Small: a music track from the script's "music" prompt and 11 sound samples, made by the `sounds` stage (Powered by Stability AI; SAI registers with Stability AI before earning from the videos) |
| 2026-12-21 | Verdict on the Stable Audio music and sound effects | SAI listened: music and sound effects all good, keep them |
| 2026-12-21 | Lion crown pictures | Sent (5 views); the crown is now built from them |
| 2026-12-21 | Cyclops bare back redone | Sent; 87% match with the clothed back (was 74%) |
| 2026-12-20 | Run the expert reviews before more features | Yes, in Antigravity (six reports in `docs/review/reports/2026-12-21`) |
| 2026-12-20 | SoundCraft or Audacity for sound edits | Audacity |
| 2026-12-20 | Godot renderer | Compatibility by default |
| 2026-12-20 | humanoit | Not used (needs Epic MetaHuman files); its MIT eye-motion and retarget code can be reused |
| 2026-12-19 | Depth Anything V2 Small | Used in sheet3d (Small only; Base and Large are non-commercial) |
| 2026-12-19 | Phase 2 order | Script template, sheet3d stage, environments, Godot two-way, VFX, story-channel stages (all done) |
