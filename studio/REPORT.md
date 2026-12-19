# Video lab: consolidated report, phase 1 to round 4 (2026-12-18)

This report brings together everything the video lab has tested so far. It recommends what to use for each job,
depending on the hardware at hand: no GPU, a free Colab T4, or a paid GPU. The detailed evidence is in `METHODS.md`
(phase 1), `PROGRESS.md` (phase 2 and round 3), `ROUND4-PLAN.md` (round 4, with the owner's verdict in section 10)
and `catalogue/timings.jsonl` (every timing).

## 1. Bottom line

1. **The explainer videos do not need a GPU.** Every picture method (Godot 3D, the browser methods, Manim, Blender,
   the Natron or numpy finish), Kokoro narration and Stable Audio music run on the laptop's CPU and Radeon iGPU. Phase 2
   and round 3 shipped finished samples and the e01-01 cold open this way.
2. **A free Colab T4 adds AI audio and AI images,** and is worth using for them:
   - narration with emotion (Qwen3-TTS 1.7B);
   - music and songs (ACE-Step 1.5 turbo);
   - clear sound effects (MOSS SoundEffect v2);
   - images and render polish (Ming-Image 0.2 Design).

   It is limited: a few hours a day, no choice of region, and runtimes can vanish without warning.
3. **AI video is not usable on a T4.** LTX-Video 2B and Wan 2.2 TI2V-5B both ran but failed the owner's review. Better
   video models (MiniMax H3 with pi-H3, LTX-2.5, Wan 2.2 A14B) need at least a 16 to 24 GB GPU and lots of RAM. The next
   step for video is a paid L4 in Mumbai (recorded as a deferred test). Until then, video stays with Godot and Blender.

## 2. What each round found

| Round | What it tested | Result |
|---|---|---|
| Phase 1 (2026-12-15) | 18 picture methods (M01 to M18), audio stage, measured on the laptop and a 4-core cloud CPU | All except M18 (AI b-roll) run with no GPU. Godot Forward+ is the main 3D method at about 0.1 s a frame. Browser pages run at 0.03 to 0.09 s a frame |
| Phase 2 | One finished sample per method (s01 to s17), Kokoro voice, Stable Audio music and SFX, mix to -14 LUFS | 17 samples delivered; sample 18 (Wan 2.2) waited for Colab |
| Round 3 (2026-12-16) | Pilot scene e01-01 end to end, high-poly models, Mesh2Motion rig, physics presets, a Godot web game, join and finish | e01-01 delivered in low-poly and high-poly at 1080p, all on the laptop. Web-game budgets proposed (D-96, D-97). Hand animation handed to the owner |
| Round 4 (2026-12-16 to 17) | 36 AI models and variants on a free Colab T4: speech, music, SFX, images, video, 3D | Picks in section 3. Video failed. DUST 3D good, but non-commercial |

## 3. Recommendations by hardware

### 3a. No GPU: the laptop (Ryzen 5 5600H, Radeon iGPU, about 5 GB free RAM) or a 4-core cloud CPU

Use this for every episode. It is free, always available, and gives the same result every time.

| Job | Use | Measured here |
|---|---|---|
| Script and timing | `tools/script_build.py`, scenes.json | seconds |
| Narration | Kokoro 82M, voice `am_michael` (`tools/voice.py`) | 3.2 × real time on the CPU, 0.66 GB. No emotion control |
| Music and sound effects | Stable Audio 3 Small, ONNX on the CPU (`tools/sa_batch.py`) | 20 s of music in 21 s. Peak 2.5 to 3.8 GB, so run it alone with 4.5 GB free. Needs "Powered by Stability AI" |
| 3D beats | Godot 4.8 Forward+ (M01) | 0.08 to 0.10 s a frame at 1080p (high-poly plate 0.082) |
| 2D beats | Motion Canvas, anime.js, Konva, Rough.js, Shiki, d3 and other methods (M05 to M15) | 0.03 to 0.09 s a frame |
| Equations | Manim (M06) | 0.04 to 0.06 s a frame warm |
| Maps | d3-geo and Natural Earth, three.js globe (M17) | 0.04 to 0.06 s a frame |
| Stills, thumbnails | Blender EEVEE (M16) | 21 to 24 s a still |
| Models and props | sculta for props and rooms, Sculpta for rigged characters, Blender by script, Mesh2Motion CC0 rigs | seconds |
| Finish | numpy grade (`tools/grade.py`) or Natron, join, mix, captions, deliver | grade 0.41 s a frame; Natron 1.7 to 2.4 s a frame in low-RAM mode |

What is missing without a GPU:
- narration with emotion;
- AI images;
- AI video;
- clear AI sound effects (Stable Audio's are usable, but rated below MOSS).

Worth testing next, and cheap: audio.cpp on the laptop's CPU or its Vulkan backend (Radeon) with Qwen3-TTS 1.7B at
q8_0. If it is fast enough, narration with emotion needs no GPU at all. Nothing has measured this yet.

### 3b. Free Colab T4 (15 GB VRAM, 12.7 GB RAM, US region)

Use it for batches of AI audio and images. Generate everything for an episode in one session, then download it.

| Job | Pick (owner's verdict) | Speed on the T4 | Licence | Backup |
|---|---|---|---|---|
| Narration with emotion | Qwen3-TTS 1.7B CustomVoice, voice `ryan` | 0.45 × real time, 4.5 GB | Apache-2.0 | Maya1 (full range, 2.85 × real time) |
| A voice described in text | Qwen3-TTS 1.7B VoiceDesign | 0.39 × real time | Apache-2.0 | FireRedTTS3 VoiceDesign |
| Music and songs | ACE-Step 1.5 turbo | 60 s bed in 19 s, 30 s song in 11 s | MIT | Stable Audio 3 Small Music |
| Sound effects | MOSS SoundEffect v2 | about 150 s per effect at 100 steps | Apache-2.0 | Stable Audio 3 Small SFX (about 1 s) for drafts |
| Images, render polish | Ming-Image 0.2 Design (int8) | 152 s text to image, 170 s edit | MIT | FLUX.2 klein 4B Base (Apache-2.0) |
| 3D props from a picture | DUST 4B int8 | 34 to 130 s | CC BY-NC 4.0: **test only, never ship** | none |
| Video | none | LTX 2B about 2 min, Wan 2.2 5B about 12 min per 5 s clip, both failed review | | Godot and Blender |

How to run it: `guides/round4-picks-colab.md`. Two routes reach the T4: colab-mcp, and the Colab API server
(`guides/colab-api-mcp.md`).

Rules learned in round 4:
- Download each result as soon as it exists: a runtime was reclaimed with no warning.
- Start ComfyUI with `start_new_session=True`, so interrupting a cell does not stop it.
- Free GPU time runs out. After about 5 hours on 2026-12-16 to 17, Colab refused new T4 runtimes ("Precondition check
  failed").
- Runtimes are in the US. Models whose licence excludes the USA (the MiniMax H3 family) must not run there.

Ruled out on the T4:
- Fish Drama 3: CPU-bound, 13.5 × real time.
- DramaBox: out of memory.
- MOSS-VoiceGenerator: sounds like an old microphone.
- MiDashengLM: muddy sound effects.
- MiniMax Music 3: territory limits, and short output.
- Krea 2 Turbo: USD 1M cap, content filter, attribution.
- Ideogram 4.6: non-commercial, never run.

### 3c. Paid GPU: a Google Cloud L4 (24 GB VRAM) in Mumbai

This is the route for AI video. Project `ignou-final-year` has a quota of 1 GPU in total, with one L4 allowed per region.
A100 quota is 0. Quota does not guarantee capacity: on 2026-12-17 no T4 zone tried had room. Every machine needs the
owner's go-ahead, because it spends credits. My estimate for the planned test is about US$1.5 an hour, or US$2 to 3 in
all; check current pricing.

| Video model | Licence | What to expect (outside report, not measured here) |
|---|---|---|
| MiniMax H3 with pi-H3 1.5 (2 or 4 steps) | MiniMax H3 Community License: below USD 20M revenue, "MiniMax H3" credit in the UI, not for use or audiences in the EU, UK, South Korea or USA | Best with people in action. About 47 s per 5 s clip with pi-H3 on a 16 GB card, against 3:16 without it. Colour can drift. Makes sound too |
| LTX-2.5 22B distilled (int8) | LTX-2 licence: free below USD 10M revenue | Fastest, about 1.5 min per clip on 16 GB. Best at faces and camera flight |
| Wan 2.2 I2V A14B (fp8) | Apache-2.0, the cleanest licence | Best at physics and machines. About 10 min per clip on 16 GB |

The outside report is a YouTube test on an RTX 5070 Ti with 16 GB and 64 GB RAM (episode "Three models, one 16 GB
card"). Its final score out of 54 was H3 45, Wan 2.2 42, LTX-2.5 41. It found that fp8 beat the smaller GGUF files
whenever the model fitted in VRAM. The L4 is an Ada card, so it handles fp8; the T4 does not.

Planned first run: pi-H3 1.5 in `asia-south1`, on a `g2-standard-16` machine (64 GB RAM). The plan is in
`ROUND4-PLAN.md`, under "Deferred test: pi-H3". S8 (LTX-2.x, H3) would follow on the same machine.

### 3d. A local NVIDIA card with 16 GB or more (not owned)

The outside tests show the whole set above runs on one 16 GB card with 64 GB RAM: H3, LTX-2.5, Wan 2.2 A14B, Qwen3-TTS
and ACE-Step. This would remove the Colab limits and the cloud costs. It is only an option to weigh, not a
recommendation.

## 4. Recommended pipeline per episode

1. Script and scenes on the laptop.
2. Audio:
   - On a free T4 session: Qwen3-TTS narration, ACE-Step music and MOSS sound effects. Download them.
   - With no T4: Kokoro and Stable Audio on the laptop.
3. Pictures on the laptop: Godot 3D plates, browser and Manim beats, Blender stills.
4. Optional, on a T4: Ming-Image edits for render polish or thumbnails.
5. Finish on the laptop: grade, join, mix to -14 LUFS, captions, deliver.
6. AI video b-roll only after the L4 test proves a model good enough, and only within its licence.

## 5. Licence rules that decide what ships

- Ship only output from models whose licence allows commercial use:
  - Apache-2.0 or MIT: Qwen3-TTS, ACE-Step 1.5, MOSS SoundEffect v2, Ming-Image, FLUX.2 klein 4B, Kokoro, Wan 2.2;
  - or within stated caps: Stable Audio (USD 1M, credit), LTX (USD 10M), MiniMax H3 (USD 20M, credit, territories).
- Never ship DUST or Ideogram output (non-commercial). Never use FLUX.1 dev.
- Voices: built-in or designed voices only, or a sample the owner records with consent. Never imitate a real person.

## 6. Open items

1. MOSS SoundEffect v2 at 25 to 50 steps (next free T4).
2. pi-H3 on a Mumbai L4 (owner's go-ahead needed).
3. S8: LTX-2.x and MiniMax H3 on the same L4.
4. Qwen3-TTS through audio.cpp on the laptop CPU or Vulkan (no GPU needed; not yet measured).
5. The round-4 comparison page (`index.html`) is not built yet.
6. Owner's hand animation of e01-01 (round 3 handoff, `round3/anim/e01-01_anim.blend`).
