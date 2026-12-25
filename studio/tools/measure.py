"""Run one command, time it and record the peak memory of its whole process tree.

Why: a render is often several processes (node -> Chrome -> GPU/renderer helpers, or
blender, or python -> ffmpeg). Task Manager shows them one by one; this adds them up.

How it works: every 0.25 s it walks the child processes of the command (psutil
children(recursive=True)), sums their resident set size (Windows "working set"), and
keeps the largest total. It also records the lowest free system RAM seen.

Usage:
  python -I measure.py --label threejs-toon --frames 240 [--min-free-gb 3] -- node capture.mjs ...
Appends one JSON line to studio/catalogue/timings.jsonl.
"""
import argparse, json, os, subprocess, sys, time
from datetime import datetime
import psutil

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.environ.get('STUDIO_TIMINGS') or os.path.join(os.path.dirname(HERE), 'catalogue', 'timings.jsonl')   # tests name another

ap = argparse.ArgumentParser()
ap.add_argument('--label', required=True)
ap.add_argument('--frames', type=int, default=0)
ap.add_argument('--res', default='')
ap.add_argument('--note', default='')
ap.add_argument('--min-free-gb', type=float, default=3.0)
ap.add_argument('--cwd', default=None)
ap.add_argument('cmd', nargs=argparse.REMAINDER)
a = ap.parse_args()
cmd = a.cmd[1:] if a.cmd and a.cmd[0] == '--' else a.cmd
if not cmd:
    sys.exit('give a command after --')
if cmd[0] in ('python', 'python.exe'):   # Windows would find the base interpreter first, not this venv
    cmd[0] = sys.executable

free = psutil.virtual_memory().available / 2**30
if free < a.min_free_gb:
    sys.exit(f'Only {free:.2f} GB free (< {a.min_free_gb} GB). Close something or lower resolution/threads.')

t0 = time.perf_counter()
p = subprocess.Popen(cmd, cwd=a.cwd)
root = psutil.Process(p.pid)
peak, min_free = 0, free
while p.poll() is None:
    try:
        procs = [root] + root.children(recursive=True)
    except psutil.Error:
        procs = []
    total = 0
    for q in procs:
        try:
            total += q.memory_info().rss
        except psutil.Error:
            pass
    peak = max(peak, total)
    min_free = min(min_free, psutil.virtual_memory().available / 2**30)
    time.sleep(0.25)
wall = time.perf_counter() - t0
rec = {
    'when': datetime.now().isoformat(timespec='seconds'), 'label': a.label, 'exit': p.returncode,
    'wall_s': round(wall, 2), 'frames': a.frames,
    's_per_frame': round(wall / a.frames, 4) if a.frames else None,
    'peak_tree_ram_mb': round(peak / 2**20), 'min_free_sys_gb': round(min_free, 2),
    'res': a.res, 'note': a.note, 'cmd': ' '.join(os.path.basename(c) if i == 0 else c for i, c in enumerate(cmd))[:400],
}
os.makedirs(os.path.dirname(LOG), exist_ok=True)
with open(LOG, 'a', encoding='utf-8') as f:
    f.write(json.dumps(rec) + '\n')
print('MEASURE', json.dumps({k: rec[k] for k in ('label', 'exit', 'wall_s', 's_per_frame', 'peak_tree_ram_mb', 'min_free_sys_gb')}))
sys.exit(p.returncode)
