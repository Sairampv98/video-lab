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
| 4b | Forest deer: a straight BACK view, and rear views where only the camera moves | the deer model is built from the front, both sides and the two front 45s; the two rear pictures turn the head and the top view shows another pose, so they are set aside (`pictures/forest_deer/_unused/`) | the deer prompt, BACK view |

## Being built (SAI said yes on 21 Dec), in this order

| # | What | Notes |
|---|---|---|
| 15 | sheet3d: finger spread, head shape, wrist colour, floor plan to walls, rounder cross-sections, a face template, colour from grazing views; four-legged builds (the deer's legs, neck and antlers) | |
| 16 | Read FilmCraft's own transitions back; try SoundCraft and TextureCraft | |
| 17 | A CC0 sample character, so the face, bone and Blender steps can be tried on the sample | |
| 19 | Check the two-way Blender edits (head joint, mouth, hands) are wired, for SAI's Windows test | SAI reports after testing |
| 20 | Check the desk's draft box, light copies and mix.json edit are built, for SAI's test | SAI tests |

## Not in this repo

| # | What | How |
|---|---|---|
| 8/9 | comic-lab and game-lab | started in their own repos; they take this repo as their starting point, and the sections they need are passed to them as text, so their own LLM decides how to build them |

## Offered as next steps (pick any time)

| # | Area | Idea |
|---|---|---|
| 14 | Shots | A camera shot that shows the well in s07 (parked, 1b) |

## SAI's own tests still open

| # | Test | Steps |
|---|---|---|
| 6/7 | Model generators: download a generator's folder (TripoSR, Stable Fast 3D, TRELLIS) into `GEN3D_DIR` and the desk's **Models** page offers it for each character and prop, with the accelerator it will use; upload your own `.glb`; change a model with words | `studio/GEN3D.md` says where each folder and its weights go. Only the wiring is tested here (no weights can be downloaded): the first real run is yours |
| 10 | Clothes and hair as their own pieces: put the base body pictures (`base_front.png` ...) beside a character's pictures and it splits by itself; or, after a build, pick colour parts on the desk's Models page | `studio/LAYERS.md`. Tried on the cyclops: shirt and trousers come off whole; thin strips along the arm seams still count as clothes |
| 11 | Materials on a model's pieces from MaterialCraft files (Edit in MaterialCraft on the desk), folders of maps (CC0 from ambientCG works), or ComfyUI workflows (Comfy Tatami, CHORD, StableMaterials) sent to your own ComfyUI | `studio/MATERIALS.md` has each workflow's setup: install its nodes and models, type `{{prompt}}`, Export (API). CHORD's licence is research only |
| 12 | An LLM at the review stops: set one in studio.env (Claude, or a local model through Ollama or LM Studio) and press Let it drive on the desk's Driver page; or tell a coding CLI in a git clone to read `studio/DRIVING.md`. Both take the same actions and are logged the same way | Tested with stand-in LLMs (the two ways gave the same actions and stage states); the first real run is yours |
| 13 | Turn in place and fuller walks: done (a `turn` clip steps on the spot through every turn; walks roll heel to toe, sway and turn the hips). BoneDry cloth and hair: tried, not joined yet | BoneDry 0.2.0 built here reads our skeleton and our own walk (retarget works), but the skirt and hair it adds land beside the body, not on our bones: the way it places our joints needs fixing on its side or ours. The clothes and hair are now separate pieces, ready for it |
| 18 | loverocks: a set piece can be a loverocks rock now, exported without its window (`studio/tools/loverocks_export.mjs`). The forest's two rocks were rootcause rocks: phase 2 left loverocks out because it only exported from its window | Tested here: a 2.5 m hero rock in the forest clearing in 20 s. On Windows, build it once (npm) and set `LOVEROCKS_SITE` |
| 21 | Everything on Windows, once the rows being built are done, the thumbnails in VectorCraft included | `studio/THUMBNAILS.md`; Windows uses the toolchain bundle's `vectorcraft-cli.exe` |

## Settled

| Date | Choice | Answer |
|---|---|---|
| 2026-12-21 | Forest deer pictures (row 4) | Received; the model is built from them (front, both sides, both front 45s) with walk clips. A back view would help (4b) |
| 2026-12-21 | `google-genai` for the reviewers | Fine to stay: the reviewers used it as a tool that helped them judge video-lab. The reviewer prompt now allows such a tool in a reviewer's scratch folder, and asks them to say what they used it for |
| 2026-12-21 | Hare's green vest and sash (row 5) | Not wanted |
| 2026-12-21 | Thumbnail design, voices and pacing (choices 1, 1a, 2) | Taste, so they stay the user's: the review desk's **Choices** page picks the thumbnail design at once, and sets each speaker's voice (with a sample to hear) and the pause after each scene in `script.json`, tried with Run on / re-render. See `docs/plan/PHASE3_STEP18_DESK_CHOICES.md` |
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
