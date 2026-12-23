"""Runs every test file of the studio, one process each, on Windows and Linux.

    python tests/run_all.py [--jobs 4] [--logs FOLDER] [--part 1/2] [NAME ...]     NAME: only the files whose name holds it

Set STUDIO_ENV first (and MESH2MOTION_CLIPS for the ready-made clips). The log of each file goes to FOLDER. The last line says what
failed. A skipped test is not a pass: the line of its file says how many were skipped, and the log says why.
"""
import argparse
import concurrent.futures as cf
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('names', nargs='*'); ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--logs', default=str(Path(tempfile.gettempdir()) / 'studio_tests')); ap.add_argument('--part', default='1/1')
    a = ap.parse_args(); logs = Path(a.logs); logs.mkdir(parents=True, exist_ok=True)
    k, n = map(int, a.part.split('/'))
    files = sorted(HERE.glob('test_*.py'), key=lambda p: (-p.stat().st_size, p.name))
    files = [f for f in files if not a.names or any(x in f.stem for x in a.names)][k - 1::n]

    def run(f):
        cmd = [sys.executable, f'tests/{f.name}'] if f.stem == 'test_vector_bridge' else [sys.executable, '-m', 'unittest', '-v', f'tests.{f.stem}']
        t = time.time()
        try:
            r = subprocess.run(cmd, cwd=HERE.parent, env=dict(os.environ, PYTHONUTF8='1'), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, timeout=1500)
            out, rc = r.stdout.decode('utf-8', 'replace'), r.returncode
        except subprocess.TimeoutExpired as e:
            out, rc = (e.stdout or b'').decode('utf-8', 'replace') + '\nTIMEOUT', 'timeout'
        (logs / f'{f.stem}.txt').write_text(out, encoding='utf-8')
        return f.stem, rc, time.time() - t, out

    t0, bad, tests, skips = time.time(), [], 0, 0
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for done in cf.as_completed([ex.submit(run, f) for f in files]):
            name, rc, s, out = done.result()
            m, sk = re.findall(r'Ran (\d+) tests?', out), re.findall(r'skipped=(\d+)', out)
            tests += int(m[-1]) if m else 0; skips += int(sk[-1]) if sk else 0
            print(f'{"ok  " if rc == 0 else "FAIL"} {name:28} {s:6.1f}s  tests {m[-1] if m else "-":>3}  skipped {sk[-1] if sk else 0}', flush=True)
            if rc != 0:
                bad.append(name)
    print(f'total {time.time() - t0:.0f}s, {len(files)} files, {tests} tests, {skips} skipped, failed: {", ".join(sorted(bad)) or "none"}; logs in {logs}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
