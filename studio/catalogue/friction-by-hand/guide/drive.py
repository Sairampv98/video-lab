"""Attach to a running GUI by window title and run actions: python -I drive.py TITLE action [args] ...
actions: shot NAME | click X Y | rclick X Y | dclick X Y | key COMBO | type TEXT | drag X0 Y0 X1 Y1 | wait S | focus | max | rect"""
import sys, time
sys.path.insert(0, 'C:/Users/user/work/video-lab/studio/tools/guide')
import gui, ctypes
from ctypes import wintypes
title = sys.argv[1]
ws = [w for w in gui.windows('') if w[2] == int(title)]
if not ws: sys.exit('no window ' + title)
import os
h = int(os.environ['HWND']) if os.environ.get('HWND') else ws[0][0]
def rect():
    r = wintypes.RECT(); gui.u32.GetWindowRect(h, ctypes.byref(r)); return r.left, r.top, r.right, r.bottom
a = sys.argv[2:]; i = 0
gui.u32.SetForegroundWindow(h); time.sleep(0.3)
while i < len(a):
    c = a[i]
    if c == 'shot': gui.grab('raw/' + a[i + 1] + '.png'); i += 2
    elif c == 'shotw':
        r = rect(); gui.grab('raw/' + a[i + 1] + '.png', bbox=(max(0, r[0]), max(0, r[1]), min(1920, r[2]), min(1080, r[3]))); i += 2
    elif c == 'click': gui.click(int(a[i + 1]), int(a[i + 2])); i += 3
    elif c == 'rclick': gui.click(int(a[i + 1]), int(a[i + 2]), 'right'); i += 3
    elif c == 'dclick': gui.click(int(a[i + 1]), int(a[i + 2]), double=True); i += 3
    elif c == 'move': gui.move(int(a[i + 1]), int(a[i + 2])); i += 3
    elif c == 'key': gui.key(a[i + 1]); i += 2
    elif c == 'type': gui.type_text(a[i + 1]); i += 2
    elif c == 'drag': gui.drag(*[int(x) for x in a[i + 1:i + 5]]); i += 5
    elif c == 'wait': time.sleep(float(a[i + 1])); i += 2
    elif c == 'focus': gui.u32.SetForegroundWindow(h); i += 1
    elif c == 'max': gui.u32.ShowWindow(h, 3); time.sleep(1); i += 1
    elif c == 'rect': print(rect()); i += 1
    else: sys.exit('bad action ' + c)
