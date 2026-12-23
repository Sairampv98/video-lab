# Carrying on from SAI's computer

Until 22 Dec 2026 the work on video-lab ran in a Linux cloud session. From here a session on SAI's Windows computer
carries on (the Claude desktop app, or Claude Code in a terminal), in SAI's own clone. This page is what that session
needs to start; everything else is in the repo.

**Since 23 Dec 2026, start with `docs/HANDOVER_NEXT_SESSION.md`:** the open faults in order, and the prompt to paste.

## Where to start

Use the clone you already have (the toolchain bundle puts it at `C:\Users\user\work\video-lab`, with `.venv`), and open
the session in that folder (the repo root, the one with `studio\`, `sheet3d\` and `docs\`). Bring it up to date first:

```
git fetch origin
git checkout linux-validation
git pull
```

With no clone yet: `git clone https://github.com/Sairampv98/video-lab.git`, then the same three lines, then the
toolchain as `studio/TOOLCHAIN-BUNDLE.md` says.

Your own character pictures (the lion, the hare, the deer, the cyclops) are not in git: put each character's pictures in
`studio\projects\<project>\pictures\<character>\` (for example `projects\lion_and_rabbit\pictures\forest_deer\`),
where git ignores them.

After a round that ran in the cloud, read `docs/HANDOVER_CLOUD_ROUNDS.md` (newest section first) as well.

## The first message to give the session

> We're carrying on video-lab on the linux-validation branch. Read docs/HANDOVER_DESKTOP.md, then docs/DECISIONS.md,
> docs/GET_EVERYTHING.md and the round notes at the end of sheet3d/prompts/CHARACTER_SHEET_PROMPT.md. Then take the next
> row under "Being built" in DECISIONS.md that isn't built yet, and build it: find the cause first, fix it, check it on
> the CC0 test models, run the tests, update DECISIONS.md and the round notes, and commit. Tell me what you found before
> you start on the row after it.

Each later round: "Take the next row from DECISIONS.md" is enough.

## Rules this work has kept

- Commit to `linux-validation`. Never push to `main`: `main` is the Windows line, and SAI moves work there.
- SAI's own pictures stay out of git (the repo is public). The CC0 walker's `sample_pictures` are the one exception.
- Open-source tools only, and the CPU is enough: no paid services, no GPU needed for the tests.
- Keep `docs/DECISIONS.md`, `docs/GET_EVERYTHING.md` and `sheet3d/prompts/CHARACTER_SHEET_PROMPT.md` up to date as you go.
  A settled choice moves to "Settled" with the date and the answer.
- Ask SAI before anything that costs money, posts in public or installs something on this computer.
- Some files have Windows line endings and must keep them: `studio/tests/test_review.py`, `test_editor_bridge.py`,
  `studio/tools/vector_bridge.py`, `VECTOR-SYNC.md`.
- Another line of work owns `sfx_cuts.py`, `mix.py`, `sa_audio.py`, `sa_library.py` and the sounds and mix steps in
  `job.json`: change them only for that work.
- `sheet3d` with no subcommand opens its window and waits: always give it one (`build`, `preview`, ...).

## Building and testing

- **sheet3d** (Rust, `sheet3d/src`): the built programs are in `sheet3d/bin/windows/` (`sheet3d.exe` and its engines
  `sculpta.exe`, `sculta.exe`). Changing the Rust code needs Rust (rustup.rs), then `cargo build --release` in
  `sheet3d\` and a copy of `target\release\sheet3d.exe` over `bin\windows\sheet3d.exe`. The Linux copy in
  `bin/linux/` is rebuilt on Linux; say in the commit that it is out of date if you change the Rust code.
- **Tests**: from `studio\`, with `studio\studio.env` set up, run the test list in `docs/GET_EVERYTHING.md` (section 6) with
  `..\.venv\Scripts\python.exe -m unittest ...`. On 22 Dec all 153 passed on Linux, and all 154 on Windows after row 15b-3
  (three skipped; one process per module, four at a time, takes under a minute).
- **The CC0 test models**, to check sheet3d on real shapes with a true model to compare against:
  - the walker (a man), with its pictures in the repo: `studio/projects/cc0_sample`;
  - eleven more (a cat, a dog, two horses, an eagle, six people), pictures made from a Mesh2Motion clone:
    `studio/projects/cc0_zoo/README.md`.
  Build with `python -I tools\script3d.py models <script.json> --out <folder> --pictures <pictures>`, then compare a build
  with its source model: `node tools\model_views.mjs BUILT.glb --out built.png` and
  `node tools\model_views.mjs SOURCE.glb --out source.png --facing z` (add `--head` for faces, `--hand` for the left hand,
  `--clip talk --at 0.5` to see the mouth open). Look at both, side by side, before calling a row done.

## What the last rounds changed (22 Dec), and where

- Head shape (15b-1): `sheet3d/src/prep.rs` `angled_agreement` measures each 45-degree picture where the engine places it
  and slides it to where it fits (`write_angled` pads it); the report says how far.
- Face template (15b-2): `sheet3d/src/face.rs` finds the nose in the side outline, writes `left_hull_mask.png` without it
  and adds it back narrow. `studio/tools/bones.py` puts the mouth on the lips (not the nostrils) and closes the lips at
  rest. `studio/tools/layers.py` keeps clothes off the head.
- Four-legged bodies (15b-3): `sheet3d/src/quad.rs` `barrel` writes the round barrel the hull is kept inside, and
  `build.rs` gives a four-legged character's outlines one scale (`hull_px`); `studio/tests/test_quad_body.py` checks both
  on a drawn animal. The first part: `quad.rs` `top_outline` writes `top_hull_mask.png`, the outline from above,
  from the front, back and side pictures.
- `studio/tools/sheet_views.mjs` frames by the widest view, so long animals and wings are not cut off.
- 22 Dec, later: wings (row 15b-5) are built in `sheet3d/src/wings.rs`, with `studio/tests/test_wings.py`. New tools:
  `studio/tools/sheet_pictures.py` (nine views on one sheet; it calls the paid Gemini API with `GEMINI_API_KEY`),
  `studio/tools/match_views.py` (how closely a model matches its pictures; the goal is 90 to 95%) and
  `studio/tools/mesh_quality.py` (lighter models). Tails on two-legged characters
  (row 15b-9) are in `sheet3d/src/tail.rs`, with `studio/tests/test_tail.py`. Many legs and
  tentacles (row 15b-11) are in `sheet3d/src/legs.rs`, with `studio/tests/test_many_legs.py`. The next row is 15b-12.
