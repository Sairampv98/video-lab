"""Write NOTES.md and guide/make_images.sh for catalogue entries that are not browser pages
(Manim, gifenc, the voice, music and mix stages, three.js toon), from one table.

Usage: python -I tools/guide/stage_notes.py [tool ...]
Then run: bash catalogue/<tool>/guide/make_images.sh   (Git Bash), which draws the pictures and builds the guide.
Pictures come from real transcripts in guide/raw/ and the tool's real output; no desktop screenshots.
"""
import sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[2]

HEAD = """#!/usr/bin/env bash
# Remake this guide's pictures from the saved transcript and the tool's real output. Run from anywhere.
set -e; cd "$(dirname "$0")/../../.."
PY="${{PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}}"; T=catalogue/{t}; C=$T/guide; mkdir -p $C/img
FONT=fonts/Inter-SemiBold.otf
"""
TAIL = '$PY -I tools/guide/build_guide.py catalogue/{t}\n'
STILL = ("ffmpeg -v error -y -i {src} -vf \"scale=1728:972,pad=1920:1080:96:16:color=0xF7F3EA,"
         "drawtext=fontfile=$FONT:text='{cap}':x=(w-tw)/2:y=1018:fontsize=38:fontcolor=0x1B1F2A\" $C/img/{out}\n")
SHEET = "ffmpeg -v error -y -i {clip} -vf \"fps=9/{dur},scale=640:360,tile=3x3\" -frames:v 1 $C/img/sheet.jpg\n"
TERM = '$PY -I tools/guide/term.py $C/raw/{raw} $C/img/{out} "{title}"{marks}\n'


def term(raw, out, title, marks):
    return TERM.format(raw=raw, out=out, title=title, marks=''.join(f' --mark "{m}"' for m in marks))


# A wave picture with a title band: one lane per input file.
def waves(lanes, out, title):
    n = len(lanes)
    ins = ' '.join(f'-i {f}' for f, _, _ in lanes)
    parts = []
    for i, (_, label, colour) in enumerate(lanes):
        h = 760 // n
        parts.append(f"[{i}]aformat=channel_layouts=mono,showwavespic=s=1800x{h}:colors=0x{colour}:scale=sqrt[s{i}];"
                     f"color=c=0xFFFBF2:s=1800x{h}[b{i}];[b{i}][s{i}]overlay=shortest=1,"   # waves on paper, not on black
                     f"pad=1920:{h + 40}:60:30:color=0xF7F3EA,"
                     f"drawtext=fontfile=$FONT:text='{label}':x=70:y=8:fontsize=30:fontcolor=0x1B1F2A[w{i}]")
    stack = ''.join(f'[w{i}]' for i in range(n)) + (f'vstack=inputs={n}' if n > 1 else 'null')
    return (f"ffmpeg -v error -y {ins} -filter_complex \"{';'.join(parts)};{stack},pad=1920:1080:0:120:color=0xF7F3EA,"
            f"drawtext=fontfile=fonts/Inter-Bold.otf:text='{title}':x=60:y=40:fontsize=52:fontcolor=0x1B1F2A\" -frames:v 1 $C/img/{out}\n")


DATA = {
 'manim': dict(
   title='Animate the bracket checker with Manim', tool='Manim Community 0.19.2 (Cairo renderer, CPU)',
   group='Maths and algorithm animation', lic='MIT (Manim Community); fonts OFL (Inter, JetBrains Mono)',
   verdict='The best tool here for exact, morphing diagrams and code-step animations; CPU only and slow to start cold. Weak spot: 3D and photoreal looks.',
   hero='still_annotated.png', clip='brackets.mp4', repo='https://github.com/ManimCommunity/manim',
   summary='Episode 3\'s bracket checker: each open bracket drops a plate on a stack, each close bracket takes the top plate off; ( [ { } ] ) passes and ( ] fails.',
   what='Manim is a Python library for mathematical animation. A scene is a Python class; `self.play(...)` animates objects (shapes and text) between states.',
   how=['Every object is a set of Bezier curves. An animation interpolates the curve points from the start shape to the end shape: `points(u) = start + (end - start) * rate(u)`.',
        'The Cairo renderer draws each frame on the CPU and pipes raw frames to ffmpeg, so frame n is always the same picture.',
        '`obj.animate.move_to(...)` turns a change of position into an animation; the stack is a Python list of plate objects, so the drawing and the algorithm share one data structure.',
        'Text uses Pango with our OFL fonts; there is no LaTeX on this machine, so maths uses KaTeX pages instead.'],
   install='python -m venv D:/video-studio-out/venvs/manim\nD:/video-studio-out/venvs/manim/Scripts/pip install manim==0.19.2   # wheels only; ManimPango 0.7.1',
   steps=[('Write the scene', '`catalogue/manim/brackets.py` defines `BracketCheck`: the input string, a cursor, a plate stack, and a verdict for `([{}])` and then `(]`.'),
          ('Render', '```bash\npython -I tools/measure.py --label manim-cairo-cpu --frames 291 --res 1920x1080 -- \\\n  manim render -r 1920,1080 --fps 30 catalogue/manim/brackets.py BracketCheck\n```')],
   imgs=[term('render.txt', 'term_render.png', 'Manim render - Cairo on the CPU', ['Played 28 animations=>28 animations', '^MEASURE=>Wall time and peak RAM']),
         STILL.format(src='$C/raw/still_4_2.png', cap='Push on open - pop on close - the stack shows what is still open', out='still_annotated.png'),
         SHEET.format(clip='$T/brackets.mp4', dur=9.7)],
   pics=[('term_render.png', 'The real render transcript'), ('still_annotated.png', 'Mid-check: the stack holds what is still open'), ('sheet.jpg', 'Nine frames across the clip')],
   labels=['manim-cairo-cpu'],
   measured='Warm cache: 291 frames in 16.8 s (0.037 to 0.058 s a frame, 0.64 GB peak). A cold first render after a font change took 62 s and peaked at 3.2 GB, because Manim rebuilds its text cache.',
   went=['DejaVu Sans Mono was the default code font but is not OFL; the scene now uses JetBrains Mono (OFL), converted from WOFF to TTF with tools/woff2sfnt.py.',
         'The cold render peaked at 3.2 GB and left 2.4 GB free; run Manim alone.'],
   good='exact geometry and morphs; Python; deterministic', bad='CPU only (Cairo); cold start is heavy; no LaTeX installed', types='algorithm steps, stacks, trees, proofs'),
 'gifenc': dict(
   title='Make a small, sharp GIF from a clip with gifenc', tool='gifenc 1.0.3 (compared with ffmpeg palettegen)',
   group='Delivery (GIFs for posts and docs)', lic='MIT (Matt DesLauriers)',
   verdict='Tiny, fast and scriptable from Node; ffmpeg\'s palettegen gives the same size and quality. Weak spot: 256 colours, so gradients band.',
   hero='gif_annotated.png', clip='halving.gif', repo='https://github.com/mattdesl/gifenc',
   summary='The Motion halving clip turned into a 640x360, 12 fps GIF with a per-clip palette, next to ffmpeg\'s own method.',
   what='gifenc is a small JavaScript GIF encoder. It picks a palette of up to 256 colours, maps each pixel to the nearest one and writes LZW-compressed frames.',
   how=['GIF stores indexes into a palette of at most 256 colours. `quantize(rgba, 256)` builds the palette by repeatedly splitting the colour space where pixels are most spread.',
        '`applyPalette` replaces each pixel with the index of its nearest palette colour.',
        'Frames are LZW-compressed: repeated runs of indexes become short codes, so flat areas cost almost nothing.'],
   install='npm install --ignore-scripts gifenc',
   steps=[('Encode', '```bash\nnode catalogue/gifenc/make_gif.mjs catalogue/motion/halving.mp4 catalogue/gifenc/halving.gif 640 12\n```\nffmpeg decodes the frames; gifenc builds one palette and writes the GIF.'),
          ('Compare with ffmpeg', '```bash\nffmpeg -i halving.mp4 -vf "fps=12,scale=640:-2:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse" out.gif\n```')],
   imgs=[term('gif.txt', 'term_gif.png', 'GIF two ways', ['^RESULT=>gifenc - 96 frames in 1.3 s', 'ffmpeg-gif-640=>ffmpeg palettegen - 1.06 s']),
         STILL.format(src='$C/raw/gif_frame.png', cap='One GIF frame - 256 colours chosen for this clip', out='gif_annotated.png')],
   pics=[('term_gif.png', 'The real transcript: gifenc and ffmpeg side by side'), ('gif_annotated.png', 'A frame of the GIF')],
   labels=['gifenc-640', 'ffmpeg-gif-640'],
   measured='gifenc: 96 frames at 640x360 in 1.3 s, 159 KB. ffmpeg palettegen: 1.06 s, 154 KB. Both under 0.2 GB of RAM.',
   went=['Nothing failed. Use one palette for the whole clip; a palette per frame flickers.'],
   good='small, fast, scriptable', bad='256 colours; no audio; big for long clips', types='post previews, README demos, slides'),
 'kokoro-voice': dict(
   title='Narrate with Kokoro on the CPU, with sentence timings', tool='Kokoro-82M via kokoro-onnx 0.6.1 (onnxruntime 1.32.0, CPU)',
   group='Audio: voice', lic='Kokoro-82M weights Apache-2.0; kokoro-onnx MIT; espeak-ng GPL-3.0 runs as a tool',
   verdict='Clear, natural narration at about 3x real time on this laptop, fully local. Weak spot: a few words need respelling, and emphasis cannot be directed.',
   hero='waves.png', clip='hook_af_heart.wav', repo='https://github.com/thewh1teagle/kokoro-onnx',
   summary='The Episode 1 hook read by af_heart and a principle line read by am_michael, each with a timing file for every sentence.',
   what='Kokoro is an 82-million-parameter text-to-speech model. kokoro-onnx runs it with onnxruntime, so it needs no GPU and no internet.',
   how=['espeak-ng turns the text into phonemes (sound symbols), so the model never has to guess how letters sound.',
        'The model turns phonemes plus a 256-number voice style vector into 24 kHz audio. Same text, voice and speed give the same audio.',
        '`tools/voice.py` reads sentence by sentence, adds fixed gaps (0.28 s between sentences), and writes start and end times to a .timing.json, which the scene stage uses to time animations.'],
   install='pip install kokoro-onnx==0.6.1   # in the studio venv\n# model files kokoro-v1.0.onnx and voices-v1.0.bin in $KOKORO_DIR (studio.env)',
   steps=[('Read a line', '```bash\npython -I tools/voice.py text "Find the word quokka in this dictionary. ..." catalogue/kokoro-voice/hook_af_heart.wav --voice af_heart\n```'),
          ('Read a whole episode', '```bash\npython -I tools/voice.py scenes scripts/ep01.scenes.json $STUDIO_OUT/ep01/voice\n```\nOne WAV and one timing file per scene.')],
   imgs=[term('voice.txt', 'term_voice.png', 'Kokoro on the CPU', ['^RESULT 25.1s=>3x faster than real time', '^MEASURE=>0.6 GB peak RAM']),
         waves([('$T/hook_af_heart.wav', 'af_heart - Episode 1 hook (25.1 s)', '3B82F6'), ('$T/principle_am_michael.wav', 'am_michael - principle line (8.2 s)', '8B5CF6')],
               'waves.png', 'Two voices - pauses between sentences are fixed and timed')],
   pics=[('term_voice.png', 'The real transcript'), ('waves.png', 'The two narration files as waveforms')],
   labels=['kokoro-voice'],
   measured='25.1 s of speech in 8.2 s (3.06x real time), 0.6 GB peak; the model loads in 0.7 s.',
   went=['Nothing failed. The finn skills suggest edge-tts or ElevenLabs; both are online services and were not used.'],
   good='local, free, steady quality, timings for sync', bad='no direction of emphasis; occasional respelling needed', types='all narration'),
 'stable-audio': dict(
   title='Make a music cue and sound effects with Stable Audio on the CPU', tool='Stable Audio 3 Small, ONNX fp16 (music and sfx models), onnxruntime CPU',
   group='Audio: music and effects', lic='Stability AI Community License: free under US$1M yearly revenue, needs the free registration for commercial use, credit "Powered by Stability AI". Text encoder also under the Gemma Terms of Use.',
   verdict='Good short cues and clean one-shot effects from text, offline. Weak spot: 3.8 GB peak RAM, so it must run alone; licence needs the owner to register.',
   hero='audio.png', clip='cue_ep01_curious.wav', repo='https://huggingface.co/stabilityai',
   summary='A 20 s curious underscore for Episode 1 and two effects (whoosh, chime), each from a prompt and a seed.',
   what='Stable Audio is a text-to-audio diffusion model. The small ONNX build runs on the CPU in under half a minute for 20 s of music.',
   how=['It starts from random noise in a compressed latent space and removes noise step by step, steered by the prompt (turned into numbers by a text encoder).',
        'A decoder turns the finished latent into a 44.1 kHz waveform.',
        'The seed fixes the starting noise, so prompt + seed + length give the same sound every time. Effects are made 5 s long and the event is cut out.'],
   install='# model folders: SA_MUSIC_DIR and SA_SFX_DIR in studio.env (fp16 ONNX)\npython -I tools/sa_audio.py music "<prompt>" 20 out.wav --seed 11',
   steps=[('Music', '```bash\npython -I tools/sa_audio.py music "curious playful explainer underscore, pizzicato strings and soft marimba, 96 BPM, no vocals" 20 catalogue/stable-audio/cue_ep01_curious.wav\n```'),
          ('Effects', '```bash\npython -I tools/sa_audio.py sfx "soft airy whoosh ..." 1.0 catalogue/stable-audio/sfx_whoosh.wav --seed 3\n```')],
   imgs=[term('audio.txt', 'term_audio.png', 'Stable Audio on the CPU', ['^RESULT music=>20 s of music - 12 s to generate', 'sa-music-20s=>3.8 GB peak - run it alone']),
         waves([('$T/cue_ep01_curious.wav', 'music cue - 20 s', '2EC4B6'), ('$T/sfx_whoosh.wav', 'sfx whoosh - 1.0 s', 'F97316'), ('$T/sfx_chime.wav', 'sfx chime - 1.6 s', 'F5B731')],
               'audio.png', 'One prompt and one seed per sound')],
   pics=[('term_audio.png', 'The real transcript'), ('audio.png', 'The cue and the two effects')],
   labels=['sa-music-20s', 'sa-sfx-whoosh', 'sa-sfx-chime'],
   measured='Music: load 8.2 s, generate 11.9 s for 20 s. Effects: about 13 s each. Peak 3.8 GB; free RAM fell to 1.06 GB, so the rule is: run it only with 4.5 GB free and nothing else heavy.',
   went=['RAM: the first music run pushed free RAM down to 1.06 GB. Now it runs alone, after a free-RAM check.'],
   good='offline, seeded, decent quality', bad='heavy RAM; licence registration; prompts need tries', types='underscores, stingers, whooshes, chimes'),
 'audio-mix': dict(
   title='Mix voice, music and effects to -14 LUFS with ffmpeg', tool='ffmpeg 9.0.2 (sidechaincompress, loudnorm two-pass)',
   group='Audio: mix', lic='ffmpeg LGPL/GPL build, run as a tool; tools/mix.py is ours',
   verdict='One command gives a broadcast-clean mix at YouTube loudness. Weak spot: the ducking settings are global, not per scene.',
   hero='lanes.png', clip='hook_mix.wav', repo='https://ffmpeg.org',
   summary='The Episode 1 hook: voice on top, music ducked under it, a whoosh and a chime, measured to -14 LUFS and -1 dBTP.',
   what='`tools/mix.py` builds one ffmpeg filter graph: it places effects at their times, ducks the music under the voice, and normalises loudness in two passes.',
   how=['Loudness is measured in LUFS, which weights frequencies the way ears do. YouTube plays at about -14 LUFS, so we mix to that.',
        'Ducking: a sidechain compressor listens to the voice and turns the music down by up to 6:1 while the voice is present (attack 40 ms, release 600 ms).',
        'Two-pass loudnorm: pass one measures the mix, pass two applies a linear gain with the measured values, so the sound is not pumped.'],
   install='# ffmpeg on PATH; nothing else',
   steps=[('Mix', '```bash\npython -I tools/mix.py --voice catalogue/kokoro-voice/hook_af_heart.wav --music catalogue/stable-audio/cue_ep01_curious.wav \\\n  --sfx 0.05:catalogue/stable-audio/sfx_whoosh.wav,9.6:catalogue/stable-audio/sfx_chime.wav --out catalogue/audio-mix/hook_mix.wav\n```')],
   imgs=[term('mix.txt', 'term_mix.png', 'Mix and measure', ['^RESULT=>-14.0 LUFS and -1.0 dBTP']),
         waves([('catalogue/kokoro-voice/hook_af_heart.wav', 'voice', '3B82F6'), ('catalogue/stable-audio/cue_ep01_curious.wav', 'music before ducking', '2EC4B6'), ('$T/hook_mix.wav', 'final mix - music ducks under the voice', '1B1F2A')],
               'lanes.png', 'Voice - music - mix')],
   pics=[('term_mix.png', 'The real transcript'), ('lanes.png', 'Voice, raw music and the final mix')],
   labels=[],
   measured='The mix of a 25 s hook takes about 2 s on the CPU. Result: integrated -14.0 LUFS, true peak -1.0 dBFS.',
   went=['Nothing failed. Music at -20 dB under the voice before ducking was the level that kept every word clear.'],
   good='repeatable; correct loudness; one command', bad='global ducking settings', types='every episode\'s final audio'),
 'threejs-toon': dict(
   title='Render a toon-shaded 3D binary search with three.js', tool='three.js 0.187.0 (WebGL2 in Chrome)',
   group='3D in the browser', lic='MIT (three.js authors)',
   verdict='Fast 3D on the laptop GPU (0.035 s a frame) with a clean cartoon look. Weak spot: no global illumination; Godot is the main 3D method.',
   hero='still_annotated.png', clip='find63_toon.mp4', repo='https://github.com/mrdoob/three.js',
   summary='Sixteen 3D tiles; binary search for 63 with toon (cel) shading and outlines, rendered frame by frame from a seek page.',
   what='three.js is a JavaScript 3D library on top of WebGL. It manages meshes, materials, lights and cameras, and renders them on the GPU.',
   how=['Toon shading: `MeshToonMaterial` looks up light intensity in a small gradient texture with 3 steps, so shading falls into flat bands instead of a smooth ramp.',
        'Outlines: three.js `OutlineEffect` draws each mesh a second time, pushed out along its normals, with only back faces in a dark colour (the inverted hull trick).',
        'seek(t) sets every position and colour from t, renders once, and capture.mjs reads the canvas.'],
   install='npm install --ignore-scripts three',
   steps=[('Render', '```bash\nbash catalogue/threejs-toon/make.sh   # runs measure.py + capture.mjs --grab canvas\n```')],
   imgs=[term('render.txt', 'term_render.png', 'three.js toon render on the GPU', ['^RESULT=>240 frames - 0.03 s each', '^MEASURE=>Wall time and peak RAM']),
         STILL.format(src='$C/raw/still_4.png', cap='Cel bands and outlines - the live range glows', out='still_annotated.png'),
         'cp $T/sheet.jpg $C/img/sheet.jpg\n'],
   pics=[('term_render.png', 'The real render transcript'), ('still_annotated.png', 'Toon-shaded frame'), ('sheet.jpg', 'Nine frames across the clip')],
   labels=['threejs-toon-gpu'],
   measured='240 frames at 0.030 to 0.035 s a frame on the Radeon iGPU, 1.07 GB peak (Chrome and ffmpeg).',
   went=['Nothing failed in the final run.'],
   good='fast; simple; huge ecosystem', bad='lighting is basic without extra work', types='3D diagrams, objects in space, quick 3D'),
}


def notes(t, d):
    how = '\n'.join(f'{i}. {x}' for i, x in enumerate(d['how'], 1))
    steps = '\n\n'.join(f'### {i}. {a}\n\n{b}' for i, (a, b) in enumerate(d['steps'], 1))
    pics = '\n\n'.join(f'![{c}](guide/img/{f})' for f, c in d['pics'])
    went = '\n'.join(f'- {x}' for x in d['went'])
    return f"""---
title: {d['title']}
summary: {d['summary']}
tool: {d['tool']}
group: {d['group']}
licence: {d['lic']}
verdict: {d['verdict']}
hero: guide/img/{d['hero']}
clip: {d['clip']}
repo: {d['repo']}
---

## What it is

{d['what']}

## How it works from first principles

{how}

## Install

```bash
{d['install']}
```

## Steps

{steps}

## Result

{pics}

## Measured here

<!-- timings: {', '.join(d['labels'])} -->
<!-- /timings -->

{d['measured']}

## What went wrong

{went}

## Licence

{d['lic']}.

## Verdict

- Strengths: {d['good']}.
- Weaknesses: {d['bad']}.
- Scene types: {d['types']}.
"""


def main():
    for t in (sys.argv[1:] or DATA):
        d = DATA[t]
        tdir = STUDIO / 'catalogue' / t
        (tdir / 'guide' / 'img').mkdir(parents=True, exist_ok=True)
        (tdir / 'NOTES.md').write_text(notes(t, d), encoding='utf-8')
        (tdir / 'guide' / 'make_images.sh').write_text(HEAD.format(t=t) + ''.join(d['imgs']) + TAIL.format(t=t), encoding='utf-8', newline='\n')
        print('notes', t)


if __name__ == '__main__':
    main()
