# Round 4: model tests on a free Colab T4

**Status: documented only. NOT started.** The owner will configure colab-mcp first and then say "start". Until then,
run nothing on Colab and download nothing.

Sources for every licence and size below:
- `../ROUND4-MODEL-CHECK.md` (image and video);
- `../ROUND4-AUDIO-CHECK.md` (audio);
- `COLAB-PLAN.md` (stage map and the earlier T0 to T6 tests, which this round extends).

## 0. Before the first session (owner)

1. In Claude Code, run `/mcp` and reconnect **colab-mcp** (or restart Claude Code). `claude mcp list` showed it
   "Connected" on 2026-12-16. It had been failing because clearing the uv cache made its first launch exceed the 30 s
   timeout; the cache is warm again.
2. On the first Colab tool call, colab-mcp opens a Colab scratch notebook in the browser, which connects back to a local
   websocket. Sign in to Google, keep that tab open, and choose **Runtime > Change runtime type > T4 GPU > Save**.
3. When a cell asks to mount Google Drive, allow it. Results are saved to `MyDrive/video-lab/round4/`.

## 1. Rules for every session (owner's standing Colab rule)

- **Notebook cells only.** Never SSH, remote desktops, cloudflared or ngrok tunnels, or a browser UI (including the
  ComfyUI page). Drive ComfyUI through its Python API or its HTTP API on `127.0.0.1` inside the runtime, with workflows
  in API format.
- **Check the GPU first:** run `nvidia-smi` first. If there is no T4, stop and ask the owner to switch the runtime.
- **Licences:** use only the models listed here. The owner accepted the conditional licences for testing on
  2026-12-16; their conditions apply before any output ships (section 6). Never FLUX.1 dev, and no ComfyUI templates
  with the yellow API badge.
- **Save after every test:** save outputs and `metrics.json` to Drive after each test, because a runtime can end at any
  time. Delete each model's weights before downloading the next (the disk is about 78 GB).
- **Measure for each test:**
  - wall time for setup, download and generation;
  - peak VRAM (`nvidia-smi --query-gpu=memory.used --format=csv -l 1` in a background thread);
  - peak RAM;
  - output length or size.
  Append a line labelled `colab-r4-<model>` to `catalogue/timings.jsonl`.
- **End of session:** report the GPU used and the time taken, then remind the owner: **Runtime > Disconnect and
  delete runtime**.
- **Mirror locally:** copy results to `D:\video-studio-out\colab\round4\<area>\<model>\`.

## 2. Audio: every audio test runs on audio.cpp

The engine is audio.cpp: `github.com/0xShug0/audio.cpp`, Apache-2.0, a ggml-based C++ engine. It is not a llama.cpp
fork; llama.cpp GGUF files are not automatically compatible. Model packages come from
`huggingface.co/audio-cpp/audio.cpp-gguf`.

Build it once per session with CUDA for the T4:
`scripts/build_linux.sh --deployment-build --backend cuda --cuda-arch "75" --target audiocpp_cli`. The value `75` is
expected for Turing but not confirmed, so check it. Copy the built binary to Drive, so later sessions can skip the
build.

**One test script for every speech model**, so they compare fairly:
1. Neutral narration: the e01-01 voice-over text (`scripts/ep01.md`, scene e01-01).
2. Excited: "We found it. Quokka, right there on page four hundred and twelve!"
3. Quiet and sad, or whispered: "The page was gone. Someone had torn it out."
4. Laughing aside: "And that, believe it or not, is the whole trick."
5. Expressed through each model's own control: a tag, an instruct line or a slider (syntax in ROUND4-AUDIO-CHECK.md
   section 7).

Voice cloning: use only built-in voices, or a sample the owner records and supplies with consent. Never imitate an
identifiable person's voice without that person's prior consent (the Fish licence says so explicitly). Baseline for
comparison: Kokoro `am_michael`, the current narrator.

### 2a. Speech models

| Model | Emotion control | Licence | Note |
|---|---|---|---|
| Chatterbox (0.5B) | `exaggeration` slider | MIT | Upstream watermarks outputs (Perth) |
| Chatterbox Turbo | tags such as `[laugh]` | MIT | English only, no cloning |
| Qwen3-TTS 0.6B and 1.7B | `--instruct` (CustomVoice); `--task vdes` (VoiceDesign) | Apache-2.0 | Also the Base model for cloning |
| CosyVoice3 | `instruct` text | Apache-2.0 | |
| FireRedTTS3 | `instruct` templates | Apache-2.0 | |
| VoxCPM2 | bracketed voice description | Apache-2.0 | |
| Maya1 | `<laugh> <whisper> <sigh> <gasp>` | Apache-2.0 + MIT | English |
| MOSS-VoiceGenerator | emotion in `instruct` | Apache-2.0 | voice design only |
| IndexTTS2 / 2.5 | emotion audio, emotion vector, emotion text | bilibili licence: below RMB 1 billion revenue; outputs must not be used to improve other commercial AI models | Strongest emotion control |
| Fish Audio Drama 3 | expressive tags | Fish Community License: below USD 500k revenue, no hosted service, consent for voice imitation | See 2b |
| DramaBox | none noted | LTX-2 licence: below USD 10M, machine-generated disclosure | |

### 2b. Fish Audio Drama 3 on the T4 (estimated, untested)

- Files: `Jmica/Drama-3-GGUF`, `drama-3-backbone-8bit-experts-Q3_K_S.gguf` (18.93 GiB). The model has 40 expert layers.
- Flags:
  `--session-option moe_cpu_expert_layers=24 --session-option moe_cpu_expert_mmap=true --session-option fish_drama3.context_length=2048`.
  This should take about 11.5 GiB of VRAM and 7.2 GiB of RAM.
- If it runs out of VRAM, raise `moe_cpu_expert_layers` by 4. If RAM runs out, switch to `...-Q2_K.gguf` with 20.
- Last resort: `moe_disk_experts=true`, `moe_expert_cache_size=8`, `moe_cpu_expert_layers=0` (slow).
- Record speed. None is published, and 16 GB cards are untested upstream.

### 2c. Music and sound effects

The same brief for every model:
1. A 60 s calm instrumental bed for an explainer video (piano and soft pads, 80 BPM).
2. A 30 s song with lyrics (lyric-capable models only). The lyrics are the owner's own or written by us.
3. Five sound effects, on the SFX models only: page turn, whoosh, soft click, chime, low impact.

| Model | Licence | Note |
|---|---|---|
| ACE-Step 1.5 turbo | MIT | q8 5.76 GiB, `--task-route text2music` |
| HeartMuLa | Apache-2.0 | q8 7.13 GiB, tags plus lyrics |
| MiniMax Music 3 | Community licence: UI credit, written authorisation above USD 20M, machine-generated disclosure, territory exclusions (EU, UK, South Korea, USA) | |
| ACE Music v1 Flash | Community licence: visible attribution, revenue and service conditions | Not the same model as ACE-Step |
| YingMusic Singer Plus | CC-BY-4.0 + Stability AI Community License | singing |
| Stable Audio 3 Small | already approved: below USD 1M revenue, "Powered by Stability AI" | baseline, `stable_audio` family |
| MiDashengLM-Gen, MOSS SoundEffect v2 | Apache-2.0 | SFX, lower priority |

## 3. Images: ComfyUI, driven from cells

Install ComfyUI in the runtime and start it headless on `127.0.0.1`. Queue each workflow through `/prompt` in API
format, and download the results through `/view`. Use fp16 or low-VRAM settings: the T4 has no fast bf16 and no FP8.
Where a file is bf16 or fp8, it is upcast.

**Two workflows per model, the same for every model:**
1. **Text to image** at 1024x1024 (768x768 if memory is tight). Prompt: "A worn red hardback dictionary lying open on
   an oak desk, warm desk-lamp light from the left, soft shadows, shallow depth of field, cinematic still, 16:9
   framing." Fixed seed 123.
2. **Image to image.** Input: a frame of our high-poly e01-01 Godot render (`D:\video-studio-out\round3\`), uploaded
   to Drive. Goal: turn the low-cost 3D render into a polished frame while keeping its layout. Denoise 0.45 and 0.65.
   Where a model has an Edit variant, use it; otherwise use its native img2img.

| Model | Licence | Files and settings (from the checks; confirm on the Files tab) |
|---|---|---|
| Z-Image-Turbo | Apache-2.0 | Comfy-Org/z_image_turbo: `z_image_turbo_bf16`, `qwen_3_4b`, `ae`. Template `image_z_image_turbo`; 8 steps, `res_multistep`, `simple` |
| FLUX.2 klein 4B (distilled) and 4B Base | Apache-2.0 | `flux-2-klein-4b-fp8` or `flux-2-klein-base-4b-fp8`, `qwen_3_4b`, `flux2-vae`. Distilled 4 steps; Base 50 steps; `euler` + `Flux2Scheduler` |
| Mage-Flow-4B-Turbo (+ Edit) | MIT | Comfy-Org/Mage-Flow: try `mage_flow_turbo_bf16` first (int8 convrot has no documented Turing support), `qwen3vl_4b_bf16`, `mage_flow_vae_bf16`. 4 steps, `euler` + `simple`, CFG 1.0 |
| Krea 2 Turbo | Krea 2 Community License: below USD 1M revenue, content filter required, "Krea" attribution and notice | 12B, about 24 GB in bf16: needs a quantised file (GGUF or similar; find one). 8 steps, CFG 0 |
| Ming-Image-0.2-Design | MIT | `ming_image_0.2_design_int8_convrot` (6.2 GB) or bf16 (12.3 GB). The text encoder (12.8 GB w4a8) is about the size of the 12.7 GB RAM, so it may not load; record what happens. 12 steps, CFG 1.0 |

The owner picks the winner from a side-by-side contact sheet (same prompt, same input). Score each on:
- prompt adherence;
- text and detail;
- how well the image-to-image result keeps the layout;
- speed and memory.

## 4. Video: ComfyUI (and audio.cpp for MiniMax H3)

Common tests: text to video, plus image to video from the same e01-01 frame. 5 s or 49 frames, fixed seed, 768x512 to
start.

| Model | Licence | Plan |
|---|---|---|
| Wan 2.2 TI2V-5B | Apache-2.0 (approved) | COLAB-PLAN T5: 720p 5 s with CPU offload; 15 to 25 min per clip expected |
| LTX-Video 2B 0.9.8 distilled | LTXV Open Weights: below USD 10M revenue | First probe: 768x512, 8 steps, 49 frames |
| LTX-2.x (2 / 2.3 / 2.5) | LTX-2.x Community License: below USD 10M | Q4 GGUF from Kijai/LTXV2_comfy with ComfyUI-GGUF and ComfyUI-KJNodes. Quality reports are mixed |
| MiniMax H3 + pi-H3 adapter (stretch) | MiniMax H3 Community License: below USD 20M, "MiniMax H3" shown in the product UI, not for use in the EU, UK, South Korea or USA. pi-H3 is a derivative under the same licence | (a) ComfyUI + ComfyUI-piFlow (Apache-2.0) with the smallest set: w6a8 transformer 15.98 GB, nvfp4 text encoder 15.69 GB, int8 video VAE 2.81 GB, audio VAE 0.61 GB, 2- or 4-step adapter. About 37 GB in all, so dynamic VRAM streams from disk; the w6a8 and nvfp4 kernels may not run on Turing. (b) audio.cpp `minimax_h3`: `dit.gguf` 14.44 GiB + `text_encoder_q4_k.gguf` 14.22 GiB + `video_vae.gguf`, CUDA, no pi-H3 adapter. Expect failure or many minutes per clip; record exactly how it fails. It makes video WITH synchronised audio |

## 5. Sessions (free-tier GPU time is limited, so each session is about 1.5 to 2 h)

| Session | Contents |
|---|---|
| S1 | T0 runtime check; build audio.cpp (CUDA) and save it to Drive; Chatterbox, Chatterbox Turbo, Qwen3-TTS 0.6B and 1.7B, Maya1 |
| S2 | CosyVoice3, FireRedTTS3, VoxCPM2, MOSS-VoiceGenerator, IndexTTS2 |
| S3 | Fish Drama 3 (Q3_K_S, then Q2_K if needed), DramaBox |
| S4 | Music and SFX: ACE-Step 1.5, HeartMuLa, MiniMax Music 3, ACE Music v1 Flash, YingMusic Singer Plus, Stable Audio 3 Small, the two SFX models |
| S5 | ComfyUI install (save to Drive); images: Z-Image-Turbo, FLUX.2 klein 4B and Base, Mage-Flow Turbo and Edit |
| S6 | Images: Krea 2 Turbo, Ming-Image-0.2-Design |
| S7 | Video: Wan 2.2 TI2V-5B, LTX-Video 2B distilled |
| S8 | Video: LTX-2.x Q4 GGUF; stretch: MiniMax H3 + pi-H3 (a), then audio.cpp H3 (b) |

## 6. Conditions that apply before any output ships

- Revenue caps:
  - Fish Drama 3: USD 500k;
  - Krea 2 Turbo: USD 1M;
  - Stable Audio: USD 1M;
  - LTX and DramaBox: USD 10M;
  - MiniMax H3 and MiniMax Music 3: USD 20M;
  - IndexTTS2: RMB 1 billion.
- Credits:
  - "Powered by Stability AI";
  - "MiniMax H3" in the product UI;
  - Krea attribution and notice;
  - ACE Music attribution;
  - machine-generated disclosure for LTX-2 and MiniMax outputs.
- Content filter: required for Krea 2.
- Territory: MiniMax licences exclude the EU, the UK, South Korea and the USA.
- Voice consent: required by Fish Drama 3, and by our own rule for every cloning model.
- IndexTTS2 outputs must not be used to train or improve other commercial AI models.
- For anything that ships in the LMS repo: SPEC D-87(b) and D-95 still need the owner's written confirmation for each
  new generator.

## 7. Deliverables

- `D:\video-studio-out\colab\round4\index.html`, a comparison page:
  - audio players grouped by test line and model;
  - image contact sheets per workflow;
  - video clips;
  - each with its time, VRAM and licence.
- A results table appended to this file: model, works on T4 (yes / with settings / no), speed, peak VRAM and RAM,
  quality notes, and a recommended pick per area.
- A guide for each winning model and for the audio.cpp Colab build, in the house guide style. Use real notebook
  screenshots, not the ComfyUI page.

## 8. Results

### S1 (2026-12-16, Tesla T4 15360 MiB, driver 580.82.07, CUDA 13.0, 12 GB RAM, 2 vCPUs, 113 GB disk)

Changes from the plan, and why:
- **Engine.** The CUDA source build (`--model-set custom` with the round-4 families) was stopped at 22% after 24.4 min. On 2 vCPUs it would have taken over 2 h, and the GPU sat idle meanwhile. Instead the tests used upstream's Colab prebuilt `audio-v0.9.8-mr3-acemusic-bin-ubuntu-x64-cuda12.8-colab.tar.gz` (SHA-256 checked against the release digest). It ships `audiocpp_server` only, so it was driven over HTTP on `127.0.0.1:8090` with `--no-ui`. The upstream Colab notebook starts a cloudflared tunnel and a web UI; that part was not used. The image ships CUDA 13, so the CUDA 12 runtime libraries came from NVIDIA pip wheels (`nvidia-cublas-cu12`, `-cuda-runtime-cu12`, `-cufft-cu12`, `-curand-cu12`, `-cuda-nvrtc-cu12`) into `/content/cuda12-libs`. Kokoro also needs `apt-get install espeak-ng libespeak-ng1`.
- **Saved for later sessions:** `MyDrive/video-lab/round4/engine/` holds the prebuilt tarball (227 MB) and `cuda12-libs.tar.gz` (938 MB).
- **Clone reference.** Chatterbox (0.5B) and Qwen3-TTS Base clone only. The owner chose a 7.15 s Kokoro `am_michael` clip as the reference (synthetic voice, no real person). Text: "Some words are easy to find. Others hide in the middle of a thick book, and you have to know where to look."
- **Qwen3-TTS 0.6B:** only the Base (clone) GGUF is in `audio-cpp/audio.cpp-gguf`; CustomVoice and VoiceDesign were tested at 1.7B.

Line 1 is the 28.9 s e01-01 narration. RTF is wall time divided by audio length, with the model already loaded (a warm-up request ran first). Peak VRAM and RAM are maxima over all lines. All weights are q8_0.

| Model | Works on T4 | Line 1 audio | Line 1 wall | RTF | Peak VRAM | Peak RAM | Emotion control used (line 5) |
|---|---|---|---|---|---|---|---|
| Kokoro am_michael (baseline) | yes | 24.9 s | 3.2 s | 0.13 | 2.3 GB | 2.8 GB | none |
| Chatterbox Turbo | yes | 21.2 s | 14.0 s | 0.66 | 2.2 GB | 4.8 GB | `[gasp]` `[sigh]` `[chuckle]` `[laugh]` |
| Chatterbox 0.5B (clone) | yes | 24.2 s | 17.0 s | 0.70 | 2.7 GB | 3.0 GB | `exaggeration` 0.3 / 0.7 / 0.8, `guidance_scale` 0.3 |
| Qwen3-TTS 0.6B Base (clone) | yes | 20.8 s | 9.5 s | 0.46 | 3.7 GB | 3.7 GB | none (Base has no instruct) |
| Qwen3-TTS 1.7B Base (clone) | yes | 21.6 s | 9.5 s | 0.44 | 4.5 GB | 3.7 GB | none (Base has no instruct) |
| Qwen3-TTS 1.7B CustomVoice (ryan) | yes | 25.7 s | 11.6 s | 0.45 | 4.5 GB | 3.1 GB | `instruct` text |
| Qwen3-TTS 1.7B VoiceDesign | yes | 24.4 s | 9.4 s | 0.39 | 4.5 GB | 3.2 GB | `instruct` voice + emotion description |
| Maya1 | yes, slow | 25.4 s | 72.5 s | 2.85 | 5.5 GB | 3.0 GB | `<gasp>` `<whisper>` `<sigh>` `<laugh>` |

Quality is not scored yet: the owner listens first. Audio, per-line `metrics.json` and `s1_summary.json` are in `MyDrive/video-lab/round4/speech/`, and all of it is zipped in `MyDrive/video-lab/round4/round4_s1_speech.zip` (13 MB). The local mirror `D:\video-studio-out\colab\round4\speech\` is still to do: this PC has no Drive sync.

### S2 (2026-12-16, same runtime and engine as S1)

All 7 runs passed on every line. The clone reference and measuring method are the same as in S1. All weights are q8_0, except MOSS-VoiceGenerator, whose only package is bf16 with an f16 codec (5.6 GB).

| Model | Works on T4 | Line 1 audio | Line 1 wall | RTF | Peak VRAM | Peak RAM | Emotion control used (line 5) |
|---|---|---|---|---|---|---|---|
| CosyVoice3 (clone, `zero_shot`) | yes | 23.7 s | 6.2 s | 0.26 | 2.6 GB | 3.3 GB | `template_name=instruct` + `instruct` text |
| FireRedTTS3 Instruct (clone, `instruct_tts`) | yes | 21.1 s | 16.7 s | 0.79 | 4.8 GB | 2.7 GB | none in this template |
| FireRedTTS3 Instruct (`--task vdes`, `voice_design`) | yes | 21.4 s | 17.7 s | 0.83 | 4.6 GB | 2.9 GB | voice + emotion in `instruct` |
| VoxCPM2 (ultimate clone) | yes | 19.4 s | 8.2 s | 0.42 | 4.8 GB | 2.4 GB | `(style)` prefix in text; also voice design with no reference (29.9 s in 12.4 s) |
| MOSS-VoiceGenerator | yes | 20.6 s | 8.4 s | 0.41 | 7.8 GB | 2.5 GB | voice + emotion in `instruct` |
| IndexTTS2 (clone) | yes | 21.5 s | 22.8 s | 1.06 | 6.1 GB | 2.8 GB | `use_emotion_text`, `emotion_text`, `emotion_alpha=0.6` |
| IndexTTS2.5 (clone) | yes | 21.5 s | 15.6 s | 0.72 | 5.5 GB | 2.8 GB | same as IndexTTS2 |

Notes:
- FireRedTTS3 defaults to `language=Chinese`; English needs `language=English` in every request.
- Voice design and clone voices pace the same text differently: VoxCPM2 produced 19.4 s cloned and 29.9 s designed.

S1 and S2 audio is zipped in `MyDrive/video-lab/round4/round4_s1_s2_speech.zip` (26 MB), which replaces the S1-only zip.

### S3 (2026-12-16, same runtime and engine)

| Model | Works on T4 | Line 1 audio | Line 1 wall | RTF | Peak VRAM | Peak RAM | Emotion control used (line 5) |
|---|---|---|---|---|---|---|---|
| Fish Drama 3 Q3_K_S (clone) | yes, very slow | 30.2 s | 409 s | 13.5 (short lines 14–18) | 12.9 GB | 3.2 GB | `[laughs]` `[sighs]` event tags |
| DramaBox q8_0 | **no** | – | – | – | 14.8 GB, then out of memory | – | – |

- **Drama 3.** The plan's flags worked unchanged: `moe_cpu_expert_layers=24`, `moe_cpu_expert_mmap=true` and `fish_drama3.context_length=2048`. VRAM landed at the predicted 11.5–12 GB. Loading took about 7 min; the first attempt hit my 120 s server start-up limit, which is now 15 min. Generation is CPU-bound: the GPU sat at 0–3%, the 2 vCPUs at 110% with about 20% iowait. The CPU expert layers are larger than the free page cache, so they are re-read from disk. Q2_K was not tried, because RAM was never the limit. A runtime with more CPU (Colab Pro) would be the way to speed it up.
- **DramaBox.** Its Gemma text decoder alone takes 12.8 GB of VRAM. The prompt connector and audio VAE then fail to allocate, even with `dramabox.mem_saver=true`. There is no per-component CPU placement option, and only the q8_0 package (17.64 GiB) is published. The server logs are saved beside the audio on Drive.

S1–S3 audio and logs are zipped in `MyDrive/video-lab/round4/round4_s1_s3_speech.zip` (30 MB), which replaces the earlier zips.

### S4 (2026-12-16, same runtime and engine): music and sound effects

All 8 planned models ran, plus YingMusic. Requests went to `POST /v1/tasks/run`. Wall time is per request, with the model warmed up, except YingMusic and the ACE-Step extract step (first request, so model load is included). The lyrics are our own; they are in the request records on Drive.

| Model | Works on T4 | 60 s calm bed | 30 s song with lyrics | 5 SFX (3 s each) | Peak VRAM | Peak RAM |
|---|---|---|---|---|---|---|
| Stable Audio 3 Small Music (q8_0) | yes | 3.3 s | n/a (instrumental only) | – | 1.4 GB | 2.9 GB |
| Stable Audio 3 Small SFX (q8_0) | yes | – | – | about 1.1 s each | 1.3 GB | 3.5 GB |
| ACE-Step 1.5 turbo (q8_0) | yes | 19.2 s | 10.7 s | – | 9.0 GB | 3.5 GB |
| HeartMuLa (q8_0) | yes | 66.4 s | 36.3 s | – | 8.2 GB | 2.5 GB |
| ACE Music v1 Flash (q8_0) | yes | 96.3 s | 41.4 s | – | 9.1 GB | 2.7 GB |
| MiniMax Music 3 (q4_0) | yes, slow | 250.7 s, but only **34.2 s** of audio | 219.7 s | – | 6.8 GB | 3.5 GB |
| MiDashengLM-Gen (q8_0) | yes | – | – | about 2.1 s each | 3.7 GB | 2.3 GB |
| MOSS SoundEffect v2 (q8_0) | yes, very slow | – | – | about 150 s each | 5.5 GB | 2.6 GB |
| YingMusic Singer Plus (q8_0) | yes | – | 21.8 s (lyric edit) | – | 3.1 GB | 2.4 GB |

Notes:
- **Option names.** Every family takes `duration_sec`. ACE-Step: `route=text2music`, `lyrics`, `bpm`; instrumental is `lyrics="[Instrumental]"`. HeartMuLa: `tags` + `lyrics`. MiniMax Music 3: `lyrics` (required) and `num_inference_steps=30`. MiDashengLM: `<|caption|> … <|sfx|> …` text with `guidance_scale=2.0`, `stop_threshold=0.5`, `min_stop_step=5`.
- **MiniMax Music 3:** `duration_sec` is a frame budget, not a fixed length; the 60 s instrumental request returned 34.2 s.
- **MOSS SoundEffect v2:** its default is `num_steps=100`, at about 1.5 s per step with the GPU at 100%. Fewer steps was not tested.
- **YingMusic** needs isolated vocals for the melody and a reference voice with its transcript. To keep every voice synthetic, ACE-Step's `extract` route (`track_name=vocals`) took the vocals from our own ACE-Step song (30 s in 39.3 s, 13.3 GB VRAM). Those vocals served as both melody and reference, and the model sang new lyrics written by us.
- **Licences:** MiniMax Music 3 output cannot ship in the EU, UK, South Korea or USA, and Stable Audio needs "Powered by Stability AI" (section 6).

Audio, per-request `metrics.json` and `s4_summary.json` are in `MyDrive/video-lab/round4/music/`, zipped in `MyDrive/video-lab/round4/round4_s4_music.zip` (77 MB).

### S5 (2026-12-16, same runtime): images through ComfyUI

ComfyUI was installed headless from a cell (192 s) and driven only through its HTTP API on `127.0.0.1:8188` (`/prompt`, `/history`, `/view`) with API-format graphs. Its browser UI was never opened. Graphs follow the official ComfyUI templates (`comfyui_workflow_templates_json`), with bf16 weights from the Comfy-Org Hugging Face repos. The API (paid) nodes in the node list were not used.

Tests: text to image at 1024x1024 with the section 4 prompt and seed 123; image to image on frame 299 of the high-poly e01-01 plate, scaled to 1344x768, at denoise 0.45 and 0.65; and an edit run where the model has an edit mode. All 17 runs worked. Wall time is per request; "cold" includes loading the model from disk.

| Model | Settings | T2I cold | T2I warm | I2I 0.45 | I2I 0.65 | Edit | Peak VRAM | Peak RAM |
|---|---|---|---|---|---|---|---|---|
| Z-Image-Turbo (bf16) | 8 steps, res_multistep, cfg 1, shift 3 | 307 s | 44.8 s | 118 s (reload) | 44.7 s | – | 14.9 GB | 10.7 GB |
| FLUX.2 klein 4B distilled (bf16) | 4 steps, euler + Flux2Scheduler, cfg 1 | 214 s | 17.5 s | 47 s | 10.4 s | 57 s | 14.8 GB | 10.7 GB |
| FLUX.2 klein 4B Base (bf16) | 20 steps, cfg 5 (template) | 208 s | – | 84 s | 69 s | 288 s | 14.7 GB | 10.6 GB |
| Mage-Flow Turbo (bf16) | 4 steps, euler simple, cfg 1 | 90 s | – | 37 s | 21.7 s | – | 14.6 GB | 10.6 GB |
| Mage-Flow Edit Turbo (bf16) | 4 steps, euler simple, cfg 1 | – | – | – | – | 127 s (cold) | 14.3 GB | 10.6 GB |

Notes:
- **Memory.** Every model filled the T4: ComfyUI's dynamic VRAM loading staged the weights and offloaded the rest to system RAM, so peak VRAM sits near 14.5 GB for all of them. This measures how full the card was, not the minimum each model needs. fp8 or int8 weights would load faster and leave headroom.
- **Steps.** FLUX.2 klein Base used the official template's 20 steps at CFG 5, not 50, to fit the runtime.
- **Image to image.** Z-Image and Mage-Flow Turbo used KSampler `denoise`. FLUX.2 klein used `SplitSigmasDenoise` on the `Flux2Scheduler` sigmas. Edit runs feed the frame as a reference: `ReferenceLatent` for FLUX.2 klein, and `images.image_1` of `TextEncodeMageFlowEdit` for Mage-Flow Edit Turbo.
- **Prompts.** I2I: "Polished cinematic film still of the same scene: a red hardback dictionary lying open on a wooden desk, a blue desk lamp, a stack of books and a mug, a wooden artist's mannequin on the right. Realistic materials, warm soft lighting, gentle shadows, shallow depth of field. Keep the layout and camera angle." Edit: "Turn this 3D render into a polished, photorealistic cinematic film still with realistic materials, warm soft lighting and gentle shadows. Keep the layout, the camera angle and every object in place."
- **Quality** (prompt adherence, text and detail, layout kept) is not yet judged: review `contact_sheet.jpg`.

Images, per-run `metrics.json`, `contact_sheet.jpg` and `s5_summary.json` are in `MyDrive/video-lab/round4/images/`, zipped with the S6 images and the input frame in `MyDrive/video-lab/round4/round4_s5_s6_images.zip` (22 MB). Runtime files (input frame, all logs, the reference clip and `comfyui_code.tar.gz`, ComfyUI without models) are in `MyDrive/video-lab/round4/runtime-files/`.

### S6 (2026-12-16, same runtime): images, Krea 2 Turbo and Ming-Image 0.2 Design

Same ComfyUI, prompts, seed and input frame as S5. Graphs follow the official templates (`image_krea2_turbo_t2i`, `image_ming_image_01_design_image_edit`). All 5 runs worked.

| Model | Files | Settings | T2I cold | I2I 0.45 | I2I 0.65 | Edit | Peak VRAM | Peak RAM |
|---|---|---|---|---|---|---|---|---|
| Krea 2 Turbo (12B) | Comfy-Org/Krea-2: `krea2_turbo_fp8_scaled` (13.1 GB, upcast on the T4), `qwen3vl_4b_fp8_scaled`, `qwen_image_vae` | 8 steps, euler simple, cfg 1 with a zeroed negative | 179 s | 84 s | 62 s | – | 14.6 GB | 10.6 GB |
| Ming-Image 0.2 Design | Comfy-Org/Ming-Image: `ming_image_0.2_design_int8_convrot` (6.2 GB), `ming_image_0.2_ling_mini_2.0_int8_convrot` (19.5 GB), `ming_image_vae_bf16` | 12 steps, `SamplerLCM` (1.02, 1, 0), `ModelSamplingFlux` 1.15 / 0.5, `BasicGuider` | 152 s | – | – | 170 s | 14.1 GB | 10.6 GB |

Notes:
- **Krea 2 Turbo** needed no GGUF: the fp8_scaled file loaded through ComfyUI's dynamic VRAM loading. The template's CFG is 1 with `ConditioningZeroOut`, not CFG 0. The licence needs a content filter and Krea attribution before any output ships (section 6).
- **Ming-Image** loaded although its int8 text encoder (19.5 GB) is larger than the 12.7 GB of RAM; ComfyUI streamed it. The int8_convrot files ran on Turing. The template's optional `ModelAttentionBackend` node was left out. Image to image used the Edit path (`TextEncodeMingImageEdit` with `images.image_1`), as the model has no separate img2img mode.
- **Quality** is not yet judged: review `contact_sheet.jpg`, which now holds all 7 image models.

Images and `s6_summary.json` are in `MyDrive/video-lab/round4/images/` and `MyDrive/video-lab/round4/`, zipped in `round4_s5_s6_images.zip` (22 MB).

### S7 (2026-12-17, new route): video, plus 3D added by the owner

**Route.** This session used Google's Colab API MCP server (`colab-api`, see `guides/colab-api-mcp.md`) instead of colab-mcp: a free-tier T4 runtime created through the API (us-central1, 12 GB RAM, 2 vCPUs), code run in kernel sessions, and files moved over the runtime's HTTP file API. There is no Drive mount on this route: results were downloaded straight to `D:\video-studio-out\colab\round4\` (`video\`, `3d\`). Free-tier eligibility through the API: T4 standard, CPU standard and TPU v5e-1 only.

Video tests use the official templates (`ltxv_text_to_video`, `ltxv_image_to_video`, `video_wan2_2_5B_ti2v`), 768x512, 121 frames (5 s at 24 fps), seed 123. T2V prompt: "Slow cinematic push-in on a worn red hardback dictionary lying open on an oak desk, warm desk-lamp light from the left, a page gently lifts and settles, dust motes drift in the lamp light, shallow depth of field, steady camera." I2V used frame 299 of the e01-01 plate with a matching push-in prompt.

| Model | Files | Settings | T2V | I2V | Peak VRAM | Peak RAM |
|---|---|---|---|---|---|---|
| LTX-Video 2B 0.9.8 distilled | `ltxv-2b-0.9.8-distilled` (6.3 GB), `t5xxl_fp8_e4m3fn_scaled` | 8 steps, cfg 1, `LTXVScheduler` | 97 s (49-frame cold probe 72 s) | 118 s | 14.9 GB | 11.0 GB |
| Wan 2.2 TI2V-5B | `wan2.2_ti2v_5B_fp16` (10 GB), `umt5_xxl_fp8_e4m3fn_scaled`, `wan2.2_vae` | 20 steps, uni_pc, cfg 5, shift 8 | 732 s (cold) | 682 s | 14.8 GB | 11.5 GB |

Notes:
- Wan 2.2 5B runs about 26 to 27 s per step on the T4, so a 5 s clip at 768x512 takes about 11 to 12 minutes. LTX 2B distilled is about 6 times faster.
- Quality is not yet judged: the clips are in `D:\video-studio-out\colab\round4\video\`.
- **Lesson:** a kernel interrupt (from a dropped API stream) also stopped ComfyUI, because it ran in the kernel's process group. Start ComfyUI with `start_new_session=True`, run each job in a background thread inside the kernel, and poll it with short calls.
- **Lesson:** the free runtime was reclaimed after roughly 1.5 to 2 hours with no warning, and everything on it was lost. Download each result as soon as it exists.

**3D: DUST (Sandflow), added by the owner as a test-only exception.** The node code (`Sandflow-ai/comfyui-dust`, Apache-2.0) is fine, but the weights are **CC BY-NC 4.0 (non-commercial)**: no DUST output may ship. Model `dust-research-v1-4b_int8_convrot` (4.6 GB, `Sandflow/dust-research-v1-comfyui`), loaded with Load CLIP; it writes a `sand3d` program that a Blender-based executor turns into a GLB. Settings from the shipped API workflows: temperature 0, `form=parts`, `max_tokens` 32768, Sand3D Execute defaults.

| Test | Wall | Output tokens | Faces | Result (Blender preview) |
|---|---|---|---|---|
| Image: sample teapot (cold, includes executor setup) | 130 s | 1154 | 35,428 | clean teapot |
| Image: lamp cropped from the e01-01 plate | 60 s | 1021 | 8,720 | close match: blue shade, curved arm, round base |
| Image: mug crop | 44 s | 755 | 6,228 | good mug, but also modelled the pen holder and a piece of desk |
| Text: "A worn red hardback dictionary lying open …" | 74 s | 1253 | 40,770 | red book on a board, closed or flat, not open |
| Text: "A wooden writing desk with one drawer …" | 34 s | 559 | 88 | correct desk with a working drawer, very low poly |

Peak VRAM 9.5 GB, peak RAM 7.9 to 9.7 GB, well inside the T4 even though the README asks for 32 GB of RAM. GLBs and previews (`tools/glb_preview.py`) are in `D:\video-studio-out\colab\round4\3d\dust-research-v1-4b-int8\`.

**Not run (runtime reclaimed first):**
- DUST on the owner's presenter and classroom pictures (`presenter-classroom.zip`, `ref/`), plus a desk crop of the classroom.
- Ideogram 4.6 (test-only exception as well: licence "ideogram-4-6-non-commercial"; gated repo `ideogram-ai/Ideogram-4.6-dev-Comfy`, access granted to the owner's Hugging Face account on 2026-12-17). Planned graph: template `image_ideogram_4_6_text_to_image` / `_image_edit`, `ideogram_4.6_int8_convrot` + `qwen3vl_8b_int8_convrot` (type `ideogram4`) + `flux2-vae`, 12 steps, `Ideogram4Scheduler` (mu 1.25, std 2.25, alpha 0.25), edit through `ReferenceMultiLatent`, no magic-prompt LoRA.

## 9. Conclusion (2026-12-17): round 4 closed by the owner

Round 4 ran S1 to S7 on free Colab T4s: S1 to S6 through colab-mcp, S7 through the Colab API server. S8 (LTX-2.x GGUF and MiniMax H3) was not run. After S7 the free runtime was reclaimed and no new T4 could be had, either from free Colab ("Precondition check failed") or from Compute Engine (no T4 capacity in any zone tried, across Mumbai, us-central1, us-east1, asia-northeast1 and asia-southeast1). The owner then closed the round. No GCP machine or disk is left running.

**Not run:**
- S7 leftovers: DUST on the owner's presenter and classroom pictures, and Ideogram 4.6 (test-only, non-commercial; Hugging Face access is already granted).
- S8 in full.

### Provisional picks per area

These picks rest on "works on a free T4" plus speed. The owner has not yet judged quality: listen to the audio, and view the contact sheet and the clips. Check each pick's licence conditions in section 6 before anything ships.

| Area | Pick | Why | Runner-up |
|---|---|---|---|
| Narration (built-in voice) | Kokoro | RTF 0.13, 2.3 GB VRAM, built-in voices | Qwen3-TTS 1.7B CustomVoice (RTF 0.45) |
| Voice from a reference clip | CosyVoice3 | RTF 0.26 | VoxCPM2 (0.42), MOSS-VoiceGenerator (0.41) |
| Expressive or drama speech | none yet | Drama 3 runs but is CPU-bound (RTF 13.5); DramaBox does not fit the T4 | IndexTTS2.5 (RTF 0.72) |
| Music bed | ACE-Step 1.5 turbo | 60 s bed in 19 s, songs with lyrics in 11 s | Stable Audio 3 Small Music (3.3 s, instrumental only, "Powered by Stability AI") |
| Sound effects | Stable Audio 3 Small SFX | about 1.1 s each | MiDashengLM-Gen (about 2.1 s) |
| Images (text and render polish) | FLUX.2 klein 4B distilled | 17.5 s warm T2I, 10 to 57 s for I2I and edit, Apache-2.0 | Z-Image-Turbo (44.8 s warm), Mage-Flow Turbo |
| Video | LTX-Video 2B 0.9.8 distilled | 5 s clip in 97 to 118 s | Wan 2.2 TI2V-5B (Apache-2.0, about 11 to 12 min per clip) |
| 3D props from a picture or text | DUST 4B int8, **test only** | good props in 34 to 130 s; weights CC BY-NC 4.0, so nothing can ship | none tested |

Not recommended for shipping:
- MiniMax Music 3 (territory exclusions, and it returned 34 s for a 60 s request);
- Krea 2 Turbo (USD 1M cap, content filter and attribution required);
- DUST and Ideogram 4.6 (non-commercial).

### Where everything is

Everything is in one place: `D:\video-studio-out\colab\round4\`. It holds the Drive copy, downloaded and merged on 2026-12-17, plus the S7 downloads.

| Folder or file | Contents |
|---|---|
| `speech\`, `music\`, `images\` | S1 to S6 outputs and per-run `metrics.json` |
| `images\contact_sheet.jpg` | All 7 image models side by side |
| `video\` | S7 LTX and Wan clips |
| `3d\` | S7 DUST GLBs and previews |
| `input\` | The e01-01 frame |
| `engine\` | The audio.cpp server and the CUDA 12 libraries for Colab |
| `runtime-files\` | Logs, the reference clip and `comfyui_code.tar.gz` |
| `round4_*.zip`, `s5_summary.json`, `s6_summary.json`, `timings.jsonl` | The session zips, summaries and the Drive timings log |

Also:
- The same S1 to S6 files stay on Drive in `MyDrive/video-lab/round4/`.
- Timings are in `catalogue/timings.jsonl` (labels `colab-r4-*`).
- The guide for the Colab API route is `guides/colab-api-mcp.md`.

### Open items for the owner

1. ~~Download the Drive zips.~~ Done on 2026-12-17 and merged into `D:\video-studio-out\colab\round4\`.
2. Judge quality: speech and music by ear, images from the contact sheet, clips and GLBs by eye. Then confirm or change the picks above.
3. Still to build from section 8 of the plan: the `index.html` comparison page, and guides for the chosen models and the audio.cpp Colab setup.
4. If wanted later: rerun the S7 leftovers and S8 on a fresh free T4 or a GCP T4, whichever has capacity.

## 10. Owner's verdict (2026-12-17) and final picks

The owner listened to every speech and music output and reviewed the images and clips. That review replaces the provisional picks in section 9.

**What the owner heard, by model.** Speech models are listed with the emotions that came through; models not listed did not stand out.
- Full emotion range (excited, laugh, sad, sigh, whisper):
  - Fish Drama 3 Q3_K_S;
  - Maya1;
  - Qwen3-TTS 1.7B CustomVoice (ryan);
  - Qwen3-TTS 1.7B VoiceDesign.
- Partial range:
  - FireRedTTS3 VoiceDesign: excited, sad;
  - IndexTTS2: excited, sad;
  - IndexTTS2.5: excited, sad;
  - VoxCPM2: whisper, laugh;
  - Qwen3-TTS 1.7B Base: somber.
- MOSS-VoiceGenerator: sounds like an old microphone, with artifacts, and several emotions mixed in one line. It may not have followed the instructions.
- Music: ACE Music v1 Flash and ACE-Step 1.5 turbo both made usable background music and songs. Stable Audio 3 Small Music made usable background music.
- Sound effects, best first:
  1. MOSS SoundEffect v2: clear;
  2. Stable Audio 3 Small SFX: OK, about 80 to 90 % as good, not perfectly clear;
  3. MiDashengLM-Gen: muddy.
- Images:
  - Ming-Image 0.2 Design: the most creative, no artifacts;
  - FLUX.2 klein Base: creative, few artifacts;
  - Krea 2 Turbo: less creative, sticks closest to the source.
- Video: LTX-Video 2B distilled and Wan 2.2 TI2V-5B both failed.

**Final picks.** Quality comes from the owner's review; speed, memory and licence come from sections 2 and 8.

| Job | Pick | Why | Speed on a T4 | Licence | Backup |
|---|---|---|---|---|---|
| Narration with emotion | **Qwen3-TTS 1.7B CustomVoice** (built-in voice `ryan`) | full emotion range, fast | RTF 0.45, 4.5 GB | Apache-2.0 | Maya1: full range, but RTF 2.85 |
| A designed voice | **Qwen3-TTS 1.7B VoiceDesign** | full emotion range, voice described in text | RTF 0.39, 4.5 GB | Apache-2.0 | FireRedTTS3 VoiceDesign |
| Background music and songs | **ACE-Step 1.5 turbo** | owner: good for both; fastest | 60 s bed in 19 s, 30 s song in 11 s | MIT | Stable Audio 3 Small Music for quick beds (USD 1M cap, "Powered by Stability AI") |
| Sound effects | **MOSS SoundEffect v2** | owner: the only clear one | slow: about 150 s per effect at the default 100 steps | Apache-2.0 | Stable Audio 3 Small SFX (about 1 s each) for drafts |
| Images and render polish | **Ming-Image 0.2 Design** | owner: best, no artifacts | 152 s text to image, 170 s edit (int8) | MIT | FLUX.2 klein 4B Base (Apache-2.0) |
| Video | **none** | both models failed the owner's review | – | – | keep the Godot and Blender pipeline |

Not chosen:
- **Fish Drama 3:** full range, but CPU-bound (RTF 13.5) and capped at USD 500k revenue.
- **ACE Music v1 Flash:** as good as ACE-Step, but slower (96 s per bed) and needs visible attribution.
- **Krea 2 Turbo:** might suit faithful render polish, but has a USD 1M cap, a content filter and an attribution requirement.
- **Kokoro:** fast, but has no emotion control, so it gives way to Qwen3-TTS.

**Next steps that follow from the verdict:**
1. Try MOSS SoundEffect v2 with fewer `num_steps` (for example 25 or 50) to see whether it stays clear while getting faster.
2. AI video is off the table on a T4 for now. S8 (LTX-2.x Q4, MiniMax H3) is the only video work left, and only if a bigger GPU becomes available.
3. Write guides for the picks: Qwen3-TTS through audio.cpp, ACE-Step 1.5, MOSS SoundEffect v2 and Ming-Image 0.2 in ComfyUI. Done: `guides/round4-picks-colab.md`.

### Follow-up (2026-12-18)

- **MOSS at fewer steps: not run.** Free Colab refused a T4 runtime ("Precondition check failed", tier `SUBSCRIPTION_TIER_FREE`), so the 25 and 50 step test waits for the next free T4.
- **Bigger GPUs for video.**
  - Free Colab offers only T4 standard, CPU standard and TPU v5e-1. L4, A100, H100 and G4 are not eligible on the free tier.
  - On Compute Engine (`ignou-final-year`), the global `GPUS_ALL_REGIONS` quota is 1. The regional quota is 1 each for L4, T4, V100 and P100 in asia-south1, asia-southeast1, us-central1, us-east1, us-west1 and europe-west4, and 0 for A100 and A100 80GB.
  - So the biggest option is one L4 (24 GB). Quota does not guarantee capacity: on 2026-12-17 no T4 zone tried had capacity.

### Deferred test: pi-H3 (recorded 2026-12-18, not run; the owner chose to test it later)

**What it is.** pi-H3 (`huggingface.co/Lakonik/pi-H3`) is a 2-step and 4-step adapter for MiniMax H3. It makes video with synchronised sound. The recommended DWD adapters predict the frames directly, so the video skips the VAE decoder. Version 1.5 is current, and drifts less from the input image in image to video. The authors' speed figures (RTX 3090, INT8, Spark-Attn, warm runs):
- 864x480: 14.6 s for 5 s of video, 36.4 s for 10 s, 73.2 s for 15 s.
- 1344x768: 34.6 s for 5 s, 80.6 s for 10 s, 147.7 s for 15 s.

One outside report on an RTX 5070 Ti 16 GB found 46 to 48 s per 5 s clip, against 3:16 for plain H3 with 4 steps. It also saw colour drift on some shots.

**Licence: where it may run.**
- The adapters are Model Derivatives under the MiniMax H3 Community License. That licence excludes the EU, the UK, South Korea and the USA, for *using* the model as well as for distributing it.
- So it must not run on free Colab, whose runtimes were in `us-central1`, nor in any US region. Run it in `asia-south1` (Mumbai), which has L4s in zones a, b and c.
- Output may not ship to audiences in the excluded territories, as with MiniMax Music 3 (section 6).
- Not on the free T4 either: the files total about 42 GB, the Spark-H3 builds cover only SM86, SM89 and SM120 (the T4 is SM75), and the free runtime has 12.7 GB of RAM.

**Files** (from `ComfyUI-piFlow/docs/piH3.md`):

| File | Size | Into `ComfyUI/models/` |
|---|---|---|
| `Comfy-Org/MiniMax-H3` `diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors` | 21.0 GB | `diffusion_models/` |
| `Comfy-Org/MiniMax-H3` `text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` | 15.7 GB | `text_encoders/` |
| `Comfy-Org/MiniMax-H3` `vae/minimax_h3_video_vae_int8_convrot.safetensors` | 2.8 GB | `vae/` |
| `Lakonik/pi-H3` `pi_h3_1_5_2step_dwd_adapter_int8_convrot.safetensors` (and the `4step` one) | 2.2 GB each | `loras/` |

None of the repos is gated.

**Software.**
- ComfyUI 0.45.0 or newer. With ComfyUI 0.48 or newer, Spark-H3 must be 0.2.1 or newer.
- `custom_nodes/ComfyUI-piFlow` (Apache-2.0).
- The Spark-H3 release built for the GPU (`...-sm89-cu130.zip` for an L4), installed with `python ComfyUI-Spark-H3/install.py`. On ComfyUI 0.48 or newer, the built-in `Model Sparse Attention` node with `method=spark-attn` can replace it.
- Workflow `workflows/pi-H3-1_5-DWD-Spark-SM89.json`. Set `steps` on the `pi-H3 Adapter (2 or 4 steps)` node. `pi-Flow Scheduler` takes `max_raw_t` 1.0 and `final_step_size_scale` 0.5.
- Prompts in the official MiniMax H3 format (`integrated_multimodal_description`, `overall_soundscape`, `non_diegetic_music`): pi-H3 1.5 does worse with short prompts.
- Never use `--disable-dynamic-vram` on a 16 GB card: the outside report ran out of memory every time.

**Planned run** (needs the owner's go-ahead, because it spends GCP credits):
1. Machine: `g2-standard-16` (16 vCPUs, 64 GB RAM, one L4 24 GB) in `asia-south1`, from the Deep Learning VM image `common-cu129-ubuntu-2204-nvidia-580`, with a 200 GB disk and `--max-run-duration 3h`. Drive it with `gcloud compute ssh` from PowerShell and ComfyUI's HTTP API on 127.0.0.1.
2. Runs: pi-H3 1.5 DWD at 2 and at 4 steps. Each does text to video and image to video from e01-01 frame 299, as 5 s clips. Record wall time, peak VRAM and RAM, then judge the colour drift.
3. Wrap-up: download the clips to `D:\video-studio-out\colab\round4\video\pi-h3\`, then delete the machine and its disk.
4. Estimate: 1.5 to 2 h at roughly US$1.5 an hour, about US$2 to 3. Check current pricing. If Mumbai has no L4 capacity, stop rather than use a US region.
