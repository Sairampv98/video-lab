"""Render a shot built by previz2godot with Godot's Movie Maker, timed by tools/measure.py.

    python -I tools/previz2godot/render.py --project round3/pilot --shot e01-01 [--look pretty|plain|ids]
           [--from N --to M] [--fps 24] [--res 1920x1080] [--format png|avi] [--out DIR] [--name NAME]
           [--renderer forward_plus|gl_compatibility|mobile] [--extra "--sun 2.0 --no-dof"] [--min-free-gb 2]
           [--sub N [--shutter 0.5]]   motion blur: N sub-frames a frame, averaged in linear light (PNG only)

Movie Maker (--write-movie with --fixed-fps) draws every frame however slow, and shot_driver.gd seeks the shot to
frame / fps on each one, so frame n of the output is shot frame (from + n) on any machine. PNG output goes to
<out>/<name>/frameNNNNNNNN.png (lossless; Movie Maker numbers from 0), AVI to <out>/<name>.avi (MJPEG).
"""
import argparse, json, re, subprocess as sp, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
sys.path.insert(0, str(STUDIO / 'tools')); sys.path.insert(0, str(HERE))
from paths import P, out_dir  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--project', required=True); ap.add_argument('--shot', required=True)
ap.add_argument('--look', default='pretty'); ap.add_argument('--renderer', default='forward_plus')
ap.add_argument('--from', dest='from_', type=int, default=0); ap.add_argument('--to', type=int, default=None)
ap.add_argument('--fps', type=int, default=None); ap.add_argument('--res', default='1920x1080')
ap.add_argument('--format', default='png', choices=['png', 'avi']); ap.add_argument('--out', default=None)
ap.add_argument('--name', default=None); ap.add_argument('--extra', default='')
ap.add_argument('--min-free-gb', default='2.0'); ap.add_argument('--label', default=None)
ap.add_argument('--sub', type=int, default=1); ap.add_argument('--shutter', type=float, default=0.5)
ap.add_argument('--no-warm', dest='warm', action='store_false', help='do not draw (and throw away) one frame first')
a = ap.parse_args()
if a.sub > 1 and a.format != 'png':
    sys.exit('--sub works with --format png: the sub-frames are averaged in linear light')

proj = Path(a.project).resolve()
d = json.loads((proj / 'shots' / f'{a.shot}.godot.json').read_text(encoding='utf-8'))
fps = a.fps or d['fps']
last = d['frames'] - 1 if a.to is None else min(a.to, d['frames'] - 1)
n = last - a.from_ + 1
name = a.name or f'{a.shot}_{a.look}_{a.renderer}' + (f'_{a.from_:04d}-{last:04d}' if (a.from_ or a.to is not None) else '')
out = Path(a.out) if a.out else out_dir('round3/godot')
out.mkdir(parents=True, exist_ok=True)
if a.format == 'png':
    seq = out / name; seq.mkdir(parents=True, exist_ok=True)
    movie = seq / 'frame.png'
else:
    movie = out / f'{name}.avi'
# With stretch mode "viewport" a project renders at its own size and --resolution changes only the window, so the size is set there.
if not re.fullmatch(r'\d+x\d+', a.res):
    sys.exit(f'--res must be written like 1920x1080, not {a.res}')
settings = proj / 'project.godot'
if settings.exists():
    was = settings.read_bytes().decode('utf-8')
    now = was
    for side, px in zip(('width', 'height'), a.res.split('x')):
        now = re.sub(rf'(?m)^(window/size/viewport_{side}=)\d+', rf'\g<1>{px}', now)
    if now != was:                                          # only then, as other shots of this project may be starting
        part = settings.with_name(f'project.godot.{a.shot}.tmp')
        part.write_bytes(now.encode('utf-8'))
        part.replace(settings)
sub = max(1, a.sub)
cmd = [P('GODOT'), '--path', str(proj), f'res://shots/{a.shot}.tscn', '--rendering-method', a.renderer,
       '--write-movie', str(movie), '--fixed-fps', str(fps * sub), '--resolution', a.res,
       '--quit-after', str(n * sub + 31), '--', '--look', a.look, '--from', str(a.from_), '--to', str(last), *a.extra.split(),
       *(['--sub', str(sub), '--shutter', str(a.shutter)] if sub > 1 else []), *(['--warm'] if a.warm else [])]
label = a.label or f'r3-godot-{a.shot}-{a.look}'
r = sp.run([sys.executable, '-I', str(STUDIO / 'tools/measure.py'), '--label', label, '--res', a.res,
            '--min-free-gb', a.min_free_gb, '--', *cmd], capture_output=True, text=True, encoding='utf-8', errors='replace')
log = r.stdout + r.stderr
keep = [l for l in log.splitlines() if re.search(r'Using Device|frames at|recorded|MEASURE|ERROR|SCRIPT ERROR|WARNING', l)]
print('\n'.join(keep[-40:]))
if r.returncode:                                            # why, such as too little free memory to start
    print('\n'.join(l for l in log.splitlines()[-6:] if l.strip() and l not in keep))
    sys.exit(f'RENDER {name}: stopped with exit code {r.returncode}')
if a.warm and not r.returncode:              # the first frame drawn was a warm-up (shot_driver.gd --warm): throw it away
    if a.format == 'png':
        raw = sorted((out / name).glob('frame*.png'))
        if raw:
            raw[0].unlink()
            for f, p in enumerate(raw[1:]):
                p.rename(out / name / f'frame{f:08d}.png')
    elif movie.exists():                     # MJPEG: every frame stands alone, so the copy can start at the second exactly
        cut = movie.with_name(movie.stem + '.cut.avi')
        sp.run([P('FFMPEG', 'ffmpeg'), '-v', 'error', '-y', '-ss', f'{1.0 / fps:.6f}', '-i', str(movie), '-c', 'copy', str(cut)], check=True)
        cut.replace(movie)
if sub > 1 and not r.returncode:
    import subframes
    raw, made = subframes.average(out / name, sub)
    print(f'MOTION BLUR {name}: {raw} sub-frames into {made} frames ({sub} a frame, shutter {a.shutter})')
got = len(list((out / name).glob('frame*.png'))) if a.format == 'png' else None
print(f'RESULT {name}: frames {a.from_}..{last} ({n}) at {fps} fps -> {out / name if a.format == "png" else movie}'
      + (f'; {got} PNG files' if got is not None else ''))
sys.exit(r.returncode)
