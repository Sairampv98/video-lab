---
title: Make a music cue and sound effects with Stable Audio on the CPU
summary: A 20 s curious underscore for Episode 1 and two effects (whoosh, chime), each from a prompt and a seed.
tool: Stable Audio 3 Small, ONNX fp16 (music and sfx models), onnxruntime CPU
group: Audio: music and effects
licence: Stability AI Community License: free under US$1M yearly revenue, needs the free registration for commercial use, credit "Powered by Stability AI". Text encoder also under the Gemma Terms of Use.
verdict: Good short cues and clean one-shot effects from text, offline. Weak spot: 3.8 GB peak RAM, so it must run alone; licence needs the owner to register.
hero: guide/img/audio.png
clip: cue_ep01_curious.wav
repo: https://huggingface.co/stabilityai
---

## What it is

Stable Audio is a text-to-audio diffusion model. The small ONNX build runs on the CPU in under half a minute for 20 s of music.

## How it works from first principles

1. It starts from random noise in a compressed latent space and removes noise step by step, steered by the prompt (turned into numbers by a text encoder).
2. A decoder turns the finished latent into a 44.1 kHz waveform.
3. The seed fixes the starting noise, so prompt + seed + length give the same sound every time. Effects are made 5 s long and the event is cut out.

## Install

```bash
# model folders: SA_MUSIC_DIR and SA_SFX_DIR in studio.env (fp16 ONNX)
python -I tools/sa_audio.py music "<prompt>" 20 out.wav --seed 11
```

## Steps

### 1. Music

```bash
python -I tools/sa_audio.py music "curious playful explainer underscore, pizzicato strings and soft marimba, 96 BPM, no vocals" 20 catalogue/stable-audio/cue_ep01_curious.wav
```

### 2. Effects

```bash
python -I tools/sa_audio.py sfx "soft airy whoosh ..." 1.0 catalogue/stable-audio/sfx_whoosh.wav --seed 3
```

## Result

![The real transcript](guide/img/term_audio.png)

![The cue and the two effects](guide/img/audio.png)

## Measured here

<!-- timings: sa-music-20s, sa-sfx-whoosh, sa-sfx-chime -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| sa-music-20s | - | 20.8 s | - | 3803 MB | 1.06 GB |
| sa-sfx-whoosh | - | 13.4 s | - | 3818 MB | 1.83 GB |
| sa-sfx-chime | - | 12.8 s | - | 3652 MB | 2.03 GB |
<!-- /timings -->

Music: load 8.2 s, generate 11.9 s for 20 s. Effects: about 13 s each. Peak 3.8 GB; free RAM fell to 1.06 GB, so the rule is: run it only with 4.5 GB free and nothing else heavy.

## What went wrong

- RAM: the first music run pushed free RAM down to 1.06 GB. Now it runs alone, after a free-RAM check.

## Licence

Stability AI Community License: free under US$1M yearly revenue, needs the free registration for commercial use, credit "Powered by Stability AI". Text encoder also under the Gemma Terms of Use..

## Verdict

- Strengths: offline, seeded, decent quality.
- Weaknesses: heavy RAM; licence registration; prompts need tries.
- Scene types: underscores, stingers, whooshes, chimes.
