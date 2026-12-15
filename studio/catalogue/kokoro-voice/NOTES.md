---
title: Narrate with Kokoro on the CPU, with sentence timings
summary: The Episode 1 hook read by af_heart and a principle line read by am_michael, each with a timing file for every sentence.
tool: Kokoro-82M via kokoro-onnx 0.6.1 (onnxruntime 1.32.0, CPU)
group: Audio: voice
licence: Kokoro-82M weights Apache-2.0; kokoro-onnx MIT; espeak-ng GPL-3.0 runs as a tool
verdict: Clear, natural narration at about 3x real time on this laptop, fully local. Weak spot: a few words need respelling, and emphasis cannot be directed.
hero: guide/img/waves.png
clip: hook_af_heart.wav
repo: https://github.com/thewh1teagle/kokoro-onnx
---

## What it is

Kokoro is an 82-million-parameter text-to-speech model. kokoro-onnx runs it with onnxruntime, so it needs no GPU and no internet.

## How it works from first principles

1. espeak-ng turns the text into phonemes (sound symbols), so the model never has to guess how letters sound.
2. The model turns phonemes plus a 256-number voice style vector into 24 kHz audio. Same text, voice and speed give the same audio.
3. `tools/voice.py` reads sentence by sentence, adds fixed gaps (0.28 s between sentences), and writes start and end times to a .timing.json, which the scene stage uses to time animations.

## Install

```bash
pip install kokoro-onnx==0.6.1   # in the studio venv
# model files kokoro-v1.0.onnx and voices-v1.0.bin in $KOKORO_DIR (studio.env)
```

## Steps

### 1. Read a line

```bash
python -I tools/voice.py text "Find the word quokka in this dictionary. ..." catalogue/kokoro-voice/hook_af_heart.wav --voice af_heart
```

### 2. Read a whole episode

```bash
python -I tools/voice.py scenes scripts/ep01.scenes.json $STUDIO_OUT/ep01/voice
```
One WAV and one timing file per scene.

## Result

![The real transcript](guide/img/term_voice.png)

![The two narration files as waveforms](guide/img/waves.png)

## Measured here

<!-- timings: kokoro-voice -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| kokoro-voice | - | 9.5 s | - | 600 MB | 3.91 GB |
<!-- /timings -->

25.1 s of speech in 8.2 s (3.06x real time), 0.6 GB peak; the model loads in 0.7 s.

## What went wrong

- Nothing failed. The finn skills suggest edge-tts or ElevenLabs; both are online services and were not used.

## Licence

Kokoro-82M weights Apache-2.0; kokoro-onnx MIT; espeak-ng GPL-3.0 runs as a tool.

## Verdict

- Strengths: local, free, steady quality, timings for sync.
- Weaknesses: no direction of emphasis; occasional respelling needed.
- Scene types: all narration.
