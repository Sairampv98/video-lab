# What video-lab can do

Updated 2 January 2027 (learning record, batches 96 and 97; direction D1 to D3, batch 91; projects P1 to P8, batches 92 and 93; library A1, A2, A4, A5, A8, A11, A12, batch 94), from the audit's section 6 and appendix A ([the audit](research/2027-01-01-audit/AUDIT.md)). At most 150 lines.
Each line: what it can do, where, what it cannot, and whether a person reaches it in the desk (no file, no command).
Every file and folder of `studio/tools` is named once: as an ability below, or under Internal. The new-computer check checks that.
Change this file in the same commit when something new can be done (spec/memory M5).

**Rule (spec/library A12): before you make a model, picture or sound, look in the library first:** `python -I studio/tools/library.py find "red fox"` (the same order as the desk's Library page). Use what is there, or say why not.

## The desk and the run

- **Review desk**: one window for the whole film; stops at each step for a look, notes, Edit buttons that open the right program. Files: `review_desk.py`, `review_desk/`, `review.py`. Desk: it is the desk.
- **Start without a command line**: double-click start file, opens the desk, the Set up page when something is missing. `start_desk.py`. Desk: yes.
- **New project**: a folder that runs at once (script, look, job). `new_project.py`. Desk: yes (New video, with story outlines).
- **Projects**: the first page of the desk lists every project under `studio/projects` and your project folder (VIDEO_LAB_PROJECTS) with title, a picture, date, length and state, a broken one with its reason; Open turns the desk to another one without starting it again (a page still drawn for the old one saves nothing); a run going in the old one keeps going or is stopped, as you choose, and the list and the top line show it, with Stop. Copy makes a project with its own id and out folder that runs to the end; Rename changes the name and the folder, not the id, so nothing is made again; Put away moves it to `put_away` in your project folder and Bring back returns it (no button deletes); each row says how much disk it uses, and Free space removes only step outputs a run makes again; an example that came with video-lab opens as a copy with all its files. New projects and copies go to `~/video-lab-projects` (VIDEO_LAB_PROJECTS), outside the repo. `list_projects`, `copy_project`, `rename_project`, `put_away`, `free_space` (in the start file above, by command too), the desk's `open_project`. Cannot: share a project between computers (git does); a ready character from the shelf and the CC0 clips stay shared downloads, not copied. Desk: yes.
- **Library**: one folder for all films (VIDEO_LAB_LIBRARY, default `video-lab-library` beside your projects folder, set in one place, the paths helper), each asset as kind/what-variant with versions, its files, a card (`asset.json`: words, made by, made for, licence, private, 3D facts) and a preview; "Keep in library" on each model, picture and sound of a step, the card filled in for you to correct; the same file is never kept twice; a Library page searches by words with small typing mistakes forgiven, filtered by kind, licence and film; the list is built again from the cards, and a check finds missing or changed files; all of it by command too. `library.py`. Cannot yet: offer what a film made after it (A3), "Use in this film" (A6), bring an example's assets by name (A7), refuse private assets in an export (A9), bring in old films (A13). A licence is never guessed: unknown counts as private. Desk: yes (Keep in library on a step's page, the Library page).
- **Script form**: about 115 of 445 script fields; dialogue lines (speaker, words, voice, speed, Listen); transitions with a working length and the fields of their kind; all camera fields and keys; the last ten versions can be restored (Earlier versions, the desk's `keep_version`); Undo remove. One check for the form and the step "check" says what a later step would refuse (faults 1, 10, 19, 22), and warns, without stopping, of a person inside a solid set piece or blur that will be lost. `script3d.py` (check and 9 other steps), `script_check.py`. Cannot: know a set piece's real shape (its size_m is used). Desk: partly.
- **Running the steps**: runs only what changed, review stops, notes, draft; Stop ends the run and every program it started (`pipeline.py stop` too); a stopped or killed step shows "stopped", its half-made files go, and it runs again; a failed step keeps its reason in one sentence; the top line says what the film waits for, and while a step runs its time so far and newest log line; run one step or from a step (`--redo`), out-of-date later steps named; a note run again or closed; an approval taken back (`unapprove`); the plan says "not known yet" for a step never run. `pipeline.py`. Cannot: time limit. Desk: all of these yes.
- **Driver**: a language model takes the review stops with your key. `driver.py`. Cannot: a server error ends it with a raw message. Desk: yes, after a key in studio.env.
- **Learning record**: every choice of a film (template, voice per speaker, model source, clip source, landscape, camera, transition, thumbnail, the program of each step) gets one line in `decisions.jsonl` with the request, what else was offered, who chose and the version; later its outcome (kept, changed to what with your reason, thrown away). Keys, home paths, sounds and pictures are taken out; text from a closed AI model is marked and left out of the export. After a render that made the finished film the desk asks good, usable or bad in one click (`learn.py mark` too). The export keeps only lines a person marked or changed, or whose film passed verify, with failures marked, says how many of each, and sets one film in five aside to test, never a film on both sides. On this computer only, in a folder outside the repo; off until switched on. `learn.py`. Cannot: train or upload (T8 is on SAI's computer). Desk: switch and Export for training on Set up, the reason box in the header, the question after a render.
- **New computer**: one start file, pinned programs, checks by checksum; what is missing in plain words. `setup_windows.ps1`, `install_toolchain.ps1`, `linux/` (Ubuntu and the cloud machine), `setup_check.py`, `newpc_check.py`, `check_pins.py`, `build_toolchain_bundle.py`. Cannot: needs Git and Chrome first; much free disk. Desk: Set up page.

## People and models

- **People from words**: MakeHuman in Blender, dressed, skeleton, 52 face shapes. `makehuman.py`. Cannot: a four-legged character (saved without a warning, fault 13). Desk: yes.
- **Ready characters**: a shelf of CC0 Mesh2Motion characters with bones and clips, fetched by checksum. `shelf.py`. Cannot: fetch from the desk; a missing one is marked, the run makes a stand-in. Desk: choose yes, fetch no.
- **Models from pictures (sheet3d)**: two- and four-legged and more kinds from a front and side picture; skeleton, face shapes, clips. `sheet3d/` (not ours to change here), `sheet_pictures.py`, `sheet_views.mjs`, `match_views.py`. Cannot: arms against the body, separate clothes, robots, skeletons, webbed hands. Desk: build yes, its own window no.
- **Outside generators**: TripoSR, SF3D, TRELLIS from one list, on the fastest accelerator. `gen3d.py`, `accel.py`, `colab_gen3d/`, `colab_qwen/`, `kaggle_gpu/`. Cannot: run without their folders and weights. Desk: yes (Models).
- **Your own model**: upload a .glb, it wins over the build; hand edits in Blender that stay. `model_edit.py`. Desk: yes.
- **Edit file of a character**: bones, moves, face, grips, clips, hands, each change checked. `char_edit.py`, `bones.py`. Desk: partly.
- **Realistic head and body**: Google's GNM head on a built person, GNM body with twist bones. `gnm_head.py`, `gnm_body.py`. Cannot: a realistic face from pictures alone. Desk: head choice yes.
- **Hands**: astra hands with sliders, 3 to 6 fingers, presets, the film fist. `hand_mesh.py`, `kit_fist.py`, `hand_views.py`, `hand_views.gd`. Desk: yes (sliders on Models).
- **Clothes and hair as pieces**: split body, clothes, hair; a cloth sheet from painted clothes; one garment on another character. `layers.py`, `garment_sheet.py`, `wear.py`. Desk: layers yes, the rest no.
- **Surfaces**: texture layout, material maps, MaterialCraft, ComfyUI, TextureCraft painting, fine detail from close-ups. `material3d.py`, `materials.py`, `comfy.py`, `texture_paint.py`, `detail3d.py`, `swatch_sheet.py`, `neural_material/`. Cannot: a whole-model material keeps no face shapes (fault 24). Desk: materials yes.
- **Model checks**: bones and weights checked and mended; parts listed; lighter copies. `anim3d.py`, `asset_parts.py`, `mesh_quality.py`, `glbinfo.py`, `glb/`, `model_views.mjs`. Desk: Parts page.
- **Humanoit**: a character editor in the browser: body, face, hair, sewn clothes. `humanoit.py`. Desk: no.
- **Props that move**: hinges, slides, balls on a prop's parts. `joints.py`. Cannot: doors and lids do not move in films yet. Desk: no.

## Movement

- **Clips for every body**: idle, walk, turn, talk, point, blink from the skeleton; 2 to 8 legs; swimming and slithering. `rig_clips.py`, `many_legs_clips.py`, `spine_clips.py`, `swing.py`. Desk: yes.
- **Where clips come from**: presets, Mesh2Motion (CC0), 275 motion scripts, UniMate (not for commercial use). `clip_source.py`, `motion_script.py`, `get_clips.py`, `retarget_clips.py`, `fbx_clip.py`, `unimate_cpu.py`. Desk: mostly (Movements).
- **Things in hands**: pick up, put down, give, throw; a hit person flinches. `handling.py`, `hold.py`, `flinch.py`. Cannot: take while sitting; a second hit within 1.2 s. Desk: yes.
- **Contacts**: leap out of water, bounce on something soft, with splash and dent. `contacts.py`. Cannot: other contacts. Desk: partly.
- **Clip checks**: foot slide, sinking, floating, loop jump, limbs inside the body. `clip_check.py`. Desk: no.
- **Poses**: a person posed by joint angles. `pose_person.py`. Desk: no.
- **One character through the whole chain**: one shot of about 10 s (docs/TOOL_CHAIN.md). `chain3d.py`. Desk: no.

## Faces, voice, sound

- **Faces and lips**: 20 named faces, lips from the voice's sounds when a line has a speaker. `expressions.py`, `face_cues.py`, `mouth.py`. Cannot: lips for a plain narrator text; faces in contact scenes. Desk: mood yes, speakers yes (Script lines).
- **Voice**: Kokoro, American and British voices, word times; lines with several speakers. `voice.py`. Cannot: emotion; English only. Desk: yes (voices on Choices, lines with speakers, speed and Listen on Script).
- **Music and sounds**: Stable Audio music and effects, sounds on cuts, music under the voice at the right loudness; written scores. `sa_audio.py`, `sa_library.py`, `sa_batch.py`, `sfx_cuts.py`, `mix.py`, `synth.py`. Cannot: footsteps, doors, hits from the 3D movement. Desk: listen only.

## Places and the world

- **Places**: seven landscapes, rocks, water, signs, trees, rooms from a floor plan or from measurements. `scene_builder.py`, `floorplan.py`, `room.py`, `loverocks_export.mjs`. Cannot: a scene changes its place's sky; fixed wall colours. Desk: landscape yes, the rest no.
- **Weather**: meadow grass, mist with sun shafts, rain with splashes and rings. `meadow.py`, `mist.py`, `rain.py`. Desk: no.
- **Cloth and hair that move**: cape, hair, flag, sheet, soft ball, wind; weight and stiffness. `bends.py`, `tinynedo/` (the Godot plugin, not ours to change here). Cannot: tearing; needs Forward+ and a compute-capable graphics chip. Desk: yes for these five.
- **Fire, water, breaking, wetness**: in Godot through the same plugin. Cannot: reached from a script. Desk: no.
- **Godot**: renders the 3D shots, a virtual screen on servers. `colab_godot/`, `previz2godot/`, `zoom/` with `zoom.py` (forest to atom). Desk: through the run.

## Pictures, pages, film

- **Camera and lens**: 8 kinds of shot, follow, lens, depth of field, push; a scene with a focus or an aperture gets the forward_plus renderer, and a script that forces one that cannot blur is warned. `lens.py`. Desk: every field, with its usual value beside it; keys with time, position, target and lens.
- **Drawn pages**: map with routes, words, film strip, end card, papers, sketches; cards; hand-drawn SVG brought back. `pages.py`, `vector_bridge.py`, `story/`, `page.css`, `motion.js`, `vclock.js`. Cannot: upright film (1920 x 1080 only). Desk: no.
- **Flat effects**: splash, ripples, dust, sparkle, glow, flash, rain, snow, split pictures, words on screen, as an EffectCraft project. `vfx.py`. Cannot: behind people. Desk: no.
- **Anime look**: painted backgrounds, smear and impact frames. `paint.py`. Desk: no.
- **Join and grade**: scenes in time in whole frames, joined, one colour look for the film. `plan_timeline.py`, `join.py`, `transitions.py`, `handles.py`, `grade.py`. Cannot: a look for one scene (fault 25). Desk: the 21 transitions yes (Script), the grade no.
- **Captions**: srt, vtt, burned-in, chapters, description. `captions.py`. Cannot: loose files keep lines of 38 letters (fault 33). Desk: words and times yes.
- **Thumbnail**: 3 or 4 designs in layers, one picked, hand edits read back. `thumbnail.py`, `thumb_designs.py`, `thumbs.mjs`. Desk: choose yes.
- **Deliver**: 1080p and 720p mp4, contact sheet, checksums, cut list. `deliver.py`. Desk: by the run.
- **Checks of a finished film**: stills, motion jumps, sliding feet, loudness; every shot framed, not hidden, no flicker; two runs compared. `film.py`, `shot_check.py`, `rebuild_check.py`. Desk: no.
- **Outside editors, both ways**: Shotcut, OpenTimelineIO, FilmCraft; the cut comes back and is rendered; a changed transition goes into script.json too. `editor_bridge.py`, `editor_export.py`, `editor_import.py`, `render_composition.py`, `mcp/`. Cannot: speed, filters, titles, clip loudness come back from Shotcut. Desk: buttons yes.
- **Where pictures come from**: each supplied picture with its source and licence. `image_source.py`. Desk: no.

## Internal

Helpers that other tools call, old routes and developer tools; no ability of their own for a person:
`paths.py`, `paths.mjs`, `json_patch.py`, `capture.mjs`, `browser.mjs`, `serve_static.mjs`, `bench_page.mjs`, `make_browser_asset.py`, `measure.py`, `waitfree.py`,
`validate_scenes.py`, `migrate_scenes.py`, `script_build.py`, `anim_preview.py`, `bench_grade.py`, `glb_preview.py`, `cc0_zoo_pictures.py`, `deflate64.py`,
`html2txt.py`, `woff2sfnt.py`, `guide/` (the how-to guide's screenshots), `training_record/` (checks training records from the private repo).
