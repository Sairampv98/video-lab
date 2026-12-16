# Round 4 model check (web research only, 2026-12-16)

Nothing was downloaded or run. Every claim has a link. Marks used:
- [P] = primary source (official model card, repo, LICENSE, official blog or docs).
- [S] = secondary (news site, wiki, aggregator). It is used only where no primary page could be read, and each such claim is flagged.
- "Unverified" = I found no source. Test it on the Colab, do not assume.

Colab T4 caveat for ALL rows: no source I read tests any of these models on a T4. VRAM figures below come from model cards or ComfyUI docs, measured on other GPUs (for example an RTX 5090). The int8 "convrot" ComfyUI files and the fp8 files have no documented T4 behaviour. The T4 has no fast bf16 and no FP8. Treat "fits" as "plausible", not proven.

## 1. Summary table

| Model (owner's name) | Real release (date) | Weights | Licence | Commercial OK | Fits T4 (variant, VRAM) | ComfyUI | Verdict |
|---|---|---|---|---|---|---|---|
| pi-h3 | **pi-H3 1.5** (Lakonik / Stanford): 2- or 4-step adapters for MiniMax H3 **video+audio** (not an image model), 2026-11-21 [S] | Open (adapters), needs the MiniMax-H3 base | MiniMax H3 Community License Agreement (adapters are "Model Derivatives of MiniMax H3"). Free below USD 20M revenue; EU, UK, South Korea and USA excluded; "MiniMax H3" must show in the UI (updated 2026-12-16, see section 3) | With conditions (USD 20M cap, territory exclusion, UI credit) | No in practice. Smallest transformer 15.98 GB (w6a8) + text encoder 15.69 GB (nvfp4) = about 37 GB with VAEs and adapter, against about 26 GB of VRAM+RAM. Dynamic-VRAM streaming from disk is the only route; unverified and very slow | Yes: ComfyUI-piFlow custom nodes + native MiniMax H3 | REJECT for free T4 (updated 2026-12-16) |
| LTX Video 0.9.x | LTX-Video 0.9.6 to 0.9.8 (2B and 13B, dev/distilled/fp8), licence file dated 2025-04-15 | Open | LTXV Open Weights License 0.X | With conditions: free below USD 10M annual revenue | 2B 0.9.8 distilled: probably (VRAM unverified). 13B fp8: unlikely | Yes, native LTXVideo nodes | OWNER DECISION (revenue cap) |
| LTX-2 / LTX-2.3 / LTX-2.5 | LTX-2 19B (paper 2026-01-06), LTX-2.3 22B, LTX-2.5 22B | Open | LTX-2 Community License Agreement / LTX-2.x Community License | With conditions: free below USD 10M; fine-tune transfer may need paid licence | 19B or 22B: only as GGUF Q4 via community files; mixed quality reports; plus Gemma text encoder. Heavy | Yes, built-in LTXVideo nodes + official templates; GGUF via ComfyUI-GGUF + KJNodes | OWNER DECISION (revenue cap + heavy quant) |
| Ideogram 4.6 | Ideogram 4.6 (hosted, 2026-11-19 [S]); 4.6 Dev open weights 2026-12-09 | Hosted: API only. Dev: open, gated | Dev: "Ideogram 4.6 Non-Commercial" | Hosted: n/a (paid). Dev: only below USD 1M revenue | Dev nf4 = 14 GB download, needs 24 GB GPU | Not mentioned on the card | REJECT |
| mage-flow | **Mage-Flow** (Microsoft), 4B, released 2026-07-22 | Open | MIT | Yes | Turbo variant plausible: 4B DiT + Qwen3-VL-4B text encoder (VRAM unverified) | Native (merged in core) + official templates, no API badge | TEST |
| Z-Image Turbo | **Z-Image-Turbo** (Tongyi-MAI), 6B; paper 2025-11-27 | Open | Apache-2.0 | Yes | bf16 diffusion file + Qwen3-4B encoder; "fits 16 GB" per card | Native + official template | TEST |
| FLUX.2 / "FLUX 3" Klein | **FLUX.2 [klein]** family, 2026-01-15. "FLUX 3 Klein" not found | Open | 4B and 4B Base: Apache-2.0. 9B, 9B KV, 9B Base: FLUX Non-Commercial | 4B yes. 9B no | 4B distilled: 8.4 GB VRAM (RTX 5090 figure); card says about 13 GB | Native + templates | TEST (4B, 4B Base). REJECT (9B family) |
| Krea-2 Turbo | **Krea 2 Turbo** (Krea AI), 12B, 8-step, 2026-06-22 | Open | Krea 2 Community License | With conditions: below USD 1M revenue, content filter, attribution | 12B in bf16 (about 24 GB, my arithmetic): needs Q4 or so, none verified | Not mentioned on card | OWNER DECISION |
| MiniMax H3 image | **MiniMax-H3-Image**, 33.1B | Open | MiniMax-H3-Image Community License Agreement | Unknown (terms not read) | No: transformer 66.28 GB + text encoder 66.7 GB | Yes (templates) | REJECT (does not fit) |
| Ming-image 0.2 design | **Ming-Image-0.2-Design** (inclusionAI), 6B, 2026-11-25 [S for date] | Open | MIT | Yes | bf16 12.3 GB or int8 6.2 GB diffusion file, but text encoder 12.8 GB (w4a8) or 19.5 GB. Tight on 12.7 GB RAM | Native; official template is still the 0.1 one, re-point loaders | OWNER DECISION (fit only with heavy quant) |
| Qwen Image 2.1 | **Qwen-Image-2.1** 7B, 2026-09-20 (Turbo 2026-10-09) | Open | Qwen Research License Agreement | No | n/a | Native | REJECT (non-commercial) |
| audio.cpp (the runner) | github.com/0xShug0/audio.cpp, v0.9.8-mr3-acemusic, 2026-12-13 | n/a (runtime) | Apache-2.0 (code only; each model keeps its own licence) | n/a | CPU, CUDA, Vulkan, Metal (plus HIP/ROCm, WebGPU, SYCL) | Not ComfyUI. CLI built from source | Tool, see audio section |
| YuE 2 | **YuE2-3B** (m-a-p), about 4B BF16 | Open | CC BY-NC 4.0 (audio.cpp lists RS-FTW 4.6B as CC-BY-NC-SA-4.0) | No | Card wants 24 GB BF16 GPU. GGUF exists | No ComfyUI on the card | REJECT (non-commercial) |
| Fish Audio Drama 3 TTS | **Fish Audio Drama 3** (fishaudio/drama-3), 35B total, 3B active | Open | Fish Audio Community License Agreement v1.0 (2026-10-13) | With conditions: below USD 500k annual revenue; no hosted service | BF16 + FP8 MoE weights. Size is very large. No GGUF size found | Not ComfyUI | OWNER DECISION (revenue cap, fit unverified) |

## 2. The three lists

### TEST in round 4 (open weights, commercial use allowed, fits a T4 plausibly)
- **Z-Image-Turbo** (Apache-2.0, 6B).
- **FLUX.2 [klein] 4B** (Apache-2.0, 4B, 4 steps), and optionally **FLUX.2 [klein] 4B Base** (Apache-2.0, 50 steps).
- **Mage-Flow-4B-Turbo** (MIT, 4B, 4 steps).

### OWNER DECISION
- **LTX-Video 0.9.8 (2B distilled, 13B)**: free only below USD 10M annual revenue. Fits only for the 2B.
- **LTX-2 / 2.3 / 2.5**: same USD 10M cap, 19B to 22B parameters, GGUF Q4 only, mixed quality.
- **Krea 2 Turbo**: USD 1M cap, mandatory content filter, attribution; 12B needs heavy quantisation.
- **Ming-Image-0.2-Design**: MIT, but 12.8 GB or 19.5 GB text encoder against 12.7 GB system RAM.
- **Fish Audio Drama 3**: USD 500k cap, no hosted service; 35B model, GGUF size unknown.

### REJECT
- **pi-H3**: needs 33B MiniMax H3 base (42.5 GB smallest variant); does not fit.
- **MiniMax-H3-Image**: 33.1B, 66 GB transformer plus 66.7 GB text encoder; does not fit.
- **Ideogram 4.6 hosted**: paid API only. **Ideogram 4.6 Dev**: gated (needs an account), non-commercial licence with a USD 1M cap, needs 24 GB.
- **FLUX.2 [klein] 9B, 9B KV, 9B Base**: FLUX Non-Commercial licence.
- **Qwen-Image-2.1**: Qwen Research License, non-commercial.
- **YuE2**: CC BY-NC 4.0, non-commercial.
- **"FLUX 3 Klein"**: no release by that name found. The real family is FLUX.2 [klein].

## 3. Per-model detail and evidence

### pi-H3 (REJECT)
- It is a few-step adapter, not a standalone model. Source says it distils MiniMax H3 into 2 or 4 steps, by Hansheng Chen, Gordon Wetzstein, Leonidas Guibas, released 2026-11-21, nodes in ComfyUI-piFlow, needs ComfyUI 0.45.0 or newer. [S: https://comfyui-wiki.com/en/news/2026-11-21-pi-h3]
- Official repo and licence: "MiniMax H3 Community License Agreement. The adapters are Model Derivatives of MiniMax H3." Base model MiniMaxAI/MiniMax-H3. [P: https://huggingface.co/Lakonik/pi-H3]
- Base model: 33B dense transformer. [P: https://huggingface.co/MiniMaxAI/minimax-h3]
- Memory: 123.6 GB at full precision, 42.5 GB for the smallest variant; runs on an RTX 3060 only through dynamic VRAM offload. [S, official Comfy blog: https://blog.comfy.org/p/minimax-h3-day-0-support-in-comfyui] A T4 with 12.7 GB RAM cannot hold 42.5 GB.
- Only the FL2VA trunk is supported (text, first or last frame). [S: comfyui-wiki link above]
- UPDATE 2026-12-16 (recheck). Licence text now read. [P: https://huggingface.co/MiniMaxAI/minimax-h3/blob/main/LICENSE] Licence date August 2, 2026. Excluded Territories are "the European Union, the United Kingdom, the Republic of Korea and the United States of America" (I.5); use there is barred (V.4). Section IV.1 needs "a separate, prior written authorization from MiniMax" if "your commercial products and services generate more than 20 million US dollars". IV.2 requires "MiniMax H3" to be shown "prominently" in the UI of commercial products. VI.4: "MiniMax claims no rights over the Outputs you generate." Adapters (pi-H3) are Model Derivatives under the same licence. Verdict on licence: with conditions.
- pi-H3 itself: the Lakonik/pi-H3 repo holds LICENSE.md and NOTICE; code of ComfyUI-piFlow is Apache-2.0 and "the models used in the workflows have their own separate licences". [P: https://huggingface.co/Lakonik/pi-H3, https://github.com/Lakonik/ComfyUI-piFlow] It makes video with synchronized audio (1344x768 target), not images. The 33B image model is a different release (MiniMax-H3-Image).
- Adapter files (decimal GB): 2-step or 4-step plain adapter 0.50 GB; DWD adapter 3.81 GB; DWD int8_convrot 2.19 GB. [P: https://huggingface.co/api/models/Lakonik/pi-H3?blobs=true]
- Base files, Comfy-Org/MiniMax-H3 (decimal GB). [P: https://huggingface.co/api/models/Comfy-Org/MiniMax-H3?blobs=true]
  - Transformer fl2va: bf16 66.28; int8_convrot 34.04; pruned bf16 40.23; pruned fp8_scaled 20.96; pruned int8_convrot 20.97; pruned w6a8 15.98.
  - Text encoder (Qwen3-VL 32B): bf16 51.51; int8_convrot 27.14; nvfp4_awq 15.69.
  - Video VAE: fp16 5.21; int8_convrot 2.81. Audio VAE fp32 0.61.
  - Comfy doc names `fl2va_pruned_int8_convrot` and `nvfp4_awq` as the default pair and recommends int8_convrot "if you can use PyTorch with cu130". [P: https://huggingface.co/Comfy-Org/MiniMax-H3, https://docs.comfy.org/tutorials/video/minimax/minimax-h3-native.md]
  - GGUF route (audio.cpp family `minimax_h3`, CUDA, no ComfyUI): `dit.gguf` 14.44 GiB, `dit_int8.gguf` 16.23 GiB (INT8 is "experimental" and CUDA-only), `text_encoder_q4_k.gguf` 14.22 GiB, `video_vae.gguf` 1.28 GiB. [P: https://huggingface.co/api/models/audio-cpp/audio.cpp-gguf/tree/main/MiniMax-H3-Q4-GGUF?recursive=true, https://raw.githubusercontent.com/0xShug0/audio.cpp/main/docs/models/minimax_h3.md] That doc does not mention pi-H3 adapter support. No Q2, Q3, Q5, Q6, Q8 GGUF or NF4 of H3 was found.
- Loading order: no source states that ComfyUI unloads the text encoder before the transformer loads. Dynamic VRAM maps weight files and "ComfyUI now no longer unloads models from VRAM back to RAM at all"; if a layer does not fit in VRAM "it allocates a temporary, regular GPU tensor, copies the required weight data over just for that specific layer". It can run models larger than RAM by re-reading from disk. [P: https://blog.comfy.org/p/dynamic-vram-in-comfyui-saving-local] NVIDIA on Windows and Linux only. No Turing/T4 statement and no speed figure.
- T4 arithmetic (my estimate, not tested): smallest practical set = transformer 15.98 + text encoder 15.69 + video VAE 2.81 + audio VAE 0.61 + adapter 2.19 = about 37 GB, versus 15 GB VRAM + about 11 GB RAM = 26 GB. Disk (78 GB) holds it. Run would stream about 16 GB of transformer weights from disk for every denoising step (2 steps minimum) plus 15.7 GB for the text encoder, so I expect many minutes per short clip, bounded by Colab disk speed (not measured). The w6a8, int8_convrot and nvfp4 kernels have no documented Turing support, and fp8 is not native on a T4. Verdict: REJECT for the free T4. Not impossible on paper, but unverified and impractical.
- Commercial note: the MiniMax cancelled-plan decision concerns the paid service, not these open weights. The territory exclusion (EU, UK, South Korea, USA) matters if the owner or customers are in those places.

### LTX Video 0.9.x (OWNER DECISION)
- Versions listed: 2B 0.9 to 0.9.6; 13B 0.9.7 and 0.9.8 (dev, dev-fp8, distilled, distilled-fp8, ICLoRA); 2B 0.9.8 distilled and distilled-fp8; upscalers. [P: https://huggingface.co/Lightricks/LTX-Video]
- Licence file "LTXV Open Weights License 0.X", dated April 15, 2025. Quote: entities "with annual revenues of at least $10,000,000" need a separate paid licence. Outputs: "Except as set forth herein, Licensor claims no rights in the Output you generate using the Model." Acceptable-use list in Attachment A. [P: https://huggingface.co/Lightricks/LTX-Video/blob/main/LTX-Video-Open-Weights-License-0.X.txt]
- Card says the 2B 0.9.8 distilled is "ideal for light VRAM usage"; fp8 variants exist. No VRAM figure, no T4 note. [P: model card above]
- ComfyUI: built-in LTXVideo nodes via ComfyUI Manager. [P: https://huggingface.co/Lightricks/LTX-2/blob/main/README.md]

### LTX-2, LTX-2.3, LTX-2.5 (OWNER DECISION)
- LTX-2 19B checkpoints: dev, dev-fp8, dev-fp4, distilled (8 steps, CFG 1), distilled LoRA, x2 spatial and temporal upscalers. Licence tag "ltx-2-community-license-agreement". Tested with Python 3.12+, CUDA 12.7+, PyTorch 2.7. [P: https://huggingface.co/Lightricks/LTX-2/blob/main/README.md]
- LTX-2.3: 22B, dev, distilled, distilled-1.1, LoRAs, upscalers. [P: https://huggingface.co/Lightricks/LTX-2.3]
- LTX-2.5: "LTX-2.x Community License". Under USD 10M annual revenue: "Commercial and production use at no cost." Transferring fine-tunes may require a paid licence. Over USD 10M: paid Commercial Use Agreement. Revenue counts the whole entity and affiliates. Gemma4 12B text encoder. Official Comfy templates. [P: https://huggingface.co/lightricks/ltx-2.5]
- The licence PDF text itself could not be read (compressed PDF). The GitHub LICENSE I fetched was Apache-2.0 for the code, not the weights. [P: https://github.com/Lightricks/LTX-2/blob/main/LICENSE] Weights terms above come from the model cards.
- Low-VRAM: Kijai's repo hosts a Q4 GGUF plus VAEs; needs ComfyUI-GGUF and ComfyUI-KJNodes. Quality reports are mixed ("HORRENDOUS" vs "worked fine"). Nothing tested on a T4. [S: https://huggingface.co/Kijai/LTXV2_comfy/discussions/32 and https://civitai.com/models/2339823/ltx2-gguf-low-vram-video-generation-i2v-t2v]

### Ideogram 4.6 (REJECT)
- Hosted 4.6 launched 2026-11-19 with a paid API (about USD 0.06 to 0.20 per image). [S: https://runware.ai/docs/models/ideogram-4-6/guides is an aggregator, I found no official launch page.] Mark "paid service, not testable on free Colab".
- 4.6 Dev: 9.3B, bf16 38 GB, fp8 21 GB, nf4 14 GB (CUDA/ROCm only), gated, weights under "Ideogram 4.6 Non-Commercial" licence, commercial use only under USD 1M revenue, hosted service needs separate agreement, code Apache-2.0. fp8 and nf4 "fit on a single 24 GB GPU". ComfyUI not mentioned. [P: https://huggingface.co/ideogram-ai/ideogram-4.6-dev]
- Ideogram licensing page: "Outputs are yours, subject to the Acceptable Use Policy." The 4.6 licence text itself was not shown. [P: https://ideogram.ai/licensing/]

### Mage-Flow (TEST)
- Real release: Mage-Flow (Microsoft Mage team), 4B native-resolution DiT, released 2026-07-22. Variants: 4B-Base (30 steps), 4B RL-aligned (20), 4B-Turbo (4), each with an Edit version. [P: https://github.com/microsoft/Mage] Paper arXiv 2607.19064 [S: https://arxiv.org/pdf/2607.19064 via search].
- Licence: MIT. [P: same GitHub page badges; also Comfy repo https://huggingface.co/Comfy-Org/Mage-Flow lists MIT]. I could not read the official HF card (HTTP 401), so the licence of the weights rests on the GitHub badge and the Comfy-Org repo.
- Text encoder: Qwen3-VL 4B (bf16 file). VRAM: no figure anywhere. Unverified.
- ComfyUI: native, merged to core; official docs and templates. No API badge mentioned. [P: https://docs.comfy.org/tutorials/image/mage-flow/mage-flow.md]

### Z-Image-Turbo (TEST)
- Tongyi-MAI/Z-Image-Turbo, 6B parameters, Apache-2.0, 8 steps. "Fits comfortably within 16G VRAM consumer devices." Paper arXiv 2511.22699 (2025-11-27). The card gives no release date. [P: https://huggingface.co/Tongyi-MAI/Z-Image-Turbo]
- ComfyUI: native template `image_z_image_turbo`. [P: https://docs.comfy.org/tutorials/image/z-image/z-image-turbo]
- Comfy repack also offers int8_convrot, nvfp4 diffusion files and qwen_3_4b fp8_mixed / fp4_mixed. No FP8 diffusion file listed. [P: https://huggingface.co/Comfy-Org/z_image_turbo]
- Unverified: whether fp16 on the T4 gives clean images (no source).

### FLUX.2 [klein] (TEST 4B; REJECT 9B)
- Released 2026-01-15. Licence table: 4B Apache-2.0; 4B Base Apache-2.0; 9B, 9B KV, 9B Base FLUX Non-Commercial. Base uses 50 steps, distilled 4. [P: https://github.com/black-forest-labs/flux2]
- 4B card: "4 billion parameter rectified flow transformer", Apache-2.0, "fits in ~13GB VRAM". Card says it is available in ComfyUI. [P: https://huggingface.co/black-forest-labs/FLUX.2-klein-4B]
- ComfyUI doc: about 8.4 GB (distilled) and 9.2 GB (base) on an RTX 5090. Files below. [P: https://docs.comfy.org/tutorials/flux/flux-2-klein.md]
- 9B: "This model falls under the FLUX Non-Commercial License", about 29 GB VRAM. [P: https://huggingface.co/black-forest-labs/FLUX.2-klein-9B]
- "FLUX 3 Klein": no source found. The only "FLUX 3.x" item I saw is a hosted "FLUX 3.1 Video" in a tool listing, which is a paid service.

### Krea 2 Turbo (OWNER DECISION)
- Krea 2 Turbo, 12B (Hub metadata says 13B), 8 steps, CFG 0, released 2026-06-22, Krea 2 Community License. [P: https://huggingface.co/krea/Krea-2-Turbo]
- Licence (from the official licensing page): commercial use allowed only if "total company-wide revenue, including affiliates, is under $1,000,000 USD" over the trailing twelve months (Section 2.3); deployers must "implement reasonable and appropriate Content Filter measures" (Section 4.2); "You own the Outputs you generate" (Section 5.3); distributing a product with the model needs the licence, "Krea" prefix and a Notice file (Section 3.1). [P: https://www.krea.ai/krea-2-licensing] (Some outlets say 50 seats; the licence page says the revenue test, I follow the licence page.)
- ComfyUI: card does not mention it; the Krea blog says Raw is for LoRA training in ComfyUI and lists Comfy as a partner. No setup or hardware details. [P: https://www.krea.ai/blog/k2-open-source]
- File size not on the card. 12B at 2 bytes = about 24 GB (my estimate).

### MiniMax-H3-Image (REJECT)
- 33.1B DiT, transformer 66.28 GB, VAE 2.34 GB, text encoder 66.7 GB in a separate repo. MiniMax-H3-Image Community License Agreement (terms not read). ComfyUI templates exist. [P: https://huggingface.co/MiniMaxAI/minimax-h3-image]

### Ming-Image-0.2-Design (OWNER DECISION)
- inclusionAI/Ming-Image-0.2-Design, 6B DiT, MIT, BF16, 12 steps CFG 1.0, validated on one 80 GiB GPU. The card gives no ComfyUI note. [P: https://huggingface.co/inclusionAI/Ming-Image-0.2-Design]
- Date 2026-11-25 is from the card's leaderboard stamp and secondary coverage. [S: https://comfyui-wiki.com/news/2026-11-27-ming-image-0-2-design]
- Comfy files (Comfy-Org/Ming-Image): `ming_image_0.2_design_bf16.safetensors` 12.3 GB, `ming_image_0.2_design_int8_convrot.safetensors` 6.2 GB, text encoder `ming_image_0.2_ling_mini_2.0_w4a8.safetensors` 12.8 GB or `..._int8_convrot.safetensors` 19.5 GB, VAE `ming_image_vae_bf16.safetensors` 242 MB. [S: same wiki page; sizes not confirmed on a primary page]

### Qwen-Image-2.1 (REJECT)
- 7B, released 2026-09-20, Turbo variant 2026-10-09. Native ComfyUI. [P: https://raw.githubusercontent.com/QwenLM/Qwen-Image-2.1/main/README.md]
- Licence: "'Non-Commercial' means 'for research or evaluation purposes only.'" and "You shall not use the Materials for any commercial purpose without obtaining a separate commercial license from us." [P: https://github.com/QwenLM/Qwen-Image-2.1/blob/main/LICENSE]
- I did not read the Turbo licence separately. Treat it as the same until shown otherwise.

### audio.cpp (the runner)
- Project: github.com/0xShug0/audio.cpp, a C++ ggml-based runtime for TTS, speech recognition, voice conversion and music, no Python. Latest release v0.9.8-mr3-acemusic (2026-12-13). Backends: CPU, CUDA, Vulkan, Metal, plus HIP/ROCm, WebGPU, SYCL. "CUDA is the optimized path"; other backends are for portability and may be slower or cover fewer models. Opt-in CPU path: `--backend cpu --backend-impl optimized_v1`. [P: https://github.com/0xShug0/audio.cpp]
- Licence: audio.cpp itself is Apache-2.0; model weights keep their own licences. [P: https://github.com/0xShug0/audio.cpp/blob/main/docs/model_licenses.md]
- GGUF packages: https://huggingface.co/audio-cpp/audio.cpp-gguf
- The README is large; I read the first 100,000 of 103,847 characters.

### YuE 2 (REJECT)
- YuE2-3B (m-a-p): about 4B BF16, 48 kHz stereo songs from lyrics, licence cc-by-nc-4.0, needs Linux and a 24 GB BF16 GPU, 24 GB host RAM, peak about 11 GiB on an RTX 4090. [P: https://huggingface.co/m-a-p/YuE2-3B]
- audio.cpp table: YuE2-3B CC-BY-NC-4.0 "No"; RS-FTW 4.6B CC-BY-NC-SA-4.0 "No". [P: audio.cpp model_licenses.md above]
- The original YuE (v1) was Apache-2.0 per its official repo, but the owner asked for "YuE 2". [S via search: https://github.com/Musibe/YuE; not read directly]
- CPU speed: no CPU real-time-factor found. Only a GPU run reported: RTF 0.6446 for BF16 on an "A10M" GPU. [S: https://huggingface.co/audio-cpp/Yue2-3B-GGUF] A Q4 file exists; one repo says quality breaks below Q5. [S: https://huggingface.co/ldov/YuE2-GGUF] Laptop CPU speed: unknown.

### Fish Audio Drama 3 (OWNER DECISION)
- fishaudio/drama-3: 35B total, 3B active per token, safetensors BF16 and F8_E4M3 (FP8 MoE experts). Card metadata says "fish-audio-research-license" but the licence section and LICENSE say Community License. No VRAM figure. [P: https://huggingface.co/fishaudio/drama-3]
- Licence: "FISH AUDIO COMMUNITY LICENSE AGREEMENT", Version 1.0, last updated October 13, 2026. Quotes: commercial use "only while Your Annual Revenue is less than USD 500,000" (III(a)); "no license is granted under this Agreement to offer a Hosted Service" (III(c)); "You own any outputs generated from the Models or Derivative Works" (IV(c)(iii)); no speech that "imitates the voice of an identifiable natural person without that person's prior consent" (IV(b)). Delivering finished audio to a client without self-serve access is excluded from "Hosted Service". [P: https://huggingface.co/fishaudio/drama-3/blob/main/LICENSE]
- audio.cpp lists it (`fish_drama3`, Conditional) and the README also mentions "Drama3-small". I found no GGUF size, no parameter count and no licence row for "Drama3-small". [P: audio.cpp README and model_licenses.md] Treat "Drama3-small" as unverified.
- Fish Audio S2 Pro (different model) is "Fish Audio Research License", commercial No. [P: model_licenses.md]
- Laptop CPU (5 GB free RAM): a 35B MoE is very unlikely to load even at Q4 (about 20 GB, my estimate). I found no CPU speed data.

## 4. TEST models: files, nodes, settings

Settings below combine the model cards with the ComfyUI docs. Where a source gave no value I say so. Use fp16 or lowvram flags in ComfyUI on the T4. Whether bf16 files load cleanly on the T4 is untested.

### Z-Image-Turbo
- Repo Comfy-Org/z_image_turbo, under `split_files/` per the docs:
  - `diffusion_models/z_image_turbo_bf16.safetensors` (also int8_convrot and nvfp4 listed; these may not run on a T4)
  - `text_encoders/qwen_3_4b.safetensors` (smaller: `qwen_3_4b_fp8_mixed.safetensors`; fp8 weights get upcast on a T4 but cut disk and RAM)
  - `vae/ae.safetensors`
- Workflow: Template Library `image_z_image_turbo` (Z-Image-Turbo: Text to Image). No API badge. [P: https://docs.comfy.org/tutorials/image/z-image/z-image-turbo]
- Suggested test: 1024x1024, 8 steps (the docs say 8 NFEs), `res_multistep` sampler, `simple` scheduler, CFG per template default (the page does not give a value). Then 768x768 if memory is tight.

### FLUX.2 [klein] 4B
- Per ComfyUI docs (repo path not shown on that page; confirm on the Files tab of the Comfy-Org repo before downloading):
  - `diffusion_models/flux-2-klein-4b-fp8.safetensors` (distilled) or `flux-2-klein-base-4b-fp8.safetensors` (base)
  - `text_encoders/qwen_3_4b.safetensors`
  - `vae/flux2-vae.safetensors`
- Original weights: https://huggingface.co/black-forest-labs/FLUX.2-klein-4B (BF16). GGUF files by Unsloth exist: https://huggingface.co/unsloth/FLUX.2-klein-4B-GGUF (needs the ComfyUI-GGUF node). [S: Civitai workflow https://civitai.com/models/2320093]
- Workflow: Template "FLUX.2 Klein 4B: Text to Image". [P: https://docs.comfy.org/tutorials/flux/flux-2-klein.md]
- Suggested test: 1024x1024, distilled 4 steps; base 50 steps (BFL repo guidance), `euler` + `Flux2Scheduler` as in the docs. Try base only if distilled works.

### Mage-Flow-4B-Turbo
- Repo Comfy-Org/Mage-Flow:
  - `diffusion_models/mage_flow_turbo_int8_convrot.safetensors` (the template file). A bf16 file `mage_flow_turbo_bf16.safetensors` is also listed on the repo page. Try bf16 first on the T4, because int8 convrot has no documented Turing support.
  - `text_encoders/qwen3vl_4b_bf16.safetensors`
  - `vae/mage_flow_vae_bf16.safetensors`
- Workflow: `image_mage_flow_turbo_t2i_int8.json` ("Mage-Flow Turbo: Text to Image"). If you use the bf16 file, swap the loader. [P: https://docs.comfy.org/tutorials/image/mage-flow/mage-flow.md and https://huggingface.co/Comfy-Org/Mage-Flow]
- Suggested test: 1024x1024, 4 steps, `euler` + `simple`. CFG not stated in text (Turbo is distilled, so start at 1.0 and read the template). Card range is 512 to 2048 per side.

### Video: nothing in TEST
No video model qualifies. If the owner accepts the USD 10M revenue cap, the cheapest first probe is LTX-Video 2B 0.9.8 distilled from https://huggingface.co/Lightricks/LTX-Video (exact filename: read the Files tab; I did not confirm it). Suggested probe: 768x512, 8 steps (distilled), 49 frames. These numbers are my suggestion, not from a source.

## 5. Not found or unverified
- "FLUX 3 Klein": not found.
- Ideogram 4.6 hosted: no official launch page read; date 2026-11-19 is from aggregators.
- pi-H3 release date (2026-11-21) is from a ComfyUI wiki, not the model card. The pi-H3 and MiniMax H3 licence terms were not read.
- LTX-2 licence PDF could not be read (compressed). Terms rest on model cards and the 0.X text file.
- Mage-Flow official HF card returned 401; licence confirmed via GitHub and the Comfy-Org repo.
- No T4 test reports for any model. int8 convrot and fp8 on Turing are unverified.
- No CPU speed figures for YuE2 or Drama 3 in audio.cpp. "Drama3-small" is unverified.
- Z-Image-Turbo exact release date (card gives none; paper is 2025-11-27).

## 6. Instructions seen in pages (not followed)
None of the pages gave instructions aimed at an AI agent. The pages contain ordinary install and run instructions for users (for example `hf download Tongyi-MAI/Z-Image-Turbo`, `sgl-omni serve --model-path fishaudio/drama-3`, `--backend cpu --backend-impl optimized_v1`, install ComfyUI-piFlow, ComfyUI-GGUF and KJNodes). I did not run or install any of them. The Ideogram and FLUX 9B pages gate downloads behind a login or licence click; I did not sign in.
