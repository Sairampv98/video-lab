# The video script template (video_script.v1)

One JSON file holds everything a 3D story video needs: the narration, the cast, the props, the places and how each scene
is shot. You can write it by hand, or ask an AI chat to write it with the prompt below and then edit it. The format is
`schemas/video_script.v1.json`; a full example is `projects/lion_and_rabbit/script.json`.

## The flow

1. **Script.** Write `projects/<id>/script.json` (prompt below), then check it:
   `python -I tools/script3d.py check projects/<id>/script.json`
2. **Pictures.** `python -I tools/script3d.py pictures projects/<id>/script.json --out OUT` writes one prompt file per
   character, prop and place into `OUT/pictures/`, and `OUT/PICTURES.md`, the list of what is still missing. Make the
   pictures in your image model, one new chat per character, and save them in `projects/<id>/pictures/<asset id>/` with
   the names the prompt files give.
3. **Everything else.** `python -I tools/pipeline.py run projects/<id>/job.json` builds the models (sheet3d), the places
   (rootcause land, trees and rocks, sculta set pieces), the narration (Kokoro), one Godot shot per scene, renders them,
   joins, mixes, grades, captions and delivers. `OUT/status.html` shows each step.

You do not have to wait for every picture. Anything without pictures becomes a plain coloured stand-in of the right
size, so you can check the story, timing and cameras first. Run the pipeline again when the pictures come; only the
steps whose inputs changed run again.

## What you can change after a run, and where

| To change | Edit | Then run from |
|---|---|---|
| words, scene order, who stands where, camera shot | `script.json` | `pipeline.py run job.json --from vo` |
| a character's look | its pictures | `--from models` |
| a place | the environment in `script.json` (biome, terrain, seed, set pieces) | `--from env` |
| a camera, a move or where something stands, by hand | open `OUT/godot/project.godot`, scene `shots/<scene>.tscn`, move the markers or objects, then Project > Tools > Save shot edits (see `tools/previz2godot/EDITING.md`) | `--from render` |
| the edit (order, cuts, transitions) | `OUT/<id>.scenes.v1.json` and `clips.json` | `--from plan` |

The Godot project, the shot specs and the scene list are ordinary files, so the video can be rebuilt from them without
any AI. Edits made in Godot are written back into the shot spec and kept in `projects/<id>/edits/<scene>.json`, so they
survive when the script changes and the shots are regenerated.

## Writing the script: fields

* **characters**: `id`, `name`, `kind` (`biped` walks upright, `quadruped` on four legs), `height_m`, `look`,
  `clothes`, `hair_or_fur`, `tail`, `wears` and `holds` (prop ids), `notes`. These are the same fields the character
  sheet prompt uses, so keep the look concrete: colours, shapes, sizes. Keep manes and hair short and close; long loose
  hair and open arches build poorly.
* **props**: `id`, `name`, `height_m`, `look`, `goes_on` ("lion, head" puts it on that character's head bone).
* **environments**: `biome` (`tropical`, `temperate`, `alpine_timberline`, `arid_oasis`), `terrain` (`gentle`,
  `hilly`, `mountain`), `water`, `tree_density` (0 to 2), `clearing_m` (radius kept free of trees), `time_of_day`
  (`morning`, `noon`, `golden_hour`, `dusk`, `night`), `sky` (`clear`, `fair`, `cloudy`, `overcast`), `look`, `seed`
  (another seed gives another valley), and `set_pieces`: each has an `id`, `at` [x, y] in metres and one of
  `sculta` (a model written in sculta, Z up, standing on z = 0), `rock` (`granite`, `sandstone`, `limestone`,
  `basalt`, `slate`) with `size_m`, or `prop` (a prop id, built from its pictures).
* **scenes**: `id`, `beat`, `environment`, `vo` (the narration; short sentences), `on_screen_text`, `hold_s` (seconds
  after the narration), `cast`, `camera`, `transition`, and optionally `time_of_day`.
  * `cast`: `{id, at: [x, y], face_deg, move_to: [x, y], move: [start, end], turn_to_deg, talks}`. `talks` plays the
    talk clip (head nods, a hand gesture): `true`, or `[start, end]` as fractions of the scene. The stage is metres with
    the default camera at -Y looking toward +Y; +X is the camera's right. `face_deg` 0 faces the camera, 90 faces +X
    (right), -90 faces -X (left), 180 faces away. `move` gives the walk's start and end as fractions of the scene.
  * `camera.shot`: `establishing` (the place, wide and high), `wide` (everyone, whole bodies), `two_shot`, `medium`
    (one character from the knees up, follows a walk), `close` (head and shoulders), `over_shoulder` (needs `from`:
    whose shoulder, and `on`: who we look at), `orbit` (circles the subjects), or `keys` (your own camera keys:
    `[{t, position, target, lens, easing}]`, stage metres). `on` lists who the shot frames (cast ids or set piece
    ids), `side_deg` turns the camera round them (0 = from -Y, 90 = from +X), `push` moves in over the scene (negative
    pulls out), `lens` in mm overrides the default.
  * `transition`: the join into the next scene, as in `scenes.v1` (`cut`, `dissolve`, `fadeblack`, `whip`, `flash`,
    `wipe-left` and the rest) with `length_s`.
* Scene length comes from the narration: the voice is made first, and each scene lasts its narration plus `hold_s`.

## Prompt: turn a story idea into a script

Paste this into an AI chat with your idea at the end. Check the result with `script3d.py check`.

```
You write video scripts as JSON in the format "video_script.v1" for a pipeline that builds 3D models from pictures and
renders the story in Godot. Answer with the JSON only.

Rules:
- 6 to 12 scenes; narration of 1 to 3 short sentences each, about 150 words a minute in total. Simple, warm, spoken
  English. No brand names, logos or real people.
- Characters: id (lower case, _), name, kind "biped" (walks upright, even an animal) or "quadruped", height_m, look,
  clothes, hair_or_fur, tail, wears and holds (prop ids), notes. Concrete colours and shapes; manes, hair and fur kept
  short and close to the body; clothes fitted, no long capes or loose sleeves.
- Props: id, name, height_m, look (solid shapes, no open arches or thin gaps), goes_on ("<character id>, head" or
  "<character id>, grip_r") when worn or held.
- Environments: id, name, biome (tropical | temperate | alpine_timberline | arid_oasis), terrain (gentle | hilly |
  mountain), water (true/false), tree_density (0-2), clearing_m (10-16), time_of_day (morning | noon | golden_hour |
  dusk | night), sky (clear | fair | cloudy | overcast), look, seed, set_pieces. A set piece is {id, name, at: [x, y],
  face_deg} plus either "rock": granite | sandstone | limestone | basalt | slate with size_m, or "sculta": a short model
  in the sculta language (units("m"); prims box, cyl, pipe, cone, sphere; ops move, rot, bevel, mat(name, color=(r,g,b))),
  standing on z = 0 and centred on x = y = 0.
- Scenes: id ("s01"...), beat, environment, vo, on_screen_text, hold_s, cast [{id, at: [x, y], face_deg, move_to,
  move: [start, end], turn_to_deg, talks: [start, end] while that character speaks}], camera {shot: establishing | wide | two_shot | medium | close | over_shoulder |
  orbit, on: [ids], from: id (over_shoulder only), side_deg, push}, transition {type, length_s}.
- The stage: metres, the camera starts at -Y looking toward +Y, +X is screen right. face_deg 0 = facing the camera,
  90 = facing right, -90 = facing left, 180 = away. Keep the action within 8 m of the centre; characters who talk face
  each other (about 70 and -100); walks of 3 to 6 m.
- Vary the shots: open on an establishing shot, use medium and close shots for feelings, over_shoulder for talk, an
  orbit or establishing shot to end. Use the same few places across scenes.
- Top level: "format": "video_script.v1", id, title, style (one line, used in every picture prompt, e.g. "stylised 3D
  render, smooth shapes and clean colours, like a 3D animated film"), fps 24, voice "am_michael".

My idea:
```

## What v1 does not do yet

* Every character gets idle, walk (three speeds) and talk clips made from its skeleton (`tools/rig_clips.py`); the shot
  picks the walk nearest the move's speed. There is no mouth movement, no turning on the spot with steps, and feet can
  slide a little when the move's speed falls between the three walks.
* `on_screen_text` reaches the scene list but is not drawn in the shot.
* rootcause has no Indian tree species; the tropical forest uses beech and banana trees.
* One stage per environment: every scene in a place shares the same flat spot, about 30 m across.
