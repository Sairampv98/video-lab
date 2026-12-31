# The video script template (video_script.v1)

One JSON file holds everything a story video needs: the narration, the cast, the props, the places and how each scene
is shot. A scene can be a 3D shot, a hand-drawn page (a map, word cards, a sketch strip, an end card) or a layout of other
scenes side by side, so the story channel's explainers and the 3D stories go through the same pipeline. You can write it by hand, or ask an AI chat to write it with the prompt below and then edit it. The format is
`schemas/video_script.v1.json`; a full example is `projects/lion_and_rabbit/script.json`.

## The flow

1. **Script.** `python -I tools/script3d.py new <id>` makes `projects/<id>` with a script that runs, `look.json` and `job.json`.
   Write `projects/<id>/script.json` (prompt below), then check it:
   `python -I tools/script3d.py check projects/<id>/script.json`
   It also names what the script points to that is not there: a floor plan picture (looked for in `pictures/`, or the
   folder given with `--pictures`), a material's file, picture or folder and a page's `src` (both named from the script's
   folder), a `sound` that is not one of the sound kinds, and a word in `on_word`, `until_word`, `glow_word` or
   `reveal_on_word` that the scene's narration does not say (or not as often as `nth` asks).
2. **Pictures.** `python -I tools/script3d.py pictures projects/<id>/script.json --out OUT` writes one prompt file per
   character, prop and place into `OUT/pictures/`, and `OUT/PICTURES.md`, the list of what is still missing. Make the
   pictures in your image model, one new chat per character, and save them in `projects/<id>/pictures/<asset id>/` with
   the names the prompt files give.
3. **Everything else.** `python -I tools/pipeline.py run projects/<id>/job.json` builds the models (sheet3d), the places
   (rootcause land, trees and rocks, sculta set pieces), the narration (Kokoro), one Godot shot per scene, renders them,
   draws the effects and on-screen text over them (EffectCraft), joins, mixes, grades, captions and delivers.
   `OUT/status.html` shows each step.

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
| a page (map, words, strip, end card) | its `page` in `script.json` | `--from pages` |
| an effect, a card, a split screen or the on-screen text, by hand | open `projects/<id>/vfx/<scene>.ecproj` in EffectCraft, change or add layers, save (see `tools/vfx.py`) | `--from vfx` |
| the edit (order, cuts, transitions) | `OUT/<id>.scenes.v1.json` and `clips.json`, or the whole edit in FilmCraft (or Shotcut) from the review desk: `tools/editor_export.py --to filmcraft`, save, then `tools/editor_import.py --project OUT/edit/<id>.fcproj` | `--from plan` |
| a sound: a whoosh, a voice line, the music | your own copy in `projects/<id>/sound_edits/` (the desk's Audacity button makes it): `voice_<scene>.wav` replaces that line, a file with a made stem's name replaces it, `extra_<name>.wav` is added from the start | `--from mix` |
| how loud the music, the effects and each stem are | `projects/<id>/mix.json`: `{"music_db": -20, "sfx_db": -3, "stem_db": {"sfx_whoosh.wav": -6}}` (sfx_db is added to the made sound effects, 0 = as made; stem_db is one number or one per file) | `--from mix` |
| a voice, the pacing or the thumbnail design, to try and compare | the review desk's **Choices** page: hear any Kokoro voice say a speaker's own line, set the pause after each scene, pick a thumbnail design (saved in `script.json` `voices` / `hold_s`, and `thumbnails.json` `pick`) | Run on / re-render (the thumbnail changes at once) |
| the thumbnail: which design, its words, who is in it | `projects/<id>/thumbnails.json` (3 or 4 designs written from the title and plot; `"pick"` chooses one; see `THUMBNAILS.md`) | `--from thumbnail` |
| a thumbnail by hand: move, recolour, rewrite or draw | `OUT/thumbnails/<design>/master.vectorcraft` (or `art.svg`) in VectorCraft, save, then `tools/thumbnail.py sync OUT`: the change goes into `thumbnails.json` | nothing (the sync redraws it) |
| a caption's words or times | the desk's Captions page (the video with its sound wave and every caption); kept in `projects/<id>/captions_edit.json` | `--from captions` |
| a character's bones: the jaw, the eyes, a new joint, where the head turns | `projects/<id>/bones/<character>.json` (made on the first build; check `OUT/work/bones/<character>_face.png`; see `tools/bones.py`) | `--from models` |
| a character's mesh by hand: cut the mouth, fingers or any surface, add bones | `tools/model_edit.py open script.json <character> --out OUT` (Blender; every save is kept in `projects/<id>/models_edit/`), then `"moves"` in its bone spec to animate new bones | `--from models` |
| speed against looks of the 3D shots | `"renderer"` in `script.json`: `compatibility` (default without cloth or hair, faster, less memory, no SSAO or depth of field) or `forward_plus` | `--from godot` |

**Review stops.** `pipeline.py run job.json --review stop` pauses after each step with a contact sheet
(`OUT/review/<step>/sheet.jpg`): accept it with `pipeline.py approve job.json`, or write a fix note with
`pipeline.py note job.json <step> "what to change"` and run `pipeline.py fix job.json`. `--review end` runs everything
first and then makes every sheet. `pipeline.py desk job.json` opens the review desk: every step's clips, sounds, models
and pictures, two at a time side by side, with Edit buttons that open Godot, EffectCraft, FilmCraft, Shotcut, Blender,
Audacity or a text editor on the exact file (each says how to save and where the file is), and a Pictures and prompts page to change a description and drop in new pictures.

The Godot project, the shot specs and the scene list are ordinary files, so the video can be rebuilt from them without
any AI. Edits made in Godot are written back into the shot spec and kept in `projects/<id>/edits/<scene>.json`, so they
survive when the script changes and the shots are regenerated. Edits made in EffectCraft stay in the scene's `.ecproj`:
the next run makes again only the `auto_` layers you did not touch, and tells you which of yours it kept.

## Writing the script: fields

* **characters**: `id`, `name`, `kind` (`biped` walks upright, `quadruped` on four legs), `height_m`, `look`,
  `clothes`, `hair_or_fur`, `tail`, `wears` and `holds` (prop ids), `notes`. These are the same fields the character
  sheet prompt uses, so keep the look concrete: colours, shapes, sizes. Keep manes and hair short and close; long loose
  hair and open arches build poorly. `"shelf": "fox"` takes a ready character instead (`python tools/shelf.py list`:
  Mesh2Motion's own CC0 models with bones, people and animals): no pictures are needed, it is scaled to `height_m` and
  stands, walks and runs on its own clips. Fetch them once with `python tools/shelf.py get`.
* **props**: `id`, `name`, `height_m`, `look`, `goes_on` ("lion, head" puts it on that character's head bone), and `grip`
  for one that a person holds: see "Things in people's hands" below.
* **environments**: `biome` (`tropical`, `temperate`, `alpine_timberline`, `arid_oasis`), `terrain` (`gentle`,
  `hilly`, `mountain`), `water`, `tree_density` (0 to 2), `clearing_m` (radius kept free of trees), `time_of_day`
  (`morning`, `noon`, `golden_hour`, `dusk`, `night`), `sun_from` (where the sun stands as the default camera sees it:
  `front_left` by default, `front`, `front_right`, `left`, `right`, `back` for people against the light, or `original`
  for the light scenes had before `sun_from`: the sun where the place's own sky puts it, with no fill), `sky`
  (`clear`, `fair`, `cloudy`, `overcast`), `look`, `seed`
  (another seed gives another valley), and `set_pieces`: each has an `id`, `at` [x, y] in metres and one of
  `sculta` (a model written in sculta, Z up, standing on z = 0), `rock` (`granite`, `sandstone`, `limestone`,
  `basalt`, `slate`) with `size_m`, `prop` (a prop id, built from its pictures), or `water` (a pond:
  `{"size_m": [5, 3]}`). `"soft": true` on one with a model lets it give way under somebody (see **Contacts**).
* **scenes**: `id`, `beat`, `environment`, `vo` (the narration; short sentences), `on_screen_text`, `hold_s` (seconds
  after the narration), `cast`, `camera`, `transition`, `vfx`, and optionally `time_of_day` and `sun_from`, which win over
  the place's own. `on_screen_text` is drawn centred near the top of the shot, clear of the captions.
* **Things that bend**: Godot works out cloth, hair and soft balls while it renders (`tools/bends.py`). Such a script is rendered
  with `forward_plus`, which it takes by itself, and needs a GPU and a window.
  * a two-legged character: `"bends": {"cape": {"color": "#B3151F"}, "hair": {"color": "#3A2010", "length_m": 0.25}}`, one or both;
    `{}` takes the usual size. They lie against the body and follow it.
  * a set piece: `"flag": {"size_m": [1.2, 0.7], "color": "#F2C230"}` on its own pole; `"sheet": {"size_m": [1.5, 1.5], "up_m": 1.4,
    "on": ["castle"]}`, a cloth; `"soft_ball": {"size_m": 0.5, "up_m": 1.8, "on": ["castle"]}`. `on` names the set pieces and
    four-legged characters it falls on; the ground and whoever walks on two legs are always there. With `"drop_at": 0.3` it is let go in that part of the scene, else it
    already lies there.
  * a place: `"wind": {"mps": 5, "toward_deg": 90}`, 90 is to the right. It moves the trees, flags, capes, hair and sheets.
  * Contact goes one way: a cloth gives way to a body or a castle, and does not push it. A ball is the exception: whoever it
    hits flinches (`tools/flinch.py`), both under a soft ball with `drop_at` and when somebody throws a prop at them. It
    comes by itself. Nobody flinches while walking, in the middle of an action or in a contact; the `shots` step says so.
* A prop may shine: `"light": {"color": "#FFB45A", "energy": 1.2, "range_m": 7.0}` puts a lamp in it, standing or carried, and its own
  surface glows. A person with cropped or shaved hair: `"hair": "painted"` puts the hair on the scalp as colour; the usual `"piece"` is for hair with volume.
* **Contacts**: a scene's `contacts` say what touches what and when, and the movement, the splash and the dent are timed to
  it. They are made on the CPU in a few seconds, with no physics engine: only the surface that gives way is worked out
  (`tools/contacts.py`). Besides a contact, its character does only its `actions` before and after it: none during
  `during`, and no `move_to`. It may hold one prop with a `grip` the whole scene (`"holds": ["ball"]` in its cast entry, or
  the character's own `holds`): its arms keep the prop as in its held clip, also in the air; it does nothing with it there.
  Its mouth moves with its lines and its eyes blink, as anybody's.
  * `{"do": "leap", "who": "fish", "on": "pond", "during": [0.25, 0.6], "to": [1, 0], "up_m": 0.9}`: out of the water where
    the character stands in the cast, and in again at `to`. How long it is in the air follows from `up_m`.
  * `{"do": "bounce", "who": "giant", "on": "castle", "during": [0.1, 0.8], "times": 3, "up_m": 0.6, "then": "sit"}`: jumps
    on a `soft` set piece, then stands or sits on it. `dent_m` is how deep it sinks when it lands. With `"at": [x, y]`, the
    place on the piece where it lands, it starts where it stands in the cast, walks round to the piece and jumps on from the
    ground, high enough to pass over its walls. The walk takes the time its clip needs, so the feet do not slide. An action
    moves the whole body while it stands, and only the arms, the chest and the head while it walks or sits; while it sits,
    the arm that the action uses leaves the bed and the other stays on it. A leap has no actions: it is under water before
    and after.
  * `vfx`: effects drawn over the rendered shot, each `{type, at, up_m, t, size_m, color, amount}`. `type`: `splash`,
    `ripples`, `dust`, `sparkle`, `glow`, `flash`, `rain`, `snow`. `at` is a cast id (the effect follows them), a set
    piece id or `[x, y]` in metres; `up_m` lifts it (the water in a well, a hand). `t` is a fraction of the scene: one
    number for a one-off (`splash`, `flash`), `[start, end]` for the rest. The effect is placed on the 3D point frame
    by frame and sized in metres, so it stays in place as the camera moves. Example:
    `{"type": "splash", "at": "well", "up_m": 0.6, "t": 0.05, "size_m": 1.0}`.
  * `cast`: `{id, at: [x, y], face_deg, move_to: [x, y], move: [start, end], turn_to_deg, talks}`. `talks` plays the
    talk clip (head nods, a hand gesture): `true`, or `[start, end]` as fractions of the scene. The stage is metres with
    the default camera at -Y looking toward +Y; +X is the camera's right. `face_deg` 0 faces the camera, 90 faces +X
    (right), -90 faces -X (left), 180 faces away. `move` gives the walk's start and end as fractions of the scene.
  * `actions` on a cast entry plays a clip over its standing, walking and talking:
    `[{"do": "roar", "from": "mesh2motion", "during": [0.3, 0.6]}]`. `from` is `preset` (our own clips, the default),
    `mesh2motion` (ready-made CC0 clips by name), `script` (a person's movement kept as text in `studio/motions/human`, such
    as `walk_brisk` or `idle_nod`; find one with `tools/motion_script.py find WORDS`; any of them takes a
    style, as in `walk+tired` or `mixamo/jab_cross+old`, listed by `tools/motion_script.py styles`) or `unimate` (made from the words in `do`; slow, and not for commercial
    use). `during` is `[start, end]` as fractions of the scene. A clip that does not loop holds its last pose until the
    end, so a fall may last to the end of the scene. A walking clip only fits the ground at its own speed: for moving
    about, use `move_to`. On the character, `"animation": {"from": "mesh2motion"}` also takes its standing, walking and
    talking clips from there; `{"from": "script", "style": "tired"}` does so for a person, in that style. To choose when running: `script3d.py models SCRIPT --out OUT --animation mesh2motion`,
    then `shots` as usual; an action's own `from` still wins. For `unimate`, tell one movement in plain words ("waves with
    one hand"). All of this can also be set in the review desk, on its Movements page.
  * `camera.shot`: `establishing` (the place, wide and high), `wide` (everyone, whole bodies), `two_shot`, `medium`
    (one character from the knees up, follows a walk), `close` (head and shoulders), `over_shoulder` (needs `from`:
    whose shoulder, and `on`: who we look at), `orbit` (circles the subjects), or `keys` (your own camera keys:
    `[{t, position, target, lens, easing}]`, stage metres). `on` lists who the shot frames (cast ids or set piece
    ids), `side_deg` turns the camera round them (0 = from -Y, 90 = from +X), `push` moves in over the scene (negative
    pulls out), `lens` in mm overrides the default.
  * A real lens (the macro camera): `focus_on` (a cast or prop id) keeps that one in focus while it moves, at its eyes
    (nine tenths of its height) unless `focus_up_m` says; `f_stop` is the aperture (2.8 when a focus is named; smaller is
    shallower). Both may stand on the camera, for every key, or on each key: a key with another `focus_on`, or `focus_m`
    (a distance), pulls the focus there with the key's easing. Example: `"camera": {"shot": "keys", "f_stop": 2,
    "keys": [{"t": 0, ..., "lens": 85, "focus_on": "bee"}, {"t": 1.2, ..., "focus_on": "bee"}, {"t": 2.0, ...,
    "focus_on": "dog"}]}` holds on the bee and pulls to the dog between 1.2 and 2.0 s. Godot can blur a background only
    so far (a disc about 140 px wide), less than a real macro lens.
  * A `meadow` on the scene's environment (tools/meadow.py) is thick grass and flowers that move in the place's `wind` and let
    the low sun through, planted round the stage centre: `{"size_m": 24, "blades_per_m2": 300, "height_m": 0.35,
    "flowers_per_m2": 3, "grass": "#4f7f2a", "tip": "#c9d87a", "bloom": ["#f4f1e6", "#f2c94c"]}`, every key optional. Set
    pieces keep a bare circle; past 6 m from the camera fewer blades are planted. A camera in the grass (z 0.3 m, a
    `focus_on` and `f_stop` 2 to 4) gives the macro look. Measured: 1.26 s a frame at 960x540 with about 62,000 blades.
  * `mist` on an environment, or on one scene (which wins; `false` clears it), is mist with shafts of sun (tools/mist.py):
    `{"density": 0.03, "height_m": 5, "shafts": 4}`, and `color`. It is thick at the ground and thins out upwards; the sun's
    shadows through it make the shafts, so look toward the sun past trees or set pieces (`sun_from` "back"). It needs
    Forward+, which the shot then takes. Measured: 0.75 s a frame at 960x540.
  * `rain` on an environment, or on one scene (which wins; `false` clears it), is rain worked out from the shot's time
    (tools/rain.py): `{"rate": 90, "speed_mps": 7, "drop_mm": 2, "area_m": 10, "lying_on": ["leaf"]}`. Streaks fall in a box
    round what the camera looks at, each drop makes a crown where it lands on the ground and rings where it lands on a pond (a
    set piece with `water`), and the upward faces of the `lying_on` set pieces have clear drops on them. Measured: 0.71 s a
    frame at 960x540 with 1,300 drops falling at a time.
  * `motion_blur`: sub-frames averaged into each frame (4 is plenty), with a shutter of half a frame. The render takes
    that many times longer (measured: 0.34 s a frame plain, 1.07 s with the lens and 4 sub-frames, at 480x270).
  * `transition`: the join into the next scene, as in `scenes.v1` (`cut`, `dissolve`, `fadeblack`, `whip`, `flash`,
    `wipe-left` and the rest) with `length_s`.
* Scene length comes from the narration: the voice is made first, and each scene lasts its narration plus `hold_s`.

## Things in people's hands

A prop with a `grip` can be carried, picked up, put down, given and thrown. The arms are posed to its grip points on top of
whatever the person does, so it works with every walk and style. Only people built by sheet3d have the hands for it.

* On the prop: `"grip": {}` finds the hands from its size (two for a big one). Or say it: `at` is `top` (a handle), `middle`,
  `low` or `sides`; `carry` is `low` (a bucket), `raised` (a lantern), `upright` (a torch) or `front` (a box); `side` is `r` or `l`.
  `"hands": 2` on something long means both fists on its handle (a big sword, a pole).
* Who has it when a scene starts: `"holds": ["lantern"]` on the cast entry, or on the character for every scene. Two things,
  `"holds": ["sword", "lantern"]`, go one in each hand, the first in the right one unless `side` says otherwise. Something that
  takes both hands leaves no room for a second one.
* What happens to it, in `actions`:

```json
{"id": "sam", "at": [-1.4, 0], "move_to": [1.2, 0], "actions": [
  {"do": "pick_up", "prop": "box", "during": [0.0, 0.3]},
  {"do": "put_down", "prop": "box", "during": [0.7, 1.0]}]},
{"id": "box", "at": [-1.1, 0]}
```

  Also `{"do": "give", "prop": "box", "to": "mia"}` and `{"do": "throw", "prop": "ball", "to": [2, 0]}`. With `"to": "mia"` it
  flies at her chest, bounces off, and she flinches; nobody catches it. (`with` names another
  throwing movement; a box held at its sides is pushed off from the chest with both hands). Any other clip done with it in the hand takes `prop` too:
  `{"do": "sword_attack", "from": "script", "prop": "sword"}`.
* A prop on a table: `"up_m": 0.4` on its cast entry, or on `put_down`.
* `during` says when it begins; it then takes the time it needs, about 2.5 to 3 s for something on the ground. Give the
  scene enough `hold_s`. A pick-up before a walk holds the walk back.
* The person is moved and turned so that the prop is within reach; the shots step says so when that is far.

## Pages, layouts, cards and several voices

These came from the story channel's own stages (`story-channel/long1`), made generic. Example:
`projects/how_it_travelled/script.json`.

* **Times.** Anything that appears takes `on_word` (a word of the scene's narration, as written, or `{"word": "to",
  "nth": 2}`), `t` (a fraction of the scene) or `at_s` (seconds into it). `until_word` or `until_t` takes it away.
* **Several voices.** `vo` can be a list of lines, `[{"who": "Hare", "text": "..."}]`, with `voices` at the top
  (`{"Narrator": "am_michael", "Hare": "af_heart"}`). Each line is levelled to the same loudness (BS.1770, as a
  loudness meter reads it). Kokoro voices that carry well: `af_heart`, `af_bella` (bright), `am_michael`, `am_fenrir`,
  `bm_george`; `af_nicole` is a whisper and `am_onyx` very dark, so keep them for a reason. A character built
  from pictures moves its jaw on its own lines' words and blinks; its lines are found by `who`: the character's own
  `"who"` field (`"who": "Hare"` on Shashaka the rabbit), else its id, else a word of its name ("Lion" for "Bhasuraka
  the lion king"). Its talk clip then runs while it speaks, whatever `talks` says. A cyclops takes `"eyes": 1`.
* **`"kind": "page"`** needs no environment or camera, only `page`:
  * `map`: hand-drawn Natural Earth land on parchment. `places` (top level) names places by `[longitude, latitude]`.
    `view` moves the camera: `[{on_word, center: [lon, lat], span_deg}]`, where `span_deg` is how many degrees of
    longitude fit across the frame. `pins` `{place, label, side, icon, on_word}`, `routes` `{from, to, on_word, draw_s}`
    (`to` can be a list, with one word each), `labels` (paper tags) `{text, at, on_word, until_word, dx, dy}`, `rivers`,
    `note`, and `ending` (`{on_word, glow_word}`: the routes glow and the land sinks into night). Scenes with the same
    `map_id` share one map: what earlier scenes drew is still there, and the camera starts where it stopped.
  * `words`: up to six short lines on cards, each drawn on its word: `lines: [{text, on_word, style}]`, `title`.
  * `strip`: two to four sketches in a row with captions and stamps: `panels: [{doodle, caption, on_word, stamp:
    {text, on_word}}]`.
  * `end_card`: a line and a frame for each of the platform's end-screen items: `text`, `slots`. A slot is its caption,
    or `{"text": ..., "doodle": "croc"}`; each frame shows a sketch of its story, found from the caption's words when no
    doodle is named. `"guides": true` draws only dashed frames, as guides for placing the end-screen items. Give it
    `hold_s` of 5 to 20 seconds.
  * `html`: your own page (`src`, next to the script) that follows `tools/capture.mjs`'s contract; it is sent the
    words' times.
  * `background`: `parchment`, `cream`, `night` or `palm`.
* **`"kind": "layout"`** shows other scenes' clips over this scene's paper: `layout: {type: split | columns | triptych,
  panels: [scene ids], reveal_on_word: [one word per panel]}`. Each panel shows that scene's own part as rendered,
  without its cards and effects (`"with_fx": true` keeps them), and holds its last frame if it is shorter. A split or
  columns panel of a 3D scene frames its cast by itself (smaller, down to 0.55, if the cast is wider than the panel);
  write a panel as `{"scene": "s02", "focus": 0.4, "zoom": 0.8}` to frame it by hand (focus: the picture's x, 0 to 1,
  put in the panel's middle).
* **`cards`** on any scene: hand-drawn cards that draw themselves on, then wobble: `{text, style, doodle, on_word,
  until_word, at, width}`. `style`: `cream`, `amber`, `green`, `palm`, `night`, or a sticky note (`note_yellow`,
  `note_blue`, `note_pink`). `doodle`: `halfway`, `question`, `pothi`, `jackals`, `crows`, `lion_hare_well`,
  `tortoise_monkey`, `croc`, `firefly`, `car`. `at`: `center`, `top`, `bottom`, `left`, `right`, the four corners, or
  `[x, y]` as fractions. Cards land in the scene's EffectCraft project as `auto_card_<n>`, so you can move them there.

## Prompt: turn a story idea into a script

Paste this into an AI chat with your idea at the end. Check the result with `script3d.py check`.

```
You write video scripts as JSON in the format "video_script.v1" for a pipeline that builds 3D models from pictures and
renders the story in Godot. Answer with the JSON only.

Rules:
- 6 to 12 scenes; narration of 1 to 3 short sentences each, about 150 words a minute in total. Simple, warm, spoken
  English. No brand names, logos or real people.
- Characters: id (lower case, _), name, kind "biped" (walks upright, even an animal), "quadruped",
  "legless" (fish, snakes) or "many-legs" (spiders, crabs, insects, octopuses), height_m, look,
  clothes, hair_or_fur, tail, wears and holds (prop ids), notes. Concrete colours and shapes; manes, hair and fur kept
  short and close to the body; clothes fitted, no long capes or loose sleeves. Or "shelf": one of the ready characters
  (tools/shelf.py list) when one fits: it needs no pictures.
- Props: id, name, height_m, look (solid shapes, no open arches or thin gaps), goes_on ("<character id>, head" or
  "<character id>, grip_r") when worn or held.
- Environments: id, name, biome (tropical | temperate | alpine_timberline | arid_oasis), terrain (gentle | hilly |
  mountain), water (true/false), tree_density (0-2), clearing_m (10-16), time_of_day (morning | noon | golden_hour |
  dusk | night), sky (clear | fair | cloudy | overcast), look, seed, set_pieces. A set piece is {id, name, at: [x, y],
  face_deg} plus either "rock": granite | sandstone | limestone | basalt | slate with size_m, or "sculta": a short model
  in the sculta language (units("m"); prims box, cyl, pipe, cone, sphere; ops move, rot, bevel, mat(name, color=(r,g,b))),
  standing on z = 0 and centred on x = y = 0.
  An environment may have meadow {size_m, blades_per_m2, height_m, flowers_per_m2, grass, tip, bloom: [colours]} (thick
  grass and flowers in its wind; all keys optional), mist {density, height_m, shafts, color} and rain {rate, speed_mps,
  drop_mm, area_m, lying_on: [set piece ids]} (a scene may have its own of either, or false) and wind {mps, toward_deg, gusts}.
- A scene may instead be "kind": "page" with page {type: map | words | strip | end_card, ...} (no environment, cast or
  camera), or "kind": "layout" with layout {type: split, panels: [two scene ids]}; any scene may have cards [{text,
  style, on_word, at}]. Use pages for history, places and lists, 3D for the story itself.
- Scenes: id ("s01"...), beat, environment, vo, on_screen_text, hold_s, vfx [{type: splash | ripples | dust | sparkle |
  glow | flash | rain | snow, at: id or [x, y], up_m, t: fraction or [start, end], size_m}] (only where the story has
  one), cast [{id, at: [x, y], face_deg, move_to,
  move: [start, end], turn_to_deg, talks: [start, end] while that character speaks}], camera {shot: establishing | wide | two_shot | medium | close | over_shoulder |
  orbit, on: [ids], from: id (over_shoulder only), side_deg, push, focus_on: id, f_stop, motion_blur: 4}, transition {type, length_s}.
- The stage: metres, the camera starts at -Y looking toward +Y, +X is screen right. face_deg 0 = facing the camera,
  90 = facing right, -90 = facing left, 180 = away. Keep the action within 8 m of the centre; characters who talk face
  each other (about 70 and -100); walks of 3 to 6 m.
- Vary the shots: open on an establishing shot, use medium and close shots for feelings, over_shoulder for talk, an
  orbit or establishing shot to end. Use the same few places across scenes.
- Top level: "format": "video_script.v1", id, title, style (one line, used in every picture prompt, e.g. "stylised 3D
  render, smooth shapes and clean colours, like a 3D animated film"), fps 24, voice "am_michael". Leave "renderer" out
  (the default, compatibility, is the fast one).

My idea:
```

## What v1 does not do yet

* Every character gets idle, walk (three speeds) and talk clips made from its skeleton (`tools/rig_clips.py`); the shot
  picks the walk nearest the move's speed. There is no mouth movement, no turning on the spot with steps, and feet can
  slide a little when the move's speed falls between the three walks.
* Effects are drawn over the picture, so nothing in the shot can pass in front of them. A splash hides its drops below
  the near edge of the water to make up for this; dust behind a character still shows over them. They follow points,
  not shapes: no fire on a body, no water that fills a container.
* Map pages draw land only, no modern borders. They film at about 0.14 s a frame while the camera holds still and
  0.5 to 0.7 s while it moves (Chrome on the CPU); a 10-scene, 80-second story took about 13 minutes of filming.
* Pages are drawn by rule: the doodles are the ten in `tools/story/cardlib.js`. A new doodle is code, added there.
* rootcause has no Indian tree species; the tropical forest uses beech and banana trees.
* One stage per environment: every scene in a place shares the same flat spot, about 30 m across.
