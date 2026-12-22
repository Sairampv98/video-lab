# Open choices for the animation work

Kept apart from `DECISIONS.md` while another branch is changing that file. Move these rows there after the merge.

## Decided

| Date | Choice | Answer |
|---|---|---|
| 2026-12-22 | Rig editor for people | Reuse Mesh2Motion's web editor (code MIT, clips CC0). It is the last step, after the clips are right |
| 2026-12-22 | What comes first | The fox clips, then the other bodies |
| 2026-12-22 | Where clips come from | Chosen per action, per character, or with `script3d.py models --animation`: our presets (the default), Mesh2Motion or UniMate. UniMate clips are marked not for commercial use |
| 2026-12-22 | Which UniMate model | The authors' human model (`unimate_mixamo_f60_v2`) for people, the general one (`unimate_uniml3d_f60_v3`) for everything else |
| 2026-12-22 | Movements as text | A person's clip is read off its rig into a motion script (`tools/motion_script.py`): keys per joint, or another script plus changes (pace, stride, size, turn, borrow and so on). Mesh2Motion's 249 and our changed ones are in the repo (CC0). Scripts read from Mixamo (2,446) or UniMate stay in `<STUDIO_OUT>/motions`: that data may not be passed on or used commercially |
| 2026-12-22 | Styles | 16 named lists of changes (`studio/motions/styles.json`) that go on any motion script as `name+style`, made when played: no file for each combination |
| 2026-12-22 | Desktop app | The review desk's Movements page sets the source of each character's clips and the actions in each scene; it writes `script.json` |
| 2026-12-22 | Props a person holds | Grip points: a prop's `grip` says where the hands go and how it is carried, and the arms are posed to it on top of any movement (`tools/hold.py`). It can be picked up, put down, given and thrown (`tools/handling.py`). A prop without a `grip` is fixed to a bone as before. One in each hand, or two hands on one |
| 2026-12-22 | Contacts between models | Written in the script (`contacts` of a scene): what touches what, and when. The movement, the splash and the dent are timed to it, only the surface that gives way is worked out (a sheet of heights), and the result is baked into plain glTF (`tools/contacts.py`). No physics engine, no full simulation, seconds on the CPU. First two: `leap` (water) and `bounce` (something soft) |
| 2026-12-22 | Versions | Everything stays at the versions in `studio/VERSIONS.lock.json` until the release candidate. We maintain our scripts and plugins, not the programs |
| 2026-12-22 | What still looks wrong, in this order | 1. Sitting: each palm is put on the bed, or on the thigh when the bed is out of reach. 2. A two-handed blow: the chest turns and the swing gets smaller until both hands stay on the handle; a clip that is too wide even then gives a warning. 3. The castle's dent: wider, the towers and walls lean in on a landing, seams on the bed. 4. The splash: a torn sheet of water, drops drawn out along their way, foam |
| 2026-12-22 | How the splash is made | The method of AnyWater's `interactions/physics.mjs` and `shoreline/impact` (MIT), written again in numpy and baked into glTF: a sheet of triangles that tears where neighbours part, drops with drag that are drawn out along their speed, foam where they land. Its shaders are not used: they need Three.js, and our shots are rendered by Godot |
| 2026-12-22 | A character with a contact | Other actions may be played before and after the contact, blended at the joins. Not during it, for now |
| 2026-12-22 | Contacts on the desk page | One row per contact on the Movements page, saved into the same script with the same checks. Made last, when the options are settled |
| 2026-12-22 | The new light on older scenes | It stays the default. `"sun_from": "original"` gives a scene its former light |

## To decide later

| Choice | Options | Suggested |
|---|---|---|
| How the editor and the LLM share edits | One small edit file per character that both read and write; or edits inside the GLB | The edit file: it survives a rebuild of the model |
| Contacts between models (a fish through water, a giant on a bouncy castle) | Contacts written in the script, with the motion and effects timed to them; or a full simulation | Contacts in the script, and simulate only the part that deforms |
| Cloth and soft things (a bedsheet, a bouncy castle) | Blender simulates and Godot plays the result; or tinyNeDO | Blender first, tinyNeDO as a trial |

## tinyNeDO, as read on 2026-12-22 (commit `4add69b`, Apache-2.0)

Nothing was run; this comes from its code and its README.

- It simulates cloth, soft bodies, hair and rigid boxes that push back on cloth, on the graphics chip. It does not do water.
- Its WebGPU version collides cloth with up to 32 capsules, which can follow a character's bones. That suits the bedsheet.
- Its Godot add-on is not usable as it stands: `tiny_nedo_cloth.gd` loads the mesh and the shader and never runs a
  simulation step. It also needs the Forward+ or Mobile renderer, and our projects use Compatibility by default.
- It could therefore be used in a Three.js page, or to work out the motion first and save it for Godot. The saving part
  would be ours to write.
- Its authors report the same result on every run on an Apple M1. This computer's AMD Radeon chip is untested.
- A fair trial: one bedsheet over the standing person, in tinyNeDO and in Blender, comparing look, time and repeatability.
