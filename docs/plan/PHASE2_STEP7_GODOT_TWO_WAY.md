# Phase 2, step 7: Godot two-way editing

Done on 20 Dec 2026 India time (19 Dec UTC), branch `linux-validation`. How to use it: `studio/tools/previz2godot/EDITING.md`.

## The problem

previz2godot bakes every frame of every move into `ShotAnimation`, so a Godot render matches the spec frame for frame.
That also means a shot has hundreds of keys per object, and an edit to them in Godot could never be written back as a
spec change. Phase 1 found this the biggest missing piece of SAI's "every edit flows back to the project files" rule.

## The answer: an edit layer, the spec stays the source

| Piece | File | What it does |
|---|---|---|
| Edit layer | `godot_addon/build_scene.gd` | Every built shot gets `EditKeys`: a Marker3D per camera key and look-at point, and per key of every move (`Keys_<object>/pos`, `/rot`), each with a `key` meta (t, easing, lens, roll). Markers show only in the editor. |
| Reader | `godot_addon/export_edits.gd`, `export_edits_cli.gd` | Reads the layer and every spec object's own transform from the open or saved scene. |
| Writer | `godot2spec.py` | Turns that back into Z-up spec values, keeps only real changes, writes the shot spec and the project's edit file, and can rebuild the shot. Untouched rotations keep their exact value; turned ones are unwrapped to the nearest turn. |
| Editor button | `godot_addon/editor_plugin.gd`, `plugin.cfg` | Project > Tools > Save shot edits (and rebuild): save, write back, rebuild, reopen. script3d's Godot projects turn the plugin on. |
| Keeping edits | `tools/script3d.py` (`apply_edits`) | When the shots are regenerated from the script, the edits in `projects/<id>/edits/<scene>.json` go back on top, with key times scaled if the narration changed the scene's length. |
| Test | `tests/test_godot_twoway.py` | Unchanged scene reads back as no change; camera key moved, key added, lens changed, still object moved and turned, one move key moved: all come back right; edits survive a regeneration; rebuilt scene reads back clean. 2 tests, 2.6 s. |

Also fixed: `paths_player.gd` named a function `ease`, which Godot 4.8 refuses (it is a built-in), so the editor
failed to load the addon. It is now `ease_named`.

## Tested on the lion and rabbit shots

* All eight shots read back as **no changes** straight after building (the walks' unwrapped turns included).
* Scene s04, edited the way a person would in the editor: the first camera key moved, a camera key added at 4 s, the
  last key's lens changed to 50 mm, a rock moved 1.5 m and turned 30 degrees, the lion moved half a metre, the
  rabbit's walk made to end 1 m further left. godot2spec.py found exactly those 5 changes, wrote them, and rebuilt.
* Regenerating every shot from the script kept all of them (the regenerated s04 spec equals the edited one).
* Rendered before and after: `img/twoway_s04_before_after.jpg` (left before, right after; top first frame, bottom
  frame 200).

The test edit itself is not kept in the project, so the lion and rabbit video stays as it was.

## Limits

* Changes typed straight into `ShotAnimation`'s baked tracks are not read back (they are lost at the next rebuild).
  Use the markers.
* Scale keys, new nodes, lights and materials are not read back.
* A moved object keeps its height; on a slope, adjust it so it sits on the land.
* The editor button runs Python from `addons/previz2godot/tools.json` (written by previz2godot.py), so the machine that
  built the shot has to be the one that saves the edits, or that file needs the local Python's path.
* Tested headless and through the editor's script loading here; the menu button itself needs a person to click it, so
  try it once on Windows.
