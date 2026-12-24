# Hand-over: the cloud-studio branch

Work on SAI's list of 24 Dec 2026, done on a Linux cloud machine (4 CPUs, 16 GB, no GPU, a short list of hosts) at the same time as
another Claude session on SAI's Windows computer. Branch `cloud-studio`, started from `linux-validation` at `830941c`. Only the files
this session owns are changed, so SAI can merge it without conflicts. Nothing here is merged; SAI merges.

## Where it stands

- **Done:** step 1 (current Linux programs), step 2 (script3d.py check notices missing files), the study 8a (`docs/FILMS_FROM_CODE.md`),
  the merge of `linux-validation`, the garment sheet (`studio/tools/garment_sheet.py`).
- **Next:** write up the plugin runs (done, see below), then old steps 3, 4, 5, 6, then the rest of 8.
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
