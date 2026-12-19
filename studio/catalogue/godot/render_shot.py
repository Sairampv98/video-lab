"""Render stage: one Godot shot to a video or a PNG sequence, timed. One command line, files in, files out.

  python -I catalogue/godot/render_shot.py --shot hero --look pretty --renderer forward_plus
         [--pass beauty|alpha|depth] [--from N --to M] [--fps 24] [--res 1920x1080]
         [--format avi|png] [--out DIR] [--mp4] [--label NAME] [--shots PATH] [--extra "--sun 0.8"]

Inputs : project/ (main.gd, looks/<look>/...), the shot list JSON and its GLB (default project/assets/).
Outputs: <out>/<shot>_<look>_<renderer>_<pass>.avi, or a folder of PNG frames (lossless, with alpha for --pass alpha),
         plus .mp4 when --mp4 is given. <out> defaults to $STUDIO_OUT/godot.
Godot   : GODOT in studio.env (or the environment). Timing goes to catalogue/timings.jsonl through tools/measure.py.
Movie Maker draws every frame however slow, so the result never drops frames; with --from/--to a long shot can be
rendered in chunks and joined, so a killed run can resume.
"""
import argparse, json, re, subprocess as sp, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P, out_dir

ap = argparse.ArgumentParser()
ap.add_argument('--shot', default='hero'); ap.add_argument('--look', default='plain')
ap.add_argument('--renderer', default='forward_plus', choices=['forward_plus', 'gl_compatibility', 'mobile'])
ap.add_argument('--pass', dest='pass_', default='beauty', choices=['beauty', 'alpha', 'depth'])
ap.add_argument('--from', dest='from_', type=int); ap.add_argument('--to', type=int)
ap.add_argument('--fps', type=int, default=None); ap.add_argument('--res', default='1920x1080')
ap.add_argument('--format', default='avi', choices=['avi', 'png']); ap.add_argument('--out', default=None)
ap.add_argument('--mp4', action='store_true'); ap.add_argument('--label', default=None)
ap.add_argument('--shots', default=None); ap.add_argument('--extra', default='')
a = ap.parse_args()

spec = json.loads(Path(a.shots or HERE / 'project/assets/shots_ep01.json').read_text(encoding='utf-8'))
shot = next(s for s in spec['shots'] if s['id'] == a.shot)
fps = a.fps or shot['fps']
name = f'{a.shot}_{a.look}_{a.renderer}_{a.pass_}'
out = Path(a.out) if a.out else out_dir('godot')
out.mkdir(parents=True, exist_ok=True)
if a.format == 'png':
    seq = out / name; seq.mkdir(exist_ok=True)
    movie = seq / 'frame.png'                       # Movie Maker numbers them frame00000000.png, ...
else:
    movie = out / f'{name}.avi'
user = ['--shot', a.shot, '--look', a.look, '--pass', a.pass_]
if a.from_: user += ['--from', str(a.from_)]
if a.to: user += ['--to', str(a.to)]
if a.shots: user += ['--shots', a.shots]
user += a.extra.split()
# --quit-after: a safety net, so a script error can never leave Godot running forever (it would wait for frames)
guard = (a.to or shot['frames']) - (a.from_ or 1) + 1 + 60
cmd = [P('GODOT'), '--path', str(HERE / 'project'), '--rendering-method', a.renderer, '--write-movie', str(movie),
       '--fixed-fps', str(fps), '--resolution', a.res, '--quit-after', str(guard), '--', *user]
label = a.label or f'godot-{a.renderer}-{a.look}-{a.shot}' + ('' if a.pass_ == 'beauty' else f'-{a.pass_}')
r = sp.run([sys.executable, '-I', str(STUDIO / 'tools/measure.py'), '--label', label, '--res', a.res, '--', *cmd],
           capture_output=True, text=True, encoding='utf-8', errors='replace')
log = r.stdout + r.stderr
keep = [l for l in log.splitlines() if re.search(r'Using Device|recording movie|^shot |frames at|recorded in|render time|Encoding time|MEASURE|ERROR|SCRIPT ERROR', l)]
print('\n'.join(keep))
m = re.search(r'(\d+) frames at (\d+) FPS', log)
frames = int(m.group(1)) if m else 0
# put the frame count and Godot's own GPU/CPU split into the timing record
lines = (STUDIO / 'catalogue/timings.jsonl').read_text(encoding='utf-8').splitlines()
for i in range(len(lines) - 1, -1, -1):
    rec = json.loads(lines[i])
    if rec['label'] == label:
        rec['frames'] = frames
        rec['s_per_frame'] = round(rec['wall_s'] / frames, 4) if frames else None
        gpu = re.search(r'GPU render time: [\d.]+ seconds \(average: ([\d.]+) ms/frame\)', log)
        enc = re.search(r'Encoding time: [\d.]+ seconds \(average: ([\d.]+) ms/frame\)', log)
        dev = re.search(r'(Vulkan [\d.]+|OpenGL API [\d.]+|D3D12[^-]*) .*?Using Device[^:]*: (.*)', log)
        rec['note'] = ' '.join(x for x in [dev.group(1) + ', ' + dev.group(2).strip() if dev else '',
                               f'GPU {gpu.group(1)} ms/f' if gpu else '', f'encode {enc.group(1)} ms/f' if enc else ''] if x)
        lines[i] = json.dumps(rec); break
(STUDIO / 'catalogue/timings.jsonl').write_text('\n'.join(lines) + '\n', encoding='utf-8')
if a.mp4 and frames:
    mp4 = out / f'{name}.mp4'
    src = ['-framerate', str(fps), '-i', str(seq / 'frame%08d.png')] if a.format == 'png' else ['-i', str(movie)]
    sp.run(['ffmpeg', '-v', 'error', '-y', *src, '-an', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p',
            '-threads', '4', '-movflags', '+faststart', str(mp4)], check=True)
    print('RESULT', json.dumps({'mp4': str(mp4), 'frames': frames}))
print('RESULT', json.dumps({'out': str(movie if a.format == 'avi' else seq), 'frames': frames, 'label': label}))
if frames == 0:     # Godot can exit 0 without rendering (no display server, script error): never report that as success
    sys.exit('render_shot: Godot recorded 0 frames. Check the ERROR lines above'
             + (' (on Linux with no screen, point GODOT at tools/linux/godot-xvfb.sh)' if sys.platform.startswith('linux') else ''))
