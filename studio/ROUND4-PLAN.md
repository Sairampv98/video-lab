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
