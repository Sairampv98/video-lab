# BasinShapers/unimate-webgpu: the UniMate weights

- Page: https://huggingface.co/BasinShapers/unimate-webgpu, revision `b075f30f4406a2a25aa9f824e7d0969fabacc820`
- What it is: UniMate's `unimate_uniml3d_f60_v3` checkpoint (74,469,840 parameters) and the Flan-T5-base text encoder,
  packed as plain float16 files. Upstream weights: https://huggingface.co/Linzhan/UniMate
- Licence: **CC BY-NC 4.0 for the UniMate weights: not for commercial use.** Flan-T5-base is Google's and keeps its own
  licence. The authors also say they give no warranty that generated motions are free of third-party rights; the training
  data includes Mixamo, Truebones ZOO and Objaverse-XL.
- Used in: `studio/tools/unimate_cpu.py`. Every clip it makes carries its prompt and this licence in the GLB's extras
  (`unimate`). SAI decides where such a clip may be shown.
- Where the files go: `UNIMATE_DIR`, or `<STUDIO_OUT>/models/unimate`. They are not in the repo. Needed:
  `unimate-fp16/` and `t5-fp16/` (about 370 MB). `python -I tools/unimate_cpu.py build` then makes the ONNX files.
  `check` also needs `skeletons/go2/` and Kaminos's clip `go2-an-object-jumps-forward-s2.json` in `check/`.

The human model
- Pages: https://huggingface.co/Linzhan/UniMate (the authors' own weights, CC BY-NC 4.0: not for commercial use) and
  https://huggingface.co/datasets/Linzhan/UniML3D (their dataset; only its human skeleton is used).
- The authors publish seven checkpoints. `unimate_uniml3d_f60_v3` is the one they recommend for any skeleton;
  `unimate_mixamo_f60_v2` (47.8 million parameters, one human skeleton of 22 joints) is the one they recommend for Mixamo,
  that is people; `unimate_truebones_f60_v2` is for the Truebones animals. The others are variants or older.
- We use v3 for animals and the Mixamo one for people. Of 18 walks and runs made with each on our person (the same words,
  seeds and foot planting), 5 of v3's got a walking speed and 1 slid under 15% of a stride; all 18 of the human model's
  got a walking speed and 16 slid under 15%. The Truebones model is not used: the authors call the origin of that training
  data unclear. v3 was taught on that data too.
- Files, never in the repo: `unimate_mixamo_f60_v2/checkpoints/checkpoint_step_120000.pt` and `dataset_stats.npy` from
  Linzhan/UniMate, `features/mixamo/cond.npy` from the dataset. `python -I tools/unimate_cpu.py human FOLDER` then makes
  `<UNIMATE_DIR>/human`. The files are read without torch and without running any code in them.

Credit line: Motion model weights: UniMate (Mou et al.), CC BY-NC 4.0, packed by BasinShapers.
