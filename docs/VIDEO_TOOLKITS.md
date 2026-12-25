# The three video toolkits: what is new in them for us

25 Dec 2026, cloud batch 12. Read as notes only, from `~/toolkits` on the cloud machine (they belong to somebody else: nothing
was run, copied or committed). Compared with `.claude/skills/film/SKILL.md` and the table in `docs/FILMS_FROM_CODE.md`.

**What they are.** *3D Shorts Studio*: a coding agent clones six repos (a Remotion and three.js studio for 2D characters in 3D
sets, skills that watch reference videos frame by frame and take an edit apart shot by shot, camera language, render
testing), turns two or three reference Shorts into a written style blueprint, writes a 30 s script, makes an online
voice, times every shot to it and renders a vertical 1440x2560 video with burned captions one word at a time. *Viral
Shorts*: the same idea with twelve ready style kits (3D map explainer, blocky-character storytime, mechanical cutaway,
whiteboard doodles, editorial collage, 2.5D parallax and others); the first video writes the blueprint, later ones reuse
it, and changes asked for in plain words are saved back into it. *Vox Toolkit*: one long staged prompt for narrated
paper-collage documentaries: niche, ten topics, length, one continuous narration (2.5 words a second, a cold open with a
date and a place, one idea a sentence, an ending under twelve words), a paid online voice, a beat table, one picture
prompt per beat, a video prompt and thumbnail prompts.

## What they do that we can't

- **Learn a style from reference videos** and keep it as a file every later render reads. We write each look by hand.
- **Vertical Shorts as the normal format**, with big captions one word at a time. We render 16:9 by default; `captions.py`
  makes SRT, VTT and burned ASS by sentence.
- **A shelf of named styles**, each a complete kit. Our looks (M01 to M17 in `studio/METHODS.md`, `outdoor`, `pretty`) are
  parts, not whole styles.
- **Writing help**: topic lists, hook-first scripts and a beat table with word-count arithmetic. Our `script.json` is
  written by hand and `check` looks only at its form.

They also lean on things we keep out on purpose: online models and voices (DeepSeek's service, edge-tts, ElevenLabs),
and Remotion, whose licence is free only for individuals and small companies.

## What we do already

Scenes from one script that come out the same every time (`script3d.py`); characters from pictures with their own clips;
places, props and set pieces; an offline voice with exact word times (Kokoro, `voice.py`); captions and chapters; music
(Stable Audio) and a mix at -14 LUFS; sound cues; three or four thumbnail designs; the film skill's six stills, before
and after, motion checks and "same time, same picture"; 2D motion pages filmed by `capture.mjs`.

## The three things most worth building

1. **A style blueprint from reference clips (M, about two batches).** A tool that reads two or three local clips with
   ffmpeg and measures what can be measured without a model: shot lengths and cuts, colour palette per beat, where
   captions sit and how big, how much the camera moves. It writes `STYLE_BLUEPRINT.json`, which `script3d.py` and the film
   skill take as defaults.
2. **A Shorts format end to end (S).** One switch for 1080x1920: framing for a tall picture, safe zones, and burned
   captions one word at a time from Kokoro's word times (ASS), big and bold in the middle.
3. **Script checks for a hook (S).** In `script3d.py check`: words against the length at 2.5 words a second, a first line
   with a concrete detail (a date, a name, a number or a place), one idea a sentence, an ending under twelve words. Plain
   rules, no model.
