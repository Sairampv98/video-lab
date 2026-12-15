"""One command to make a browser-rendered catalogue asset and the raw material for its guide.

  python -I tools/make_browser_asset.py <tool> [--stills 1.5,4.0] [--cpu] [--grab screenshot|canvas] [--name clip]
                                         [--res 1920x1080] [--no-bundle]

Steps (all logged to catalogue/<tool>/guide/raw/render.txt by tools/guide/session.py):
  1. bundle catalogue/<tool>/scene.src.js -> scene.js with esbuild (resolves npm packages into one file)
  2. render the clip on the GPU (ANGLE/D3D11) through tools/measure.py + tools/capture.mjs
  3. optionally render again CPU-only (SwiftShader) for the software timing
Then it saves 1920x1080 stills (guide/raw/still_<t>.png) and a 3x3 contact sheet (guide/img/sheet.jpg).
Clips go to $STUDIO_OUT/<tool>/ (studio.env) and a copy to catalogue/<tool>/<name>.mp4.
--mode gpu|nogpu|swiftshader picks Chrome's graphics path; capture.mjs chooses one when it is left out.
"""
import argparse, os, shutil, subprocess as sp, sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P
PY = sys.executable
ap = argparse.ArgumentParser()
ap.add_argument('tool'); ap.add_argument('--stills', default='')
ap.add_argument('--cpu', action='store_true', help='also render with SwiftShader (software WebGL); DOM pages in nogpu mode are already CPU-only')
ap.add_argument('--grab', default='screenshot'); ap.add_argument('--name', default=None)
ap.add_argument('--res', default='1920x1080'); ap.add_argument('--no-bundle', action='store_true')
ap.add_argument('--page', default='scene.html'); ap.add_argument('--audio', default=None); ap.add_argument('--mode', default=None)
a = ap.parse_args()
tool = STUDIO / 'catalogue' / a.tool
name = a.name or a.tool
OUT = P('STUDIO_OUT').replace('\\', '/')
out = Path(OUT) / a.tool; out.mkdir(parents=True, exist_ok=True)
raw = tool / 'guide' / 'raw'; raw.mkdir(parents=True, exist_ok=True); (tool / 'guide' / 'img').mkdir(exist_ok=True)
page = f'catalogue/{a.tool}/{a.page}'
cmds = []
src = next((f for f in ('scene.src.js', 'scene.src.jsx', 'scene.src.tsx') if (tool / f).exists()), None)
if src and not a.no_bundle:
    # /tools/* stays a URL served by capture.mjs (shared helpers); everything else is bundled; React needs NODE_ENV defined and the JSX transform
    cmds.append(f"npx esbuild catalogue/{a.tool}/{src} --bundle --format=esm --log-level=warning --jsx=automatic "
                f"--define:process.env.NODE_ENV='\"production\"' --external:/tools/* --outfile=catalogue/{a.tool}/scene.js")
audio = (f' --audio {a.audio}' if a.audio else '') + (f' --mode {a.mode}' if a.mode else '')
mode = a.mode or ('gpu' if a.grab == 'canvas' else 'nogpu')
cmds.append(f'python -I tools/measure.py --label {a.tool}-{mode} --res {a.res} -- node tools/capture.mjs --page {page} --res {a.res} --grab {a.grab}{audio} --out {OUT}/{a.tool}/{name}.mp4')
if a.cpu:
    cmds.append(f'python -I tools/measure.py --label {a.tool}-swiftshader --res {a.res} -- node tools/capture.mjs --page {page} --res {a.res} --grab {a.grab} --cpu --out {OUT}/{a.tool}/{name}_cpu.mp4')
r = sp.run([PY, '-I', str(STUDIO / 'tools/guide/session.py'), str(raw / 'render.txt'), '--keep', r'RESULT|MEASURE|rror|page not ready|"res"', '--', *cmds], cwd=STUDIO)
txt = (raw / 'render.txt').read_text(encoding='utf-8')
print(txt)
# frames -> timings: measure.py did not know the frame count; patch the last records from RESULT lines
import json, re
res = [json.loads(m) for m in re.findall(r'RESULT (\{.*\})', txt)]
log = STUDIO / 'catalogue' / 'timings.jsonl'
lines = log.read_text(encoding='utf-8').splitlines()
for lb, rr in zip([f'{a.tool}-{mode}', f'{a.tool}-swiftshader'], res):  # first run: chosen mode; second: SwiftShader
    for i in range(len(lines) - 1, -1, -1):
        rec = json.loads(lines[i])
        if rec['label'] == lb:
            rec['frames'] = rr['frames']; rec['s_per_frame'] = round(rec['wall_s'] / rr['frames'], 4); rec['note'] = (rr.get('mode', '') + ' ' + rr.get('gpu', ''))[:90]
            lines[i] = json.dumps(rec); break
log.write_text('\n'.join(lines) + '\n', encoding='utf-8')
clip = out / f'{name}.mp4'
if clip.exists():
    shutil.copyfile(clip, tool / f'{name}.mp4')
stills = ','.join(f'{t}:{raw / ("still_" + t.replace(".", "_") + ".png")}' for t in a.stills.split(',') if t)
extra = ['--still', stills] if stills else []
sp.run(['node', 'tools/capture.mjs', '--page', page, '--res', a.res, '--grab', a.grab, *(['--mode', a.mode] if a.mode else []), '--sheet', str(tool / 'guide/img/sheet.jpg'), *extra], cwd=STUDIO)
