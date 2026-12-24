# A character sheet with Qwen-Image-Edit on a free Colab T4

`sheet_pictures.py repaint` pays a picture service for each sheet. Qwen-Image-Edit 2509 paints the same nine views on a free
Colab T4 instead: nothing to pay, about 5 minutes for nine pictures once it is loaded. The model, the 4-bit version, the
engine (Nunchaku) and both LoRAs named below are Apache-2.0. It does not run on SAI's computer.

## Steps

1. Here, make the files (DIR holds the first drawings with `about.json`, MODEL.glb is sheet3d's first model of them):

       .venv\Scripts\python.exe studio\tools\sheet_pictures.py repaint MODEL.glb --pictures DIR --out DIR2 --dry-run
       .venv\Scripts\python.exe studio\tools\colab_qwen\qwen_jobs.py make DIR2

2. A Colab runtime with a T4 (`guides/colab-api-mcp.md`). Upload `studio/tools/colab_qwen/setup.sh`, `qwen_t4.py` and the
   folder `DIR2/qwen` (as `/content/job`).
3. In cells, each one detached with a log file, because a call through the MCP server is cut off after about a minute. **Keep a cell
   busy all the time** (one that reads the log for 50 seconds, again and again) and download each picture as it appears: on Dec 24 two
   runtimes vanished with everything on them, one of them in the middle of a detached run about ten minutes after the last cell. The
   reason was not shown; Colab most likely took them for idle:

       bash /content/setup.sh                                                      # 17 GB of models, 4 minutes; the log ends with READY
       python /content/qwen_t4.py encode /content/job/jobs.json /content/job.pt    # about 1 minute for nine views
       /content/nk/bin/python /content/qwen_t4.py draw /content/job.pt /content/out    # about 1 minute to load, 32 s a picture

   One view again with another seed: `draw /content/job.pt /content/out a45 --seed 1`.
4. Download `/content/out`, then here:

       .venv\Scripts\python.exe studio\tools\colab_qwen\qwen_jobs.py take DIR2 DOWNLOADED

   It names every view whose outline moved. Look at the pictures yourself too: hands, boots and the top view are where it fails.
5. Runtime > Disconnect and delete runtime.

## What to know

- **The text encoder is needed.** It is Qwen2.5-VL 7B (5.8 GB in 4 bits) and it sees the pictures as well as the words. It does
  not fit on the card beside the picture model, so `encode` runs first and saves its result; `draw` never loads it.
- **Memory and speed:** the picture model takes 11 GB, the peak is 11.7 GB of 15. 4 steps of 7.5 s at 768 px; at 1024 px a step takes 17 s.
- **The guide must be as large as the picture that comes out.** With guides shrunk to 512 px it ignored them, and two different
  views faced the same way. `draw` sets this itself.
- **A T4 has no bfloat16**, and Nunchaku's 4-bit layers in float16 gave black or noisy pictures. `qwen_t4.py` says at the top what
  was wrong and what it does about it. A newer card does not need this.
- **LoRAs** go in with `--lora FILE.safetensors=1.0` and cost next to no time. Both were tried with the experiment that `qwen_t4.py` was
  written from; the option in this cleaned-up version has not run on a T4 yet. Both are made for this model:
  - `dx8152/Qwen-Edit-2509-Multiple-angles` turns the camera from words alone, but not to exact angles, and "from above" stays a
    slanted view with the face. With the camera guide it is not needed.
  - `tarn59/character_turnaround_sheet_qwen_image_edit_2509` draws four views on one picture (`--size 2080x864`) from the front
    drawing alone, with good hands. No top view and no exact angles, so it makes first drawings, not the sheet for the final model.
- Not used: `nunchaku-lite` (it wants `DIFFUSERS_TRUST_REMOTE_KERNELS`, which runs unchecked code from the hub) and the PyPI package
  `nunchaku`, which is another project.
- Textures: `Comfy-Org/Comfy-Tatami` (Apache-2.0) is five LoRAs that split a finished texture into colour, normal, height, roughness and
  shadow. It does not invent textures. Not tried here.

## Results (Dec 24, one try each, seed 0, 768 px)

| Character | Score (outline / colour) | What is seen |
|---|---|---|
| trader, drawn with black lines | 96.4 / 95.1 | all nine angles right; fingers in five views, block hands in left, right, -135 and top |
| baker, soft 3D look | 96.8 / 97.2 | eight views kept 96 to 99% of their outline; **the top view is wrong** (skirt, legs and shoes laid flat below the head) and `take` names it; block hands in left and right |
| police officer, photo textures | not scored | five of nine views drawn before the runtime vanished; all five right, with fingers |

The scores flatter: the views are painted over sheet3d's own first model, so they partly measure it against itself. Where the
guide shows a block hand, the words "a thumb and four fingers" do not always win. Asking for the hands of a second picture
gave real fingers in the side views but moved the outline (93.1 / 88.7) and drew the top view as two people, so it is not used.
