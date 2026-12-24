# Godot 4.8 on a Colab GPU (checked on 2026-12-24)

Godot's main renderer (Forward+), compute shaders and Movie Maker work on a free Colab T4, from notebook cells only.
Everything needed is in `studio/tools/colab_godot/`:

| File | What it is |
|---|---|
| `colab_godot.py` | on Colab: `setup()`, `unpack()`, `movie()`, `run()`; on your computer: `pack`, `send`, `fetch` |
| `godot_on_colab.ipynb` | the same as a notebook, with the module inside it |
| `make_notebook.py` | writes the notebook again after a change to the module |

## When it is worth it

Measured with the shot `hero` of `catalogue/godot`, look `pretty`:

| | this computer (AMD Radeon integrated) | Colab T4 |
|---|---|---|
| 1920x1080, GPU per frame | 23 ms | 16 ms |
| 1920x1080, everything per frame | 0.05 s | 0.07 to 0.10 s |
| 3840x2160, GPU per frame | 87 ms | 37 ms |
| 3840x2160, everything per frame | 0.18 s | 0.21 s |
| clothes, hair and body of a dancer (5,788 points), GPU per tick | about 20 ms | about 7 ms |

So a simple shot is **not** faster on Colab: writing the frames takes most of the time, and its two CPU cores are slow. It
pays for shots that keep the GPU busy for a few tenths of a second a frame (volumetric fog, SDFGI, many samples, much
cloth), and to keep this computer free. On top come about 45 s of setup for every new runtime.

## Edit here, render there

1. Open the project in the Godot editor on this computer (or the model in Blender) and edit it as usual.
2. Look at it here in a small size, for example `--resolution 960x540`.
3. Render the same project on Colab by one of the three routes below.

**The editor itself does not run on free Colab.** Remote desktops, tunnels and web interfaces are forbidden there without a
positive compute unit balance, and the runtime may be ended for them (Colab FAQ, "disallowed"). To run the editor on a
distant GPU, use a machine where that is allowed: a GPU VM on Google Cloud with a remote desktop, or Colab with bought
compute units. Both cost money, and neither has been set up or tested for this.

## Route 1: `colab-api` (Google's official remote MCP server)

Best for Claude Code: no browser, and files go over HTTP. Setup: `colab-api-mcp.md`.

1. `list_runtimes`; if there is none, `create_runtime` with `{"variant": "VARIANT_GPU", "accelerator": "T4", "shape": "SHAPE_STANDARD"}`.
2. Put `connectionInfo.url` and `.token` of `get_runtime` into `COLAB_URL` and `COLAB_TOKEN` (valid for about an hour), then:

   ```
   python colab_godot.py pack PROJECT project.zip
   python colab_godot.py send project.zip /content/project.zip
   python colab_godot.py send colab_godot.py /content/colab_godot.py
   ```

   In Git Bash set `MSYS_NO_PATHCONV=1` first, or it turns `/content` into a Windows path.
3. `execute_code` in a session. Give every call its own `executionId`; after 600 s repeat the same call to go on waiting.

   ```python
   import sys; sys.path.insert(0, '/content')
   import colab_godot as cg
   cg.setup()                      # prints the GPU that Godot draws with, and stops if it is not the NVIDIA one
   cg.unpack('/content/project.zip', '/content/project')
   cg.movie('/content/project', '/content/out.mp4', fps=24, res='1920x1080', extra='--quit-after 276', user='--shot hero --look pretty')
   ```
4. `python colab_godot.py fetch /content/out.mp4 out.mp4`, then `delete_runtime`.

## Route 2: `colab-mcp` (Google's official open-source server, github.com/googlecolab/colab-mcp)

It works in a notebook that is open in your browser. It has no way to send files, so you choose the project yourself.

1. Claude Code calls `open_colab_browser_connection`; a notebook opens and its editing tools appear.
2. You: Runtime > Change runtime type > T4 GPU > Save. Claude Code runs `!nvidia-smi` first and stops if there is no GPU.
3. Claude Code adds the code cells of `godot_on_colab.ipynb` one by one and runs them. At the upload cell you pick
   `project.zip` (made with `pack`). The last cell downloads the video through the browser.
4. Runtime > Disconnect and delete runtime.

This route has not been run from beginning to end. The cells are the same ones that were run by route 1, apart from the
upload and the download.

## Route 3: by hand in the browser

colab.research.google.com > File > Upload notebook > `godot_on_colab.ipynb`, then the same steps as in route 2.

## How it works, and what goes wrong

Colab's NVIDIA driver draws with Vulkan but cannot show a window on a virtual screen, so Godot refuses it and takes the CPU or
OpenGL. `colab_godot.py` builds a small layer over the driver (`WRAP`, C) that answers the questions about the window itself
and gives Godot plain images in its place.

| What you see | Why | What to do |
|---|---|---|
| `No GPU here` | the runtime has only a CPU | Runtime > Change runtime type > T4 GPU > Save |
| `Godot does not draw with the NVIDIA GPU` | Colab changed its driver or its image | read the text below it; `DRIVER` in the module says where the driver is |
| `no frames were written` | the scene has a script error, or a wrong name | read the text below it |
| it never ends | the scene does not quit by itself | give `extra='--quit-after FRAMES'` |
| `403` or `404` from `send` or `fetch` | the token is more than an hour old | `get_runtime` again |

`movie()` sets the size in `project.godot` of the copy on Colab, because a project with stretch mode `viewport` ignores `--resolution`.
