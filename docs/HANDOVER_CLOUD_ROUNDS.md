# Hand-over from the cloud rounds

Some rounds of video-lab run in a Linux cloud session and some on SAI's Windows computer. After every commit the cloud
session pushes, it adds a section here, newest first, so a session on SAI's computer can carry on without asking. Each
section says what changed, what the desktop has to do or check, and whether a zip of files outside git goes with it
(SAI keeps those zips; the desktop session unpacks one only where its section says so).

To pick up: `git fetch origin && git checkout linux-validation && git pull`, then read the newest section here, then
`docs/DECISIONS.md` ("What has to be done next").

## Round 29 (22 Dec 2026): the arms' depth from the 45 degree pictures, DECISIONS row 15b-16 step 2 (first part)

Commit: `sheet3d: read the arms' depth from the 45 degree pictures (row 15b-16, step 2)`.

- What changed: `sheet3d/src/prep.rs` (`angled_depth`, and `predicted_rows` taken out of `angled_agreement`, which
  works as before), `sheet3d/src/script.rs` (`arm_depths`: each point of the arm's line, the wrist, the fingertip and the
  elbow bone take the depth the angled pictures agree on), `studio/tests/test_arm_middle.py` (the walker's arms hang
  behind the shoulder), DECISIONS, the round 29 notes.
- Programs: `sheet3d/bin/windows/sheet3d.exe` and `sheet3d/bin/linux/sheet3d` rebuilt, in git.
- For the desktop to do: nothing required. Characters whose 45 degree pictures disagree (all of SAI's drawn ones so far)
  build exactly as before. To see the change: build `projects/cc0_sample` and look from 45 degrees, or rebuild a
  character from repainted pictures (`sheet_pictures.py repaint`) and compare with `match_views.py`.
- Files outside git: none. `arms_depth_round_29.zip` (SAI's project files) has the before and after numbers and
  pictures, for reference.
- Left open: the back of the shoulder where the arm meets the body, and the legs below the knees, still miss at 45
  degrees; a small step can show at the top of the arm where its depth changes from the body's.

## Round 28 (22 Dec 2026): hands and sleeves, DECISIONS row 15b-20

Commit: `sheet3d: arms follow their middle; the outline's own hand is cut away whole (row 15b-20)`.

- What changed: `sheet3d/src/script.rs` (the arm's line follows the arm's middle in the front picture, a point every 2%
  of the height; the elbow bone and the wrist move there; everything past the wrist is cut away in a deep box before the
  built hand goes on), `sheet3d/src/skel.rs` (`arm_mid`, used by script.rs; the skeleton itself is built as before),
  `studio/tools/model_views.mjs` (`--hand`, `--centre`), `studio/tests/test_arm_middle.py`, DECISIONS, GET_EVERYTHING,
  HANDOVER_DESKTOP, the round 28 notes in `sheet3d/prompts/CHARACTER_SHEET_PROMPT.md`.
- Programs: `sheet3d/bin/windows/sheet3d.exe` and `sheet3d/bin/linux/sheet3d` are rebuilt from this source and are in
  git. Nothing to build on Windows unless you change the Rust code.
- For the desktop to do: rebuild any two-legged character whose model you keep (the sample person, the lion, the hare)
  and look at the hands and forearms: `node tools\model_views.mjs MODEL.glb --out hand.png --hand`. Run the test list in
  GET_EVERYTHING section 6 (it now includes `tests.test_arm_middle`).
- Files outside git: none are needed. For reference only, `hands_and_sleeves_round_28.zip` (from SAI's project files)
  holds the before and after picture of the sample person, the match scores and this commit as a patch.
- Left open (row 15b-20): a thin rod under each upper arm (the upper-arm bone's own flesh, where the straight bone
  leaves the arm as it bends up into the shoulder), a small ledge where the round arm sections start below the armpit,
  green patches from the waistcoat on the upper arms.
