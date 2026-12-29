# Handover: the Godot plugin (cloth, hair, soft bodies on the GPU)

State of 2026-12-25: version 1.4.0 is released, and much has been added since that is in this repository only. For a session that goes on with the plugin.
**What is next is under "Where it stands and what comes next".** **What the user wants, how far each wish is, and all sources
with their licences are in `GODOT_PLUGIN_REQUIREMENTS.md`.**

## Prompt to paste

> Go on with our Godot 4.8 plugin for cloth, hair, soft bodies, fire, water and things that break. Its public repository is
> https://github.com/Sairampv98/godot-tinynedo (local clone `C:\Users\user\work\godot-tinynedo`). It is developed in the worktree
> `C:\Users\user\work\video-lab-nedo` (branch `tinynedo-gpu`) under `studio/tools/tinynedo/godot_addon` and copied from there.
>
> First read `docs/GODOT_PLUGIN_REQUIREMENTS.md` and `docs/HANDOVER_GODOT_PLUGIN.md` there, then the plugin's `README.md`, sections "Limits" and
> "Tests". Then do the checks under "Before you change anything" in the handover.
>
> After that, ask me whether to start with "The order from here" in the requirements. For each point: measure it first, change
> it, and run the scenes again that the handover names, so that nothing else gets worse. Put new figures into the README, also when they
> are bad.
>
> Ask me before you commit or push. Both repositories are public.

## Cloud batches on cloud-plugin (2026-12-26)

- 43 (b345804): `FastHair3D.cel(node, opts)` gives computed or replayed hair two or three flat tones and one ink line round the
  whole hair (each hair drawn wider, 0.25 m behind). New shaders `fast/hair_cel`, `hair_ink`, `replay_hair_cel`, `replay_hair_ink`;
  the body of `replay_hair.gdshader` moved unchanged to `replay_hair.gdshaderinc`. Self-test part `celhair`.
- 44 (f43890f): `fast/wet.gd` `cel(node)` makes wet cloth one darker step of each flat tone, with a clear edge and no shine;
  `driver.gd` keeps the choice when the cloth gets wet again. Without it the picture is the same, byte for byte. Self-test part `celwet`.
- For SAI: `anime_look.gd` (previz2godot, outside this track) does not call the two yet. One line each, for a hair node and
  for a cloth mesh, is in the comments above `cel()` in `strands.gd` and `fast/wet.gd`. Pictures: `docs/pictures/cel_hair_batch43.png`,
  `wet_cloth_batch44.png`. Run `tests.test_tinynedo` on a real GPU too: here only lavapipe.
- 45 (9da435c, 2df3bdf, fff99f6): light under water in `fast/liquid.gdshader` via new `water_light.gdshaderinc`: caustics
  as an area ratio from each column's computed water, shafts marched through it, Snell's window from below. `FastWater3D`:
  `sun` (else the first DirectionalLight3D), `caustics`, `shafts`. No sun: the same picture, byte for byte. Ported by hand
  from minamo (github.com/kanaworksai-hue/minamo, MIT, 東京AI映像合同会社): Fresnel, area-ratio caustics, shift by the
  refracted sun, shafts with the contrast re-expanded, the view from below. WaterThreeJS (MIT): nothing taken;
  web-ocean-3d: no licence named, not read. Along the sides of the box the drops thin out, so the lines fade there.
- 46 (30d0335): `water_glitter.gdshaderinc`: a low sun (below about 20°) and up to four lamps flash from 2 cm patches with
  slopes of their own; `glitter`, `glint_size`, `stars`. The highlight of a high sun still uses the old fixed `to_sun`.
- 47 (f285d95, 73c81a2, 660ec47): `FastFire3D` `trails`, air jet (`air_jet`, `blown_at()`, `lit`), fuel jet (`fuel_jet`);
  gas.comp takes up to four jets. A still fire gives the same numbers in part `fire`.
- For SAI: pictures `docs/pictures/water_light_batch45_*.png`, `water_glitter_batch46.png` (lavapipe). Replayed water keeps
  the sun and lamps of the moment it was recorded. Run `tests.test_tinynedo` on a real GPU: shafts and stars cost many
  texture reads; here only lavapipe. Track B (43 to 47) is done.

## Cloud batches 49 to 59 on cloud-plugin (2026-12-27)

- All done, one at a time on SAI's word, each with its numbers, push-back and dropped ideas in `docs/GODOT_PLUGIN_REQUIREMENTS.md`
  and its pictures in `docs/pictures/*_batch5N.png` (lavapipe, 4 cores). The table in `CLOUD_BATCHES.md` ends at 59: no batch 60 yet.
- New on the nodes: campfire, heat haze, glowing body, motion blur, glowing logs and embers (`FastFire3D`); light map and star
  points, `reflect_scene`, `mirror`, `mirror_size`, `mirror_every`, `mirror_leave_out` (`FastWater3D`); `cel(... ink_from)` for hair;
  `shine.gd` (metal, glass, a room probe drawn once that follows the fires); `fast/all_effects.gd` with `bench_effects.gd all|few`.
- lavapipe, 640x360, everything at once (batch 59): 413 ms; the hair 178, the water 121, the fire 36, reflections 11, glass ~0.
- For SAI, on the laptop: `bench_effects.gd -- all 1920x1080` and `few`, for targets 1 and 2; `tests.test_tinynedo` on a real
  GPU (58 tests, here only lavapipe). Look at `all_effects_four_frames_batch59.png` and the old/new pictures of 55 to 59.
- Open: the reflection shows what stands in the water below its surface too (Godot's camera has no oblique near plane); the
  room probe does not move; the anime ink still draws the hair a second time (one pass was slower: early depth test lost).

## Cloud batch 60 on cloud-plugin (2026-12-28)

- Shader variants: `fast/variants.gd`; `compiled_variants` on `FastWater3D` and `FastFire3D` (on; off is the old single shader).
  The self-tests that flip a switch on the material by hand now call `_pick_look` after it (`firecheap`, `firelook`).
- lavapipe shows little (up to 9 % in the water from above, the rest within drift); the gain is for the laptop to measure,
  against b970a07: `bench_effects.gd -- water 1920x1080`, `firelook`, `all`. Picture: `variants_old_new_batch60.png`.

## Cloud batches 61 to 63 on cloud-plugin (2026-12-29)

- linux-validation merged into cloud-plugin (e46ac67). Figures and pictures: "The long-term goal" in `GODOT_PLUGIN_REQUIREMENTS.md`.
- 61 (d5e99cc): the fire's cost in company is its shadow, drawn again whenever something near it moves, and a second time for the
  pond's mirror. FastWater3D `mirror_shadows` off leaves the lamps' shadows out of the mirror: `all` 243 to 179 draw calls.
  `bench_effects.gd` lines now end with draw calls and triangles; `firein` takes the fire's parts out one by one.
- 62 (41fb58e): cloth, hair and water that are hidden or stopped compute nothing (`tinynedo/hidden_solvers_wait`): `all none` on
  lavapipe 64 to 10 ms.
- 63, part (a1578b1, d56f8f4): no stripes in the campfire at full size; `FastQuality.half_size()` and `bench_effects.gd ... fsr`.
- SAI's switch: `FastBreakable3D.piece_shadows` (on as before; off: `all` 179 to 131 draw calls).
- 63, rest (8685488): the four faults in `all`. Flashes keep the lamp's colour and are dim far from the path; the reflection takes
  the level along the box's sides; the glass mirrors lamps as tongues; the bottom's lines come from a level evened out over a cell.
  Self-test `allfaults`.
- 72 (5852f1b): `make_shader.py --raw`, `random_net.py`, `tests.test_neural_material` (shader against decode.py within 2 of 255),
  `bench_effects.gd -- neural` with `scenes/neural_wall`. Far away the network shimmers: written down, not mended.
- The laptop: `all`, `firein`, `empty` and `firelook` at 1920x1080, `firelook ... 30 fsr`, against the commits named there.

## Where it stands and what comes next (2026-12-25)

- All branches of video-lab on GitHub were level at `ca4683f`, with the plugin's last commit `087b7fc` in it, its files unchanged. The sheet3d session reports the whole suite on
  that state as passed (91 modules, 620 tests). The plugin session itself ran only `test_garment_sheet` and `test_tinynedo` (52 tests, before the merge). Linux was not run.
- **Not in the public plugin repository yet**, only here: `FastFlesh3D`, `FastSkin3D`, `FastQuality`, `FastOutfit3D`, replay of soft skin, faces with shape keys, what the film capes needed, the
  faster contact search and the fixes that came with them.
- Nothing below is begun. The order is a suggestion of the plugin session; the user has seen it and decides what starts.

1. **Names of body parts in `flesh.gd`** (`SOFT`). See "New bones" below.
2. **The coat on the new doctor**: done on 2026-12-25, it swings. Files and the scene: `D:\video-studio-out\anim-tests\coat_2026-12-25`. Left, and both only because
   the doctor's body is the coat: from 0.58 m up it is one solid block, closed between the legs. The loose corner of the front hem swings in under its lower edge (up to 61 mm, 0.05 % of
   all points in 12 moments), and under a flap that swings away the painted coat shows. Nothing to mend in the solver; the doctor needs a body in trousers and shirt under the coat.
3. **One tool for clothes of any character** out of the cyclops scripts `reg.py` and `dress.py`, then hair and shoes in the same way. With it the faults of the
   cyclops: ragged neckline at the back, a splinter at the hem, jeans seams nobody drew, a belt that keeps holding the tunic after it is off, and its depth, which was never measured.
4. **Hair and cloth with the anime look.** See below.
5. **The same skirt and the same walk as Humanoit**, for a fair comparison (its figures are under "Shape keys of a face"), and less stretch in fast clips.
6. **Painted hair to strands**: `FastHair3D` on the node `scalp`, in the colours of the painted hair.
7. **A checker for character files**: does a GLB have the nodes, names and bones that the plugin needs?
8. **The new adult.** A file of `studio/tools/makehuman.py` in Godot (teeth, tongue, brows, lashes and eyes as nodes of their own, ARKit names), a cloth on a moving
   face, then the shared clip. What the adult has to be able to do is in `GODOT_PLUGIN_REQUIREMENTS.md`.
9. **The next version of the plugin**: first the whole suite, every scene and Linux; then ask the user. `outfit.gd` and the other new files need their
   `.uid` files (made by `godot --import` in the public repository), and both READMEs change.

Later: fire and water, R11 to R17 in `REQUIREMENTS.md` (a carried flame that trails behind, a jet of air, a jet of fuel, sea, river, rain on water, light under and on water, water that
glows; the order is written there), and what else is under "The order from here" in the requirements.

### New bones (2026-12-25, from the sheet3d session)

- Four-legged animals have four bones in each leg: `fleg_1..4_l/r` (shoulder, elbow, wrist, paw) and `hleg_1..4_l/r` (hip, knee, hock, paw). People have `toe_l` and `toe_r`
  under `leg_3_l` and `leg_3_r`. Nothing was renamed.
- `flesh.gd` knows them since 2026-12-25 (`how_soft()`): it takes the first entry of `SOFT` that is contained in the bone's name. `leg_3`, now an animal's leg below wrist or hock,
  and the paw `leg_4` are hard.
- A name that is not in the list counts as fully soft: tails, wings, fins, ears, tentacles. Trap when they are added: "ear" is in "forearm" and "fin" is in "finger", so
  they have to stand after those.
- Many-legged animals have chains `leg1_1_l`, `leg1_2_l` and so on, from front to back, with no bone for the foot: the last one stands on the ground. For
  `flesh.gd` they are hard: a number right after `leg` and one after the underscore.
- **No twist bones until the plugin is ready** (the user's decision in `DECISIONS.md`, "Skeletons by kind"). `flesh.gd` takes the middle of a bone's children as the bone's end, and an arm bone
  without children for a forearm without a hand. Both would be wrong with a twist bone. Agreed name, if they come: `arm_1_twist_l`, a child of `arm_1_l`.
- The same decision: tails, ears, tentacles and wing tips are bone chains with Godot's springs, long hair is strands without bones, slimes have no skeleton unless they walk.
- **Joints of people moved** (hips, knees, elbows, shoulders, neck, ankles; the doctor's hips were 36 cm too low). A `sheet_NAME` made on an older build does not fit a new one: make
  those of the doctor, the woman and, when it is built again, the cyclops anew.
- New builds: `D:\video-studio-out\anim-tests\joints_2026-12-25\doctor` and `woman` (`model.glb`, `layered.glb`, `with_sheets.glb`), with a note for this session beside them. The old doctor:
  `C:\Users\user\work\video-lab\dl\sheet3d_tests\tools\ab\r64b\doctor`. **Do not test with the `with_sheets.glb` there:** they were made before `goes_round()` was merged and hold too
  much (doctor: 1,100 of 1,671 points held, 103 free; woman: 910 of 1,660 held, 14 free). Run `garment_sheet.py` on `layered.glb` first.
- To measure the depth: `D:\video-studio-out\godot-plugin-tests\garment`. `figd.gd` walks and turns the character and writes the cloth and the bones to `dump_$Q.json` (`Q` from the environment),
  `depth.py` (run from `studio/`, reads `dump.json`) compares them with the body. `go.sh` and `st.sh` start a script or a part of the self test in a Godot project `proj` with a chosen copy of the add-on.
  Those three hold paths of a temporary folder: change them first.

### Notes in the files that Godot does not read yet

- `studio/tools/joints.py` writes a joint note into the extras of a prop's node: `joint` with `kind`, `axis`, `limits`, `mass_kg` and `parent`; the node's origin is the pivot. Samples:
  `studio/samples/props/cart`, `door`, `water_wheel`.
- `studio/tools/swing.py` writes the chains that may swing into the extras of the GLB: `swing`, a list of `first`, `last` and `stiffness` (0 loose, 1 stiff).

### The anime look and the plugin

`studio/tools/previz2godot/godot_addon/anime_look.gd` gives each character flat tones and ink through the materials of the surfaces.

- **Open:** `strands.gd` sets `material_override`, which wins, so strand hair gets neither tones nor ink. A recorded cloth whose original had a `material_override` is in the same
  position. `wet.gd` darkens with an overlay, which lies over the flat tones as well.
- **The mask pass** shows our hair since 2026-12-25: hair and mask cover the same place (99.6 %; before, the hair was missing, because `mask_code()` did not look into the files that a shader
  includes). All five shaders of `fast/` compile as masks; replayed hair was checked for that only. What lies over a mesh, such as the dark of wet cloth, is left out of the mask.
- **On twos** (`on_twos`): the characters stand still in every second frame, and a coat went on swinging around them (51 mm a frame at the hem). `shot_driver.gd` now sets the meta `tinynedo_hold`
  of the scene tree in those frames: clothes, hair and skin wait, and the next frame computes the time of both in two ticks, with the body halfway in the first. Measured with the
  doctor's coat from drawing to drawing, change of speed: 57 mm for a smooth body, 85 before, 65 now; in the body more than 2 mm: 0.19, 0.65 and 0.13 % of the points. Cloth without a
  skeleton in the scene (a flag alone) still moves on every frame.

## Where things are

| What | Where |
|---|---|
| The plugin, where it is worked on | worktree `video-lab-nedo`, `studio/tools/tinynedo/godot_addon` |
| Its public repository, with a demo and the films | `godot-tinynedo`, `addons/godot_tinynedo`, `media/` |
| Tests that belong to the suite | `studio/tests/test_tinynedo.py`; they run `fast/selftest.gd` and need a GPU and Godot |
| Bigger scenes, behind the figures in the README | `studio/tools/tinynedo/scenes`, started with `run_scenes.py` |
| The two models for `dancer` and `fox` | on the user's computer only: `D:\video-studio-out\godot-plugin-tests\models`. Do not publish the files |
| Results, pictures and scripts of single tests | `D:\video-studio-out\godot-plugin-tests`: `cyclops`, `face`, `garment`, `cape`, `skin`, `quality`, `hair`, `versus` |
| Published pictures | repository `video-lab-pictures`, `dl/godot_plugin_tests` (the cyclops and the face, `be303ee`) |
| Godot on a free Colab T4 | `studio/guides/godot-on-colab.md`, `studio/tools/colab_godot` |

The GPU solver is in `godot_addon/fast`:

| File | What it does |
|---|---|
| `takeover.gd` | autoload; finds every `SoftBody3D` and gives it a driver, or says why not |
| `driver.gd` | one for each soft body: reads its properties, pins and attachments, draws it, hands it back to Godot |
| `world.gd` | one for each physics world: buffers, colliders, the order of the steps, what rigid bodies get back |
| `soft.comp` | the solver itself, one operation for each `OP_...` |
| `stand_in.gd` | the body that rays, queries and `Area3D` find in place of the cloth |
| `strands.comp`, `fluid.comp`, `pose.gd`, `parts.gd` | hair, fluids, skinned bodies, preparing meshes |

`solver.gd`, `cloth.gd`, `hair.gd`, `shaders/` and `upstream/` are the older nodes that use the tinyNeDO network. `upstream/` stays
unmodified; a test compares its checksums.

## Merged on 2026-12-24

`tinynedo-gpu` (`91efd0b`) is merged into `linux-validation`. Only `sheet3d/bin/windows/sculpta.exe` and `sheet3d.exe` conflicted; the ones of
round 51 were kept. Checked after the merge, on the user's computer:

- `godot_addon` is the same as `addons/godot_tinynedo` of the public repository, except for the `.uid` files.
- All tests: 394, 6 skipped, none failed.
- The scenes `physics`, `hard`, `coarse` and `net` give the figures under "Before you change anything". `born` ran through. `dancer`,
  `fox`, `side`, `cost` and the others were not run again.

Do not build or commit `sheet3d.exe` and `sculpta.exe` on the plugin's branch: that is what conflicted.

Everything after it, from version 1.3.0 to `087b7fc`, came into all branches with the merge of 2026-12-25 (`ca4683f`), made by the sheet3d session.

## Before you change anything

1. `git pull --ff-only` in `video-lab-nedo`. `git log --oneline -5 -- studio/tools/tinynedo` shows `087b7fc` or something newer.
2. Compare `godot_addon` with `addons/godot_tinynedo` of the public repository. That one is at 1.4.0 (`444f2a2`), so everything listed above as not public
   differs. After a release only the `.uid` files may differ, which are kept there only.
3. From `studio/`: `python tests/test_tinynedo.py`, then `python tools/tinynedo/scenes/run_scenes.py`. Both need `GODOT` in
   `studio.env`. In a worktree without that file, set `STUDIO_ENV` to the one of the main clone, and `MESH2MOTION_CLIPS` to its `dl/anim/cc0_clips`. Python is
   the main clone's `.venv/Scripts/python.exe`. The whole suite in two halves: `tests/run_all.py --jobs 3 --part 1/2` and `--part 2/2`.
4. Expected from the scenes: `physics` 1 wrong at 30 ticks and 0 at 60, 120 and 240; `hard` 1 wrong with Jolt and 2 with
   GodotPhysics3D; `coarse` 10 wrong (15 up to 1.4.0); `net` 0 of 135 fallen (5 at 1.4.0, all over the rim).

## What is still wrong

The order is a suggestion; the user has not set one. Version 1.3.0 of the same day changed this list.

1. **The dancer costs about 13 ms of GPU time** on the AMD integrated GPU (15 in 1.4.0), 4 of them for finding contacts (`FIND` in
   `soft.comp`, 6 in 1.4.0), 5 for the steps, 4 for hair. Compare two copies by turns with `scenes/compare_cost.py`: a warm laptop
   changes single runs by a third. Tried without gain: entries 0.7 of an edge apart (two sheets 1.8 to 3.3 ms).
2. **Skirts mix when they leave the water.** Seen in the film, not measured. Scene: `dancer`, clip `dive`.
3. **Loose specks around the head** when long hair moves fast: one cause is found and gone. A point deep in the skin pulled its strand out so hard that
   the strand cracked like a whip (up to 5 m/s, 2 of 1,100 strands). `strands.comp` lets nothing that holds a strand together make speed now. Not looked for again in the dancer's film.
4. **Cloth pressed between two boxes trembles** at up to 2 m/s. Scene: `hard`. Tried without any effect: to measure in `OP_FINISH` how fast a point
   came before any shape has pushed it, so that the push of one box is not speed towards the other.
5. **Fast clips stretch single edges** up to 4.9 times their length (code before the new search: 4.1) and let points 3 cm into the body. Scene: `dancer`, clip `kick_spin`.
6. **One sheet of simple cloth is slower than with Jolt alone**: 1.5 against 1.0 ms a frame. Scene: `side`.
7. **Not tested:** 1.3.0 on a T4 or on Linux, Intel GPUs, macOS, phones, and the `colab-mcp` way of the Colab guide.

Solved in 1.3.0: a sheet of 8×8 points no longer falls past the small convex shape (its corners are contacts of their own now, see `OP_COVER`).
What `coarse` still calls wrong with 2×2 and 4×4 points are things that tip, slide or roll off; `tip.gd` shows it.

### New in 1.4.0

| File | What it does |
|---|---|
| `replay.gd`, `recording.gd`, `fast/pack.*`, `fast/replay_hair.gdshader` | `FastReplay3D`: records cloth, hair, fire, water and bodies, and plays them without computing |
| `fast/hair.gdshader`, `fast/hair_look.gdshaderinc` | light on hair, the default material of `FastHair3D` |
| `fast/hair_shape.gdshaderinc` | where the drawn hairs of a strand lie; the same text for `strands.comp` and the replay |
| `fast/wet.gd`, `fast/wet.gdshader` | darkens cloth where it is wet, as an overlay on the node's own material. `OP_SEEP` in `soft.comp` lets the water sink |

- `strands.comp` is compiled once as `STEP` and once as `TIED`. With one shader that asks whether a strand is tied, every hair paid for it: 7.2 ms
  of GPU time against 4.1. Measure `OP_STEP` with the plugin's own marks (`world.profile`), which other programs disturb little.
- `root[s * 2 + 1].w` is the strand that leads the lock when it is wet. `rest.w < 0` means tied.
- Fixed on the way, also wrong in 1.3.0: a cloth handed back to Godot lost the materials set for its surfaces (`_base` in `driver.gd`).
- `physics` and `hard` call the same 4 lines wrong as at `5412fba`; none is new.
- An exported pack was run with `wet` and `hair`: both work. Its shaders are in it.
- Scenes: `hair` (eight styles, five fluids, Godot against the plugin), `hair_time`, `wet`, `replay`, `replay_check`, `replay_time`.

### New in 1.3.0

| File | What it does |
|---|---|
| `fire.gd`, `fast/gas.*` | `FastFire3D`: grid of hot gas, drawn by ray marching |
| `water.gd`, `fast/liquid.*` | `FastWater3D`: drops and a grid (APIC). The drops are sorted by cell every 100 steps; out of order it takes 3 to 4 times as long |
| `fast/solids.gd` | the bodies that stand in either |
| `breakable.gd` | `FastBreakable3D`: Voronoi pieces with bonds, on the CPU |

Scenes: `fire`, `water`, `break`, `all`, and `versus` (Godot's own nodes against the plugin; times with `scenes/compare_builtin.py`, alone on the
computer). What is missing in them, and the wishes that are not begun, are in `GODOT_PLUGIN_REQUIREMENTS.md`.

## Things that cost us time

- Godot does not call a script's method through a variable typed `SoftBody3D`, for example `apply_impulse()`; its own runs instead.
- A new body has no colliders near it in its first tick, so nothing about them can be decided there.
- `_state` in `world.gd` has a third entry only for bodies that are new. Do not put anything else there.
- The settings of a node are cached in `_params` in `driver.gd`; another mesh has to clear them.
- An `Area3D` blows along -Z of its wind source.
- A scene run with `--script` does not load the autoload: add `fast/takeover.gd` by hand, as the scenes do.
- A new buffer in `soft.comp` also has to be in the list of names in `world.gd`, or no operation gets its data.
- Headless Godot has no GPU device. Tests need a window.
- Measure times one after the other, everything else in parallel. Another session uses the same computer: tell it before a measurement that needs quiet.
- A mesh that is not an `ArrayMesh` returns untyped lists of its shapes; `copy()` in `flesh.gd` puts them into a typed one.
- A dent needs time to settle: the self test waits 180 pictures before it takes the first depth in `shapes`.
- The README exists twice. The one in `godot_addon` has full addresses for the pictures and no demo picture; the one at the root of the
  public repository has relative ones. Change both.

## What the user has decided

- The plain GPU solver takes the place of `SoftBody3D` and hair, with Godot as the fallback. tinyNeDO stays for layered cloth.
- It has to be a drop-in: the same options as Godot, and nothing to learn again.
- Tests have to be comprehensive, not only simple ones: layers, a dancer, fur, water, wet and dry, different weights.
- Nothing about drying is fixed in the code; it is a setting.
- Tools stay at their versions, and there are no forks.
- The user puts the plugin into the Godot store themselves.
- A quality slider from Mesa's lavapipe (no GPU) up to strong GPUs; 1.3.0 gets a tag, a release and an updated README. Replay and the wide hair test
  came first (both done on 2026-12-24), flesh comes next. Work has started. Details in `GODOT_PLUGIN_REQUIREMENTS.md`.
- Where Godot's own way is better, it may be used. Wet cloth and hair have to turn darker and lighten as they dry, and wet hair has to clump.
- Every approval was for one commit or push and is used up, the last ones for `087b7fc` and the pictures on 2026-12-25. Ask again each time. The repositories are public.
- One character first, from pictures to a filmed scene with moving hair, soft skin and one real garment, before the rest of the taxonomy.
- A character comes in separate parts, and garments are drawn one by one and then put together. The base body wears a plain grey suit; no naked figures.
- No photogrammetry. Solved tools are used and not built again, such as Google's GNM Head for realistic faces.
- The models of the doctor, the woman, `person`, the dancer and the fox are not published. Of the cyclops only pictures are, and only in `video-lab-pictures`.

## A painted character that dresses itself (2026-12-25)

- `outfit.gd` (`FastOutfit3D`), self-test part `outfit`. It turns every `sheet_NAME` of an imported character into a `FastSoftBody3D`. The sheets come from
  `studio/tools/garment_sheet.py`. Godot's import takes the vertex colour for paint, here it is the freedom of the points, so the cloth gets a copy of the material.
- Three faults in the plugin came out with it, all fixed:
  1. A soft body that was taken out of the tree and put back got no driver and stood still (`_enter_tree()` in `soft_body.gd`, `queue_free()` in `driver.gd`).
  2. While a new garment settles, up to 1 s is computed in one picture. What was worn already was computed along, so it moved on by as much in one picture. It waits now (`worn` in `world.gd`).
  3. A body that something is put on again in the middle of a movement could sweep through the new garment on its way there (`into == 0.0` in `_tick()`).
- **The search for contacts (`OP_FIND`) is faster, with the same quality.** (Two runs of the same code can differ by 2 to 3 cm in single points, before and after.) Its time is set by the slowest group of 64 points: half of the points took as long as
  all. So each point has to do less. The place of a corner in the middle of the tick is computed once (`OP_HALF`, kept in `aim`), duplicates are dropped before
  they are looked at, and the pieces in the table are as wide as nine of ten triangles need (`Parts.reaches()`), not one cloth edge. A fixed factor of 0.7
  was tried: better for clothes, but on regular grids it cuts every triangle in four, and touching sheets got 30 % slower.
- `garment_sheet.py` held every cloth that lies near a leg, so the hem of an open coat could not swing. It now holds only what goes round the limb (`goes_round()`:
  7 of 8 directions within 6 % of the height; tights and sleeves go round 88 to 100 %, the coat 75 % at most). And no point is pushed farther than 0.4 edges off
  the garment to get out of the body, or flaps stand off a ragged cuff.
- The coat still hung stiffly. Its back being one piece with the body was not the reason: neck, fronts and hem of an open coat are **one** edge, and the sheet hung from all of it.
  Now only the top of such an edge holds (doctor of 25 December: 681 free points of 1,671 instead of 106). The figure of the test has its sleeves painted onto its
  trunk, and its shirt opens in the armpits.
- Measuring depth on the doctor: his bones are not those of the figure. A script that knew only the figure's gave 0.0 for him without having measured anything.

### Garments drawn one by one: the cyclops (2026-12-25)

- The user's idea, tried on the cyclops: base body, tunic, trousers and belt each by itself, then put together. It is much better than splitting one painted model:
  the tunic has exactly four openings and the trousers three, no holes, and the trousers go on under the tunic. In Godot belt, tunic and trousers come off and go on again.
- Files: `D:\video-studio-out\godot-plugin-tests\cyclops` (`film.png`, `dressed.glb`, `dressed_sheet.glb`, `pictures`, `scripts`). The scripts still hold rows and
  thresholds of this one character: making a tool of them is the next step.
- How: Qwen on a T4 draws each garment alone (`jobs.json`, `jobs2.json`, 20 s a picture). It does not keep the scale (tunic up to 1.3 times too big), so `reg.py` fits
  each drawing onto the character's own picture, keeps the character's pixels where the garment is seen, and takes the drawing only for what was hidden.
  `dress.py` grows a shell over the base body out to the garment's outline, clips it exactly along the outline, takes the weights from the body, and keeps the trousers under
  the tunic. `sheet3d build --prop` is not for clothes: it makes boxes of them.
- `garment_sheet.py` leaves a closed garment (a belt) solid, and it holds the cloth that it lies on. In mode `separate` no underside is opened.
- Not good yet: the neckline is ragged at the back and shows a little grey of the base suit there. The drawn trousers have the seams of jeans, no picture showed that part. The base pictures show a suit with sleeves, so `dress.py` paints arms and neck in
  the colour of the skin; the prompt for base pictures (section 8) now asks for a suit without sleeves. That text has not been tried with a picture model yet. How deep the cloth goes into
  this body was looked at in pictures, not measured. The hem has a splinter. The belt keeps holding the tunic after it is taken off, because the freedom is fixed in the file.

## Shape keys of a face (2026-12-25)

- Tested with GNM's head (`OPENXR_HEAD`, 68 shapes) as a GLB in our contract: body, mouth and both eyes as nodes of their own on four bones. Godot 4.8 imports names,
  distances and an animation of the weights exactly, from the editor and at run time. A GLB with sparse accessors gives the same and is 27 % smaller (16.6 against 22.7 MB).
- **A shape that moves two meshes has to be set on both**: `jaw_drop` is on `body` and on `mouth` (teeth, tongue). A clip needs a track for each.
- Two faults found and fixed. Godot imports shapes in the mode "normalized": the mesh itself counts only as 1 minus the sum of the weights, so a dent faded and
  turned around. `flesh.gd` gives its copy one more shape, `tinynedo_rest`, with minus that sum. And contacts and hair roots did not know the shapes at all: now `OP_SKIN` adds them
  (`Pose.bends()`, buffer `bend`). Of soft skin it moves the points along, or the lids would swing after every blink.
- Test: part `shapes` of the self test. Scenes `physics`, `hard`, `coarse`, `net` and `stack` give the same as before.
- What the sheet3d session will deliver (its message of 2026-12-25, no such file tried here yet): `teeth`, `tongue`, `eyebrows`, `eyelashes`, `eye_l` and `eye_r` as nodes of
  their own, shapes with ARKit names (`eyeBlinkLeft`, `jawOpen`), each mesh with only the shapes that move it. So match shapes by name, never by index. The jaw turns by its bone.
- Its yardstick for cloth, not measured here: the NeDO solver of Humanoit, a skirt of 4,080 points on a walking body, 5 s of film in 148 s on the processor, no point in the
  body in the frames that were checked, stretch at most 6 %. To compare, the plugin has to run the same skirt and the same walk.
- Cost of the shapes on the AMD integrated GPU: the plugin takes 0.43 to 0.44 ms with none or with all 68, Godot's own drawing of them 0.32 to 0.73 ms. Reading them at
  the start takes 52 to 136 ms.
- The weight of `tinynedo_rest` is set just before each picture (`frame_pre_draw`), after animations and scripts have set theirs.
- Files: `D:\video-studio-out\godot-plugin-tests\face` (`head_glb.py` makes the head from GNM, `head_sparse.glb`, `flesh.gd`, `beard.gd`, `replay.gd`, `cost.gd`).
- Not tested: `FastSkin3D` together with shapes, a cloth on a moving face, lips or lids that share a place in the rest pose (points at one place are one point), and Linux.

## A cape that flew up while its wearer stood still (2026-12-25, found by the cloud session, fixed)

- Scene a03 of `projects/anim_check`: some time after the throw the cape rose over the head, without wind, with a still edge, also without any capsule
  of the body. It came from the tinyNeDO cloth (`cloth.gd`) itself; `pull_limit` was not the cause, and more steps only made it rarer.
- Film capes are `FastSoftBody3D` now (`_cape()` in `previz2godot/godot_addon/build_scene.gd`): a garment with all its weight on `spine_2`, its upper
  edge pinned to the skin, `body_meshes` = the character and whatever it sits on, `pull_limit` 4, `settle` 1 s.
- Three things in the plugin had to change for that, all of them for clips that move the character with its bones while the skeleton node stays:
  `Pose.whereabouts()` sees such a jump (before, a skirt was stretched to 4.5 times its length); while clothes settle, the trunk (`_find_trunk()`) is in
  its final place from the beginning and only the limbs are on their way; and `pull_limit` (`_spare()` in `world.gd`) as in `cloth.gd`.
- Measured at 24 pictures a second, 0.51 m of cape; pictures in which the hem was higher than 25 cm under the shoulders:

  | scene | pictures | tinyNeDO cloth | now |
  |---|---|---|---|
  | a02, throw and catch | 152 | 0 | 0 |
  | a03, throw and wave | 152 | 24, in 17 of them above the shoulders | 0 |
  | a04, pick up, walk, bounce, sit | 275 | 28, in 8 of them above the shoulders | 10 to 16, none above the shoulders |

  Those in a04 are the landing, where the cape comes to lie on the mattress.
- The dancer's kick, three runs before and three after: deepest point 26 to 43 mm and 25 to 46 mm, so no change. The README had 21 to 28 mm from three
  lucky runs; it has the range of all ten now.
- Found on the way: clothes could not be taken off while the game runs (`set_point_pinned(i, false)` did nothing once they were on), and a new
  `total_mass` let go of their waistband. Both fixed (`_is_held()`, `_let_go()` in `world.gd`), both in the self-test part `wear`.
- `PlaneMesh` lists its lower row first. A cape that is held by "the first points" stands on end.
- Hair, flags, sheets and balls of a film are tinyNeDO cloth as before.
- `garment_sheet.py` refused the woman of round 34 ("1 edges of its sheet would belong to more than two triangles"): closing a small hole could give an
  edge a third triangle. It now picks another corner of the hole, or leaves the hole. Her sheet has 1,669 points, but only 103 of them are free,
  because that model has no body under its clothes.

## Soft skin: replay and the comparison, after 1.4.0 (2026-12-25)

- `FastReplay3D` records the `dent` buffer of a `FastFlesh3D` (12 bytes for each computed point, `OP_DENT` in `pack.comp`) and once the table `fine`,
  which spreads the points over the vertices. `fast/played_skin.gd` plays it with `OP_SPREAD`. A first way recorded every vertex and played without
  compute shaders, but five seconds took 234 MB instead of 4.8 and a frame longer than computing it, so it was dropped.
- A scene that sets `time` by hand and moves the character by hand has to use the same moment for both; one picture off looks like no replay at all.
- Scene `versus` has the task `skin`. Six settings of the spring bone were tried; the one in the file swings as far as the plugin's belly.

## Light in the skin, after 1.4.0 (2026-12-24)

- `skin.gd` (`FastSkin3D`), self-test part `skin`. Read in Godot 4.8's `scene_forward_lights_inc.glsl`: skin mode ignores the colour of the
  transmittance and uses only its alpha, multiplied by the softness; light is gone at about a third of `transmittance_depth`. For spot lights the shader
  turns the shadow map back into metres in another way than for the sun and lamps, and nothing came through in any test. Probably a fault in Godot; not reported.
- The kinds of characters, props and places the user wants are in `docs/CONCEPT_ART_TAXONOMY.md`.

## Quality slider and lavapipe, after 1.4.0 (2026-12-24)

- `quality.gd` (`FastQuality`) holds all rules: `now(own)`, `steps`, `cells`, `rays`, and `watch`/`report` for the automatic mode. Every node has a
  `quality` of its own, 0 = as set for all. Tests: self-test part `quality`, scenes `quality` and `quality_time`, and `run_scenes.py --quality 0.25` for
  every other scene.
- Cloth never gets fewer than 8 small steps from 0.25 on: with 6 a curtain hit by a ball at 3 m/s grew to 1.65 times its length.
- **A GPU hang that came with the soft skin (`2c4d9d6`), in no release:** hair with `touch_body` and no cloth in the scene. The table of the contact
  search was not filled any more, and an empty table of zeros is a list without an end. Windows then resets the driver ("Vulkan device was lost"). Fixed in `world.gd`: the table is
  filled for hair too, and starts as 0xff. Self-test part `longhair`. Try such things on lavapipe first: there an endless loop stops nothing else.
- lavapipe on Windows: `mesa-dist-win`, set `VK_DRIVER_FILES` and `VK_ICD_FILENAMES` to `lvp_icd.x86_64.json` with a **Windows** path. With a Git Bash
  path Vulkan does not load and Godot goes to Direct3D 12 without a word.

## Flesh, work in progress after 1.4.0 (2026-12-24)

- `flesh.gd` (`FastFlesh3D`), `fast/flesh.comp` (put into `soft.comp`), class `Flesh` in `fast/world.gd`. The soft points are the first points of the
  `Follow` that clothes lie on, so clothes feel every dent. The dent is taken back to the pose the mesh was made in and written into the vertex buffer;
  Godot then moves the mesh with the skeleton as always. For that a bone is set again every frame, or Godot does not look at the buffer.
- Bone names say how soft a part is (`SOFT` in `flesh.gd`). Without a hand or foot bone the end of the forearm or shin is hard.
- Traps met: triangles without an area have no normal; triangles back to back cancel each other's normal (in `OP_TOUCH`: this threw points about); the
  lever arm of a push on a rigid body has to come from the middle of the body in the small step, not at the end of the tick. The last one was also wrong
  for cloth in 1.4.0: a 2 kg ball fell off a sheet of 0.3 kg in 4 of 5 starts, now in 0 of 5, but it still rolls.
- Cost of a person with 3,186 soft points: 0.5 ms on the GPU. Start: about 1.7 s for a character of 185,000 vertices.
- Not good yet: heavy balls creep 1 to 4 mm in two seconds; with `friction` 0 they slide away; 15 kg can slip off at some values of `precision`.
- `scenes/dancer.gd` has the switch `FLESH=0.025` (environment). Solving the dancer costs 5.8 to 6.3 ms with it and 4.5 to 4.8 ms without.

## Added after 1.2.0: the walkthrough without a script (2026-12-24)

- The plugin's README has a second walkthrough with 14 editor pictures. They are in `media/editor/` of the plugin repo; the scripts that
  made them are in `studio/tools/tinynedo/editor_pictures/`.
- Fixed: a soft body saved in a scene file away from the origin started with its position applied twice, which threw it off its pins.
  Test: `test_cloth_placed_in_the_editor_starts_where_it_was_placed`.
- Fixed: a new `FastHair3D` showed a cube in the editor.
- New: `GarmentMesh`, a mesh for capes and skirts.
- Godot itself recalculates the attachment offsets of a `SoftBody3D` when a scene is opened, so offsets typed by hand do not last.
