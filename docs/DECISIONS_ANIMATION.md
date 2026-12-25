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
| 2026-12-23 | Cloth, hair and bouncy materials | tinyNeDO (Apache-2.0), not Godot's own soft bodies. Its Godot add-on never runs a simulation step, so we write our own plugin around its shaders; no fork |
| 2026-12-23 | How the editor and the LLM share edits | One small edit file per character (`projects/<id>/edits/<character>.json`, `docs/CHARACTER_EDIT_FILE.md`); SAI asked for a small one first, built in round 49 |
| 2026-12-22 | The new light on older scenes | It stays the default. `"sun_from": "original"` gives a scene its former light |

## To decide later

| Choice | Options | Suggested |
|---|---|---|
| Contacts between models (a fish through water, a giant on a bouncy castle) | Contacts written in the script, with the motion and effects timed to them; or a full simulation | Contacts in the script, and simulate only the part that deforms |

## What still looks wrong (open faults, 2026-12-22)

For the next session to work on, nearest first. Each line says what was seen, where, and how it was seen. Nothing here is
decided by the user; ask before changing a decided row above. Strike a line through when it is fixed, with the commit.

From item 1, actions before and after a contact (`da5fd76`), seen on the Linux cloud machine with a box castle
(bed 3 x 0.6 x 3 m, walls 0.45 m, towers 0.9 m over the bed) and drawn without Godot (release `anim-clips-item1-da5fd76`):
1. Rendered in Godot 4.8 on the cloud machine on 2026-12-22 (a castle written in sculta, the person from `dl/anim`, a
   wide camera; video in the item 1 release's extra file): the walk, the jump over the wall, three bounces and the sit
   all play, and the bake found nothing in the walls. Seen in it: with a wide camera that stands low, the sitting person
   is hidden by the front wall up to the chest, so the wave after the sit is hard to see (the camera does not follow
   the contact's height; `keys` give it only the feet); in the air the arms hang straight down and the body stays
   upright, a stiff jump. Still to render: the user's giant scene q02 with the real models (HANDOVER-ANIMATION-ITEM1.md, step 6).
2. ~~Sitting, a wave is low: the hand comes up only to the chest, because the body leans back while it sits (`lean_to_hands`)
   and the action moves only the chest, arms and head. (`contacts.py`, `on_soft`)~~ Fixed on 2026-12-23, see below.
3. To clear 0.45 m walls a 1.8 m person jumps about 0.8 m over the bed (`jump_over_m`), a big leap. The clearance is
   worked out from the rest pose (`way_on`, `apex_over`), which keeps the arms out; the air pose draws them in.
4. It turns on the spot, without a turn clip, before the walk, before the jump and after landing (`look` in `on_soft`).
5. The kaiju (2.2 m tall, 4.1 m long with its tail) does not fit the 3 m castle: its tail goes 0.69 m into the walls.
   The bake now says so (`into_walls_m`, a WARN); a body that does not fit is not made to fit.
6. Choices made by Claude, not by the user: the take-off place (where the jump is lowest, then the nearest; since 23 Dec only
   among the places the camera sees, see below), the walk
   nearest 1.2 m/s, an arm counts as used when it moves more than 25 degrees in the action or stays 50 degrees from standing,
   the run-up of half the body's width plus 0.3 m, the feet window of a fifth of the height.

From item 2, the Contacts row on the Movements page (`cf00171`), seen only by running the page's own code without a
browser (release `anim-clips-item2-cf00171`):
7. Not seen in a real browser: the row's layout on a narrow window and the number boxes on Windows.
8. `at` and `to` are typed as x and y in metres; there is no way to pick the place on a map of the scene.
9. An empty height or sink box means "auto", and the page does not say what auto comes to (25 % and 13 % of the height).

From item 3, `"sun_from": "original"`, rendered here with Godot 4.8 (Compatibility renderer, software OpenGL) on
stand-ins, not on the sheet3d lion (before and after frames in the release for item 3):
16. With "original" the place's own sun stands behind the characters in both places tried (how_it_travelled s02 at the
    old well, golden hour; lion_and_rabbit s01 in the forest clearing, noon): faces and fronts are in shade and the
    shadows fall towards the camera. That is the former light, as asked; the user judges whether a scene wants it.
17. Godot was asked for 960x540 and wrote 1920x1080: the movie follows the project's viewport (`project.godot`, stretch
    mode viewport), not `--resolution`. Fixed on 2026-12-23: `render.py` sets the project's size.

From the cloud rounds 44 to 48 (23 Dec), each seen as the round says in `HANDOVER_CLOUD_ROUNDS.md`:
16. ~~Round 44: the place to jump on from is checked only against the castle itself.~~ Fixed on 2026-12-24: it is seen past trees, set
    pieces and people, and a camera given only as a shot type is planned with.
17. ~~Round 44: `projects/anim_check/run.sh` with `ONLY=a01` builds no environment.~~ Fixed on 2026-12-24.
18. ~~Round 45: the moving mouth of somebody in a contact is not seen in a render yet.~~ Seen close up on 2026-12-24: it moves with the words.
19. Round 46: in a contact scene a character cannot pick a prop up, give it or throw it (it can only hold one the whole scene), and
    a wave with the arm that holds it is covered by the hold.
20. Round 48: on the desk's map a set piece without water is drawn as a circle as big as the env step measured it (the castle's
    3 m), not its own shape.

From the cloud VM's work of 24 Dec (`HANDOVER_CLOUD_STUDIO.md`):
21. A cape flies up over the head after a throw when the thrower faces -X (scene a03). The plugin session works on it.
22. In a contact the feet slide while turning on the spot and crouching for the jump (seen with `film.py`).
23. The first frame Godot draws after it starts can differ from the same frame drawn later (volumetric fog). `render.py` draws one frame
    first and throws it away.

Older, from HANDOVER-ANIMATION.md:
10. The castle GLB is 60 MB and the splash 29 MB for one short scene.
11. The castle's front edge folds sharply under the giant's foot.
12. In `sword_regular_combo` the blade seems to pass close to the neck; not measured.
13. Some tears in the water sheet still show small triangles close up.
14. ~~A character in a contact has no moving mouth and holds nothing.~~ Fixed on 2026-12-23 (rounds 45 and 46): it talks and
    blinks, and it can hold one prop the whole scene.
15. Sliding, measured again on 2026-12-24: `sprint` was a fault of the measure (0.5 to 0.6 % now). `crawl` moves its character by its own
    pushes now and slides 38 % instead of 109 % of its way (scene a05). The dragon's `death` slides in the clip itself, its `attack` 3.0 %. The
    T. rex's arms are too short for props.

Found and fixed on 2026-12-23, seen in Godot renders on the user's computer:
- A hand with a bucket swung round while the other hand put something down: bent far over, the chest's forward axis points
  behind it. `hold.py` now tells the way from the chest's side axis there, and a wrist folds to about 50 degrees at most.
- A thrown box went into the ground: only its origin was kept above it. Now its lowest corner touches (`handling.flight`).
- Somebody 1 m tall ran to the castle: the walk was the clip nearest 1.2 m/s, whatever the height. Runs are now left out.
- A render refused for too little free memory did not say so (`previz2godot/render.py`).
- A wave while sitting came up only to the chest and took both hands off the bed. The elbow of the waving arm is now lifted
  to the height of the shoulder (`contacts.raise_wave`, for actions named greet, wave or hello). The arm that only stirs
  (its hand strays less than 0.6 times as far as the other one; 23 clips measured) stays on the bed, the chest stays as it
  sits, and the body does not slide when the arm goes up. An action that lasts to the end of the scene does not fade out.

Still open from the same renders:
- ~~In a small body's way over the wall, a tower hides it from a camera in front.~~ Fixed on 23 Dec: see the end of this file.
- The goblin and the child stand so close when a lantern is given that it overlaps the child.

## tinyNeDO in Godot (commit `4add69b`, Apache-2.0)

Chosen by the user on 2026-12-23 for cloth, hair and bouncy materials. Our plugin is in `studio/tools/tinynedo`; its README says
how to use it, what was checked and what it cannot do.

- Its own Godot add-on loads the mesh and the shader and never runs a simulation step, so ours has its own solver loop
  around tinyNeDO's unmodified shaders and weights.
- It passes tinyNeDO's own test suite on this computer's AMD Radeon chip (92 of 92 checks), and gives the same result on
  every run there.
- It needs a window and the Forward+ or Mobile renderer. Our shots are rendered with Forward+.
- Tried in a shot: a cape on the giant, held by the chest bone, with the body and limbs as capsules.

Still to do:
- Contact goes one way: cloth gives way to a body, the castle or a ball, and never pushes them. The user kept it so on
  2026-12-23, with one exception: somebody flinches when a ball hits them (`tools/flinch.py`). It is a clip made before the
  shot, put on the track at the moment the ball touches; the body is not simulated.
- A character is a row of capsules to cloth, so a cape can cut a little into a body that is bent sharply.

Done on 2026-12-23: `script.json` asks for capes, hair, flags, sheets and soft balls (`tools/bends.py`; words in
`templates/VIDEO_SCRIPT.md`). They lie on the castle's bed, also while it gives way. Such a script is rendered with Forward+.
The plugin has its own public repository, https://github.com/Sairampv98/godot-tinynedo; it is worked on here and copied there.

Also fixed: the way onto the castle is now planned with the body as it stands and flies, with room beside it. The giant went
0.95 m into a tower before, now 0.0 m. `--res` now sets the size of the pictures.

Done on 2026-12-23 (cloud machine), step 3 of `docs/CLOUD_NEXT.md`, as the user decided: of the take-off places round a soft piece,
`tools/contacts.py` (`way_on`) takes one where the script's camera sees the character, at the take-off (the middle and the head) and
in the air (its middle at four points of the flight). Only the piece itself is counted as in the way. Of the places it sees, the
lowest jump wins and then the nearest, as before. When it sees none, it keeps the best place and prints a WARN. The camera stays as the
script has it. Only a camera with `"shot": "keys"` is known when the contact is planned; with any other shot the place is chosen as
before. In `anim_check` scene `a01` Sam now jumps on from in front of the castle (-1.56, -2.66) and not from beside its left front
tower (-3.06, -0.86). The bake's facts give `jump_at` and `jump_seen`.

Done on 2026-12-23 (cloud machine), first half of step 4 of `docs/CLOUD_NEXT.md`: somebody whose scene is one contact clip gets the
same face track as anybody else (`contact_object` in `tools/script3d.py`): the jaw opens with that character's words from the voice's
word times, and the eyes blink. `face_player.gd` poses the jaw and the eyes after the clip, so the baked clip needs no change; only
joints the contact clip's model kept are used. No talk clip for the arms during the contact, and no prop in its hands yet.
Second half (round 46): a cast entry in a contact may hold one prop with a `grip` (`holds`, or the character's own). In the
contact's one clip, the arms that hold it are turned as in the first frame of its held clip (`held_<prop>__idle`), and the point
the prop hangs from is put where that clip has it, so the prop stays in the hands through the walk, the jump and the sitting; the
arms that hold it do not go down to the bed. Chosen over making held versions of the jump poses, which are made on the fly by
`motion_script.py` and have no held clips. Picking up, giving and throwing stay refused in a contact scene.

Done on 2026-12-23 (cloud machine), step 6 of `docs/CLOUD_NEXT.md` (round 48), seen in the installed Chrome: the Movements page draws
each scene's place from above (set pieces, where the cast stands, each contact's landing place or way in again, 1 m squares), and a
click on it puts the chosen contact's place there. Empty boxes show in grey what they give: a bounce's height (a quarter of the
character's height), how deep it sinks (0.13 of it, less on a thin piece) and how many times (2); a leap's height comes from its time in
the air. A new section, Things that bend, sets a two-legged character's cape and hair, a place's wind, and its flags, sheets and soft
balls, saved into the script with the checks of `tools/bends.py` and made again from the shots.

Done on 2026-12-23 (cloud machine), step 7 of `docs/CLOUD_NEXT.md` (round 49), on SAI's word to make a small one: `tools/char_edit.py`
and the edit file `projects/<id>/edits/<character>.json` (`character_edit.v1`). Its `bones` and `moves` go after the project's
`bones/<character>.json`, its `face` sets the jaw's opening and the eyes' closing over what was found, its `grips` set how this character
holds a prop. A change to it builds the character again; a new `log` line does not. Tried on `anim_check`: Sam with the jaw at 30 degrees
and the ball in one hand built with both.
