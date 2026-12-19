import subprocess
import sys
import time
from pathlib import Path

import psutil

sys.path.insert(0, r'C:\Users\user\.cline\worktrees\3818f\video-lab\studio\tools\guide')
import gui  # noqa: E402

EXE = r'D:\video-studio-out\tools\effectcraft-0.26.0\effectcraft-0.26.0-windows-x64-portable\effectcraft.exe'
PROJ = r'D:\video-studio-out\round6\effectcraft\manual.ecproj'
OUT = Path(r'D:\video-studio-out\round6\proofs')

p = subprocess.Popen([EXE, PROJ], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print('started pid', p.pid, flush=True)
hwnd, title = None, ''
for _ in range(90):
    for h, name, pid in gui.windows(''):
        if pid == p.pid:
            hwnd, title = h, name
            break
    if hwnd:
        break
    time.sleep(0.5)
print('window', hwnd, repr(title), flush=True)
if hwnd:
    time.sleep(6)
    try:
        gui.u32.ShowWindow(hwnd, 9)
        gui.u32.SetForegroundWindow(hwnd)
        time.sleep(1)
        gui.grab(str(OUT / 'effectcraft_gui.png'))
        print('grabbed', flush=True)
    except Exception as e:  # noqa: BLE001
        print('grab err', e, flush=True)
    gui.u32.PostMessageW(hwnd, 0x0010, 0, 0)
    time.sleep(2)
for proc in psutil.process_iter(['name']):
    if (proc.info.get('name') or '').lower() == 'effectcraft.exe':
        try:
            proc.kill()
        except Exception:  # noqa: BLE001
            pass
print('done', flush=True)
