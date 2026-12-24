# Films from code: what video-lab needs for them

SAI recorded two short films made with code and kept 18 example prompts for such films (outside git, never committed). This page
says, in our own words, what those films and prompts need, what video-lab has for each need today, what is missing, and the
smallest way to build it. It ends with the order in which to build the missing parts. Written 24 Dec 2026 on the cloud machine
(4 CPUs, 16 GB, no GPU).

## The two films, in one line each

- **Film 1 (about 80 s, about 10 shots, with sound):** a furry insect and a dog in a city meadow at low sun. Macro shots with very
  shallow focus that moves from one animal to the other, a camera that flies with the insect through thick grass, a pond with rings,
  slow rain with splash crowns, drops on a leaf, the dog shaking off water. No words; fur, backlit grass and focus carry it.
- **Film 2 (about 94 s, one move without a cut, no sound):** from a forested valley down through the trees to a leaf, into its cells,
  down to molecules and one atom, then back up in 20 s. A scale bar in the corner changes its unit as the camera goes down. Each scale
  has its own look, and the next one is always already visible in the middle of the picture.

## How the times were measured

Godot 4.8 on this machine, Movie Maker with a fixed frame rate, the software Vulkan driver (`llvmpipe`, Forward+) or software OpenGL
(Compatibility), seconds per frame from the difference between a 2-frame and a 10-frame run (start-up left out). The test scene: a
meadow of grass blades in one `MultiMesh`, wind in the vertex shader, light through the blades (`BACKLIGHT`), a low sun with shadows, a
procedural sky, at the height of a grass stalk.

| Scene | Seconds a frame |
|---|---|
| 50,000 blades, 960x540, Forward+ | 0.65 |
| 200,000 blades, 960x540, Forward+ | 1.26 |
| the same with depth of field | 1.41 |
| the same with depth of field and volumetric fog | 1.31 (the fog costs nothing measurable here) |
| 200,000 blades with depth of field, 1920x1080, Forward+ | 1.76 |
| 200,000 blades, 960x540, Compatibility | 0.99 (no volumetric fog, no screen-space reflections in this renderer) |

Start-up is 5 to 7 s. The same frame rendered by two runs was the same file byte for byte, in all three set-ups tried (Forward+, Forward+
with fog and depth of field, Compatibility). So Godot here keeps the rule "same time, same picture" by itself, as long as the scene
uses the frame number and seeded random only.

Godot 4.8 has no motion blur of its own (its camera and environment have depth of field only; checked in the class list on this machine).

## The table

"Where": **here** = this cloud machine on the processor; **Windows** = SAI's computer (no graphics card, the integrated Radeon);
**Colab** = a free T4 (`studio/tools/colab_godot` already runs Godot there). "Not measured" means just that.

| Need (where it comes from) | What video-lab has | What is missing | Smallest way | Where, time a frame |
|---|---|---|---|---|
| Thick grass and flowers that move in the wind and let light through (film 1; orchard and alley prompts) | Plants and trees from rootcause in the env step (`tools/script3d.py`, `tussock_grass`); a grass colour on the ground (`previz2godot/godot_addon/shot_look.gd`) | A dense field of single blades, wind, light through the blades, flowers among them, a camera inside it | A `meadow` node for Godot: blades and flower heads in a `MultiMesh`, seeded, wind as a function of time in the vertex shader, `BACKLIGHT` for the light through. Fewer blades far away | here 1.26 (540p) to 1.76 (1080p, 200,000 blades); Windows and Colab not measured |
| Short fur on a finished model (film 1: insect, dog) | The Godot plugin's `FastHair3D` (section "Fur" of `studio/tools/tinynedo/godot_addon/README.md`) | Nothing in this list: the fur belongs to the plugin session | Use `FastHair3D` on the character's mesh | not measured by this session |
| Very shallow focus that moves from one thing to another (film 1, tram and lamp prompts) | Depth of field in Godot (`CameraAttributesPractical`), keyed `dof_amount` and a focus distance in `catalogue/godot/project/main.gd` (M01, M02 in `studio/METHODS.md`) | Focus named by a subject that moves ("on the bee, then on the dog's nose at 4 s"), a lens in mm and an f-number, a macro scale where 2 cm fills the frame | Camera keys `{t, focus_on: id}` turned into a distance every frame, and near and far limits from the lens and f-number by the thin-lens formula, into `CameraAttributesPractical` | here +0.15 s on top of the scene (1.41 against 1.26 at 540p) |
| Motion blur (film 1: the insect flying past; van and trike prompts) | Only in transitions (`tools/transitions.py`) | Blur of things that move fast in a shot | Render 4 sub-frames per frame (`--fixed-fps` four times higher) and average each group of 4 with ffmpeg (`tmix`), which is a shutter of half the frame. Exact and the same every run, and needs no shader | here 4 times the scene's time; not measured |
| Low warm sun, haze, round out-of-focus lights (film 1) | Sun direction and colour, fog and glow in the outdoor look (`shot_look.gd`); depth of field draws the round lights | Nothing big | Use what is there; a key for the haze's colour by the sun | here: part of the meadow numbers |
| Mist with light shafts (film 2 forest, film 1 park; orchard, rail and boat prompts) | Volumetric fog with shafts of a spot light in the studio look (`catalogue/godot/project/main.gd`, look `stage`); plain fog in the outdoor look | Mist in scenes made from a video script, shafts of the sun through the trees | An environment field `mist: {density, height_m, shafts}` that turns on Godot's volumetric fog with height falloff in `shot_look.gd`; the sun's shadows make the shafts | here: no measurable cost at 540p with the meadow (1.31); Compatibility has no volumetric fog |
| Rain: streaks, splash crowns, rings on water, clear drops on a leaf (film 1) | 2D overlays: `rain`, `splash` and `ripples` in `tools/vfx.py` (EffectCraft); a water sheet with drops for a jump into water (`tools/contacts.py`) | Rain that is in the 3D scene: streaks at different depths and in focus or not, crowns and rings where each drop lands, drops lying on a surface | One rain node: a seeded list of drops, each with its landing time and place, so everything is a function of time. Streaks and crowns as `MultiMesh` instances, rings as a sum of expanding waves in the water's normal, lying drops as small clear spheres | here not measured |
| Water with reflections (film 1 pond; buoy prompt) | The water sheet of `tools/contacts.py`; Godot's screen-space reflections in Forward+ | A large calm water with rings that reflect the sky and the insect | The rain node's rings on a flat sheet with Forward+ reflections | here not measured |
| A zoom through scales, each in its own units, without a visible change, with a scale bar that is always right (film 2) | A log-space zoom in 2D (`finn-kurzgesagt` look in `studio/METHODS.md`); nothing in 3D | Scenes inside each other, each in its own units (metres, micrometres, nanometres), the camera handed from one to the next, and a bar computed from the camera | A `zoom` node: a list of levels, each its own scene, with the place of the next level inside it and the factor between them. The camera's distance follows an exponential of time; at each hand-over the outer scene is scaled so the inner one is in its units, so numbers stay near 1. The bar's length comes from the camera's field of view and the distance to what is in focus, rounded to 1, 2 or 5 of a unit, drawn by Godot itself | here not measured |
| Cells, molecules, an atom with glowing clouds (film 2) | Glow in the environment, emissive materials | Nothing beyond shapes | Instanced spheres and glowing shells, made in the zoom node's levels | here not measured |
| An animal or insect that flies (film 1) | Characters from pictures and their clips (sheet3d, `tools/rig_clips.py`); wings are built by sheet3d (`test_wings.py`) | A flying path and wing beats | Later, with the proof films; not part of step 8c | not measured |
| Same time, same picture (skill; all prompts) | Godot Movie Maker with a fixed frame rate; `tools/capture.mjs` seeks pages to a time | A check that proves it for a shot | Part 8b: render one time twice and compare | here measured: identical files |
| Sudden jumps in speed, sliding contacts, the loop's seam, before and after pictures (skill; most prompts) | `tools/review.py` makes picture sheets, `tools/clip_check.py` measures foot slide in clips, `tools/mix.py` mixes and measures sound | The same checks for any shot, from probe points, for Godot shots and pages alike | Part 8b: one tool and the skill `.claude/skills/film/SKILL.md` | not measured |
| A sound bed, hits on the picture, loudness (skill; all prompts) | `tools/mix.py` (-14 LUFS, -1 dBTP), sound kinds and cues (`tools/sfx_cuts.py`), Stable Audio (`tools/sa_library.py`) | Nothing for these films | Use what is there | not needed |
| Cloth that is simulated: a sail, a cape (boat and statue prompts) | The Godot plugin (soft bodies on skinned characters); the garment sheet of this round | Nothing in this list | Plugin session | plugin session |
| Rigid bodies and loose objects: oranges in a crate, a ball and a jug (trike and pudding prompts) | Godot's own physics, used in contacts for props | A baked simulation played back by time | Simulate once at a fixed step, store the poses, play them by time | not measured |
| Motion design in 2D, Lottie, maps, captions (night market, bread, tide clock prompts) | M05 to M17 in `studio/METHODS.md` (anime.js, Lottie, maps, kinetic type) and `tools/capture.mjs` | Nothing for these films | Use what is there | measured in `studio/METHODS.md` |
| A real place at real coordinates (balloon prompt) | Natural Earth maps (M17) | Terrain and buildings | Not for these films; it needs a data service and its credit | not measured |

## Outside tools the films and prompts name

Only the ones that matter for us. "Size" is the download, where it was checked.

| Tool | What for | Licence | Needs a graphics card | Size | Verdict |
|---|---|---|---|---|---|
| Godot 4.8 | everything in 3D here | MIT | no (software Vulkan here) | already installed | use it |
| three.js | pages in 3D | MIT | no (SwiftShader in Chrome) | already installed | for pages |
| Blender (Cycles, EEVEE) | photoreal light, Infinigen | GPL (used as a program) | no, but slow on a processor (`studio/METHODS.md`: EEVEE 7 to 10 s a frame on a cloud processor) | not installed here | Windows only; not on this machine (`import bpy` fails) |
| LYGIA | shader functions | Prosperity licence, no commercial use without paying | no | not checked | **out** |
| GSAP | timelines for 2D motion | its own licence ("standard no charge") | no | not checked | **SAI's decision**; anime.js (MIT) does the same job here today |
| pmndrs postprocessing | bloom, focus, grain on three.js | Zlib | no | not checked | possible for pages; Godot has its own |
| three.quarks | particles in three.js | MIT | no | not checked | not needed if rain and spray are built in Godot |
| Rapier | rigid bodies in a page | Apache-2.0 | no | not checked | only if a page needs physics |
| Genesis | soft bodies and liquids | Apache-2.0 | yes, in practice | large (PyTorch) | out for now: heavy, and the plugin covers cloth |
| Infinigen | plants and rooms | BSD-3-Clause | no, but needs Blender | large | out for now |
| UniRig | bones for a model | MIT | yes (NVIDIA, 8 GB) | large | out: our rigs come from `tools/bones.py` |
| three-gpu-pathtracer | product stills | MIT | yes, in practice | not checked | out on this machine |
| CesiumJS | real places | Apache-2.0, data from a token service | no | not checked | out for these films |
| HyperFrames | cut films from HTML | not checked | no | not checked | not needed: `capture.mjs` and `join.py` do it |
| Lottie (lottie-web), Tone.js | vector cartoons, music | MIT | no | lottie-web installed | Lottie is M11 already; Tone.js not needed (Stable Audio) |

## The order in which I would build the missing parts

1. **The way of working as a tool and a skill (8b).** Everything after it uses its checks: the same time twice, sudden speed changes,
   sliding contacts, the loop's seam, before and after, for Godot shots and pages.
2. **The macro camera.** Focus on a subject that moves, lens and f-number, and motion blur from sub-frames. It is small, and every
   other part is filmed through it.
3. **The meadow.** The biggest look of film 1, and its numbers above show it fits on this machine.
4. **Mist with light shafts.** Mostly Godot's own volumetric fog, brought into the outdoor look.
5. **Rain.** Streaks, crowns, rings and lying drops from one seeded list of drops.
6. **The zoom through scales.** The largest new piece, and the one film 2 stands on.

Then the two proof films of about 10 s (8d), only after SAI's yes to this page, at half size first. With the meadow's numbers, a 10 s
film at 24 frames a second is 240 frames: about 6 minutes at 540p and 7 minutes at 1080p for the grass alone, four times that with motion
blur from sub-frames. Fur from the plugin and rain will add to it; the drafts will say by how much.
