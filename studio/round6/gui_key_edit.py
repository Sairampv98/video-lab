"""Round 6 simulated manual edits: open each asset's launcher, nudge with real keyboard input, save, close."""
import hashlib
import subprocess
import sys
import time
from pathlib import Path

import psutil

sys.path.insert(0, r'C:\Users\user\.cline\worktrees\3818f\video-lab\studio\tools\guide')
import gui  # noqa: E402

ROOT = Path(r'D:\video-studio-out\round6')
PROOFS = ROOT / 'proofs'
TASKS = [
    ('vectorcraft.exe', ROOT / 'anim' / 'card' / 'open_in_vectorcraft.cmd',
     ROOT / 'anim' / 'card' / 'master.vectorcraft', PROOFS / 'gui_round6_vectorcraft.png'),
    ('anicraft.exe', ROOT / 'anim' / 'title_anim' / 'open_in_anicraft.cmd',
     ROOT / 'anim' / 'title_anim' / 'master.anicraft', PROOFS / 'gui_round6_anicraft.png'),
]

for exe_name, launcher, master, shot in TASKS:
    h0 = hashlib.sha256(master.read_bytes()).hexdigest()
    subprocess.Popen(['cmd', '/c', str(launcher)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    hwnd, title = None, ''
    for _ in range(120):
        for h, name, pid in gui.windows(''):
            try:
                if psutil.Process(pid).name().lower() == exe_name:
                    hwnd, title = h, name
                    break
            except Exception:  # noqa: BLE001
                pass
        if hwnd:
            break
        time.sleep(0.5)
    print(exe_name, 'window:', hwnd, repr(title), flush=True)
    if not hwnd:
        continue
    time.sleep(5)
    gui.u32.ShowWindow(hwnd, 9)
    gui.u32.SetForegroundWindow(hwnd)
    time.sleep(1.5)
    gui.key('ctrl+a')
    time.sleep(0.5)
    for _ in range(5):
        gui.key('right', pause=0.08)
    time.sleep(0.5)
    gui.key('ctrl+s')
    time.sleep(2.5)
    try:
        gui.grab(str(shot))
    except Exception as e:  # noqa: BLE001
        print('grab err', e, flush=True)
    gui.u32.PostMessageW(hwnd, 0x0010, 0, 0)
    time.sleep(2.5)
    for proc in psutil.process_iter(['name']):
        if (proc.info.get('name') or '').lower() == exe_name:
            try:
                proc.kill()
            except Exception:  # noqa: BLE001
                pass
    h1 = hashlib.sha256(master.read_bytes()).hexdigest()
    print(exe_name, 'master', h0[:12], '->', h1[:12], 'changed=', h0 != h1, flush=True)
