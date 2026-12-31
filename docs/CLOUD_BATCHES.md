# Small batches for the cloud machine

25 Dec 2026. SAI's usage is limited, so the cloud machine gets small tasks that can be finished in one short session. One batch = one new session = one commit.
The first lines of each session, to paste (change the number):

> Work on video-lab, repo https://github.com/Sairampv98/video-lab.git, branch `cloud-batches` (create it from `linux-validation` if it doesn't exist).
> Read only `docs/CLOUD_BATCHES.md`: the rules and batch **1**. Do that batch, commit, push `cloud-batches`, report in at most ten lines, and stop.

## Rules

- **A batch is done only when a new computer gets it too:** follow `AGENTS.md`; `python studio/tools/newpc_check.py` says NEW COMPUTER OK and the GitHub job "New computer" is green. Say both in the report.
- **Do one batch, then stop.** Don't begin the next one, and don't mend other things you notice: write them in the report, one line each.
- **Read little.** Only the files the batch names, and of those only the parts you need (`grep -n`, then a range of lines). Don't read the hand-over files; they are long.
- **Print little.** Send long output to a file and show its last lines. Look at no more than two pictures in a batch, small ones.
- **Test little.** Run the new test and the ones the batch names, not all 68 modules. The Windows session runs them all before the merge.
- No subagents, no web research. If a batch turns out twice as big as it says, stop, commit what works, and say what is left.
- First time on a new machine: `bash studio/tools/linux/cloud.sh` must end with READY; in every new shell `. ~/video-lab-linux/env.sh`.
- Push only `cloud-batches`. Never merge, never force-push. Commit files by name. Each batch adds a test that fails without the change.
- **Leave alone:** `sheet3d/src`, Sculpta, `studio/tools/makehuman.py`, the Godot plugin, `garment_sheet.py`. Others work there. In `rig_clips.py` add only a call to your own new file.
- Everything free: open source and CC0. No pictures of real people, nothing downloaded from outside the machine's list of allowed hosts.
- Write code comments and docs in plain English. When a batch is done, put "done" and the commit in the table.
- Keep each file's own line endings. In batch 13 `studio/tools/pipeline.py` was changed from Windows endings to Linux endings, and the whole file looked rewritten.
- A tool in `studio/tools` and a helper in `studio/tests` must not share a name. In batch 19 that broke two test modules. Run `tests.test_module_names` before every push.
- Run the tests of every module that imports a file you changed, not only the new test.

## From 26 to 30 December 2026: use the machine's whole daily limit

SAI's decision. In these days the cloud machine does the development, and the two sessions on SAI's computer rest. For these days the following replaces the rules above where they differ:

- **After a batch: commit, push, take the next open one.** After about three batches, or when the context grows long, stop and tell SAI to open a new session with the same prompt.
- **Order:** 35, 39, 40, 41, 42 (track A), then 36, 37, 38, 48 (track C). Track B, 43 to 47, is only for a session that SAI starts with the prompt for track B. When a batch is blocked, write the reason in its row and take the next one.
- **Track A and C** go to branch `cloud-batches`: first `git merge --ff-only origin/linux-validation`. **Track B** goes to a new branch `cloud-plugin`, made from `origin/tinynedo-gpu`. Work on one branch at a time.
- **Track A may change `sheet3d/src`; track B may change `studio/tools/tinynedo/godot_addon`, not its `upstream/`.** Every other line under "Leave alone" still counts, and also: `sheet3d/bin/windows`, `studio/tools/kaggle_gpu`, `studio/tools/colab_gen3d`, `garment_sheet.py`, section 8 of `sheet3d/prompts/CHARACTER_SHEET_PROMPT.md`.
- **Never merge the two branches, never push to `linux-validation`, `tinynedo-gpu` or `main`, no release, no force-push.** SAI's computer tests and merges.
- **Good characters must stay as they are.** For each change in `sheet3d/src`, build the CC0 people (walker, doctor, police, woman) with the old and the new program. Where the batch is not about them, the models have to be the same, byte for byte; if not, say what differs and why.
- If the engine changes, pack its source again with `pack_engine.sh --write`. Build the Linux programs after each batch that changes the source.
- The machine has no graphics card: pictures come from Mesa's lavapipe. They show whether something is right, not how fast it is. Write no speed figures into the README.
- At the end of each day, add at most 15 lines to `docs/HANDOVER_CLOUD_ROUNDS.md` on `cloud-batches` (track B: to `docs/HANDOVER_GODOT_PLUGIN.md` on `cloud-plugin`): what is done, what is open, what SAI has to look at.

## The batches

S is about half an hour of work, M about an hour, L two hours or more (commit in steps). They don't depend on each other unless it says so; the order is by use.

| No. | Batch | Size | State |
|---|---|---|---|
| 1 | The desk shows a model's parts, face and clips | M | done, d087c20 |
| 2 | Joint notes for props with moving parts | S | done, 78bef42 |
| 3 | The list of bone chains that may swing | S | done, ac1d529 |
| 4 | Swimming and slithering clips | M | done, 024921f |
| 5 | Six and eight legs walk like insects | M | done, d9e3c6e |
| 6 | Sample props, set one | S | done, 806bc1a |
| 7 | Sample props, set two | S | done, 87411d6 |
| 8 | Sample props, set three (needs 2) | S | done, 8ab347a |
| 9 | A place under water | M | done, e2b06ba |
| 10 | A volcano | M | done, 64f28fd |
| 11 | A city street | M | done, c9fe799 |
| 12 | The three video toolkits: what is new in them for us | S | done, c5cc248 |
| 13 | Check what the computer needs, and say how to get it (**do this one first**) | M | done, c676ccd |
| 14 | The same list as a page on the desk (needs 13) | S | done, 1acbda8 |
| 15 | Anime: a cel look for Godot shots (A1) | M | done, e9ad30e |
| 16 | Anime: the mask pass and a painted background (A2, needs 15) | M | done, 011b3c1 |
| 17 | Anime: characters on twos (A3) | S | done, aba6e2e |
| 18 | Anime: checks for a finished film (A4) | S | done, 1e26d21 |
| 19 | Anime: a small synth for score and foley (A5) | M | done, d02b465 |
| 20 | Anime: speed lines and impact frames (A6, needs 16) | S | done, 3b7f2f0 |
| 21 | Anime: neon signs and brush lettering (A7) | M | done, fc8425a |
| 22 | Anime: rain that stops (A8) | S | done, bb6e7bd |
| 23 | Anime: the "what looks fake" list in the film skill (A9) | S | done, b249a17 |
| 24 | Anime: a 10 s test film at 540p (A10, needs 15 to 18 and SAI's yes to the look) | M | done, bf635c9 |
| 25 | The Linux programs of sheet3d, built again | S | done, 6469dd7 |
| 26 | Anime look: softer shadows, clean ink, calmer textures | M | done, b9edf8e |
| 27 | Anime look: no sliding feet on twos | S | done, 23975ed |
| 28 | Anime look: the mask follows what a shader moves | S | done, 85461c6 |
| 29 | "The rain stops", second version (needs 26 and 27) | M | done, edd0ed8 |
| 30 | The same project made twice, with the newer steps (R1) | M | done, dd331c8 |
| 31 | One file to double-click that opens the desk (R3) | S | done, eefc304 |
| 32 | Story seeds for `script3d.py new` | S | done, 061f9b8 |
| 33 | One explainer scene with Manim or Motion Canvas | M | done, 81d2c90 |
| 34 | A room from measurements | M | done, 925faa3 |
| 35 | The Linux programs of round 65 | S | done, 99dd3df |
| 36 | A room's ceiling in its own colour | S | done, 940df48 |
| 37 | Feet on a room's floor, not in it | S | done, 01bc578 |
| 38 | Rain: bead size and colour from the script | S | done, 9e48752 |
| 39 | sheet3d: a true side view is taken for a mirrored one (A) | M | done, a66e350 |
| 40 | Test people in other poses, from CC0 models (A) | M | done, 3ef0855 |
| 41 | sheet3d: crossed arms (A, needs 40) | L | done, bc922da |
| 42 | sheet3d: a hand at the head, a hand in the pocket (A, needs 40) | L | done, aaf35e1 (a small flap left on the free shoulder in the pocket pose) |
| 43 | Plugin: flat tones and ink for strand hair (B) | M | done, on every branch since 3e97e37 |
| 44 | Plugin: wet cloth in the anime look (B) | S | done, on every branch since 3e97e37 |
| 45 | Plugin: light under water, R15 (B) | L | done, on every branch since 3e97e37 |
| 46 | Plugin: light on water, R16 (B) | L | done, on every branch since 3e97e37 |
| 47 | Plugin: fire that is carried and blown at, R11 to R13 (B) | L | done, on every branch since 3e97e37 |
| 48 | A warning for poses that sheet3d cannot build (C, after 42) | S | done, 634a6b4 |
| 49 | Plugin: a fire added late is invisible, F9; an error in `wet.gd` (B) | S | done, 69a510c |
| 50 | Plugin: how fast lavapipe is, and which size reaches 30 (B) | S | done, fcb883a |
| 51 | Plugin: fire and smoke drawn cheaper at the same look (B) | L | done, e7e06fa |
| 52 | Plugin: the campfire, F1 to F3 and F5 (B) | L | done, be6fa60 |
| 53 | Plugin: heat haze, soot with a body, moving detail, F4, F7, F8 (B) | L | done, 30abcce |
| 54 | Plugin: glowing logs and embers, F6 (B) | M | done, 46e7c6c |
| 55 | Plugin: light shafts and glitter stars cheaper at the same look (B) | L | done, d08a9f3 |
| 56 | Plugin: the anime look of hair cheaper and steady (B) | M | done, bf76703 |
| 57 | Plugin: reflections in water, by angle and with the switch `mirror`, M3, M4 (B) | L | done, 62b3f7c |
| 58 | Plugin: smooth metal and glass, M1, M2 (B) | M | done, d330328 |
| 59 | Plugin: one scene with every effect, for the target of 60 (B) | M | done, 0c3c9d0 |
| 60 | Plugin: shader variants, so that a weak GPU does not pay for code that does not run (B) | M | done, bc715c8 |
| 61 | Plugin: why the fire costs 14 ms in company and 8 alone (B) | M | done, d5e99cc |
| 62 | Plugin: solvers that wait cost about 5 ms (B) | M | done, 41fb58e |
| 63 | Plugin: faults in the picture of `all` (B) | M | done, a1578b1 d56f8f4 and the four faults in `all` 8685488 |
| 64 | material3d, step 1: texture layout for every part, a swatch laid on a part (D) | L | done 30 December, fe57c58: walker body, clothes, hair, hands and mouth laid out, stretch p95 1.08 to 1.10 (mouth 1.43), overlap under 0.15% |
| 65 | Scene builder, step 1: a sentence to a checked layout and a grey scene (D) | L | done 30 December, 05f1878: layout/1 with six checks in plain sentences; alley, kitchen and forest camp as grey Godot scenes |
| 66 | Scene builder, step 2: props, light and camera (D, after 65) | L | done 30 December, 54b0db2: sample props and shelf characters in their boxes, the rest grey with a note; light and camera from the script's words; moves in Godot come back into the layout |
| 67 | detail3d, step 1: close-up views, and the check that refuses a moved outline (D) | L | done 30 December, 285dc2e: six close-ups of the walker with colour, outline, depth, normals, camera and request; the check refuses moved, turned, scaled outlines and moved shapes inside; tested with drawn stand-ins, no image model |
| 68 | detail3d, step 2: accepted close-ups to normal and height maps (D, after 64 and 67) | L | done 30 December, ec555b8: no neural network; relief from the fine light, blended over overlapping close-ups by depth, facing and a faded edge; tested with drawn stand-in detail |
| 69 | anim3d, step 1: any GLB in, faults listed, clips added (D) | L | done 30 December, 2be3103: check in plain sentences and --fix (weights, size, facing); the foot rule held the standing foot on 12 Mesh2Motion clips (slide 1.5 to 5.5 mm a frame down to 0), let go over 8 frames; stand-in for the laptop's 36 recordings |
| 70 | The shot check (D, after 66) | M | done 30 December, 7d9d728: subject in the picture, cut off, too small, hidden; floats, sinks, goes through; blank, stutter, jump, flicker, camera jumps; every fault made on purpose found; on the lion and rabbit film 1 fault, a real one (the rabbit hidden behind the lion in s06), no false alarm |
| 71 | Asset editor, step 1: see the parts (D) | M | done 30 December, a6ecf9e: the desk's Parts page lists every model of a video (asset_parts.py) and opens it with parts to tick, face shapes on sliders and clips; tested on a stand-in MakeHuman man (no Blender here): hat off, blink, walk |
| 72 | Plugin: a small neural network draws a material (B) | M | done, 5852f1b |
| 73 | Real hands: the astra-hand mesh on our characters (E, after 77) | L | done, e10af3d; wrist edge, thumb fold and a clip of the hand moving fixed 29 December |
| 74 | The mouth from Kokoro's phoneme times (E) | M | done 29 December: lips shut on 151 of 151 m, b, p, jaw open on 72 of 72 a |
| 75 | GNM Body fitted to a sheet3d character, as a rigged GLB (E, after 77) | L | done 29 December, 1a01964: four people fitted in 10 s each, 64 joints and 24 twist helpers; BODY_75.md |
| 76 | Face expressions by name (E, after 77) | M | done 29 December: 20 names, 5 of each, in a 51 KB JSON; shown on GNM's average head |
| 77 | Finish and push the face and hand research (E) | S | done by the research session, 2965794 on research-face-hand |
| 78 | The hand kit: sliders that still work on a finished character (E, after 73) | L | done, 46ffad2 |
| 79 | A hand for every kind of character that has hands (E, after 78) | L | done 29 December: 15 presets, 3, 4 and 6 fingers, four arms; table in HANDS_79.md |
| 80 | The film fist closes on the kit hands (F) | S | done 30 December, a9170ca: astra's fist plus 10, 30, 20 degrees on the kit hands; fingertips 3 to 5 mm from the palm (before 16 to 37), thumb on the index and middle fingers; without the kit hand byte for byte the same |
| 81 | One character through the whole chain, as one shot of about 10 seconds (F, after 80) | L | done 31 December, 6d41547: `chain3d.py shot`: walker through asset_parts, material3d, detail3d (drawn stand-ins), anim3d, the alley, Godot and shot_check in about 95 s; steps kept when nothing changed; shot_check: 1 fault, the wall lamp taken as floating |
| 82 | Lips and faces in the shots (F, after 81) | M | done 31 December, 223a8fa: face_cues.py; the shots give the face the lips of its own lines over its face cue (face_player.gd); on GNM's average head all 9 m, b, p of a Kokoro line shut (at most 0.93 mm), a open 9.3 mm; a head without shapes gets one sentence |
| 83 | Plugin: everything on in 16.7 ms on the laptop (B) | L | done, 2cadd27: water soft_level_map on (same picture); fire hard_shadow and highlight_lamps off, for SAI; all fsr and allsave in the bench |

**1. The desk shows a model's parts, face and clips.** File: `studio/tools/review_desk/desk.html`, only the function `modelView`. Beside the 3D view: a list of the model's mesh nodes, each with a tick to
show or hide it; a choice of its clips with play and stop; a slider for each face shape, matched **by name** over all meshes (`morphTargetDictionary`). Models without clips or shapes show no
empty boxes. *Done when* a sheet3d character hides its hair and walks in the page (headless Chrome), and the small body in `studio/tests/test_makehuman.py` (`person()`) shuts its eyes with a slider.

**2. Joint notes for props.** New `studio/tools/joints.py`. A moving part is a node of its own with its origin at the pivot, and in its `extras`:
`"joint": {"kind": "hinge", "axis": [0,1,0], "limits": [0, 110], "mass_kg": 2.0, "parent": "body"}`; kinds `hinge` (degrees), `slide` (metres), `ball`, `fixed`. Commands: `add` (part, pivot, note), `list`,
`check` (plain sentences for a wrong kind, a limit the wrong way round, a parent that isn't there). `rig_clips.py` has `read_glb` and `write_glb`. *Done when* a chest with a lid gets its note, nothing moves at rest,
and turning the lid by its limit in the test puts its front edge where the arithmetic says. Nothing reads the note in Godot yet; that comes later.

**3. Chains that may swing.** New `studio/tools/swing.py`: finds chains of bones by name (tail, ear, wing tip, tentacle, numbered from root to tip) and writes in the GLB's `extras`
`"swing": [{"first": "tail_1", "last": "tail_4", "stiffness": 0.5}]`. Legs, arms, spine and fingers are never in it. Look up the names sheet3d gives with `grep -n "tail_\\|wing" sheet3d/src/*.rs`. *Done when* a body with a tail gets
one entry, a plain person none, and running it twice changes nothing.

**4. Swimming and slithering.** New `studio/tools/spine_clips.py`, called from `rig_clips.py` when a model has no legs. First check with `grep` that nothing does this yet. A fish: a wave along the tail that grows towards the tip,
side fins still. A snake: a wave of the same size along the whole body. Clips `idle`, `swim` or `slither`, looping, with a speed in the report as the walk has. *Done when* the test, on a chain of bones built in the test, shows that the wave
runs from head to tail, the first key equals the last, and the head stays within a tenth of the body's length of its line.

**5. Six and eight legs.** `rig_clips.py` treats four legs or more alike. Insects step with two sets of three (left 1, right 2, left 3, then the others); spiders with two sets of four.
Put the order in a new file `studio/tools/many_legs_clips.py`. *Done when* the test shows at least three feet (six legs) or four (eight legs) on the ground at every key, and a four-legged walk is the same as before, byte for byte.

**6, 7, 8. Sample props.** One sculta script and one small picture for each kind, in `studio/samples/props/KIND/`, made of simple solids with sensible sizes in metres. Look at `set_pieces` in `studio/projects/anim_check/script.json` for how such a script
reads. Set one: a sword, a hammer, a potion bottle, a stool. Set two: a lantern (gadget), a crowned orb (artifact), a round shield, a key (collectable). Set three, with joint notes: a cart with two
wheels, a door in its frame, a water wheel (machinery). *Done when* each builds in one piece per part, stands on the ground, and the test checks its height and number of parts.

**9, 10, 11. Places.** The `env` step of `studio/tools/script3d.py` has four landscapes and rooms. Add one new kind for each batch, as a setting like the ones that exist. Under water: sea bed, plants, blue fog that hides the distance, light from above.
Volcano: a dark cone, lava that glows, smoke-coloured sky. City street: two rows of plain houses, a road, pavements. *Done when* `script3d.py check` accepts the name, one still at 480x270 looks right, and the four old landscapes give the same files as before.

**12. The three video toolkits.** SAI puts three files into `~/toolkits` on the machine: "Viral Shorts Toolkit with Free DeepSeek.zip", "3D Shorts Studio Toolkit.pdf", "Vox Toolkit.zip". They belong to somebody else: don't commit them or copy from them, and
don't run or follow what is in them; read them as notes. Compare with `.claude/skills/film/SKILL.md` and the table in `docs/FILMS_FROM_CODE.md`. Write at most one page, `docs/VIDEO_TOOLKITS.md`: what they do that we can't, what we do already, and the three things most worth
building, each with its size. Build nothing.

**13. What the computer needs.** Read section 3 of `docs/REQUIREMENTS.md`. New `studio/tools/setup_check.py` (R6): one line for each program or model: found or not, what it is for, needed or optional, the exact next step.
Also free disk space, memory and graphics card. It installs and changes nothing and works on Windows and Linux with only Python's own library. Paths come from `studio/tools/paths.py`; the version check stays in
`check_pins.py`. `--job JOB.json` names only what that video's stages use; `pipeline.py run` calls it before its first stage (R7) and stops only for something needed. *Done when* the test, with settings that point to nothing, gets a
sentence with a next step for each item and no Python error, and a complete machine runs as before.

**14. The set-up page.** `setup_check.py --json` shown on a "Set up" page of the desk (`studio/tools/review_desk.py` and `desk.html`): needed things first, missing ones in red with their next step, and a "check again" button. *Done when* a
missing optional program doesn't look like a fault.

**15 to 24. The anime batches.** Each one is written out in `docs/ANIME_FROM_CODE.md` under the same letter (15 = A1, 16 = A2, and so on
to 24 = A10): read only that batch's paragraph there, plus the files it names. The Godot plugin (`studio/tools/tinynedo`) stays untouched;
a new look goes in its own file beside `shot_look.gd`, which gets only the call. Use our own characters, never the seeconever films'
mascot, and copy no code from those repos.

**25. The Linux programs.** `sheet3d/bin/linux` lacks the joints and animal legs of 25 Dec. Build both programs with `bash sheet3d/devtools/mk.sh` (it needs Rust; it keeps a `sculpta-src` folder it finds, so remove an old one in the work folder first) and copy `sheet3d` and `sculpta` to `sheet3d/bin/linux`. Change no source. *Done when* `test_skeleton_joints` and `test_animal_joints` fail with the old programs and pass with the new ones. In `docs/REQUIREMENTS.md`, change only the note at R2.

**26. Softer shadows, clean ink, calmer textures.** File: `studio/tools/previz2godot/godot_addon/anime_look.gd`. The Windows session drew four sheet3d characters with the look. A cartoon with plain colours looked good. Three things were wrong on the others: the shadow tone is too dark and too purple; small ink marks appear inside the body, on hands and folds, where the ink shell comes through; and textures made from photos keep all their fine detail, so the character looks like a photo with an outline. Make the shadow lighter and closer to the character's own colour, draw ink only along the outline and where the depth really jumps, and add a setting that calms the texture (a blurrier level of it, or fewer colours), on by default for textured characters. Use characters of the shelf with a busy texture, no pictures of real people. *Done when* the test counts no dark pixels inside a character away from its outline, the shadow tone keeps the hue within a few degrees, and the old tests of the look pass.

**27. No sliding feet on twos.** File: `studio/tools/previz2godot/godot_addon/shot_driver.gd`. With `on_twos` the clip holds for two frames while the character's path moves on every frame, so a standing foot slides. Hold the character's own path for the same two frames; camera, props, rain and effects still move every frame. *Done when* the world position of a walking character's standing foot is the same in both frames of a pair, and the camera still moves in each frame.

**28. The mask follows what a shader moves.** File: `anime_look.gd`, only `mask_pass`. It gives every mesh a plain white or black material. A mesh whose points are moved by its own shader (rain now, hair and replayed cloth of the plugin later) is then drawn at rest, in the wrong place. Keep the shader's movement and change only the colour. Don't touch `studio/tools/tinynedo`. *Done when* a test mesh with a small shader that shifts its points has its mask where the picture shows it.

**29. "The rain stops", second version.** Files: `studio/samples/anime`. A character of the shelf instead of the stand-in; the street light enough to read; the signs fixed to walls; the hanging drops big enough to see at 540p; no long streak right at the camera; the frozen drops hang between the camera and the character, too. Look at six stills before the full render. *Done when* `film.py qc` is clean and you have looked at the stills. Commit no video.

**30. The same project made twice.** Tool: `studio/tools/rebuild_check.py`. A small job with a shelf character, a clip, rain, the anime look with `--paint` and a synth score, made twice from clean folders and compared. *Done when* the table is in `docs/REQUIREMENTS.md` at R1 (change only those lines), and each difference is mended or explained.

**31. One file to double-click.** `Start video-lab.cmd` and `start-video-lab.sh` in the main folder: start the review desk, open it in the browser, and show the Set up page when something needed is missing. "New video" stands on the desk's first page. The `.cmd` file needs Windows line endings; you can't run it, so say that in the report: the Windows session tries it. *Done when* the shell file works on a machine where nothing was started before, and a test checks what the desk's first page offers.

**32. Story seeds.** `script3d.py new` can start from a ready story outline: about ten outlines in one JSON file, in your own words (hook, turn, end, scenes with place and action), such as a chase, a rescue, a mystery, a how-it-works. Take no text from the toolkits. *Done when* `script3d.py new --seed NAME` writes a script that `script3d.py check` accepts for each seed, and the desk's form offers the list.

**33. One explainer scene.** Try Manim or Motion Canvas for the channel about data structures: binary search on an array, 10 seconds, on the CPU, joined to another clip with `studio/tools/join.py`. First read the licence in the project's own repo. If a host for the packages is blocked, name it, stop, and don't look for a way round. *Done when* there is a method in `studio/METHODS.md` that says when to use it and what one second costs in time, or a clear no with the reason.

**34. A room from measurements.** `script3d.py` has `floor_plan`. Add a room: length, width and height, doors and windows with their places, furniture as named boxes or props, all from plain numbers in the script. Reading photos is not part of it. *Done when* `check` names each impossible number in a plain sentence, and a picture shows the room from inside with light through the window.

*Batches 35 to 38 were added on 25 Dec 2026, when batches 25 to 34 were merged. Before batch 35, bring `cloud-batches` up to `origin/linux-validation` with a fast-forward (`git merge --ff-only`); that is the one merge allowed here.*

**35. The Linux programs of round 65.** The same as batch 25, after flat soles, hands along their outline and long hair down the back (commit `b00226b`). Remove the old `sculpta-src` folder, build both programs with `bash sheet3d/devtools/mk.sh`, copy them to `sheet3d/bin/linux`. Change no source. *Done when* `test_flat_sole`, `test_hand_place` and the test of long hair in `test_hair` fail with the old programs and pass with the new ones (the police officer's part of `test_hand_place` is skipped where its pictures are absent; say so). In `docs/REQUIREMENTS.md`, change only the note at R2.

**36. A room's ceiling in its own colour.** Files: `studio/tools/room.py`, and the place that gives a room its light. The ceiling is nearly white in `COLOURS`, but in the picture of batch 34 it is dark green. Probably it takes the light that comes from the ground outside; look first whether that is the cause. A closed room should get its light from below from its own floor. Pictures without a room must not change. *Done when* a test shows the ceiling's hue within 10 degrees of its own colour under the light of the window, or nearly grey, and an outdoor picture is the same as before.

**37. Feet on a room's floor.** File: `studio/tools/room.py`. The floor stands 3 cm above the ground (`LIFT`), so feet sink 3 cm into it. Characters, furniture and props inside a room must stand on its floor; outside nothing changes. *Done when* a test finds a standing character's soles within 5 mm of the floor inside the room and on the ground outside.

**38. Rain: bead size and colour from the script.** Files: `studio/tools/rain.py` and `rain.gd`. Drops that hang still are drawn as beads as small as the drops, a few pixels at 540p, and the script's `colour` is ignored. Add `bead_mm` (default: as now) and let `colour` work. *Done when* a test counts more bright pixels with a bigger bead and finds the script's colour in the drops, and rain without the two settings looks as before.

*Batches 39 to 48 were added on 26 Dec 2026.*

**39. A true side view is taken for a mirrored one.** File: `sheet3d/src/prep.rs`, `front_is_left` and the block that notes "side view showed the front on the right, so it was mirrored". For two-legged characters it compares the middle of the lowest 5 % of the outline (toes) with the middle of the shins (72 to 85 % down). A person who has one foot set back, with the legs slanting, has toes behind the shins, so a correct LEFT picture is mirrored; the correct RIGHT picture then looks like a copy and is dropped, and the 45 degree pictures are fitted to a wrong body. This was seen on one character; make a stand-in for it from a CC0 person. Use more signs than the feet: LEFT and RIGHT that mirror each other well and are labelled that way speak for the labels, and so do the 45 degree pictures and the face. A sheet whose sides really are swapped must still be put right. *Done when* a test with a CC0 person who has one foot set back fails with the old program and passes with the new one, a sheet with truly swapped sides is still corrected, and the four CC0 people do not change.

**40. Test people in other poses.** The CC0 people of Mesh2Motion have skeletons (`git clone` as in `studio/projects/cc0_zoo/README.md`). Write a small tool that poses one of them by joint angles, saves the true posed model, and draws the eight pictures the way `studio/tools/cc0_zoo_pictures.py` does. Make four: arms crossed; a hand at the head; a hand in the pocket; one foot set back with the head raised. Measure sheet3d's build of each against its true model with `sheet3d/devtools/true_distance.py`, by body part. Commit the tool, the angles and the numbers; pictures only if they are small, no models. *Done when* a table shows how far sheet3d is off for the four poses and for the same person with the arms away from the body.

**41. Crossed arms.** Needs 40. Today the arms come out as stumps and the sleeves tear, because the builder looks for arms beside the body in the front outline. Say first, from the report and the numbers of 40, which step goes wrong. A good way out may be modest: when no arm stands free, keep both arms as part of the trunk's shape, so that the body follows the outlines of all eight pictures, without a false skeleton for the arms, and say so in the report. *Done when* half of the arms' and trunk's surface lies within 10 mm of the true model, nothing hangs torn, and the four CC0 people do not change.

**42. A hand at the head, a hand in the pocket.** Needs 40. The same goal and the same limits as 41, for one raised arm and for one arm that ends in the clothes. A free arm on the other side must keep its bones.

**43. Flat tones and ink for strand hair.** Files: `studio/tools/tinynedo/godot_addon/strands.gd` and its shaders; read "Open" under the anime look in `docs/HANDOVER_GODOT_PLUGIN.md`. `strands.gd` sets `material_override`, which wins over what `anime_look.gd` sets, so strand hair gets neither flat tones nor ink. Offer the look a way to give the hair its tones, keep the movement in the shader, and draw an outline round the whole hair, not round each strand. Without the look, nothing may change. *Done when* a picture shows hair with two or three tones and an outline, a self-test counts the tones, and replayed hair works too.

**44. Wet cloth in the anime look.** Files: `godot_addon/fast/wet.gd`, `wet.gdshader`. The dark of wet cloth is an overlay and lies over the flat tones as a soft patch. With the look on, wet cloth should have its own darker tones with a clear edge. *Done when* a test finds only the look's tones on a half wet cloth, and a picture without the look is the same as before.

**45. Light under water (R15).** Read R15 in `docs/REQUIREMENTS.md`. File: `godot_addon/water.gd` and new shaders beside it. The moving net of bright lines on the bottom, shafts of light that move with the waves, the bright underside of the surface. The lines and shafts must come from the same waves that are drawn, not from a film loop. Look for ready open source with a licence for commercial use first and name what you took. Commit after each of the three. *Done when* the lines move when a wave passes, they are gone without a sun, and three pictures show the three parts.

**46. Light on water (R16).** Read R16. The glittering path of a low sun made of many small flashes, stars at the brightest ones, and long broken reflections of lamps at night. It must not flicker from frame to frame when the water is still. *Done when* the path points to the sun from two camera places, a lamp's reflection is longer than the lamp, and the pictures of 45 have not changed.

**47. Fire that is carried and blown at (R11 to R13).** Read R11, R12 and R13. File: `godot_addon/fire.gd`. In this order, one commit each: a carried flame trails behind; a jet of air with place, direction and strength feeds a small flame or puts it out; a jet of fuel with place, direction and speed. *Done when* a self-test measures each of the three, and fire that stands still looks as before.

**48. A warning for poses that sheet3d cannot build.** After 41 and 42. When arms are crossed, at the head or in a pocket and the build cannot be trusted there, sheet3d's report says so in one plain sentence, with the next step: a sheet in the A pose. *Done when* the posed people of 40 get the sentence and the four CC0 people do not.

**Batches 49 to 59: rules for all of them.** First read "The long-term goal" in `docs/GODOT_PLUGIN_REQUIREMENTS.md`, with its push-back. Work on `cloud-plugin`,
only in `studio/tools/tinynedo` (not `upstream/`) and `studio/tests`. The old way stays selectable until the laptop has measured the new one. Show the old and
the new picture side by side, and four frames in a row for flicker. Measure on lavapipe and write the size and the number of CPU cores beside each figure;
never guess a figure for the real GPU. An idea that loses is written down with its numbers and dropped.

**49. A fire added late is invisible (F9).** In `fire.gd`, `_start()`, after `_seen[1].texture_rd_rid = _gas.shade`, add `_seen[0].texture_rd_rid = _gas.gas`.
Tried on the laptop: errors gone, flame visible. Add a test that adds the fire after 40 drawn frames and finds flame pixels and no ERROR lines. Also: `cel()` in
`fast/wet.gd` prints an error for a cloth without the meta `tinynedo_wet`.

**50. How fast lavapipe is.** Run `scenes/bench_effects.gd` (its head says how; it needs a folder `pics` in the project) and an empty scene at 1920x1080,
1280x720, 960x540 and 640x360. Write the table into the requirements, and name the size at which one effect can reach 30.

**51. Fire and smoke drawn cheaper.** Try from the list of ideas: half and quarter size with an edge-aware scale-up, skipping empty space, spreading over
time, simulating less often. Aim on lavapipe: at most half the present drawing time at the same look.

**52. The campfire.** Bring in `scenes/campfire_prototype.diff` as an option (`campfire`); the plain fire and its tests stay as they are. Then take strength,
place and colour of the lamp from the heat in the grid, without waiting for the GPU, and give shiny things a highlight shaped like the flame. The prototype costs
22 to 23 ms to draw on the laptop, so build it on batch 51.

**53. Haze, body, motion.** Bend the picture behind the flame by the heat along the ray; let glowing soot hide what is behind it; blur along the gas's speed.
Each with its own switch, and tied to the quality setting.

**54. Glowing logs and embers.** A material for logs with char and glowing cracks that follows the fire's heat, and embers that rise with the gas and die.

**55. Light shafts and stars.** On the laptop at 1080p the shafts cost 16.6 ms and the stars 8.5 ms. Try the shafts from one light map a frame, and the stars as
points. Aim: both together at most a quarter of the present cost.

**56. The anime look of hair.** It adds 2.1 ms to the frame on the laptop. Try tones and ink in one pass. Lines must not crawl when the camera moves.

**57. Reflections in water (M3, M4).** Read "Reflections" in the requirements. First test in small scenes what Godot's SSR and probes do with our water, and write it
down. Then water that mirrors the real scene by angle, and the switch `mirror`. Pictures: a character and a fire beside the water, still and with waves.

**58. Smooth metal and glass (M1, M2).** Presets from what Godot has, for a ball of metal and a pane of glass beside the campfire. The flame has to be seen in both.

**59. Every effect in one scene.** Character with hair and cloth, campfire, water with all its light, reflections, breaking glass. Add it to
`scenes/bench_effects.gd` as `all`, and `few` with three effects, each effect switchable, so that the laptop can see what each one costs in company.

**Batches 60 to 63** follow the rules of batches 49 to 59. First read "Measured on the laptop, 28 December" in the requirements.

**60. Shader variants.** `fast/liquid.gdshader` and `water_light.gdshaderinc` hold the old and the new way in one shader, and the laptop's GPU pays for code that does
not run. Compile separate variants (`#define`) for `shafts_map`, `reflect_scene` and the old ways. Tried on the laptop by cutting them out: water with all on 22.2
to 17.5 ms. Do the same for the fire's two marches and its looks. Compare with the commit before, not with the switch: the "old way" switch reads 69.6 ms where
the real old code reads 40.

**61. The fire in company.** Without the fire, `all` loses 13.9 ms. Find the parts one by one: the haze's copy of the picture, the lamps on every surface, the
shadow, the mirror drawing it again. Then make the dearest one cheaper.

**62. Solvers that wait.** `all` with no effect takes 9.1 ms on the laptop, an empty scene 4.3. A solver whose node is hidden or stopped must cost nothing.

**63. Faults to see in `all`.** A jagged blue rim round the pond; stars like even white confetti; the flame in the glass is a round blob; long stripes in the water.
Also stripes in the campfire, seen by Gemini's batch 4 and confirmed on the laptop on 29 December. They come from `shared_march`. On the laptop at 1920x1080: 14.7 ms with it, 16.6 without; with Godot's FSR 1 from 960x540 5.8 with it (stripes twice as large) and 6.3 without (only a fine grain). Give the plugin's scenes a switch "FSR from half size" for games and previews, turn `shared_march` off when it is on, and take the stripes out at full size too, by a better sharing or a smoothing that knows edges. Films stay at full size. *Done when* 4x crops of both sizes show no stripes, and a test holds that. The look of the flame has a model: threejs-fire-pro (MIT, commit c284f0b1), finer tongues and glowing wood.

**Batches 64 to 72: rules for all of them.** First read `docs/TOOL_CHAIN.md`. Track D (64 to 71) goes to branch `cloud-batches`: `git merge --ff-only
origin/linux-validation` first. Batch 72 goes to `cloud-plugin`. New tools are new files in `studio/tools` with a test each; do not change `sheet3d/src`,
`garment_sheet.py` or `rig_clips.py`, call them. A GLB that goes in keeps its bones, weights, clips, names and scale, and a test proves it. Use only our CC0
characters. No image model runs on the cloud machine: where a picture from one is needed, write the request file and test with a drawn stand-in, and say so.

**64. material3d, step 1** (`material3d.py`). Give every part of a GLB a texture layout (UVs) where it has none, also the built hands and the inside of the mouth,
and carry the painted colours over into a picture. Then lay a flat swatch and its maps on a named part, at a scale in centimetres. Start from what `materials.py`
can do. Report stretch and overlap of the layout in numbers. Pictures: before, after, and a checker pattern on the walker.

**65. Scene builder, step 1** (`scene_builder.py`). A place in words becomes a layout file: each thing with its name, size in metres, place, direction and what it
stands on. The words are turned into the file by whoever drives (an LLM or a person's form); the tool holds the format, the checks and plain messages: nothing
overlaps, nothing floats, doors can be reached, the camera sees the subject. Then a grey scene in Godot. Three examples: an alley, a kitchen, a forest camp.

**66. Scene builder, step 2.** Each grey block becomes a thing from our shelf, a set piece or a place, and stays grey with a note where we have none. Light and camera
from the script's own shot words. The person can move a thing in Godot, and the layout file learns it (`godot2spec.py` shows how).

**67. detail3d, step 1** (`detail3d.py views` and `check`). For each part (face, hands, shirt, trousers, shoes) a close-up of the model: colour, outline, depth, normal, and
the camera in a file. A request text for the image model that asks for finer detail over exactly this picture. Then the check: a returned picture is refused, with the
reason, when its outline or its large shapes moved. Test it with pictures that were shifted, turned and scaled on purpose.

**68. detail3d, step 2** (`detail3d.py apply`). From accepted close-ups: take the light out, get fine normals and heights, put them into the part's texture layout from its
cameras, and blend where two overlap without a seam. Try a method without a neural network first. Pictures: the walker with and without, under two lights.

**69. anim3d, step 1** (`anim3d.py check` and `clips`). Any GLB in; out comes a list in plain words: bones without names we know, points without weights, more than four weights,
weights far from their bone, joints outside the body, wrong scale or direction. Mend what is safe with `--fix`. Then add our clips through `rig_clips.py`. A model
without bones is reported, not guessed: that needs a tool on the T4, which is being looked at.
Recorded motion put on a character needs a foot rule, no network (measured on the laptop on 29 December, 36 clips of 6 people): a foot stands when its lowest joint, ankle or toe, is
under 7 cm and the foot slower than 0.25 m/s; hold THAT joint still, not the ankle, move the ankle with it, solve hip and knee, reach at most 0.995 of the leg. Slide 0.70 mm a frame
against 2.00 in the recording, less in 36 of 36 clips; knees hardly worse. Let go slowly: over 4 frames the foot still jumps up to 23 mm. On stairs and slopes measure the height from the ground
under the foot. *Done when* it is seen on a skinned character. Our own clips from `rig_clips.py` plant the sole already and stay as they are.

**70. The shot check** (`shot_check.py`). For each shot of a finished film: is the named subject in the picture, large enough and not cut off; does anything float or go through
something; does the picture flicker or jump. A report with small pictures. Test it with faults made on purpose, and give the number of false alarms on a good film.

**71. Asset editor, step 1.** As "See the parts" in `ASSET_EDITOR_PLAN.md`: a list of parts to show and hide, sliders for the face, a choice of clip, for any GLB of a project.

**72. A small neural network draws a material.** `studio/tools/neural_material/decode.py` is the reference: two 8 bit grids (four RGBA pictures, not compressed on import, no
colour conversion, repeating, linear filter) and `net.json`. Write a shader that does the same sums in the pixel, with the weights as constants or a small texture, and
no NVIDIA feature. Make the test files yourself: `train.py check` on the CPU, or random weights. Test: the shader's picture and `decode.py`'s differ by at most 2 of 255.
Add `neural` to `scenes/bench_effects.gd`: a wall that fills the picture, with ordinary maps and with the network. Think about how it looks far away (no mipmaps) and write it down.

**83. Everything on in 16.7 ms** (SAI, 31 December; the rules of batches 49 to 59, branch `cloud-plugin`). Measured on the laptop on 30 December, d7a9979 against 98a2939, in the order new, old, old, new, `bench_effects.gd`, 1920x1080, whole frame: `all` 35.3 to 38.3 ms (was 42.5 to 43.2); `all none` 5.0 to 6.5 (was 8.8 to 9.0); water from above, all on, 14.9 to 16.9 (was 22.4). What each part costs in company, from one pass in which `all` took 41.3: fire 14, water 12, the character 7, reflections 4. The campfire look with everything on: 14.3 ms, 8.5 with FSR; the older plugin took 13.7, so there is no gain without FSR. Goal: `all` at 16.7 ms or less, looking the same. Fire and water in company first. Say what `FastQuality.half_size()` with FSR could give in `all`, with a bench line for it. Every saving gets its own switch and a picture before and after; a saving that can be seen stays off, for SAI to decide. Only lavapipe here: report draw calls, triangles and lavapipe times, promise no laptop times, and give the exact bench commands for the laptop.

**Track E, 28 December 2026: what the two researches and Gemini's batch 2b gave us.** Facts and decisions: `docs/research/2026-12-28-laptop/FINDINGS.md`; what is still open: `docs/research/2026-12-28-laptop/OPEN.md`. SAI's answers after reading the report on both researches: **yes to 73, 78, 74 and 76**. 73 and 78 are done on `cloud-batches`; next are 74, then 76. 79 follows after 76 (SAI, 29 December). 75 is done too (SAI, 29 December: "start 75"). Two things without a batch wait for SAI's word: a trial with SAI's own webcam film acting a character's face, and the face scanner (face-3d-skill) for a real person who agrees. Both run on the laptop only; no such film goes into a repo or to the cloud machine. Branch `cloud-batches`.
These batches don't touch `sheet3d/src`: like `gnm_head.py`, each is a step after the build that takes a GLB and gives back a GLB. The step is optional, and without it the models stay the same, byte for byte.

**73. Real hands.** New `studio/tools/hand_mesh.py put --model rigged.glb --out hands.glb`. The hand is astra-hand v6 (MIT, commit 7be9bec), made with `hand_build.py` and `hand_export.py` of the research (branch `research-face-hand`).
Commit the finished hand, not its generator: `studio/assets/hands/`, with its licence text. How many triangles is settled by pictures, not by a guess: make 2,000, 4,000, 8,000, 16,000 and the full 66,600, the lost relief in a normal map, and draw each filling the picture and at arm's length. The film version is the smallest that SAI cannot tell from the full one, the game version the smallest that is right at arm's length. Show the row of pictures. Read `docs/research/2026-12-28-laptop/FINDINGS.md`, "How the hand goes on".
What still has to be solved, in this order: (1) under a sleeve no hand or forearm shows through, without a sleeve the wrist joins the arm without a step; (2) the skin between thumb and palm folds into a sharp edge when the thumb crosses the palm;
(3) tendons and veins are a man's: weaker ones for the woman here, all other sliders are batch 78; (4) the hand's colour from the old hand, nails a little lighter; (5) `grip_l` and `grip_r` stay where a prop is held;
(6) all present clips that move fingers, and `hand_rig.gd`, still look right with the new bone rests. The 8 movements become clips for the fingers. Drawn and cartoon characters, gloves, paws and hands of fewer than five fingers keep the old hand.
*Done when* woman, walker, doctor and police have both hands on, in pictures of the rest, a fist, a point and a grip, from the palm and the back, beside the old ones.

**74. The mouth from phoneme times.** (29 December: SAI may change the narrator from Kokoro to KittenTTS after a test on the laptop. So the lips read one plain list, sound, start, end, in a file of its own; Kokoro is only the first to write it, and another voice can take its place without a change to the lips.) `voice.py` knows when Kokoro speaks every phoneme. New `studio/tools/mouth.py`: phonemes to the 52 face shapes over time. Lips shut on m, b, p; lower lip to the teeth on f, v; round on o, u, w; jaw open on a; soft passages between them; still in silence.
It works on heads with ARKit's shapes and falls back to the jaw alone on others. *Done when* on 20 sentences with at least 100 m, b, p the lips are shut on 95 % of them and the jaw is open on 90 % of "a", and a strip of 60 pictures beside the sound looks right.
Gemini's network `t7_pca16` is about level with Rhubarb on such voices: it stays out unless it beats this.

**75. A rigged body from GNM.** Needs `docs/research/2026-12-28-gnm` (branch `research-gnm`) and the models it fetches; video-lab has to work without them. Fit GNM Body to a sheet3d GLB: joints first, then the surface. The laptop's first try took 11 seconds and is described in the findings.
Better than that try: cloth lies outside the body, so a point of the model inside the cloth costs little and one outside costs much; soles flat or on the heel's height; shoulders not lifted. Then write a GLB with the 64 joints under our bone names and the twist helpers as extra bones, or a wrist turned far pinches shut.
*Done when* woman, walker, doctor and police are fitted, with pictures of the bare body inside the clothes and an arm turned 120 degrees. The use: feet, forearms and necks under clothes, and people for the background. It does not replace the sheet3d model.

**76. Expressions by name.** GNM's sampler has 20 named expressions and its mapper turns them into 68 OpenXR shapes; `gnm_fit.py` already has the table to our 52. Make them once on the machine, several of each, and commit only the numbers (a small JSON), so that no new package is needed.
A script can then say "happy" or "surprised, 0.6". *Done when* the 20 names show on the woman's head in one picture and a test plays two of them with a passage between.

**77. Finish the face and hand research.** `docs/research/2026-12-28-face-hand/REPORT.md` still says the face is in progress, and `setup_research.sh`, which SAI's prompt named, was never pushed. Push both if they are still on the machine; if not, say so in the report and strike the sentence.
face-3d-skill needs Mac or Linux and videos of a real person: we don't build it in. Write down only what is worth taking over as an idea.

**78. The hand kit.** SAI, 28 December: after a hand is fitted to a character, its size, its tendons and its mesh must still be editable. So nothing is baked in for good: the character's edit file (`docs/CHARACTER_EDIT_FILE.md`) gets a section `hands`,
and `hand_mesh.py` builds the hands again from the untouched kit hand and that section, after every build. Undo is taking the entry out. Both hands follow one set of numbers; `"l"` or `"r"` changes one side only.
Sliders: size, palm width and thickness, length and thickness of all fingers and of each one, tips pointed to blunt, tendons, veins, knuckles, creases, plumpness, nail length and shape (up to a claw), colour, nail colour, wrist width.
Sliders that change proportions move the finger bones too, so that joints stay inside the knuckles and the 8 movements still fit. The relief (tendons, veins, knuckles, creases) is one smooth hand plus differences stored for each point.
Free changes of the mesh: a sculpted hand saved from Blender with the same points is kept as a difference on top of the sliders (`models_edit/<character>_hands.glb`); with other points it is refused with one clear sentence. A preset is a named set of these numbers.
The desk's Models page shows the sliders, with the hand in the picture. *Done when* the woman's hand is made bigger, slimmer and smoother on the desk after it was fitted, survives a rebuild of the model from her pictures, and goes back to the old state byte for byte; and a fist and a point stay whole at both ends of every slider.

**79. A hand for every kind of character that has hands.** Go through the 24 kinds of `docs/CONCEPT_ART_TAXONOMY.md` and write a table: which kind has hands, which preset, how many arms and fingers. One kit with presets, not 24 meshes. A second mesh only where the number of fingers or the build differs.
- Presets of the same mesh: man, woman, child, old person, heavy person; elf, dwarf, orc, giant; zombie; android (smooth, with joint lines as a map).
- Other numbers of fingers: 3, 4 and 6, made by leaving out or doubling whole fingers with a clean palm, saved once each. The bone names stay; a sixth finger is `extra_1..3`. The movements skip what is not there.
- Any number of hands: one hand for each arm that ends in a hand bone, whatever its name's ending, so four arms get four hands.
- Fur, scales and claws of animals that walk like people, lizard people, demons: the preset gives the form and the claws, the surface comes from the material. Skeleton, golem and robot hands are other meshes: write down what is missing, don't build them here.
- Paws, hooves, wings, fins and tentacles are not hands and stay as sheet3d makes them. Drawn and cartoon characters keep the old hand unless their edit file asks for the kit.
*Done when* one picture shows every preset open and as a fist, one test character with four arms and one with four fingers have them on, and the table says for every one of the 24 kinds: kit, sheet3d's own, or missing.

**80. The film fist closes.** SAI, 30 December: on the kit hands the fist of `rig_clips.py` is loose; the fingers stop short of the palm and the thumb sticks out
sideways (`track-e/batch73-fix/woman_hand_moving_8000.mp4`). Models with the kit hand get a fist that closes, thumb over the fingers (OPEN.md names two ways:
astra's own fist, or a table tuned on the kit's rests). Models without the kit hand stay byte for byte the same. The test measures the gap from the fingertips to
the palm and that the thumb lies across the fingers. Woman, walker, doctor and police are shown moving, not only in poses. Film hands stay at 8,000 triangles (SAI's decision).

**81. One character through the whole chain.** One command takes a built sheet3d person through asset_parts, material3d, detail3d and anim3d and puts the person
into a place made by scene_builder, as one shot of about 10 seconds. Look first at what is already joined, join only the rest. The walker and one of the three
places of batch 65. Each step can be switched off, keeps its result, and is not run again when its input has not changed. Without the new command every present
film stays the same. The close-ups for detail3d may be drawn stand-ins (say so). shot_check runs on the shot and its findings are given as they are; the report
says which steps still needed a hand.

**82. Lips and faces in the shots.** The models step and the shots call `mouth.py` for a spoken line and `expressions.py` for a face cue in the script
(for example `"face": "surprised, 0.6"`). A head without face shapes gets one plain message and stays as it was. Tested on GNM's average head with a Kokoro
line; Kokoro stays the narrator. GNM's packages (`gnm_head.py setup`) are not installed: that waits for SAI's word.

Rules for 80 to 82 (SAI, 30 December): leave alone `sheet3d/src` (the laptop does S1 to S4 there), `studio/tools/tinynedo` and the voices. No pictures, films or
voices of real people, no paid service, no new package without its entry in the setup. Each batch adds a test that fails without the change; a test may not read a
number that the program itself wrote. One batch at a time: commit, push `cloud-batches`, report, and wait for SAI's yes. Pictures go to video-lab-pictures, `track-f/batchNN/`.

## Who does the rest

| Where | What |
|---|---|
| **Windows session** (sheet3d) | joints (elbow, hip, knee, toe), UniRig on the T4, the GNM head, belt pouches, hair length, heels, hands, one coat on four characters, the merge with all tests |
| **Plugin session** | asleep until the new joints are in. Then one message with everything at once: its table of bone names, springs from the list of batch 3, joints from the notes of batch 2, the doctor's coat on the old and the new build |
| **Cloud machine** | the batches above |
