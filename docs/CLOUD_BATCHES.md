# Small batches for the cloud machine

25 Dec 2026. SAI's usage is limited, so the cloud machine gets small tasks that can be finished in one short session. One batch = one new session = one commit.
The first lines of each session, to paste (change the number):

> Work on video-lab, repo https://github.com/Sairampv98/video-lab.git, branch `cloud-batches` (create it from `linux-validation` if it doesn't exist).
> Read only `docs/CLOUD_BATCHES.md`: the rules and batch **1**. Do that batch, commit, push `cloud-batches`, report in at most ten lines, and stop.

## Rules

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

## The batches

S is about half an hour of work, M about an hour. They don't depend on each other unless it says so; the order is by use.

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
| 35 | The Linux programs of round 65 | S | open |
| 36 | A room's ceiling in its own colour | S | open |
| 37 | Feet on a room's floor, not in it | S | open |
| 38 | Rain: bead size and colour from the script | S | open |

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

## Who does the rest

| Where | What |
|---|---|
| **Windows session** (sheet3d) | joints (elbow, hip, knee, toe), UniRig on the T4, the GNM head, belt pouches, hair length, heels, hands, one coat on four characters, the merge with all tests |
| **Plugin session** | asleep until the new joints are in. Then one message with everything at once: its table of bone names, springs from the list of batch 3, joints from the notes of batch 2, the doctor's coat on the old and the new build |
| **Cloud machine** | the batches above |
