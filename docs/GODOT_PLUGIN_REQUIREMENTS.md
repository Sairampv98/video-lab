# What the user wants from the Godot plugin, and the sources for it

State of 2026-12-24, version 1.4.0. This file holds the wishes, how far each one is, and every source the user gave. How the plugin is built,
its open faults and the checks before a change are in `HANDOVER_GODOT_PLUGIN.md`.

Three kinds of statement are kept apart here: **the user** said it, **the list** says it (a survey by ChatGPT that the user pasted as "preliminary
research" and "starting point", not as a specification), or it is **a suggestion** of the session that wrote this file.

## The goal, from the user

The plugin is to be expanded so that the things on the list are included and can be tested to work on an **integrated GPU**: best in class
visuals and physics, but not too heavy to compute. The user's videos, comics and games should look great and also perform well, "without
paying for the full physics sim compute tax". Since their answer of 2026-12-24 it also has to run without any GPU, and look better on a strong one.

What follows from it:

- The computer to measure on is the user's own, with an AMD Radeon integrated GPU. At 60 frames a second a frame has 16.7 ms for everything.
- An effect that looks right and costs little is worth more than an exact simulation. So no full simulation where a cheaper way looks the same.
- It is a **Godot 4.8 plugin**. The list ends with a plan for an engine in the browser (Three.js, WebGPU). The user did not ask for that.

## Rules from the user for this work

- Take the faults in the handover's list from the top. For each: measure first, then change, then run again the scenes the handover names, so that
  nothing else gets worse. New figures go into the README, also when they are bad.
- **Ask before every commit and every push.** Both repositories are public. A yes counts for that one commit only.
- Work in the worktree `video-lab-nedo`, branch `tinynedo-gpu`. Another session uses `video-lab`.
- Heavy work on "my Colab GPU" runs in notebook cells on the free tier: no tunnels, no remote desktop, and only models whose licence allows
  commercial use.
- Earlier decisions (a drop-in for `SoftBody3D`, comprehensive tests, versions stay, no forks) are in the handover, "What the user has decided".

## The long-term goal: every effect fast on weak hardware (user, 2026-12-27)

The user's words, in short: every effect with a problem has to be solved so that the integrated GPU runs it at 60 to 120 frames a second at almost the
same quality, and lavapipe (the CPU) at about 30. The task is to find new ways, not to build again what exists. The same goes for the anime look. Only
when all of it is reached have we succeeded. This replaces "not that it is fluent" for lavapipe in answer 1 below.

### Where we are

AMD Radeon integrated GPU (Ryzen 5 5600H), 1920x1080, `scenes/bench_effects.gd`, whole frame in ms. 60 frames a second is 16.7 ms, 120 is 8.3 ms.

| Scene | Now | 60 | 120 |
|---|---|---|---|
| Almost empty scene (floor, sun) | 4.3 | yes | yes |
| Fire, plain / air jet / fuel jet | 8.0 / 9.2 / 9.5 | yes | plain only |
| Water, no new effects (above / side) | 12.3 / 11.2 | yes | no |
| Water with caustics (above) | 13.7 | yes | no |
| Water with light shafts (above) | 28.9 | **no** | no |
| Water with glitter, without / with stars (above) | 14.3 / 22.7 | yes / **no** | no |
| Water, all on (above / side) | 39.4 / 33.5 | **no** | no |
| Strand hair, own look / anime look | 7.6 / 9.7 | yes | own look only |
| Wet cloth, own look / anime look | 5.5 / 6.0 | yes | yes |

- Campfire prototype, 128 cells, drawing only: 22 to 23 ms, against 9 to 10 ms for the plain fire in the same scene. **Too slow.**
- Speed on lavapipe, cloud batch 50 (2026-12-27): 4 CPU cores (Intel Xeon, 2.3 GHz), Mesa llvmpipe (LLVM 20.1.2), Godot 4.8,
  `scenes/bench_effects.gd -- PART WxH 5` (5 frames to warm up, then at least 4 s and 5 frames). Whole frame on the clock, in ms, the window
  at that size, nothing scaled up. **Bold**: within 33 ms, 30 frames a second. The water's rows are drawing only (its computing stopped, so that
  every case sees the same water), except the last row.

| Scene | 640x360 | 960x540 | 1280x720 | 1920x1080 |
|---|---|---|---|---|
| Empty scene (floor, sun) | **6** | **10** | **17** | 42 |
| Fire, plain | **24** | 35 | 49 | 100 |
| Fire, air jet / fuel jet | **26** / **25** | 35 / 38 | 50 / 53 | 107 / 111 |
| Wet cloth over the whole picture, own look / anime look | **7** / **7** | **15** / **14** | **27** / **26** | 67 / 63 |
| Strand hair (1,200 strands), own look / anime look | 230 / 386 | 260 / 410 | 324 / 430 | 334 / 520 |
| Water above, no new effects | **21** | 43 | 77 | 135 |
| Water above, caustics | **30** | 59 | 107 | 198 |
| Water above, light shafts | 113 | 229 | 381 | 848 |
| Water above, glitter without / with stars | 35 / 46 | 65 / 98 | 110 / 149 | 211 / 313 |
| Water above, all on | 142 | 286 | 495 | 1109 |
| Water side, no new effects / all on | **22** / 120 | 38 / 256 | 60 / 405 | 122 / 736 |
| Water computing and drawn, all on | 333 | 440 | 601 | 780 |

  - **The size for lavapipe is 640x360**, scaled up for the screen: there the empty scene takes 6 ms, and the plain fire (24 to 26), the water
    with nothing new (21) and with caustics (30) reach 30 frames a second. At 960x540 only the empty scene and wet cloth do; fire is 35 to 38.
  - **Push-back:** light shafts (113 ms at 640x360), the glitter's stars (46) and the water with all on (142) are 1.4 to 4.3 times over 33 ms
    even at 640x360. Shafts cost 92 ms of their row, so batch 55's aim (a quarter of the cost) would bring that row to about 44, still over. Strand hair takes 230 ms at 640x360 and 334
    at 1920x1080: its computing, not its picture, so no size reaches 30; on lavapipe it needs replay (recorded hair) or a cheaper solver.
    The anime look of hair adds 157 ms at 640x360 (it draws the hair again); batch 56's one pass is the place to win it back.
- **Fire drawn cheaper, cloud batch 51** (same machine, `bench_effects.gd -- firecheap`, two turns each, drawing = frame minus the
  same fire not drawn): each 2x2 block of pixels shares the 40 places of a ray, every pixel looking at every fourth one (`shared_march`,
  on; off is the old way). Drawing: 9.1 to 5.3 ms at 640x360 (58 %), 11.0 to 5.3 at 960x540 (48 %), 21.3 to 8.9 at 1280x720 (42 %),
  44.6 to 21.4 at 1920x1080 (48 %). The whole frame with the plain fire is now 29 ms at 960x540, so fire reaches 30 there too. At
  640x360 the half is missed: about 3 ms of the fire's drawing is the see-through pass and the copy of the depth picture, whatever
  the march does. The fire's computing is the larger part at small sizes (11 ms at 640x360, 17 to 20 at 1920x1080), untouched here.
  Same moment, old against new, 320x320: mean difference 0.001, flame pixels 2,234 and 2,247 (`selftest.gd firecheap`). Pictures:
  `docs/pictures/fire_shared_batch51.png` (old, new), `fire_four_frames_batch51.png` (four frames in a row, new).
  Dropped, with their numbers: a box round the gas, read back from the GPU, so that rays start in the gas: after 2 s the thin smoke
  (from 0.002) fills the whole box, no gain (1920x1080: 97 to 113 ms against 96 to 114). Double steps in thin smoke with single steps
  near the flame: 5 to 12 %, because lavapipe works both sides of a branch when neighbouring pixels differ. The view matrix once a
  vertex instead of once a pixel, no fine detail, 20 steps: under 10 % each, or a worse picture. Not tried yet: spreading over time,
  simulating less often.
- **The campfire, cloud batch 52** (same machine, `bench_effects.gd -- campfire WxH 5`, three turns each, medians, a dull ball and a
  shiny one beside the fire): `campfire` on FastFire3D. Whole frame / drawing, ms: 640x360 plain 19.9 / 9.1, campfire 28.8 / 16.6;
  1920x1080 plain 72.0 / 53.9, campfire 114.4 / 95.3. So the campfire reaches 30 frames a second at 640x360. Of the extra at 1920x1080,
  the lamp's soft shadow on every pixel it lights is about 31 ms (campfire without shadow 62.1), the four highlight lamps about 7 ms,
  the flame itself about 5 ms more than the plain one (drawn minus not drawn; 1.3 ms at 640x360), the glow worked out and read back under 1 ms.
  New ways in it: the lamp takes strength, place and colour from the heat in the grid, summed in 8 layers on the GPU after each step and
  read back without waiting (a step or two late); the lamp with the shadow holds still until the middle of the glow has moved a fifth of
  the radius, so Godot draws the shadow again in 2 to 6 of 120 frames instead of every frame; switching the range only when it changes
  keeps that. Before the lamp held still the campfire drew 26 to 28 ms at 640x360, after it 19 (two separate runs, the machine drifts).
  **Push-back:** what is left is Godot's own light on the floor and the walls, not our effect: the shadow costs about as much as the whole
  plain fire at 1920x1080. A cheaper shadow kept the look only at a worse picture (below). No figure is guessed for a real GPU.
  Dropped, with their numbers: two views for the shadow instead of six (dual paraboloid): 83 against 93 ms at 1920x1080, but black
  corners in the shadows. Highlight lamps that reach a third as far: 2 to 3 % saved, the shadows go black. Highlight lamps 0.3 m wide
  so the four run together: one white blob. Pictures: `docs/pictures/campfire_batch52.png` (plain, campfire, 960x540, 64 cells, frame
  220), `campfire_four_frames_batch52.png` (frames 252 to 255). Self-test: `selftest.gd campfire`.
- **Heat haze, a glowing body and motion blur, cloud batch 53** (same machine, `bench_effects.gd -- firelook WxH 5`, the campfire
  with posts behind it, three turns each, medians). Switches on FastFire3D: `heat_haze` (off below quality 0.5), `glowing_body`,
  `motion_blur` (off below quality 1). Whole frame, ms, campfire alone / haze / body / blur / all three: 640x360 27.3 / 30.3 / 27.8 /
  27.7 / 32.4; 1920x1080 116.7 / 131.7 / 118.7 / 127.7 / 140.3. So all three stay within 33 ms at 640x360.
  How: the march sums the heat along each ray and where it lies; the haze bends the picture behind by a wobble that rises with that
  heat, and leaves it straight where something stands in front of the gas. It lives in its own shader (gas.gdshader with HAZE
  defined), because Godot copies the whole picture once a frame for any shader that reads it: only a fire with haze pays for that.
  The body is soot that hides in proportion to how brightly it glows, no new step. The blur gives each pixel its own moment in a half
  frame shutter and looks at where the gas was then, along its speed; the 2x2 blocks of batch 51 share four moments, so the block
  shows a blur of four for the work of one. Same moment, `selftest.gd firelook`: the haze changes only the posts behind the hot gas
  and with no strength nothing; the background shows through the flame's pixels 0.56 against 0.76; blur changes the flame only.
  **Push-back:** at 1920x1080 the haze costs 15 ms, most of it Godot's copy of the picture, which our shader cannot avoid. The blur
  costs 10 ms there: one more look into the speed grid at every place of the ray. Pictures: `docs/pictures/fire_haze_body_blur_batch53.png`
  (campfire, all three; 960x540, 64 cells, frame 220), `fire_four_frames_batch53.png` (all three, frames 252 to 255),
  `fire_looks_each_batch53.png` (none, haze, body, blur, the same moment, 320x320).
- **Glowing logs and embers, cloud batch 54** (same machine, `bench_effects.gd -- fireglow WxH 5`, the campfire with three logs, three
  turns each, medians). `FastFire3D.logs_look()` gives a material for the logs (`fast/logs.gdshader`): bark that chars towards the
  flame and cracks that glow with the fire's heat, which they take on in about 1.5 s and give up in about 6 s; `embers` (how many at
  once, 0: none) are GPU particles (`fast/embers.gdshader`) born where the foot of the flame is hot, carried by the gas's speed a little
  behind it, heavier than air, cooling faster in cool air until they go out. They live in the world, so a carried fire leaves its
  embers behind. Whole frame, ms, plain logs / glowing logs / with 600 embers / with 2000 embers: 640x360 26.7 / 25.9 / 26.1 / 27.0;
  1920x1080 115.2 / 116.7 / 117.0 / 118.5: under 3 ms in all, within what the machine drifts at 640x360. The new way is that both read
  what the fire already computes (its heat, its grid of speeds) and add no step of their own. `selftest.gd fireglow`: the logs at 0.49
  while burning, 0.42 a second after the fire goes out; embers rise straight up in still air, a gentle jet of air carries them 25 px
  along, and 6 s after the fire is out none is left. Limits: an ember that leaves the box of gas goes out at once, and embers light
  nothing around them. Pictures: `docs/pictures/fire_logs_embers_batch54.png` (campfire with plain logs, with glowing
  logs and 600 embers; 960x540, 64 cells, frame 220), `fire_logs_embers_four_frames_batch54.png` (frames 252 to 255),
  `embers_still_and_blown_batch54.png` (embers alone, still air and a jet of air).
- **Light shafts and stars, cloud batch 55** (same machine, `bench_effects.gd -- water WxH 5`, the same moment of the water in every
  case). Shafts: a compute pass (`fast/water_map.comp`) works out once a frame, for each cell of the water, the sunlight that reaches
  it against flat water, from a map of each column's surface; the shafts then look that up once a place instead of working it out
  there (about 200 reads of the grid each). Stars: one particle for each small patch of the surface (`fast/water_stars.gdshader`),
  shown with four rays only when that patch flashes brightly towards the camera, instead of every pixel of the water looking at 24
  patches round it. Switches on FastWater3D: `shafts_map` and `star_points`, both on; off is the old way. Whole frame, ms, seen from
  above: all off / shafts / glitter without stars / with stars, new way and (old way):
  640x360 21.8 / 25.6 (92.4) / 34.1 / 32.7 (39.6); 1920x1080 150.5 / 176.6 (763.2) / 230.1 / 230.8 (292.1). Through the side, the
  shafts at 640x360: 20.3 against 74.5 with all off at 20.0. So the shafts cost 4 ms instead of 71 at 640x360 (5 %), 26 instead of 613
  at 1920x1080 (4 %), and the stars nothing that the machine's drift shows, instead of 6 and 62: both together about 5 % of what they
  cost, against the aim of a quarter. All on from above at 640x360: 37.7 instead of 117.9. Same moment, `selftest.gd waterlightmap`:
  the shafts add 0.0127 of brightness against 0.0124 the old way (they are smoother, without the old grain); the stars brighten 581
  pixels against 410, round the same place (0.495 and 0.491 of the width), with solid rays instead of dotted ones. Limit: the stars
  are worked out for one camera, the viewport's or `star_camera`. Pictures: `docs/pictures/water_shafts_stars_old_new_batch55.png`
  (old way left, new right: shafts through the side, stars round a lamp), `water_shafts_four_frames_batch55.png` (the new shafts,
  four frames in a row).
- **The anime look of hair, cloud batch 56** (same machine, `bench_effects.gd -- cel 640x360 5`, 1,200 strands of 12 hairs, six turns
  each, medians, whole frame): own look 227.5 ms, anime look 288.0, its tones alone (no ink) 214.3. So the look adds 60 ms, and its
  ink, which draws every hair a second time, is about 74 of them; the cost hardly grows with the size of the picture (1920x1080 in
  earlier turns: about the same added), so it is the second drawing of the hairs, not their pixels. **Push-back:** none of the ways
  tried reaches "far less work at the same look" on lavapipe, so the look stays as it was and only an option is new.
  Dropped, with their numbers: tones and ink in one pass (each hair drawn once, wider, its middle in tones and its edge as ink whose
  depth the shader pushes back): 472 against 253 to 374 ms at 640x360 and 961 against 319 to 389 at 1920x1080, because writing the
  depth in the shader turns off the early depth test, so every hidden pixel of every widened hair is shaded. Ink in the camera's
  space instead of turning the model matrix round for every point: 54 against 60 ms added, within the drift. Ink from one hair in
  four of each lock: 291.7 against 288.0, no gain.
  New: `cel(node, {"ink_from": 12})` takes the ink from one hair in twelve of each lock, widened by how far the lock's hairs spread
  but by no more than `ink_px`: 258.2 instead of 288.0 ms (the ink costs 44 ms instead of 74), with 71 % of the ink pixels; stray
  tips get no line. The default stays every hair. Lines do not crawl: `selftest.gd celmove` turns the camera round still hair by a
  quarter of a degree a frame (about 0.75 px); 15.6 % of the ink pixels change a frame with ink from every hair, 13.6 % from one in
  twelve, as much as the slow camera moves a line 2 px wide. Pictures: `docs/pictures/hair_ink_every_hair_one_in_twelve_batch56.png`
  (ink from every hair, from one in twelve), `hair_ink_four_frames_batch56.png` (one in twelve, the camera going round).
- **Reflections in water, cloud batch 57** (same machine, `water_mirror_still.gd -- MODE 960x540`, a character and a campfire on the
  shore of a 4 x 1.8 m pond, whole frame on the clock, turns of all ways one after the other, medians of the frame-by-frame
  differences). First, what Godot has: with screen-space reflections on, or a reflection probe updated every frame, nothing of
  the scene shows in our water, because it is see-through and unshaded and draws its own colour; in one run SSR drew in 130 ms
  against 81 without, for nothing. Picture: `docs/pictures/water_ssr_probe_nothing_batch57.png`.
  New on FastWater3D: `reflect_scene` (M3) and `mirror` (M4), both off; off is the old way, one colour of the sky. A camera
  mirrored in the water's mean level draws the scene into a second picture with half the screen's width and height (a quarter
  of the pixels, `mirror_size`) and a 25 % wider view; each point of the surface looks itself up there, moved by how far its
  wave turns the reflected ray (`mirror_reach`, 1.5 m), and mixes it in by Fresnel, or at 90 % as a mirror. The mirror's picture
  is in linear light with the same sky and lamps, so the colours match the screen's; steep sides of the water keep the old
  look. The fire and its smoke show in it as they are; the water and its stars move to layer 20, which the mirror does not
  draw. Cost: about 10 ms more over 146 to 160 (6 to 17 in the turns, by angle and as a mirror the same work), and about 21 at
  full size, so a quarter of the pixels does half the work at nearly the same picture, since waves blur it anyway.
  `mirror_every: 2` draws the mirror's picture every second frame: 6 ms less in five turns (half of what it costs), with the
  scene in the water one frame late; an option, the default stays every frame. Dropped, with numbers: the mirror's picture
  without lamps' shadows, 161 against 158 ms, no gain. Not done: an oblique near plane (Godot's camera has none), so things
  standing in the water also show their part below the surface; one camera only (the viewport's or `star_camera`).
  Same moment, `selftest.gd watermirror` (320x240): the old way shows no red of the figure and no fire in the water; by angle
  144 red pixels and 84 of fire, as a mirror 875 and 205, under where they stand (19 px off: the reflection leans with the
  view); every second frame 846; the most a frame changes in the water 0.0015 against 0.0009 the old way.
  Pictures: `docs/pictures/water_reflections_old_angle_mirror_batch57.png` (old way, by angle, mirror; above still water,
  below the water falling over), `water_mirror_four_frames_batch57.png` (the mirror with waves, four frames in a row).
- **Smooth metal and glass, cloud batch 58** (same machine, `shine_still.gd -- MODE 960x540`, a metal ball and a pane of glass
  beside the campfire at 64 cells, whole frame on the clock, turns of all ways one after the other, medians of the frame-by-frame
  differences). What Godot does with nothing set up: the ball is black but for the fire's highlight spots, and the pane mirrors
  the highlight lamps as blinding white discs. A reflection probe drawn every frame shows the lit room: 84 ms more over 135.
  SSR: 55 ms more, and nothing shows in a ball, which mirrors mostly what is off the screen; so the presets leave SSR off
  (**push-back** on "SSR on top where it pays": in this scene it never pays). Neither shows the flame's volume, which draws
  itself from the screen; the fire's highlight lamps (batch 52) are what shows of it.
  New, `shine.gd`: `Shine.metal(colour, roughness)`, `Shine.glass()` and `Shine.room(parent, at, size, fires, shiny)`. The room
  is a reflection probe drawn once, when the fires have burned 30 frames (`redraw()` draws it again), whose strength then
  follows the fires' lamps, so the room in the metal dims and brightens with the fire. Glass: what stands behind shows through,
  dimmed 8 %; the reflection is added at full strength (premultiplied alpha), stronger at a flat angle (Fresnel), and lamps
  are mirrored as discs of about a flame's size (5 degrees), so the fire shows in the glass as a soft glow of its colour.
  Cost: with every surface reading the probe, 20 ms more (16 in the first five turns); given the shiny nodes, only they read
  it, and the cost is within the drift (minus 3 ms in four turns), the same picture: about a quarter of the probe drawn every
  frame's 84 ms saved entirely. Same moment, `selftest.gd shine` (320x240): the ball outside its highlight 0.321 brightness
  against 0.038; blinding pixels in the pane 295 against 1,620, with 3,225 of the fire's colour; the fire's lamp at half,
  the room's strength 0.5. Limit: the room in the probe does not move; a moving fire shows by its highlight lamps only.
  Pictures: `docs/pictures/metal_glass_old_presets_batch58.png` (old way left, presets right),
  `metal_glass_four_frames_batch58.png` (presets, four frames in a row).
- **Every effect in one scene, cloud batch 59** (same machine, `bench_effects.gd -- all|few 640x360 5`, the scene of
  `fast/all_effects.gd`: a character with 1,200 strands of 12 hairs and a cloth cape, a campfire of 64 cells, a pond of 48 cells
  with caustics, shafts, glitter and stars, reflections (the pond mirrors the scene; a metal ball and a pane of glass with the
  room probe of batch 58), a pane of glass shot in every case. Whole frame, three turns, medians; each effect's share is what
  the frame loses without it). `all`: 413 ms; without the character 235 (its share 178), without the fire 377 (36), without
  the water 292 (121), without the reflections 402 (11), without the breaking glass 412 (nothing the drift shows); none of them
  62 (Godot, the floor, the wall and the plugin's waiting solvers). `few` (character, fire, water): 396 ms; their shares 194,
  25 and 101; none 62. New way found here: the water's mirror (batch 57) drew the 14,400 hairs a second time, 211 ms (617 or
  624 against 413), for a head that is a few pixels in the water. `mirror_leave_out` on FastWater3D: layers the mirror leaves
  out; the scene puts the hair on layer 18 and leaves it out, the old way is `mirror_leave_out = 0`. Same moment,
  `selftest.gd alleffects` (320x240): each effect running (hair and cape on the GPU, the fire without a reason not to burn,
  the probe drawn once, the mirror on), the pane in 17 pieces, and each one seen in the picture: the mean brightness changes by
  0.0079 without the character, 0.1179 without the fire, 0.0659 without the water, 0.0244 without the reflections and 0.0052
  without the glass, against 0.0000 for the same picture again. **Push-back** on the targets: lavapipe at 640x360 is at 2.4
  frames a second with everything, 14 times the 33 ms of target 3; the hair is 43 % of it, the water 29 %. What an integrated
  GPU does at 1080p (targets 1 and 2) can only be measured on the laptop: `bench_effects.gd -- all 1920x1080` and `few`.
  Pictures: `docs/pictures/all_effects_hair_in_mirror_left_out_batch59.png` (the hair in the mirror left, left out right),
  `all_effects_four_frames_batch59.png` (all, four frames in a row).
- **Shader variants, cloud batch 60.** `fast/variants.gd` compiles a shader once for each set of parts in use (TN_VARIANT and the
  parts' names defined), keeps it for every node that wants the same, and the shader leaves out what is not named. Water
  (`fast/liquid.gdshader`, `water_light.gdshaderinc`): WL_CAUSTICS, WL_SHAFTS, WL_SHAFTS_MAP or the old WL_SHAFTS_TRACED,
  WL_GLITTER, the old WL_STAR_SEARCH, WL_REFLECT; without a sun the lines and the shafts are left out. Fire (`fast/gas.gdshader`):
  GAS_SHARED or the old GAS_SINGLE (one march instead of both), GAS_CAMPFIRE or GAS_PLAIN, GAS_BODY, GAS_BLUR, HAZE as before.
  `compiled_variants` on FastWater3D and FastFire3D, on; off is the one shader with every part. A new set of switches costs one
  compile, once (6 variants in the self-test). Same moment, `selftest.gd variants` (320x240): water with lines, shafts, glitter
  and a lamp, a campfire with body and blur, variant against the shader with every part, new ways and old ways: brightness
  differs by 0.0000 (largest 0.000) in all four, against 0.0017 between the new and the old ways. Speed, the commit before
  (b970a07) against this one, by turns, two turns, medians, lavapipe with 4 CPU cores (Intel Xeon, 2.3 GHz), 640x360,
  `bench_effects.gd -- water|firelook|all 640x360 5`, whole frame in ms: water from above, drawing only, caustics 28.7 to 26.8,
  shafts 24.2 to 23.0, glitter 31.6 to 28.9, all on 36.6 to 35.2, all off 23.1 to 22.7; through the side 31.1 to 33.5 with all
  on, 19.7 to 21.2 with all off (the drift of the machine); campfire looks 23.9 to 24.5, all looks 28.1 to 28.1; `all` 343 to 339,
  none 51.7 to 50.0. So on lavapipe up to 9 % in the water seen from above and no gain beyond the drift elsewhere. That was
  expected: lavapipe has no limit of registers per pixel, which is where a GPU pays for code that does not run. The gain on the
  integrated GPU can only be measured on the laptop, against b970a07: `bench_effects.gd -- water 1920x1080`, `firelook`, `all`.
  Pictures: `docs/pictures/variants_old_new_batch60.png` (left the shader with every part, right the variant; water, campfire),
  `variants_four_frames_batch60.png` (variants, four frames in a row).
- **The fire in company, cloud batch 61.** `bench_effects.gd -- firein` takes the parts of the campfire out of `all` one by one, and
  every TIME line now ends with the draw calls and triangles of the frame, which are the same on every computer. Lavapipe, 4 CPU
  cores (Intel Xeon, 2.3 GHz), 640x360, medians of two turns, frame ms / draw calls: all 415 / 241; without the volume 421 / 241;
  without the lamps 408 / 116; without the four highlight lamps 420 / 238; without the shadow 386 / 117; the flame left out of the
  mirror 424 / 235; the mirror without lamp shadows 413 / 177; simulation stopped 436 / 239; without the whole fire 383 / 113; with
  haze 428 / 243. So the fire's cost in company is its shadow: 124 of the fire's 128 draw calls. Godot draws an omni lamp's shadow
  again in every frame in which anything near it moves (the cape, the falling pieces of glass: 12 pieces are about 90 calls), and the
  pond's mirror, a viewport of its own, draws it a second time (64 calls). The simulation and the volume barely show on lavapipe at
  this size; haze adds no copy of the picture in `all`, because the water copies it already. Done: FastWater3D `mirror_shadows`, off:
  the mirror lights with the lamps but draws none of their shadows (a film always has them). On is the old way. The commit before
  (e46ac67) against this one, by turns, `bench_effects.gd -- all 640x360 5`, six measurements each: `all` 243 to 179 draw calls,
  frame 434 to 448 ms (the drift of the machine: no gain on lavapipe, which is limited by filling pixels, not by calls); none 66 to
  67. The picture: brightness unchanged (mean 0.0000), the picture in the water unchanged too (largest 0.01). On the laptop, against
  e46ac67: `bench_effects.gd -- all 1920x1080` and `firein 1920x1080`. Not done, for SAI: the pieces of breaking glass could leave
  the fire's shadow out (`shadow_caster_mask`), another 90 calls, but the shards' shadows would go. Pictures:
  `docs/pictures/mirror_shadows_old_new_batch61.png` (left the old way, right the new), `mirror_shadows_old_new_mirror_batch61.png`
  (the mirror's own picture, old and new).
- **Solvers that wait, cloud batch 62.** On lavapipe `all none` took 64 ms a frame but drew in 7: the solver of cloth and hair
  (`fast/world.gd`) went on computing and drawing the hidden, stopped character, about 50 ms on the CPU. Now an entry of the solver
  waits while its node is hidden or stopped (a soft body: as `still` says, or hidden): hair is neither stepped nor drawn, and when
  every entry waits the whole tick is left out. Shown again, it goes on where it was. Hidden water waits too, as hidden fire did
  already. Project setting `tinynedo/hidden_solvers_wait`, on; off is the old way. Not done: cloth that runs beside waiting cloth
  still pays for it, because all cloth is stepped together in one buffer. The commit before (a6dc3a8) against this one, lavapipe,
  4 CPU cores (Intel Xeon, 2.3 GHz), 640x360, `bench_effects.gd -- all 640x360 5`, three measurements each, medians: `all none`
  64.3 to 10.3 ms (draw 7.4 to 6.5), `all` 416 to 433 (the drift of the machine). With the effects' nodes freed one by one the
  frame stays at 10 ms: what is left is the floor, the wall and the sun of the scene (`empty`, a smaller scene, 5.5). On the
  laptop, against a6dc3a8: `bench_effects.gd -- all 1920x1080` (the line "all none", 9.1 ms on 28 December) and `empty 1920x1080`.
- **Stripes in the campfire, cloud batch 63 (part).** The cause: with `shared_march` each 2x2 block took its place in the jitter
  pattern (interleaved gradient noise) from every other pixel, `px / 2 * 2`, and on every other pixel that pattern runs in long
  lines. Now each block takes the block's own place. Measured with the self-test `stripes` (a close-up at 640x360; the difference
  to a reference of 256 places, blurred 9x9 and taken away, then blurred 4x4, so that the grain of a pixel or of a block is gone and
  what is left runs in lines; in 255ths of brightness): shared 0.57 before, 0.34 now, every pixel on its own 0.12. What is left of
  the shared way is a grain of 2x2 blocks, no lines (4x crops: `docs/pictures/campfire_stripes_old_new_single_batch63.png`, the old
  shared way, the new one, every pixel on its own). Tried and dropped: a jitter of each pixel's own (lines 1.67) and white noise per
  block (0.70). FSR from half size: `FastQuality.half_size(viewport)` for games and previews (a film stays at full size), and
  `bench_effects.gd -- PART WxH WARM fsr`. While a viewport draws smaller and scales up, `FastFire3D.shares()` leaves the shared way
  out: scaled up, shared 1.27, every pixel on its own 0.29 (`campfire_fsr_shared_own_batch63.png`, left shared, right on its own).
  On lavapipe FSR does not pay: `firelook 1280x720`, the campfire 72 ms at full size, 87 with FSR from half size (4 CPU cores);
  the laptop measured 14.7 at full size and 6.3 with FSR on 29 December. On the laptop: `bench_effects.gd -- firelook 1920x1080`
  and `firelook 1920x1080 30 fsr`, against 4c76ee4, and 4x crops of both. The look of threejs-fire-pro (finer tongues, glowing
  wood) is not begun.
  The four faults in `all`, cloud batch 63, rest (self-test `allfaults`: the scene of `all` at 960x540, one still moment, against
  dad51b8). **Confetti:** the campfire's lamps were so strong that each flash went past white on every channel, and each was as
  bright as the brightest. A lamp's flashes now keep its colour, squeezed softly by the brightest channel to at most 1
  (`wl_keep_hue`), and every flash, of the sun too, is weighted by how often the small waves have the slope it needs, so that flashes
  far from the middle of the path are dim as well as rare; lamps with `light_specular` 0 (the fire's shadow lamp) give none. White
  pixels on the pond 230 to 64. **Blue rim:** along the box's sides the surface's slope is mostly the box's edge; reflected with it,
  the light came at a grazing angle, nearly wholly mirrored, and the mirror was looked up below the ground, where it sees only the
  sky. Within three cells of the sides the reflection takes the level. Pixels of the pond in the sky's colour (magenta in the test)
  3,083 to 21. **Blob in the glass:** the glass drew every lamp, the shadow lamp too, as a round disc. Now only lamps with a highlight,
  each as a tongue, round at its foot and narrowing upwards (`lamp_width` 0.05, `lamp_height` 0.3 radians); the largest bright patch
  1.1 to 8.2 times taller than wide; the shine test still holds (no blinding white, glow 3,435 pixels). **Stripes in the water:** the
  bottom's bright lines are worked out from the grid's surface, which bends only at the edges of its cells, so they ran along the
  rows and columns of the grid, longest under the low sun. The level is now the mean of four places half a cell apart
  (`wl_level_soft`, and the same in the light map's `lv`), read from the map of levels, one look instead of one for each layer.
  Long lines down the screen, the bottom's lines alone: 0.22 to 0.069 (plain water 0.04); the lines are calmer, not gone. Time on
  lavapipe, `bench_effects.gd -- all 640x360 5`, six turns each by turns (4 CPU cores): 408 ms before, 407 after, the same draw
  calls. On the laptop: `bench_effects.gd -- all 1920x1080` and `water 1920x1080`, against dad51b8. Pictures (1920x1080, lavapipe):
  `docs/pictures/batch63_four_faults_old_new.png` (2x crops of each fault, before and after), `batch63_all_old_new.png`. The sun's own
  flashes stay white: the sun is white. Lamps count their `light_specular` as Godot does (1 at the default 0.5).
- **Shadows of the pieces of glass, a switch (SAI, 29 December).** `FastBreakable3D.piece_shadows`, on: the pieces cast shadows as
  before; off: none, from any light, so the campfire does not draw its shadow again for every falling piece. `all_effects.gd`:
  `fx.glass_shadows`; `bench_effects.gd -- firein` has the case "glass shadows". The commit before (fe1cde7) against this one,
  lavapipe, 4 CPU cores, 640x360, medians of two turns, draw calls / frame ms: `all` 179 / 360 before, 178 / 341 now with the
  shadows on; with them off 131 / 323. On the laptop, against fe1cde7: `bench_effects.gd -- firein 1920x1080`, the lines "all"
  and "all but fire glass shadows".
- **A material drawn by a small neural network, cloud batch 72.** `studio/tools/neural_material`: `make_shader.py` writes the Godot
  shader with the weights as constants (no NVIDIA feature), now with `tiles` and `--raw`, which draws the network's own numbers
  unshaded (`show` 0 colour, 1 normal, 2 roughness). `random_net.py` makes a material of the same shape as `train.py`'s with random
  weights and smooth noise in the grids, since the cloud machine has no torch. `tests.test_neural_material`: the shader and
  `decode.py` differ by at most 2 of 255 (self-test part `neural DIR`; on lavapipe the largest difference was 2, the mean 0.15).
  `bench_effects.gd -- neural`: a wall with that made-up material (`scenes/neural_wall`, 312 KB), once with ordinary maps baked from
  the network at 1024x1024 with mipmaps, once drawn by the network; near (straight on, 4 times across) and far (tilted away like a
  floor, 24 times across). Lavapipe, 4 CPU cores, 640x360, medians of three turns, whole frame: near 17.4 ms with maps, 24.2 with
  the network; far 15.9 and 19.7. The laptop measured 28 December at 1920x1080: 9.5 ms against 4.0. **Far away:** the network's
  grids have no mipmaps, and its sin and cos inputs run at the fine grid's own frequency, so once a cell of the fine grid is smaller
  than a pixel the inputs are read too sparsely: moire and shimmer where the maps are smooth (`docs/pictures/neural_wall_maps_network_batch72.png`,
  top near, bottom far, left maps, right network). Not tried yet, cheapest first: fade the sin and cos inputs out with `fwidth(uv)`
  (they only carry the finest detail); mipmaps on the grids (the network is not linear, but neighbouring cells hold similar numbers);
  beyond a set distance a small ordinary map baked from the network (64x64, 48 KB). Whether the network stays is open: it needs a
  real material trained on the T4 (`train.py`), then the laptop's timing against ordinary maps of the same look, and against ordinary
  maps shrunk to the same number of bytes. On the laptop: `bench_effects.gd -- neural 1920x1080`, with `neural_wall` beside it.
- **Everything on in 16.7 ms, cloud batch 83 (SAI, 31 December).** The laptop measured on 30 December (d7a9979 against 98a2939):
  `all` 35.3 to 38.3 ms, `all none` 5.0 to 6.5, water from above with all on 14.9 to 16.9; in company fire 14, water 12, the character 7,
  reflections 4. Done, each with its own switch: **water**, `FastWater3D.soft_level_map`, on: the bottom's bright lines read the level
  evened out over a cell (batch 63) from a map that `fast/water_map.comp` (op SOFT) makes once a frame on the grid of the cells' edges and
  middles, (2n + 1) places a side, one look in place of four; the mean of four bilinear looks half a cell apart is bilinear between
  those places, so the numbers are the same (18 fewer looks for each pixel with lines). Same
  moment, self-test `savings` (the scene of `all`, 480x270): brightness 0.000 of 255 on average, 0.7 at most. **Fire**, both off
  because they can be seen: `FastFire3D.hard_shadow`, the shadow lamp with `light_size` 0, a filtered hard edge in place of the soft
  shadow that searches round every pixel it lights (0.06 of 255 on average, 19 at most); `FastFire3D.highlight_lamps` (4; 2 or 0), how
  many of the four highlight lamps are lit, each of which lights every pixel within 6 m, the whole scene; the lit ones share the light
  of the others and with 0 the main lamp takes it, so the scene keeps its light; the tall highlight in the glass and the ball gets
  shorter with 2 and goes with 0 (0.73 and 3.1 of 255 on average). Neither changes draw calls or triangles: Godot's Forward+ sorts
  lamps into clusters, so their cost is in the pixels. **FSR from half size in `all`:** `bench_effects.gd -- all` and `few` now
  measure "all fsr" in each turn, and the new `allsave` measures it with and without the seen savings. Lavapipe cannot say what it
  gives: there it is limited by the hair's 660,000 triangles and the solvers. A guess from the laptop's own campfire (14.3 to 8.5 ms):
  the parts that go with the pixels shrink to a quarter (the lamps, the flame, the water's picture, the mirror), the hair's triangles,
  the solvers and the shadow maps do not, so `all` would come to about 20 ms, not 16.7. Only the laptop can say. Tried and dropped:
  a box fitted round the gas (the fire's grid read back after each step): the campfire's soot spreads over the whole box (29,036 of
  65,536 cells over 0.004, the drawing's own limit, from wall to wall), so the box covered 0.186 of the picture before and after;
  half the pressure's passes in the water (`rounds` 20 for 40): no gain on lavapipe, 346 against 343 ms. Lavapipe, 4 CPU cores
  (Intel Xeon, 2.3 GHz), 640x360, `bench_effects.gd -- allsave 640x360 5`, medians of three turns, frame / draw ms, draw calls,
  thousands of triangles: all 343 / 206, 177, 709; water four looks 348 / 205; hard shadow 336 / 200; two highlights 360 / 211; no
  highlights 356 / 209; both 370 / 222; fsr 339 / 197; but water simulation 289 / 217; but water light 331 / 197; all within the
  machine's drift of about 8 %, as expected where the savings are in a GPU's pixels. What lavapipe does show: the water's computing
  is about 55 ms of its 343, the same size as its drawing. On the laptop, at 1920x1080 on cloud-plugin:
  `bench_effects.gd -- allsave 1920x1080` (every line of this batch, the new commit only), and `all 1920x1080` on this commit and on
  d7a9979, in the order new, old, old, new. The lines "all but water simulation" and "but water light" split the water's 12 ms into its
  computing and its light, for the next batch. Pictures (960x540, lavapipe), in video-lab-pictures `cloud-plugin/batch83/`:
  `batch83_water_one_look_old_new.png`, `batch83_hard_shadow_old_new.png` and `batch83_hard_shadow_2x_crop.png`,
  `batch83_highlight_lamps_4_2_0.png` (with 2x crops of the glass and the ball), `batch83_all_four_frames.png`.

### Measured on the laptop, 28 December (cloud batches 49 to 59, 98a2939)

AMD Radeon integrated GPU, 1920x1080, whole frame, medians. Self-test: 57 of 57.

| Scene | ms | Target |
|---|---|---|
| All effects | 41.5 | 16.7 |
| A few (character, fire, water) | 37.6 | 8.3 |
| The same scene with none of them | 9.1 | |
| Water from above, all on: 27 December / now / with split shaders (tried) | 39.9 / 22.0 / 17.5 | |
| Water from above, all off: 27 December / now / split | 12.2 / 15.1 / 13.0 | |
| Fire, plain / campfire | 7.4 / 12.3 | |

Each effect's share of `all`: water 15.4, fire 13.9, reflections 4.3 (limit 2), character 2.3, breaking glass nothing. Neither target is reached.

### When it counts as reached

1. **Integrated GPU, 1080p, 60 for everything (the user's target, 2026-12-27):** all effects together in one scene (character with hair and cloth, fire,
   water with all its light, reflections, breaking glass) within 16.7 ms.
2. **Integrated GPU, 1080p, 120 for a few effects at the same time:** two or three effects in one scene within 8.3 ms.
3. **lavapipe, 30:** one effect within 33 ms at the size batch 50 finds possible: 640x360, scaled up.
4. **Almost the same quality:** still and moving pictures beside the slow version at full quality. No flicker, crawling or ghost trails. The user judges.
5. **The anime look** meets 1 to 4 too, with steady lines and tones.

### Push-back, so that the goal stays honest

- **What the targets leave for the effects:** the almost empty scene takes 4.3 ms, so all effects together get about 12 ms (60), and two or three get about
  4 ms (120). Fire alone takes 3.7 ms of that now, and water with everything on takes 35 ms. 120 with everything on is not a target.
- **30 at 1080p on lavapipe is unlikely.** It is the CPU, and Godot's own drawing comes first. Measure an empty scene at several sizes, then set the size.
  A smaller inner picture scaled up is allowed; it must be said beside every figure.
- **Lower quality settings are not the solution.** They exist already. A saving counts at the same look.
- **New is not a value in itself.** A known method that nobody has put into Godot counts. Every idea is measured against the present way; if it loses, write
  down the numbers and drop it.
- **Films do not need any of this.** A film is written frame by frame at full quality. The fast ways must never make its picture worse.
- Speed for the integrated GPU is measured on the user's laptop only. The cloud machine measures lavapipe, and writes its number of CPU cores beside it.

### Ideas to try, cheapest first (none is tested)

- **Draw fog-like things small:** march fire, smoke and light shafts at half or quarter size, then scale up along the edges of the depth picture.
- **Spread over time:** a few steps a frame, moved along with the gas's own speed and blended. Danger: ghost trails.
- **Skip empty space:** a coarse grid of "is anything here", or a box that closes around the flame, so rays start at the fire.
- **Light shafts from one map:** work the light through the waves out once a frame into a small texture, instead of for every step of every pixel.
- **Stars as points:** find the few bright places once and draw small sprites there, instead of searching around every pixel.
- **Simulate less often:** gas and water at 20 to 30 steps a second, with the picture between two steps moved along the speed.
- **Record and replay:** play a recorded fire far away or on lavapipe.
- **Anime look:** tones and ink in one pass over the picture instead of a second drawing of the hair.

### Reflections (user, 2026-12-27)

Wanted: reflections in smooth glass, smooth metal, and water (at the right angles, or by a switch that makes it a mirror).

| # | Surface | Now | What is wanted |
|---|---|---|---|
| M1 | Smooth metal | batch 58: `Shine.metal` and `Shine.room`, a probe drawn once that follows the fire (before: the ball black with one highlight) | a preset: a probe for the room, SSR on top where it pays, and the fire visible in it |
| M2 | Smooth glass | batch 58: `Shine.glass`, Fresnel, the fire as a soft glow | the same reflections, stronger at a flat angle, together with what is seen through it |
| M3 | Water by angle | batch 57: `reflect_scene`, the real scene from a mirrored camera at a quarter of the pixels (before: one flat sky colour and the sun's spot) | it mirrors the real scene: shore, character, fire |
| M4 | Water as a mirror | batch 57: `mirror`, broken up by the slope of the waves | a switch `mirror`: still water that shows the scene like a mirror, and breaks the picture up as waves come |

- To check first: Godot's SSR reads only what is on the screen, and is expected not to work on see-through or unshaded materials, which our water and fire are.
  A flat mirror (a second camera below the surface) shows everything, but draws the scene twice. Ideas: a quarter-size second picture with few objects in it,
  every second frame; the screen's own picture first, and the second picture only where that has nothing.
- Fire and smoke have to appear in the reflections too.
- Budget on the integrated GPU at 1080p: at most 2 ms for all reflections in a scene.

### Fire that looks real (user, 2026-12-27: "like an image comp instead of real fire")

| # | Fault | What is wanted | State |
|---|---|---|---|
| F1 | One smooth column like a gas jet | separate tongues that break off | `campfire`, batch 52 |
| F2 | Tips stay yellow | white-yellow core, deep red tips | `campfire`, batch 52 |
| F3 | Lamp without shadow, a dot in shiny things | shadows; a highlight shaped like the flame | `campfire`, batch 52: shadows; four lamps up the flame, the highlight a tall blob, not yet a sharp tongue |
| F4 | The air does not bend | heat haze over and around the flame | `heat_haze`, batch 53 |
| F5 | The lamp flickers on two sine waves in one place | strength, place and colour from the heat in the grid | `campfire`, batch 52 |
| F6 | Logs are cold | glowing cracks, char, embers that rise | `logs_look()`, `embers`, batch 54 |
| F7 | The flame has no body | glowing soot also hides what is behind it: bright thin sheets | `glowing_body`, batch 53 |
| F8 | Frozen, soft detail | motion blur, finer edges without a finer grid | blur: `motion_blur`, batch 53; finer edges open |
| F9 | A fire added after some drawn frames is invisible, thousands of errors | it burns at once | cause known, batch 49 |

Prototype: `scenes/campfire_prototype.diff` (against `godot_addon`), picture scene `scenes/campfire_still.gd`. Light in a wood fire comes mostly from hot soot.

## The wishes and how far they are

| Wish from the list | State in 1.3.0 | What is missing |
|---|---|---|
| **1. Smoke, fire, explosions** | first version: `FastFire3D` | cells only where there is gas (sparse grid); fire that sets things alight, pushes bodies or chars them; light from more than one lamp |
| **1. Fluids** | first version: `FastWater3D`, in a box | foam, spray and bubbles; a smoother surface; an open sea; wetting cloth, fur and skin; mixing with fire (steam) |
| **2. Destruction, debris** | first version: `FastBreakable3D`, rigid pieces | bending before it breaks (wood, steel); splinters along the grain; dust and small debris; cracks that grow; meshes that are not convex |
| **3. Flesh, muscles, skin** | first version, not released: `FastFlesh3D` (dents, bulges, swinging, tight clothes) | muscles; skin that slides over them; a true volume; comparison with spring bones; quality slider |
| **3. Cutting and slicing** | **not begun** | cutting a soft body, new faces inside, jelly and fruit |
| **4. Light in materials** | **mostly in Godot already**, see below; presets not begun, apart from small things: water bends and dims what is behind it, smoke shades itself, fire lights its surroundings with one lamp | light under the skin, glass with colours split, reflections, light bouncing between surfaces, light shafts in smoke |
| **5. Cloth, hair** | there since 1.0 to 1.2, layers twice as fast in 1.3 | tearing; the faults in the handover |
| **5. Ropes and accessories** | **not begun** as a node | ropes, straps, belts, chains, jewellery that hangs on a character |
| **Everything together on an integrated GPU** | scene `all`: cloth, fur, fire, water and breaking glass in 5.3 ms a frame, worst just under 10 | the same with a character in it, and on an Intel GPU |

### Flesh, in the words of the list

Cheeks that give when touched; belly and muscles that deform; skin that slides over muscles; flesh that reacts to collisions; clothing that
presses into the body; soft tissue that works together with bones and joints. The list calls this probably the most important category for
characters. It also notes that moving right is not enough: skin that looks real needs its own way of drawing.

### Ways to save work, from the list

| Way | Used in 1.3.0 |
|---|---|
| lower resolution of the simulation | yes: `cells` |
| 16-bit numbers | yes: speeds, gas and the drawn water are stored as half floats |
| fewer steps where it does not matter | partly: `rate` of the fire. Nothing slows down by distance yet |
| sparse grids | no |
| a network in place of a full simulation | only in the older tinyNeDO nodes, too slow for a game on the integrated GPU |
| drawing at a lower resolution and collecting over several frames | no |

## What the user answered on 2026-12-24

The user said to record these answers and not to start work yet. Later the same day they let the work begin, see "The order from here".

1. **Quality: a slider.** The plugin has to run on a simulated GPU (Mesa's lavapipe, a Vulkan driver that computes on the CPU; the user wrote
   "llampapipe") and on weak GPUs, and at a higher quality where there is headroom.
2. **Next is flesh.**
3. **1.3.0 gets a tag and a release** in the public repository, and the README is updated for it. Done; 1.4.0 followed the same day.

**Answer 1 is built** (after 1.4.0, not released yet): the project setting `tinynedo/quality` from 0.1 to 2, where 1 is what the nodes say, a
`quality` on every node for its own value, and `tinynedo/quality_automatic`, which goes down when the GPU is too slow and up again when there is
room, never while a film is written. `FastQuality` in `quality.gd` holds the rules. All plugin tests pass on lavapipe. What each step costs and how it
looks is in the README, section "Quality". On lavapipe the aim was right pictures only; since 2026-12-27 it is also speed, see "The long-term goal".

## What Godot 4.8 and other addons have already

Looked up on 2026-12-24, so that nothing is built twice: the class reference of 4.8, the release page of 4.8, GitHub and the asset library. Of the
addons only the READMEs or listings were read, none was run. "Nothing found" is not proof that there is nothing.

| Wish | In Godot 4.8 | Addons | So |
|---|---|---|---|
| Flesh | `SpringBoneSimulator3D` swings whole bones; `SoftBody3D` is a shell of its own. Neither dents the skin of a character | wigglebone, godot-jigglebones (both MIT): bones that swing | **build it**, for contact and dents. Use spring bones for plain wobble and for far away characters |
| Light under the skin | **there**: `subsurf_scatter_*` with a skin mode and transmittance | | **do not build**, make presets and measure them |
| Glass, light bouncing, reflections, light shafts | **there**: refraction, SDFGI, VoxelGI, `LightmapGI`, SSIL, SSR, volumetric fog. Nothing found that splits colours in glass | | **do not build**, presets |
| Path tracing | only the low level: `RenderingDevice` can trace rays, if the GPU can. **The user's AMD GPU cannot** (`SUPPORTS_RAYTRACING_PIPELINE` and `SUPPORTS_RAY_QUERY` are false) | NVIDIA's fork https://github.com/NVIDIA-RTX/godot (MIT), a whole engine and not an addon; the user wants no forks | **drop it** |
| Fire, smoke | particles; `FogVolume` draws fog, but nothing moves it like gas | nothing found | right to build: `FastFire3D` |
| Splashing water | nothing | deni10000/Godot-3D-SPH-Fluid-Simulation, no licence shown on GitHub | right to build: `FastWater3D` |
| Open sea | nothing | several, for example itxtoledo/tidewater-godot and Ocean3D-Org/ocean3d-lite (both MIT) | **do not build**, use one |
| Breaking | nothing; CSG can cut, but its reference says it is for prototypes | robertvaradan/voronoishatter (MIT) cuts meshes into Voronoi pieces and makes rigid bodies of them; seadaemon/Destronoi (MIT) is older | the cutting in `FastBreakable3D` **overlaps with them**: this was not checked before it was built. What their READMEs do not describe is bonds that give way to a blow. For meshes that are not convex, take pieces from voronoishatter and do not write that part |
| Cutting | CSG, as above | PiCode9560/Godot-4-Concave-Mesh-Slicer (MIT) for rigid meshes; nothing found for soft bodies | build only the soft part, and late |
| Ropes, straps | nothing for ropes; spring bones for things that hang on a character | Tshmofen/verlet-rope-4 (MIT), needs the .NET build of Godot, which is not the one used here | small node on the solver that is there, or spring bones |
| Cloth on layers, fur | `SoftBody3D` (Jolt) for simple cloth, which is faster than this plugin for one sheet | | keep the plugin for layers, contact and fur |
| Quality slider | render scale and settings for its own effects; it does not know the grids of this plugin | | **build it**, and let it leave Godot's own settings alone |

## Godot's own nodes against the plugin

Asked for by the user on 2026-12-24, to know that the plugin does not rely on poor performers. Scene `versus.gd`, Godot left and plugin right.
Whole frames in ms on the AMD integrated GPU, 1280×720, median of three rounds:

| Task | Empty scene | Godot's own | Plugin | What the pictures and checks show |
|---|---|---|---|---|
| Two sheets on a ball, 2,304 points each | 0.72 | **1.05** | 4.57 | Godot's sheets pass through each other at 90 of 240 points looked at, the plugin's at 0 of 330 |
| Hair on a moving head | 0.76 | **1.85** (200 cards on spring bones) | 5.9 (8,000 strands) | none of Godot's points in the head, the plugin's at most 1 mm. Before the hair was rewritten, Godot's cards looked better; see "The wide hair test" |
| Fire with a ball moving through it | 0.81 | **1.35** (350 particles) | 2.02 | the plugin's flame parts at the ball and closes above it; Godot's reads as puffs, but looks good from afar |
| Water that breaks loose, with a cork | 0.82 | 2.80 (8,000 particles) | **2.52** | Godot's drops end in one layer 0.07 m high and the cork lies on the ground; the plugin's level is 0.33 m (0.32 expected) and the cork floats |
| A ball through a window pane | 0.81 | 0.86 (cut beforehand) | 0.87 (30 pieces) | Godot's whole pane falls into squares at once and does not slow the ball; the plugin's breaks where it is hit and slows it |

What follows from it (a suggestion):

- **Hair:** the plugin costs three times as much and looks worse in this scene. Use cards on spring bones for hair on a head until the strands
  are lit and hang better. The plugin's place is fur and contact.
- **Cloth:** one sheet, or sheets that do not touch: `SoftBody3D`. Layers: the plugin.
- **Fire:** particles for small or far fires, the plugin where something moves through the flame.
- **Water, breaking:** the plugin costs the same and does more.
- Flesh has to be compared with spring bones in the same way when it is built.

### The wide hair test

Asked for by the user on 2026-12-24, done the same day. Scene `hair.gd`: eight styles (long, wavy, curly, afro, short, tail, pigtails, beard) in five
surroundings (air, wind, water, honey, wet after a bath), several layers and many hairs on each root, on both sides.

- **Look:** the plugin is better in all eight now, judged by a session from the pictures, not by the user. Godot's cards were made by the test; an artist's would look better.
- **Cost:** Godot is 1.7 to 4.3 times as fast (2.3 to 5.6 ms against 4.6 to 13.1 for a whole frame).
- **Liquids:** spring bones know none, so they were set by hand for each. The plugin takes them from `FluidArea3D`.
- **So:** the plugin's hair for whoever is near the camera, Godot's spring bones for those far away or many. The quality slider can make that choice.

**Fewer leading hairs?** The user asked whether one hair for each direction could be led by the neural network while the others follow. Others follow already:
1,100 strands are computed and 14 hairs drawn around each. With the same 15,400 drawn hairs (long hair, whole frame, the solving alone in brackets):
1,100 strands 9.2 ms (0.90), 275 strands 8.6 ms (0.51), 70 strands 9.4 ms (0.49), 8 strands 15.4 ms (0.49). 275 look nearly the same, 70 fall into the
face, 8 stand off the head like a helmet. Drawing costs most, not solving, so a network could save 0.9 ms at best, and tinyNeDO takes 0.3 s for 500
strands on an integrated GPU. For the quality slider: about 275 strands as a middle step, and fewer drawn hairs below that.

**Light in skin** (asked by the user on 2026-12-24): Godot has it, so nothing is built. `StandardMaterial3D` with `subsurf_scatter_enabled` and
`subsurf_scatter_skin_mode` softens and reddens the edges of shadows; `subsurf_scatter_transmittance_enabled` lets light through thin parts, seen in
fingers. Both work on the bent skin of `FastFlesh3D`. A body close to the camera at 960x720 on the AMD integrated GPU: 0.97 ms without, 2.15 ms with
scattering, 2.19 ms with both. Forward+ only. In the Mobile renderer of 4.8 scattering is ignored, and **transmittance breaks the material**: Godot's own
shader does not compile, and the skin is drawn white. So a character for more than one renderer must switch transmittance off outside Forward+.

**The character build comes first, over the whole taxonomy** (user, 2026-12-24). The user's list of 24 kinds of characters, 12 of props and 22 places is
in `docs/CONCEPT_ART_TAXONOMY.md`, with how far each kind of character is and what the plugin adds to it. Whatever is built here has to fit that range, not
only people: fur, wings, tails, slimes, spirits. The shared goal of this round is one new adult, from pictures to a filmed Godot scene with moving hair,
soft skin and one real garment.

**What the new adult has to be able to do** (user, 2026-12-25): talk, blink, clasp the hands, move the fingers and the toes, put on shoes and take
them off, "etc". So it needs a jaw and mouth shapes, eyelids over eyes of their own, a bone chain for each finger and toe, bare feet under shoes that
are pieces of their own, and hands that touch without going through each other.

**No photogrammetry** (user, 2026-12-24: not now and not in the foreseeable future). COLMAP 4.2.1 with default settings placed none of the pictures of three
character sheets, and of a rendered model none of 8 views but all of 36.

**Skin that glows with a light behind it** (asked by the user on 2026-12-24 with a photo of fingers held before a lamp: red, bright at the edges, dark
where they are thick). **Step 1 is built**, `FastSkin3D`: Godot's own transmittance, set up so that it works. The first test had looked weak because the
depth was too small, and Godot's default transmittance bias is too much for a finger. Limits: Forward+ only, no spot light, a fine sun shadow.
Step 2, not needed for that picture any more: thickness worked out once for each character. It would bring the glow to the Mobile renderer and to spot lights.

Looked up on 2026-12-24 for it:

| Source | Licence | What it is | Use |
|---|---|---|---|
| https://lab.compute.dtu.dk/thtg/NeuPreSS (paper: Computer Graphics Forum 43/7, 2024) | no code there | a small neural network for light in skin, wax and the like. The repository says "Code to be released soon". One network is trained for each object, for light from far away only | none now; look again if the code appears |
| https://threejs.org/examples/webgpu_materials_sss.html | MIT (three.js) | no neural network: a cheap formula and a picture of the thickness | the idea, for step 2 |
| https://github.com/maddiehuang/webgl-subsurface-scattering | none | an approximation in WebGL, with a hand | look at it only, copy nothing |

**A painted model that dresses itself** (asked by the user on 2026-12-24, who put it after the quality slider; clothes: built 2026-12-25, `FastOutfit3D`; hair: not begun, waits for the hair piece from sheet3d): the skin, clothes and hair of a
character that is one painted shell are to be replaced by `FastFlesh3D`, cloth and `FastHair3D`, in the colours of the paint. `studio/tools/layers.py`
splits such a model into body, clothes and hair already (`studio/LAYERS.md`): by itself if there is a second set of pictures in a grey suit and
bald, otherwise the parts are marked by hand and the clothes stay painted on the body. Split clothes have
far too many triangles to be computed (119,000 on the cyclops), so `studio/tools/garment_sheet.py` makes one light layer of each, `sheet_NAME`, and
`FastOutfit3D` puts those on as cloth, takes them off and puts them on again. Missing: the same for hair, with its colour taken from the paint, and a
character that has a real body under its clothes.

## What is missing beside the wishes

Found by the session on 2026-12-24 by searching the plugin's code; the user asked for it but has not decided on it.

1. **Save a simulation and play it back.** Done in 1.4.0: `FastReplay3D`. Not tried yet on a computer without a GPU.
2. **Rest what the camera does not see**, and compute less for what is far away. Nothing in the plugin does it.
3. **Light on hair.** Done in 1.4.0, with shadows as an option.
4. **A comic look** for fire, water and hair. The plugin has none.
5. **One wind for everything.** Fire and soft bodies each have a wind setting of their own.
6. **Snow, footprints, grass: do not build.** kirbycope/snow-deformation (MIT, for 4.8) and javimosch/opengrass (MIT, experimental) exist; only their
   READMEs were read.

## Neural networks in the light projects

The user remembered this rightly. From the READMEs, no code was run. None replaces path tracing: they clean, enlarge or help a traced picture.
MuTracer and Rayzee clean the noise with Intel's Open Image Denoise; Rayzee also enlarges with Real-ESRGAN. J-ZG/path-tracer has small networks
for materials (35,336 numbers). pmndrs/pathtracer studies a small network that learns the light while it renders; its own table calls the
timings "NOT a result". For webgpu-path-tracer the README names none. Path tracing itself is not required (user, 2026-12-24).

## A character in separate parts (user, 2026-12-25)

The user showed a concept sheet with every layer of clothes, prop and material drawn by itself, and wants a character to come apart in the same way: base body, skin, eyes, hair,
hands, toes, clothes, belt and so on. Such a sheet is the source of the design. For building, each part is drawn alone from front, back and side, in the camera of the base body.

| Part | How it is kept |
|---|---|
| Base body with skin, hands and toes | one mesh, so that it does not crack at the wrists; close-up pictures for hands and feet |
| Eyes, teeth, tongue | meshes of their own |
| Hair | a piece of its own on a bald head, then strands |
| Each layer of clothes | `clothes_NAME` and `sheet_NAME`, on and off |
| Belt, straps, shoes, jewellery | solid `clothes_NAME`, on and off |
| Bag, weapon, book | props on a bone |
| Swatches of cloth | roughness, weight and stiffness of that garment |
| Expressions | shapes of the face for talking and blinking, as shape keys in the GLB with their names |

Where each part comes from is in `CHARACTER_REQUIREMENTS.md`: faces of realistic humans from Google's GNM Head, cartoons, animals and the cyclops from
sheet3d's carved head. That shape keys work with the plugin was measured, see "Shape keys of a face" in the handover.

First proof: the cyclops, see the handover.

## Ideas from Charakuru, checked for us (user, 2026-12-25)

The user wants to borrow the ideas of Charakuru (see "Characters" under the sources), not the kit: its licence forbids copying its parts, so nothing here is copied from it and everything has to be
written by ourselves. Checked against our own prompts, documents and code, not by an experiment. The sheet3d session answered on 2026-12-25 and agrees with the
table; its own order of work is set by SAI.

| | Idea | Fits us? | Who |
|---|---|---|---|
| **C1** | Head and body are drawn apart, each filling its picture, and joined at the neck | **Yes, for cartoons, animals and the cyclops.** The builder does not read the face close-ups today, so a face gets only the few pixels it has in the full-body picture. Realistic people get GNM's head instead | sheet3d, not started; it asks SAI where it fits |
| **C2** | After the model is split, each part is painted from its own front and back picture, without moving a point | **Yes.** It is the step after what the cyclops' garments do already, and would mend painted parts that no picture showed, such as his trousers | plugin session for clothes, sheet3d for body and head |
| **C3** | Every loose part is written down as "swings" or "fixed, because ..." | **Yes, small.** `swing.py` lists only what swings, so a forgotten part looks the same as one that is meant to be still. Belongs into the checker for character files | plugin session |
| **C4** | The user marks a fault on a picture, and only that picture or part is made again | **Yes, later.** Belongs to the review desk, see `ASSET_EDITOR_PLAN.md` | sheet3d, later, with the editor |
| **C5** | Fingers get their weights apart from the body, blended at the wrist | **Only for models that a generator made.** Our own hands are pieces with their own finger bones | later |
| **C6** | A clean mesh of quads | **For models that a generator made: a free tool works**, see S1 below (2026-12-25). Not for our own builds: cloth uses the sheets of `garment_sheet.py`, not the model's own mesh. Look at it again if a face folds badly | nobody |
| **C7** | The same pose in every view, a neutral face, a gap between the feet | **We have the same pose and the gap.** Their T pose is not for us: our prompts and sheet3d use an A-pose, arms 40 degrees out | done |

Done when:

- **C1:** the cyclops built with and without head pictures, side by side from front, side and at an angle: the face is clearly better, and no step or change of colour shows at the neck.
- **C2:** a garment painted this way has no smeared or invented part from any side, and its points are exactly where they were.
- **C3:** the checker names every loose part that is in neither list. A test file with one forgotten part fails.
- **C4:** one marked garment is made again, and all other files keep their checksums.

Proposed order: C3 with the checker, C2 with the tool for clothes, C1 when SAI gives it a place in sheet3d's order, C4 with the editor.

## Spellcast3D, looked at for us (user, 2026-12-25)

https://github.com/IgorAherne/Spellcast3d, version 1.1.4, commit `5b2e910`. A program for one's own PC that goes from a picture to a 3D model, a clean mesh and baked textures, many
objects at once. It solves the part of our work between "a generator made a shape" and "the shape can be used". It has no bones, no clothes, no hair and no animation. Its own code is
**AGPL-3.0**: we may run it beside video-lab, but copy nothing from it. The parts below have licences of their own.

**What was run here:** its steps for the processor, in an environment of their own on D: (`repo-tests/spellcast_test`; the script is `retopo_bake.py` there). The whole program needs an NVIDIA
card, which this PC does not have; its picture-to-3D step ran on a T4 on 26 December 2026 (`spellcast.sh` and `spellcast_t4.py` on the branch `gen3d-t4-tests`): see S2.

| Model | Triangles before | After | Time | Distance to the true doctor, half / 90 % of the surface |
|---|---|---|---|---|
| The true doctor (CC0, Mesh2Motion), textured | 922 | 11,896; 9 of 10 faces were quads before they were cut into triangles | 18 s | not measured, his arms are in another pose |
| Doctor by TRELLIS, 8 pictures | 195,362 | 8,134 | 22 s | 6.1 / 17.7 mm; 6.6 / 19.9 before |
| Doctor by TripoSG | 504,702 | 7,708 | 23 s | 8.6 / 25.4 mm; 9.6 / 32.4 before |

The baked colours of the true doctor look like the original. Faults seen: thin sheets break. The back of his coat is missing between the legs, and the two generated doctors have 8 and 19 holes at the
coat. Colours that are stored in the points of a mesh, as in our TRELLIS files, are not read, so that doctor came out white. No edge loops at elbows and knees are made on purpose; how such a mesh
bends was not tested.
Its own tests of the baker, run here: 348 passed, 11 skipped, 2 failed. Both failures are the same sphere; the one looked at misses the limit by 4 of 11,150 points of colour at the edge of a patch.

| | Idea | Fits us? | Who |
|---|---|---|---|
| **S1** | Clean mesh of quads, new texture layout, then bake colour and fine shape onto it | **Yes, for models from a generator.** Instant Meshes (BSD-3-Clause) and xatlas (MIT) may be built in; the baker is AGPL, so ours has to be written or Blender's used. This answers C6 | open |
| **S2** | One 3D model from front, left, back and right with Pixal3D (MIT code; it also loads parts that are not for commercial use, such as MoGe-2's weights, which guess the camera of a single picture) | **Measured: the best generator.** Half of the surface within 5.2 mm on average for the four CC0 people; TRELLIS with 8 pictures 6.3, Hunyuan3D-2mv 7.0, sheet3d's own builder 3.7. The run from four pictures does not load MoGe-2; DINOv3's licence has to be read before a commercial film. From one picture only it is poor (13.3 mm). Its "left" is the person's own left, as ours is | measured, not built in |
| **S3** | Repaint a finished model: several views drawn in one picture, so that their colours agree, then put back on the texture | **Yes, it is C2 with a better way to keep the views alike.** They use Qwen-Image 2.1 (research licence), we have Qwen-Image-Edit 2511 (Apache-2.0) | with C2 |
| **S4** | All objects go through one step before the next network is loaded | **Yes, small.** Our Colab scripts do it within a model already | done |
| **S5** | TriFlow makes a mesh like an artist's | **No**, non-commercial licence. LATO.2 (MIT) does the same and was not tried | nobody |

## The order from here

**Changed by the user on 2026-12-24, and work may start:** saving and replaying a simulation comes before flesh. Then a wide test of hair, Godot's
own against the plugin: several layers, more than one hair on one root, straight, curly, long, short, tied down, facial hair, and hair in
different fluids, judged by what it looks like in reality. Where Godot is better, its own way may be used. **Both are done.** While that ran, the user
added that wet cloth and hair turn darker and that this vanishes as they dry, and that wet hair clumps in a realistic way: done as well.

After that, 1 and 2 are the user's decision, the rest is a suggestion.

1. **Tag and release 1.3.0**: done, and 1.4.0 as well.
2. **Flesh.** Built, `FastFlesh3D`, and recorded by `FastReplay3D`. Compared with `SpringBoneSimulator3D` (scene `versus`, task `skin`): Godot's is cheaper and as good for swinging, but it cannot dent a skin. Points of the skinned mesh that are held softly to where the skeleton puts them, with the contacts that cloth already has. The
   plugin has the parts for it: skinned meshes that cloth lies on, soft bodies, contacts. Read NeDO-Web-Sim first. Test: a finger into a
   cheek, a belt around a belly, a landing after a jump, on the person of `dancer`.
3. **The quality slider.** Built, see answer 1 above. Open: every scene once on lavapipe.
   After it comes the painted model that dresses itself (user, 2026-12-24): clothes are built, hair is next.
4. **Presets for skin (see "Skin that glows"), glass, wax and jelly** from what Godot has, measured on the integrated GPU.
5. **Things that work together:** water wets cloth and fur, fire lights cloth and burns it, dust from what breaks.
6. Bending and splinters, ropes, cutting of soft bodies.

## The sources

Checked on GitHub on 2026-12-24: every repository exists, with this licence. "None" means that no licence was found, so nobody may copy from it.
**No code of any of them is in the plugin.** With MIT and Apache-2.0 code may be taken if the notice goes along with it; then `NOTICE` in the
plugin has to name it. AGPL-3.0 would put its terms on the whole plugin: read it for ideas at most, and take none of its code.

"Read" says what a session has really looked at. Where it says "no", the description is only what the list claims and nobody has checked it.

### Smoke, fire, water

| Repository | Licence | What it is good for | Read |
|---|---|---|---|
| https://github.com/dgreenheck/threejs-fire-pro | MIT | sparse grid in tiles of 16 cells, smoke, explosions, light in the volume. Says itself that large, fine effects can be too slow on integrated GPUs | README |
| https://github.com/Bercon/roquefort | **AGPL-3.0** | multigrid solver, up to 256³ cells | no |
| https://github.com/olliep24/firesim | none | fire and smoke in 128³ cells, Rust and wgpu | no |
| https://github.com/matsuoka-601/Splash | MIT | water with a smooth surface by a narrow-range filter: a candidate for a better look of `FastWater3D` | README |
| https://github.com/matsuoka-601/WebGPU-Ocean | MIT | water by MLS-MPM. Says about 100,000 drops on integrated GPUs, 300,000 on decent ones | README |
| https://github.com/pratikv/webgpu-ocean | MIT | the link in the list; it is a fork of the one above, so use that | no |
| https://github.com/AleksandrRogachev94/flowlab | MIT | smoke, with a slow and exact version on the CPU to check the fast one against | README |
| https://github.com/diluuuu10/fire3d-3 | none | fire with fuel, temperature and soot | no |
| https://github.com/apekshik/anywater | MIT | named by the user before, not checked by the list. One ocean in Three.js, Blender and Unreal; its shore is a simulation worked out beforehand, with foam that stays on the sand. A way to an open sea and a beach for films | README |

### Destruction

| Repository | Licence | What it is good for | Read |
|---|---|---|---|
| https://github.com/sh1ftmaker/tetrafract | none | wood that bends and splinters, glass, stone to dust, steel that stays bent. The best match of the list, but without a licence. Its README names the papers and the MIT project it builds on, which can be used: https://github.com/zalo/Tetrament | README |
| https://github.com/nemolize/fracture-sim | MIT | cracks in two dimensions only | no |

### Flesh and soft bodies

| Repository | Licence | What it is good for | Read |
|---|---|---|---|
| https://github.com/scottstts/NeDO-Web-Sim | Apache-2.0, its weights too | **the first one to read for flesh:** character surfaces that follow the skeleton and give way under tight clothes, straps and belts, soft bodies of tetrahedra | README |
| https://github.com/wrong-nebula/tinyNeDO | Apache-2.0; its weights have no licence of their own | the network in the plugin's older nodes, a copy is in `upstream/` | yes, in use |
| https://github.com/holtsetio/softbodies | MIT | soft bodies that collide, on the GPU | no |
| https://github.com/jojin1709/melon-jelly-webgpu | MIT | cutting a jelly, new inner faces, and how light goes through it | no |
| https://github.com/akeit0/softbody-cloth-three | MIT | soft bodies, cloth and ropes, own models | no |

### Light

| Repository | Licence | What it is good for | Read |
|---|---|---|---|
| https://github.com/pissang/mutracer | MIT | light under the skin, glass that splits colours, thin films, smoke, neural noise removal | README |
| https://github.com/pmndrs/pathtracer | MIT | path tracer with OpenPBR materials, study of a small network for light | README |
| https://github.com/daikiad/webgpu-path-tracer | none | path tracer with smoke | README |
| https://github.com/atul-mourya/rayzee-renderer | MIT | path tracer, neural noise removal and enlarging | README |
| https://github.com/J-ZG/path-tracer | MIT | path tracer in Rust and wgpu, neural materials | README |

### Cloth

| Repository | Licence | What it is good for | Read |
|---|---|---|---|
| https://github.com/ccincotti3/webgpu_cloth_simulator | none | cloth by XPBD with self-collision | no |
| https://github.com/jayHuggie/Cloth_Simulation_WebGPU | none | simple cloth of springs | no |
| https://github.com/txst54/wasm-cloth-sim | none | cloth, origami and rigid bodies | no |

### Characters

Checked on GitHub and Hugging Face on 2026-12-25. What was run and what was only read stands in the last column.

| Repository | Licence | What it is good for | Read |
|---|---|---|---|
| https://github.com/nanocle/Charakuru | **its own, not open source**: free to use below JPY 100 million of revenue or funding, what is made with it is free to use, but no part of the kit may go into another product | one picture to a VRM 1.0 avatar in anime style. Tripo Studio (a paid web service) makes, splits, textures and rigs the meshes, Blender scripts add weights, spring bones and 26 face shapes. Named by the user on 2026-12-25 | version 2.0.0: instructions and skills read, the app started, one character taken as far as the first request. No model made: that needs a Tripo account |
| https://github.com/IgorAherne/Spellcast3d | **AGPL-3.0**, its tools have licences of their own | picture to 3D, clean mesh, baked textures, for many objects at once. **A source of ideas and a program to compare with**, see "Spellcast3D, looked at for us" | mesh and bake tried here, picture to 3D not yet |
| https://github.com/IgorAherne/instant-meshes-py | BSD-3-Clause | clean mesh of quads in 2 to 3 seconds on the processor, with a Python interface; the fork Spellcast3D uses | tried |
| https://github.com/VAST-AI-Research/UniRig | MIT, its weights too | gives a finished mesh a skeleton and weights. The sheet3d session ran it on a T4 on 2026-12-25 (8.9 GB): worse than our joints on people (25 against 32 mm on average), better on the legs of animals. Its bones have no names. Numbers in `CONCEPT_ART_TAXONOMY.md` on `linux-validation` | tried |
| https://github.com/VAST-AI-Research/SkinTokens | MIT, its weights too | the successor of UniRig by the same makers, skeleton and weights in one step. Says 14 GB, which is tight on a T4 | model card |
| https://github.com/microsoft/TRELLIS | MIT | in video-lab already (`studio/gen3d`), and measured: further from the true shape than sheet3d on all four people | in use |
| https://github.com/microsoft/TRELLIS.2 | MIT; its picture network DINOv3 is under Meta's own licence, which SAI accepted | newer picture to 3D. Asks for 24 GB, but ran on a T4 here with 4.4 GB at 512 and 6.3 GB at 1024, see `studio/GEN3D.md` | tried |
| https://github.com/VAST-AI-Research/TripoSR | MIT | in video-lab as an option (`studio/gen3d`), one picture to 3D, no bones | in use |
| https://github.com/Tencent-Hunyuan/Hunyuan3D-2 | **its own, not open source**: not valid in the EU, the United Kingdom and South Korea, a limit of 1 million users, results may not improve other AI models | **not for us** | licence |
| https://github.com/SUDO-AI-3D/zero123plus | code Apache-2.0, **weights CC BY-NC 4.0** | **not for us**, no commercial use of the model. More views from one picture come from Qwen here | README |
| https://github.com/pengHTYX/Era3D | **AGPL-3.0** | **not for us**, same purpose | licence |
| https://github.com/zhan-xu/RigNet | GPL-3.0 | older than UniRig, for the same purpose: not needed | licence |
| https://github.com/saturday06/VRM-Addon-for-Blender | MIT in its repository | writes VRM files. Needed only if somebody wants our characters as VRM; Godot reads our GLB files | licence |
| https://github.com/shinshin86/mesh-avatar-studio | MIT, its sample character not | one picture to a talking **2D** figure, exports WebM. Not for 3D characters; perhaps for a flat narrator in a video | README |
| https://github.com/zeikar/iki | MIT | the same purpose, an alternative to Live2D; its figures turn about 30 degrees and no further | README |

The list's own order of what to look at first: tinyNeDO, NeDO-Web-Sim, Tetrafract, Fire Pro, Roquefort, webgpu-ocean, MuTracer, Melon Jelly,
Flowlab, softbodies.

### Published methods that 1.3.0 is written from

- Fire: Stam 1999, "Stable Fluids".
- Water: Harlow and Welch 1965 (speeds on the faces of the cells); Jiang and others 2015, "The Affine Particle-In-Cell Method".
- Breaking: Voronoi cells with bonds between them.
