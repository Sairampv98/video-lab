# Round 4 audio check: audio.cpp and TTS and music models (web research only, 2026-12-16)

Nothing was downloaded or run. [P] = primary source (official repo, docs, model card, LICENSE). [S] = secondary. "Unverified" = no source found. All sizes are from the Hugging Face file API unless marked. No source I read tests any of this on a Colab T4 or on the laptop CPU.

## 1. What audio.cpp is

- It is NOT a fork of llama.cpp. The README calls it "a high-performance C++ audio inference framework built on top of ggml" and "An all-in-one, pure C++ inference engine for audio models, powered by ggml". It also warns "GGUF files from llama.cpp or whisper.cpp aren't automatically compatible." [P: https://github.com/0xShug0/audio.cpp] It shares ggml and the GGUF container with llama.cpp, nothing more is claimed. The owner's "fork of llama.cpp" is wrong.
- Repo: https://github.com/0xShug0/audio.cpp. Licence of the engine: Apache-2.0. Weights keep their own licences. [P: https://github.com/0xShug0/audio.cpp/blob/main/docs/model_licenses.md]
- Latest release v0.9.8-mr3-acemusic (2026-12-13); previous v0.9.8 (2026-12-08). The README says about 170 families and 268+ variants. [P: README]
- Backends: CPU, CUDA, Vulkan, Metal, plus HIP/ROCm, WebGPU, SYCL. "CUDA is the optimized path"; the other backends may have lower speed and model coverage. Flag: `--backend cpu|cuda|vulkan|metal|best`. Opt-in faster CPU path: `--backend cpu --backend-impl optimized_v1` (project's own numbers: Piper -57%, Irodori -35 to 38%, PocketTTS -31% request time). [P: README]
- Build (Linux), exact: `scripts/build_linux.sh --deployment-build --backend cuda --target audiocpp_cli --target audiocpp_server`. Vulkan and CPU use `--backend vulkan` and `--backend cpu`. Needs GCC 13+ and CMake. Per-model build: `--model-set custom --models qwen3_tts,pocket_tts,qwen3_asr`. Linux prebuilt CUDA binaries are NOT offered (Windows CUDA only), so on Colab you must build from source. `--cuda-arch "75"` is my inference for a T4; the page only shows "86;89" and `native`. An official Colab notebook is linked: https://colab.research.google.com/github/0xShug0/audio.cpp/blob/main/Notebooks/colab_audio_cpp.ipynb [P: README]
- Model install: `python3 tools/model_manager_v2.py install <package> --models-root models`, for example `fish_audio_s2_pro_q8_0`, `breeze_tts_2_q8_0`. GGUF packages: https://huggingface.co/audio-cpp/audio.cpp-gguf (126 folders). Drama 3 GGUF lives elsewhere: https://huggingface.co/Jmica/Drama-3-GGUF
- Memory flags: `--threads` (default 4), `--session-option <family>.mem_saver=true`, `<family>.weight_type=q8_0`, and MoE flags `moe_cpu_expert_layers`, `moe_cpu_expert_mmap`, `moe_disk_experts`, `moe_expert_cache_size`, `moe_pin_experts`. There is no `n-cpu-moe` flag by that name; `moe_cpu_expert_layers` does the same job. No general mmap flag; only `moe_cpu_expert_mmap`. [P: https://github.com/0xShug0/audio.cpp/blob/main/docs/usage.md]
- ComfyUI route also exists: a third-party "TTS Audio Suite" node pack uses audio.cpp (named in the README; not read further).
- Published speed: no CPU real-time factor for any TTS model in the docs I read. Only: OmniVoice 9-word request 0.281 s to 0.147 s on an RTX 4090; YuE2 BF16 RTF 0.6446 on a GPU [S: https://huggingface.co/audio-cpp/Yue2-3B-GGUF]. Laptop CPU speed: unknown for every model below.

## 2. Table: models with emotion or expression control

Columns: commercial = from audio.cpp's licence table [P: model_licenses.md] unless I name the model card. T4 = Colab T4 with CUDA, 15 GB VRAM. Laptop = Ryzen 5 5600H CPU, about 5 GB free RAM; "fits" only if the Q8 file is under about 3 GiB, speed unknown.

| Model (family key) | Task | Emotion / expression control (quoted syntax) | Languages | Cloning | Licence, commercial | Sizes (GGUF) | T4 | Laptop CPU | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| Chatterbox (`chatterbox`) | TTS, clone, voice conversion | `--request-option exaggeration=<float>` (default 0.5) plus `--guidance-scale` (default 0.5). No tags | 21: ar da de el en es fi fr hi it ja ko ms nl no pl pt sv sw tr zh | Yes, `--voice-ref`. Upstream adds a Perth watermark to every output; the card has no consent clause beyond "Don't use this model to do bad things" | MIT, Yes | f16 3.49 GiB, q8_0 1.94 GiB | Fits easily | q8 fits; speed unknown | TEST |
| Chatterbox Turbo (`chatterbox_turbo`) | TTS | "19 built-in emotion/style tags" such as `[laugh]` and `[sigh]` | en only | No (reference is rejected) | MIT, Yes | q8_0 only (size not fetched) | Fits | Probably fits | TEST |
| Qwen3-TTS 12Hz (`qwen3_tts`) | TTS, clone, voice design | `--instruct` ("Style or emotion instruction"; card: "timbre, emotion, and prosody" by natural-language instruction). Base clones from 3 s of audio | zh en fr de it ja ko pt ru es (+ dialect voices) | Yes (Base model), `--voice-ref` + `--reference-text` | Apache-2.0, Yes | 1.7B CustomVoice: bf16 3.89 GiB, q8_0 2.62 GiB. 0.6B Base also exists | Fits easily | 0.6B or 1.7B q8 plausible; speed unknown | TEST |
| CosyVoice3 (`cosyvoice3`) | TTS, clone, VC | `--request-option instruct="Speak warmly with clear articulation."` (instruct template) and `speed=1.2`. Tag syntax not documented | zh en ja ko de es fr it ru yue | Yes, reference WAV required | Apache-2.0, Yes | F32 + Q8 (sizes not fetched) | Likely fits | Unknown | TEST |
| FireRedTTS3 (`fireredtts3`) | TTS, clone, voice design, edit | `instruct` request option with templates `instruct_tts`, `voice_design`, `semantic_edit`, `acoustic_edit`. No tag syntax | zh en ja ko + Chinese dialects | Yes (Base), `--voice-ref` + `--reference-text` | Apache-2.0, Yes | original + Q8 (sizes not fetched) | Likely fits | Unknown | TEST |
| VoxCPM2 (`voxcpm2`) | TTS, clone, voice design | Description in brackets at the start of text: `"(A young woman, gentle and clear voice)Hello from VoxCPM2."`; `--guidance-scale` default 2.0 | Not listed in the pages read | Yes; `ultimate_clone=true` with reference text | Apache-2.0, Yes | original, BF16, Q8 (sizes not fetched) | Likely fits | Unknown | TEST |
| Maya1 (`maya1`) | TTS, voice design | Inline tags `<laugh>`, `<whisper>`, `<sigh>`, `<gasp>`, e.g. `--text "Welcome back. <laugh> Today is going to be interesting."`; voice by `instruct=` description | English | Not covered | Apache-2.0 (Maya1) + MIT (SNAC), Yes | `maya1_orig` and smaller `maya1_q8_0` (sizes not fetched) | Likely fits | Unknown | TEST |
| MOSS-VoiceGenerator (`moss_voicegen`) | Voice design TTS | `instruct`, e.g. "A warm male radio voice in his fifties, calm, never shrill." (timbre, age, pace, emotion) | English, Chinese (`--language English`) | No (design only) | Apache-2.0, Yes | single GGUF 7.3 GB (5.7 GB without encoder); VRAM stayed near 7.8 GB on an AMD GPU | Fits | No | TEST |
| Fish Audio Drama 3 (`fish_drama3`) | TTS, clone, streaming | `<|speaker:0|>` to `<|speaker:15|>` and event tags such as `[sighs]` and `[laughs]` | `auto`; multilingual not broadly evaluated | Yes; reference clip plus `reference_text`. Licence bans imitating "an identifiable natural person without that person's prior consent" | Fish Audio Community License v1.0, Conditional (USD 500k cap, no hosted service) | Q2_K 15.88, Q3_K_S 18.93, Q4_K_S 22.91 GiB (more in section 5) | Only with expert offload | No | OWNER DECISION |
| IndexTTS2 / 2.5 (`index_tts2`) | TTS, clone | Emotion reference audio (`--audio`), `emotion_vector` (8 floats) with `emotion_alpha` (0 to 1), `--emotion` text, `use_random_emotion` | zh en (2.5 adds ja es ar) | Yes, reference WAV required | bilibili Model Use License, Conditional: "A separate license is needed above RMB 1 billion yearly revenue or 100 million monthly users. Outputs may not improve other commercial AI models." | original, F16, Q8 (sizes not fetched) | Likely fits | Unknown | OWNER DECISION |
| DramaBox (`dramabox`) | TTS, clone | Only `--request-option negative_prompt=<text>`; no emotion tags | en | Optional `--voice-ref` | LTX-2 Community License, Conditional: "Paid license from USD 10M yearly revenue. Output must be disclosed as machine-generated. Not for products competing with Lightricks." | Q8 only | Heavy (LTX-2 based) | No | OWNER DECISION |
| OmniVoice (`omnivoice`) | TTS, clone, voice design | Tags in text such as `[laughter] [sigh] [confirmation-en]`; `--instruct "female, young adult, moderate pitch"` | 600+ | Yes; card: users "strictly prohibited from using this model for unauthorized voice cloning, voice impersonation" | CC-BY-NC, **No**. Card: "The pre-trained model is licensed under the CC-BY-NC due to constraints from its training data (e.g., Emilia)." Code is Apache-2.0 | bf16 1.53, f16 1.53, q8_0 1.26 GiB | Fits | Fits (1.26 GiB) | REJECT |
| Breeze TTS 2 (`breeze_tts`) | TTS, clone, voice design | `instruct` (default "Speak clearly and naturally."); card: Voice Direction for "tone, emotion, pace, and delivery", inline "(laugh)" or "[笑]" | en, zh | Yes; reference audio plus exact transcript | BreezeBlue Research and Non-Commercial License, **No**: "Breeze TTS 2 model weights, derivative models, and self-hosted outputs are for research and non-commercial use only." | bf16 6.84, q8_0 4.73, q4_k 4.15, q4_0 3.53 GiB (3B) | Fits | q4_0 3.53 GiB marginal | REJECT |
| Fish Audio S2 Pro (`fish_audio`) | TTS, clone | Bracket directions: `[whispering]`, `[laughing]`, `[warm and happy]` | auto (en, zh tested) | Yes | Fish Audio Research License, **No** (commercial needs a separate licence) | BF16 + Q8 | Fits | No | REJECT |
| Higgs Audio v3 TTS 4B (`higgs_audio_tts`) | TTS | not read | not read | not read | Boson Higgs TTS 3 Research and Non-Commercial License, **No** | BF16 + Q8 | n/a | n/a | REJECT |
| Voxtral TTS (`voxtral_tts`) | TTS | not read | not read | not read | CC-BY-NC-4.0, **No** | BF16 + Q8 | n/a | n/a | REJECT |
| XTTS v2 (`xtts_v2`) | TTS, clone | not read | not read | Yes | Coqui Public Model License 1.0.0, **No**: "Restricts both model use and generated outputs to non-commercial purposes." | n/a | n/a | n/a | REJECT |

Other TTS families in audio.cpp (no emotion control found in the pages I read; licence from the table): Kokoro-82M (Apache-2.0, Yes; already approved by the owner), VibeVoice 1.5B (MIT, Yes; speaker lines `Speaker 1: ...`, no emotion), KugelAudio (MIT, Yes; cloning needs a `*-clone.gguf`, "This port does not apply a watermark", no emotion syntax), Irodori-TTS (MIT, Yes; Japanese, instruction-based voice design), dots.tts (Apache-2.0, Yes; clone, emotion not specified), MOSS-TTS-Local (Apache-2.0, Yes; "None listed"), Pocket TTS (CC-BY-4.0, Yes with attribution), Supertonic (BigScience OpenRAIL-M, Yes with use restrictions), NeuTTS (NeuTTS Open License, Conditional under USD 5M), Magpie TTS (NVIDIA Open Model License, Yes), Kitten TTS (Apache-2.0), Libra, M5, MioTTS, Confucius4, Inflect v2 (Apache-2.0), Piper (MIT code; "Unclear", the Lessac dataset licence is non-commercial), Vevo2 (CC-BY-NC-ND-4.0, No). Voice conversion: Seed-VC (GPL-3.0), RVC (MIT base, voices "Unclear"), Tone Color VC (MIT), MeanVC2 (Apache-2.0). Source for all: https://github.com/0xShug0/audio.cpp/blob/main/docs/model_licenses.md

## 3. Music and sound models audio.cpp runs

| Model (family) | Control syntax | Licence, commercial | Sizes (GGUF) | T4 | Verdict |
|---|---|---|---|---|---|
| ACE-Step 1.5 (`ace_step`) | `--text` style prompt, `--lyrics`; 50+ languages (card), "19+ lyric languages" (audio.cpp); turbo 8 steps; up to 10 minutes (card) | MIT, Yes. Card: you "can strictly use the generated music for commercial purposes." [P: https://huggingface.co/ACE-Step/Ace-Step1.5] | base and turbo: bf16 9.40 GiB, q8_0 5.76 GiB each; card says "less than 4GB of VRAM" | Fits | TEST |
| HeartMuLa (`heartmula`) | `--lyrics`, `--request-option tags=pop,cinematic,drums,vocal`, default 120 s, `infinite_mode=true` for longer | Apache-2.0, Yes | f16 10.44, q8_0 7.13 GiB | Fits at q8 | TEST |
| MiDashengLM-Gen (`midashenglm_gen`) | tagged text `<|caption|> <|speech|> <|sfx|> <|env|>` | Apache-2.0, Yes | F32 + Q8 (sizes not fetched) | Probably | TEST (low priority) |
| MOSS SoundEffect v2 (`moss_soundeffect`) | SFX | Apache-2.0, Yes | BF16 + Q8 | Probably | TEST (low priority, SFX) |
| Stable Audio 3 Small/Medium (`stable_audio`) | `--text`, `--duration-seconds` default 120, en prompts | Stability AI Community License, Conditional: "Free under USD 1M yearly revenue; enterprise license above that. Commercial use must be registered. Display 'Powered by Stability AI'." | F16 + Q8 | Fits | OWNER DECISION (the owner already approved Stable Audio 3 Small) |
| MiniMax Music 3 (`minimax_music3`) | caption `--text`, `lyrics=` with `[verse]` `[chorus]` | MiniMax-Music3 Community License, Conditional: UI credit, written authorization above USD 20M, public content disclosed as machine-generated | size not fetched | Unknown | OWNER DECISION |
| ACE Music (`ace_music`, different from ACE-Step) | not read | ACE Music v1 Flash Community License, Conditional: "Visible ACE Music attribution required. Revenue and music-generation-service conditions apply." | F16/Q8_0/Q4_0 | Unknown | OWNER DECISION |
| YingMusic Singer Plus | singing | CC-BY-4.0 + Stability AI Community License, Conditional | F16 + Q8 | Unknown | OWNER DECISION |
| YuE2 (`yue2`) | lyrics | CC-BY-NC-4.0 (RS-FTW 4.6B: CC-BY-NC-SA-4.0), No | no GGUF in the main `audio.cpp-gguf` folder list | n/a | REJECT (already rejected) |
| MuLaCover | cover | MuLaCover Model License, No ("Noncommercial terms cover weights and outputs") | F16 + Q8 | n/a | REJECT |
| ControlFoley | SFX | CC-BY-NC-4.0, No | F32 + Q8 | n/a | REJECT |

Sources: licences [P: model_licenses.md], controls [P: https://raw.githubusercontent.com/0xShug0/audio.cpp/main/docs/music_generation.md], sizes [P: https://huggingface.co/api/models/audio-cpp/audio.cpp-gguf/tree/main/ACE-Step1.5-GGUF?recursive=true and .../HeartMuLa-GGUF?recursive=true].

## 4. The owner's named TTS models

| Owner's name | Real release | audio.cpp runs it? | Weights and licence | Verdict |
|---|---|---|---|---|
| Qwen3-TTS | **Qwen3-TTS-12Hz** (0.6B and 1.7B; Base, CustomVoice, VoiceDesign), Alibaba Qwen, paper 2026-01-22 | Yes, `qwen3_tts` | Open; Apache-2.0 [P: https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice]. Card: "FlashAttention 2 can only be used when a model is loaded in `torch.float16` or `torch.bfloat16`" (recommended, not required). No watermark or consent text on the card | TEST |
| "Breeze TTS2" | **Breeze TTS 2** by BreezeBlue (RESONIA, INC.), 3B, 2026-08-25. Not MediaTek. [P: https://huggingface.co/BreezeBlue/Breeze-TTS-2]. MediaTek's separate **BreezyVoice** (Taiwanese Mandarin) is tagged Apache-2.0 [S: https://huggingface.co/MediaTek-Research/BreezyVoice]; audio.cpp does not list it in the tables I read | Yes, `breeze_tts` (BF16, Q8, Q4_0, Q4_K) | Non-commercial (quote in section 2). Card VRAM: about 7.7 GiB eager, 14.4 GiB with `--fast-all` | REJECT. BreezyVoice is unverified for T4 and audio.cpp; owner may ask for a separate check |
| OmniVoice | **OmniVoice** (k2-fsa), 0.6B, paper 2026-04-01, 600+ languages [P: https://huggingface.co/k2-fsa/OmniVoice] | Yes, `omnivoice` | CC-BY-NC weights (an earlier mirror said Apache-2.0; the official card says CC-BY-NC, audio.cpp notes it "Changed from Apache-2.0 in July 2026") | REJECT |
| Chatterbox | **Chatterbox** (Resemble AI), 0.5B, MIT, plus Multilingual V3 and Turbo [P: https://huggingface.co/ResembleAI/chatterbox]. Card date "09/04", no year | Yes, `chatterbox` and `chatterbox_turbo` | MIT. Every output carries a Perth watermark upstream (the audio.cpp port: not stated) | TEST |
| Fish Audio Drama 3 | **Fish Audio Drama 3**, 35B total, 3B active, BF16 + FP8, licence updated 2026-10-13 [P: https://huggingface.co/fishaudio/drama-3] | Yes, `fish_drama3`, with MoE offload and mmap flags | Community License v1.0: "only while Your Annual Revenue is less than USD 500,000"; "no license is granted under this Agreement to offer a Hosted Service"; "You own any outputs generated from the Models or Derivative Works" [P: https://huggingface.co/fishaudio/drama-3/blob/main/LICENSE] | OWNER DECISION |

## 5. Fish Audio Drama 3 on a free Colab T4

Facts [P: https://raw.githubusercontent.com/0xShug0/audio.cpp/main/docs/models/fish_drama3.md and https://huggingface.co/api/models/Jmica/Drama-3-GGUF?blobs=true]:
- Repo `Jmica/Drama-3-GGUF` (licence tag "fish-audio-community-license-v1.0"). Files: `drama-3-backbone-8bit-experts-Q2_K.gguf` 15.88 GiB; `...-Q3_K_S.gguf` 18.93 GiB; `...-Q4_K_S.gguf` 22.91 GiB; `drama-3-backbone-4bit-experts-Q4_K_S.gguf` 21.77 GiB; two F32-router variants 22.97 and 23.87 GiB.
- Flag `moe_cpu_expert_layers` (default 4, range 0 to 40): "Number of the 40 expert banks kept and evaluated on CPU". The docs say 40 layers, not 60; the owner's "24 of 60" does not match the docs. The doc's 16 GB starting points: 8 (Q2), 12 (Q3), 24 (Q4 experts), 20 (Q4 backbone). They "were measured on a 96 GB GPU" and "physical 16 GB and 24 GB cards have not been tested". For 24 GB: 4 (Q4 experts).
- `moe_cpu_expert_mmap` (default false): CPU expert layers read "straight from the GGUF's read-only mapping instead of copying them into memory"; "The first tokens may fault pages in when the file is not cached."
- Disk mode: `moe_disk_experts=true`, `moe_expert_cache_size` (default 32, range 8 to 256), `moe_disk_expert_read_threads`. Minimum-cache setup from the docs: `moe_disk_experts=true`, `moe_expert_cache_size=8`, `moe_cpu_expert_layers=0`. "Disk-backed experts run slower."
- No speed figures published. Context option `fish_drama3.context_length=2048`. Output 44.1 kHz, about 21.5 acoustic frames per second.

Arithmetic (mine, not from a source). The three Q packages differ only in the expert bit-width, and the differences imply about 30B expert parameters (checks out at both steps: Q3 minus Q2 = 3.05 GiB, Q4 minus Q3 = 3.98 GiB). That leaves about 6.7 GiB of Q8 backbone that stays on GPU. Per expert layer (40 layers): Q2 about 0.23 GiB, Q3 about 0.30 GiB, Q4 about 0.39 GiB. Keep GPU weights near 11.5 GiB so about 3 GiB stay free for KV, codec and CUDA context on the 15 GB card.

| Package | `moe_cpu_expert_layers` | GPU weights | CPU weights (RAM, mmap-able) | Fit on T4 |
|---|---|---|---|---|
| Q2_K | 20 | about 11.3 GiB | about 4.6 GiB | Safest. Lowest quality |
| **Q3_K_S (recommended)** | **24** | **about 11.5 GiB** | **about 7.2 GiB** | Fits inside the 11 GB usable RAM even without paging |
| Q4_K_S | 28 | about 11.5 GiB | about 10.9 GiB | At the RAM limit; relies on mmap paging from disk, expect stalls |
| any | `moe_disk_experts=true`, cache 8, CPU layers 0 | small | small | Last resort; slow |

Why the owner's numbers (7 GB VRAM + 19 GB RAM; 13 GB + 13 GB) do not fit: they total 26 GB, equal to the whole free T4 budget (15 + 11), with no headroom, and the Colab system RAM is 12.7 GB.

Command (adapted from the doc's Windows example; flags verbatim; Linux CUDA build needed first; set `--threads` to `nproc`; the T4 run itself is untested):
```
build/linux-cuda-release/bin/audiocpp_cli --task tts --family fish_drama3 --backend cuda --mode streaming \
  --model models/Drama-3-GGUF/drama-3-backbone-8bit-experts-Q3_K_S.gguf \
  --text 'A quick test of Drama Three.' --max-tokens 500 --seed 123 --threads 2 \
  --session-option moe_cpu_expert_layers=24 \
  --session-option moe_cpu_expert_mmap=true \
  --session-option fish_drama3.context_length=2048 \
  --out speech.wav
```
If it runs out of VRAM, raise `moe_cpu_expert_layers` by 4. If RAM reaches the limit, drop to Q2_K with 20. Build note: the Q8 backbone avoids needing fast bf16, but whether other tensors (BF16 embeddings in the larger packages) are slow on a T4 is unverified.

## 6. The three lists

### TEST in round 4 (open weights, commercial OK, runs in audio.cpp, fits T4)
Emotion or expression control:
- Chatterbox (MIT): exaggeration slider, 21 languages, cloning.
- Chatterbox Turbo (MIT): 19 tags such as `[laugh]`, English, no cloning.
- Qwen3-TTS 1.7B and 0.6B (Apache-2.0): `--instruct` emotion and style, 10 languages, cloning on the Base model.
- CosyVoice3 (Apache-2.0): `instruct` text, 10 languages, cloning.
- FireRedTTS3 (Apache-2.0): `instruct` templates, cloning.
- VoxCPM2 (Apache-2.0): bracketed voice description, cloning.
- Maya1 (Apache-2.0 plus MIT): `<laugh> <whisper> <sigh> <gasp>` tags, English.
- MOSS-VoiceGenerator (Apache-2.0): emotion in `instruct`, design only.
Music and sound:
- ACE-Step 1.5 turbo (MIT): lyrics plus style, q8 5.76 GiB.
- HeartMuLa (Apache-2.0): lyrics plus tags, q8 7.13 GiB.
- MiDashengLM-Gen and MOSS SoundEffect v2 (Apache-2.0): low priority.

### OWNER DECISION
- Fish Audio Drama 3: USD 500k cap, no hosted service, voice-imitation consent clause; needs expert offload on a T4.
- IndexTTS2 / 2.5: strongest emotion control (emotion audio, vector, text), but a bilibili licence with a RMB 1 billion cap and "Outputs may not improve other commercial AI models".
- DramaBox: LTX-2 licence (USD 10M cap, machine-generated disclosure, no competing products); no emotion control.
- Stable Audio 3 (already approved), MiniMax Music 3 (UI credit, USD 20M, territory exclusions as the H3 licence), ACE Music v1 Flash, YingMusic Singer Plus.
- NeuTTS (under USD 5M), Kitten TTS2 (registration), Pocket TTS (CC-BY attribution), Supertonic (OpenRAIL-M use restrictions): low priority, no emotion control.

### REJECT
- OmniVoice: CC-BY-NC.
- Breeze TTS 2 (BreezeBlue): research and non-commercial only. (MediaTek's BreezyVoice is a different, Apache-2.0 model, not checked in audio.cpp.)
- Fish Audio S2 Pro: Fish Audio Research License.
- YuE2, Higgs Audio v3 TTS, Voxtral TTS, XTTS v2, Vevo2, MuLaCover, ControlFoley: non-commercial.
- The claim "audio.cpp is a fork of llama.cpp": false; it is a ggml-based engine.

## 7. Exact commands for TEST models (from the docs; unmodified apart from paths)

Build once: `scripts/build_linux.sh --deployment-build --backend cuda --cuda-arch "75" --target audiocpp_cli --target audiocpp_server` (the `75` value is my guess for a T4).

- Chatterbox clone: `audiocpp_cli --task clon --family chatterbox --model models/chatterbox --backend cuda --text "..." --voice-ref ref.wav --out out.wav`. Emotion: add `--request-option exaggeration=0.7 --guidance-scale 0.3` (values from the upstream card's advice; the flags are from the audio.cpp docs). Low RAM: `--session-option chatterbox.mem_saver=true`.
- Chatterbox Turbo: `audiocpp_cli --task tts --family chatterbox_turbo --model models/Chatterbox-Turbo-GGUF/chatterbox-turbo-q8_0.gguf --backend cuda --text "Hello from Chatterbox Turbo. [laugh]" --out out.wav`
- Qwen3-TTS Base clone: `audiocpp_cli --task tts --family qwen3_tts --model models/Qwen3-TTS-12Hz-1.7B-Base --backend cuda --text "..." --voice-ref assets/resources/b.wav --out out.wav`. CustomVoice: `--task tts`, `--speaker Vivian` or `Ryan`, `--instruct "<emotion>"`. VoiceDesign: `--task vdes --instruct "<voice description>"`. Memory: `--session-option qwen3_tts.mem_saver=true`.
- CosyVoice3: `audiocpp_cli --task clon --family cosyvoice3 --model <Q8_0 gguf> --backend cuda --voice-ref ref.wav --request-option instruct="Speak warmly with clear articulation." --text "..." --out out.wav` (flag layout from the doc; the exact `instruct` template selection is in the CosyVoice3 guide).
- FireRedTTS3: `audiocpp_cli --task clon --family fireredtts3 --model <gguf> --backend cuda --language en --text "..." --voice-ref ref.wav --reference-text "..." --out out.wav`; instruct: `--request-option template_name=instruct_tts --request-option instruct="..."`.
- VoxCPM2: `--text "(A young woman, gentle and clear voice)Hello from VoxCPM2."` with `--family voxcpm2`.
- Maya1: `audiocpp_cli --task tts --family maya1 --model <gguf> --backend cuda --text "Welcome back. <laugh> Today is going to be interesting." --request-option 'instruct=Warm female voice in her 30s with an American accent...' --out out.wav`
- MOSS-VoiceGenerator: `--task vdes --family moss_voicegen --request-option 'instruct=A warm male radio voice in his fifties, calm, never shrill.' --language English`, model `moss_voicegen_bf16_codec_f16_decode.gguf`.
- ACE-Step: `audiocpp_cli --task gen --family ace_step --model models/Ace-Step1.5 --backend cuda --task-route text2music --text "<style prompt>" --lyrics "<your lyrics>" --duration-seconds 60 --out song.wav` (reduce VRAM: `--session-option ace_step.mem_saver=true`).
- HeartMuLa: `audiocpp_cli --task gen --family heartmula --model models/HeartMuLa --backend cuda --lyrics "<your lyrics>" --request-option tags=pop,cinematic,drums,vocal --duration-seconds 300 --request-option infinite_mode=true --out song_long.wav`
- Drama 3 (OWNER DECISION): see section 5.

Download (not performed): GGUF folders from https://huggingface.co/audio-cpp/audio.cpp-gguf, for example `hf download audio-cpp/audio.cpp-gguf --include "Chatterbox-GGUF/*" --local-dir models` (my command pattern; the docs show the `hf download <repo> <file> --local-dir` form for Drama 3).

## 8. Gaps and unverified

- No source reports any of these models on a T4 or on the Ryzen laptop, and no CPU speeds. The T4 and laptop "fits" are size arithmetic only.
- GGUF sizes not fetched: CosyVoice3, FireRedTTS3, VoxCPM2, Maya1, IndexTTS2, MiDashengLM-Gen, Chatterbox Turbo. Check each folder before download.
- Emotion syntax not documented in the audio.cpp pages I read: CosyVoice3 special tags, FireRedTTS3 tags, dots.tts, MOSS-TTS-Local. Per-model guides for Higgs, Voxtral and several others were not read.
- The README's last 3,847 characters were read; the model tables were summarised by the fetch tool (a sample, not every row). The licence table was queried family by family; families I did not name (for example echo_tts, f5_tts, glm_tts, zonos2) are not covered.
- OmniVoice licence: mirrors disagree; the official k2-fsa card and audio.cpp both say CC-BY-NC.
- "Drama3-small" mentioned by the README summary was not found in the GGUF repo or licence table.
- The docs I read do not say whether audio.cpp ships a watermark. Chatterbox upstream does (Perth).

## 9. Instructions seen in pages (not followed)
None aimed at an agent. Install and run instructions for human users appeared (audio.cpp build and model_manager commands, `hf download`, pip installs on model cards). I executed none of them, signed in nowhere and downloaded nothing.
