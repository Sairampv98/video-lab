"""Runs a list of commands on a Colab runtime from the top, one at a time: python runner.py queue.txt, lines "name | command".

The file may be changed while it works. Logs go to log/NAME.txt, a line for each finished command to log/done.txt, and ready/NAME or
ready/NAME.failed says that it is over, so that two lists can wait for each other: "need a b && command" waits for the steps a and b."""
import subprocess
import sys
import time
from pathlib import Path

C = Path('/content'); Q, D = C / sys.argv[1], C / 'log/done.txt'
NEED = '''need() { for x in "$@"; do until [ -e ready/$x ] || [ -e ready/$x.failed ]; do sleep 2; done; [ -e ready/$x ] || { echo "$x failed"; return 9; }; done; }
'''
for d in ('log', 'ready', 'out'): (C / d).mkdir(exist_ok=True)
now = C / f'now_{Q.stem}.txt'
while True:
    L = [x for x in Q.read_text().splitlines() if x.strip()]
    if not L: now.write_text(''); time.sleep(3); continue
    Q.write_text('\n'.join(L[1:]) + '\n'); name, cmd = L[0].split(' | ', 1); now.write_text(name); t = time.time()
    with open(C / f'log/{name}.txt', 'w') as f: r = subprocess.run(['bash', '-c', NEED + cmd], cwd=C, stdout=f, stderr=subprocess.STDOUT).returncode
    with D.open('a') as f: f.write(f'{Q.stem} {name} {r} ({time.time() - t:.0f} s)\n')
    (C / 'ready' / (name if r == 0 else name + '.failed')).touch()
