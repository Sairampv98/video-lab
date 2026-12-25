# Next work on the cloud machine: order, setup and rules (2026-12-23)

For Claude on a Linux machine with 4 CPUs, 16 GB, no GPU, and a short list of websites it may reach. The user asked Claude to set
the order; it is below. This file goes before `HANDOVER_NEXT_SESSION.md` and the "Now" part of `DECISIONS.md` where they differ.

## Set up

```
git clone -b linux-validation https://github.com/Sairampv98/video-lab.git && cd video-lab
bash studio/tools/linux/cloud.sh          # 2 to 4 minutes; must end with READY
. ~/video-lab-linux/env.sh                # in every new shell
```

Tried from zero on Ubuntu 24.04 behind a proxy that let only GitHub through. It needs `github.com`,
`release-assets.githubusercontent.com` and apt's Ubuntu servers, `sudo` or root, and about 15 GB of disk. Not needed: Hugging Face,
PyPI, npm, crates.io, Google. If a site is blocked, say which one; do not look for a way round the list.

- If a Python with `bpy` is installed, start `cloud.sh` with `BLENDER_PY=/path/to/that/python` in front, so the Blender steps use it (not tried here).
- Do not run `pip install`, `npm install` or `cargo update`: everything is pinned and in the release.
- `studio/studio.linux.env` holds this machine's paths. `cloud.sh` hides it from git. Never commit it.

## What works there

| Work | How | Time |
|---|---|---|
| All tests | `cd studio && python tests/run_all.py`; in halves: `--part 1/2`, `--part 2/2` | about 9 minutes, run it in the background. On 23 Dec: 365 tests, 8 skipped, none failed |
| Build sheet3d and Sculpta | `bash sheet3d/devtools/mk.sh` | about 1 minute |
| Animation check, only CC0 pictures | `cd studio && bash projects/anim_check/run.sh ~/out models env shots godot` | about 5 minutes |
| Render with cape, hair or cloth | `ONLY=a01 RES=480x270 FRAMES=36 bash projects/anim_check/run.sh ~/out render` | about 5 s a frame, software Vulkan |
| Render without them | the same with `ONLY=a02` | about 1 s a frame |

`FRAMES` counts from the start of the scene, so a late moment is slow to reach. Measure on the shot file or the skeleton first and render
only to look. Not possible there: UniMate, TRELLIS, Mixamo's motions, paid picture or video services, real GPU speed.

## The order

Reason for the order: first what shows in every video, then what spoils single scenes, then comfort.

1. ~~**The neck** (fault 10 in `HANDOVER_NEXT_SESSION.md`): a dark groove round under the head on most characters. First find out whether
   it is in the shape or only in the colour.~~ Done in round 43: in the shape. The thin dark line along the jaw's edge and
   the fine stripes on the neck's side under the ear, left over then, are gone since round 52.
2. ~~**Fingertips of the drawn hands** (fault 8): cause known, an idea is written down there.~~ Done in round 42. Left: a tiny point at the
   very tip of the sample person's fingers.
3. ~~**The jump behind a tower.** In `anim_check` scene `a01` a castle tower hides the jump from the camera. Decided: among the
   take-off places with room, `tools/contacts.py` takes one where the camera sees the character, at the take-off and in the air. If
   there is none it keeps the best place and prints a WARN. The camera stays as the script has it.~~ Done in round 44 (`way_on`,
   `camera_at`, `in_sight`); only a camera with `"shot": "keys"` is known at that time.
4. ~~**Talking and holding in a contact.** Somebody on the castle or in the water has no moving mouth and holds nothing
   (`tools/contacts.py` makes one clip of the whole scene). First the mouth, then one light prop in one hand.~~
   Done: the mouth in round 45 (`contact_object` in `script3d.py`), the prop in round 46 (`hold_of` and `holding` in
   `contacts.py`): one prop held the whole scene, with one hand or both as its held clip has it. Left: it cannot pick a prop
   up, give it or throw it in a contact scene, and an action of the arm that holds (a wave) is covered by the hold. The mouth
   is not seen in a render yet: `anim_check` has no spoken line.
5. ~~**The doctor's coat** (fault 11)~~ done in round 47, then **the hare's ears and tail** (fault 9): ~~the ears~~ done in round 50
   (both written ways were tried and made it worse; the drawings' 45 degree views are really near 25 degrees, and sheet3d now finds
   each picture's true angle and keeps the build that fits better). ~~The tail~~ done in round 51: the puff, hidden from the front,
   is a ball as wide as it is tall instead of a shelf as wide as the hips. Left: a ragged edge between the hare's legs.
6. ~~**The desk's Movements page.** `at` and `to` of a contact are typed in metres without a map; an empty height does not say what "auto"
   gives; there are no fields for capes, hair, flags, sheets, balls and wind (`tools/review_desk.py`, `tools/review_desk/desk.html`).
   Look at it in the installed Chrome.~~ Done in round 48: a map under each scene's contacts (a click puts the landing place there), the
   usual values in grey in the empty boxes, and a section "Things that bend". Left: a set piece without water is drawn as a circle as big
   as the env step measured it (the castle's 3 m), not its own shape.
7. **One small edit file per character** for changes made by hand in the rig editor or by an LLM, applied after each build. Write the
   format down in `docs/` first and ask the user before building it.
   The format is written down in `docs/CHARACTER_EDIT_FILE.md`. SAI asked for a small one: built in round 49 (`tools/char_edit.py`:
   bones, moves, face, grips, log). The desk's list and clip changes came on
   24 Dec (`docs/HANDOVER_CLOUD_STUDIO.md`, step 3). Still to build: shape strokes and the rig editor.

Small known faults, only when a step passes by them: the castle's front edge folds sharply; small triangles in the water sheet; a flinch from the left or
right was only tested, never looked at; a thrown prop is never caught.

## Decided by Claude because the user asked for it

- The animation choices made without asking stay as they are: the walk nearest to 1.2 m/s, 3 % room beside a body, no turning steps under
  20 degrees, the default colours, how strongly wind moves trees, and `pull_limit` 4 for capes.
- No project goes back to the former light. `"sun_from": "original"` stays there for whoever wants it.
- Drawn hands stay until a character's fingers have to move (the user's answer to choice 24, 24 Dec).

Not to be done by a session: a release or store entry of `godot-tinynedo` and writing to tinyNeDO's author (the user, 24 Dec: wait, nothing is
published for now), anything paid.

## Rules

- Work on `linux-validation`. One commit for each finished step. After each step tell the user what was found and what can still be seen.
- Before a push run all tests. Ask the user before each push. `git fetch` first: another session may have pushed. Never force a push.
  `main` and `anim-clips` only move when the user says so.
- A skipped test is not a pass. Say what was not checked. Look at the pictures; numbers alone are not enough.
- At most 4 heavy processes at once. Stop only what you started.
- After a change to sheet3d or Sculpta, copy the new Linux programs to `sheet3d/bin/linux` and write in the commit that the Windows
  programs are older. They are built with the Windows target only if that build runs on the machine.
- Open tools only, versions stay pinned, tinyNeDO's shaders and weights stay unmodified (their checksums are tested).
- Pictures of the user's characters never go into video-lab. No names, e-mail addresses or local paths in commits.
- Keep `docs/DECISIONS.md`, `docs/HANDOVER_CLOUD_ROUNDS.md` and this list up to date: strike what is done.
