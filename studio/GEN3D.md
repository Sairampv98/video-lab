# Model generators (picture to 3D, text to 3D, change a model with words)

sheet3d builds every character and prop from its pictures. Beside it the studio can use a model **generator**:

| id | what it does | licence | runs on |
|---|---|---|---|
| `triposr` | one picture to a 3D model | MIT (code and weights) | NVIDIA, AMD (ROCm), Intel (XPU), Apple, CPU |
| `sf3d` | one picture to a textured 3D model (Stable Fast 3D) | Stability AI Community License: free for research, non-commercial use, and commercial use under US$1M revenue a year | NVIDIA, AMD (ROCm), Intel (XPU), Apple, CPU |
| `makehuman` | words to a **dressed person with bones** and a face that moves | what it makes is CC0; the program MPFB and our script for it (`makehuman_blender.py`) are GPL-3.0 | CPU, about 11 seconds; needs Blender |
| `trellis_image` | one to eight pictures of a subject to a 3D model with vertex colours | MIT (its picture network DINOv2: Apache-2.0) | NVIDIA (tested on a Tesla T4), or the CPU with about 5 GB of free memory |
| `trellis_text` | words to a 3D model | MIT | NVIDIA with 16 GB or more only |
| `trellis_edit` | change a model with words (a clean-up, new colours, a new material) | MIT | NVIDIA with 16 GB or more only |

Nothing is bundled and nothing is downloaded by the studio. **Put a generator's folder in place and the review desk
finds it**: its Models page then offers it for each character and prop, and it runs on the fastest accelerator the
computer has. The list is `studio/gen3d/backends.json`; the code is `tools/gen3d.py` and `tools/accel.py`.

Which one: TripoSR is MIT all the way and the safer default. Stable Fast 3D gives a cleaner, textured model, but read its
licence first. Every one but `makehuman` makes a model with **no bones**, so such a character stands still: use one for props, or rig
the character in Blender (`tools/model_edit.py`), or keep building characters from pictures.

## Where the folders go

`GEN3D_DIR` (in `studio.env`; default `STUDIO_OUT/models/gen3d`) holds one folder per generator:

```
gen3d/
  triposr/        git clone https://github.com/VAST-AI-Research/TripoSR triposr
    weights/      model.ckpt and config.yaml from huggingface.co/stabilityai/TripoSR
    .venv/        its Python (optional: else GEN3D_PY, else the studio's Python)
  sf3d/           git clone https://github.com/Stability-AI/stable-fast-3d sf3d
    weights/      config.yaml and model.safetensors from huggingface.co/stabilityai/stable-fast-3d (accept its licence there)
    .venv/
  trellis_text/   git clone --recurse-submodules https://github.com/microsoft/TRELLIS trellis_text
    weights/      the whole of huggingface.co/microsoft/TRELLIS-text-xlarge (pipeline.json and ckpts/)
    .venv/        (trellis_edit uses this same folder)
    weights_image/  for trellis_image: pipeline.json and four pairs of files in ckpts/ (ss_flow_img*, ss_dec*, slat_flow_img*,
                  slat_dec_mesh*) from huggingface.co/microsoft/TRELLIS-image-large; dinov2/, a clone of
                  github.com/facebookresearch/dinov2; dinov2_vitl14_reg4_pretrain.pth from
                  dl.fbaipublicfiles.com/dinov2/dinov2_vitl14/ (3.9 GB in all)
```

A generator is **ready** when every file in its `needs` list is there. `python -I tools/gen3d.py list` shows each one's
state and what is missing; the desk's Models page shows the same.

Its Python: make the venv inside the folder and install the project's own requirements there, with the PyTorch build for
your accelerator (below). Example for TripoSR on Windows with an NVIDIA card:

```bat
cd %GEN3D_DIR%\triposr
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cu124
.venv\Scripts\python -m pip install -r requirements.txt
```

## People from words (MakeHuman)

```
python -I tools/makehuman.py setup          MPFB into a Blender profile of its own, and two CC0 packs (282 MB)
python -I tools/makehuman.py list           the words it knows; clothes, hair and skins
python -I tools/makehuman.py make --words "a tall young woman, long hair, casual, green eyes" --seed 3 --out w.glb
```

In a script: `{"id": "guard", "kind": "biped", "height_m": 1.8, "model_from": "makehuman", "model_prompt": "a strong man, short hair, suit"}`. The person gets the same clips as a sheet3d character, holds
and wears props, talks and blinks with real lids. Words are looked up, not understood; one it doesn't know is named in the output. The seed gives the face. Use it for extras and stand-ins:
it does not look like a picture you give it. Everybody it makes is dressed.

## A real face for people from pictures (GNM)

```
python -I tools/gnm_head.py setup                                     get it once: Google's GNM at the tested version, about 0.9 GB; needs git and Python 3.12 or newer
python -I tools/gnm_head.py check                                     is it there
python -I tools/gnm_head.py put --build BUILD_FOLDER --out new.glb    by hand, for one sheet3d build
```

In a script: `{"id": "officer", "kind": "biped", "height_m": 1.75, "head": "gnm"}`, or on the desk's Models page, "Head: real face". The models step fits Google's GNM head (Apache-2.0, code and
models) to the character's pictures and puts it in place of the carved one: eyeballs, lids that close, teeth, tongue and 52 face shapes with ARKit's names. Clips and shots use them for talking and
blinking. It takes about half a minute more. The folder is `GNM_DIR` in `studio.env`, else `gnm` in `GEN3D_DIR`.

Only for realistic people. When the program is not sure of the face in the front picture (a cartoon, a drawing, an animal), the carved head stays, and the models step prints why. The front picture has to show
the face; pictures from the sides make the depth right. How it works and what is left: `docs/CHARACTER_REQUIREMENTS.md`.

## Humanoit, a character editor for people

`tools/humanoit.py` gets and starts it (`terms`, `setup`, `cloth`, `open`). Its character files are Epic Games', so each person reads and accepts Epic's agreement; nothing is fetched before that. Export
"Game-ready GLB" from it and upload that on the Models page. **Not tested:** that export with our clips. Keep its files and models out of public repositories.

## TRELLIS without a graphics card

`trellis_image` needs only the plain CPU build of PyTorch:

```
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe torch torchvision --index-url https://download.pytorch.org/whl/cpu
uv pip install --python .venv/Scripts/python.exe numpy pillow scipy tqdm easydict safetensors huggingface_hub trimesh psutil rembg onnxruntime opencv-python-headless imageio
python -I tools/gen3d.py run trellis_image --image front.png left.png back.png right.png --out model.glb
```

TRELLIS asks for two CUDA-only libraries, spconv and xformers. `gen3d/adapters/trellis_cpu.py` stands in for the parts it uses and
leaves the TRELLIS folder unchanged. `tests/test_trellis_cpu.py` compares the stand-ins with the original operations.

Measured on a Ryzen 5 5600H with 16 GB of memory, one picture, 25 steps: 31 minutes with the computer free and 37 minutes with other
work running, at most 4.5 GB of memory. Several pictures take longer; that was not timed. With the same input, all 51 layers compared
give the same numbers as on a Colab T4 to within 0.43 %, the rounding of the T4's half precision. The finished models still differ a
little, mostly on the sides the picture does not show, because TRELLIS invents those.

The same adapter runs on an NVIDIA card (`--device cuda`, chosen by itself when the generator's PyTorch sees one), so spconv and xformers are not needed there either. Tesla T4, 25 Dec: one picture 78 s with
loading the models, eight pictures 161 to 166 s.

One trap for anyone who changes the stand-ins: spconv saves the weight of a 1x1 layer as `[out, 1, 1, 1, in]` but multiplies with the
same numbers read as `[in, out]`. TRELLIS was trained that way. The plain reading gives grey, torn models.

## Accelerators

`tools/accel.py` looks twice: what the system has (nvidia-smi, rocm-smi, lspci, Windows' device list, macOS's
system_profiler: NVIDIA, AMD, Intel GPUs, and NPUs such as Intel AI Boost, AMD Ryzen AI and Qualcomm Hexagon), and what
the generator's Python can actually use (torch and onnxruntime). `--device auto` takes the first of
cuda, xpu, mps, directml, xla, npu, cpu that both have and the generator accepts.

| accelerator | the PyTorch it needs | shows up as |
|---|---|---|
| NVIDIA GeForce, RTX, Quadro | the CUDA build (`--index-url .../whl/cu124`) | `cuda` |
| AMD Radeon on Linux, and on Windows with AMD's ROCm build | the ROCm build | `cuda` (ROCm speaks CUDA's names) |
| Intel Arc and Core Ultra graphics | the XPU build (`--index-url .../whl/xpu`) | `xpu` |
| Apple M-series | the normal macOS build | `mps` |
| Any DirectX 12 GPU on Windows | `torch-directml` | `directml` (found, but TripoSR and SF3D cannot use it: they take a device name) |
| Google TPU | `torch_xla` | `xla` (found; no generator here runs on it yet) |
| NPUs (Intel, AMD, Qualcomm) | onnxruntime with OpenVINO, VitisAI or QNN | `npu` (found; these generators have no ONNX version yet) |

`python -I tools/accel.py --python %GEN3D_DIR%\triposr\.venv\Scripts\python.exe` prints what that Python sees. When
nothing faster is there, the CPU is used: TripoSR takes about a minute a model on a CPU.

## In a script

```json
{"id": "pot", "height_m": 0.3, "model_from": "sf3d"}
{"id": "dragon_kite", "height_m": 1.2, "model_from": "trellis_text", "model_prompt": "a red paper dragon kite"}
{"id": "hare", "kind": "biped", "height_m": 0.6, "model_edit": {"with": "trellis_edit", "prompt": "smooth clean fur, no holes"}}
```

`model_from` picks the generator (picture generators use the asset's front picture); `model_edit` runs after the
model is built, however it was built. Every result is scaled to `height_m` with its feet on the ground. When a generator
is not ready, the models step says so and builds from pictures (or a stand-in) instead, so a script never breaks.

## Uploading your own model

The Models page has an upload button for each character and prop: the `.glb` goes to
`projects/<video>/models_edit/<id>.glb` and wins over everything else (the old one is kept in `models_edit/_old/`).
A character with a skeleton is used as it is; one without is scaled and stands still. **Use the build again** sets the
upload aside. `models_edit/` is not in git.

## Adding another generator

Copy an entry of `backends.json` into your own file and point `GEN3D_EXTRA` at it. `cmd` is the command line, with
`{py} {dir} {weights} {image} {prompt} {mesh} {work} {device} {seed} {adapters} {tools}` filled in; `output` is where the
model lands. If the project has no command line of its own, write a small adapter like `gen3d/adapters/trellis_run.py`.

Not tested here: this computer cannot download the weights (huggingface.co is closed to it), so only the wiring is
tested, with a stand-in generator (`tests/test_gen3d.py`, and the Models page in Chrome). The first real run is yours.

## Test against sheet3d (22 Dec)

Mean match over nine pictures, outline / colour in %, measured with `tools/match_views.py` after turning each model to face the same way. Each generator model is one try with one seed.

| Made with | Person | Fox | Spider | Time per model |
|---|---|---|---|---|
| sheet3d | 85.4 / 83.2 | 87.8 / 82.3 | 73.1 / 71.0 (`--kind many-legs`, built later on 22 Dec) | about 30 s for the spider on SAI's laptop; the others not timed |
| TRELLIS, 8 pictures | 85.9 / 83.4 | 84.9 / 82.1 | 66.9 / 64.4 | 143 to 168 s, Colab T4 |
| TRELLIS.2 at 1024, 1 picture (angled) | 85.8 / 80.6 | 85.0 / 74.4 | not tried | 168 to 192 s, Colab T4 |
| TRELLIS.2 at 512, 1 picture (angled) | 85.9 / 82.9 | 85.0 / 69.0 | 66.5 / 30.9 | 52 to 70 s, Colab T4 |
| TRELLIS.2 at 512, 1 picture (front) | 85.0 / 56.4 | 70.2 / 42.3 | 67.1 / 59.6 | 59 to 72 s, Colab T4 |
| TRELLIS, 4 pictures | 85.5 / 84.4 | 82.9 / 77.3 | 70.4 / 71.4 | 77 to 91 s, Colab T4 |
| TRELLIS, 1 picture (front), Colab T4 | 84.2 / 79.6 | 77.6 / 72.7 | 67.5 / 67.2 | 30 to 34 s, Colab T4 |
| TRELLIS, 1 picture (front), laptop CPU | not tried | 79.0 / 59.2 | not tried | 31 to 37 minutes |
| Stable Fast 3D, 1 picture (front) | 84.6 / 65.6 | 73.4 / 67.2 | 64.3 / 1.5 | 136 to 206 s, 4 CPU cores |
| TripoSR, 1 picture (better of two) | 77.3 / 71.3 | 72.6 / 64.6 | 60.5 / 68.7 | 80 to 100 s, 4 CPU cores |

TRELLIS is the only one close to sheet3d. Its models have no bones. The mesh decoder with vertex colours needs neither nvdiffrast nor the Gaussian renderer. Stable Fast 3D made the spider black, because it took it for metal.

TRELLIS.2 (code and weights MIT) takes one picture. From an angled picture it reaches the outline that TRELLIS needs eight pictures for, with
the cleanest surface of all; from a front picture it guesses the depth of an animal badly. It predicts surface colours without the picture's
light, so they come out deeper than the picture. Its page asks for 24 GB, but with one network loaded at a time it needed at most 4.4 GB
at 512 and 6.3 GB at 1024. The times leave out loading the networks and reading the picture. What it took on a T4:

- DINOv3, its picture network, from `onnx-community/dinov3-vitl16-pretrain-lvd1689m-ONNX`, which is open to download. **Meta's DINOv3 licence
  still applies to that copy**; SAI accepted it on 22 Dec. The file gives its numbers after a last learned norm that TRELLIS.2 does not use:
  take the norm's bias off and divide by its weight.
- fp16 in place of bf16, which the T4 has to imitate: 6 to 10 times faster, 0.7 to 0.9 % different.
- FlexGEMM, its sparse convolution library, tunes itself for every layer, which had not finished one model after 5 minutes: use one setting for all.

It is not in the studio's list of generators yet. The runner is kept in `dl/sheet3d_tests/generators/trellis2_runner/`, which is not in git.
