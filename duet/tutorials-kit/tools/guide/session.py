"""Run commands and save a transcript for term.py (real output, never a desktop screenshot).

Usage:
  python -I session.py OUT.txt [--cwd DIR] [--keep "regex"] [--tail N] -- "cmd one" "cmd two" ...
Each command runs in Git Bash (same syntax as PowerShell for python/node/ffmpeg lines); the transcript
shows it after a 'PS studio>' prompt. --keep keeps only output lines matching the regex (plus the
command lines); --tail keeps the last N output lines of each command. Exit code is shown if not 0.
"""
import argparse, os, re, subprocess as sp, time
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import P
VENV = P('VENV_BIN').replace('\\', '/')
if len(VENV) > 1 and VENV[1] == ':':          # Git Bash wants /c/... not C:/...
    VENV = '/' + VENV[0].lower() + VENV[2:]

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--cwd', default=str(Path(__file__).resolve().parents[2]))
ap.add_argument('--keep', default=None); ap.add_argument('--tail', type=int, default=0)
ap.add_argument('--prompt', default='PS studio>')
# split at '--' by hand: argparse.REMAINDER after a positional swallows the options too
argv = sys.argv[1:]
cut = argv.index('--') if '--' in argv else len(argv)
a = ap.parse_args(argv[:cut]); a.cmds = argv[cut + 1:]
cmds = a.cmds[1:] if a.cmds and a.cmds[0] == '--' else a.cmds
lines = []
for c in cmds:
    lines.append(f'{a.prompt} {c}')
    t = time.time()
    env = dict(os.environ)
    r = sp.run([P('BASH_PATH'), '-c', f'export PATH="{VENV}:$PATH"; ' + c], cwd=a.cwd, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = [l for l in (r.stdout + r.stderr).splitlines() if l.strip() and 'Fontconfig' not in l and 'notice' not in l]
    if a.keep:
        out = [l for l in out if re.search(a.keep, l)]
    if a.tail:
        out = out[-a.tail:]
    lines += out
    if r.returncode:
        lines.append(f'(exit code {r.returncode})')
    print(f'{c[:70]}... {time.time() - t:.1f}s exit {r.returncode}')
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
Path(a.out).write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('transcript', a.out, len(lines), 'lines')
