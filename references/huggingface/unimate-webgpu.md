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

Credit line: Motion model weights: UniMate (Mou et al.), CC BY-NC 4.0, packed by BasinShapers.
