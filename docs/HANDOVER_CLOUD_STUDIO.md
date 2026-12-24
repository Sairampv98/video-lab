# Hand-over: the cloud-studio branch

Work on SAI's list of 24 Dec 2026, done on a Linux cloud machine (4 CPUs, 16 GB, no GPU, a short list of hosts) at the same time as
another Claude session on SAI's Windows computer. Branch `cloud-studio`, started from `linux-validation` at `830941c`. Only the files
this session owns are changed, so SAI can merge it without conflicts. Nothing here is merged; SAI merges.

## Where it stands

- **Done:** step 1 (current Linux programs).
- **Next:** step 2 (script3d.py check notices missing files), then the study 8a (`docs/FILMS_FROM_CODE.md`), then steps 3 onward.

To go on from here: `git fetch origin && git checkout cloud-studio`, `bash studio/tools/linux/cloud.sh` (must end with READY),
`. ~/video-lab-linux/env.sh`, then the next step above. The reference films SAI showed are outside git (`~/cloud_reference`); never commit them.

## The machine

- `cloud.sh` ended with READY on the first try (about 3 minutes). Reached: github.com, release-assets.githubusercontent.com, Ubuntu's apt
  servers, Google's Chrome for Testing download. Blocked and not needed: huggingface.co. A test run also tried www.google.com (blocked, 403);
  no test failed by it.
- `import bpy` does not work here (no Blender Python), so step 7 (`mesh_edit.py`) is skipped on this machine.

## Step 1: current Linux programs

Commit: `sheet3d/bin/linux: sheet3d of round 56 and Sculpta of round 54`.

- Before: `sheet3d/bin/linux` held sheet3d of round 51 and Sculpta of round 43. All tests with them: 409 tests, 8 skipped, 5 failed, all in
  `test_body_parts`: `test_a_narrow_slit_between_the_legs_is_opened_in_a_45_degree_picture` (round 56),
  `test_an_arm_hangs_where_its_colour_is_in_the_side_picture` (round 53), `test_the_jaw_rises_from_the_chin_to_both_sides` and
  `test_the_neck_is_round_and_not_cut_flat_at_its_sides` (round 52), `test_the_side_of_the_head_has_one_hairline` (round 54).
- Built with `bash sheet3d/devtools/mk.sh` from the source in git (the Sculpta source unpacked from `sheet3d/engine-source/sculpta-src.tar.gz`
  matches the tarball file for file). No source changed. Only `sculpta` and `sheet3d` were copied; `sculta`, `rootcause` and `gltfpack` are unchanged.
- After: 414 tests (with step 2's five new ones), 8 skipped, none failed.
- Skipped, so not checked here: TRELLIS, filmcraft-cli, soundcraft-cli, texturecraft-cli, a loverocks build, Blender Python, a Windows-only
  window list, Shotcut's GUI.
- The Windows programs in `sheet3d/bin/windows` are already those of round 56 / 54.
- Lines for the shared documents after the merge: `docs/CLOUD_NEXT.md` and `docs/HANDOVER_CLOUD_ROUNDS.md` can drop "The Linux programs are
  still those of round 51 (Sculpta of round 43)".
