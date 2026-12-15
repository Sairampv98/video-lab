"""Write samples/<slug>/NOTES.md (front matter + remake steps) for each finished sample, then build its illustrated
guide with tools/guide/build_guide.py, and copy it to D:/video-studio-out/samples/guides/<slug>/.
Hand-written notes go in samples/<slug>/notes_extra.md (kept; inserted under "How it was made").
Usage: python -I samples/make_guides.py [s01 s07 ...]   (default: every sample with a final MP4)
"""
import json, shutil, subprocess as sp, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P
OUT = Path(P('STUDIO_OUT')) / 'samples'
SPEC = json.loads((HERE / 'samples.json').read_text(encoding='utf-8'))
want = sys.argv[1:]
PY = sys.executable
for s in SPEC['samples']:
    slug = s['slug']; mp4 = OUT / f'{slug}.mp4'
    if (want and s['id'] not in want) or not mp4.exists():
        continue
    d = HERE / slug; img = d / 'guide' / 'img'; img.mkdir(parents=True, exist_ok=True)
    L = float(sp.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(mp4)], capture_output=True, text=True).stdout or 0)
    for k, f in enumerate([0.2, 0.5, 0.8]):
        sp.run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{L * f:.2f}', '-i', str(mp4), '-frames:v', '1', '-vf', 'scale=1280:-2', '-q:v', '3', str(img / f'still{k + 1}.jpg')])
    if (d / 'sheet.jpg').exists(): shutil.copy2(d / 'sheet.jpg', img / 'sheet.jpg')
    st = json.loads((d / 'stats.json').read_text(encoding='utf-8')) if (d / 'stats.json').exists() else {}
    rows = '\n'.join(f"| {k} | {v['wall_s']:.1f} s | {v.get('peak_tree_ram_mb', 0)} MB |" for k, v in st.items() if isinstance(v, dict) and 'wall_s' in v)
    steps = '\n'.join(f"- `{r['name']}`: `{' '.join(r['cmd'])}`" + (f" ({r['note']})" if r.get('note') else '') for r in s.get('render', []))
    extra = (d / 'notes_extra.md').read_text(encoding='utf-8') if (d / 'notes_extra.md').exists() else ''
    tools = ', '.join(s['tools']) if isinstance(s.get('tools'), list) else str(s.get('tools', ''))
    scenes = ', '.join(c['id'] for c in s.get('scenes', []))
    md = f"""---
title: {s['id'].upper()} · {s['name']}
summary: Episode 1 sample for method {s['method']} ({scenes or 'cut from another sample'}), {L:.1f} s, 1920x1080 at 30 fps.
tool: {tools}
group: Episode 1 samples
licence: see ASSETS.md and METHODS.md
verdict: {s.get('best_for', '')}
hero: guide/img/still2.jpg
repo: D:/video-studio-out/samples/{slug}.mp4
---

## What it is

{s['name']}. Best for: {s.get('best_for', '')}.

![Frame at 20 percent](guide/img/still1.jpg)

## Remake it with one command

```bash
cd C:/Users/user/work/video-lab/studio
python -I samples/run.py {s['id']}            # audio, render, encode, sheet
```

The stages can run one at a time: `--stages audio`, `--stages render --steps <name>`, `--stages encode,sheet`.

## How it was made

### 1. Timeline from the voice

`run.py` reads the Kokoro word timings of {scenes or 'the source sample'} and resolves every named event (`w:word`, `s:i`) into `timeline.json`. Pictures and SFX are keyed to those events, so they stay in sync if the voice is re-made.

### 2. Render steps

{steps or '- (see samples.json)'}

### 3. Audio

Voice (am_michael), Stable Audio music cues {', '.join(m['cue'] for m in s.get('music', []))} and SFX on the events, ducked under the voice and mixed to -14 LUFS, -1 dBTP by `tools/mix.py`.

### 4. Check

One frame every 2 s on a contact sheet, reviewed for collisions, clipped text, focus and dead air.

![Contact sheet](guide/img/sheet.jpg)

{extra}

## Measured

| stage | time | peak RAM |
|---|---|---|
{rows}

![Frame at 80 percent](guide/img/still3.jpg)
"""
    (d / 'NOTES.md').write_text(md, encoding='utf-8')
    r = sp.run([PY, '-I', str(STUDIO / 'tools' / 'guide' / 'build_guide.py'), str(d)], capture_output=True, text=True)
    print(s['id'], 'guide', 'ok' if r.returncode == 0 else r.stderr[-400:])
    dst = OUT / 'guides' / slug
    if dst.exists(): shutil.rmtree(dst)
    shutil.copytree(d / 'guide', dst)
