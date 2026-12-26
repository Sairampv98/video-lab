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
| Disk | `df` is right | `df` shows the host's disk (2.5 TB free). The page shows a limit of about 57 GB: count with `du -sh /content` and delete weights after their last step |
| `/kaggle/working` | - | 20 GB, for results |
| `/content` | there | there as well, so scripts written for Colab run unchanged |

## What went wrong

| What you see | Why | What to do |
|---|---|---|
| `Could not import module 'Qwen3VLForConditionalGeneration'`, below it `operator torchvision::nms does not exist` | `uv pip install` put a newer torch into an environment made with `--system-site-packages`, and the shared torchvision does not match it | `uv pip uninstall --python ENV/bin/python torch`, then the shared torch is used |
| an environment breaks while something is being installed | `pip install` changes the shared Python that a running step uses | install first, or wait until the steps that use it are over |
