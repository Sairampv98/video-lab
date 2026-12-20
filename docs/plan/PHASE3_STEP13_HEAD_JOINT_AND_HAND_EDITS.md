# Phase 3, step 13: the head joint at the chin, and hand edits in Blender (20 Dec 2026)

SAI asked for the head joint fix, and for a way to "knife up the mouth and fingers or any surface" by hand, add points
to animate, and hand them to the LLM for animation. SAI tests it on Windows; the steps are at the end.

## Head joint (sheet3d)

`skel.rs`, two-legged builds: the `head` bone now starts at the top of the neck (the narrowest point under the head,
about the chin) and the `neck` bone ends there. Before, the head bone started half way up the head, so the face was
skinned to the neck and the head turns missed it. On the lion the head bone now moves 15,233 points of the mesh
instead of 4,823. The face painting still starts where it did (`script.rs` measures from the old place).
Four-legged builds are unchanged (no four-legged pictures to test on yet). `bones.py face` still moves the head joint
further down when the face hangs lower (the lion's mane hides its neck).
Rebuilt: `sheet3d/bin/linux/sheet3d` and `sheet3d/bin/windows/sheet3d.exe`.

## Hand edits that last (tools/model_edit.py)

- `model_edit.py open SCRIPT CHARACTER --out OUT` copies the character as the models stage left it before props and
  clips (`OUT/work/models/<id>/rigged.glb`: jaw, eyes and mouth already in) to `projects/<id>/models_edit/<id>.glb`,
  saves it as `<id>.blend` and opens Blender on it. Every Ctrl+S in Blender writes the `.glb` again.
- The models stage uses `models_edit/<id>.glb` in place of the sheet3d build and the bone spec, then attaches props
  and makes the clips as usual. If the `.blend` is newer, it writes the `.glb` from it first (Blender with no window).
- `model_edit.py drop` puts the edit aside in `models_edit/_old/`; the next run builds from the pictures again.
  `status` lists the edits.
- The review desk's Edit button on a character in the models stage now opens it this way.
- `models_edit/` is in `.gitignore`: it is made from your pictures and the repo is public, so it stays on your computer.

## Animating the points you add (for the LLM)

- `bones.py list MODEL.glb` lists every bone with where it is and how much mesh it moves: an LLM reads this.
- `"moves"` in the bone spec (`projects/<id>/bones/<id>.json`) swing any bone in the clips:
  `{"bone": "ear_l", "clips": "all" | ["idle", "talk"], "axis": [x, y, z], "deg": 15, "cycles": 2, "phase": 0, "hold": 0}`.
  The axis is in the character's space (+X forward, +Y up, -Z its left) and is turned into the bone's own frame, so a
  bone added in Blender with its own rotation still swings the right way. `rig_clips.py --moves FILE` does it.
- A jaw or eyes named `jaw`, `eye_l`, `eye_r` or `eye` count as face joints even when Blender drops their extras.
  The Godot face player now finds the jaw's side axis in the jaw's own frame too.

## Tested here

- `tests/test_bones.py` 8 tests (new: a move swings an added bone only in the clips named; a jaw is found by its name;
  hand-edit files are found and dropped), `test_rig_clips`, `test_review`: all pass.
- The models stage with a hand-edited lion in `models_edit/`: used in place of the build, crown attached, clips made,
  face joints found. Blender itself is not on this cloud computer, so the Blender part is SAI's test.

## How SAI tests it on Windows

From `C:\Users\user\work\video-lab\studio`, on branch `linux-validation`, Python as `..\.venv\Scripts\python.exe`
(written `PY` below), and OUT is `D:\video-studio-out\projects\how_it_travelled`:

1. `git pull`, then `PY -m unittest tests.test_bones tests.test_rig_clips` (should say OK).
2. Head joint: `PY -I tools\script3d.py models projects\how_it_travelled\script.json --out D:\video-studio-out\projects\how_it_travelled --force`
   then `PY -I tools\bones.py list D:\video-studio-out\projects\how_it_travelled\work\models\bhasuraka\model.glb`.
   The `head` line should say about y 1.80 (it was 1.95). Then
   `PY -I tools\bones.py picture D:\video-studio-out\projects\how_it_travelled\models\bhasuraka.glb --out face.png --bones --jaw 1 --blink 1`
   and open `face.png`: mouth open and dark, eyes shut.
3. Blender: check `BLENDER=` in `studio.env` points at your blender.exe. Then
   `PY -I tools\model_edit.py open projects\how_it_travelled\script.json bhasuraka --out D:\video-studio-out\projects\how_it_travelled`.
4. In Blender, cut: click the lion's body, Tab (Edit Mode), K (Knife), click along the line you want, Enter, Tab.
5. Add a bone: click the armature, Tab, click the `head` bone, E to pull a new bone out, F2 to name it `ear_l`, Tab.
6. Give it mesh: click the body, Tab, select the ear's points, then Object Data properties > Vertex Groups > + , name
   the group `ear_l` exactly, Weight 1, Assign, Tab. (Weight Paint mode works too.)
7. Ctrl+S. Blender's console says `video-lab: wrote ...models_edit\bhasuraka.glb`.
8. Add to `projects\how_it_travelled\bones\bhasuraka.json`, after `"ops": [...]`:
   `"moves": [{"bone": "ear_l", "clips": "all", "axis": [1, 0, 0], "deg": 15, "cycles": 2}]`
9. `PY -I tools\script3d.py models ...` (as in step 2, without `--force`): it should print
   `MODEL bhasuraka: hand edit bhasuraka.glb`, and the CLIPS line should end with the moves counted.
   `PY -I tools\bones.py list projects\how_it_travelled\models_edit\bhasuraka.glb` lists `ear_l`.
10. To see it move: `PY -I tools\pipeline.py run projects\how_it_travelled\job.json --from shots --review stop`, or the
    review desk. To undo: `PY -I tools\model_edit.py drop projects\how_it_travelled\script.json bhasuraka`.
