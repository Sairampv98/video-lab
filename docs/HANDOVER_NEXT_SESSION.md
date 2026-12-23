# Next session: the faults still seen in the models

Written 23 Dec 2026, after round 34 (`a60709a`). SAI asked for this list and wants the next session to start on it.
Newest details: `docs/HANDOVER_CLOUD_ROUNDS.md`, rounds 32 to 34.

## The prompt to paste

> We're carrying on video-lab in C:\Users\user\work\video-lab, branch linux-validation. Read docs/HANDOVER_NEXT_SESSION.md
> first, then the top three sections of docs/HANDOVER_CLOUD_ROUNDS.md and row 15b-16 of docs/DECISIONS.md. Start on the
> fault list in HANDOVER_NEXT_SESSION.md, in its order. For each fault: find the cause, fix it as a rule for the whole
> category and not for one model, build all nine characters before and after, look at them, add a test that fails with the
> old programs, run all tests, update the docs and commit to linux-validation. Tell me the result after each fault.

## Where things stand

- Rounds 35 to 41 (faults 1 to 7) are on `linux-validation` too. Before them, up to `a60709a`: the script checker and `script3d.py new` (row 23, steps 1 and 2), and the
  chest, cuff, tail and hand colour rules (row 15b-16).
- The Windows programs are those of round 41, the Linux ones those of round 40 (`sheet3d` has to be rebuilt there):
  `sheet3d/devtools/mk.sh` does it on either system.
- The build VM has a complete setup in `~/fresh` (studio, Chrome, pictures, tools); all tests can run there.

## The faults, in the suggested order

The order is by how many characters show the fault and how much it is seen. All were there before round 34. "Cause" is
marked as known, or as a guess to check first. Pictures: `dl/sheet3d_tests/round34` (`f1.png`, `f2.png` bodies, `f3.png`
close-ups, `cmp.png` rounds 31, 32 and 34 side by side).

1. **A spike on the shoe. Fixed in round 35.** The foot bone ended at the tip of the shoe, too high. It now ends at the ball
   of the foot, in the middle of the shoe. The small bumps on the toes had the same cause and are gone too.
2. **Ledges across the body. Fixed in round 36**, except a small notch at the waist where the arm ends (sample and second
   person) and visible edges of the flat faces on the lion's sides. The cause was the 45 degree pictures and the blurred side
   outline, not `section_rows`.
3. **Thin strands between arm and body. Fixed in round 37.** The shoulders were put too low on thick sleeves. Open: the sample
   person now keeps its drawn hand, without finger bones; SAI has to choose between that and the thinner built hand.
4. **A second thumb and rough marks on the forearm. Fixed in round 38.** The thumb was the end of the arm bone. Open: a short
   slit on the woman's upper back and a tiny spike at the back of the mannequin's thigh.
5. **Drawn outlines painted on the surface. Fixed in round 39.** The line round a drawing is filled with the colour behind it
   before painting. Open: the cuff's line is broken on the outside of the arm.
6. **The seam where two pictures meet on the arm. Softer since round 40.** The page's white is no longer painted and the light is
   evened out at the seam. Open: on the lion the line itself is still jagged from close by.
7. **The lion's wrist. Fixed in round 41**, on all built hands. The hand's upper end lay on the arm like a tongue; it is an even
   ring now, and fur or skin runs into the hand's colour. A sleeve keeps its edge.
8. **Fingertips of the second person.** A small tear where the two finger runs end.
9. **The hare's ears and tail.** A square tab behind one ear and jagged edges where the ears start; bumps beside the tail and a
   ragged edge between the legs.
10. **The neck.** A dark groove right round under the head on most characters. Check whether it is in the pictures first.
11. **The doctor's coat.** The gap between the legs below the open coat is closed and painted as cloth.

Not faults of the shape, but open too:

- `match_views.py` does not know picture names like `front_left`, so the lion's and hare's 45 degree views are not scored.
- `match_views.py` counts a gap that is closed all round (between the shins, when the shoes touch) as body, so a 45 degree
  outline score can jump by 3% without a visible change. See round 35.
- The lion's tail has no bones, so it only moves with the body.
- Row 23, steps 3 (ready characters) and 4 (a form on the desk) are not started. SAI has not chosen them yet.
- `script3d.py check` does not test whether a named picture, sound or `on_word` exists.

## Tools for it

`sheet3d/devtools` (see its README; results go to `dl/sheet3d_tests/tools`), run with `.venv/Scripts/python.exe`:

- `bash mk.sh` builds `sculpta` from the work folder's `sculpta-src` and `sheet3d` from the repo, into `newbin` there.
- `seamjump.py TAG..` measures the colour jump across the seams on the arms, `arms.py OUT CHARS TAGS` puts arms side by side.
- `rough.py TAG..` counts sharp edges on the forearms, `armbone.py TAG..` shows how far the arm bone lies from the arm's middle,
  `moved.py TAGA TAGB` shows where the body's surface moved, `vox.py CHAR ZLO ZHI SIDE` repeats a build with other voxel sizes.
- `armlines.py BINDIR [names]` prints neck, shoulder, elbow and hand heights without building the model.
- `shelves.py TAG..` counts level ledges on the trunk; `ablate.py CHAR VARIANT..` builds one character again with one part of
  the hull left out, to find a cause; `sidediff.py OUT TAGA TAGB CHARS` compares side outlines with the picture;
  `foot.py TAG` makes close views of the foot; `run_tests.py K/N WORKERS` runs part K of N of the test list.
- `ab2.py TAG BINDIR [names]` builds and scores characters into `tools/ab/TAG`: walker, sample, person, doctor, mannequin,
  police, woman, bhasuraka (the lion), shashaka (the hare). All nine take about 2 minutes. `tools/ab/round34` is the "before".
- `ledge.py TAG TAG` measures the chest's step beside the armpit. `bash cl.sh TAG` makes close-ups.
- `run_tests.py` runs the whole list of GET_EVERYTHING, four at a time, in about 75 seconds.

Rust is in `D:\video-studio-out\tools\rust`, not on PATH; `mk.sh` sets it.

After a change to Sculpta, four things go into the commit together: `sheet3d/bin/windows/sculpta.exe` (and `sheet3d.exe`),
`sheet3d/engine-source/sculpta-src.tar.gz`, `sheet3d/engine-patches/sculpta-changes.patch`, and a note that the Linux
programs are out of date, unless they are rebuilt too. Check that upstream plus the patch equals the source.

## SAI's rules

- Commit only to `linux-validation`, never push to `main`, and don't touch the `anim-clips` branch. The pushes so far were
  each approved by SAI; that does not cover later ones.
- SAI's pictures stay out of git: the repo is public. Leave `studio/samples/sheet3d.zip.001` to `.006` alone.
- CPU only, open-source tools, nothing paid (no Gemini, no TRELLIS).
- Don't edit `sfx_cuts.py`, `mix.py`, `sa_audio.py`, `sa_library.py`, or the sound and mix steps of `job.json`.
- Keep Windows line endings in `studio/tests/test_review.py`, `test_editor_bridge.py`, `studio/tools/vector_bridge.py` and
  `VECTOR-SYNC.md`. Never commit `studio/studio.linux.env`.
- Keep `sheet3d` and `sculpta` together: they are built and shipped as a pair.
- Keep DECISIONS.md, GET_EVERYTHING.md and CHARACTER_SHEET_PROMPT.md up to date, and add a section to
  HANDOVER_CLOUD_ROUNDS.md after each commit.
- Ask before anything that costs money, posts publicly or installs something. SAI allows the build VM for Linux tests; it
  costs money while it runs, so stop it afterwards.
