# Next session: the faults still seen in the models

Last updated 25 Dec 2026, after round 65 (faults 1 to 11 done; left of fault 9: the ragged edge between the hare's legs). The order of the work is now in
`docs/CLOUD_NEXT.md`. Written so that a Claude session on
a new Linux machine can carry on with nothing but the two repos.

## The prompt to paste

> We're carrying on video-lab on this Linux machine, branch linux-validation. Read docs/HANDOVER_NEXT_SESSION.md first and set the
> machine up as it says, then read the top three sections of docs/HANDOVER_CLOUD_ROUNDS.md and docs/DECISIONS.md. Go on with
> the fault list in HANDOVER_NEXT_SESSION.md at what is left of fault 9 (the edge between the hare's legs), in its order. For each fault: find the cause, fix it as a rule for the whole
> category and not for one model, build all nine characters before and after, look at them, add a test that fails with the
> old programs, run all tests, update the docs and commit to linux-validation. Tell me the result after each fault. Ask before you push.

On SAI's Windows computer the repo is in `C:\Users\user\work\video-lab`; everything is set up there.

## Where things stand

- Faults 1 to 8 and 10 are fixed or better (rounds 35 to 43; rounds 42 and 43 were made on a cloud machine). `main`, `anim-clips` and `linux-validation` were brought together on 23 Dec
  (`7178483`), round 41 included. Another session works on `anim-clips` and merges the branches: `git fetch` before every commit, and
  pull if GitHub is ahead.
- **Programs in git: sheet3d and Sculpta of round 65 on Windows, sheet3d of round 59 and Sculpta of round 54 on Linux (build both again there: no skull, no node `hair`, and side pictures paint the arms).** When you pull a newer engine source, unpack it
  before `mk.sh`, which keeps the folder it finds: `tar xzf sheet3d/engine-source/sculpta-src.tar.gz -C $W/sculpta-src` (save your own
  changes there first).
- Hands (24, SAI, 24 Dec): the drawn hands stay until a character's fingers have to move. See "Settled" in `docs/DECISIONS.md`.
- What can still be seen after the first seven faults: the table in `docs/DECISIONS.md`. Decisions about animation:
  `docs/DECISIONS_ANIMATION.md`.
- The Godot plugin (cloth, hair, soft bodies, water) has its own hand-over: `docs/HANDOVER_GODOT_PLUGIN.md`. Merged on 24 Dec.

## Setting up a new Linux machine

Tried from scratch on Ubuntu 24.04 (4 CPUs, 15 GB memory, no GPU) on 23 Dec, except the lines marked (*). The machine needs `sudo`, and a
GitHub login that can read the private repo `video-lab-pictures`: without the pictures the nine characters can't be built.

```bash
sudo apt-get update && sudo apt-get install -y git curl unzip build-essential                       # (*)
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y                              # (*) tried with Rust 1.100.1
mkdir -p ~/work/rel && cd ~/work
git clone -b linux-validation https://github.com/Sairampv98/video-lab.git
git clone https://github.com/Sairampv98/video-lab-pictures.git                                      # (*) public for now; log in first once it is private
cd rel && for a in SHA256SUMS.txt toolchain_manifest_linux.json video-lab-linux-release-part{1,2,3}.zip; do
  curl -fsSLO https://github.com/Sairampv98/video-lab/releases/download/toolchain-linux-2026-12-19/$a; done    # 1.2 GB
cd ../video-lab && VL_BUNDLE=~/work/rel bash studio/tools/linux/setup_linux.sh                       # 2 to 3 minutes
```

In every new shell, from the repo's root:

```bash
export STUDIO_ENV=$PWD/studio/studio.linux.env PATH=~/video-lab-linux/bin:~/.cargo/bin:$PATH
export GODOT_BIN=~/video-lab-linux/bin/godot-bin PY=~/video-lab-linux/venvs/main/bin/python W=$PWD/dl/sheet3d_tests/tools
```

Then once:

```bash
bash sheet3d/devtools/setup.sh                       # pictures, programs, engine source; must end with "ready"
bash sheet3d/devtools/mk.sh                          # builds both programs into $W/newbin, under a minute
cp $W/newbin/{sculpta,sheet3d} $W/oldbin/            # oldbin = the programs before your change
$PY sheet3d/devtools/ab2.py before newbin            # all nine, the "before"; about 6 minutes with 3 at once
```

The scores should be these, within 0.01 or so (mean outline / colour match, round 54 on Windows; the later rounds changed only the lion's, see `HANDOVER_CLOUD_ROUNDS.md`). Since round 50 `match_views.py` also
scores pictures named `front_left` and the like, so the lion's and the hare's 45 degree views count, at the angle they are labelled;
`sheet3d/devtools/bestyaw.py TAG CHARS` scores each at the angle it was really drawn from (outline: hare 91.49, lion 92.13, sample 93.90, second person 94.09):

| walker | doctor | mannequin | police | woman | sample | person | bhasuraka | shashaka |
|---|---|---|---|---|---|---|---|---|
| 94.32 / 99.04 | 93.61 / 96.30 | 94.29 / 91.17 | 93.76 / 97.22 | 94.06 / 96.40 | 86.98 / 83.80 | 85.74 / 81.76 | 80.80 / 60.86 | 81.13 / 96.83 |
| 94.32 / 99.04 | 93.61 / 96.30 | 94.29 / 91.17 | 93.76 / 97.22 | 94.06 / 96.40 | 93.90 / 92.50 | 94.09 / 90.11 | 92.13 / 74.88 | 91.49 / 98.93 |

First row: at the angles the pictures are named after. Second row: the true mean, which is the goal since round 55 (`match_views.py` prints both).

Traps:

- `setup_linux.sh` changes `studio/studio.linux.env`, which is in git. Never commit it: name the files in `git add`.
- **The source of Sculpta in `$W/sculpta-src` is not in git.** After a change there run `bash sheet3d/devtools/pack_engine.sh --write` before the
  commit, or the change is lost with the machine.
- Set git's name and email to those of the newest commits (`git log -1`).
- Not on a new machine: the build folders and pictures of rounds 31 to 41 (`ab/...`, `round34`). Build a "before" yourself.

## One fault, step by step

1. Look: `bodies.py`, `tips.py`, `wrists.py`, `arms.py`, `foot.py` draw sheets into `$W/ab`; `studio/tools/model_views.mjs MODEL.glb --out X.png
   --hand --centre "x,height,-side"` shows any place close up. Compare with the character's pictures in `$W/ab/TAG/CHAR` (`front.png`, `left.png` ...).
2. Find the cause and prove it with a number, then change `sheet3d/src` or `$W/sculpta-src/sculpta/crates/sculpta/src`, and run `mk.sh`. After a
   failed build `newbin` keeps the old programs.
3. `$PY sheet3d/devtools/ab2.py after newbin`, then `$PY sheet3d/devtools/bodies.py all.png before after`, and look at all nine.
4. Add a test to `studio/tests/test_body_parts.py`. In `studio/`: `SHEET3D=$W/oldbin/sheet3d $PY -m unittest tests.test_body_parts -k NAME` has to
   fail, and pass with `newbin`.
5. Copy the programs to `sheet3d/bin/linux` and run all tests: `$PY sheet3d/devtools/run_tests.py` (522 tests on Windows, about 7 minutes there with three at once,
   6 skipped).
   Since `d550d0e`, `cd studio && python tests/run_all.py` runs every test file on both systems (371 after round 47, 8 skipped on Linux).
6. If Sculpta changed: `pack_engine.sh --write`. Write the docs (see SAI's rules), commit, copy `newbin` to `oldbin`, tell SAI the result.

The Windows programs have to follow, too. Earlier rounds built them on Linux like this (not tried since the tools moved into the repo):

```bash
sudo apt-get install -y mingw-w64 && rustup target add x86_64-pc-windows-gnu; T=x86_64-pc-windows-gnu
(cd sheet3d && CARGO_TARGET_DIR=$W/target-sheet3d cargo build --release --locked --target $T)
(cd $W/sculpta-src/sculpta && CARGO_TARGET_DIR=$W/target-sculpta cargo build --release --locked -p sculpta-cli --target $T)
cp $W/target-sheet3d/$T/release/sheet3d.exe $W/target-sculpta/$T/release/sculpta.exe sheet3d/bin/windows/
```

They can't be tested on Linux; say so in the commit. If you don't build them, write in the docs that the Windows programs are out of date.

## The faults, in the suggested order

The order is by how many characters show the fault and how much it is seen. All were there before round 34. "Cause" is
marked as known, or as a guess to check first. Pictures, only on SAI's computer: `dl/sheet3d_tests/round34` (`f1.png`, `f2.png` bodies, `f3.png`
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
8. **Fingertips of the drawn hands (sample and second person). Fixed in round 42.** The hand's outline is now followed down from the
   wrist (`HandTrack`), so the part past the line's end still counts as hand, and only a real thumb below a fork is made thin. The
   palm's depth ends in a quarter ellipse at the fingertips. Open: a tiny point at the very tip of the sample's fingers. What was
   known before: Seen from the side the
   fingers end in a flat, torn cut with a small round nub under it. `limb_section` in Sculpta's `views.rs` makes the hand as deep as a palm while the arm's
   middle line lies inside the hand's outline, and a thin round finger where it does not (meant for a thumb that stands apart). The line ends at the outer edge of the
   hand, and the fingertips narrow away from it, so the last bit counts as a thumb. Measured in the front outline: person, line's end y 0.5473, outside from height
   0.6637 down to the end of the outline at 0.6577; sample, y 0.5536, outside from 0.6908 to 0.6747. The sample's nub is the longer one,
   as it should be. Round 42 did what was suggested: only a real thumb (`forks`) may take that branch, and the palm's depth gets round towards the
   end of the outline. See it with `tips.py OUT person,sample TAG`.
9. **The hare's ears and tail. The ears fixed in round 50, the tail in round 51; left: a ragged edge between the legs.**
   The tail: from the front and the back the puff is hidden by the body, so the hull made it as wide as the hips, a shelf across the
   back with the puff painted on it (the "bumps beside the tail" were that shelf's edges). sheet3d (`find_puff` in `tail.rs`) now finds
   a short lump on the back below the waist in the side picture, where the back edge steps out by more than 1.5% of the height and
   lower down steps back in (3 to 16% of the height apart, standing out a quarter to all of its height, and no long tail found). It
   takes it out of `left_hull_mask.png` and adds a ball as tall as the lump, reaching as far back (one `ellipsoid` line in
   `model.sculpta`, easy to delete). The hare's back picture shows the puff, drawn lighter, 6.3 cm wide and 7.2 cm tall, so a round
   ball is near enough. Joined to the body with a smooth blend, the seam grew spikes (the hull's field is no true distance outside its
   surface), so it is joined without one. The ball moves with the hips. Hare 91.38 to 91.71 at the true angles; the other eight are
   unchanged (the lion's hanging tail is not taken for one). Left: from the front a small ragged fringe of paint at the crotch, and
   from below the crotch is flat with streaks. Round 50, the ears: The tab behind the left ear came from the 45 degree drawings, which are not drawn at 45 degrees: rendered round, the
   hare's model fits them best seen from about 25, -35, 155 and -160 degrees (outline 86 to 88% there, 69 to 81% at 45). Carved in at 45
   they cut the ears in the wrong places. SAI asked for both written ways to be tried first; both made it worse. Scored at the true
   angles (mean outline / the ears' band): before 89.39 / 72.27, (a) mirrored head 88.95 / 68.54, (b) thin parts taken off 86.75 /
   54.45. Built with the true angles: 90.09 / 80.34, every view better. Round 50 makes that a rule (`sheet3d/src/yawfit.rs`, `build.rs`):
   after the first build of a two-legged character sheet3d renders the model round each angled picture's label (30 degrees either side,
   5 degree steps), and where one fits at least 10 degrees away and 3 points better it builds again with those angles and keeps whichever
   build matches all its pictures better, each angled one at its best angle. The report says which pictures moved and which build it
   kept. Hare 89.39 to 91.38 (ears' band 72.3 to 85.9), the tab and the ragged ear edges are gone; lion 91.61 to 92.16; the sample
   and the second person were built again but kept the first build (their pictures are turned less too, by 5 to 20 degrees, but the new
   angles cost 0.3); the five CC0 characters fit 45 degrees and are not built again. `sheet3d/devtools/ears.py TAG` measures the ears'
   band, `bestyaw.py TAGS CHARS` the views at their true angles.
10. **The neck. Better since round 43.** It was in the shape: the 45 degree pictures cut level steps into the neck above the trunk's top,
   where round 36's smoothing stopped. Their smoothing now goes on half way from the neck to the top of the head (`builtins.rs`, `trunk=`).
   The groove and the bands on the back of the neck are gone, and the bands across the heads of the sample and the second person. Left: a thin
   dark line along the jaw's edge seen from the front (the jaw's underside is flat, because the side picture's outline steps there in one row,
   and it faces down), fine stripes on the neck's side under the ear, and a dark crescent where the back of the doctor's head meets the neck.
   Tried and dropped: painting the jaw's underside from the neck below it; the line stayed, and the undersides of noses and hair got marks.
   **Round 52:** the line and the stripes are gone (`settle_neck` and `Jaw` in Sculpta's `views.rs`). Left: the jaw's edge runs on across the
   woman's long hair, and level bands across the faces of the sample and the second person.
11. **The doctor's coat. Fixed in round 47.** The gap between the legs below the open coat was closed and painted as cloth. In the front picture
   the inside of the coat's back shows there, down to the hem, so the outline is rightly filled; the cloth belongs behind the legs. sheet3d
   (`coat_gap` in `script.rs`) now finds it by colour: above the row where the outline's legs part, the middle shows a colour unlike the legs'
   with the legs' colour on each side. It writes a `carve` that opens the gap in front of a thin sheet at the coat's back, with a comment, so
   it can be deleted. A closed coat or a skirt shows no legs beside the middle and is left alone. Open: the hips stay at the hem (sheet3d
   takes the lowest closed point of the outline for the crotch), so the thighs above the hem do not swing with the legs; and the inner sides
   of the legs in the gap take thin streaks of the coat's colour, seen from below.

Not faults of the shape, but open too:

- `match_views.py` counts a gap that is closed all round (between the shins, when the shoes touch) as body, so a 45 degree
  outline score can jump by 3% without a visible change. See round 35.
- ~~The lion's tail has no bones and starts with a flat cut at the belt.~~ Done in round 59. Left: its upper part is painted in the colours of
  the loincloth, because the back picture shows the cloth's end over it there.
- ~~Heels rounded off underneath; built hands that bend down at the wrist.~~ Done in round 65.
- Left after round 65: the mannequin's thumb, built beside its real place; skin-coloured specks on the thigh beside the wrist (police, woman);
  the upper arm goes up to 3 cm into the chest in the walk; the Linux programs are not rebuilt (cloud batch 35).
- Merged on 25 Dec: cloud batches 25 to 34. The anime look calms a textured character's texture, which wiped painted eyes off the face; what hangs on
  the head bone now keeps its texture (`anime_look.gd`). `Start video-lab.cmd` was tried on Windows and works. Next cloud batches: 35 to 38.
- The police officer's waist is too wide between the straight views: above the belt (1.0 to 1.1 m) the build stands 10 to 22 mm outside the true
  surface at about 50 to 70 and 95 to 110 degrees from the front, on both sides, and 11 mm inside it at 130 degrees on her left. Seen in round 65 while
  the belt was measured; cause not looked for, other people not measured.
- Waiting for SAI (25 Dec: wait, don't build): the head as a larger picture of its own for cartoons, animals and the cyclops. sheet3d does not read
  the face close-ups today, and the plugin session agrees that it would help. Not part of the agreed order yet.
- One coat for four characters: the plugin session has measured the doctor's coat (25 Dec), the start is SAI's decision. The coat was stiff because
  neck, fronts and hem are one edge and all of it was held; now only the top is, 681 of 1,671 points swing (103 before) and 0.05% are
  deeper than 2 mm in the body. Its change to `garment_sheet.py` is not committed yet. Between the shoulder joints there are 27.8 cm (doctor), 27.4
  (walker), 25.0 (police), 23.6 (mannequin) and 22.4 (woman), so each body needs its own rest shape of the same sheet. When a flap
  swings away the coat's shape and paint show on the body under it: the doctor needs closed legs in trousers and a trunk in a shirt, for
  which sheet3d has no tool yet. Node name: `clothes_coat`.
- The woman's cheeks and neck have patches where hair hid them, and the doctor's hair has a flat patch above the ear
  (round 61).
- `bones.py face` reports eyes on the mannequin, which has none. Next in the head's step: the fitted GNM head for
  realistic humans (eyeballs, lids, ears, teeth, speech shapes), see `docs/CHARACTER_REQUIREMENTS.md`.
- Row 23: step 5 (a small model that only suggests a menu choice) is open; steps 3 and 4 were built on 24 Dec.

## Tools for it

`sheet3d/devtools` (see its README; results go to `dl/sheet3d_tests/tools`), run with `$PY`, on Windows with `.venv/Scripts/python.exe`:

- `bash mk.sh` builds `sculpta` from the work folder's `sculpta-src` and `sheet3d` from the repo, into `newbin` there.
- `seamjump.py TAG..` measures the colour jump across the seams on the arms, `arms.py OUT CHARS TAGS` puts arms side by side.
- `rough.py TAG..` counts sharp edges on the forearms, `armbone.py TAG..` shows how far the arm bone lies from the arm's middle,
  `moved.py TAGA TAGB` shows where the body's surface moved, `vox.py CHAR ZLO ZHI SIDE` repeats a build with other voxel sizes.
- `true_distance.py TAG [names]` measures in mm how far a build is from the CC0 model its pictures show, for each part of the body. It needs
  the originals in `dl/sheet3d_tests/m2m` (Mesh2Motion at the commit in `studio/tools/get_clips.py`).
- `armlines.py BINDIR [names]` prints neck, shoulder, elbow and hand heights without building the model.
- `shelves.py TAG..` counts level ledges on the trunk; `ablate.py CHAR VARIANT..` builds one character again with one part of
  the hull left out, to find a cause; `sidediff.py OUT TAGA TAGB CHARS` compares side outlines with the picture;
  `foot.py TAG` makes close views of the foot; `run_tests.py K/N WORKERS` runs part K of N of all test modules.
- `ab2.py TAG BINDIR [names]` builds and scores characters into `tools/ab/TAG`: walker, sample, person, doctor, mannequin,
  police, woman, bhasuraka (the lion), shashaka (the hare). All nine take about 2 minutes. `tools/ab/round34` is the "before".
- `bestyaw.py TAGS CHARS` scores each angled view at the angle it fits best; `ears.py TAG` the hare's ears.
- `ledge.py TAG TAG` measures the chest's step beside the armpit. `bash cl.sh TAG` makes close-ups.
- `run_tests.py` runs every module in `studio/tests`, four at a time unless told otherwise.

On SAI's computer Rust is in `D:\video-studio-out\tools\rust`, not on PATH; `mk.sh` sets it.

After a change to Sculpta, four things go into the commit together: `sheet3d/bin/windows/sculpta.exe` (and `sheet3d.exe`),
`sheet3d/engine-source/sculpta-src.tar.gz`, `sheet3d/engine-patches/sculpta-changes.patch`, and a note that the Linux
programs are out of date, unless they are rebuilt too. Check that upstream plus the patch equals the source.

## SAI's rules

- SAI wants short, plain answers: the result first, then what is left and what SAI has to decide.
- Commit only to `linux-validation`, never push to `main`, and don't touch the `anim-clips` branch. The pushes so far were
  each approved by SAI; that does not cover later ones.
- SAI's pictures stay out of this repo: it is public. They are in the repo `video-lab-pictures`, which SAI keeps public while the cloud machines need it and makes private later. Leave `studio/samples/sheet3d.zip.001` to `.006` alone.
- CPU only, open-source tools, nothing paid (no Gemini, no TRELLIS). One exception by SAI, 24 Dec: the forest deer's back view
  may be made with the Gemini API.
- Only open models whose licence allows commercial use. The one exception is UniMate, SAI's choice: its clips are marked as not for
  commercial use (`docs/DECISIONS_ANIMATION.md`).
- Don't edit `sfx_cuts.py`, `mix.py`, `sa_audio.py`, `sa_library.py`, or the sound and mix steps of `job.json`.
- Keep Windows line endings in `studio/tests/test_review.py`, `test_editor_bridge.py`, `studio/tools/vector_bridge.py` and
  `VECTOR-SYNC.md`. Never commit `studio/studio.linux.env`.
- Keep `sheet3d` and `sculpta` together: they are built and shipped as a pair.
- Keep DECISIONS.md, GET_EVERYTHING.md and CHARACTER_SHEET_PROMPT.md up to date, and add a section to
  HANDOVER_CLOUD_ROUNDS.md after each commit.
- New tools go into `sheet3d/devtools`, without fixed paths. Third-party programs stay at their pinned versions (`studio/PINS.md`).
- Ask before anything that costs money, posts publicly or installs something. SAI allows the build VM for Linux tests; it
  costs money while it runs, so stop it afterwards.
