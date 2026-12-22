# Open choices for SAI

Every choice Claude has put to SAI that is not settled yet, so none is forgotten. When one is settled, move it to
"Settled" at the end with the date and the answer. Keep this file up to date at the end of every round.

Last updated: 2026-12-22 (round 24).

## Now

Rows 15b-1 (head shape), 15b-2 (face template) and 15b-3 (rounder four-legged bodies) are built and wait for SAI's test on Windows. The CC0 test models (`studio/projects/cc0_zoo`) are built and checked; what they showed is fixed or listed as rows 15b-3 to 15b-14. Next, one row at a time in table order, starting with 15b-4 (15b-5, wings, and 15b-9, tails, are built). `docs/HANDOVER_DESKTOP.md` says how a session on SAI's computer carries on from here. The rest below is SAI's to test or read.

## Parked: specific to one video, not to video-lab

| # | Choice | Options | Suggested | Asked |
|---|---|---|---|---|
| 1b | A camera shot that shows the well in s07 of how_it_travelled | build it when the video itself is finished | build it then | 2026-12-21 |

## Pictures still needed (SAI makes them with an image model)

| # | What | Why | Prompt |
|---|---|---|---|
| 4b | Forest deer: a straight BACK view | SAI sent nine pictures on 22 Dec (they are in `pictures/forest_deer`). The top view now helps (it was used back to front before), but its legs stretch forward and the two rear views turn the head, so the deer matches its pictures only 73%. Nano Banana 3 refused to draw the back view (`PROHIBITED_CONTENT`). A new sheet from `tools/sheet_pictures.py` would replace all nine | a new sheet, or the deer prompt, BACK view |

## Being built (SAI said yes on 21 Dec), in this order

**The goal (SAI, 22 Dec): a model matches its reference pictures 90 to 95%.** `studio/tools/match_views.py` measures it. SAI set the order of rows 15b-5 to 15b-12 on 22 Dec from the Concept Art Taxonomy. SAI chose the order's first row on 22 Dec. Rows 15b-5 to 15b-8 come from the CC0 test models (22 Dec). The rest wait their turn, in this order.

| # | What | Notes |
|---|---|---|
| 15b-1 | Head shape: the head follows the hair's outline, so it comes out a little flat and wide, and at 45 degrees some hair lands on the cheeks | Built 22 Dec, for SAI to test. The cause was not the hair: the engine places each 45-degree picture by guessing from the front and side outlines, and that guess was off by up to 5 cm on the walker, so the angled pictures carved the head into a flat front or a pointed back. sheet3d now slides each angled picture to where it fits inside the front and side outlines best (the report says how far: "moved 4.9 cm sideways to fit"). On the CC0 walker the head's depth and width now match the true model within about 4 mm and its back is round; the lion and the hare move by 2.5 cm or less and look the same; the deer's 45s still only colour it. Test: build any character with 45-degree pictures and look at the head from above and at 45 degrees |
| 15b-2 | Face template: faces are painted, with no nose or brow shape, because outlines can't see shapes that face the camera | Built 22 Dec, for SAI to test. The side picture does show the nose, but the hull took it across the whole face, so the face came out flat and pushed forward. sheet3d now finds the nose in the side outline (where the profile falls back steeply between the brow and the lip), takes it out of the outline the hull uses (`left_hull_mask.png`) and adds it back narrow, as two tapered capsules sized from the nose's length in human proportions (two lines in `model.sculpta`, easy to delete). On the CC0 walker, 1 to 3 cm either side of the nose, the face now falls 2.1, 2.8 and 3.5 cm back from the nose tip, against the true model's 1.7, 2.7 and 3.1 cm (before: 0.3, 1.2 and 2.1 cm). A snout or a beak is not a nose, so the lion, the hare and the deer are left as they were; the cyclops gets one. The eye dents now find faces in shade or with stubble too. Found and fixed on the way: the rig put the walker's mouth on the nostrils and left the lips open in a jagged slot at rest (now on the lips, closed until the jaw opens), and dark hair the colour of the shirt floated off the face as clothes strips. Test: build a person and look at the nose and mouth from the side and at 45 degrees, and play the talk clip |
| 15b-3 | Rounder four-legged bodies: animal bodies are boxy from above (the deer) | Built 22 Dec in two parts, for SAI to test. Part 1, the outline from above: the front picture's widest outline ran the whole length of the body, so a big-headed cat came out a box as wide as its head with a plank for a tail. sheet3d now works out the outline from above (`top_hull_mask.png`) when there is no top picture: each slice along the body takes the width that the picture nearest it shows (the front for the head and chest, the back for the rump and tail), no more than 1.6 times its own height (a muzzle in front of a wide face), and a slice that neither picture sees is no wider than it is tall. The cat, the dog, both horses and the forest deer now match their source models from above far better. Part 2, round sections: the hull pulls the front outline along the whole body, so the sections were boxes and every kink of that outline ran as a line from chest to rump. The fine lines had a second cause: each picture is enlarged by its own factor but blurred by the same number of pixels, so the front outline kept its pixel steps. sheet3d now keeps the hull inside a round barrel along the body (`barrel` in `model.sculpta`), as tall as the side picture shows and as wide as fits inside the front and back outlines at every height, and gives a four-legged character's outlines one scale and one blur. Legs, neck, head and tail pass through as before. How well the body's sections match the true model (overlap, before and after): cat 66% to 77%, horse 76% to 83%, dog 72% to 77%, pony 83% to 85%. Two-legged characters come out the same as before. Not checked on the forest deer: its pictures were not on the computer this was built on. Test: rebuild `forest_deer` and look at its back and belly from the front and at 45 degrees |
| 15b-5 | Wings held out to the sides: birds and dragons (taxonomy: avian, draconic) | Built 22 Dec, for SAI to test. The round barrel that shapes a body cut the wings off, and what was left was thinner than one cell of the grid. Wings are now a hull of their own from the top and front pictures (`sheet3d/src/wings.rs`), with four bones each and a `wings_up` pose; a bird gets a body along its length and one pair of legs. **It needs a TOP picture.** Outline match, mean of 9 views, before and after: dragon 56 to 85%, seagull 61 to 90%, eagle 63 to 85%, a drawn dragon with raised wings 75 to 89%. Also found and fixed: the top picture could be turned back to front (the deer and the drawn dragon), so its head is now always taken to be at the top edge, as the prompts ask. Left: raised wings are blocky from behind, and an upright character with wings is not shaped yet. Characters without wings come out the same as before |
| 15b-9 | Tails on two-legged characters (taxonomy: reptilian) | Built 22 Dec, for SAI to test (`sheet3d/src/tail.rs`). Nothing in the front or back picture shows how wide a tail is, so it came out as wide as the hips, or in three copies. It is now found in the side picture, as wide as it is tall when there is no top picture, and has four bones that wave in every clip. The hips were put between the body and the tail, which made spikes behind the legs, and the arms' outline ran back over the hips as a ledge; both are gone. Outline match, mean of 9 views, before and after: with a top picture T-rex 90.8 to 92.3%, kaiju 88.2 to 91.5%; without one T-rex 86.7 to 90.3%, kaiju 83.2 to 90.0%. A person and a fox come out the same as before. Left: the tail's tip is a thin stub, and the kaiju has colour patches on its thighs (row 15b-4) |
| 15b-4 | Colour from grazing views: where a picture sees a surface edge-on, its colour smears | Waiting |
| 15b-10 | Bodies without legs (taxonomy: aquatic, serpentine). The CC0 shark comes out lumpy with broken fins, the snake ran past 110 s with no model | Waiting |
| 15b-11 | Many legs and tentacles (taxonomy: insectoid, multi-legged, tentacled). The legs of the CC0 spider merge into sheets | Waiting |
| 15b-12 | Test round for the other types in SAI's Concept Art Taxonomy: undead, android, mecha, construct, biomechanical, amorphous, elemental, botanical, eldritch, hybrid, floating, swarm; the 12 prop types (one tried, a chest: 91%); the 18 places, which the `env` step makes (it has four landscapes: temperate, tropical, alpine, desert oasis, plus rooms from floor plans; no underwater, volcanic, space or city) | Waiting. One sample of each that works goes in `studio/samples/sheet3d` |
| 15b-13 | Complex models from parts: each part gets its own sheet and hull, then the parts are joined on the skeleton. `sheet3d attach` already does this for hats and swords | Waiting: a join that blends the seam, and a parts list in `script.json` |
| 15b-14 | Tell the kind of character from its pictures, so each kind gets its own code | Waiting. Wings and birds are already found by measuring the outlines |
| 15b-6 | A white character on a white background: the outline finder keeps only near-white as background, so thin parts are lost (the CC0 bunny's ears) | Waiting: a coloured or grey background in the picture prompt, or a finder that tells the subject's white from the background's |
| 15b-7 | Small mouth and jaw marks seen on the CC0 tests: with the mouth open, one corner shows through at 3/4; a dog's open lower jaw stands out as a flat shelf | Waiting |
| 15b-8 | Heads and tails of four-legged characters are still boxes in section (the cat's and the dog's heads, all four tails): the barrel of 15b-3 only covers the body. A faint line can also show where a leg joins the body | Waiting: the same kind of round section along the tail and the head |

## Not in this repo

| # | What | How |
|---|---|---|
| 8/9 | comic-lab and game-lab | started in their own repos; they take this repo as their starting point, and the sections they need are passed to them as text, so their own LLM decides how to build them. That text is `docs/HANDOVER_COMIC_AND_GAME_LAB.md`: what exists here, where, and how well it works |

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
| 15 | sheet3d fixes: the forest deer keeps its legs, antlers and snout (rebuild `forest_deer`); hands take their colour from the hands; textured models keep their colours when split into clothes; `"finger_spread": 2` on a character fans its fingers; a place's set piece can be a floor plan picture (`studio/tools/floorplan.py`) | Tried here on the deer and the CC0 sample. Windows uses the rebuilt `sheet3d/bin/windows/sheet3d.exe` |
| 16 | FilmCraft's own transitions read back (dissolves, dips, push, slide, wipes, whip, zoom, flash); SoundCraft for sound edits; TextureCraft to paint a character's colours. All on the desk, each next to the editor it already had | Tested with filmcraft-cli 0.21.1, soundcraft-cli 0.21.0 and texturecraft-cli 0.7.4 built from source, without windows. On Windows, set `SOUNDCRAFT` and `TEXTURECRAFT` (their CLIs sit next to them) |
| 17 | The CC0 sample character: `python -I tools/pipeline.py run projects/cc0_sample/job.json`, then try the face, bone, Blender and TextureCraft steps on it | `studio/projects/cc0_sample/README.md`. Builds in about 30 s here |
| 19 | The two-way Blender edits: Edit in Blender on a character, change it, save, Run on / re-render | Checked here with Blender's Python (`bpy` 5.3.1) and no window: a new bone, the colours and the face joints survive, and the walk clips are made from the edit. A test does the same where `BLENDER_PY` is set |
| 20 | The desk's draft box, light copies and mix.json edit | Built: the draft tick on Run on / re-render skips the colour grade, the light H.264 copies are made one at a time in the background, and the mix step offers `mix.json` (made with defaults the first time) |
| 21 | Everything on Windows, once the rows being built are done, the thumbnails in VectorCraft included | `studio/THUMBNAILS.md`; Windows uses the toolchain bundle's `vectorcraft-cli.exe` |

## Settled

| Date | Choice | Answer |
|---|---|---|
| 2026-12-22 | Reference pictures: one sheet or one picture per view | One sheet with all nine views, cut up by `studio/tools/sheet_pictures.py`; a bad view is made again alone (`redo`). With Nano Banana 3 a 4K sheet costs $0.13, 2K $0.07 to $0.09, 8K $0.37; nine separate 1K pictures about $0.45. The sheet also matched better (fox 89 against 86%, person 89 against 87%), because its 45 degree views really turn. 2K scored as well as 4K, and 8K no better |
| 2026-12-22 | Picture style | Matte clay (simple rounded forms, solid colours) is the default of `sheet_pictures.py`. Six styles, one person and one fox each: clay had the best 45 degree views in both (person 90%, the others 71 to 81%; fox 81%, the others 70 to 78%). One run per style, so a first indication. Avoid painted and photo-real for animals: colour at 45 degrees fell to 54 and 47% |
| 2026-12-22 | Lighter models: meshoptimizer or MeshLib | meshoptimizer (MIT). MeshLib's licence is non-commercial, and it drops skeletons, weights and clips. Its simplifier followed the surface closer than `gltfpack` (police model at 25%: 0.025 mm off on average against 0.108 mm), but most of that gap is `gltfpack` also protecting colours, UVs and weights: on the bare shape meshoptimizer gets 0.038 mm. The setting is `model_quality` in `script.json`, or `quality` on one character or prop: `high` (as built, the default), `medium` (about 25% of the triangles), `low` (about 10%, far away only). Only the copy Godot loads is lighter (`studio/tools/mesh_quality.py`); places and trees are not covered |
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
