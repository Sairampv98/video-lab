# Round 4 picks on a free Colab T4: speech, music, sound effects, images

This guide runs the five models the owner picked after round 4 (`ROUND4-PLAN.md` section 10) on a free Colab T4. Every
command and setting here ran in round 4 on 2026-12-16 and 2026-12-17; nothing is guessed, except where a step says
"untested".

| Job | Model | Engine | Speed on a T4 | Licence |
|---|---|---|---|---|
| Narration with emotion | Qwen3-TTS 1.7B CustomVoice, voice `ryan` | audio.cpp | 0.45 × real time | Apache-2.0 |
| A voice described in text | Qwen3-TTS 1.7B VoiceDesign | audio.cpp | 0.39 × real time | Apache-2.0 |
| Background music and songs | ACE-Step 1.5 turbo | audio.cpp | 60 s bed in 19 s, 30 s song in 11 s | MIT |
| Sound effects | MOSS SoundEffect v2 | audio.cpp | about 150 s per effect at 100 steps | Apache-2.0 |
| Images and render polish | Ming-Image 0.2 Design (int8) | ComfyUI | 152 s text to image, 170 s edit | MIT |

There is no video pick: both video models failed the owner's review.

## 1. Rules (the owner's standing Colab rule)

- Work only inside notebook cells. Never open SSH, a tunnel (cloudflared, ngrok) or a web UI, including the audio.cpp
  UI and the ComfyUI page: the free tier forbids them. Drive both engines over HTTP on `127.0.0.1` from cells.
- Run `nvidia-smi` first. If there is no GPU, switch: Runtime > Change runtime type > T4 GPU > Save.
- Download each result as soon as it exists. A free runtime can be reclaimed without warning (round 4 lost one after
  about 2 hours).
- When done: Runtime > Disconnect and delete runtime.

Two routes reach the T4: the colab-mcp browser notebook, or the Colab API server (`guides/colab-api-mcp.md`). Both run
the same cells. The API route has no Drive mount, so results come back over its file API.

## 2. Audio: audio.cpp server

### 2a. Engine (about 3 minutes)

Building audio.cpp on Colab's 2 vCPUs takes over 2 hours, so use upstream's prebuilt Colab package instead:
`audio-v0.9.8-mr3-acemusic-bin-ubuntu-x64-cuda12.8-colab.tar.gz` from the `0xShug0/audio.cpp` releases. Check its
SHA-256 against the release digest. A copy is in `D:\video-studio-out\colab\round4\engine\` and on Drive in
`MyDrive/video-lab/round4/engine/`.

The package is built for CUDA 12, and the Colab image ships CUDA 13, so add the CUDA 12 runtime libraries from NVIDIA's
pip wheels (or unpack `cuda12-libs.tar.gz` from the same folder):

```python
import subprocess, glob, os, tarfile
os.makedirs("/content/audio-cpp-prebuilt", exist_ok=True)
with tarfile.open("/content/audio-v0.9.8-mr3-acemusic-bin-ubuntu-x64-cuda12.8-colab.tar.gz") as t:
    t.extractall("/content/audio-cpp-prebuilt", filter="data")
subprocess.run("pip install -q --target /content/cuda12-libs nvidia-cublas-cu12 nvidia-cuda-runtime-cu12 "
               "nvidia-cufft-cu12 nvidia-curand-cu12 nvidia-cuda-nvrtc-cu12", shell=True, check=True)
CU12 = ":".join(sorted({os.path.dirname(p) for p in glob.glob("/content/cuda12-libs/nvidia/*/lib/*.so*")}))
SERVER = [p for p in glob.glob("/content/audio-cpp-prebuilt/**/audiocpp_server", recursive=True) if os.access(p, os.X_OK)][0]
os.environ["LD_LIBRARY_PATH"] = CU12 + ":" + os.path.dirname(SERVER) + ":" + os.environ.get("LD_LIBRARY_PATH", "")
```

Check with `ldd` that no library shows "not found".

### 2b. Weights

All weights come from the Hugging Face repo `audio-cpp/audio.cpp-gguf`, in q8_0. Download each folder with
`huggingface_hub.hf_hub_download` into `/content/models/`:

| Model | Folder or file in `audio-cpp/audio.cpp-gguf` |
|---|---|
| Qwen3-TTS CustomVoice | `Qwen3-TTS-12Hz-1.7B-CustomVoice-GGUF/` (the q8_0 GGUF plus its side files) |
| Qwen3-TTS VoiceDesign | `Qwen3-TTS-12Hz-1.7B-VoiceDesign-GGUF/` |
| ACE-Step 1.5 turbo | `ACE-Step1.5-GGUF/turbo/ace-step-1.5-turbo-q8_0.gguf` |
| MOSS SoundEffect v2 | `MOSS-SoundEffect-v2-GGUF/moss-soundeffect-v2-q8_0.gguf` |

Take the q8_0 main file and its non-weight side files (configs, codec). Skip the alternate precisions (bf16, f16, q4 and
so on).

### 2c. Start one server per model

The server holds one model. Start it on `127.0.0.1:8090` with no UI, wait for `/health`, run the requests, then stop
it before the next model:

```python
import requests, subprocess, time
PORT = 8090; BASE = f"http://127.0.0.1:{PORT}"
def start(model_id, args):
    log = open(f"/content/srv_{model_id}.log", "w")
    p = subprocess.Popen([SERVER, "--no-ui", "--host", "127.0.0.1", "--port", str(PORT), "--backend", "cuda",
                          "--model-id", model_id, "--log"] + args, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(900):            # large models can take minutes to load
        try:
            if requests.get(BASE + "/health", timeout=2).ok: return p
        except Exception: pass
        if p.poll() is not None: break
        time.sleep(1)
    raise RuntimeError(open(f"/content/srv_{model_id}.log").read()[-1500:])
```

Stop it with `p.terminate()` and `p.wait(15)`.

| Model | `args` |
|---|---|
| Qwen3-TTS CustomVoice | `["--task","tts","--family","qwen3_tts","--model", <the CustomVoice .gguf>]` |
| Qwen3-TTS VoiceDesign | `["--task","vdes","--family","qwen3_tts","--model", <the VoiceDesign .gguf>]` |
| ACE-Step 1.5 turbo | `["--task","gen","--family","ace_step","--model", <ace-step-1.5-turbo-q8_0.gguf>]` |
| MOSS SoundEffect v2 | `["--task","gen","--family","moss_soundeffect","--model", <moss-soundeffect-v2-q8_0.gguf>]` |

Send one short warm-up request after start: the first request is much slower.

### 2d. Speech: Qwen3-TTS

Speech goes to `POST /v1/audio/speech` and comes back as WAV bytes.

**CustomVoice** uses the built-in voice `ryan`. Emotion goes in `instruct`:

```python
body = {"model": "qwen3tts_1.7b_customvoice_ryan", "seed": 123,
        "input": "We found it. Quokka, right there on page four hundred and twelve!",
        "options": {"voice_id": "ryan"},
        "instruct": "Very excited and delighted, fast and bright."}
r = requests.post(BASE + "/v1/audio/speech", json=body, timeout=1800)
open("excited.wav", "wb").write(r.content)
```

The `instruct` lines that worked in round 4:
- "Very excited and delighted, fast and bright."
- "Quiet, sad, almost whispering."
- "Amused, with a light laugh in the voice."

For plain narration, leave `instruct` out.

**VoiceDesign** has no built-in voice. `instruct` describes the voice and, if wanted, the emotion. Keep the voice part
the same on every line, so the voice stays consistent:
- Narration: "A warm adult male narrator in his thirties, American accent, clear and calm, explainer-video pacing."
- Emotion: "A warm adult male narrator, American accent, very excited and delighted." Swap the ending for "quiet and
  sad, whispering" or "amused, laughing lightly".

Both models gave the owner the full range: excited, laugh, sad, sigh, whisper. Use only built-in or described voices.
Cloning needs a sample the owner records and supplies with consent. Never imitate an identifiable person's voice without
that person's prior consent.

### 2e. Music: ACE-Step 1.5 turbo

Music and sound effects go to `POST /v1/tasks/run`. The reply is JSON with the WAV as Base64 in `audio`:

```python
import base64
def gen(model_id, text, options, seed=123, out="out.wav"):
    r = requests.post(BASE + "/v1/tasks/run", timeout=3600,
                      json={"model": model_id, "request": {"text": text, "seed": seed, "options": options}})
    open(out, "wb").write(base64.b64decode(r.json()["audio"]))

# a 60 s instrumental bed (19 s on the T4)
gen("ace_step_1.5_turbo",
    "Calm instrumental bed for an explainer video: gentle piano and soft warm pads, 80 BPM, relaxed, no drums, no vocals.",
    {"duration_sec": 60, "route": "text2music", "lyrics": "[Instrumental]", "bpm": 80}, out="bed.wav")
# a 30 s song (11 s on the T4)
gen("ace_step_1.5_turbo",
    "Warm indie pop song, acoustic guitar, soft drums, bass, clear male vocal, hopeful mood, 100 BPM.",
    {"duration_sec": 30, "route": "text2music", "lyrics": "[verse]\n...\n[chorus]\n...", "bpm": 100}, out="song.wav")
```

Use lyrics that are the owner's own or written for the project. Peak VRAM is 9 GB.

### 2f. Sound effects: MOSS SoundEffect v2

The request is the same as in 2e, with the same `gen` helper. Describe one sound per request:

```python
gen("moss_soundeffect_v2", "A single paper page of a thick book being turned, close and crisp.",
    {"duration_sec": 3}, out="page_turn.wav")
```

At its default of 100 steps, each effect takes about 150 s (about 1.5 s per step), whatever its length. The owner rated
it the only clear one. Untested: fewer steps through `"num_steps": 50` (or 25) in `options`. That should be 2 to 4 times
faster; listen to check it stays clear. For quick drafts, use Stable Audio 3 Small SFX instead (about 1 s each, rated 80
to 90 % as good; "Powered by Stability AI" and a USD 1M revenue cap apply).

## 3. Images: Ming-Image 0.2 Design in ComfyUI

### 3a. ComfyUI, headless

```bash
cd /content && git clone -q --depth 1 https://github.com/comfyanonymous/ComfyUI && cd ComfyUI && pip install -q -r requirements.txt
```

Start it in its own process group, so that a kernel interrupt cannot stop it:

```python
cui = subprocess.Popen(["python", "main.py", "--listen", "127.0.0.1", "--port", "8188"], cwd="/content/ComfyUI",
                       stdout=open("/content/comfyui.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
```

Drive it through `POST /prompt`, then poll `GET /history/<id>` and fetch images with `GET /view`. Never open its page.
Run long jobs in a background thread and poll them with short cells.

### 3b. Weights (about 26 GB)

From the Hugging Face repo `Comfy-Org/Ming-Image`, into `ComfyUI/models/<folder>/`:

| File | ComfyUI folder |
|---|---|
| `diffusion_models/ming_image_0.2_design_int8_convrot.safetensors` (6.2 GB) | `diffusion_models` |
| `text_encoders/ming_image_0.2_ling_mini_2.0_int8_convrot.safetensors` (19.5 GB) | `text_encoders` |
| `vae/ming_image_vae_bf16.safetensors` | `vae` |

The text encoder is larger than the T4's 12.7 GB of RAM. ComfyUI streams it, and it worked.

### 3c. Graph

This follows the official template `image_ming_image_01_design_image_edit`. Text to image and edit use the same graph;
an edit adds an input picture. The template's optional `ModelAttentionBackend` node is left out.

```python
def g_ming(prompt, w, h, image=None, seed=123):
    g = {"1":{"class_type":"UNETLoader","inputs":{"unet_name":"ming_image_0.2_design_int8_convrot.safetensors","weight_dtype":"default"}},
         "2":{"class_type":"CLIPLoader","inputs":{"clip_name":"ming_image_0.2_ling_mini_2.0_int8_convrot.safetensors","type":"qwen_image","device":"default"}},
         "3":{"class_type":"VAELoader","inputs":{"vae_name":"ming_image_vae_bf16.safetensors"}},
         "4":{"class_type":"TextEncodeMingImageEdit","inputs":{"clip":["2",0],"prompt":prompt,"vae":["3",0]}},
         "5":{"class_type":"ModelSamplingFlux","inputs":{"model":["1",0],"max_shift":1.15,"base_shift":0.5,"width":w,"height":h}},
         "6":{"class_type":"BasicScheduler","inputs":{"model":["5",0],"scheduler":"simple","steps":12,"denoise":1}},
         "7":{"class_type":"SamplerLCM","inputs":{"s_noise":1.02,"s_noise_end":1,"noise_clip_std":0}},
         "8":{"class_type":"RandomNoise","inputs":{"noise_seed":seed}},
         "9":{"class_type":"BasicGuider","inputs":{"model":["5",0],"conditioning":["4",0]}},
         "10":{"class_type":"EmptyLatentImage","inputs":{"width":w,"height":h,"batch_size":1}},
         "11":{"class_type":"SamplerCustomAdvanced","inputs":{"noise":["8",0],"guider":["9",0],"sampler":["7",0],"sigmas":["6",0],"latent_image":["10",0]}},
         "12":{"class_type":"VAEDecode","inputs":{"samples":["11",0],"vae":["3",0]}},
         "13":{"class_type":"SaveImage","inputs":{"images":["12",0],"filename_prefix":"ming"}}}
    if image:   # edit: a picture in ComfyUI/input/
        g["20"] = {"class_type":"LoadImage","inputs":{"image":image}}
        g["21"] = {"class_type":"ImageScale","inputs":{"image":["20",0],"upscale_method":"lanczos","width":w,"height":h,"crop":"center"}}
        g["4"]["inputs"]["images.image_1"] = ["21",0]
    return g
```

- Text to image at 1024 × 1024: 152 s from cold, including model load.
- Edit at 1344 × 768: 170 s.
- Peak VRAM is 14.1 GB and peak RAM 10.6 GB.

To polish a Godot render, use the edit path with the render as `image` and a prompt that says what to keep. The model
has no separate image-to-image mode. The backup is FLUX.2 klein 4B Base (Apache-2.0), which the owner rated creative
with few artifacts.

## 4. Where round 4's outputs are

`D:\video-studio-out\colab\round4\` holds every round-4 output (`speech\`, `music\`, `images\`), with a `metrics.json`
per run that records the exact request. Timings are in `catalogue/timings.jsonl` under the labels `colab-r4-*`.
