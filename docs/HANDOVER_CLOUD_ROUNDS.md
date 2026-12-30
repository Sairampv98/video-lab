# Hand-over from the cloud rounds

Some rounds of video-lab run in a Linux cloud session and some on SAI's Windows computer. After every commit the cloud
session pushes, it adds a section here, newest first, so a session on SAI's computer can carry on without asking. Each
section says what changed, what the desktop has to do or check, and whether a zip of files outside git goes with it
(SAI keeps those zips; the desktop session unpacks one only where its section says so).

To pick up: `git fetch origin && git checkout linux-validation && git pull`, then read the newest section here, then
`docs/DECISIONS.md` ("What has to be done next").

## Cloud batches, 29 December 2026, track E (75)

- 75 done: `studio/tools/gnm_body.py fit` fits GNM Body under a built person and writes it as a GLB of its own (64 joints under our
  names, 24 twist helpers; `twist` keys them for a clip). `setup` gets the 79 MB model from our release with `tools/deflate64.py`,
  no packages. Notes and figures: `docs/research/2026-12-28-laptop/BODY_75.md`. Nothing calls it, so every model is as before.
- Windows: run `tests/test_gnm_body.py`; with `GNM_BODY` set to the research folder's `gnm_body.npz` it also fits the real body.
- Open: slim fits look female (GNM mixes build and sex), the face stands out of the carved one, not in the shots yet.
- Pictures: video-lab-pictures `track-e/batch75/`.

## Cloud batches, 28 December 2026, track E (78)

- 78 done (46ffad2): the hands stay editable on a finished character. The edit file's `hands` section (char_edit.py) holds 27
  sliders, colours, one side only (`l`, `r`) and a Blender sculpt; `script3d.py models` makes the hands again from the kit after
  every build (`real_hands`). The desk's Models page has the sliders and a picture of the hand. Notes: `docs/research/2026-12-28-laptop/HANDS_78.md`.
- Without a `hands` section every model is the same as before, byte for byte (checked on the woman).
- Windows: run `tests/test_hand_kit.py` (about 70 s; its Chrome part needs node and the npm packages). Pictures: video-lab-pictures `track-e/batch78/`.
- Not started: 79, 74, 75, 76. SAI approves each batch before the next one.

## Cloud batches, 28 December 2026, track E (77, 73)

- 77: done by the research session (2965794 on research-face-hand: the finished face report and setup_research.sh); nothing pushed here.
- 73 done (e10af3d, 0f352d9): `studio/tools/hand_mesh.py put` puts astra-hand's mesh (kit in `studio/assets/hands`, MIT) on a rigged
  sheet3d model; `hand_views.py sheet|row` draws old and new hands in Godot. Notes and the triangle row: `docs/research/2026-12-28-laptop/HANDS_73.md`.
- Nothing calls the step yet, so every model stays as it was. Batch 78 adds the `hands` section of the edit file and calls it after the build.
- Sizes: film 8,000 triangles, game 2,000 (SAI to confirm from `track-e/batch73/row_rest.png` in video-lab-pictures).
- Open: a small bump at the thumb's base on the back after the thumb is turned in (`thumb_in`, `thumb_down`); rig_clips' fist stays loose
  (astra's `fingers_rps` frame 0 is the real fist); not looked at in motion. The kit is made by `studio/assets/hands/make_kit.py`
  from the research's driver output; it needs gltfpack from sheet3d's setup, only to make the kit again.
- Windows: run `tests/test_hand_mesh.py` with the others; hand_views.py needs Godot (xvfb-run on Linux without a display).

## Cloud batches, 26 December 2026, third session

- Done on cloud-batches: 37 (01bc578), 38 (9e48752), 48 (634a6b4).
- 37: inside a room, characters and furniture props stand on its floor (3 cm above the ground), not in it.
- 38: rain's "bead_mm" and "colour" in the script now work; rain without them is the same picture as before.
- 48: sheet3d's report warns in one sentence, with the next step (a sheet in the A pose), for crossed arms, a hand at the
  head or in a pocket, and legs in a step. The four CC0 people get no warning and build as before.
- Rebuild sheet3d.exe on Windows (skel.rs changed again). Tests: test_room_floor, test_rain_beads, test_pose_warning.
- Open on the 26 to 30 December list: none of tracks A and C. Track B (43 to 47) was not for these sessions.

## Cloud batches, 26 December 2026, second session

- Done on cloud-batches: 41 (bc922da), 42 (aaf35e1), 36 (940df48).
- 41: crossed arms. The elbows were taken for hands and got template hands as grey fins. With no arm standing free in
  the front outline, the arms now stay part of the trunk's shape, with no arm bones; arms and trunk 5 mm at half.
- 42: one arm held out puts the body to one side of the front picture; the skeleton is now built round the body's middle
  and only an arm held like the free one is mirrored onto the other side. No hand in the air; pocket hands 6 mm (was 66).
  Left: a small flap on the free shoulder in the pocket pose (the angled pictures are placed by their own middle).
- 36: a closed room's ceiling took the green of the grass as its light from below; it now takes the room's floor and
  walls. Places without a room are unchanged.
- Rebuild sheet3d.exe on Windows (skel.rs, script.rs changed). Tests: test_arms_on_body, test_room_ceiling.
- Open: 37, 38, 48 (track C).

## Cloud batches, 26 December 2026

- Done on cloud-batches: 35 (Linux sheet3d and sculpta of round 65, 99dd3df), 39 (a66e350), 40 (3ef0855).
- 39: sheet3d read a true LEFT picture of a person with one foot set back as mirrored and dropped RIGHT as a copy. It now
  reads each foot against its own ankle (prep.rs `foot_lead`); a sheet with LEFT and RIGHT really swapped is still put
  right, and the walker, doctor, police and woman build the same model.glb as before. `sheet_views.mjs --stride DEG`
  draws a step. Test: `tests.test_side_view`. Rebuild sheet3d.exe on Windows from this source.
- 40: `tools/pose_person.py` poses a Mesh2Motion person by joint angles; `projects/cc0_poses/README.md` has the table for
  the doctor in five poses. Worst: the hand in the pocket (hand 7 to 12 cm off) and the step (sheet3d adds leg between
  the parted legs, about 20 cm). Test: `tests.test_pose_person`.
- Open, in order: 41, 42 (track A), then 36, 37, 38, 48 (track C).
- For SAI to look at: the table in `projects/cc0_poses/README.md`; it suggests the next sheet3d work (hands against the
  body, legs in a step).

## Round 65 (25 Dec 2026, on SAI's computer): flat soles, hands where the picture shows them, hair down the back

Commit: `sheet3d: flat soles, hands along their outline, long hair down the back`. New for Windows: `sheet3d.exe`, `sculpta.exe`, and the engine
source. **The Linux programs are not rebuilt.**

Distance to the true surface in mm, half / 90%, true to built (what is missing shows there):

| | feet before | feet now | hands before | hands now | all before | all now |
|---|---|---|---|---|---|---|
| walker | 7.7 / 27.3 | 3.5 / 8.3 | 9.0 / 33.7 | 5.7 / 10.6 | 4.7 / 17.0 | 4.4 / 14.3 |
| doctor | 7.3 / 33.3 | 3.0 / 8.8 | 14.4 / 33.0 | 6.1 / 12.3 | 4.5 / 17.5 | 4.1 / 14.4 |
| mannequin | 6.8 / 23.7 | 2.8 / 9.5 | 9.2 / 31.9 | 4.7 / 21.1 | 3.4 / 15.0 | 3.0 / 12.0 |
| police | 7.0 / 27.2 | 3.6 / 9.8 | 15.5 / 34.3 | 4.9 / 11.7 | 3.2 / 14.8 | 3.0 / 12.0 |
| woman | 5.4 / 26.4 | 3.3 / 9.1 | 16.1 / 39.3 | 4.7 / 11.5 | 3.3 / 13.4 | 3.1 / 11.3 |

- **Soles.** The lowest row of a picture holds only the tips of the toes, and the engine went on with that row under the ground when it smoothed
  the widths of the round section. So the section shrank to the toes there, and the heel hung up to 45 mm in the air. Now each foot goes on with
  the widest of its lowest rows (`full_sole` in `views.rs`). The police officer's written walk slides 2.4% of the stride instead of 9.2%.
- **Hands.** A built hand had one fixed curl, so its fingers pointed down where the picture's go on in the arm's line, and the arm span was 81 to
  112 mm short. A hanging hand is seen on its narrow side from the front, so the middle line of its outline shows how it is bent: palm and
  fingers follow it (`hand_line` in `script.rs`). Hidden hands keep the curl. The wrist takes its own width, not the forearm's; fingers are as
  wide as a quarter of the palm; the knob on the back of the hand is gone. The bones `grip_l`, `grip_r` and the finger bones moved with it.
- **Long hair.** Below the place where it leaves the side outline, hair lies flat on the back and only the picture from behind shows it. It was
  painted on the back there. Now it is followed by its colour, compared with its own unevenness (`lying` in `skull.rs`): the woman's hair
  goes 45 cm down instead of 37, in one piece. A dress in the hair's colour tells nothing, and then it ends as before.
- **Belt pouches: nothing to restore on the police officer.** The true model has them only painted on, too. TRELLIS makes them stand out, but its
  relief is further from the truth than the smooth build (`relief.py`: 5.7 mm without it, 6.6 with half of it, 9.3 with all of it).
  Pouches in relief need another character to measure, one whose original has them.
- Open: the mannequin's thumb stands apart in the front picture and is built beside it; a few skin-coloured specks on the thigh beside the wrist
  (police, woman); in the walk the upper arm still goes up to 3 cm into the chest (as before).
- Tests: `test_flat_sole`, `test_hand_place`, `test_long_hair_goes_on_flat_on_the_back`; all fail with the programs before. The 33 modules that use the
  builder pass on Windows.

## Round 64 (25 Dec 2026, on SAI's computer): neck, nose and eyes of a head with long hair

Commit: `sheet3d: the head bone at the chin under long hair, the nose ends at the lip`. `sheet3d.exe` for Windows is new. **The Linux programs are
not rebuilt.** First part of the eyes step: the eyes have to be found before eyeballs and lids can be built there.

- `bones.py face` looked for the woman's eyes at her neck. Two causes. Long hair hides the neck, and the skeleton took the narrowest place
  under the hair for it, 3.5 cm below her chin, so her head also turned round the wrong point. And the search still counted on a head bone
  that begins half way up the head, as before 20 Dec; now it begins at the chin, and the search reached down to her black choker.
- `set_neck` in `skull.rs`: under long hair the head bone starts at the chin the skull step finds. `find_face`: when the head bone starts close above
  the neck, the eyes are looked for between 0.25 and 0.62 of its length (0.44 to 0.49 on six people).
- **The bulge in the woman's profile is gone.** Her chin falls back from the lip, just steeply enough that nose, lips and chin all counted as
  nose (9.0 cm). Under the tip the nose now also ends where the profile falls much more gently than right under the tip (5.8 cm). The others
  got a little shorter as well (police 5.4 to 4.6 cm) and have an upper lip in profile.
- Head against the true surface, half / 90%, in mm: woman, built to true 3.5 / 11.2 before, 3.4 / 9.2 now; true to built 4.8 / 14.7 before,
  4.8 / 12.7 now. Police, walker and doctor within 0.2. Scores of the nine within 0.2 points, only the woman's colour goes from 96.50 to 95.98.
- What the pictures hold for the next part: an eye opening of about 28 x 10 mm is 14 x 5 pixels in the CC0 pictures and 7 x 2.5 edges of the mesh.
  Eyelids can't come from the outlines. They will be built as parts, with place, width and colours from the picture; eyeballs are nodes
  of their own (SAI, 25 Dec).
- Open: `bones.py face` also reports eyes on the mannequin, which has none (its report said so before, too).
- Tests: `test_long_hair_does_not_pull_neck_nose_and_eyes_down` and `test_eyes_are_looked_for_on_the_face_not_at_a_band_under_the_chin`, both fail
  with the programs before. All tests on Windows: 522, 6 skipped, none failed.

## Round 63 (25 Dec 2026, on SAI's computer): no stripes on the arms of a character built from four pictures

Commit: `Sculpta: no stripes on the arms, no line across the thighs (four pictures)`. New for Windows: `sculpta.exe`, and the engine source.
**The Linux programs are not rebuilt.**

- The plugin session saw fine level stripes on the cyclops's arms from the side. They came with round 62: where the surface is seen edge on, one
  row of the front picture is spread over the whole side of the arm, and its noise becomes a stripe. The upper arm and the fingertips were
  read on the dark edge itself, and the rule for the body beside the arms ended in one row, which left a line across the thighs.
- Now (`inside_color` in `views.rs`) front and back pictures are read 0.8% of the height inside their outline, to whichever side the nearest inside
  lies, as the mean of a small patch where the surface is edge on. The two pictures blend over a wider angle, and the rule fades out below the
  hands and above the shoulders (`field.rs`).
- A jagged patch down the tunic's side and the dark specks between the legs (open in round 62) went with it.
- The nine characters score the same (the mannequin's colour 91.17 before, 91.16 now).
- Test: `test_no_stripes_on_the_arms_and_no_line_across_the_thighs`. Jump from row to row on the arm: 2.7 before, 0.5 now; step on the
  thigh: 35 before, 7 now. All tests on Windows: 520, 6 skipped, none failed.
- Garments: the plugin session has Qwen draw each garment alone and grows it as a shell over the base body, so `layers.py` gets no split into
  single garments for now. `extras.layers.mode` is then "separate".

## Round 62 (25 Dec 2026, on SAI's computer): arms and garments of a character built from four pictures

Commits: `layers.py scalp: ...` and `sheet3d + Sculpta: side pictures no longer paint the arms (four pictures)`. New for Windows: `sheet3d.exe`
and `sculpta.exe`, and the engine source. **The Linux programs are not rebuilt.**

- Found by the plugin session on the cyclops, split into body and clothes: strips along both arms counted as clothes, and the tunic's sides
  were full of holes. The split was not the cause; the strips were in the models it got.
- With angled pictures a model gets a texture, and there arms take their colours from the front and back pictures only. With four pictures
  the points are coloured by another path (`color_seen` in Sculpta's `views.rs`), which never got that rule. Where an arm faces straight
  sideways it asked the side pictures, which hold the arm elsewhere: tunic on the arm, and skin on the tunic beside it. Now front and back
  meet softly on the arm, and beside an arm a side picture counts only where front and back show nothing.
- The cyclops's `right.jpg` is no side view, it is turned by some 45 degrees, and nothing noticed. A right picture more than 1.3 times as wide
  or narrow as the left one is now left out, with a line in the report (honest pairs differ by at most 1.12, this one by 2.71).
- **A fault of round 61:** the bald cyclops got hair, since the white of the big eye counted as skin colour. Now the middle of the face has to
  differ from the back of the head as well (0.14 at least on six people with hair, 0.05 at most on two bald heads, limit 0.09).
- `layers.py split`: small holes in a garment go back to it, and pieces are judged by places, not by point numbers. `layers.py scalp` adds the
  node `scalp` for the strands of the Godot plugin.
- The cyclops's clothes: open edge 43.2 m before, 19.3 m now; rims 32 before, 7 now; points on the arms 1,755 before, none now.
- The nine characters score the same as in round 61. Four of them differ in the colour of 34 to 325 points, the others not in one byte.
- Open: ragged armholes; the seat of the trousers behind the tunic's hem; dark specks between the legs (gone in round 63); a ragged edge of the neck over the
  shoulder; one piece for all garments.
- Tests: three in `test_body_parts.py` and `test_hair.py`, two in `test_layers.py`, each fails with the programs before. All tests on Windows:
  519, 6 skipped, none failed.

## Round 61 (25 Dec 2026, on SAI's computer): a skull under the hair, and the hair as a piece of its own

Commit: `sheet3d: a skull under the hair, the hair as a piece of its own`. `sheet3d.exe` for Windows is new, Sculpta is unchanged, **the Linux
program is not rebuilt** (it is still sheet3d of round 59 and builds head and hair in one piece).

- The fault: the pictures show one outline round head and hair, so a face between long hair came out as wide as the hair, and there was no
  head for hair to move over.
- New in `sheet3d/src/skull.rs`, for two-legged characters with a front and a back picture. Hair and skin are told apart by colour. The face
  keeps the width of its skin. Where hair hides the head stands a skull: its crown 0.71 breadths above the eyes, 1.32 breadths deep. That was
  measured on six CC0 heads; on four others it was off by 13 mm at most.
- The model has a node `hair` on the same skeleton, with colours from pictures in which everything but hair is painted over with the nearest
  hair. The hair is at least about 6 mm thick. Its bone weights follow the body's, so both move together in the walk.
- No hair is looked for when face and hair have one colour (the mannequin, the lion, the hare: the same byte for byte), or with
  `--one-piece-hair`.
- Three wrong turns, all in the tests now: a dark line drawn round the figure made a man with short hair one with hair to his hips; ears and
  a collar gave the hair their colour; a brown shirt is nearer to brown hair than to skin. So the hair must be joined to the crown, and it
  ends where the colour of its back edge changes for good.
- `layers.py` keeps the hair a model came with and does not cut out a second piece.
- **`true_distance.py` was wrong about hidden surface.** Its cells hold two samples on average, so some are empty, and it looked through the
  gaps: 88% of a ball inside another ball counted as visible. Now it is none. The table of round 60 below is measured again; its conclusions stand.
- Results (before is round 58e with the corrected tool). Outline / colour at the true angles, and the head in mm, half / 90% of the surface:

| | Outline / colour before | now | Head, built to true before | now | Head, true to built before | now |
|---|---|---|---|---|---|---|
| woman | 94.06 / 96.40 | 93.94 / 96.50 | 4.6 / 13.8 | 3.5 / 11.2 | 5.9 / 16.8 | 4.8 / 14.7 |
| police | 93.76 / 97.22 | 93.71 / 97.34 | 2.8 / 8.0 | 3.1 / 7.9 | 3.0 / 8.4 | 3.1 / 8.7 |
| walker | 94.32 / 99.04 | 94.31 / 99.01 | 2.9 / 6.7 | 2.9 / 7.1 | 3.1 / 7.1 | 3.2 / 7.6 |
| doctor | 93.61 / 96.30 | 93.60 / 96.28 | 3.0 / 7.8 | 2.9 / 7.9 | 3.3 / 8.4 | 3.0 / 8.3 |
| sample | 93.90 / 92.50 | 93.91 / 92.45 | | | | |
| second person | 94.09 / 90.11 | 94.09 / 90.18 | | | | |

- The cost: a build takes 8 to 23 s longer (woman 16 to 35 s, sample 34 to 57 s) and the files are 1 to 7 MB larger.
- Open: the woman's nose is a bulge in profile, and her cheeks and neck beside the hair have patches; the doctor's hair has a flat grey patch above
  the ear; the skull keeps the colours of the hair painted on it, which shows only when the hair moves off it; the ears are only painted.
  `bones.py face` looks for the woman's eyes at her neck (1.47 m instead of about 1.60 m), with the old build as well.
- Tests: `studio/tests/test_hair.py` (four, all fail with the program before), one in `test_layers.py`. All tests on Windows: 514, 6 skipped, none
  failed. `run_tests.py` ran only the 35 modules listed in `docs/GET_EVERYTHING.md`; it takes all 68 now (one of them a plain script).

## After round 60 (25 Dec 2026): the three branches are one again

`linux-validation` and `tinynedo-gpu` both stand at `65a8f64`. It holds `cloud-studio` (`docs/HANDOVER_CLOUD_STUDIO.md`: films from code, garment
sheets, a shelf of ready characters, the Script page, rain, meadow, mist, zoom), the Godot plugin's skin glow and soft skin, and rounds 59 and 60.

- The Linux programs are new: sheet3d of round 59, Sculpta of round 54.
- Reported by the plugin session, which merged: Windows 509 tests, 7 skipped, none failed; Linux 509, 8 skipped, none failed after `test_review` was
  repeated with `studio/node_modules` in place. Checked here after the merge: the two tail tests, `test_tail` and `test_mist` pass on Windows.

## Round 60 (25 Dec 2026, on SAI's computer): how far the builds are from the true surface

Commit: `devtools: the distance of a build to the model its pictures show`. Only a measuring tool; the programs are unchanged.

- Why: the outline score is nearly used up and cannot see hollows, faces or hands. `sheet3d/devtools/true_distance.py TAG` compares a build with
  the CC0 model its pictures were filmed from, both ways and for each part of the body. It takes 17 s for five people.
- Checked: the original, posed as it was filmed, covers its own pictures 99.6 to 99.7% (walker, police; front and left). It is 0.000 mm from
  itself, and points moved out by 5 mm read 5.00 mm.
- Mean of five people (walker, doctor, mannequin, police, woman) with sheet3d of round 59. Half / 90% of the surface lie within, in mm
  (measured again in round 61 with the corrected tool):

| Part | Built to true | True to built | Over 10 mm, in % of the whole surface |
|---|---|---|---|
| All | 3.6 / 13.8 | 3.8 / 15.7 | 16.8 and 19.5 |
| Head | 3.2 / 8.6 | 3.6 / 9.5 | 0.6 and 1.0 |
| Hands | 10.9 / 26.6 | 13.5 / 37.7 | 1.9 and 2.7 |
| Arms | 5.3 / 13.9 | 4.9 / 13.0 | 3.8 and 2.9 |
| Trunk | 4.9 / 18.1 | 5.3 / 19.1 | 6.6 and 7.3 |
| Legs | 2.9 / 8.0 | 2.9 / 7.8 | 2.8 and 2.6 |
| Feet | 4.4 / 13.7 | 7.0 / 27.8 | 1.0 and 3.0 |

- The goal is half within 4 mm and 90% within 10 mm, both ways. The first half is reached on the mean of the five (walker and doctor miss it),
  the second is not. The figures of 19 Dec in `sheet3d/docs/STRESS_TEST.md` come from another figure and another tool; do not compare them.
- The head is good where the hair is short; the woman with long hair has 4.6 / 13.8 and 5.9 / 16.8. These models have simple faces, so the
  figures say little about eyelids and ears.
- New faults it showed, now in `docs/HANDOVER_NEXT_SESSION.md`: every heel is rounded off underneath and stands 15 to 28 mm above the ground;
  built hands bend down at the wrist and end too early, so the arm span is 81 to 112 mm short; the seat of the walker is filled in, up to 57 mm too far back in the middle.

## Round 59 (24 Dec 2026, on SAI's computer): a tail that hangs down starts at the waist and has bones

Commit: `sheet3d: a hanging tail starts at the waist and has bones`. `sheet3d.exe` for Windows is new, Sculpta is unchanged, the Linux program is not rebuilt.

- The fault, on the lion: lower down the side picture shows the tail apart from the legs. Above that, tail and body are one outline, so the hull
  pushed the whole seat out to the tail's back line, 17 cm wide, and the tail began below it with a flat cut.
- New in `sheet3d/src/tail.rs` (`find_hanging`): a thin run behind the legs in the side picture that the front or the back picture shows between
  the legs too. From the waist down to where one of them shows it with a real gap on both sides, it is taken out of the side outline
  (`left_hull_mask.png`) and built as a tube. The body keeps the curve of its seat. A straight back line was tried: the 45 degree views fitted worse.
- The front outline loses the strip of tail in the same rows (`front_hull_mask.png`). Left in, it stood as a flap between the legs, seen in the walk.
- Four bones, `tail_1` to `tail_4`. Hips and knees are placed without the tail.
- The clips told people from dinosaurs by the bone `tail_1`. `rig_clips.tail_hangs` now looks at its direction: whoever has a hanging tail walks,
  is retargeted and gets the UniMate weights of a person. The tail swings about the forward axis; about the upright one it would only twist.
- The other eight characters are the same byte for byte. The lion at the true angles: 92.13 / 74.88 before, 91.92 / 74.59 now. That is less
  than the score can tell apart: a finer search for the best position found 0.2 to 0.9 more on three of his builds. Looked at: standing and
  walking, from the side and behind.
- Tests: two in `test_body_parts.py` (both fail with the programs before), one in `test_tail.py`. All tests on Windows: 423, 6 skipped, none failed.
- Left: the tail's upper part has the colours of the loincloth, because the back picture shows the cloth over it.

## Round 58 (24 Dec 2026, on SAI's computer): material maps on the free T4, and a notebook

Commit: `Qwen on Colab: material maps, a notebook and the list of models`. No program changed.

- `qwen_t4.py maps` runs the five Comfy Tatami LoRAs at full size on a T4. Colour, height and shadow are usable, normals too shallow, roughness not.
- `studio/tools/colab_qwen/qwen_on_colab.ipynb` holds all scripts. Models, sizes, traps and scores: `studio/guides/qwen-on-colab.md`. Read it first.
- The two open points of round 57 are done: the police officer has nine views (93.7 / 94.8) and `--lora` works in `qwen_t4.py`.
- Open: textures that tile; nothing in video-lab uses the maps yet.

## Round 57 (24 Dec 2026, on SAI's computer): words and picture models for the sheets, and a free one on Colab

Commit: `Character sheets: measured prompts, and Qwen-Image-Edit on a free Colab T4`. No program changed.

- `sheet3d/devtools/prompt_lab.py` draws sheets with different words and picture models and scores them. The table is in
  `sheet3d/prompts/CHARACTER_SHEET_PROMPT.md`, end of section 10. The words of `sheet_pictures.py repaint` stay as they are: they gave the right
  angles with every model, and Nano Banana 2.1 draws fingers with them (one try on each of two people).
- `studio/tools/colab_qwen` paints the same nine views on a free T4 (`studio/guides/qwen-on-colab.md`). Open: `--lora` in the cleaned-up
  script and the last four views of the police officer, because the runtime vanished.
- Better pictures alone do not make better models. Still to do in sheet3d: hands stay blocks where the pictures show fingers, dark patches
  on the crown and behind the shoulders, a jagged edge on the baker's skirt beside the hand.
- Tests: four in `test_qwen_jobs.py`.

## Round 56 (24 Dec 2026, on SAI's computer): no white slab between the legs of a sheet drawn at exact angles

Commit: `sheet3d: a narrow slit between the legs is opened in the 45 degree pictures (row 15b-16)`.

- Sheets painted over our own first model are drawn at the exact 45 degrees. There skirt or crotch and shoes enclose the space between the legs,
  and it is narrow. `open_gaps` asked for a mean distance to the background below 2.5; the soft edges of a JPEG put such slits at 2.7 to 6.5,
  so they stayed and became white strips in the model.
- New: a patch in a 45 degree picture that is at least 1.5 times as tall as wide is also opened when the front or the back picture sees between
  the legs over at least 60% of its height. A height where the front or back body itself holds the background's colour does not count, so white clothes stay closed.
- The nine characters are unchanged to the last digit (their slits were flat already). The strips are gone in the second person and the baker
  built from painted-over sheets.
- `sheet_pictures.py cut` leaves out a frame that the picture model draws round the whole sheet; it had moved every cell.
- Tests: two in `test_body_parts.py` (the slit fails with sheet3d of round 53; a white stripe on closed clothes stays), one in `test_wings.py`.
  All tests on Windows: 403, 6 skipped, none failed. The Linux program is still sheet3d of round 51.

## Round 55 (24 Dec 2026, on SAI's computer): the score counts at the angle a picture was really drawn from

Commit: `match_views: score each picture from the angle it was really drawn from (row 15b-16, step 3)`. Only the measuring changed: the programs
and the models are those of round 54, so no model got better by this.

- `match_views.py` prints two means and writes both to `--json`. `true` is the goal: each 45 degree picture against the model seen from the angle
  that picture fits best (`true_score`, up to 30 degrees from the label), and without a top picture that sheet3d left out of the shape itself.
  `labels` is the old number. `mean` and `views` in the JSON are still the labelled ones, so old files compare. `ab2.py` prints both.
- Why: the two people's "45 degree" pictures are turned by about 30 and 145. A model that is exactly right would score about 84 in outline there.
- True means, outline / colour: walker 94.32 / 99.04, doctor 93.61 / 96.30, mannequin 94.29 / 91.17, police 93.76 / 97.22, woman 94.06 / 96.40, sample
  93.90 / 92.50, second person 94.09 / 90.11, lion 92.13 / 74.88, hare 91.49 / 98.93. All are above 90 but the lion's colour.
- Scoring takes about 45 seconds a character where the angles have to be found.
- Test: `test_true_score.py`. All tests on Windows: 400, 6 skipped, none failed.

## Round 54 (24 Dec 2026, on SAI's computer): one hairline on the side of the head

Commit: `Sculpta: the front and side pictures meet on the head where their colours agree (row 15b-16)`. Second step on the two people below
90%. Only Sculpta is changed. The Linux programs were not rebuilt in this round. The new
engine source is in git; unpack it before `mk.sh`, which keeps the folder it finds.

- The front picture's hairline lies at another place on the head than the side picture's. The two met at a fixed angle, so hair, skin and
  hair again followed each other between the eye and the ear. On the woman a black patch of hair lay on the jaw for the same reason.
- `scene.rs`, `seam_on_head` (new): above `face=` the line between the two goes where it crosses the least difference in colour, a minimum
  cut over the triangles. The middle of the face stays the front picture's, the ears the side picture's. The cost counts detail in the
  pictures as well, which keeps the line out of an eyebrow. `STAY` is what a triangle costs that changes its picture: at 0.010 the line
  ran through the doctor's glasses, at 0.020 the second hairline came back; it is 0.014. Surfaces turned away from one of the two pictures
  are left out, or the inner sides of the hare's ears became patchy.
- Only colours change, no outline. Colour at the true angles, before and after: second person 89.84 to 90.11, sample 92.40 to 92.50, woman
  95.92 to 96.40, mannequin 91.09 to 91.17, police 97.35 to 97.22, lion 74.91 to 74.88; walker, doctor and hare as before.
- **At the true angles both people are now above 90 in outline and colour** (sample 93.90 / 92.50, second person 94.09 / 90.11). At the
  labelled angles they are not: sample 86.98 / 83.80, second person 85.74 / 81.76.
  The lion loses most there, 61.10 to 60.86 in colour.
- Left: a tiny dark speck beside the second person's eyebrow, from the side picture; the hand seen edge-on from the side; the sleeve a
  little too wide at the shoulder.
- Test: `test_the_side_of_the_head_has_one_hairline` in `test_body_parts.py`, fails with the programs of round 53.
- All tests on Windows: 399, 6 skipped, none failed.

## Round 53 (24 Dec 2026, on SAI's computer): arms as far back as the side picture shows them

Commit: `sheet3d: the arm's depth from its colour in the side picture (row 15b-16)`. First step on the two people below 90%. Only sheet3d
is changed. The Linux programs were not rebuilt in this round.

- The sample's and the second person's "45 degree" pictures are drawn from about 30 degrees in front and 145 to 150 behind. Read as 45 and
  135 they put the arm at depths that contradict each other, so the arms stayed at the body's middle. The drawings have them up to 4%
  of the height further back.
- `prep::side_depth` (new) reads the arm in the side picture by its colour, taken from the front picture: a sleeve on a waistcoat, a hand
  on trousers. `arm_depths` uses it first, where a neighbour's reading agrees and at least three do, and the angled pictures elsewhere. It
  finds nothing where the arm has the body's colour: doctor, mannequin, lion and hare come out as before.
- `angled_depth` takes pictures from about 25 degrees on. Its limit was sin 30, which a picture at 30 degrees just missed.
- Outline / colour at the labelled angles, before and after: sample 86.88 / 83.30 to 86.98 / 83.68, second person 85.51 / 81.45 to
  85.74 / 81.52, walker 94.16 / 98.87 to 94.32 / 99.04, police 93.82 / 97.39 to 93.76 / 97.35, woman 94.06 / 96.01 to 94.06 / 95.92.
- **At the angles they were really drawn from** (step 3 of row 15b-16; `bestyaw.py` prints the colour too now): sample 93.47 / 91.83 to
  93.90 / 92.40, second person 93.59 / 89.62 to 94.09 / 89.84. Nearly all of the distance to the scores at the labels is the
  drawings' angle, not the model. The second person's colour is still a little under 90.
- Left on both: the hand is seen edge-on from the side where the drawing shows its back; the hair's edge from the front picture is painted a
  second time on the side of the face; the sleeve is a little too wide at the shoulder.
- Test: `test_an_arm_hangs_where_its_colour_is_in_the_side_picture` in `test_body_parts.py`, fails with the programs of round 52.
- All tests on Windows: 398, 6 skipped, none failed.

## Round 52 (24 Dec 2026, on SAI's computer): the line along the jaw and the stripes on the neck

Commit: `sheet3d + Sculpta: a jaw that rises to the ears and a round neck, no line and no stripes (row 15b-16)`. What round 43 left of
fault 10. Only Sculpta is changed. The Linux programs were not rebuilt in this round. The
new engine source is in git; unpack it before `mk.sh`, which keeps the folder it finds.

- Both are in the shape: they show in the grey views, and stay without the 45 degree pictures, `section_rows` or `trunk=`.
- The stripes: the neck's round section was read from widths blurred by height. The neck is the narrowest place, so the blur made the
  section wider than the outline, and the outline cut it off flat. `Silhouette::settle_neck` (`views.rs`) now smooths the widths from
  the neck to half way up the head and never past the outline, as round 36 does on the trunk.
- The line: the side picture steps in under the chin within a few rows, and the hull drew that step as wide as the neck, a level ledge
  from one side to the other. `settle_neck` finds the step, and `Jaw` lets the underside rise to both sides in an arc, with the neck
  going on up inside the head.
- It counts as a chin only when the step is over 2.7% of the height and at least 70% of the whole way in under it. People have 75 to 91%.
  The hare's muzzle has 61%, and an arc cut a slit into it. "Half way up the head" stops at the head, not at the tips of the ears: a first
  version took the ears for the head and pinched the root of one.
- A short neck keeps its width: `smooth_under` alone made the drawn neck of a test 6.8 px in radius instead of 12, so the widths are never
  less than the smallest one nearby, blurred over the same reach (`least_near`).
- The section also counts 0.2% of the height outside the outline. Without that, rows of small dents came on the walker's shoulders.
- Outline / colour before and after: walker 94.16 / 98.88 to 94.16 / 98.87, doctor 93.59 / 96.26 to 93.61 / 96.30, mannequin 94.19 / 91.03
  to 94.29 / 91.09, police 93.71 / 97.23 to 93.82 / 97.39, woman 94.08 / 95.52 to 94.06 / 96.01, sample 86.99 / 83.27 to 86.88 / 83.30,
  second person 85.61 / 81.21 to 85.51 / 81.45, lion 80.83 / 61.17 to 80.80 / 61.10, hare 81.33 / 96.65 to 81.13 / 96.81. At the true
  angles: hare 91.71 to 91.49, lion 92.16 to 92.13. The hare pays the most: its side view goes from 93.7 to 92.8.
- Left: the woman's jaw arc runs on across her long hair, because the front outline there is the hair's; the chin's underside is still
  level seen from the side, as in the pictures, and its edge is a little ragged from close by; level bands across the faces of the sample
  and the second person, above the smoothed part. A head that meets the body without a neck loses a little of its underside: the figure
  of `test_true_angle.py` matches its pictures about 0.8 points less than in round 51.
- Three tests in `studio/tests/test_body_parts.py`. The neck's and the jaw's fail with the programs of round 51; the ears' test guards
  against the fault of this round's first version and fails with that one, not with round 51.
- Two older tests are changed. `test_a_notch_on_the_neck_...` reads sectors of 32 degrees instead of 16, because a smooth neck has too few
  corners in the narrow ones; it still fails with the programs from before round 43. `test_true_angle.py` uses two turned pictures instead
  of one: with one, both builds matched equally well to a tenth of a percent, in round 51 too.
- All tests on Windows: 397, 6 skipped, none failed. Another session's unfinished files in `studio/tools/tinynedo` were in the folder during the run,
  so `test_tinynedo` was run again from a clean copy of the last commit (23 tests, none failed) and counts as that.

## After round 51 (24 Dec 2026, on SAI's computer): the Windows programs

Commit: `sheet3d: Windows programs of round 51`. No source is changed.

- `sheet3d.exe` (round 51) and `sculpta.exe` (round 43) are built from the source in git. `mk.sh` keeps an engine source that is already unpacked, so
  the newer one had to be unpacked over it first; `docs/HANDOVER_NEXT_SESSION.md` says how.
- All nine characters were built: every score is the same as on Linux to the hundredth, also at the true angles (hare 91.71, lion 92.16).
- All tests on Windows: 380, 6 skipped, none failed.
- Looked at: the hare and the lion. The tab behind the hare's ear and the shelf at its tail are gone. New in the list of open things: the
  lion's tail starts with a flat cut at the belt; it did before round 42 as well.

## Round 51 (24 Dec 2026, on a cloud machine): the hare's tail

Commit: `sheet3d: a short round tail hidden from the front is a ball, not a shelf as wide as the hips`. Step 5 of
`docs/CLOUD_NEXT.md`, fault 9's tail.

- The cause: from the front and the back the hare's puff is inside the body's outline, so the hull made it as wide as the hips, a
  shelf across the back with the puff painted on it; its edges were the "bumps beside the tail".
- `sheet3d/src/tail.rs` (`find_puff`, `without_puff`, `puff_strokes`): a lump on the back below the waist in the side picture, where
  the back edge steps out and lower down steps back in, is taken out of `left_hull_mask.png` and added back as a ball as tall as the
  lump, reaching as far back, joined without a blend (a blend grew spikes along the seam). `build.rs` writes the side mask with the
  nose and the puff taken out; `script.rs` adds the ball after the nose. The report says how big it is.
- Checked: the ball's flesh follows `spine_1`, so it moves with the hips. Hare 91.38 to 91.71 at the true angles (`bestyaw.py`),
  81.33 / 96.65 in `ab2.py`; the other eight are unchanged to the hundredth, the lion's hanging tail is left alone.
- Programs: `sheet3d/bin/linux/sheet3d` rebuilt; the Windows programs are of round 41.
- For the desktop to do: rebuild the hare.
- Test: `tests/test_puff.py` (a drawn figure with a round lump on its back gets a ball narrower than half its hips; one without gets
  none). All tests: 380, 8 skipped, none failed.
- Left open: a small ragged fringe of paint at the hare's crotch seen from the front, and a flat, streaked crotch seen from below.

## Round 50 (23 Dec 2026, on a cloud machine): the hare's ears, from the angles the drawings were really drawn at

Commit: `sheet3d: find the angle each angled picture was drawn at and build with it when that fits better`. Step 5 of
`docs/CLOUD_NEXT.md`, fault 9's ears.

- SAI asked for both written ways to be tried, and for another if neither helped. Both were built in Sculpta behind a switch,
  scored and taken out again: a mirrored head (88.95 against 89.39 at the true angles; the ears' band 68.5 against 72.3) and
  taking off parts thinner than 1.2 cm (86.75; ears 54.5). The cause: the hare's "45 degree" drawings fit its model best seen
  from about 25, -35, 155 and -160 degrees. Built with those angles: 90.09, ears 80.3, every view better.
- `sheet3d/src/yawfit.rs` (new): renders the model's outline at any angle and fits a picture's mask to it; `build.rs`: after
  the first build of a two-legged character, each angled picture is tried 30 degrees either side of its label; where one fits
  10 degrees or more away and 3 points better, the character is built again in `_angles` with those angles and that build is
  kept if it matches all its pictures better (each angled one at its best angle). The report says what moved and which build
  stayed. Sculpta is unchanged.
- `studio/tools/match_views.py` now finds `front_left`, `front_right`, `back_left`, `back_right` pictures, so the lion's and the
  hare's 45 degree views are scored; `sheet_views.mjs` takes views named `y25` (any angle). `sheet3d/devtools/bestyaw.py`
  scores each angled view at its best angle, `ears.py` the hare's ears.
- Scores at the true angles, before and after: hare 89.39 to 91.38 (ears 72.3 to 85.9; the tab and the ragged ear edges gone),
  lion 91.61 to 92.16; the sample and the second person built again and kept the first build; the five CC0 characters not built
  again, all unchanged. `ab2.py` scores (at the labels, now with the 45 degree views): lion 80.83 / 61.17, hare 81.60 / 96.84.
- Programs: `sheet3d/bin/linux/sheet3d` rebuilt; the Windows programs are of round 41 and do not have this yet.
- For the desktop to do: rebuild the lion and the hare to get the new models (about twice as long, since they are built twice).
- Test: `tests/test_true_angle.py` (a picture of the model seen from 25 degrees, labelled 45, is moved and its build kept; one
  seen from 45 is left alone). All tests: 378, 8 skipped, none failed.
- Left open: the hare's tail (bumps beside it, a ragged edge between the legs).

## Round 49 (23 Dec 2026, on a cloud machine): one small edit file per character

Commit: `char_edit: one small edit file per character, applied after every build`. Step 7 of `docs/CLOUD_NEXT.md`, the small version
SAI asked for.

- `tools/char_edit.py` (`new`, `check`, `show`) and `projects/<id>/edits/<character>.json`, format `character_edit.v1`: `bones` and
  `moves` (bones.v1, applied after the project's own bone spec), `face` (jaw `open_deg`, eyes `closed_scale`), `grips` (per prop,
  checked by `hold.problem`), `log` (never applied). `script3d.py`: `check` reports its mistakes; the models step puts it in the
  cache key, applies the bones through `bone_edits`, the face over what was found, the moves to `rig_clips.py --moves`, and the
  grips to `handling.add`.
- Tried on `anim_check` with an edit file for Sam (jaw 30 degrees, the ball in one hand, right): the models step built him again and
  `models.json` has `open_deg` 30 and a one-hand grip. The file was taken out again; nothing of it is in git.
- Not built: `shape` strokes, the rig editor writing to it. (`clips` changes and the desk's list: 24 Dec, `docs/HANDOVER_CLOUD_STUDIO.md`.)
- Test: `tests/test_char_edit.py` (5 tests; one applies the edit file's bones to the small model of `test_bones`). All tests: 377,
  8 skipped, none failed.

## Round 48 (23 Dec 2026, on a cloud machine): the desk's Movements page

Commit: `desk: a map for contacts, the usual values, and things that bend on the Movements page`. Step 6 of `docs/CLOUD_NEXT.md`.

- `review_desk.py`: `moves_data` gives each scene a `map` (`place_map`: set pieces with their place, water with its size, others as a
  circle of the env step's radius or 1 m; the cast's places), each character's height (`tall`) and `bends` (`bends_data`). New
  `bends_save` (`/api/bends_save`): a character's cape and hair, or a place's wind and its flags, sheets and soft balls, with the checks
  of `bends.problems`; set pieces keep their order and a new one goes last. Saved bends re-run from the shots.
- `desk.html`: an SVG map under each scene's contacts (a click puts the chosen row's `at`, or a leap's `to`, there); placeholders with
  the usual values; the section "Things that bend". A colour left grey is not written.
- Seen in Chrome (headless, the installed one) on `anim_check`: the map shows the castle, Sam and his landing place, a click moved it;
  Sam's cape shows ticked and red. Pictures `desk_movements_0.png` and `desk_movements_2000.png` in the exports folder of the task.
- Test: `test_contacts.DeskPage.test_the_map_the_usual_values_and_what_bends`; `test_retarget_clips` now expects the `map`. All tests:
  372, 8 skipped, none failed.

## Round 47 (23 Dec 2026, on a cloud machine): the doctor's open coat, fault 11

Commit: `sheet3d: the gap between the legs under an open coat stays open (row 15b-16)`. First half of step 5 of `docs/CLOUD_NEXT.md`.

- The cause: sheet3d takes the outline's lowest closed point in the middle for the crotch, and the doctor's front picture shows the
  inside of the coat's back between the legs from the hem (0.60 m) up to the real crotch (0.86 m), so the hull filled that gap from
  front to back. The hull cannot know better: the outlines agree.
- `coat_gap` in `sheet3d/src/script.rs` reads the colours of the front picture: the legs' colour from just below the hem, the gap's
  just above it (they must differ by 60 of 255 or more), then row by row up the middle while the gap's colour has a run of the legs'
  colour on each side. It writes `carve(loft(...))` before `paint_views`: a box from the front of the body back to a sheet 1.5% of the
  height thick at the coat's back (the side outline's back edge at the hem), as wide as the gap at each height, ending round at the
  top. Only Sculpta's existing strokes are used, so Sculpta did not change.
- Seen: from the front the trousers stand out of the coat with the white lining behind them in the gap, and from the side and the back
  nothing changed. Scores: doctor 93.59 / 96.20 to 93.59 / 96.26; the other eight characters are the same to 0.01 and get no cut.
- Open: the hips stay at the hem, so the thighs above it do not swing with the legs in a walk (moving the crotch changes the rig of
  every character, so it was left); the inner sides of the legs in the gap take thin streaks of the coat's colour, seen from below.
- Test: `test_body_parts.T.test_an_open_coat_leaves_the_gap_between_the_legs_open_in_front` (a drawn person in an open coat; a closed
  one gets no cut). It fails with round 43's sheet3d. All tests: 371, 8 skipped, none failed.

## Round 46 (23 Dec 2026, on a cloud machine): a prop in the hands during a contact

Commit: `contacts: a prop stays in the hands through a bounce or a leap`. Second half of step 4 of `docs/CLOUD_NEXT.md`.

- `contacts.problems` refused `holds` in a contact scene. Now one prop is allowed. `hold_of` finds it and its held idle clip;
  `holding` turns the arms that hold it (the hand it hangs from, and each arm whose pose in that clip is more than 15 degrees
  from idle) as in that clip's first frame, and `Actor.fixed` writes the hold point's place from that clip into the contact clip,
  which had left it at rest (the ball floated 0.2 m above the hands). `script3d.py` gives the contact object its `attach`.
- Seen in a Godot render of `anim_check` with Sam holding the ball in scene a01: the ball is between his hands on the walk, in
  the jump and sitting on the castle; his hands stay off the bed while he holds it.
- Test: `test_contacts.BeforeAndAfter.test_what_it_holds_stays_in_its_hands_through_the_bounce` (the hold point stays within
  2 cm of its place in the held clip; without the change it is 0.71 m off, and `holds` was refused). All tests: 370, 8 skipped,
  none failed.

## Round 45 (23 Dec 2026, on a cloud machine): a face that talks during a contact

Commit: `shots: somebody in a contact talks and blinks`. First half of step 4 of `docs/CLOUD_NEXT.md`.

- A character whose scene is one clip from `tools/contacts.py` was put in the shot without its `face`, so its jaw stayed shut and its
  eyes open. `contact_object` in `tools/script3d.py` now builds that object, with the face track of `face_track` when the model has
  face joints and the contact clip's model still has them (`face_player.gd` poses them after the clip).
- Not looked at in a render: no scene of `anim_check` has a spoken line. The jaw's track is the same as for anybody else.
- Test: `test_contacts.ContactFace.test_the_jaw_moves_with_its_lines_and_the_eyes_blink` (`contact_object` did not exist before).
  All tests: 369, 8 skipped, none failed.
- Next in step 4: one light prop in one hand during a contact.

## Round 44 (23 Dec 2026, on a cloud machine): a jump the camera sees

Commit: `contacts: jump onto a soft piece from where the camera sees it`. Step 3 of `docs/CLOUD_NEXT.md`. Only `tools/contacts.py`
changed; no program.

- `way_on` takes an optional `seen(place, apex)`. `on_soft` gives it one when the scene's camera is keyed (`camera_at`): the line from
  the camera to the body's middle and head at the take-off, and to its middle at four points of the flight, may not pass through the
  piece (`in_sight`, on the piece's height map). Of the places it sees, the lowest jump wins, then the nearest; with none, the best
  place as before and a WARN.
- `anim_check` `a01`: the take-off moved from beside the left front tower (-3.06, -0.86) to in front of the castle (-1.56, -2.66);
  the walk is 2.04 m instead of 1.82 m. Seen in a render of frames 140 to 200 at 480x270 (`render.py --from 140 --to 200`).
- Not counted as in the way: other set pieces, trees and other people. Not known when the contact is planned: a camera made from a
  shot type (`wide`, `medium` ...); then the place is chosen as before, without a WARN.
- Test: `test_contacts.BeforeAndAfter.test_it_jumps_on_where_the_camera_sees_it` (fails with the old `contacts.py`).
- All tests (`tests/run_all.py`): 368, 8 skipped, none failed.
- `projects/anim_check/run.sh` with `ONLY=a01` passes `--only a01` to the `env` step too, which then builds nothing (it takes an
  environment's id). Run `env` without `ONLY`.

## Round 43 (23 Dec 2026, on a cloud machine): the groove round the neck, DECISIONS row 15b-16

Commit: `sheet3d + Sculpta: no level groove round the neck (row 15b-16)`. Step 1 of `docs/CLOUD_NEXT.md`, fault 10 of
`docs/HANDOVER_NEXT_SESSION.md`. Only Sculpta is changed. **The Windows programs are still those of round 41.**

- It is in the shape, not only the colour: the grey views show level bands on the sides and back of the neck, and a groove under the
  jaw going back from it. Taking the 45 degree pictures out of a build (`ablate.py police noangled`) removes most of them.
- Cause: round 36 smooths the 45 degree pictures by height only up to the trunk's top, the neck joint. Above it their outlines cut the
  neck and the lower head in level steps. `trunk=` in `lang/builtins.rs`: for those pictures the zone now goes on half way from the
  neck to the top. The front, back and side pictures still stop at the neck (a chin would press a dent in under it).
- Scores (outline / colour) against round 42: walker 94.23 / 98.87 to 94.16 / 98.88, doctor 93.64 / 96.22 to 93.59 / 96.20, mannequin
  94.35 / 91.11 to 94.19 / 91.03, police 93.82 / 97.26 to 93.71 / 97.23, woman 94.22 / 95.65 to 94.08 / 95.52, sample 86.90 / 83.41 to
  86.99 / 83.27, second person 85.53 / 81.49 to 85.61 / 81.21, lion 83.62 / 66.66 to 83.63 / 66.66, hare 87.29 / 99.38 to 87.38 / 99.24.
  The price is at 45 degrees (0.1 to 0.2 points), where the neck is a little squarer at its foot.
- The heads of the sample and the second person lost the level bands across the face and the back of the head too.
- Left: a thin dark line along the jaw's edge from the front. The jaw's underside is flat (the side picture's outline steps there in one
  row) and faces down. Also fine stripes on the neck's side under the ear, and a dark crescent at the back of the doctor's head.
- Tried and dropped: reading the texture of the jaw's underside 1% of the height lower, from the neck. The line stayed (it is shading),
  and the undersides of noses and hair got marks.
- Test in `studio/tests/test_body_parts.py`, fails with the old programs: `test_a_notch_on_the_neck_in_the_45_degree_pictures_is_no_groove`.
- All tests (`tests/run_all.py`): 367, 8 skipped, none failed.

## Round 42 (23 Dec 2026, on a cloud machine): fingertips of the drawn hands, DECISIONS row 15b-16

Commit: `sheet3d + Sculpta: drawn fingertips end round, no thin cut like a thumb (row 15b-16)`. Fault 8 of
`docs/HANDOVER_NEXT_SESSION.md`. Only Sculpta is changed; both Linux programs are rebuilt with it.
**The Windows programs are still those of round 41**: build them with `mk.sh` on SAI's computer, or the new test fails there.

- Set up from scratch as `HANDOVER_NEXT_SESSION.md` says (Ubuntu, 4 CPUs, no GPU). The "before" scores of all nine were exactly
  those of round 41 on Windows.
- Cause, as measured in round 41: the drawn hand's line ends at its outer edge, and the fingertips narrow away from it, so
  `limb_section` (Sculpta `views.rs`) took the last bit for a thumb that stands apart and made it thin and round: a flat cut with a
  nub under it. A test hand that leans in toward the leg was cut 16 px deep from the wrist down, half a palm.
- `Hull::hand_of` follows each hand's run in the front picture from the wrist down to where it ends (`HandTrack`). A run that
  overlaps it is the hand, also past the line's end. The thin branch is only taken by a thumb below a real fork (`forks`), and
  below the fingertips nothing is taken for the hand. The palm's depth ends in a quarter ellipse as long as the half depth,
  two rows above the outline's last rows, which are ragged.
- Scores (outline / colour): sample 86.89 / 83.32 to 86.90 / 83.41, second person 85.53 / 81.40 to 85.53 / 81.49. The other seven
  have built hands: their models are the same byte for byte, the hare's but for one vertex.
- Left over: a tiny point at the very tip of the sample's fingers, seen from the side.
- Test in `studio/tests/test_body_parts.py`, fails with the old programs: `test_a_drawn_hand_that_leans_in_is_a_hand_with_round_fingertips`.
- All tests: the list of `run_tests.py` 217, all pass. After `d550d0e` (which fixed Godot's window on a clean Ubuntu) `tests/run_all.py`
  runs everything: 366, 8 skipped, none failed.
- `pack_engine.sh --write` was run: the engine source and the patch in git hold the change.

## Hand-over to a cloud machine (23 Dec 2026, on SAI's computer)

No program changed. `docs/HANDOVER_NEXT_SESSION.md` now holds the whole way for a new Linux machine: the prompt, the setup, the scores to
expect, the steps for one fault, how the Windows programs are built on Linux, and what is known about faults 8 to 11.

- First thing to do there: build `sheet3d` for Linux and commit it (still round 40 in git).
- Fault 8: cause found and measured, not fixed. Faults 9 to 11: not started.
- New in `sheet3d/devtools`: `tips.py` (fingertips) and `bodies.py` (all nine before and after).

## Round 41 (23 Dec 2026, on SAI's computer): the wrist of a built hand, DECISIONS row 15b-16 step 2

Commit: `sheet3d: the built hand ends in a ring round the arm, and fur runs into it (row 15b-16)`. Fault 7 of
`docs/HANDOVER_NEXT_SESSION.md`. Only sheet3d is changed. **The Linux `sheet3d` is still that of round 40.**

- Cause of the uneven edge: the hand's upper end was thicker than the arm (1.15 times) and went straight on from the hand,
  while the arm bends away from that line by up to 0.5% of the height. It lay on the outer side of the arm like a tongue. All seven built hands
  had it.
- `Hand::above` in `sheet3d/src/script.rs`: that end now follows the arm's middle line, and gets slimmer up the arm (half the
  arm's thickness at its top), so it goes into the arm in an even ring. The wrist added to the body follows the line too.
- Cause of the hard edge: fur from the pictures stopped at a plain colour. `fade_wrists` in `sheet3d/src/prep.rs` lets the front,
  back and side pictures run over into the hand's colour in the last 6% of the height above the wrist. Not where a sleeve ends: there
  the colours above and below the wrist are far apart (the rule of `wrist_colors`), and the edge stays (the doctor's cuff).
- Outline scores of the seven go up by 0.04 to 0.15 points; the sample and the second person have drawn hands and keep theirs.
  Colour: the doctor 95.55 to 96.22, police 97.11 to 97.26, the lion 66.91 to 66.66, the others within 0.1.
- Left over: a light patch with a ragged edge on the outside of the lion's arm, above the wrist, where its front and back pictures
  meet; a bump of one voxel under the police officer's left wrist; the woman's net sleeve fades out above the hand, too.
- Tests in `studio/tests/test_body_parts.py`, both fail with the old program: `test_the_built_hand_ends_in_a_ring_round_the_arm`
  and `test_fur_runs_into_the_hand_and_a_sleeve_ends_there`. New tool: `sheet3d/devtools/wrists.py`.
- 15 test files that came with `anim-clips` (141 tests, all pass) are not in the list of `docs/GET_EVERYTHING.md`, so
  `run_tests.py` leaves them out.

## Linux programs of round 40, and a setup from scratch (23 Dec 2026, on the build VM)

Commit: `sheet3d: Linux programs of round 40, system libraries in setup_linux.sh`. This replaces the notes "still those of round
32" in the sections of rounds 33 to 40 below.

- A new clone, the release files, `setup_linux.sh`, `sheet3d/devtools/setup.sh` and `mk.sh` give a working setup on Ubuntu 24.04.
- `setup_linux.sh` did not install the system libraries that Chrome and Shotcut's `melt` need on a server without a desktop:
  `test_pages`, `test_legless` and `test_editor_bridge` failed. It installs them now, and the three pass.
- Tests there with the new programs: 214, all pass (`test_vector_bridge` has no unittest cases, as before). With the round 32 programs the
  two tests of round 40 fail.
- All nine characters, built there: the scripts are the same as on Windows, and every score is within 0.01 points.

## Round 40 (23 Dec 2026, on SAI's computer): the seam on the arms, DECISIONS row 15b-16 step 2

Commit: `sheet3d + Sculpta: softer seams where two pictures meet on an arm (row 15b-16)`. Fault 6 of
`docs/HANDOVER_NEXT_SESSION.md`. **The Linux programs in `sheet3d/bin/linux` are still those of round 32.**

- Two causes. The sample person's pale patches were the white page: the outermost pixels of a picture are half background,
  and an arm's outer side is painted from exactly there. The lion's patches were light: its front picture is bright, its back
  picture dark, and every crooked step of the line between them showed.
- `without_fringe` in `sheet3d/src/img.rs`: the outermost pixel of the figure is never used as paint, and more go (up to 0.5%
  of the height) while the colour still leans towards the page's. The picture's own border counts as outside.
- `level_seams` in Sculpta's `scene.rs`: where two pictures meet on an arm, each goes half of the way to the other at the
  seam and back to its own colours within 5% of the height. Where the hue is quite another one, both stay. Only on arms: on
  the whole body it cost the lion 2 points of colour score.
- Colour jump along the seam (0 to 255): lion 26.8 to 14.0, sample 12.2 to 7.2, second person 12.1 to 8.2, doctor 7.4 to 4.4,
  mannequin 7.0 to 5.3, hare 6.6 to 3.3, walker 4.3 to 2.7. Police 8.6 to 11.4 and woman 6.3 to 8.1, but with a quarter to a
  third fewer seam edges, so the sum is about the same. Outline scores are unchanged, colour scores within 0.3.
- Left over: on the lion the line between the two pictures is still jagged and can be seen from close by, with a pale patch at
  the top of the arm. The police badge is broken up where the pictures meet, as before.
- Tests in `studio/tests/test_body_parts.py`, both fail with the old programs:
  `test_the_white_page_is_not_painted_on_the_arms` and `test_a_dark_back_picture_meets_a_bright_front_picture`.

## Round 39 (23 Dec 2026, on SAI's computer): the outline of a line drawing, DECISIONS row 15b-16 step 2

Commit: `sheet3d: the line round a drawing is not painted on the model (row 15b-16)`. Fault 5 of
`docs/HANDOVER_NEXT_SESSION.md`. Only sheet3d is changed. **The Linux programs in `sheet3d/bin/linux` are still those of
round 32.**

- Cause: an arm takes its colours from the front and back pictures only, and its outer side lies exactly on the edge of
  those pictures. In a line drawing that edge is the drawn line, so the line was spread down the sleeve and the fingers.
- Rule (`drawn_line` and `paint` in `sheet3d/src/img.rs`): a picture has a drawn line when, on at least 70% of its edge, the
  outside is dark and the colour behind it is back within 1.4% of the height. The line is then filled with the colour
  behind it, and never from another dark line close by. Lines inside the figure stay as drawn.
- The second person's pictures have such a line on 94 to 96% of the edge. No picture of the other eight characters passes 41%
  (the woman), and their pictures and scripts are the same, byte for byte, as before.
- Second person: colour 78.4 to 81.4%, outline unchanged at 85.5%. Left over: the drawn line between two fingers shows as a
  thin line on the hand, and the cuff's line is broken on the outside of the arm, where front and back picture meet.
- Test: `test_the_line_round_a_drawing_is_not_painted_on_the_arms` in `studio/tests/test_body_parts.py` (fails with the old
  `sheet3d`).

## Round 38 (23 Dec 2026, on SAI's computer): the second thumb and the rough wrist, DECISIONS row 15b-16 step 2

Commit: `sheet3d + Sculpta: no second thumb, smooth wrists (row 15b-16)`. Fault 4 of `docs/HANDOVER_NEXT_SESSION.md`.
**The Linux programs in `sheet3d/bin/linux` are still those of round 32.**

- The second thumb was not the drawn thumb, as guessed, but the end of the arm bone. The elbow had been moved to the arm's
  real depth and the end of the bone had stayed at the body's middle, up to 4.7% of the height in front of the arm on the
  walker, so its flesh stood out of the forearm. The end now takes the arm's depth too (`sheet3d/src/script.rs`).
- The rough marks came from the short wrist piece that joins the arm to the built hand. Just outside an arm's outline
  Sculpta's field said "almost at the surface" at every depth, so the soft joint grew a torn flap along the outline.
  `Hull::eval` in `views.rs` now reads the arm's section at the nearest place inside. The wrist piece is 10% thinner and
  joined over a third of the way, so it no longer swells the forearm.
- Found on the way: a loose slab on the woman's back and a ridge on the lion's chest. The tip of hair or a mane that hangs
  free beside the body was kept when round 36 smoothed away the hair above it. Whether it showed depended on the voxel size,
  so it could come and go with any small change. The tip now goes with the hair it hangs from (`widths_inside`).
- Sharp edges on the forearm, per 1000 edges, left and right: walker 21.5 and 24.4 to 1.8 and 1.9; doctor 32.4 and 24.7 to
  1.4 and 2.3; mannequin 33.9 and 31.0 to 4.4 and 6.1; hare 25.5 and 32.2 to 1.4 and 1.9. The outline scores of all nine
  characters stay within 0.1.
- Left over: a short thin slit on the woman's upper back, just below the shoulder, and a tiny spike at the back of the
  mannequin's thigh (there before).
- Tests in `studio/tests/test_body_parts.py`, both fail with the old programs:
  `test_arm_bone_and_wrist_stay_in_an_arm_that_hangs_back` and `test_the_tip_of_long_hair_is_no_loose_slab`.

## Round 37 (23 Dec 2026, on SAI's computer): the strands between arm and body, DECISIONS row 15b-16 step 2

Commit: `sheet3d: thick sleeves no longer pull the shoulders down (row 15b-16)`. Fault 3 of `docs/HANDOVER_NEXT_SESSION.md`.
Only sheet3d is changed. **The Linux programs in `sheet3d/bin/linux` are still those of round 32.**

- Cause: the neck was found in the right place (81% of the height on the sample person) and then thrown out by the rule for
  long ears and wide cheeks, because thick sleeves meet the body far below the shoulder. The neck went down to 68% and the
  shoulders to 63%, and the first piece of the arm bone, with its flesh, ran from the waist to the forearm: the strand.
- Rule for every two-legged character (`narrows_again` in `sheet3d/src/skel.rs`): the narrow point is only taken to be in the
  head when the outline gets wider below it and then narrow again, above the armpit. The hare still needs that rule.
- The sample person's neck and shoulders are now at 79 and 72%, the second person's at 79 and 71%. The other seven
  characters keep the same skeleton and shape. Sample person: front view 95.5 to 98.2%, 45 degree views 80.0 to 80.8%, mean
  86.1 to 86.9%; second person 85.5% as before.
- **The sample person's hands changed.** It had built hands with fingers only because its wrong elbow lay beside the arm, so
  the arm was measured too thin. Its arm counts as thick now, like the second person's, and it keeps the drawn hand: the right
  size and no gap at the cuff, but the fingers are joined and have no bones. A hand close-up picture (`hand_back`) may bring
  the built hand back (the limit on the arm is higher with one). SAI has to choose.
- The test poses `arms_down` and `walk` turned every arm by 65 and 60 degrees, right for a T pose, so the arms of an A pose
  ended inside the body on all nine characters. They now turn to 15 degrees from the body. The real clips don't use them.
- Test: `test_thick_sleeves_leave_the_shoulders_where_they_are` in `studio/tests/test_body_parts.py` (fails with the old
  `sheet3d`).

## Round 36 (23 Dec 2026, on SAI's computer): the ledges across the body, DECISIONS row 15b-16 step 2

Commit: `sheet3d + Sculpta: no level ledges across the trunk (row 15b-16)`. Fault 2 of `docs/HANDOVER_NEXT_SESSION.md`.
Sculpta is changed, so both Windows programs, `engine-source` and `engine-patches` are new.

**The Linux programs in `sheet3d/bin/linux` are still those of round 32**, so `tests/test_body_parts.py` fails on Linux
until both are rebuilt from this commit.

- It was not `section_rows`, as guessed: without them the ledges stay. Three causes, found by leaving out one part at a time:
  - a 45 degree picture cuts slanting planes into the body, so a pocket or a fold a few rows tall became a level step, and
    where an arm stops covering the waist the cut began all at once;
  - those pictures stopped at 35% of the height all at once, which left a shelf round the lion's skirt;
  - the body's depth was a plain blur of the side outline. Beside a step the blur is deeper than the outline, and the outline
    cut it off flat (belt, mane, skirt folds).
- Rule for every two-legged character, between the crotch and the neck: sheet3d gives the hull `trunk=(lo, hi)`, and there
  Sculpta makes the edges smooth by height without passing the outline (`smooth_under`, `settle_rows`, `widths_inside` in
  `views.rs`). The 45 degree pictures fade in over 10% of the height. A short part that stands out, such as a hare's tail,
  and a piece of its own beside the body stay as drawn.
- Ledges per 1000 places on the trunk (`shelves.py`), before and after: lion 54 to 29, sample person 19 to 10, second person
  7 to 1, mannequin 41 to 31, woman 17 to 12, police 16 to 15, walker 20 to 19, doctor 14 to 14.5, hare 28 to 31 (its tail).
- Price: the lion's beard and skirt edge are rounder than the side picture (side view 95.8 to 94.5%). Mean outline: sample,
  second person, police, hare and walker the same within 0.02; mannequin and doctor -0.2, lion -0.3, woman -0.6. The woman's
  outline changed by 1.4% of its pixels, at the end of the hair; the rest is the tool choosing another scale.
- Still there: a small notch at the waist where the arm ends (sample and second person), and flat faces with a visible edge
  where a 45 degree picture cuts the lion's sides.
- Tests in `studio/tests/test_body_parts.py`: `test_a_mane_in_the_side_picture_is_no_ledge` and
  `test_a_pocket_in_a_45_degree_picture_is_no_ledge` fail with the old programs; `test_a_short_tail_stays_as_drawn` guards the
  tail and passes with both.

## Round 35 (23 Dec 2026, on SAI's computer): the spike on the shoe, DECISIONS row 15b-16 step 2

Commit: `sheet3d: the foot bone stays inside the shoe (row 15b-16)`. Fault 1 of `docs/HANDOVER_NEXT_SESSION.md`.

**The Linux programs in `sheet3d/bin/linux` are still those of round 32**, so `tests/test_body_parts.py` fails on Linux
until both are rebuilt from this commit.

- Cause: the foot bone ended at the tip of the shoe, at 3% of the figure's height. A flat shoe is lower than that, so the
  bone's flesh came out of the instep as a cone (walker, doctor, mannequin, police, woman). On the sample person, the second
  person and the hare it came out of the tip as a small knob.
- Rule for every two-legged character (`sheet3d/src/skel.rs`): the bone ends at the ball of the foot, 70% of the way from
  the ankle to the tip, in the middle of the shoe from the side and from the front. `fit_inside` now also checks the foot
  bone between its two ends, because the top of a foot is hollow. Sculpta is not changed.
- Nine characters built before and after: no spike, stub or knob on any foot.
- **The outline score of `match_views.py` can jump by 3% in a 45 degree view.** It counts a gap that is closed all round as
  body, so the gap between the shins counts when the shoes touch. The old spike closed that gap, so the old scores were too
  high: the tool says walker 94.8 to 94.1 and doctor 94.7 to 93.7. With the gap counted as open in both: walker 95.05 to
  95.23, doctor 94.35 to 94.83, mannequin 93.85 to 94.06, woman 94.58 to 94.66, police 94.70 to 94.61. The tool itself is
  not changed yet.
- Test: `test_foot_bone_stays_inside_a_flat_shoe` in `studio/tests/test_body_parts.py` (fails with the old `sheet3d`).

## Round 34 (23 Dec 2026, on SAI's computer): chest, cuff, tail and hand colour, DECISIONS row 15b-16 step 2

Commit: `sheet3d + Sculpta: chest beside the armpit, mitten hands, hanging tails, hand colour (row 15b-16)`.

**The Linux programs in `sheet3d/bin/linux` are still those of round 32.** They work together, but don't have these four
rules, so `tests/test_body_parts.py` fails on Linux until both are rebuilt from this commit.

- These are rules for every two-legged character, not repairs of one model. Nine characters were built before and after.
- Chest: the arms counted as part of the chest's width near the armpit, so the chest got deeper within a few rows. It now
  keeps its own edge there (`views.rs`: `over_arm`, `section_within`). Largest step in the chest's depth over 6 mm of
  height: sample person 34 to 6 mm, second person 12 to 5, woman 10 to 5, police 10 to 4, doctor 9 to 4, mannequin 9 to 6,
  walker 15 to 14, lion 72 to 16.
- Cuff: a hand on a thick arm (no built fingers) took its depth from its width in the front picture, which halves where the
  thumb parts from the fingers. It now uses the wrist's width, and runs into thumb and fingers (`fork_of`, `Hull::forks`).
- Tail: behind the legs it was a slab as wide as both legs. It is now a round tail as wide as the front picture shows it
  between the legs (`find_hanging`, `hanging_value`). It has no bones of its own and stays whole in the walk.
- Hand colour: `sheet3d/src/script.rs` takes the brightest of front, back and close-up, because shade only darkens, and the
  wrist runs from the arm's colour into the hand's (`skin_color`, `wrist_colors`).
- Outline %, round 32 to 34: sample 86.10 to 86.10, second person 85.41 to 85.49, lion 84.08 to 83.88, hare 87.30 to 87.32,
  walker 94.88 to 94.82, woman 94.78 to 94.68, police 93.75 to 93.87, mannequin 94.21 to 94.22, doctor 94.72 to 94.69.
- Tests: `tests/test_body_parts.py` (4; all four fail with the round 32 programs). The whole list on Windows: 204 tests, all
  pass; 32 Rust tests pass. Windows programs, engine source and patch are in this commit.
- The build VM now has Node.js 24.22.1 (`~/node`), and its `~/video-lab` is a clean copy of `67ca815`. The old edits there were
  all in the repo's history already. `test_legless` also needs Chrome, which the VM doesn't have.
- Left open: ledges across the lion's chest and skirt; an uneven edge where the lion's fur picture ends at the wrist; a small
  tear at the second person's fingertips; the drawn outline of that sheet painted on the fingers and the top of the sleeve.

## Round 33 (23 Dec 2026, on SAI's computer): the truthful checker and `script3d.py new`, DECISIONS row 23 steps 1 and 2

Commit: `script3d: a checker that names every mistake, and new projects that run at the first try (row 23)`.

- `script3d.py check` (and every other `script3d.py` command) now tests each field against `schemas/video_script.v1.json`
  through `studio/tools/script_check.py`. No new package. It lists all mistakes at once, names typing mistakes ("did you
  mean camera?"), and names the line of a JSON mistake. `check` also compares the script with the `job.json` beside it.
- A field the schema doesn't know gives a NOTE, not a mistake. A new field must be added to the schema, or the note stays.
- The schema now describes the entries of page lists, camera keys and transitions, because the tools read them.
- `script3d.py new FOLDER` writes `script.json`, `look.json` and `job.json`; `--job` writes `job.json` again after the
  script's places or scenes changed. The stages come from `studio/templates/job.json`: a new pipeline stage has to be added
  there too.
- `tools/story/page.html`: an end card without a line on top drew a line of no width (`NaN`) and stopped the pages stage.
- Tests: `tests/test_script_check.py` (10). The whole list on Windows: 200 tests, all pass. Not run on Linux yet.

## Round 32 (23 Dec 2026, on SAI's computer): the armpit step and the top picture, DECISIONS row 15b-16 step 2

Commit: `sheet3d + Sculpta: no step above the armpit, a top picture that doesn't fit is left out (row 15b-16)`.

- Checked first: rounds 28 to 31 on Windows. All tests passed; the sample person, the lion and the hare were rebuilt.
- What was wrong: above the armpit the arm and the body are one shape in the front picture, so the arm took the depth of
  the chest from one row to the next. That left a level step around the upper arm which opened like a short cape sleeve
  in the walk. And the sample person's top picture (proportions 0.41 against 0.31) was stretched to fit, which flattened
  the nose and cut ridges down the chest.
- What changed: Sculpta's `views.rs` (`find_armpits`, `over_arm`, `on_upper_arm`: the arm's round section goes on into the
  shoulder, and the upper arm is painted as an arm, so a waistcoat no longer colours the sleeve) and `lang/builtins.rs`;
  `sheet3d/src/prep.rs` (two legs: a top picture more than about 22% off is left out; it was 60%);
  `studio/tests/test_armpit.py`.
- Programs: sheet3d and sculpta rebuilt for Windows and Linux, in git, with the engine source and patch. Keep them together.
- Scores, outline %, round 31 to 32: sample person 85.3 to 86.1, lion 83.9 to 84.1, hare 87.1 to 87.3; the second person
  sheet 85.5 to 85.4, walker 94.9 to 94.9, woman 94.9 to 94.8, police 93.8 to 93.8, mannequin 94.3 to 94.2, doctor 95.0
  to 94.7 (its right side picture lost 0.9).
- Tests: 190 on Windows, all pass. On the build VM nine sheet3d test modules ran; `test_legless` had one error there
  because the VM has no Node.js.
- Rust on SAI's computer: `D:\video-studio-out\tools\rust` (not on PATH; set `RUSTUP_HOME` and `CARGO_HOME` to its `rustup`
  and `cargo` folders). The build VM is only needed for the Linux programs.
- Left open: a small ledge on the chest beside the armpit; a torn wrist cuff on the second person sheet; the lion's slab
  beside the tail and his flat brown hands.

## Round 31 (22 Dec 2026): the back of the shoulders, DECISIONS row 15b-16 step 2 (third part)

Commit: `sheet3d + Sculpta: the shoulders' front and back halves from the 45 degree pictures (row 15b-16, step 2)`.

- What changed: `sheet3d/src/prep.rs` (`fit_section` takes a height range and reads the front and the back corner at
  each edge of a 45 degree picture; a half the pictures don't agree on takes the whole width's exponent),
  `sheet3d/src/build.rs` (`section_rows_from`: one exponent for the trunk, front and back apart across the shoulders,
  ellipses below the crotch and above the neck), `sheet3d/src/script.rs` (writes `section_rows=[...]` instead of
  round 30's `section_band`), the Sculpta engine (`views.rs`, `lang/builtins.rs`: the hull takes
  `section_rows=[(share, front, back), ...]`, followed linearly by height; `section_band` still works),
  `studio/tests/test_body_section.py`, DECISIONS, the round 31 notes.
- Programs: `sheet3d/bin/windows/sculpta.exe`, `sheet3d.exe` and `sheet3d/bin/linux/sculpta`, `sheet3d` rebuilt, in
  git, with the engine source and patch. Keep sheet3d and sculpta together: an older sculpta doesn't know
  `section_rows`.
- For the desktop to do: nothing required. Rebuild a two-legged character to get the change; its report names the four
  exponents. `SHEET3D_DEBUG_SECTION=1` prints each picture's fit.
- Files outside git: none. `shoulders_round_31.zip` (SAI's project files) has the before and after numbers and a
  picture, for reference.
- Left open: at 45 degrees, a thin gap between the shins that the pictures don't show, and arms a little thicker than
  the pictures (police, woman).

## Round 30 (22 Dec 2026): how square the trunk is, from the 45 degree pictures, DECISIONS row 15b-16 step 2 (second part)

Commit: `sheet3d + Sculpta: the trunk's squareness from the 45 degree pictures (row 15b-16, step 2)`.

- What changed: `sheet3d/src/prep.rs` (`fit_section`: the superellipse exponent, 2 to 4, that fits the body's width
  in each 45 degree picture between 40 and 72% of the height), `sheet3d/src/build.rs` (standing figures use it when two
  or more pictures agree within 4%; otherwise 2, as before), `sheet3d/src/script.rs` (writes `section_band=(crotch, neck)`
  with it), the Sculpta engine (`views.rs`, `lang/builtins.rs`: the hull takes `section_band=(lo, hi)`, shares of the
  height where `section` applies, ellipses elsewhere, blended over 8%; `decimate.rs`: a build could hang when the
  mesh, shrunk to its triangle limit, ended one triangle over it), `studio/tests/test_body_section.py`,
  GET_EVERYTHING's test list, DECISIONS, the round 30 notes.
- Programs: `sheet3d/bin/windows/sculpta.exe`, `sheet3d.exe` and `sheet3d/bin/linux/sculpta`, `sheet3d` rebuilt, in
  git. `sheet3d/engine-source/sculpta-src.tar.gz` and `sheet3d/engine-patches/sculpta-changes.patch` carry the engine
  change. The new sheet3d writes `section_band`, which only the new sculpta knows, so keep the two together.
- For the desktop to do: nothing required. Rebuild a two-legged character to get the change; its report names the
  exponent when one was used. Old `.sculpta` files still evaluate the same.
- Files outside git: none. `trunk_section_round_30.zip` (SAI's project files) has the before and after numbers and
  pictures, for reference.
- Left open: the back of the shoulder where the arm meets the body still misses at 45 degrees.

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
