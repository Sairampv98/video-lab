# COLAB-PLAN: where each stage runs, and the free T4 tests

> Round 4 (2026-12-16) extends the tests below with image, video, speech and music models. The runbook is
> `ROUND4-PLAN.md`. It ran S1 to S7 and was closed on 2026-12-17; results and provisional picks are in its sections 8 and 9. The consolidated report for all rounds, with
> recommendations for no GPU, a free T4 and a paid GPU, is `REPORT.md`.

Three places can run work:

| Place | What it has | What it cannot do |
|---|---|---|
| Laptop | Radeon iGPU (Vulkan, OpenGL, D3D11), Chrome, Blender 5.3, Godot 4.8, about 5 GB free RAM | long heavy jobs in parallel; C: has about 16 GB free |
| Claude cloud session | 4 CPU cores, no GPU, no laptop access | anything that needs the laptop's files unless they are in the repo or sent along |
| Free Colab T4 (through colab-mcp, or the Colab API server `colab-api`: see `guides/colab-api-mcp.md`) | NVIDIA T4 16 GB, about 12 GB RAM, temporary disk | SSH, tunnels, web UIs (forbidden on the free tier); long sessions; anything after the runtime is deleted |

Rules for Colab (owner's standing rule): notebook cells only. Run `nvidia-smi` first and stop if the runtime is on CPU
(ask the owner: Runtime > Change runtime type > T4 GPU > Save). No SSH, remote desktop, cloudflared, ngrok or browser UIs;
drive tools from Python or their local HTTP API on 127.0.0.1. Only open models whose licence allows commercial use.
Never FLUX.1 dev. Save results to Google Drive or download them to `D:\video-studio-out\colab\`. Report GPU and time,
then remind the owner: Runtime > Disconnect and delete runtime.

## Stage map

Every stage is one command line with inputs and outputs as files (see each catalogue NOTES.md).

| Stage | Command | Laptop | Cloud CPU | Colab T4 |
|---|---|---|---|---|
| Script | `tools/script_build.py` | yes | yes | no need |
| Voice (Kokoro) | `tools/voice.py` | yes, 3x real time, 0.6 GB | yes | no need (CPU is fast enough) |
| Music and SFX (Stable Audio) | `tools/sa_audio.py` | yes, but 3.8 GB peak; run alone | yes (slower, more RAM headroom) | **T4 test T1**: frees the laptop, much faster |
| Models (GLB) | Blender `-b` scripts, three.js export, sculta | yes | yes (Blender CPU) | no need |
| Previz | `catalogue/cpp-motion-guide/cmg.py` | yes (0.02 s/f) | yes (CPU renderer) | **T4 test T4** for the WHITEOUT GPU style pass only |
| Shading and materials | `catalogue/godot/project/looks/<look>/` | yes (tuning needs to see frames) | edit files only | no |
| Render: Godot | `catalogue/godot/render_shot.py` | **main path**, 0.08 to 0.12 s/f | yes: Compatibility 0.08, Forward+ pretty 0.48 s/f (round 2) | **T4 test T2** |
| Render: browser methods | `tools/make_browser_asset.py` | yes, 0.03 to 0.09 s/f | yes with SwiftShader, 0.1 to 0.2 s/f | no need |
| Render: Manim | `manim render` | yes | yes | no need |
| Render: Blender stills | `blender -b` | yes (EEVEE on the Radeon) | Workbench or Cycles CPU, slow | **T4 test T3** (Cycles OptiX) |
| Generated b-roll | Wan 2.2 | no | no | **T4 test T5** (only place it can run) |
| Composite | Natron `NatronRenderer` | yes | yes (CPU tool) | no need |
| Edit and finish | `tools/mix.py`, ffmpeg | yes | yes | no need |

So the T4 is needed only for generated b-roll, and is useful (not needed) for Stable Audio, Godot Forward+ at full
quality on a machine without a GPU, and Cycles stills. Everything else stays on a CPU.

## T4 tests (each in notebook cells)

Each test: licence check first, then install, run, time, save to Drive, record GPU and minutes in `catalogue/timings.jsonl`
(label `colab-...`).

### T0. Runtime check
```python
!nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
import psutil, shutil; print(psutil.virtual_memory().available/2**30, 'GB RAM free;', shutil.disk_usage('/').free/2**30, 'GB disk')
```
Stop if there is no GPU line.

### T1. Stable Audio 3 small (music and SFX) on the GPU
- Licence: Stability AI Community License. Commercial use is allowed below the licence's revenue threshold; output needs
  "Powered by Stability AI". Open question for the owner: confirm the threshold and any registration the licence asks for.
- Cells: copy the ONNX fp16 folders to Drive once; `pip install onnxruntime-gpu`; run `tools/sa_audio.py` with
  `--provider cuda` (to add: a provider switch in `sa_audio.py`, no other change).
- Measure: seconds for a 30 s cue and for 10 SFX; compare with the laptop (20 s of music in 21 s, 3.8 GB).

### T2. Godot 4.8 Forward+ on the T4
- Licence: MIT (Godot), our project and GLB.
- Cells: download the official Linux x86_64 build, check its SHA512 against the published sums,
  `apt-get install -y xvfb libvulkan1`, then
  `xvfb-run -a ./Godot_v4.8-stable_linux.x86_64 --path project --rendering-method forward_plus --write-movie /content/out/hero.png --fixed-fps 24 --resolution 1920x1080 -- --shot hero --look pretty`.
  Xvfb is a virtual display inside the runtime, not a remote desktop; nothing is exposed.
- Measure: s/frame for plain and pretty on hero; check the device line says Tesla T4 (not llvmpipe).

### T3. Blender stills with Cycles OptiX
- Licence: Blender is GPL (a tool); our scene and outputs are ours.
- Cells: download the Linux Blender 5.3 tarball, check SHA256; `blender -b scene.blend -E CYCLES -f 1 -- --cycles-device OPTIX`.
- Measure: seconds per still at 128 samples with denoise; compare EEVEE on the laptop.

### T4. cpp-motion-guide GPU style pass (WHITEOUT)
- Licence: MIT (the repo). Read WHITEOUT.md's GPU steps before running any of them.
- Cells: build with g++ on Linux, run the style pass over a PNG folder from Drive.
- Measure: s/frame against the CPU style pass (0.42 s/f on the laptop).

### T5. Wan 2.2 b-roll (finn-happywan prompts)
- Licence: Wan 2.2 code and weights Apache-2.0 (check the model card on the day). No FLUX.1 dev, no paid HappyWan or
  Higgsfield calls, no API-badge ComfyUI templates.
- Model: Wan2.2-TI2V-5B (fits a T4 with CPU offload). 720p, 5 s clips, fixed seed.
- Cells: `pip install` the official repo requirements, download weights to the runtime disk, run the generate script
  from Python with the two prompts in `catalogue/finn-happywan/prompts.md`, copy MP4s to Drive.
- Measure: minutes per clip; expected 15 to 25 minutes on a T4 (to verify). Free-tier GPU time is limited, so run T5 last.

### T6 (optional). FLUX.1 Schnell backgrounds
- Licence: Apache-2.0. Use only for abstract textures (paper grain, bokeh plates), never people or brands.

## Session order and budget

1. T0, T1, T2 in one session (about 30 to 45 minutes of GPU time).
2. T3 and T4 in a second session.
3. T5 alone in a third session.
After each: report GPU and time, then Runtime > Disconnect and delete runtime.

Godot 4.8 on the T4 (setup, the three routes, when it pays): `guides/godot-on-colab.md`.

Character sheets with Qwen-Image-Edit 2509 on the T4, without paying a picture service: `guides/qwen-on-colab.md`.
