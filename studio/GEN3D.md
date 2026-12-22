# Model generators (picture to 3D, text to 3D, change a model with words)

sheet3d builds every character and prop from its pictures. Beside it the studio can use a model **generator**:

| id | what it does | licence | runs on |
|---|---|---|---|
| `triposr` | one picture to a 3D model | MIT (code and weights) | NVIDIA, AMD (ROCm), Intel (XPU), Apple, CPU |
| `sf3d` | one picture to a textured 3D model (Stable Fast 3D) | Stability AI Community License: free for research, non-commercial use, and commercial use under US$1M revenue a year | NVIDIA, AMD (ROCm), Intel (XPU), Apple, CPU |
| `trellis_text` | words to a 3D model | MIT | NVIDIA with 16 GB or more only |
| `trellis_edit` | change a model with words (a clean-up, new colours, a new material) | MIT | NVIDIA with 16 GB or more only |

Nothing is bundled and nothing is downloaded by the studio. **Put a generator's folder in place and the review desk
finds it**: its Models page then offers it for each character and prop, and it runs on the fastest accelerator the
computer has. The list is `studio/gen3d/backends.json`; the code is `tools/gen3d.py` and `tools/accel.py`.

Which one: TripoSR is MIT all the way and the safer default. Stable Fast 3D gives a cleaner, textured model, but read its
licence first. Both make a model with **no bones**, so a generated character stands still: use one for props, or rig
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
`{py} {dir} {weights} {image} {prompt} {mesh} {work} {device} {seed} {adapters}` filled in; `output` is where the
model lands. If the project has no command line of its own, write a small adapter like `gen3d/adapters/trellis_run.py`.

Not tested here: this computer cannot download the weights (huggingface.co is closed to it), so only the wiring is
tested, with a stand-in generator (`tests/test_gen3d.py`, and the Models page in Chrome). The first real run is yours.

## Test against sheet3d (22 Dec)

Mean match over nine pictures, outline / colour in %, measured with `tools/match_views.py` after turning each model to face the same way. Each generator model is one try with one seed.

| Made with | Person | Fox | Spider | Time per model |
|---|---|---|---|---|
| sheet3d | 85.4 / 83.2 | 87.8 / 82.3 | not built yet | not timed |
| TRELLIS, 8 pictures | 85.9 / 83.4 | 84.9 / 82.1 | 66.9 / 64.4 | 143 to 168 s, Colab T4 |
| TRELLIS, 4 pictures | 85.5 / 84.4 | 82.9 / 77.3 | 70.4 / 71.4 | 77 to 91 s, Colab T4 |
| Stable Fast 3D, 1 picture (front) | 84.6 / 65.6 | 73.4 / 67.2 | 64.3 / 1.5 | 136 to 206 s, 4 CPU cores |
| TripoSR, 1 picture (better of two) | 77.3 / 71.3 | 72.6 / 64.6 | 60.5 / 68.7 | 80 to 100 s, 4 CPU cores |

TRELLIS is the only one close to sheet3d. Its models have no bones. The mesh decoder with vertex colours needs neither nvdiffrast nor the Gaussian renderer. Stable Fast 3D made the spider black, because it took it for metal. TRELLIS.2 was not tested: it needs DINOv3, which we have no access to.
