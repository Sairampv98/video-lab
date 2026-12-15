---
title: Mix voice, music and effects to -14 LUFS with ffmpeg
summary: The Episode 1 hook: voice on top, music ducked under it, a whoosh and a chime, measured to -14 LUFS and -1 dBTP.
tool: ffmpeg 9.0.2 (sidechaincompress, loudnorm two-pass)
group: Audio: mix
licence: ffmpeg LGPL/GPL build, run as a tool; tools/mix.py is ours
verdict: One command gives a broadcast-clean mix at YouTube loudness. Weak spot: the ducking settings are global, not per scene.
hero: guide/img/lanes.png
clip: hook_mix.wav
repo: https://ffmpeg.org
---

## What it is

`tools/mix.py` builds one ffmpeg filter graph: it places effects at their times, ducks the music under the voice, and normalises loudness in two passes.

## How it works from first principles

1. Loudness is measured in LUFS, which weights frequencies the way ears do. YouTube plays at about -14 LUFS, so we mix to that.
2. Ducking: a sidechain compressor listens to the voice and turns the music down by up to 6:1 while the voice is present (attack 40 ms, release 600 ms).
3. Two-pass loudnorm: pass one measures the mix, pass two applies a linear gain with the measured values, so the sound is not pumped.

## Install

```bash
# ffmpeg on PATH; nothing else
```

## Steps

### 1. Mix

```bash
python -I tools/mix.py --voice catalogue/kokoro-voice/hook_af_heart.wav --music catalogue/stable-audio/cue_ep01_curious.wav \
  --sfx 0.05:catalogue/stable-audio/sfx_whoosh.wav,9.6:catalogue/stable-audio/sfx_chime.wav --out catalogue/audio-mix/hook_mix.wav
```

## Result

![The real transcript](guide/img/term_mix.png)

![Voice, raw music and the final mix](guide/img/lanes.png)

## Measured here

<!-- timings:  -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
<!-- /timings -->

The mix of a 25 s hook takes about 2 s on the CPU. Result: integrated -14.0 LUFS, true peak -1.0 dBFS.

## What went wrong

- Nothing failed. Music at -20 dB under the voice before ducking was the level that kept every word clear.

## Licence

ffmpeg LGPL/GPL build, run as a tool; tools/mix.py is ours.

## Verdict

- Strengths: repeatable; correct loudness; one command.
- Weaknesses: global ducking settings.
- Scene types: every episode's final audio.
