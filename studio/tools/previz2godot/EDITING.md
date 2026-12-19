# Editing a shot in Godot and saving it back

A shot built by previz2godot is baked: every frame of every move is a key in `ShotAnimation`, so that frame f in Godot
is exactly frame f of the spec. Baked keys are hard to edit by hand, so each shot also carries an **edit layer**, and
the shot spec stays the one source of truth. You edit the layer in Godot; godot2spec.py writes your changes into the
spec (and the project's edit file); previz2godot rebuilds the baked animation from the spec.

```
script.json --script3d shots--> shotspec.json --previz2godot--> shot.tscn (baked + EditKeys)
     ^                               ^                                |
     |                               +------ godot2spec.py <----------+  you move markers and objects in Godot
     +-- projects/<id>/edits/<scene>.json (kept edits; script3d puts them back on every regeneration)
```

## In the editor

Open the project (for a video script: `$STUDIO_OUT/projects/<id>/godot/project.godot`) and a shot (`shots/s03.tscn`).

| To change | Do this in Godot |
|---|---|
| where something stands still (a rock, a tree, a character who does not move in this shot) | select its node and move, turn or scale it; hide it with its eye icon |
| the camera | move the markers under `EditKeys/Camera` (where the camera is at each key) and `EditKeys/CameraTargets` (what it looks at); edit a marker's `key` meta in the Inspector for its time `t` in seconds, `lens` in mm, `roll` and `easing` |
| a move | move the markers under `EditKeys/Keys_<object>/pos` (where the object is at each key) or turn the ones under `rot` |
| add a key | duplicate a marker (Ctrl+D) and set its `t`; for the camera, duplicate the matching target marker too, with the same name |
| remove a key | delete the marker |

Then **Project > Tools > Save shot edits (and rebuild)**. It saves the scene, writes the changes into the shot spec
and `projects/<id>/edits/<scene>.json`, rebuilds the shot and reopens it, so the playback matches your edits. The
Output panel lists every change it kept. To render: `python -I tools/script3d.py render SCRIPT --out OUT --only s03`.

The same from a terminal, on a saved scene:

    python -I tools/previz2godot/godot2spec.py --scene res://shots/s03.tscn --project OUT/godot --rebuild [--dry-run]

## What is and is not read back

* Read back: still objects' position, rotation, scale and visibility; camera keys (position, look-at, time, lens,
  roll, easing; added and removed keys); `pos` and `rot` keys of moves (position, rotation, time, easing).
* Not read back: changes made directly to `ShotAnimation`'s baked tracks, scale keys, new nodes you add, lights and
  materials (the look comes from `shot_look.gd`). godot2spec.py ignores them, so they are lost at the next rebuild.
* Rotations come back as the spec's Euler angles; a key you did not touch keeps its exact value, and a turned key is
  unwrapped to the nearest turn of its old value, so a 250 degree turn does not become -110.
* A moved object keeps its height. On sloping ground, raise or lower it yourself so it sits on the land.
* When the script changes a scene's length, script3d scales the kept edits' key times to the new length.
* To drop your edits for a scene, delete `projects/<id>/edits/<scene>.json` and run the job `--from shots`.

`tests/test_godot_twoway.py` checks all of this: an unchanged scene reads back as no change, every kind of edit
comes back with the right values, the edits survive a regeneration, and the rebuilt scene reads back clean.
