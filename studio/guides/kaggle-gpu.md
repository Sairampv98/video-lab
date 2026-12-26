# Kaggle's free GPUs from here (set up 26 December 2026)

Kaggle gives a free account GPU and TPU hours every week; `kaggle quota` shows them (30 and 20 hours on the day of the setup). A notebook with the
accelerator "GPU T4 x2" has two T4s of 15 GB each. There are two ways to use them without working in the browser.

**One account only.** Do not use a second Kaggle or Colab account to get more GPU time. Colab forbids that expressly.

## Once

1. Make an account at kaggle.com and verify the phone number under Settings. This was done before the first run here.
2. Install Kaggle's own tool and the two libraries of `kaggle_live.py` in an environment on D:

   ```powershell
   python -m venv D:\video-studio-out\tools\kaggle-cli
   D:\video-studio-out\tools\kaggle-cli\Scripts\python.exe -m pip install kaggle websocket-client requests
   D:\video-studio-out\tools\kaggle-cli\Scripts\kaggle.exe auth login
   ```

   The login opens the browser. Nobody has to copy a key.

## Way 1: work in a notebook that you opened (used for the first run)

You:
1. New notebook, Accelerator "GPU T4 x2", Internet on, start the session.
2. Run > Kaggle Jupyter Server, copy the "VS Code compatible URL".
3. Save it as the only line of a text file outside the repository. **The address is a key to the session:** do not commit it or share it. It is new for each session.

Then, from here (Git Bash):

```bash
export KAGGLE_SERVER=D:/path/to/server.txt
P=D:/video-studio-out/tools/kaggle-cli/Scripts/python.exe; T=studio/tools/kaggle_gpu/kaggle_live.py
$P $T kernels                      # does it answer?
$P $T put work.zip                 # goes to /kaggle/working
$P $T run start.py                 # runs the text of a local file there
$P $T hold 6                       # in the background: the notebook stays busy
$P $T get out.zip out.zip          # fetch a result
```

- Start long work as a process of its own (`subprocess.Popen(..., start_new_session=True)`) that writes a log, and read the log with short `run` calls.
- `hold` keeps the notebook's own kernel busy so that the session does not look idle. It ends when `/content/ready/all_done` exists.
- At the end fetch the results, then stop the session in the browser: it uses up GPU hours while it is open.

## Way 2: submit a script

`kaggle datasets create -p FOLDER` uploads the input (private unless you add `--public`), `kaggle kernels push -p FOLDER --accelerator NvidiaTeslaT4` starts a private
script with a `kernel-metadata.json`, and `kaggle kernels status`, `logs -f` and `output` follow it. It needs no open browser. Not run to the end yet: the first script
was still `QUEUED` after about 20 minutes, while a notebook opened by hand got its T4s at once, so it was deleted.

## What is different from Colab

| What | Colab (free) | Kaggle |
|---|---|---|
| Cards | one T4 | two T4s. One program uses one card; give each its own with `CUDA_VISIBLE_DEVICES=0` or `1` to do two things at once |
| Memory | 12 GB | 31 GB |
| Disk | `df` is right | `df` shows the host's disk (2.5 TB free). The page shows a limit of about 57 GB. 60 GB in `/content` worked in a test (26 December 2026); where it really ends is not known, so plan with 57: count with `du -sh /content` and delete weights after their last step |
| `/kaggle/working` | - | 20 GB, for results |
| `/content` | there | there as well, so scripts written for Colab run unchanged |

## Compiled libraries: keep them, do not build them twice

TRELLIS.2 needs three libraries that have no ready packages for Kaggle's Python and are compiled for the card. We compiled them once and keep the result **on this
computer, not in the repository**: `D:\video-studio-out\repo-tests\gen3d_kaggle\built\trellis2_built_py313_torch2.11.0+cu130_cu13.0_t4.zip` (36 MB).

| Library | Source and commit | Licence |
|---|---|---|
| `o_voxel` | github.com/microsoft/TRELLIS.2, folder `o-voxel`, `75fbf018` | MIT |
| `flex_gemm` | github.com/JeffreyXiang/FlexGEMM, `6dd94a85` | MIT |
| `cumesh` | github.com/JeffreyXiang/CuMesh, `12289e10` | MIT |

- **It fits only** Python 3.13, PyTorch 2.11.0+cu130, CUDA 13.0 and a T4. The file's name says so. Colab has another PyTorch and needs its own file.
- **Use it:** upload it with `put` and unpack it into Python's `site-packages`, or into any folder named in `PYTHONPATH`. Then run a small operation of `cumesh` on the
  card before the real work. Tested on 26 December 2026 from a separate folder on the second T4: all three load and `cumesh` works.
- **Build it again** when Kaggle changes its Python, PyTorch or CUDA: 1109 seconds on Kaggle's four cores, with other steps running beside it. Settings that were
  needed: `TORCH_CUDA_ARCH_LIST=7.5`, `CUDA_HOME=/usr/local/cuda`, the package `libeigen3-dev`, and `c++17` changed to `c++20` in the three `setup.py`. Afterwards pack the
  result and fetch it before the session ends.

**Pixal3D through Spellcast3D** (github.com/IgorAherne/Spellcast3d, `5b2e910f`, AGPL-3.0: we run it and copy nothing from it) brings its own Python 3.11 and ready
packages. Its installer took 1193 seconds: packages 9.8 GB, weights and their half-size copies 36 GB, then 7.9 minutes of measuring the card. Nothing else may run on
that card meanwhile. The packages are too big to keep. The measurement is kept as `spellcast_calibration.json` in the same folder; whether a new session accepts it
is not tested.

## What went wrong

| What you see | Why | What to do |
|---|---|---|
| `Could not import module 'Qwen3VLForConditionalGeneration'`, below it `operator torchvision::nms does not exist` | `uv pip install` put a newer torch into an environment made with `--system-site-packages`, and the shared torchvision does not match it | `uv pip uninstall --python ENV/bin/python torch`, then the shared torch is used |
| an environment breaks while something is being installed | `pip install` changes the shared Python that a running step uses | install first, or wait until the steps that use it are over |
| Spellcast3D's program for the half-size copies ends with 1 (`no copy made (FileNotFoundError ...)`) | it also looks for the single-picture weights, which were deleted to make room | check that the four `_mv` weights and their `model-dtypes` copies are there; then go on |
| a step runs although the step before it failed | `need x && export A=0; python3 ...`: the semicolon ends the condition | `need x && A=0 python3 ...` |
| the GPU memory in a log is 0 | `nvidia-smi` prints one line for each of the two cards | `nvidia-smi -i $CUDA_VISIBLE_DEVICES ...` |
