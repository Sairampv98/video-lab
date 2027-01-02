# The specs: start here

1 January 2027. Read [../docs/NOW.md](../docs/NOW.md) and this page, then only the part that you work on. What exists: [../docs/CAPABILITIES.md](../docs/CAPABILITIES.md). Why we do this: [VISION.md](VISION.md). What exists today: [the audit](../docs/research/2027-01-01-audit/README.md).

| Part | Letter | State | What it is for |
|---|---|---|---|
| [desk-safe](desk-safe/SPEC.md) | K | done here: K1 to K11; K12 on SAI's Windows computer | the desk never destroys work and never hides a problem |
| [desk-script](desk-script/SPEC.md) | S | done: S1 to S12 | dialogue, transitions and camera in the form |
| [desk-run](desk-run/SPEC.md) | R | done: R1 to R11 (R1 on Windows waits for SAI's computer) | stop a run, run one step, repeat a note, see why it stopped |
| [desk-projects](desk-projects/SPEC.md) | P | done here: P1 to P8 (batches 92, 93); Windows on SAI's computer | open, copy, rename and put away projects |
| [direction](direction/SPEC.md) | D | done: D1 to D3 (batch 91); the rest draft | camera, light and focus chosen before the costly steps |
| [memory](memory/SPEC.md) | M | done; the fresh-session check passed on 2 January (9 of 11, one stale answer fixed) | how a new session learns what exists |
| [library](library/SPEC.md) | A | building: A1, A2, A4, A5, A8, A11, A12 done here (batch 94); the rest in batch 95 | every asset kept once, named, and found again |
| [learning](learning/SPEC.md) | T | done: T1 to T7 (batches 96, 97); T8 on SAI's computer | record good work, so that a small model can learn from it |
| desk-place | L | not written | set pieces and people on a map |
| scene-editors | E | waits for test results | Doop and the Manim editors: a person edits web and Manim scenes |
| people | F | waits for test results | skin maps, head page, hair, clothes, Humanoit, our own versions of Epic's files |
| models-3d | G | waits for test results | Kandinsky3D against sheet3d and the other generators |
| look | C | waits for test results | relighting, colour |
| world, movement, sound | W, B, V | not written | shore, sky, glass; acting, falling; voices, effects, music |
| [templates](templates/SPEC.md) | U | recorded, not approved | kinds of video that SAI likes, as starting points for new films |
| [splats](splats/SPEC.md) | Y | recorded, not approved | Gaussian splats beside meshes, perhaps for the next version |

States: not written, recorded, waits for test results, draft, approved, building, done. The order of the work and the text to paste for the cloud machine: [CLOUD_START.md](CLOUD_START.md). What the batches left open: [OPEN.md](OPEN.md).

## Rules

1. **One part, one spec, at most 80 lines.** If it grows longer, split the part.
2. **The spec says what is true now.** It is not a diary. Git keeps the history.
3. **Every requirement has a number and a check.** Numbers are never used twice.
4. **No building before the part says approved.** Only SAI approves.
5. **Look first.** Each spec lists what already exists. Add to it before you write something new.
6. **A person can do it in the desk.** A new ability without a control in the desk is not done, unless its spec says why.
7. **The code wins over the spec about what exists today.** If they disagree, write it in the report and correct the spec in the same change.

## When SAI wants something new or changes their mind

1. Write `PART/changes/NNN-name.md`, at most 20 lines: what SAI said, which requirements change, what it breaks, what it costs.
2. If it goes against an earlier decision, show both to SAI and ask which one holds.
3. After the yes, change the spec itself. A dropped requirement leaves one line: `D4 dropped on DATE, because ...`.
4. Move the change file to `PART/changes/done/`.

## When there is no example to copy

1. Say in one sentence what the viewer should notice or feel.
2. Write three checks that a person can answer with yes or no.
3. Make the smallest version, and two others that differ in one thing.
4. SAI picks. The pick and the reason go into the spec: now there is an example.
