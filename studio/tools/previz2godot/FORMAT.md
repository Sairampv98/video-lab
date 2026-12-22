# previz2godot: the shot spec and how it maps to the previz and to Godot

One JSON file, the **shot spec** (`shotspec/1`), describes a 3D shot: objects, keyframes, camera, character clips,
text labels and timed events. Two stages read it through one Python module (`shotspec.py`), so they cannot
disagree about where anything is at any time:

| Stage | Command | Output |
|---|---|---|
| previz (cpp-motion-guide) | `spec2cmg.py render SPEC --pass guide\|wire\|depth\|ids --out X.mp4` | a per-frame bake (`.ssb`) played by one generic film (`cmg_film/film.cpp`); no rebuild when the spec changes |
| Godot 4.8 scene | `previz2godot.py SPEC --project P [--models]` | `P/shots/<id>.tscn`, `P/shots/<id>.godot.json` (the dense bake), `P/shots/<id>.paths.json`, the addon in `P/addons/previz2godot/` |
| Godot render | `render.py --project P --shot <id> --look pretty` | Movie Maker PNG frames or AVI, timed |
| equivalence check | `compare.py SPEC --project P` | per-colour IoU of the previz ID pass against a Godot flat-matte render |

Nothing in these tools knows what a shot is about. A shot for any video is a new spec file; `round3/e01-01/make_spec.py`
is one example that writes a spec from a scene in an episode script.

## Conventions

* Z up, metres, right-handed (the scripts' and sculta's convention). Godot and cpp-motion-guide are Y up: a point
  (x, y, z) becomes (x, z, -y); a scale (sx, sy, sz) becomes (sx, sz, sy); a rotation R becomes M R Mᵀ with
  M = [[1,0,0],[0,0,1],[0,-1,0]].
* `rot` is Euler degrees, X then Y then Z about the parent's axes (R = Rz·Ry·Rx, Blender's `XYZ`).
* An object's origin is its **pivot**: rotations and scales act about it. Stand-in shapes are placed relative to it.
* A key's easing shapes the move **from** that key **to** the next. `step` holds the value until the next key (a cut).
  Values between keys are interpolated per component (rotations per Euler component). Easings: `linear`, `step`,
  `in_out_sine`, `in_out_cubic`, `in_out_quad`, `in_cubic`, `out_cubic`, `out_back`, `out_bounce`.
* `lens` is millimetres on a 36 mm-wide sensor: horizontal field of view = 2·atan(18 / lens). In Godot the camera uses
  `keep_aspect = KEEP_WIDTH`, so `fov` is that horizontal angle at any output size.
* Frame f (0-based) shows time f / fps.

## Spec fields and where each one goes

| Spec field | Previz (cpp-motion-guide) | Godot scene |
|---|---|---|
| `id`, `fps`, `duration_s` | bake header (fps, frames = round(duration × fps)) | root `Node3D` named `id` with `shot_driver.gd`; `fps`, `frames`, `shot_name` exported; Animation length = frames / fps, step 1 / fps |
| `objects[].name`, `parent` | flattened: each shape gets its world matrix per frame | one `Node3D` per object, same name, same parent chain |
| `objects[].pos/rot/scale` | part of the world matrix | node `position`, `quaternion`, `scale` (converted to Y up) |
| `objects[].group` | ID-pass matte colour (`matte(g)` in the engine) | `previz_group` meta on each stand-in mesh; `shot_look.gd --look ids` paints the same colours |
| `objects[].shapes[]` (`box`, `ball`, `cyl`; `size`, `at`, `rot`, `color`) | box, ball (radii = size / 2), tube along local Y (radius = d / 2, length = h) | `StandIn/ShapeN` as `BoxMesh`, `SphereMesh` (scaled), `CylinderMesh`; `StandardMaterial3D` in `color` |
| `objects[].model` `{"glb", "node"}` | ignored (the previz draws the stand-ins) | with `--models`: the named mesh of the GLB, saved as `shots/parts/<glb>__<node>.res`, as child `Model`; the GLB part's origin must be the object's pivot (sculta: `\| pivot((x, y, z))`); `StandIn` is hidden |
| `objects[].model` `{"glb"}` (no node) | ignored | the whole GLB scene instanced as child `Model` |
| `objects[].model` `{"glb", "scale"}` | ignored | the instanced `Model` scaled uniformly (a stock character resized to the height the shot was staged for) |
| `objects[].model` `{"glb", "material": {"color", "roughness"}}` | ignored | one StandardMaterial3D override on every mesh of the model (plain clay instead of its texture) |
| `objects[].model` `{"glb", "clear": true}` | ignored | its meshes throw no shadow (a splash: see-through surfaces would throw the shadow of a solid one) |
| `objects[].clips` `{"key": "AnimationName"}`, `xfade`, `loop_clips` | ignored (stand-in arms carry the motion instead) | `AnimationTree` beside `Model`: a blend tree with one `AnimationNodeTransition` called `Clips`, one input per key, cross-fade `xfade` s; looping inputs for `loop_clips` |
| `objects[].stand_in_for` | drawn | hidden when the named object has a model (the model replaces it); shown again by the `ids` look |
| `objects[].hidden_in_previz` | not drawn | drawn |
| `objects[].meta` | ignored | `shotspec` meta on the node (for example `{"sim": "paper"}` for phys-presets) |
| `objects[].props` `{"key": value}` | the rest value of a `set:key` track | node metadata `key` (an `offset` list is converted to Y up) |
| `objects[].follow` `{"anchors": [names]}` | the object's world transform is the weighted blend of the anchors' world transforms: position = weighted mean + `set:offset`, rotation = normalised weighted quaternion sum (signs aligned to the first anchor with weight above 0); weights are the `set:w_<anchor>` values; with all weights 0 the object keeps its own transform | `follow_anchors.gd` on the node (group `shot_follow`, `update_now()` each frame, after the AnimationTree) |
| `objects[].rig` `{"arms": [{"side", "target", "pole", "contact", "upper", "lower", "hand"}], "look": {"bone", "target", "limit_deg"}}` | ignored (the stand-ins carry the motion) | on the character's `Skeleton3D`: per arm `HandPrep_<S>` (HandRig3D: finger curls from `curl_*` metadata, works out where the wrist must go so the `contact` point lands on the target), `ArmIK_<S>` (TwoBoneIK3D to `IK_Wrist_<S>`, pole node), `HandOrient_<S>` (turns the hand to the target frame, part of the twist on the forearm), a `Hand_<S>` BoneAttachment3D with the contact node; `LookAt` (LookAtModifier3D). The skeleton is advanced by the shot driver (manual callback mode) |
| `objects[].attach` `[{"bone", "name", "offset": [x, y, z]}]` or `[{"bone", "name", "at_rest": [x, y, z]}]` (on a character object with a skinned `model`) | ignored | for each entry a `BoneAttachment3D` "Attach_<name>" on the model's `Skeleton3D` (`bone_name` = bone) with a child `Node3D` <name> at `offset` in the bone's own space, or at the point `at_rest` of the skeleton's rest space (Godot axes, metres); it moves with the animated bone, so other nodes can follow it (phys-presets meta `grab_with` / `hinge_follow`: a page or cover follows a fingertip) |
| `tracks[]` `pos` / `rot` / `scale` | evaluated per frame into the bake | **dense** `position_3d` / `rotation_3d` / `scale_3d` tracks: one key per frame, evaluated by `shotspec.py`, quaternions kept on one hemisphere |
| `tracks[]` `visible` | per-frame visibility in the bake | discrete `visible` value track with the spec's keys |
| `tracks[]` `clip` | ignored | discrete value track on `AnimationTree:parameters/Clips/transition_request` |
| `tracks[]` `set:<key>` (numbers or lists) | evaluated like any track; read by `follow` (weights, offset) | dense value track on `<node>:metadata/<key>` (continuous) |
| `camera.keys[]` (`position`, `target`, `lens`, `roll`, `easing`) | per-frame camera in the bake | `ShotCamera` (`Camera3D`, `KEEP_WIDTH`) with dense position, rotation and `fov` tracks; `ShotTarget` (`Node3D`) follows the look-at point (the `pretty` look focuses depth of field on it) |
| `labels[]` (`object`, `name`, `text`, `at`, `rot`, `height`, `font`, `color`, `shaded`) | not drawn | `Label3D` child of `object`: the label's local +Z is its normal (spec `rot` 0 = text lying flat, reading from -y); `pixel_size` = height / (0.727 × 96) so the capital height is `height` metres with Inter; unshaded unless `"shaded": true` |
| `events[]` (`t`, `name`, extra fields) | ignored | `events` meta on the root; `shot_driver.gd` emits `shot_event(name, t)` when a frame passes it (the mix and SFX tools read the same list from the spec) |
| `floor`, `floor_color` | ground quad (group 0) | `Floor` plane in the group `shotspec_floor` (the `pretty` look turns it into a shadow catcher) |
| `palette` | not used | `palette` meta on the root |

## Why dense keys

The spec's easings (`out_back`, `in_out_cubic`, ...) are not Godot's interpolation modes, and Godot interpolates
rotation tracks with quaternion slerp where the spec interpolates Euler components. Baking one key per frame from the
same evaluator the previz uses makes the two **equal by construction** at every frame. A 29-second shot with 13 tracks
and the camera is about 11,000 keys and a 310 kB `.tscn`, which is small. A sparse mode (spec keys only, with
Godot's cubic interpolation) would be easier to hand-edit in the editor but would drift from the previz between keys,
so it is not offered.

## Playing a built shot

`shot_driver.gd` (on the root) makes playback deterministic. On every drawn frame it:

1. seeks `ShotAnimation` to frame / fps (objects, camera, target, visibility, clip requests);
2. advances each `AnimationTree` by exactly 1 / fps (their process mode is manual);
3. sets `shot_time` on every node in the group `shot_time` (baked simulations such as phys-presets players);
4. emits `shot_event` for events inside the step.

Under Movie Maker (`--write-movie` with `--fixed-fps`), movie frame n is therefore shot frame (from + n) on any
machine. `--from N` pre-rolls the characters and simulations from frame 0, so a long shot renders in chunks that join
without a seam. `--to N` quits after frame N.

## Looks (`shot_look.gd`, an autoload)

The built scene has no lights and no environment. The look is a separate layer chosen on the command line, so the same
scene renders as a quick draft, the final beauty pass or the comparison matte:

| Look | What it adds |
|---|---|
| `plain` | flat cream background, one sun with shadows; drafts |
| `pretty` | STYLE.md's studio look: AgX, warm sun with soft PCF shadows, cool fill, SSAO, glow only above HDR 2.5, shadow-catcher floor, depth of field on `ShotTarget` |
| `ids` | black background, stand-ins unshaded in the previz group colours, models, labels and floor hidden, no anti-aliasing |

Options after `--`: `--look`, `--exposure`, `--sun`, `--bg-energy`, `--glow`, `--glow-threshold`, `--dof`, `--no-dof`,
`--pass alpha` (transparent background).

## paths.json

`previz2godot.py` also writes `<id>.paths.json`, the camera path in the owner's flythrough layout (one entry per shot,
Godot units, Y up), extended with lens and easing:

```json
{"_help": "...", "e01-01": {"title": "...", "seconds": 28.9, "fps": 24, "sensor_mm": 36,
  "keys": [[0.0, [x, y, z], [look_x, look_y, look_z], 50, "in_out_sine"], ...]}}
```

The owner's `flythrough.gd` reads `keys[i][0..2]` and ignores the extra fields, so it can play the path (with its own
Hermite smoothing). `paths_player.gd` plays it with the spec's easings, so the camera matches the shot exactly; use it
for game intros and attract loops.

## Limits (round 3)

* Stand-in primitives are box, ball and cylinder only; anything else enters as a model.
* Rotation keys interpolate Euler components, so a key pair more than 180° apart on one axis turns the long way, as
  written.
* Character clips are blended in Godot only; the previz shows stand-in limbs that the spec animates directly.
* The equivalence check compares stand-ins, not the final models (a model's shape is the modeller's choice).
