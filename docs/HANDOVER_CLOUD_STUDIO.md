# Hand-over: the cloud-studio branch

Work on SAI's list of 24 Dec 2026, done on a Linux cloud machine (4 CPUs, 16 GB, no GPU, a short list of hosts) at the same time as
another Claude session on SAI's Windows computer. Branch `cloud-studio`, started from `linux-validation` at `830941c`. Only the files
this session owns are changed, so SAI can merge it without conflicts. Nothing here is merged; SAI merges.

## Where it stands

- **Done:** step 1 (current Linux programs), step 2 (script3d.py check notices missing files), the study 8a (`docs/FILMS_FROM_CODE.md`),
  the merge of `linux-validation`, the garment sheet (`studio/tools/garment_sheet.py`), the plugin runs (written up below), step 3 (the
  character edit file: one writer, the desk's list, `clips`), step 4 (the CC0 shelf and the desk's script form), step 5 (sliding feet,
  except crawl), step 6a (props in a contact scene), step 6b and 6c (the jump-on place, the talking mouth and the flinches, looked at in renders), step 8b (the film tool
  `studio/tools/film.py` and the skill `.claude/skills/film/SKILL.md`), all of 8c (macro camera, meadow, mist, rain, zoom through scales).
- **Done too:** the two proof films (8d), at half size and then at full size (see Step 8d). Everything on SAI's list is built.
- **Done after that:** step 6a, props in a contact scene (SAI said yes to the plan on 25 Dec; see Step 6a).
- **Done last:** step 5's crawl: a clip that goes in pushes and pauses moves its character by its own travel (SAI said build it on
  25 Dec; see "Step 5, the crawl"). Everything on SAI's list is built; nothing waits on SAI.
- **Order since SAI's addition of 24 Dec:** ~~merge `origin/linux-validation` once `b718641` is in it, run all tests~~ (done); the garment sheet (`studio/tools/garment_sheet.py`); the plugin runs (only after the merge); then old steps 3, 4, 5 and 6;
  then the rest of 8 (short fur is out of 8c: the plugin's `FastHair3D` does it). Step 7 stays skipped (no Blender Python here).
  `studio/tools/layers.py` and `studio/LAYERS.md` now belong to the sheet3d session.
- SAI said yes to the study (24 Dec, 22:03 IST): start the two proof films (8d) after the rest of 8 is built.

To go on from here: `git fetch origin && git checkout cloud-studio`, `bash studio/tools/linux/cloud.sh` (must end with READY),
`. ~/video-lab-linux/env.sh`, then the next step above. The reference films SAI showed are outside git (`~/cloud_reference`); never commit them.

## The machine

- `cloud.sh` ended with READY on the first try (about 3 minutes). Reached: github.com, release-assets.githubusercontent.com, Ubuntu's apt
  servers, Google's Chrome for Testing download. Blocked and not needed: huggingface.co. A test run also tried www.google.com (blocked, 403);
  no test failed by it.
- `import bpy` does not work here (no Blender Python), so step 7 (`mesh_edit.py`) is skipped on this machine.

## Step 1: current Linux programs

Commit: `sheet3d/bin/linux: sheet3d of round 56 and Sculpta of round 54`.

- Before: `sheet3d/bin/linux` held sheet3d of round 51 and Sculpta of round 43. All tests with them: 409 tests, 8 skipped, 5 failed, all in
  `test_body_parts`: `test_a_narrow_slit_between_the_legs_is_opened_in_a_45_degree_picture` (round 56),
  `test_an_arm_hangs_where_its_colour_is_in_the_side_picture` (round 53), `test_the_jaw_rises_from_the_chin_to_both_sides` and
  `test_the_neck_is_round_and_not_cut_flat_at_its_sides` (round 52), `test_the_side_of_the_head_has_one_hairline` (round 54).
- Built with `bash sheet3d/devtools/mk.sh` from the source in git (the Sculpta source unpacked from `sheet3d/engine-source/sculpta-src.tar.gz`
  matches the tarball file for file). No source changed. Only `sculpta` and `sheet3d` were copied; `sculta`, `rootcause` and `gltfpack` are unchanged.
- After: 414 tests (with step 2's five new ones), 8 skipped, none failed.
- Skipped, so not checked here: TRELLIS, filmcraft-cli, soundcraft-cli, texturecraft-cli, a loverocks build, Blender Python, a Windows-only
  window list, Shotcut's GUI.
- The Windows programs in `sheet3d/bin/windows` are already those of round 56 / 54.
- Lines for the shared documents after the merge: `docs/CLOUD_NEXT.md` and `docs/HANDOVER_CLOUD_ROUNDS.md` can drop "The Linux programs are
  still those of round 51 (Sculpta of round 43)".

## Step 2: script3d.py check notices what is missing

Commit: `script3d.py check: a missing picture, file, sound kind or narration word gets one sentence`.

- Found: nothing looked at the files a script names, `tools/sfx_cuts.py` turns an unknown sound kind into a pop without a word, and a wrong
  `on_word` stopped `tools/pages.py` only late, in the pages stage. A script's own sound file is not a field at all: own sounds go in
  `projects/<id>/sound_edits/`.
- New: `reference_problems(data, script_path, pictures)` in `studio/tools/script_check.py`, called by `Script` in `tools/script3d.py`
  (so every `script3d.py` command and the desk see it). It names, one sentence each, with where, what is wrong and what is allowed:
  - a floor plan `picture` not in the pictures folder (or `--pictures`), with the near names in that folder;
  - a material's `file`, `image` or `folder` and a page's `src` not there (named from the script's folder);
  - a `sound` anywhere in a scene that is not `none` or one of the ten kinds of `sfx_cuts.py` (a file name gets told where own sounds go),
    and a key of `sounds` that is not a kind or `bed`;
  - a word in `on_word`, `until_word`, `glow_word` or `reveal_on_word` (string, `{word, nth}` or a list) that the scene's narration does not
    say, or says fewer times than `nth`; words are compared the way `pages.py` matches them (small letters, digits, apostrophes).
- `Script(path, pictures=None)`: `script3d.py` passes `--pictures`.
- Tests: class `References` in `studio/tests/test_script_check.py` (5 tests, 12 wrong cases, 4 right ones, the sound kinds equal
  `sfx_cuts.KINDS`, the command's output). They fail without the change. The five scripts in `studio/projects` still pass.
- All tests: 414, 8 skipped, none failed.
- Updated directly: `studio/templates/VIDEO_SCRIPT.md` (step 1 of the flow), `studio/WITHOUT_AN_LLM.md` (step 1's "Not checked").
- Line for the shared documents after the merge: `docs/HANDOVER_NEXT_SESSION.md` can drop "`script3d.py check` does not test whether a
  named picture, sound or `on_word` exists".

## Study 8a: films from code

Commit: `docs/FILMS_FROM_CODE.md: what films made from code need, what video-lab has, and the order`.

- Measured here (Godot 4.8, llvmpipe): a meadow of 200,000 grass blades with wind and light through them, 1.26 s a frame at 960x540
  (Forward+), 1.41 with depth of field, 1.31 with depth of field and volumetric fog, 1.76 at 1920x1080; Compatibility 0.99. The same frame
  from two runs is the same file byte for byte. Godot 4.8 has no motion blur; the study suggests sub-frames averaged by ffmpeg.
- The bench scene is outside git (`/root/work/bench/meadow` on the cloud machine); the meadow of 8c will be built in the repo from it.
- Suggested order: the tool and skill (8b), the macro camera, the meadow, mist, rain, the zoom through scales.
- Out by SAI's word: short fur (the plugin's `FastHair3D`). Out as tools: LYGIA (no commercial use); GSAP is SAI's decision.

## The merge of linux-validation (SAI's one exception to "do not merge")

Commit: `Merge remote-tracking branch 'origin/linux-validation' into cloud-studio` (`4fcae1a`), `origin/linux-validation` at `b718641`.

- No conflict; no file this session owns was touched. It brought the newer Godot plugin (`studio/tools/tinynedo`) and its scenes.
- All tests after the merge: **425 tests, 8 skipped, none failed** (418 s). Skipped, so not checked: TRELLIS, filmcraft-cli, soundcraft-cli,
  texturecraft-cli, a loverocks build, Blender Python, a Windows-only window list, Shotcut's GUI.

## The garment sheet (SAI's addition, part 3)

Commit: `garment_sheet.py: painted clothes as a light sheet of cloth for the plugin`. New files only: `studio/tools/garment_sheet.py`,
`studio/tests/test_garment_sheet.py`. Python with numpy, scipy and Pillow, which the main venv already has (`layers.py` uses all three);
no new package.

- `python -I tools/garment_sheet.py LAYERED.glb --out OUT.glb [--edge 0.03] [--report r.json] [--views views.png]`. For every node
  `clothes` or `clothes_NAME` it adds a skinned `sheet_NAME`, on the garment's skin; the painted garment and everything else stay as they were
  (tested accessor by accessor). The same input gives the same file byte for byte (tested, also on the woman below).
- How: weld; open the closed underside of a skirt (faces looking down, below the hips, on no arm bone, with nothing of the garment lower
  within 6% of the height); drop bits under 15% of the biggest piece; split garment edges longer than a third of the sheet's edge (long thin
  triangles get points); points along the open edges first, then a greedy spread, three Lloyd rounds on the surface; the sheet's triangles
  where three regions meet (dual of the geodesic Voronoi diagram); no edge with more than two triangles, one orientation, fans that touch are
  cut apart, small holes closed (a spot of another colour inside a garment cut by colour leaves one).
- Placed 2 mm outside the garment, then out of the body: the body is a closed surface with exact nearest points (`Surface`), and the middles
  of edges and triangles are checked as well as the corners. Where the painted garment itself lies in or on the body (an armpit, a sleeve
  pressed on the trunk) the sheet can only follow the garment: those places are counted (`points_by_a_crease`) and held.
- Edges: 3 cm, or what gives 1,000 to 5,000 points, kept within 2 to 4 cm (`--edge` sets it).
- COLOR_0 red, 0 held to 1 free: held at the top openings it hangs from, where the weights mix arm and trunk (a sleeve one piece with the body),
  at creases, where the cloth wraps one arm or leg closely (within 5.5% of the height of the bone), and, only with a body from base
  pictures, where the cloth lies within 1.5 cm of the body. Free grows with the distance along the cloth from the top opening (35% of the
  garment's height). Smoothed three times along the cloth.
- Texture: charts of triangles that face within 50 degrees of their first one, flat-projected without a fold, shelf-packed into 1024 or
  2048 pixels, painted from the garment's own colours (its texture where it has one, else its vertex colours), padded. A point on the border
  of two charts is written twice at the same place; the plugin welds by place (`mesh_builder.gd` `weld()`).
- extras `sheets`: name, from, points (places), median and longest edge, hold bones. `--report` has much more (edges, what was opened,
  dropped and filled, how far off the garment, texture size).
- It refuses in one sentence and writes nothing: no garment; sheets already there; a garment under 200 cm²; an edge outside 2 to 4 cm; a sheet
  that would have an edge on three triangles, fans it cannot part, no open edge, or a place left inside the body.
- Tests (11), all on a made-up figure built in the test: a body of tubes on a skeleton, a skirt closed underneath and a shirt with short
  sleeves fused to the trunk, both dense (55,808 and 52,360 triangles). One layer, open, even (1,078 and 1,072 points, median edges 2.5 and
  2.8 cm), the skirt open underneath (only waist and hem are open edges), off the garment at most 4.7 mm (skirt) and 14 mm (shirt, at
  the square step where its sleeves end), nothing in the body, waistband held and hem free, the fused sleeve held, weights from the garment,
  the red hem and blue top in the texture, a colour-parts model (note), a waistband painted into the body (held), and the four refusals.
- **A character from pictures:** the CC0 woman of `projects/cc0_zoo` (Mesh2Motion, CC0), built here with
  `script3d.py models projects/cc0_zoo/script.json` from the pictures of `video-lab-pictures`, split with `layers.py --regions` because no
  base pictures exist for any character on this machine. Pictures of front, side and back were looked at:
  - `--clothes top_2` (her top and skirt, one colour part): 1,158 points, edges 2.4 cm (longest 5.0), 4 small holes closed, 431 underside
    triangles opened, 58 points held where the arms touch, 13 places in the armpits where the painted top lies on the body. The sheet is a
    tube from the chest to the hem, open at both; the hem is ragged where the painted hem is.
  - `--clothes bottom` (her tights and boots): 1,119 points; 825 points held as close on a leg.
- Still wrong or not checked: (1) a model split by colour parts has no body under the clothes, so the trunk of a tight top is free below its
  top edge (the report says so in a note); base pictures would fix it, and none exist here. (2) Up to 14 mm off the garment at sharp steps
  and creases. (3) The sheet was not run in the Godot plugin here: the plugin's cloth on a character is the plugin session's. (4) The skirt
  rule needs a joint named hips, pelvis or root, else the lowest trunk joint.
- For `studio/LAYERS.md` (the sheet3d session's file) after the merge: a line under "In a script" or "By hand":
  `python -I tools/garment_sheet.py layered.glb --out with_sheets.glb` makes the light cloth sheet the plugin moves.
- All tests: 436, 8 skipped (the same eight), none failed.

## The plugin runs (SAI's addition, part 4: run and report only)

Run on 24 Dec after the merge, from `studio/` with nothing in `tools/tinynedo` changed, one process at a time (`--jobs 1`).
Godot prints: `Godot Engine v4.8.stable.official.6b1d9928d` and `Vulkan 1.4.318 - Forward+ - Using Device #0: Unknown - llvmpipe (LLVM 20.1.2, 256 bits)`
(software Vulkan on the CPU; there is no GPU here).

- `python -m unittest tests.test_tinynedo`: 34 tests, OK, none skipped. 323 s.
- `python tools/tinynedo/scenes/run_scenes.py physics hard coarse net born --jobs 1`: 548 s.
  - physics (Jolt): 30 fps 1 wrong, 60 fps 1 wrong, 120 fps 0, 240 fps 0. Windows: 0 to 1 per fps, so the same.
    - 30 fps: `PHYS WRONG strip in a flow of 0.0 m/s goes along, m: -0.033 (-0.03 to 0.03)`
    - 60 fps: `PHYS WRONG strip in a flow of 0.0 m/s goes along, m: -0.034 (-0.03 to 0.03)`
  - hard: Jolt 1 wrong, GodotPhysics3D 3 wrong. Windows: 1 and 3, the same.
    - Jolt: `PHYS WRONG   fastest point m/s: 2.186 (0.0 to 1.0)`
    - GodotPhysics3D: `PHYS WRONG ball at 3.0 m/s into a curtain, longest edge: 1.344 (0.9 to 1.3)`;
      `PHYS WRONG ball at 10.0 m/s into a curtain, longest edge: 1.369 (0.9 to 1.3)`; `PHYS WRONG   fastest point m/s: 1.964 (0.0 to 1.0)`
  - coarse (Jolt): 14 wrong. Windows: 13, one more here. All are sheets of 2 or 4 points falling through a shape:
    - `sheet of 2 points on a ball, height m: -27.976 (-0.5 to 0.6)`, then `fastest point m/s: 24.291 (0.0 to 1.5)` and `2.041 (0.0 to 1.5)`
    - `sheet of 2 points on a capsule, height m: -19.772 (-0.5 to 0.6)`, then `fastest point m/s: 20.473` and `1.541`
    - `sheet of 2 points on a cylinder, height m: -21.859 (-0.5 to 0.6)`, then `fastest point m/s: 21.326` and `1.817`
    - `sheet of 2 points on a convex, height m: -31.228 (-0.5 to 0.6)`, then `fastest point m/s: 25.472`
    - `sheet of 4 points on a convex, height m: -42.374 (-0.5 to 0.6)`, then `fastest point m/s: 30.059` and `1.849`
    (every line begins `PHYS WRONG`; the fastest-point lines all have the range 0.0 to 1.5)
  - net (Jolt): all three runs (5 at 60 fps; 3 at 120 fps; 2 at 240 fps) ended `WRONG no end after 120 s`, exit 1: the CPU renderer is too
    slow for the runner's 120 s limit. Run again alone with `--limit 1200`: 493 s, exit 0, **3 of 135 fell, 0 of them inside the edge**
    (Windows: 2 of 135):
    - 60 fps: `NET 1 of 45 fell`, the one in `NET points 1024 kg 0.1 fell 1/5, fastest up 0.9, speed at the end 0.02`
    - 120 fps: `NET 2 of 45 fell`, in `NET points 16 kg 0.1 fell 1/5, fastest up 1.8, speed at the end 0.17` and
      `NET points 1024 kg 0.5 fell 1/5, fastest up 2.7, speed at the end 0.1`
    - 240 fps: `NET 0 of 45 fell`
  - born: the runner prints no wrong or right here, only these lines (end below 0 means it fell through the floor):
    - Jolt, gpu: slab_half_0 end 0.52, slab_half_6 end -9.68, slab_little_0 0.52, slab_little_6 0.51, ball_inside_0 -0.08, ball_inside_6 -19.16
    - Jolt, godot: slab_half_0 0.50, slab_half_6 -13.49, slab_little_0 0.50, slab_little_6 0.15, ball_inside_0 -19.18, ball_inside_6 -19.18
    - GodotPhysics3D, gpu: slab_half_0 -0.50, slab_half_6 0.99, slab_little_0 0.52, slab_little_6 0.51, ball_inside_0 -0.08, ball_inside_6 -19.16
    - GodotPhysics3D, godot: slab_half_0 -17.69, slab_half_6 -10.52, slab_little_0 0.54, slab_little_6 -7.77, ball_inside_0 -13.60, ball_inside_6 -13.60
- `python tools/tinynedo/scenes/run_scenes.py quality --quality 0.25 --jobs 1 --limit 600`: 443 s, exit 0. It ran all 20 (cloth, hair, skin,
  fire, water at 0.25, 0.5, 1 and 2) and each printed `QUALITY <kind> <q> filmed`; it prints no other verdict.
- For the plugin session: on this machine the net runs need a limit above 120 s; otherwise the counts match Windows except coarse (14
  against 13) and net (3 against 2 of 135). Dancer, fox and hair were left out, as SAI said.

## Step 3: the character edit file has one writer, a desk list, and clips

- Found: `tools/char_edit.py` could only make an empty file (`new`), `check` and `show`; nothing wrote edits, the desk did not show them, and
  there is **no rig editor in video-lab** (Mesh2Motion's web editor is planned as the last step in DECISIONS_ANIMATION.md, row "Rig editor for
  people"). So "the rig editor goes through char_edit.py" is ready for it (`char_edit.add` / `drop`) but there was nothing to wire.
- One writer: `char_edit.add(project, script, character, section, value, by, what)` and `drop(..., number)`, and on the command line `add`,
  `drop` and `list`. Each checks the whole file before writing and writes nothing on a mistake, adds a `log` line (who and what), and writes
  the same fixed layout every time.
- The desk (Models page, under each character): every edit with a **Remove** button, and an **Add** line (section, the change as JSON, words
  for the log). Both call `char_edit.add` / `drop`; the desk writes no edit file itself (tested). The page was looked at in Chrome before and
  after a Remove. A change alters the build's cache key, so the next Run on / re-render builds that character again.
- `clips`: `{motion script: [changes]}` in the motion script's own words, made on top of the script each time the clips are built, for this
  character only. An edit of `walk` also goes on `walk+tired` (rule for every styled script, not for the walk). `check` and `add` make the
  changes once, so `"pace": 9` or a change the script cannot take is named at once. The clips step prints which clips it changed, and a WARN
  for an edit of a clip the character does not play or for a character whose clips are all ready-made (Mesh2Motion clips take no changes).
- Changed: `studio/tools/char_edit.py`, `motion_script.py` (`play_on(extra=)`, `edits_for`), `clip_source.py` (`add`/`scripted` take
  `edits`), `script3d.py` (hands the edit file's clips to the clips step), `review_desk.py` and `review_desk/desk.html`,
  `docs/CHARACTER_EDIT_FILE.md`.
- Tests (`test_char_edit.py`, 5 new): add, list, drop and the log, with seven kinds of mistake writing nothing; the command line; a clip edit
  survives two rebuilds, goes on the tired walk, is gone once removed, and the two WARN cases; script3d hands the clips over; the desk adds and
  removes through char_edit and writes nothing itself. Without the change they fail (the functions and endpoints are new).
- Still not built: `shape` strokes (they need sheet3d, the other session's); the rig editor.
- For shared docs after the merge: CLOUD_NEXT.md point 7 "Still to build: shape strokes, clip changes, the rig editor and the desk" becomes
  "Still to build: shape strokes and the rig editor"; HANDOVER_CLOUD_ROUNDS.md line "Not built: `shape` strokes, `clips` changes, the rig editor
  writing to it, a list on the desk's Models page" becomes "Not built: `shape` strokes, the rig editor".
- All tests: 441, 8 skipped (the same eight), none failed. www.google.com was tried by a test and blocked (403); no test failed by it.

## Step 4a: a shelf of ready characters (WITHOUT_AN_LLM.md step 3)

- Found: an uploaded Mesh2Motion model kept its size until a later round fixed that, but it still stood still, because `rig_clips.py`
  finds no legs on Mesh2Motion's bone names and the Mesh2Motion clips were only carried over onto sheet3d skeletons. It also faced +Z
  while every character faces +X.
- Rule for every model whose skeleton is Mesh2Motion's own (`retarget_clips.native_body`: its joints are that body's rest-pose joints,
  all leg joints among them; a model may leave out fingers): turned to face +X (`turn_to_x`), scaled to `height_m`, no presets, and its
  own body's clips copied as they are (`copy_clips`: every turn joint by joint; only the hips move, their path scaled from the clips'
  legs to the model's; the walk's speed measured from its feet, as for a carried clip). A body with no talk clip stands while it talks.
- The shelf: `studio/tools/shelf.py` (`list`, `get`, `pictures`) and `studio/pins/mesh2motion-shelf.json`: 34 of Mesh2Motion's models
  at the commit the clips are pinned at, each by sha256, CC0 per that repo's LICENSE-CC0.MD and its RigConfig.ts. Left out with the
  reason: carrot, bunny, jay, sintel (CC-BY), sophia (CC-SA), the horse on the fox rig (Mesh2Motion leaves it out itself), shark,
  whale, snake, spider (no walking body). `get` fetches them into `dl/anim/shelf` (not in git) and draws each one's picture with
  `tools/model_views.mjs` (our own render; Mesh2Motion's preview pictures are not used).
- In a script: `"shelf": "fox"` on a character (schema, check with near names, `templates/VIDEO_SCRIPT.md`). The models step takes it
  when no model was uploaded; `models.json` gets `source: shelf`, `shelf` and `credit`; a scene with one adds
  `mesh2motion-models` to its credits (`credits.json`, `schemas/scenes.v1.json`), so the description says "Some characters: the
  Mesh2Motion library ... (CC0 1.0)".
- The desk's Models page: a **Ready character** list under each character with the chosen one's picture (looked at in Chrome).
- Looked at: the shelf's 34 pictures (`shelf_characters.png` for SAI); the fox at 0.6 m through all 19 stages, walking 1 m on its own
  walk clip (frames looked at, `shelf_fox_walks_0.6m.png`). Its height in the GLB is 0.600 m; walk 0.47, trot 0.62, run 2.28 m/s.
- Found on the way, not fixed yet: the `shots` stage of `templates/job.json` does not list `script.json` among its inputs, so a script
  changed after a run (a new `move_to`) is skipped as up to date until `--force`. The form (4b) changes the script, so it is fixed there.
- Not checked: whether the feet slide on the copied clips (step 5's tool measures that); the people on the shelf were not rendered
  (only their pictures were looked at).
- Tests (`test_shelf.py`, 7): the list is CC0 only and every body can walk; a wrong name gets the near ones; only Mesh2Motion skeletons
  count as their own; clips copied exactly, only the hips move, half as tall walks half as fast; the models step scales, turns (toes
  toward +X) and gives the clips, and keeps a shelf model when nothing changed; `check` names a wrong shelf; the desk offers the shelf
  and saves and clears a pick.
- All tests: 448, 8 skipped (the same eight), none failed.
- For shared docs after the merge: DECISIONS.md row 23, "SAI said yes to steps 3 (ready characters) and 4 (the form) on 24 Dec, not
  started" becomes "Step 3 built 24 Dec on cloud-studio: `tools/shelf.py`, 34 CC0 characters from Mesh2Motion; step 4 ...".

## Step 4b: a form on the desk that writes the script (WITHOUT_AN_LLM.md step 4)

- The desk's **Script** page (`review_desk.py` `script_form`, `script_check`, `script_save` and `/api/script_*`; `desk.html` `drawScript`).
  Drawn from the schema: a closed list is a menu, a number a slider with a box (ends from the schema, else `RANGE` in desk.html:
  height 0.1 to 12 m, places -8 to 8 m, degrees -180 to 180), words a box. Shown: title, style, voice, fps; characters (with the shelf
  and its picture), props, places (biome, terrain, time of day, sky, sun, seed), scenes (narration, place, camera shot and who it frames,
  transition, time of day, sun) and who is in each scene, where they stand and where they walk. Everything else in script.json is kept.
- The check (`script3d.py check`'s, on a copy beside script.json) runs 0.4 s after every change and lists the problems on the page.
  Save writes script.json (old one `script.json.bak`) even with problems, so nothing typed is lost; with none, and when job.json no longer
  fits (a new place or scene, or a new title, fps or voice), job.json is written again with the same out folder, the old one kept as
  `job.old.json`. A changed id is followed in the scenes' cast, camera and places, and in props' `goes_on`.
- Two causes fixed for every job on the way: (1) `pipeline.py` counts the project files a step's command names (`{here}/script.json`) as its
  inputs (`read_by_cmd`; not its own outputs, not the out folder), so the shots are made again after a script change; before, the
  shots step was skipped as up to date. (2) `script_check.job_problems` says when a job still carries an old title, fps or voice
  (the description had the old title).
- Done check, in Chrome with puppeteer, as a person who has not seen the JSON: `script3d.py new` made a project; on the Script page the
  title, the character (shelf fox, four legs, 0.6 m), the narration, where it walks and the camera were changed, Save, draft ticked,
  Run on / re-render: 19 of 19 stages, the fox walks with the captions, the description has the new title (`form_filled.png` and
  `form_made_video.png` for SAI).
- Not built: actions, props in hands, contacts, pages, effects and per-character voices are not on the form (they stay as written in
  script.json); the voice is a box, not a list of voices.
- Tests: `test_script_form.py` (5): the form has the script, the schema and the shelf; a change is checked and nothing written; saving
  writes the script and a job that fits (same out folder), leaves a fitting job alone and saves a script with problems; an old title,
  fps or voice in the job is named; the page has menus, sliders and the rename. `test_review.py`: a project file named in a command is
  an input, and a file the step writes into the project is not (fails without the pipeline change).
- `studio/WITHOUT_AN_LLM.md` has CRLF line ends, as before this branch; an edit in step 4a had made them LF, now put back.
- All tests: 454, 8 skipped (the same eight), none failed.
- For shared docs after the merge: DECISIONS.md row 23 gets "step 4 built 24 Dec on cloud-studio: the desk's Script page; open: step 5".

## Step 5: sliding feet (DECISIONS_ANIMATION.md point 15)

- Measured first: every Mesh2Motion clip carried over (`retarget_clips.py`, unchanged) onto seven sheet3d builds: the CC0 woman and doctor (256
  human clips each), dog and horse (cc0_zoo), the eagle, and a dragon and a T. rex built here from pictures of Mesh2Motion's own models
  (`sheet_views.mjs`, then `script3d.py models`); `clip_check.py --no-inside` before and after. The tables are outside git
  (`/mnt/project-files/cloud-studio/slide_measures`, `<model>.json` before and `<model>.new.json` after).
- Found: most of the slide counted on runs was not slide. `clip_check` called a foot standing when it was the lowest foot and less than 5%
  of the height off the floor, so a foot coming down in a run, 4 to 8 cm in the air and moving at running speed, counted. The woman's
  sprint, frame by frame (right foot, 24 frames a second): 36.9 cm of its 45.2 cm "slide" came from three frames where the lowest foot
  was 2.1 to 4.8% of her height up; on the floor it slipped 0.3 to 0.5 cm a frame, and 7.5 cm in the frame where it rolls onto the toe
  and sinks 1.1% (picture `sprint_landing.png`).
- Fixed in the measure, for every clip: a foot stands only when it is on the floor (within GROUNDED of it), as well as the lowest. Added
  `touch`: the same slip for any part that lies on the floor (each arm, leg, wing, tail, and the rest of the body), with the part named,
  because the old measure saw only feet and so missed hands, knees and bodies. No clip measures higher than before; nothing in the clips
  themselves changed, so no clip moves differently.
- The four of point 15, before -> after (feet), and touch:
  - `sprint`: woman 10.4 -> 0.5%, doctor 21.3 -> 0.6% of the stride; touch the same. **Fixed: it was the measure.** (`jog` on the doctor
    12.4 -> 0.3% the same way.)
  - `crawl`: woman 64.4 -> 0.0%, doctor 65.2 -> 0.1% of the stride, because in a crawl no foot is on the floor (they hang 4% of the height
    up); **touch 68.8% (woman) and 77.7% (doctor), on a hand. Not fixed, and the cause is in the clip:** in Mesh2Motion's `crawl`, read on
    its own skeleton, each hand rests still against the hips for 0.53 s of the 1.67 s loop and each knee for 0.40 s, then moves 0.5 m at
    once (the knee coming forward stays within 1 cm of its lowest point all the way), so the crawl goes forward in pushes and pauses. A
    character moves along its path at one even speed (1.39 m/s for the woman), so a hand at rest slides under it. What would fix it is
    to move the character by the clip's own path (`crawl_rm`), as fast as the clip goes at each moment; the shots step does not do that
    for any clip yet. SAI said build it (25 Dec): see "Step 5, the crawl" below.
  - dragon `death`: 35.3 -> 18.6% of the height (feet); **touch 66.0% on the body**, matching the 65% of point 15. The clip, read on its
    own skeleton: from 0.84 to 2.10 s the hips drop from 0.50 to 0.15 of the height while they move 0.47 m sideways, with the head already
    at 0.15 of the height, so the dragon slides over onto its side while it lies on the floor. It is in the clip; a fall that rolls
    would need a new clip.
  - dragon `attack`: 3.0% (feet) on this dragon, not 15.6%; the 15.6% was measured on another dragon, whose build is not recorded.
    **Touch 27.7% on the body:** the lunge moves the hips 0.38 m forward with the head at 0.26 of the height, so on this build the
    head and neck brush the floor. On the T. rex the same clip family gives attack 4.0% and death 15.2% (a leg).
- Other models, feet before -> after: dog death 36.6 -> 8.6%, horse trot 11.1 -> 1.4% and death 13.2 -> 5.1%, eagle death 7.2 -> 0.0%. Clips
  over 5% (feet), before -> after: woman 64 -> 31, doctor 73 -> 38, dog 5 -> 4, horse 9 -> 7, dragon 3 -> 3, T. rex 4 -> 4, eagle 4 -> 0.
  Still high after: the dashes that move the hips themselves (`sword_dash_rm` 278.6%, `shield_dash_rm` 82.2%), `zombie_rise`, `swim_idle`
  (on the floor it is wrong anyway), the dog's `swim`, the horse's `lay_to_idle` and `kick`. These were not looked into.
- Tests (`test_clip_check.py`, 3 new; they fail without the change): a foot coming down in the air is no slide; a standing foot that
  slips is still seen; a body lying on its side and pushed along is told by its part.
- All tests: 457, 8 skipped (the same eight), none failed.
- For shared docs after the merge: DECISIONS_ANIMATION.md point 15 becomes "`sprint` was the measure (0.5 to 0.6% now); `crawl` and the
  dragon's `death` slide in the clips themselves (touch 69 to 78% on a hand, 66% on the body); the dragon's `attack` is 3.0% on the
  dragon built 24 Dec, its head brushes the floor (touch 27.7%); the T. rex's arms are too short for props."

## Step 6b and 6c: the jump-on place sees the whole place; a contact talks and flinches, looked at

Commit: `contacts: the jump-on place walks round trees, set pieces and people, and the camera must see past them (step 6b)`.

- Before (DECISIONS_ANIMATION.md point 16): the place a character jumps onto a soft piece from was checked only against that piece; a
  tree, another set piece or somebody standing there could be in the way of the walk, stand on the take-off place, or hide the jump
  from the camera, and a camera given as a shot type (`wide`, `medium`) was not known when the contact was planned.
- Changed, for every soft-piece contact: `contacts.plan` takes the place's other objects (env.json `objects`: trees and set pieces);
  `blockers` turns them and the rest of the cast into upright cylinders (a tree: a thin trunk low down and its crown above a third of
  its height; a set piece: as wide as its GLB; a person: 18% of the height round). The take-off place must be reachable from where the
  character starts without walking through one (`walk_clear`), and the camera's line to the take-off and the flight must pass every
  one (`sight_clear`), on top of the old check against the piece. A shot-type camera is worked out with script3d's own `camera_keys` from
  where the cast stands (`shot_camera`); the final camera also follows the walk, so this is near it, not the same.
- Tests (`test_contacts.py`, 3 new; the first two fail without the change): a tree, then a person, on the place it would jump from
  moves the take-off away and the walk goes past them; a tree between the camera and that place moves the take-off to where the camera
  sees it; a `wide` shot has a camera to plan with.
- In a real place (the forest clearing, 70 trees), `wide` camera, side 30 degrees: the jump is seen (`jump_seen True`), at the same
  place as before, since no tree is near the castle there.
- 6c, looked at in renders (960x540, llvmpipe): a project like `anim_check` (`/mnt/project-files/cloud-studio/contact_look/script.json`):
  - Sam talks through the walk, the bounce and the sitting, in one contact clip. Seen close up frame by frame against the word timings:
    the jaw opens on the words and closes between them (`contact_talking_mouth.png`, `contact_talking_closeup.mp4`). 1.09 s a frame for
    the wide shot, 1.62 s close up.
  - A ball thrown at Mia from her right, then from her left (she faces the camera): she leans away from it, the right way both times
    (`flinch_right_then_left.png`, the two mp4s). 0.43 to 0.55 s a frame.
- `projects/anim_check`: scene a01 now has Sam's spoken line with the bounce inside it, and a new scene a03 throws the ball from Mia's
  left; `run.sh` has the `vo` and `voice` steps, and no longer passes `ONLY` (a scene id) to `env`, whose `--only` is a place
  (point 17). The whole check ran through `godot` with it.
- Still wrong, seen in these renders, not fixed here: (1) in a03 the thrower's cape flies up over his head about 0.5 s after the throw
  while he stands still (`cape_flies_up_after_throw.png`); it does not happen when he faces +X (a02). The cape is worked out by the plugin
  (`studio/tools/tinynedo`, another session's), from capsules `bends.py` measures; not looked into. (2) The ball prop is a stand-in, a
  cylinder that lands standing up, because the walker pictures have no ball. (3) The walker's face has a light and dark half split
  down the nose (sheet3d's texture).
- All tests: 460, 8 skipped (the same eight: no TRELLIS, filmcraft, soundcraft or texturecraft CLI, Windows only, no Blender Python, no
  loverocks build, no Shotcut GUI), none failed.
- For shared docs after the merge: DECISIONS_ANIMATION.md point 16 becomes fixed ("the jump-on place walks round and is seen past trees,
  set pieces and people; a shot-type camera is planned with"), point 17 fixed in `run.sh`, point 18 seen ("the jaw moves with the words
  in a contact, close up, 24 Dec"). New: "a cape flies up over the head after a throw when the thrower faces -X (a03)".

## Step 8b: the film tool and the skill

Commit: `film.py and the film skill: stills, before and after, the same time twice, motion numbers, feet in a shot, sound (step 8b)`.

- `studio/tools/film.py`, one tool for Godot shots and pages: `stills` (six stills with their times), `side` (before and after at the
  same times, with the share of the picture that changed), `same` (a Godot frame drawn alone and after the 24 frames before it, through
  `previz2godot/render.py --from/--to`; a page seeked straight to a time and played up to it, through `capture.mjs --same`), `motion`
  (speed jumps, slides of points that should stand, a loop's seam, from probes; a Godot shot's `godot.json` gives the probes of every
  object that moves and the camera, and the feet of every character played as the shot plays its clips and moves its node), `seam`
  (a loop's seam in the picture) and `sound` (`mix.py`'s measure against its targets).
- `capture.mjs`: `--probes FILE` writes the page's `studio.probes(t)` on every frame (with `studio.still` and `studio.loop`), and
  `--same T:DIR` writes the two pictures for the same-time check. `review.py` and `mix.py` are used as they are (frames, grid, labels;
  the loudness measure).
- The thresholds are rules for every shot, written at the top of `film.py`: a speed jump is a change of more than 60% of the point's
  usual speed in one frame (and more than 0.15 of the scene's size a second); a foot slides when it touches the floor (within 0.3% of
  the height of the floor its own feet show in half a second) and moves along it more than 2% of the height; the 0.3 s after a clip
  starts is left out (the cross-fade). The floor comes from the feet themselves, because a contact clip walks below its node and a
  soft bed gives way.
- `.claude/skills/film/SKILL.md`: the brief (8 to 12 lines, three checks that can fail), the grey build, six stills, fix the worst
  thing first, before and after, motion numbers, sound, the same time twice, then the full render and an honest report. Written in our
  own words from the study; nothing copied from `~/cloud_reference`.
- Tried on real shots (the contact scenes of step 6c): the same-time check gave equal files for a thrown ball and a flinch (c02 frame
  60) and for a cape worked out by the plugin (c03 frame 80); 32 s for the pair at 480x270. The ball's speed jumps are its release and
  its hit (1.75 and 2.08 s). Sam's feet in the bounce scene: **both feet slide while he crouches before the jump**, 0.44 m and 0.14 m
  over 0.75 s (44% and 14% of his height, 3.42 to 4.17 s), and the right foot 13% while he turns on the spot (0 to 1.1 s); seen in a
  render of his feet (`takeoff_feet_slide.png`: the feet shift apart and together on the floor without lifting). Not fixed here: it is
  in how `contacts.py` builds the turn and the run-up; it belongs with 6a or a later round.
- Tests (`test_film.py`, 7): an ease has no jump and a sudden stop has one; a still point that creeps is a slide; a loop that stops
  short has a bad seam; equal and changed pictures; a rigged person in a made-up Godot shot keeps its feet when its node moves at its
  walk's own pace, and both feet slide when it moves while standing or walks too fast; a shot's idle clip is a standing part; a page in
  the browser keeps the same-time rule, a page that keeps state between seeks breaks it, and its probes are written.
- All tests: 467, 8 skipped (the same eight), none failed.
- For shared docs after the merge: `studio/METHODS.md` could name `film.py` beside `capture.mjs`; DECISIONS_ANIMATION.md: new "in a
  contact, the feet slide while turning on the spot and crouching for the jump (film.py, 24 Dec)".

## Step 8c, part 1: the macro camera (a real lens and motion blur)

Commit: `macro camera: a thin lens whose focus follows a subject and pulls to another, and motion blur from sub-frames (step 8c)`.

- A script camera names its focus: `focus_on` (a cast or prop id, at its eyes unless `focus_up_m`), or `focus_m`; `f_stop`; both
  on the camera for every key or on each key, and a key with another focus pulls to it with the key's easing. `script3d.lens_of`
  writes them into the shot spec's camera keys; `shotspec.Spec.focus(t)` gives the distance every frame, following a subject that
  moves (and both subjects during a pull); `previz2godot.py` bakes `focus_m` and `f_stop` onto the camera as per-frame metadata;
  `shot_look.gd` turns them, in any look, into Godot's depth of field with a thin lens on a 36 mm sensor (`tools/lens.py` does the
  same sums in Python): sharp from the near to the far limit, the blur growing past them to the blur disc of a point far away.
  Godot's blur is measured in pixels whatever the picture's size (about 140 px wide at `dof_blur_amount` 1, measured here at 640 and
  1280 wide), so the amount is the disc times the picture's width over 140, and Godot cannot blur as far as a real macro lens (a
  100 mm lens at f/2.8 a third of a metre away wants a disc half the picture wide; Godot stops at 140 px).
- Motion blur: `camera.motion_blur: N` renders N sub-frames a frame (`shot_driver.gd --sub N --shutter 0.5`: sub-frame k of frame f
  shows f/fps + 0.5((k + 0.5)/N - 0.5)/fps, a shutter of half a frame round the frame's own time), and `render.py --sub N` averages
  each group in linear light (`previz2godot/subframes.py`); `script3d.py render` does this for a scene that asks. Animation trees,
  simulations (`shot_time`) and events follow the sub-frame times.
- Looked at (`macro/script.json` in the project files, a throw over Sam's shoulder at Mia, 50 mm f/2, 480x270): the focus holds on
  Sam (1.14 m) and pulls to Mia (3.04 m) between 0.9 and 1.7 s; at the start Mia and the trees are soft, at the end Mia is sharp and
  Sam's arm and the trees are soft (`macro_focus_pull.png`, `macro_before_after.png` from `film.py side`: 58 to 68% of the picture
  changed). The ball in flight shows four overlapping images along its path (`macro_motion_blur_ball.png`): it blurs, but 4 samples
  are still visible as steps on a fast object; 8 would be smoother. Time a frame: 0.34 s plain, 1.07 s with the lens and 4 sub-frames.
- Tests (`test_macro_camera.py`, 8): thin-lens numbers; the focus follows a flying subject and is half way between two subjects half
  way through a pull; the built shot carries focus and aperture every frame; a script camera names its focus (its eyes); each frame is
  the mean of its sub-frames in linear light; and in Godot: the same sums as `lens.py`, sub-frame times over half a frame, and a near
  board sharp when focused at 1 m and a far board sharp when focused at 4 m (gradient energy 640 against 288, and 420 against 19).
- Still wrong: a character in a contact keeps its node where the contact ends, so `focus_on` it focuses on that place, not on the
  body while it walks and jumps; the averaging of sub-frames costs a pass over the PNGs (about 0.05 s a frame here).
- All tests: 475, 8 skipped (the same eight), none failed.
- For shared docs after the merge: `studio/METHODS.md` gets "a real lens and motion blur (camera focus_on, f_stop, motion_blur)".

## Step 8c, part 2: the meadow

Commit: `meadow: thick grass and flowers that move in the wind and let the light through (step 8c)`.

- A place in a script may have `meadow` (`studio/tools/meadow.py`: size, blades a square metre, height, flowers, colours; all
  optional). The shots step adds one object `Meadow` to each shot of the place with a 33 by 33 grid of the land's heights, the
  bare circles of the set pieces, where the camera mostly is, and the place's wind; `previz2godot.py` passes it on and
  `build_scene.gd` adds `godot_addon/meadow.gd`, which plants the blades (one MultiMesh, a narrow curved strip each) and the flower
  heads on taller stalks (a second MultiMesh) from a seeded generator when the scene opens. The blades bend in the vertex shader
  with the wind (a lean that grows with the wind's speed squared, gusts that run over the field, a flutter of their own), only as
  a function of `shot_time`; the light comes through them from behind (`BACKLIGHT`), and they go from the grass colour at the foot
  to the tip colour. Past `near_m` (6 m) from the camera only (near / distance)^2 of the blades are planted; 250,000 at most.
- The lens of part 1 changed with it: Godot's far blur ramps in steeply (measured on a board 3 m past where the blur starts: 81%
  sharp with a 12 m ramp, fully blurred with a 6 m one), so the blur strength is now the disc of a point at a quarter of the focus
  distance and full blur comes at a quarter of the distance in front and twice it behind (`tools/lens.py godot`, the same in
  `shot_look.gd`). Without it the grass right in front of the lens stayed sharp.
- Looked at (`meadow/script.json` in the project files: the forest clearing at golden hour, 4 m/s of wind, a camera in the grass at
  0.35 m with a 40 mm lens at f/4 focused on Mia 4.4 m away, about 62,000 blades and flowers): the grass in front is soft, Mia and
  the castle are sharp, the trees behind soft, the blades move with the gusts and glow where the sun is behind them; six stills in
  `meadow_stills.png`. 1.26 s a frame at 960x540 (Forward+, llvmpipe). The same-time check (`film.py same`, frame 48): equal files.
- Tests (`test_meadow.py`, 6): mistakes in the script are named; the shot object stands on the land, keeps set pieces bare and
  knows where the camera is; far from the camera fewer blades are planted; in Godot every blade stands on the ground (to 1e-4 m),
  none in the bare circle, the same seed plants the same field, the near part is as thick as asked and past 4 m it is under 40% of
  that, and the field is still without wind, moves with it, and the same moment looks the same again.
- Still wrong: the flower heads are small round balls (no petals); the grass ends at the edge of the square and the land beyond it
  is bare; blades poke through feet and through low set pieces that are not in the bare circles; a meadow on water is not left out.
- All tests: 481, 8 skipped (the same eight), none failed.
- For shared docs after the merge: `studio/METHODS.md` gets "a meadow (environment meadow)".

## Step 8c, part 3: mist with shafts of sun, and a warm-up frame for every render

Commit: `mist with shafts of sun, and a warm-up frame before every render: the first frame Godot draws differs (step 8c)`.

- A place or one scene may have `mist` (`studio/tools/mist.py`: density, height, colour, shafts; `false` in a scene clears its
  place's). `scene_light` puts it in the shot's outdoor palette, with the height of the land the camera looks at; the outdoor look
  (`shot_look.gd`) turns on Godot's volumetric fog with no fog of its own and adds a FogVolume box standing on that land, eight
  heights tall, whose density falls off by e every `height_m`; the sun lights it (`light_volumetric_fog_energy` = shafts) and its
  shadows through the mist are the shafts. Temporal reprojection is off, so the fog does not blend earlier frames. A script with
  mist gets Forward+ and a finer fog grid (128 by 128 by 96 in `project.godot`).
- **Found while checking it, and fixed for every shot:** the first frame Godot draws after it starts is not the same as the same
  frame drawn later. With mist, 54% of the pixels differed (up to 95 of 255): the fog of the first frame is not yet lit through the
  sun's shadows. From the second drawn frame on, a frame is the same however it is reached (frame 10 after 2 frames and after 10
  frames: equal files). So `shot_driver.gd --warm` draws one frame more first (the frame before `--from`, or frame 0 twice when the
  render starts at 0, which moves nothing), and `render.py` always passes it and throws that frame away (PNG: the first file; AVI:
  a copy from the second frame, which MJPEG cuts exactly); `--no-warm` leaves it out. Without mist the first frame happened to match
  (the checks of step 8b), but nothing promised it.
- `film.py same` now films with the shot's own look (outdoor for a script's shots) and renderer; before it used the studio look.
- Looked at (`mist/script.json` in the project files: the forest clearing in the morning, the camera looking toward the low sun past
  the castle and the trees, density 0.03, 5 m, shafts 4): a warm mist over the land, the sun a soft glow behind the trees, long
  shadows on the ground and darker wedges in the mist behind the towers and trees near the ground (`mist_stills.png`). The shafts
  are faint: there are no strong beams in the air, because the sun is low and the trees stand far back; a scene with trees close
  between the camera and the sun would show more. 0.75 s a frame at 960x540. The same-time check: equal files (frame 30).
- Tests (`test_mist.py`, 6): mistakes named, a scene's mist wins and `false` clears it; the scene light carries it and the shot
  takes Forward+; the outdoor look's fog volume (density, falloff, on the land, no reprojection, the sun's energy); and with a
  pretend Godot that numbers its frames, `render.py` throws the warm-up frame away, also with sub-frames, and `--no-warm` keeps all.
- Still wrong: trees seen through the mist against the sun look pale rather than dark (the mist in front of them is lit); the
  shafts are weak, as above.
- All tests: 487, 8 skipped (the same eight), none failed.
- For shared docs after the merge: DECISIONS.md or DECISIONS_ANIMATION.md: "the first frame Godot draws after it starts can differ
  from the same frame drawn later (volumetric fog, 24 Dec); render.py draws one frame first and throws it away".

## Step 8c, part 4: rain

Commit: `rain: streaks, splash crowns, rings on ponds and drops lying on things, all from the shot's time (step 8c)`.

- A place or one scene may have `rain` (`studio/tools/rain.py`: rate, speed, drop size, the box it falls in, how high it starts,
  `lying_on` set pieces; `false` in a scene clears its place's). The shots step adds an object `Rain` with the land's heights in the
  box round what the camera looks at, the ponds (set pieces with `water`, as circles with their water level), and the drops that
  lie on the upward faces of the `lying_on` pieces (sampled from their GLBs, area-weighted, turned and moved with the piece).
  `previz2godot.py` adds the streak length (half a frame of fall) and `build_scene.gd` adds `godot_addon/rain.gd`.
- `rain.gd` keeps no state: drop k falls again once every fall time (height over speed), and where it falls the n-th time comes from
  a hash of (k, n), so the vertex shaders put every streak, crown and ring where it is at `shot_time`; the land's height comes from a
  small height texture. A streak is a quad turned to the camera, as long as its fall in half a frame. Where the drop that fell last
  landed, a crown (an open cup that rises 2 cm and falls in 0.12 s) shows on the ground, or a ring (growing to 30 cm, fading in
  0.6 s) on a pond. Drops lying on things are small flattened lenses (clear, with refraction and a rim). It has rained before the
  shot starts, so drops land from its first frame (the first try showed no splash for the first 0.86 s; fixed).
- Looked at (`rain/script.json` in the project files: the clearing under an overcast sky, a pond and a leaf on a stalk, 90 drops a
  square metre a second, a 35 mm lens at f/5.6 focused on the leaf): streaks in front of the castle and the grass, small crowns on the
  grass, the pond's surface alive with rings (soft, beyond the focus), drops beaded on the leaf (`rain_stills.png`,
  `rain_leaf_and_pond.png`). 0.47 s a frame at 960x540 with about 1,300 drops falling at a time. The same-time check: equal files.
- Tests (`test_rain.py`, 4): mistakes named, a scene's `false` clears it; the shot object knows the pond and its water level, the
  land, and puts the lying drops on the leaf's top face, turned with it; in Godot as many drops as fall in one fall time, the lying
  drops and rings are made, the rain moves from frame to frame and the same moment looks the same again.
- Still wrong: the streaks do not lean with the wind (they land where the wind carried them but stand upright); a crown is a plain
  cup, not a ring of droplets; drops do not hit characters or set pieces (they go through to the land); the lying drops do not grow
  or run.
- All tests: 491, 8 skipped (the same eight), none failed.
- For shared docs after the merge: `studio/METHODS.md` gets "rain (environment or scene rain)".

## Step 8c, part 5: the zoom through scales

Commit: `zoom through scales: levels in their own units, a bar that is always right (step 8c)`.

- `studio/tools/zoom.py` checks and renders a spec (`studio/templates/zoom.json`: a forest, a leaf, its cells, molecules, an atom,
  in to the atom in 10 s, 2 s still, out again in 4 s). Levels go from the largest to the smallest with the width of the view each
  fills; keys are [seconds, width in view in metres], and between keys the width moves in log space with a smooth start and stop.
  It writes a small Godot project with `studio/tools/zoom/zoom.gd`, renders with Movie Maker, drops the warm-up frame and makes the MP4.
- `zoom.gd`: each level is built in its own units (its width is 1, so no mesh is ever tiny) and lies on top of the one before it at
  the zoom's centre, so the next level is already in the middle of the picture. Every frame each level is scaled by its width over
  the width in view and moved so the height in focus is at 0, worked out in GDScript's 64-bit numbers before Godot stores the small
  result: what is in view is always about one unit across, from 400 m to 0.5 nm (a factor of about 10^12), with no shaking.
  A level shows until the next one fills the view, so there is never an empty picture between two (the first try hid the forest
  before the leaf was big: a black frame with a dot); a level's floor fades in as it comes to fill the view and its scattered things
  make a round patch that thins out at its rim, so no square edge shows (both seen in the second and third drafts and fixed).
- The bar: a fifth of the view or less, 1, 2 or 5 of the largest unit it fits in (m, mm, µm, nm, pm), worked out from the same width
  the camera sees and drawn by Godot over the picture; the bar and its words keep their size against the picture at any resolution.
- Looked at (`zoom_stills.png`, `zoom_forest_to_atom.mp4` in the project files): the trees, the leaf with its veins coming up out of
  the canopy, the cells growing out of the leaf, the molecules out of a cell, the atom out of the molecules, and back out; the bar
  reads 50 m, 2 m, 50 mm, 200 µm, 1 µm, 10 nm, 200 pm, 100 pm along the way (`zoom_cells_full_size.png`: one frame at 960x540).
  1.04 s a frame at 960x540 (385 frames in 401 s). The same-time check: frame 150 from a fresh start twice and reached from frame
  149 are equal files.
- Tests (`test_zoom.py`, 7): mistakes named; the width moves in log space; the bar is 1, 2 or 5 of a unit and at most a fifth of the
  view for 400 widths from 400 m to 0.5 nm; Godot works out the same width and bar as Python; some level always fills the view (fails
  with the first rule); a floor fades in only as it comes to fill the view; and in a rendered picture the white bar is as long as its
  words say (50 µm over a 0.3 mm view at 320x180), with the warm-up frame dropped.
- Still wrong: the levels are simple made-up shapes (cones, a leaf, balls), good for the camera move and the bar, not for a real film;
  a real one would put the project's own GLBs or a page in each level. The move is straight down the middle only (no sideways path).
- All tests: 498, 8 skipped (the same eight), none failed.
- For shared docs after the merge: `studio/METHODS.md` gets "zoom through scales (tools/zoom.py)".

## Step 8d: two proof films, half-size drafts

Commit: `proof films: drafts of a fox in a shower and a zoom into a raindrop; boulders become rocks (step 8d)`.

- **Film 1, "Fox in the morning shower"** (`studio/projects/proof_fox_shower`, `run.sh [OUT] [RES]`), about 9 s in two shots: dew on
  a leaf in morning mist with shafts of sun, an 85 mm lens at f/2.8 pulling focus from the leaf to a fox walking in the grass behind;
  then an overcast shower, rain rings on a pond and crowns on the grass, the fox running off, 35 mm with motion blur from 4 sub-frames.
  The fox is from the shelf (Mesh2Motion, CC0). Two narrated lines, mixed at -14.1 LUFS.
  Draft times at 960x540: shot 1 1.21 s a frame (141 frames), shot 2 5.85 s a frame (121 frames, motion blur). Measured on 12 frames
  at 1920x1080: 2.66 and 9.96 s a frame, so the full film takes about **25 minutes** to render (shot 2 is four fifths of it).
- **Film 2, "How small is a raindrop"** (`studio/projects/proof_raindrop`, `run.sh [OUT] [RES]`), about 11 s: a zoom from a wood
  (120 m across) to a leaf, a raindrop on it, the water molecules inside and an oxygen atom (0.6 nm), with the scale bar, and three
  narrated lines placed at their times and levelled to -14 LUFS. Two new zoom kinds: `drop` (a clear water drop that bends the
  leaf under it, smaller drops round it) and `water` (H2O: an oxygen and two hydrogens 104.5 degrees apart). 0.24 s a frame at 960x540,
  0.38 s a frame at 1920x1080: the full film takes about **2 minutes**.
- Looked at and fixed in the drafts: the first leaf was a box (now a flattened sphere with a midrib, the drops lie on it); the fox ran
  out of the frame before the focus pull (it now walks 1.9 m over the shot and the camera follows it); the sky was blue in the rain
  (the place is overcast now; a scene cannot change the sky yet); the pond stood 14 cm above the meadow like a tub (`level_m` 0.03 in
  the script); in film 2 the floors of the drop and water levels showed square edges (floors are 40 widths now, the molecules a round
  patch).
- **Found while making film 1, fixed for every place:** a temperate place's ecosystem also scatters boulders (`granite_boulder`), and
  `script3d.py env` asked rootcause to build them with `tree()`, which fails ("unknown species granite_boulder") whenever one is among
  the nearest instances. Boulders now become rocks of their preset (`forest_parts`, `boulder_preset`), kept nearest first and out of
  the clearing like the trees. Test: `test_place_rocks.py` (3).
- **Found, not in the studio:** this ffmpeg build's AAC encoder never finishes on mono 48 kHz sound at 192k (and ignores SIGTERM).
  The studio's mix is stereo, so delivery is not hit; film 2's own sound is made stereo. If a mono track ever reaches `deliver.py`,
  this is why it hangs.
- Pictures (project files): `proof1_f01_stills.png`, `proof1_f02_stills.png`, `proof1_fox_shower_draft.mp4`, `proof2_raindrop_stills.png`,
  `proof2_raindrop_draft.mp4`.
- Still wrong: a white meadow flower right in front of the lens in shot 1 is a soft white spot that looks like dust on the lens; the
  fox's run in shot 2 is fast for its stride; the rain rings are many and even; a scene cannot change its place's sky; film 2's levels
  are simple made-up shapes.
- Tests: `test_zoom.py` now also builds every kind (8 tests). All tests: 502, 8 skipped (the same eight), none failed.
- **Full size (1920x1080)**, made with the same `run.sh` scripts: film 1 rendered in about 23 minutes (shot 1 1.75 s a frame,
  shot 2 9.01 s a frame with motion blur), 9.1 s, -14.1 LUFS; film 2 in 85 s (0.32 s a frame), 11.25 s, -14.0 LUFS. Looked at
  (`proof1_full_stills.png`, `proof2_full_stills.png`): the same as the drafts, sharper. Films: `proof1_fox_shower_1080p.mp4`,
  `proof2_how_small_is_a_raindrop_1080p.mp4` in the project files (not in git).

## Step 6a: props in a contact scene

Commit: `contacts: pick up, carry, give and throw round a bounce; the prop only in the hands while it is there (step 6a)`.

SAI said yes to the plan on 25 Dec. What somebody with a bounce does with a prop now goes into its baked contact clip:
- **When:** `pick_up`, `put_down` and `give` come before the walk to the piece, standing on the ground; a `throw` may also come once it
  sits (`"then": "sit"`); somebody else gives it something only before its contact begins. `script3d.py check` names any that start
  during or after the contact (`contacts.prop_problems`); other actions with a prop are still not done in a contact scene. In the
  shots step a move that still lands on the walk, the jump or the bounce is named and left out.
- **The props plan sees the bounce as a walk** (`handling.contact_walk`): a move before it holds the bounce back, and the contact walks
  only once the move is done (the jump moves later and the step says so); a move after it is done where it lands, facing as it stood.
  The plan also has it stand where it can reach the prop, and the contact starts its walk from there.
- **The baked clip:** each move's clip plays at its time, the whole body while it stands, the arms, the chest and the head once it
  sits (an arm it uses leaves the bed); the arms take the holding pose only while the prop is in its hands (`holding` with a weight
  from the plan's spans), so before a pick-up the arms hang as usual.
- **The prop follows the baked hand:** it hangs from the bone `hold_<prop>`, which the baked clip keeps on the hand, so it stays in
  the hands through the walk, the jump and the bounce. A throw leaves from where the baked hand is at the moment it lets go
  (`contacts.hold_point`, `releases`, `script3d.released`, `handling.flight(start=)`); before, it flew from where a standing body
  would have its hands, 0.1 m and more away from the hand of somebody sitting on a sinking bed.
- Found on the way, fixed: a prop that stands in the cast (the ball, before it is picked up) was counted as a person the walk to the
  piece had to go round, and with it near the start no way was found.
- **Not done, and why:** taking something while sitting (plan point 4). The heights at which two people hand something over are
  fixed in the models step for people standing on the ground (the take and give clips are made for that height), so a sitting
  receiver's hands would be 0.3 m off; this needs the models step to know who sits. Taking stays before the contact.
- Looked at (`anim_check` scene a04, `props_contact_stills.png`, `props_contact_jump_and_throw.png`, `props_contact_a04.mp4`): Sam
  crouches and picks up the ball, carries it to the castle in both hands, jumps and bounces with it, sits with it between his knees,
  and throws it to Mia, who flinches; the ball leaves his hands where they are. 0.93 s a frame at 960x540.
- Tests (`test_contacts.py`): a pick-up before the walk, held through the bounce and only while in the hands (the arm is not in the
  holding pose before the pick-up), the walk starts after it, and the throw after it sits leaves from the baked hand and its flight
  starts there (fails without the change); the check's new words for moves during or after the contact, a gift during it, and other
  prop actions.
- Still wrong: a throw from a sitting body may fly through a low wall of the piece (the flight does not see the piece); the cape
  flies up after a throw (the plugin's, as before).
- All tests: 503, 8 skipped (the same eight), none failed.

## Step 5, the crawl: a clip that goes in pushes and pauses moves its character by its own travel

Commit: `shots: a clip that goes in pushes and pauses moves its character by its own travel (step 5, crawl)`.

- **How fast a clip goes, frame by frame** (`clip_check.gait`): for a clip made in place, the speed the body needs at each frame so
  that whatever lies on the floor then stays (a foot, a hand, a knee, the body), worked out from those parts themselves; frames with
  nothing on the floor take their speed from the frames round them, and a three-frame median takes away a sole rolling from heel to
  toe. Mesh2Motion's crawl on the woman: 0 to 1.65 m/s round its loop (spread 1.4 times its mean); its walk stays at 0.63 m/s
  (spread 0.06).
- **The shots step** (`script3d.clip_gait`, `by_clips`): where a clip whose speed spreads more than 0.35 of its mean plays during a
  walk (a crawl as an action during `move_to`), the character goes forward as fast as that clip at each moment, from the frame of the
  clip that plays then; it still starts, ends and arrives where and when the script says, and gets going and stops in half a second.
  An even clip (any walk) keeps its path exactly as before. The speeds are kept beside the model (`models/<id>.gait.json`) until the
  model changes. The step warns (`MOVE ... WARN`) when the script's distance and the clip's own travel in that time differ by more than
  a third, because then what rests slides anyway.
- This is the rule for every clip, not only the crawl: it reads each clip's own travel, so a new clip that lurches is handled too.
  Mesh2Motion's `crawl-rm` file (the crawl with its own root path) is not used; it was not compared with what is read from the floor.
- Looked at (`anim_check` scene a05, Mia crawling 0.95 m, `crawl_before_after.mp4` and `.png`: even speed above, its own path below):
  measured on the shot's own keys, what rests on the floor slides 0.87 m over 0.80 m of travel at an even speed (109%) and 0.26 m
  over 0.67 m (38%) with its own path. 0.34 s a frame at 960x540.
- Tests (`test_gait.py`, 2): a walk's gait is even and a walk played in lurches has a gait that follows its pace (correlation over
  0.9), kept beside the model; a lurching body on the new path ends where and when the script says and what rests slides 0.3 m
  instead of 1.3 m at an even speed (fails without the change), and a walk keeps its even path.
- Still wrong: 38% is left in the crawl, partly because a crawl's hands rest against the hips (they move with the body, not with the
  floor) and partly where the clip starts with a cross-fade; flinch.py still sees the walker on its even path when it works out who a
  ball hits.
- All tests: 505, 8 skipped (the same eight), none failed.
