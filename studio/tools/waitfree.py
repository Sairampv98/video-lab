"""Wait until at least N GB of RAM is free (checks every 2 s), up to a time limit. Exit 0 when free, 1 on timeout.

    python -I tools/waitfree.py 3.2 --max 240 && <heavy command>
"""
import argparse, sys, time
import psutil
ap = argparse.ArgumentParser(); ap.add_argument('gb', type=float); ap.add_argument('--max', type=float, default=240)
a = ap.parse_args()
t0 = time.time()
while True:
    free = psutil.virtual_memory().available / 2**30
    if free >= a.gb:
        print(f'free {free:.2f} GB after {time.time() - t0:.0f}s'); sys.exit(0)
    if time.time() - t0 > a.max:
        print(f'still only {free:.2f} GB free after {a.max:.0f}s'); sys.exit(1)
    time.sleep(2)
