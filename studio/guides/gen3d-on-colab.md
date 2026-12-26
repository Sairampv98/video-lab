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
| `trellis8` | 7.8 / 18.8 | 6.6 / 19.9 | 5.8 / 19.0 | 5.1 / 16.0 |  |  |
| `hunyuan_mv` | 7.3 / 24.9 | 8.4 / 21.3 | 5.5 / 15.5 | 6.7 / 16.5 | 311 to 318 | 6.5 GB |
| `trellis` | 8.3 / 28.2 | 10.2 / 27.9 | 9.7 / 27.0 | 7.8 / 26.0 | 117 to 189 | 1.6 GB |
| `hunyuan21` | 12.5 / 36.8 | 9.1 / 23.8 | 9.4 / 29.9 | 7.0 / 19.4 | 270 to 278 | 6.4 GB |
| `triposg` | 12.2 / 30.9 | 9.6 / 32.4 | 7.5 / 28.1 | 9.2 / 26.3 | 87 to 94 | 6.6 GB |
| `zero123_3d` | 12.4 / 42.4 | 9.2 / 29.1 | 8.4 / 25.4 | 7.5 / 23.3 | 156 to 257 | 1.9 GB |
| `triposr` | 10.6 / 42.1 | 10.7 / 33.8 | 8.6 / 22.8 | 12.1 / 34.6 | 4 to 5 | 3.4 GB |
| `hunyuan` | 14.2 / 46.7 | 12.1 / 40.0 | 12.9 / 35.8 | 9.7 / 24.9 | 206 to 207 | 6.7 GB |
| `qwen_mv` | 14.8 / 45.3 | 14.0 / 47.4 | 13.5 / 43.4 | 10.4 / 26.1 | 315 to 318 | 6.5 GB |
| `hi3dgen` | 21.1 / 45.3 | 16.4 / 41.2 | 17.2 / 46.0 | 12.1 / 34.4 | 38 to 39 | 8.5 GB |
| `era3d_3d` | 15.6 / 60.0 | 8.2 / 32.5 | 8.0 / 28.9 | 25.1 / 86.5 | 132 to 145 | 1.8 GB |

| Name | Input | By eye |
|---|---|---|
| `trellis8` | 8 true pictures | closest shape of the generators, with colour |
| `hunyuan_mv` | 4 true pictures | second, no colour, 5 minutes a person |
| `trellis` | front | good colour; invents parts at the back and under the coat |
| `triposg` | front | keeps glasses, hair and collar, no colour |
| `hi3dgen` | front | most natural folds and hands, but bald heads and shoulders too broad |
| `hunyuan21` | front, 8 bit | angular, loses collar and belt, no colour |
| `hunyuan` | front | flat in depth, no colour |
| `triposr` | front | 4 seconds; face broken |
| `zero123_3d`, `era3d_3d` | front, sides drawn by Zero123++ or Era3D, then TRELLIS | hardly better than TRELLIS alone; Era3D gives spikes on the back |
| `qwen_mv` | front, sides drawn by Qwen-Image-Edit 2511, then Hunyuan3D-2mv | sides are right, but not exact profiles, so the depth is off |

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
| Pixal3D by Spellcast3D | Pixal3D MIT with non-commercial parts (MoGe-2); Spellcast3D AGPL-3.0, run as it is, nothing copied |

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
- **A stopped watch cell does not stop the work**: `runner.py` runs by itself.

## Open

- Never finished yet: `trellis2`, `qwen21_mv`, `qwen21_3d`, `ideogram_mv`, `ideogram_3d`, `qwen_3d`, `pixal3d`, `pixal3d_mv`. Their scripts can still change.
- `pick.py` puts the steps that did run into one order of its own. Its plans are tested, a whole run on a T4 with it is not.
