"""Runs /content/queue.txt on a Colab runtime from the top, one line at a time: "name | command". The file may be changed while it works.

Logs go to log/NAME.txt, one line for each finished command to log/done.txt, and list.txt names the files that are ready to be fetched."""
import subprocess
import threading
import time
from pathlib import Path

C = Path('/content'); Q, D = C / 'queue.txt', C / 'log/done.txt'; D.parent.mkdir(exist_ok=True); D.touch(); Q.touch()


def listing():
    while True:
        now, rows = time.time(), []
        for d in ('out', 'log', 'wheels'):
            for f in sorted((C / d).rglob('*')):
                try:
                    if f.is_file() and 'era3d_raw' not in str(f) and 'era3d_in' not in str(f) and f.suffix != '.pt' and now - f.stat().st_mtime > 5: rows.append(f'{f.stat().st_size} {f.relative_to(C)}')
                except FileNotFoundError: pass
        t = C / 'list.tmp'; t.write_text('\n'.join(rows) + '\n'); t.replace(C / 'list.txt'); time.sleep(10)


threading.Thread(target=listing, daemon=True).start()
while True:
    L = [x for x in Q.read_text().splitlines() if x.strip()]
    if not L: (C / 'now.txt').write_text(''); time.sleep(3); continue
    Q.write_text('\n'.join(L[1:]) + '\n'); name, cmd = L[0].split(' | ', 1); t = time.time(); (C / 'now.txt').write_text(name)
    with open(C / f'log/{name.replace(" ", "_")}.txt', 'w') as f: r = subprocess.run(['bash', '-c', cmd], cwd=C, stdout=f, stderr=subprocess.STDOUT).returncode
    with D.open('a') as f: f.write(f'{name} {r} ({time.time() - t:.0f} s)\n')
