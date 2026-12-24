# A character sheet with Qwen-Image-Edit on a free Colab T4

`sheet_pictures.py repaint` pays a picture service for each sheet. Qwen-Image-Edit 2509 paints the same nine views on a free
Colab T4 instead: nothing to pay, about 5 minutes for nine pictures once it is loaded. The model, the 4-bit version, the
engine (Nunchaku) and both LoRAs named below are Apache-2.0. It does not run on SAI's computer.

## The files

| File in `studio/tools/colab_qwen` | Where it runs | What it does |
|---|---|---|
| `qwen_on_colab.ipynb` | Colab | everything below in one notebook, with the scripts inside; written by `make_notebook.py`. Its cells have not been run as a notebook yet, the scripts in it have |
| `setup.sh` (`setup.sh maps`) | Colab | downloads the models, installs the packages |
| `qwen_t4.py encode`, `draw`, `maps` | Colab | text encoder; pictures; material maps |
| `qwen_jobs.py make`, `take` | here | the guides and words for nine views; checks what comes back |
| `sheet3d/devtools/prompt_lab.py` | here | compares words and picture models with scores |

| Model (all Apache-2.0) | Size | What for |
|---|---|---|
| `lite-infer/qwen-image-edit-2509-lightning-4steps-nunchaku-lite-int4_r32-bnb4-text-encoder` | 6 GB | only its text encoder, VAE and tokenizer |
| `nunchaku-ai/nunchaku-qwen-image-edit-2509`, `lightning-251115/svdq-int4_r32-...-4steps-251115` | 11.5 GB | pictures in 4 steps |
| the same repository, `svdq-int4_r32-qwen-image-edit-2509` | 11.5 GB | material maps |
| `Comfy-Org/Comfy-Tatami` | 1.7 GB a map | the five material LoRAs, 3 VAEs, 3 embeddings |
| Nunchaku 1.3.0dev20260306, wheel `cu12.8torch2.10-cp313` from its GitHub release | | the engine, in its own Python `/content/nk` |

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
  written from and the camera one again with `qwen_t4.py`. Both are made for this model:
  - `dx8152/Qwen-Edit-2509-Multiple-angles` turns the camera from words alone, but not to exact angles, and "from above" stays a
    slanted view with the face. With the camera guide it is not needed.
  - `tarn59/character_turnaround_sheet_qwen_image_edit_2509` draws four views on one picture (`--size 2080x864`) from the front
    drawing alone, with good hands. No top view and no exact angles, so it makes first drawings, not the sheet for the final model.
- Not used: `nunchaku-lite` (it wants `DIFFUSERS_TRUST_REMOTE_KERNELS`, which runs unchecked code from the hub) and the PyPI package
  `nunchaku`, which is another project.
- **Detached runs:** a finished chain that a cell started stays a zombie until the cell's kernel polls it, so `kill -0 PID` in a second
  chain waits for ever. Wait for a file instead.

## Results (Dec 24, one try each, seed 0, 768 px)

| Character | Score (outline / colour) | What is seen |
|---|---|---|
| trader, drawn with black lines | 96.4 / 95.1 | all nine angles right; fingers in five views, block hands in left, right, -135 and top |
| baker, soft 3D look | 96.8 / 97.2 | eight views kept 96 to 99% of their outline; **the top view is wrong** (skirt, legs and shoes laid flat below the head) and `take` names it; block hands in left and right |
| police officer, photo textures | 93.7 / 94.8 | fingers in every view; the two front 45 degree views came out at about 55 and 50 degrees (outline kept 82 and 87%) and `take` names them |

The scores flatter: the views are painted over sheet3d's own first model, so they partly measure it against itself. Where the
guide shows a block hand, the words "a thumb and four fingers" do not always win. Asking for the hands of a second picture
gave real fingers in the side views but moved the outline (93.1 / 88.7) and drew the top view as two people, so it is not used.

## Material maps: Comfy Tatami

Five LoRAs split a flat texture, seen from straight above, into basecolor, normal, height, roughness and ambient occlusion:

    bash /content/setup.sh maps
    /content/nk/bin/python /content/qwen_t4.py maps /content/maps /content/tex/*.png      # --only normal,height

- **It fits:** 13.6 GB of the T4's 14.6 at 1024 px, 8 s a map, 10 s to change the LoRA. No smaller version of the LoRAs was found on the
  hub on Dec 24, only smaller base models, and none is needed. What made it fit: the LoRA goes to the card layer by layer, and the VAE works in tiles.
- The answers are converted: basecolor from linear light to sRGB, height from distance (near is dark) to height (near is bright). Normals are OpenGL's (green up).
- It makes no textures. `draw` can: a grey picture and the words "Replace the grey picture completely by a photograph of ...", 39 s at 1024 px.

Three CC0 materials of Poly Haven against their own maps (the colour map went in instead of a photograph, and the LoRAs may have
been trained on these materials, so this is a rough check):

| Map | Bricks | Planks | Leather | Verdict |
|---|---|---|---|---|
| basecolor, mean error (0 to 1) | 0.07 | 0.05 | 0.04 | good |
| ambient occlusion, correlation | 0.79 | 0.88 | 0.33 | right pattern, too weak |
| height, correlation | 0.74 | 0.63 | -0.05 | right on clear shapes; its range is stretched to the full scale, so set the depth yourself |
| normal, mean error in degrees (a flat map) | 19 (24) | 4.0 (4.0) | 2.3 (2.3) | right direction, too shallow; no better than flat on smooth surfaces |
| roughness, correlation | -0.14 | 0.50 | 0.60 | not to be trusted; the mean is 0.2 off |

Made-up textures (red wool, brown leather, grey bark) from Qwen: the wool is usable; the leather came with stitched seams and vignetting, the
bark as a cut trunk. **None tiles**, although the words asked for it. Comfy's own workflow (`image_tatami_t2mat.json`) uses special
nodes (SeamlessTiling) and another picture model for that. Next to try: the same wrapping in `draw`.
