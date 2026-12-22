# Text for three docs that another branch is changing

`docs/DECISIONS.md`, `docs/HANDOVER_DESKTOP.md` and `docs/GET_EVERYTHING.md` are being changed on `linux-validation`, so
`anim-clips` leaves them alone. This is the text they need about the animation work, ready to paste when `anim-clips` is
merged. Written 2026-12-22 against `linux-validation` at `5852e91`. Delete this file after the merge.

## 1. `docs/GET_EVERYTHING.md`

### Section 3, "Added since the releases": add these rows to the table

```
| Mesh2Motion's clips (343 files: 9 bodies, the licence file) | SAI's `dl/anim/cc0_clips` (taken from `github.com/Mesh2Motion/mesh2motion-app` at `342da149`) | CC0 1.0 (code MIT) | ready-made clips (`"from": "mesh2motion"`), the motion scripts, contacts' poses, the Movements page | unpack into `dl/anim/cc0_clips/<body>/` at the repo root (git ignores `dl/`), or set `MESH2MOTION_CLIPS` to the folder; `tools/check_pins.py` checks every file against `studio/pins/mesh2motion-clips.sha256.txt` |
| Character models for the animation tests (`dragon`, `dragon_drawn`, `eagle`, `fox`, `kaiju`, `person`, `seagull`, `trex`) | SAI's `dl/anim/models`, built with sheet3d from CC0 sources | as their sources (CC0) | `tests.test_contacts`, the contact and prop test scenes | `dl/anim/models/*.glb`; not in git, not in a release |
```

### Section 4, "Model files": add this row, and change the line under the table

```
| UniMate, two models (optional) | general `unimate_uniml3d_f60_v3`: `huggingface.co/BasinShapers/unimate-webgpu` at `b075f30f` (`unimate-fp16/`, `t5-fp16/`, about 370 MB). Human `unimate_mixamo_f60_v2`: `huggingface.co/Linzhan/UniMate` (`checkpoint_step_120000.pt`, `dataset_stats.npy`) and `cond.npy` from the dataset `huggingface.co/datasets/Linzhan/UniML3D` (`features/mixamo`) | **CC BY-NC 4.0: not for commercial use.** Code MIT; Flan-T5-base Apache-2.0 | `"from": "unimate"` clips made from words (`tools/unimate_cpu.py`); every clip is marked not for commercial use in its GLB | `UNIMATE_DIR` (default `<STUDIO_OUT>/models/unimate`), then `python -I tools/unimate_cpu.py build` once, and `human FOLDER` for the human model. `references/huggingface/unimate-webgpu.md` has the details |
```

Replace "Not downloaded, waiting on SAI's yes (see DECISIONS.md): TripoSR, UniMate weights (CC BY-NC 4.0)." with:

```
Not downloaded, waiting on SAI's yes (see DECISIONS.md): TripoSR. UniMate stays an option (SAI, 22 Dec 2026), with its
clips marked not for commercial use; the default clip source is our presets.
```

### Section 5, "Not in git": add these rows

```
| Motion scripts read from Mixamo (2,446) or made with UniMate | Mixamo's data may not be passed on; UniMate's is not for commercial use | `<STUDIO_OUT>/motions/mixamo/` and `<STUDIO_OUT>/motions/unimate/` (or `MOTION_SCRIPTS`). `tools/motion_script.py` refuses to write them inside a git folder. Read Mixamo's FBX files again with `python -I tools/motion_script.py read --mixamo FOLDER --jobs 4` |
| Animation test inputs (`dl/anim/models`, `dl/anim/cc0_clips`) | `dl/` is ignored; the clips are CC0 but large, the models are test builds | the repo root's `dl/anim/`; a worktree reads the main clone's through `MESH2MOTION_CLIPS` |
```

### Section 6, the test list: add

```
tests.test_clip_check tests.test_contacts tests.test_hold tests.test_light tests.test_motion_script tests.test_retarget_clips tests.test_pins
```

### Section 6 or 7: add this paragraph about worktrees

```
A git worktree (a second folder of the same clone, such as `video-lab-anim` for `anim-clips`) has no `node_modules`
and no `.venv` of its own. In its `studio/` folder run `npm ci` (never `npm install`: it moves packages off the lock),
and use the main clone's Python (`..\video-lab\.venv\Scripts\python.exe` on Windows). Point `MESH2MOTION_CLIPS` at the
main clone's `dl/anim/cc0_clips`, since `dl/` is not shared between worktrees.
```

## 2. `docs/HANDOVER_DESKTOP.md`

### "What the last rounds changed (22 Dec), and where": add

```
- Animation (branch `anim-clips`, merged on <date>): a character's clips come from our presets (the default),
  Mesh2Motion (CC0), motion scripts or UniMate (not for commercial use), per action, per character or for a whole run
  (`script3d.py models --animation SOURCE`); `tools/clip_source.py`. People's movements are kept as text in
  `studio/motions` (`tools/motion_script.py`, with styles such as `walk+tired`). Props in people's hands: grip, pick up,
  put down, give, throw, two-handed blows (`tools/hold.py`, `tools/handling.py`). Contacts written in the script, faked
  and quick on the CPU (`tools/contacts.py`): a leap out of water with a splash, a bounce on something soft with a dent,
  and since 22 Dec a walk round to the piece and actions before and after the bounce (`"at"` on the contact). The review
  desk's Movements page has a Contacts row. `"sun_from": "original"` gives a scene the light it had before the new sun.
  Decisions and the open faults: `docs/DECISIONS_ANIMATION.md` (move its rows into DECISIONS.md and delete it after the
  merge). Check it with `tests.test_contacts`, `test_hold`, `test_retarget_clips`, `test_motion_script`, `test_clip_check`,
  `test_light` and `test_pins`.
```

### "Rules this work has kept": add

```
- Mixamo's data and UniMate's clips stay out of the repo and out of releases: Mixamo's may not be passed on, UniMate's
  are not for commercial use. Mesh2Motion's clips are CC0 but live in `dl/anim/cc0_clips`, which git ignores.
- Contacts (a leap, a bounce, later a bite or a grab) are written in the script and faked: no full simulation.
```

## 3. `docs/DECISIONS.md`

### Row 22, "Animation clips for the models": replace its Notes with

```
Merged from `anim-clips` on <date>. Built: feet planted in our clips; Mesh2Motion's CC0 clips carried over to our skeletons
(people, four legs, birds, dragons, kaiju); UniMate on the CPU, its clips marked not for commercial use; movements as
text with styles; props in hands; contacts written in the script (leap and splash, bounce and dent, walk to the piece
with actions before and after); a Contacts row on the Movements page; `"sun_from": "original"`. The decisions and the
17 open faults are in the rows moved from `docs/DECISIONS_ANIMATION.md` (below). Still to decide: cloth (the bedsheet:
Blender's cloth or tinyNeDO), the one file the editor and the LLM both edit, and last, reuse of Mesh2Motion's web editor
for people's rigs
```

### Row 7 of "What has to be done next" (`15b-18`, the mouth): change "Needs" to

```
`contacts.py` from `anim-clips` (merged on <date>)
```

### "Settled": move the rows across

Copy every row of the "Decided" table in `docs/DECISIONS_ANIMATION.md` into "Settled" as it stands at the merge (15 rows
on 22 Dec, dated 2026-12-22), the two rows of its "To decide later" table into "Now" or "Offered as next steps", and its
list "What still looks wrong" under row 22. Then delete `docs/DECISIONS_ANIMATION.md` and this file.
