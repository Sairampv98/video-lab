# Picture to 3D on a free Colab T4: how to run it, and how the generators compare

This is a test, not a part of the studio. It answers which open generator makes the best 3D person from pictures on a free T4 (15 GB of GPU memory, 12.7 GB of main
memory, 113 GB of disk). Scripts: `studio/tools/colab_gen3d/`. Last change: 2026-12-26; the runs of that day are still going on, see "Open".

## Run it yourself

You need Python with `numpy`, `pillow` and `scipy` on your computer, and a Google account. Commands are for the folder `studio/tools/colab_gen3d`.

1. **Pictures.** Put pictures of a person on a plain background in a folder: `ann_front.png`, and if you have them `ann_left.png`, `ann_back.png`, `ann_right.png`
   ("left" shows the person's own left side, so the face looks to the left). Cut them out: `python cut_out.py PICTURES_CUT FOLDER ann`.
2. **Zip.** `python pack.py PICTURES_CUT gen3d.zip` puts the pictures and all scripts in one file.
3. **Notebook.** Upload `gen3d_on_colab.ipynb` at colab.research.google.com. Runtime > Change runtime type > T4 GPU > Save.
4. **Upload.** Run the first two cells. Under the second one click "Choose Files" and take `gen3d.zip`. Use this button, not the file panel: the cell waits for it.
5. **Choose.** `pick.start('trellis', 'triposg')` installs what these need, downloads the weights, runs them and deletes weights that are used up. The names are in the table below.
6. **Watch.** `pick.watch()` prints a line for each finished step: list, name, exit code (0 is good), seconds. Logs: `/content/log/NAME.txt`. Keep the tab open.
7. **Download.** `pick.send()` in a cell of its own gives a zip to the browser with everything new. The browser may ask once whether this page may download several files: allow it.
   On your computer `python collect.py DOWNLOADS_DIR RESULTS/t4` waits for these zips and unpacks them.
8. **Look.** Copy the cut pictures to `RESULTS/in`, then `python page/server.py RESULTS` and open http://127.0.0.1:8765: all models side by side, turning together. It needs
   `VIDEO_LAB` set to the main clone, with `npm install` done in `studio`. The four CC0 people are also measured against their true models.
9. **End.** Runtime > Disconnect and delete runtime.

A free session lasts at most 12 hours and can end earlier; everything on the machine is then gone. Download after each larger step.

### Steered by Claude Code through colab-mcp

Register `uvx git+https://github.com/googlecolab/colab-mcp@v1.0.2` as an MCP server over stdio. Open a Colab notebook in Chrome, call `open_colab_browser_connection`, and keep the tab open.
Claude then writes and runs the cells; you choose the runtime type and the upload.

- A call that is silent for 1800 s is aborted, so use `boot.watch('STEP', minutes=25)`. The cell itself goes on.
- Files reach the browser only while no other cell runs.
- Check with the first cell which machine you are on: a reopened tab can hold a new, empty one.
- The other server, `colab-api` (`colab-api-mcp.md`), needs no tab, but refused a T4 with "Precondition check failed" while the tab's T4 was running.

## Results

Four CC0 people from Mesh2Motion, whose true models are known. Each cell: half of the built surface lies within the first number of millimetres of the true one, 90 %
within the second. Less is better. `sheet3d_r64b` is our own builder of 25 December, for comparison. More numbers: `results.json`; `table.py` prints this table.
The seconds of routes that draw pictures first do not contain the drawing. Memory of the TRELLIS routes is what the driver showed; the networks go to the card one at a time.

| Route | walker | doctor | police | woman | seconds each | GPU memory |
|---|---|---|---|---|---|---|
| `sheet3d_r64b` | 4.5 / 14.8 | 4.3 / 16.4 | 3.1 / 13.7 | 3.1 / 11.8 |  |  |
| `pixal3d_mv` | 5.7 / 15.7 | 4.8 / 15.0 | 5.4 / 15.4 | 4.7 / 13.8 |  |  |
| `trellis8` | 7.8 / 18.8 | 6.6 / 19.9 | 5.8 / 19.0 | 5.1 / 16.0 |  |  |
| `hunyuan_mv` | 7.3 / 24.9 | 8.4 / 21.3 | 5.5 / 15.5 | 6.7 / 16.5 | 311 to 318 | 6.5 GB |
| `trellis2` | 7.6 / 23.1 | 12.5 / 26.1 | 10.3 / 27.0 | 6.5 / 17.2 |  |  |
| `trellis` | 8.3 / 28.2 | 10.2 / 27.9 | 9.7 / 27.0 | 7.8 / 26.0 | 117 to 189 | 1.6 GB |
| `qwen21_3d` | 9.2 / 29.3 | 11.6 / 29.6 | 9.4 / 26.6 | 6.9 / 24.6 |  |  |
| `ideogram_3d` | 9.2 / 32.0 | 9.7 / 31.2 | 8.9 / 24.2 | 8.3 / 24.3 |  |  |
| `hunyuan21` | 12.5 / 36.8 | 9.1 / 23.8 | 9.4 / 29.9 | 7.0 / 19.4 | 270 to 278 | 6.4 GB |
| `ideogram_mv` | 11.3 / 27.6 | 9.9 / 29.6 | 10.4 / 29.0 | 11.8 / 24.5 |  |  |
| `triposg` | 12.2 / 30.9 | 9.6 / 32.4 | 7.5 / 28.1 | 9.2 / 26.3 | 87 to 94 | 6.6 GB |
| `zero123_3d` | 12.4 / 42.4 | 9.2 / 29.1 | 8.4 / 25.4 | 7.5 / 23.3 | 156 to 257 | 1.9 GB |
| `qwen21_mv` | 9.9 / 29.7 | 9.4 / 31.4 | 10.8 / 30.7 | 10.6 / 26.0 |  |  |
| `qwen_3d` | 9.2 / 46.6 | 10.1 / 28.3 | 10.1 / 30.8 | 8.3 / 27.4 |  |  |
| `triposr` | 10.6 / 42.1 | 10.7 / 33.8 | 8.6 / 22.8 | 12.1 / 34.6 | 4 to 5 | 3.4 GB |
| `hunyuan` | 14.2 / 46.7 | 12.1 / 40.0 | 12.9 / 35.8 | 9.7 / 24.9 | 206 to 207 | 6.7 GB |
| `qwen_mv` | 14.8 / 45.3 | 14.0 / 47.4 | 13.5 / 43.4 | 10.4 / 26.1 | 315 to 318 | 6.5 GB |
| `hi3dgen` | 21.1 / 45.3 | 16.4 / 41.2 | 17.2 / 46.0 | 12.1 / 34.4 | 38 to 39 | 8.5 GB |
| `pixal3d` | 11.5 / 40.5 | 10.0 / 27.1 | 18.0 / 54.3 | 13.6 / 60.7 |  |  |
| `era3d_3d` | 15.6 / 60.0 | 8.2 / 32.5 | 8.0 / 28.9 | 25.1 / 86.5 | 132 to 145 | 1.8 GB |

| Name | Input | By eye |
|---|---|---|
| `pixal3d_mv` | 4 true pictures | the best generator: sharp cloth, with colour; faces weak, small loose specks at times; one roughness for the whole person |
| `trellis8` | 8 true pictures | second, with colour, but softer: patterns on cloth blur |
| `hunyuan_mv` | 4 true pictures | third, no colour, 5 minutes a person |
| `trellis` | front | good colour; invents parts at the back and under the coat |
| `trellis2` | front | crisp clothes; cuts the woman's hair at the back, wrong brown patches on the police officer; metal and roughness of little use |
| `pixal3d` | front | the sharpest cloth and faces, but too deep from front to back |
| `triposg` | front | keeps glasses, hair and collar, no colour |
| `hi3dgen` | front | most natural folds and hands, but bald heads and shoulders too broad |
| `hunyuan21` | front, 8 bit | angular, loses collar and belt, no colour |
| `hunyuan` | front | flat in depth, no colour |
| `triposr` | front | 4 seconds; face broken |
| `zero123_3d`, `era3d_3d` | front, sides drawn by Zero123++ or Era3D, then TRELLIS | hardly better than TRELLIS alone; Era3D gives spikes on the back |
| `qwen_3d`, `ideogram_3d`, `qwen21_3d` | front, sides drawn by Qwen-Image-Edit 2511, Ideogram 4.6 Dev or Qwen-Image 2.1, then TRELLIS | no better than TRELLIS with the front alone |
| `ideogram_mv`, `qwen21_mv` | front, sides drawn, then Hunyuan3D-2mv | the drawn sides are the weak point; Qwen 2.1 failed on the police officer, a second try is not in this table |
| `qwen_mv` | front, sides drawn by Qwen-Image-Edit 2511, then Hunyuan3D-2mv | sides are right, but not exact profiles, so the depth is off |

What the test says so far (four people, so small differences mean little):

- **True side and back pictures matter more than the tool.** On average 5.2 mm with four of them (`pixal3d_mv`), 7.0 with the same four (`hunyuan_mv`), 6.3 with eight (`trellis8`).
  With the front alone, the best is 9.0 (`trellis`).
- **Drawn sides do not close that gap**: 9.0 at best.
- Our own builder from true pictures stays ahead of all of them.

## Material maps with Qwen-Image-Edit and the Comfy-Tatami LoRAs

Tested with `qwen_t4.py maps` on private scans whose true maps are known; the numbers stay out of the repository. Useful: the normal map of a whole person, although too shallow. Not useful:
roughness (far too shiny, and it copies printed patterns), base colour (shifts it), normals of flat cloth pieces. `maps2511.sh` runs the same LoRAs on Qwen-Image-Edit 2511: it works, but is not better.
TRELLIS.2 and Pixal3D give one roughness for a whole person and no metal.

## Costs: download, install, compile, run

Measured on the free T4 on 25 and 26 December 2026. `python costs.py RESULTS_DIR` makes these tables from the machine's logs and writes `costs.json`, which also holds the links to the
code, the revision of the weights, the loading time and the most GPU memory. Links to the code with their commits: `setup.sh`, `setup2.sh`.

- **Install**: `old`, `mid`, `nk`, `ideo` are Python environments that several tools share, `new` adds packages to Colab's own Python. `build` compiles the three libraries of TRELLIS.2.
- **Speed**: from Hugging Face to Colab, with other steps running beside it. Three downloads side by side take from each other.
- **Whole run**: these tools were timed as a whole, loading included and for several people, not for one person.

| Name | Weights (links) | Size | Install, s | One person, s |
|---|---|---|---|---|
| `triposr` | [stabilityai/TripoSR](https://huggingface.co/stabilityai/TripoSR) | 1.7 GB | `old` 149 to 200 | 4 to 5 |
| `zero123` | [sudo-ai/zero123plus-v1.2](https://huggingface.co/sudo-ai/zero123plus-v1.2) | 5.6 GB | `old` 149 to 200 | 61 to 65 |
| `era3d` | [pengHTYX/MacLab-Era3D-512-6view](https://huggingface.co/pengHTYX/MacLab-Era3D-512-6view) | 4.0 GB | `old` 149 to 200 | whole run 454 |
| `hunyuan` | [tencent/Hunyuan3D-2](https://huggingface.co/tencent/Hunyuan3D-2) | 4.9 GB | `old` 149 to 200 | 206 to 207 |
| `hunyuan_mv` | [tencent/Hunyuan3D-2mv](https://huggingface.co/tencent/Hunyuan3D-2mv) | 4.9 GB | `old` 149 to 200 | 311 to 318 |
| `trellis` | [microsoft/TRELLIS-image-large](https://huggingface.co/microsoft/TRELLIS-image-large) | 2.7 GB | `new` 51 to 58 | 117 to 189 |
| `triposg` | [VAST-AI/TripoSG](https://huggingface.co/VAST-AI/TripoSG) | 7.9 GB | `mid` 87 to 127 | 87 to 94 |
| `hunyuan21` | [tencent/Hunyuan3D-2.1](https://huggingface.co/tencent/Hunyuan3D-2.1), [Rin247/Hunyuan3D-2.1](https://huggingface.co/Rin247/Hunyuan3D-2.1), [facebook/dinov2-large](https://huggingface.co/facebook/dinov2-large) | 7.1 GB | `mid` 87 to 127 | 270 to 278 |
| `hi3dgen` | [Stable-X/trellis-normal-v0-1](https://huggingface.co/Stable-X/trellis-normal-v0-1), [Stable-X/yoso-normal-v1-8-1](https://huggingface.co/Stable-X/yoso-normal-v1-8-1) | 5.3 GB | `mid` 87 to 127 | 38 to 39 |
| `trellis2` | [microsoft/TRELLIS.2-4B](https://huggingface.co/microsoft/TRELLIS.2-4B), [Aero-Ex/Trellis2-GGUF](https://huggingface.co/Aero-Ex/Trellis2-GGUF), [onnx-community/dinov3-vitl16-pretrain-lvd1689m-ONNX](https://huggingface.co/onnx-community/dinov3-vitl16-pretrain-lvd1689m-ONNX) | 7.4 GB | `new` 51 to 58, `build` 2074 | 48 |
| `qwen` | [lite-infer/qwen-image-edit-2509-lightning-4steps-nunchaku-lite-int4_r32-bnb4-text-encoder](https://huggingface.co/lite-infer/qwen-image-edit-2509-lightning-4steps-nunchaku-lite-int4_r32-bnb4-text-encoder), [QuantFunc/Nunchaku-Qwen-Image-EDIT-2511](https://huggingface.co/QuantFunc/Nunchaku-Qwen-Image-EDIT-2511), [lightx2v/Qwen-Image-Edit-2511-Lightning](https://huggingface.co/lightx2v/Qwen-Image-Edit-2511-Lightning), [fal/Qwen-Image-Edit-2511-Multiple-Angles-LoRA](https://huggingface.co/fal/Qwen-Image-Edit-2511-Multiple-Angles-LoRA) | 19.2 GB | `nk` 228 | whole run 1000 |
| `ideogram` | [OzzyGT/ideogram_4_6_dev_sdnq_dynamic_4bit](https://huggingface.co/OzzyGT/ideogram_4_6_dev_sdnq_dynamic_4bit) | 11.3 GB | `ideo` 233 to 423 | whole run 1431 |
| `qwen21` | [lite-infer/qwen-image-2.1-turbo-nunchaku-lite-int4-r32](https://huggingface.co/lite-infer/qwen-image-2.1-turbo-nunchaku-lite-int4-r32), [unsloth/Qwen-Image-2.1-GGUF](https://huggingface.co/unsloth/Qwen-Image-2.1-GGUF), [lightx2v/Qwen-Image-2.1-Lightning](https://huggingface.co/lightx2v/Qwen-Image-2.1-Lightning), [akhaliq/Qwen-Image-2.1-Multiple-Angles-LoRA](https://huggingface.co/akhaliq/Qwen-Image-2.1-Multiple-Angles-LoRA) | 15.5 GB | `ideo` 233 to 423 | whole run 1166 |

Pixal3D ran on Kaggle (one of its two T4s, PyTorch 2.11): 1193 s to install, then 41 to 54 s a person from one picture and 49 to 71 s from four, at most 5.4 GB of the card.

| Download step | Size | Time | Speed |
|---|---|---|---|
| 1st `w_triposg` | 7.9 GB | 67 s | 119 MB/s |
| 1st `w_hi3dgen` | 5.3 GB | 37 s | 143 MB/s |
| 1st `w_qwen2511` | 19.2 GB | 403 s | 48 MB/s |
| 1st `w_hunyuan21` | 7.1 GB | 93 s | 76 MB/s |
| 1st `w_old` | 11.5 GB | 107 s | 108 MB/s |
| 1st `w_qwen21` | 7.4 GB | 266 s | 28 MB/s |
| 1st `w_trellis` | 2.7 GB | 2250 s | waited for another step or for disk space |
| 1st `w_trellis2` | 7.4 GB | 2310 s | waited for another step or for disk space |
| 1st `w_ideogram` | 11.3 GB | 189 s | 60 MB/s |
| 2nd `w_trellis2` | 7.4 GB | 161 s | 46 MB/s |
| 2nd `w_ideogram` | 11.3 GB | 254 s | 44 MB/s |
| 2nd `w_trellis` | 2.7 GB | 60 s | 44 MB/s |
| 2nd `w_old` | 11.5 GB | 138 s | 84 MB/s |
| 2nd `w_ideogram_b` | 11.3 GB | 256 s | 44 MB/s |
| 2nd `w_qwen21` | 15.5 GB | 5736 s | waited for another step or for disk space |
| 2nd `w_pictures` | 9.6 GB | 127 s | 75 MB/s |
| 3rd `w_qwen21` | 15.5 GB | 231 s | 67 MB/s |
| 3rd `w_old` | 4.9 GB | 71 s | 69 MB/s |
| 3rd `w_trellis` | 2.7 GB | 41 s | 65 MB/s |
| 3rd `w_pictures` | 9.6 GB | 594 s | waited for another step or for disk space |
| 3rd `w_hunyuan21` | 7.1 GB | 1266 s | waited for another step or for disk space |

1st, 2nd and 3rd are the three Colab machines of 25 and 26 December.

## Compiled libraries: build once, then reuse

TRELLIS.2 needs three libraries that have no ready packages for Colab. Compiling them took 2074 s on Colab's two processor cores, while the GPU did nothing.

| Library | Code, commit | Licence | Used for |
|---|---|---|---|
| o-voxel | `microsoft/TRELLIS.2` `75fbf018`, folder `o-voxel` | MIT | the cells that become the surface |
| FlexGEMM | `JeffreyXiang/FlexGEMM` `6dd94a85` | MIT | convolutions on sparse cells |
| CuMesh | `JeffreyXiang/CuMesh` `12289e10` | MIT | cleaning and simplifying the surface |

- **The file** is `trellis2_built_TAG.zip`, 38 MB. TAG names what it fits: `py313_torch2.14.1+cu130_cu13.0_t4` is Python 3.13, PyTorch 2.14.1, CUDA 13.0, compiled for the T4 only
  (`TORCH_CUDA_ARCH_LIST=7.5`). Another version of any of these needs another file; Kaggle has PyTorch 2.11 and its own file, see `kaggle-gpu.md`.
- **Where it lies**: on the user's computer in `D:/video-studio-out/repo-tests/gen3d_t4/upload/`. Compiled files are not in the repository.
- **Use it**: `python pack.py` takes the file as its third argument and puts it into the upload as `prebuilt/`. `bash setup2.sh build` unpacks it when the TAG fits, and `try_built.py`
  imports all three and runs one operation on the GPU. Only if that passes is compiling skipped.
- **Make it again**: `bash setup2.sh build` without a fitting file compiles, with C++20 in place of C++17, and saves the new zip to `out/built/`, which comes back with the results.
- **Tested so far**: a Kaggle file made the same way passed `try_built.py` from a separate folder. Unpacking in a fresh Colab session has not been tried yet.

## Measuring

| Script | What it tells |
|---|---|
| `score.py` | distance between built and true surface, in millimetres |
| `views_score.py` | drawn side and back pictures against the true views: outline, head, degrees turned too far, colour |
| `sides.py` | whether a drawn side view faces the right way; the outline alone can't tell. Feet far apart can mislead it, so look as well |
| `looks.py` | finished models beside the true person from eight sides: grey under one light, then colours without light |
| `costs.py` | downloads, installing, compiling and time for one person |

A network may know a test model from its training. Signs: one person comes out many times better than the others, and details appear that no picture showed. Leave such a person out.
Pixal3D's paper (arXiv 2605.10922) names TRELLIS-500K, a part of Objaverse, as its training data; Objaverse comes mostly from public model sites. Whether the four CC0 people are in it could not be ruled out.

## Licences: read before you use a result

| Model | Licence of the weights |
|---|---|
| TripoSR, TripoSG, Hi3DGen, TRELLIS, TRELLIS.2 | MIT (TRELLIS.2 also loads DINOv3, under Meta's own licence) |
| Qwen-Image-Edit 2511 with fal's and lightx2v's LoRAs | Apache-2.0 |
| Hunyuan3D-2, 2mv, 2.1 | Tencent's licence, not valid in the EU, the United Kingdom and South Korea |
| Zero123++ | CC BY-NC 4.0, not commercial |
| Era3D | AGPL-3.0 |
| Ideogram 4.6 Dev | non-commercial, to be accepted by you |
| Qwen-Image 2.1 | Qwen Research License, research and evaluation only; akhaliq's LoRA Apache-2.0 |
| Pixal3D from one picture (`pixal3d`) | tests only: its code and weights are MIT, but MoGe-2, which estimates the camera, is CC BY-NC-SA 4.0 |
| Pixal3D from four pictures (`pixal3d_mv`) | a candidate for commercial films as far as checked: MIT, and MoGe-2 is never loaded (seen in the logs). DINOv3 is under Meta's own licence, to be read before use; NAF's repository is Apache-2.0, its weights were not checked separately |
| Spellcast3D, which runs both | AGPL-3.0, run as it is, nothing copied. It uses RMBG-2.0 only for pictures without a cut-out; licence not checked |

## Versions

Code is checked out at fixed commits, see `setup.sh`, `setup2.sh` and `spellcast.sh`. Weights are the newest of their repository; the log `weights_NAME.txt` prints the revision
that was fetched. Python environments: `/content/old` (3.10, PyTorch 2.1.2), `/content/mid` (3.10, PyTorch 2.5.1), `/content/nk` (3.13, PyTorch 2.10), `/content/ideo` (Colab's Python
with a newer diffusers), and Colab's own Python 3.13 for the TRELLIS routes.

## Faults met, and what helped

- **Two installs at once.** `ideo` shares Colab's packages. Ideogram started while another install was replacing scipy: "No module named 'scipy.optimize'". `pick.py` installs one after the other.
- **torchvision::nms does not exist** (seen on Kaggle): `ideo` got a PyTorch of its own. `uv pip uninstall --python ideo/bin/python torch` helps.
- **Disk full.** All weights together do not fit. Delete those that are used up; `pick.py` does.
- **Main memory full while downloading.** Hugging Face's Xet transfer needs too much of it: `HF_HUB_DISABLE_XET=1`.
- **Hunyuan3D-2 with transformers 5** fails, its layers have other names there; hence `/content/old`.
- **Era3D out of memory by 40 MB**: it decodes 12 pictures at once; `setup.sh` makes it one by one.
- **Left and right.** fal's LoRA for Qwen 2511 means the picture's side, so "left side view" shows the person's right. Qwen-Image 2.1's LoRA and Ideogram draw the right side for both words;
  the left one is therefore drawn from a mirrored front and mirrored back.
- **Qwen-Image 2.1** draws the front again at 768x1024; at 576x768 it turns the person. The picture network must leave the card before decoding.
- **TRELLIS.2 from 8-bit GGUF files**: needs the package `gguf`; four layers have other names in the file; the layers that are not 8 bit stay float32, or "mat1 and mat2 must have the same dtype".
- **TRELLIS.2 with skin through the clothes**: the network fills a shell some cells thick, cloth outside and skin below, and a simplified surface sinks into it. `outer_colour.py` reads only cells
  that can be seen from outside. Colours of points must also be written linear into a GLB, or everything looks pale.
- **Two steps side by side** can fill the 12.7 GB of main memory; Colab then kills one of them (exit code -9).
- **Results do not arrive in the browser**: Chrome pauses several downloads from one page until you allow them. The zips stay in `/content` meanwhile and can be fetched from the file panel.
- **A stopped watch cell does not stop the work**: `runner.py` runs by itself.
- **A download needs a free notebook.** `files.download` goes through Python, so a watch cell started right after it holds it back until that cell ends; if Colab ends the machine first, the file is lost (it happened once). Run nothing else until the zip has arrived.
- **Colab can replace the machine without a word**: one ended after about 4 hours. The notebook then shows an empty /content and old cell outputs; `uptime` tells. Fetch results after every larger step.

## Open

- The whole order of this test has not run in one go on one machine: Colab ended two of them early, and Pixal3D ran on Kaggle.
- `pick.py` puts the steps that did run into one order of its own. Its plans are tested, a whole run on a T4 with it is not.
