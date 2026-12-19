"""Shotcut MCP: control the Shotcut video editor from an MCP client (stdio, newline-delimited JSON-RPC 2.0).

Shotcut (GPL-3.0, open source) is the editor the video-lab editor timeline opens in (tools/editor_export.py).
This server lets an agent or a person drive the real application on Windows:

  shotcut_open(project)          launch Shotcut on a .mlt project (or focus its window if already open)
  shotcut_windows()              list Shotcut windows (hwnd, pid, title, size, foreground)
  shotcut_status()               active window: project path from the title, profile, file size/mtime
  shotcut_capture(path, size)    capture the Shotcut window to PNG (returns an image + the saved path); optional size
  shotcut_activate()             bring Shotcut to the foreground (the ALT-key trick, since this process is not foreground)
  shotcut_click(x, y, double)    click at window coordinates (same pixel space as shotcut_capture)
  shotcut_drag(x1, y1, x2, y2)   drag inside the window (resize panels, move clips, scrub)
  shotcut_keys(keys)             send key chords: "ctrl+s", "space", "s", "ctrl+z", comma-separated for several
  shotcut_save()                 Ctrl+S on the active window; reports the project file stat so a save can be verified
  shotcut_close(force)           close the Shotcut window (WM_CLOSE), wait for exit

Coordinates are physical pixels relative to the top-left of the window rectangle (the same space as the capture image).
The process sets per-monitor DPI awareness first, so GetWindowRect, the captured bitmap and SetCursorPos all agree.

Run:  python -I tools/mcp/shotcut_mcp.py        (MCP stdio; registered in cline_mcp_settings.json as "shotcut")
"""
from __future__ import annotations

import base64
import ctypes
import ctypes.wintypes as wt
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

try:                                            # physical pixels everywhere: capture, rects and pointer agree
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

TOOLS = Path(__file__).resolve().parents[1]
STUDIO = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
try:
    from paths import P
except Exception:
    P = None

VER = '1.0.0'
WINDOWS = sys.platform == 'win32'


class _NoWindowControl:
    """Stand-in for user32/gdi32 off Windows. The JSON-RPC protocol, tools/list and the helper functions still work;
    a tool that drives the Shotcut window says plainly that window control needs Windows."""

    def __init__(self, name='user32'):
        self.__dict__['_name'] = name

    def __getattr__(self, attr):
        return _NoWindowControl(f'{self._name}.{attr}')

    def __setattr__(self, attr, value):      # argtypes / restype declarations are ignored
        pass

    def __call__(self, *a, **k):
        raise RuntimeError(f'{self._name}: driving the Shotcut window needs Windows (this is {sys.platform}). '
                           'Open the .mlt in Shotcut by hand, or use tools/editor_export.py / editor_import.py.')


if WINDOWS:
    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
else:
    user32 = _NoWindowControl('user32')
    gdi32 = _NoWindowControl('gdi32')

WM_CLOSE = 0x0010
MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP = 0x0002, 0x0004
MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP = 0x0008, 0x0010
MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP = 0x0020, 0x0040
SW_RESTORE = 9
SWP_NOZORDER, SWP_NOACTIVATE, SWP_SHOWWINDOW, SWP_NOSENDCHANGING = 0x0004, 0x0010, 0x0040, 0x0400

VK = {'ctrl': 0x11, 'shift': 0x10, 'alt': 0x12, 'win': 0x5B, 'enter': 0x0D, 'return': 0x0D, 'esc': 0x1B, 'escape': 0x1B,
      'space': 0x20, 'tab': 0x09, 'backspace': 0x08, 'delete': 0x2E, 'del': 0x2E, 'insert': 0x2D, 'home': 0x24,
      'end': 0x23, 'pageup': 0x21, 'pagedown': 0x22, 'left': 0x25, 'up': 0x26, 'right': 0x27, 'down': 0x28,
      'f1': 0x70, 'f2': 0x71, 'f3': 0x72, 'f4': 0x73, 'f5': 0x74, 'f6': 0x75, 'f7': 0x76, 'f8': 0x77, 'f9': 0x78,
      'f10': 0x79, 'f11': 0x7A, 'f12': 0x7B, 'minus': 0xBD, 'plus': 0xBB}


def log(*a):
    print('[shotcut-mcp]', *a, file=sys.stderr, flush=True)


def _hwnd(x):
    """Normalise an int / ctypes HWND / c_void_p to wt.HWND."""
    if isinstance(x, int):
        return wt.HWND(x)
    v = getattr(x, 'value', None)
    if isinstance(v, int):
        return wt.HWND(v)
    return wt.HWND(int(x))


def _fg_hwnd():
    h = user32.GetForegroundWindow()
    return int(getattr(h, 'value', h) or 0)


class RECT(ctypes.Structure):
    _fields_ = [('left', wt.LONG), ('top', wt.LONG), ('right', wt.LONG), ('bottom', wt.LONG)]


class BMIH(ctypes.Structure):
    _fields_ = [('biSize', wt.DWORD), ('biWidth', wt.LONG), ('biHeight', wt.LONG), ('biPlanes', wt.WORD),
                ('biBitCount', wt.WORD), ('biCompression', wt.DWORD), ('biSizeImage', wt.DWORD),
                ('biXPelsPerMeter', wt.LONG), ('biYPelsPerMeter', wt.LONG), ('biClrUsed', wt.DWORD),
                ('biClrImportant', wt.DWORD)]


# ctypes prototypes with 64-bit safe handles
user32.GetForegroundWindow.restype = wt.HWND
user32.GetWindowDC.argtypes = [wt.HWND]; user32.GetWindowDC.restype = ctypes.c_void_p
user32.ReleaseDC.argtypes = [wt.HWND, ctypes.c_void_p]
user32.PrintWindow.argtypes = [wt.HWND, ctypes.c_void_p, wt.UINT]; user32.PrintWindow.restype = wt.BOOL
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(RECT)]; user32.GetWindowRect.restype = wt.BOOL
user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT]
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.SendMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]; user32.SendMessageW.restype = ctypes.c_void_p
gdi32.CreateCompatibleDC.argtypes = [ctypes.c_void_p]; gdi32.CreateCompatibleDC.restype = ctypes.c_void_p
gdi32.CreateCompatibleBitmap.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
gdi32.CreateCompatibleBitmap.restype = ctypes.c_void_p
gdi32.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]; gdi32.SelectObject.restype = ctypes.c_void_p
gdi32.GetDIBits.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wt.UINT, wt.UINT, ctypes.c_void_p, ctypes.c_void_p, wt.UINT]
gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
gdi32.DeleteDC.argtypes = [ctypes.c_void_p]


# ---------------------------------------------------------------------------------------------- windows and project
def shotcut_exe():
    cands = []
    if os.environ.get('SHOTCUT'):
        cands.append(os.environ['SHOTCUT'])
    try:
        if P:
            cands.append(P('SHOTCUT', ''))
    except Exception:
        pass
    cands += ['D:/video-studio-out/tools/shotcut-26.11.15/Shotcut/shotcut.exe', 'C:/Program Files/Shotcut/shotcut.exe']
    for c in cands:
        if c and Path(c).exists():
            return str(Path(c))
    return None


def _exe_name(pid):
    try:
        import psutil
        return psutil.Process(int(pid)).name().lower()
    except Exception:
        return ''


def get_rect(hwnd):
    r = RECT()
    user32.GetWindowRect(_hwnd(hwnd), ctypes.byref(r))
    return int(r.left), int(r.top), int(r.right), int(r.bottom)


def client_origin(hwnd):
    pt = wt.POINT(0, 0)
    user32.ClientToScreen(_hwnd(hwnd), ctypes.byref(pt))
    return int(pt.x), int(pt.y)


def list_windows(only_shotcut=True):
    out = []
    fg = _fg_hwnd()
    EnumProc = (ctypes.WINFUNCTYPE if WINDOWS else ctypes.CFUNCTYPE)(ctypes.c_bool, wt.HWND, wt.LPARAM)

    def cb(h, _l):
        h = int(h)
        if user32.IsWindowVisible(wt.HWND(h)):
            n = user32.GetWindowTextLengthW(wt.HWND(h))
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(wt.HWND(h), buf, n + 1)
                title = buf.value
                pid = wt.DWORD(0)
                user32.GetWindowThreadProcessId(wt.HWND(h), ctypes.byref(pid))
                exe = _exe_name(pid.value)
                if (not only_shotcut) or ('shotcut' in exe) or ('Shotcut' in title):
                    l_, t_, r_, b_ = get_rect(h)
                    cx, cy = client_origin(h)
                    out.append({'hwnd': h, 'pid': int(pid.value), 'exe': exe, 'title': title,
                                'left': l_, 'top': t_, 'width': r_ - l_, 'height': b_ - t_,
                                'client_offset': [cx - l_, cy - t_], 'foreground': h == fg})
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    return out


def shotcut_windows():
    return [w for w in list_windows(True) if 'shotcut' in w['exe'] or 'Shotcut' in w['title']]


def pick_window(hwnd=None):
    ws = shotcut_windows()
    if hwnd is not None:
        ws = [w for w in ws if w['hwnd'] == int(hwnd)]
    if not ws:
        return None
    return next((w for w in ws if w['foreground']), ws[0])


def title_info(title):
    """'D:/x/v.mlt - 1920x1080 30.00fps 2ch - Shotcut' -> project path, profile text, untitled flag."""
    t = str(title or '')
    m = re.match(r'^(.*?) - (.*) - Shotcut$', t)
    if not m:
        return {'project': None, 'profile': None, 'untitled': t.startswith('Untitled')}
    proj, prof = m.group(1).strip(), m.group(2).strip()
    if proj.lower() == 'untitled' or not proj.lower().endswith('.mlt'):
        proj = None
    return {'project': proj, 'profile': prof, 'untitled': t.startswith('Untitled')}


def capture_window(hwnd, path):
    """PrintWindow(PW_RENDERFULLCONTENT) of one window -> PNG at `path`; returns (path, (w, h), ok)."""
    from PIL import Image
    hwnd = _hwnd(hwnd)
    l, t, r, b = get_rect(hwnd)
    w, h = max(1, r - l), max(1, b - t)
    hdc = user32.GetWindowDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mdc, bmp)
    ok = bool(user32.PrintWindow(hwnd, mdc, 2))
    bi = BMIH()
    bi.biSize = ctypes.sizeof(BMIH); bi.biWidth = w; bi.biHeight = -h; bi.biPlanes = 1; bi.biBitCount = 32
    bi.biCompression = 0
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
    gdi32.DeleteObject(bmp); gdi32.DeleteDC(mdc); user32.ReleaseDC(hwnd, hdc)
    img = Image.frombuffer('RGB', (w, h), buf, 'raw', 'BGRX', 0, 1).copy()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return str(path), [w, h], ok


# ---------------------------------------------------------------------------------------------- control
def activate_window(hwnd):
    """Bring a window to the foreground. ALT down unlocks SetForegroundWindow for a background process."""
    hwnd = _hwnd(hwnd)
    if _fg_hwnd() == (hwnd.value or 0):
        return True
    user32.ShowWindow(hwnd, SW_RESTORE)
    user32.keybd_event(0x12, 0, 0, 0)                     # ALT down
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.08)
    user32.keybd_event(0x12, 0, 2, 0)                     # ALT up
    time.sleep(0.15)
    return _fg_hwnd() == (hwnd.value or 0)


def _screen_xy(win, x, y):
    return int(win['left']) + int(round(x)), int(win['top']) + int(round(y))


def click_at(win, x, y, button='left', double=False):
    activate_window(win['hwnd'])
    sx, sy = _screen_xy(win, x, y)
    user32.SetCursorPos(sx, sy)
    time.sleep(0.08)
    down, up = {'left': (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
                'right': (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
                'middle': (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP)}.get(button, (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP))
    for _ in range(2 if double else 1):
        user32.mouse_event(down, 0, 0, 0, 0); time.sleep(0.05)
        user32.mouse_event(up, 0, 0, 0, 0); time.sleep(0.08)


def drag(win, x1, y1, x2, y2, steps=20, duration_ms=400):
    activate_window(win['hwnd'])
    sx, sy = _screen_xy(win, x1, y1)
    user32.SetCursorPos(sx, sy)
    time.sleep(0.12)
    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    time.sleep(0.1)
    step_s = max(0.01, duration_ms / 1000.0 / max(1, steps))
    for i in range(1, steps + 1):
        t = i / float(steps)
        user32.SetCursorPos(int(round(sx + (x2 - x1) * t)), int(round(sy + (y2 - y1) * t)))
        time.sleep(step_s)
    time.sleep(0.1)
    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
    time.sleep(0.15)


def _vk_for(tok):
    t = tok.strip().lower()
    if t in VK:
        return [VK[t]]
    if len(t) == 1:
        code = user32.VkKeyScanW(ord(t))
        if code != -1 and code != 0xFFFF:
            vk = code & 0xFF
            shift = (code >> 8) & 1
            return ([VK['shift'], vk] if shift else [vk])
    raise ValueError(f'unknown key {tok!r}')


def send_chord(chord):
    parts = [p for p in str(chord).split('+') if p.strip()]
    if not parts:
        return
    vks = []
    for i, p in enumerate(parts):
        seq = _vk_for(p)
        if len(seq) == 2 and i != len(parts) - 1:
            vks += seq
        else:
            vks += seq
    for vk in vks:
        user32.keybd_event(vk, 0, 0, 0); time.sleep(0.02)
    for vk in reversed(vks):
        user32.keybd_event(vk, 0, 2, 0); time.sleep(0.02)


def send_keys(keys):
    chords = [c.strip() for c in re.split(r',', str(keys or '')) if c.strip()]
    for ch in chords:
        send_chord(ch)
        time.sleep(0.06)
    return chords


def open_project(project, wait_s=25.0):
    p = Path(project).expanduser()
    if not p.exists():
        raise FileNotFoundError(f'project not found: {p}')
    p = p.resolve()
    for w in shotcut_windows():
        info = title_info(w['title'])
        if info.get('project'):
            try:
                if Path(info['project']).resolve() == p:
                    activate_window(w['hwnd'])
                    return {'reused': True, 'window': w, 'project': str(p)}
            except Exception:
                pass
    exe = shotcut_exe()
    if not exe:
        raise RuntimeError('Shotcut not found: install Shotcut 26.x and set SHOTCUT in studio.env')
    subprocess.Popen([exe, str(p)], cwd=str(Path(exe).parent), close_fds=True)
    deadline = time.time() + float(wait_s)
    while time.time() < deadline:
        for w in shotcut_windows():
            info = title_info(w['title'])
            if info.get('project'):
                try:
                    if Path(info['project']).resolve() == p:
                        return {'reused': False, 'window': w, 'project': str(p)}
                except Exception:
                    pass
        time.sleep(0.5)
    raise TimeoutError(f'Shotcut did not open {p} within {wait_s:.0f}s')


def _pid_alive(pid):
    try:
        import psutil
        return psutil.pid_exists(int(pid)) and psutil.Process(int(pid)).is_running()
    except Exception:
        return False


def close_windows(hwnd=None, force=False, wait_s=6.0):
    ws = shotcut_windows()
    if hwnd is not None:
        ws = [w for w in ws if w['hwnd'] == int(hwnd)]
    for w in ws:
        user32.PostMessageW(_hwnd(w['hwnd']), WM_CLOSE, 0, 0)
    deadline = time.time() + float(wait_s)
    while time.time() < deadline and any(_pid_alive(w['pid']) for w in ws):
        time.sleep(0.3)
    killed = []
    if force:
        for w in ws:
            if _pid_alive(w['pid']):
                try:
                    import psutil
                    psutil.Process(int(w['pid'])).kill()
                    killed.append(w['pid'])
                except Exception:
                    pass
    return {'closed': [w['hwnd'] for w in ws], 'killed': killed, 'still_running': [w['pid'] for w in ws if _pid_alive(w['pid'])]}


# ---------------------------------------------------------------------------------------------- tools
def _text(obj):
    return {'content': [{'type': 'text', 'text': json.dumps(obj, ensure_ascii=False, default=str)}]}


def _need_window(args):
    w = pick_window(args.get('hwnd'))
    if not w:
        raise RuntimeError('no Shotcut window is open: call shotcut_open with a project first')
    return w


def _shots_dir():
    try:
        if P:
            return Path(P('STUDIO_OUT')) / 'mcp-shots'
    except Exception:
        pass
    return Path(os.environ.get('TEMP', '.')) / 'shotcut-mcp'


def tool_open(a):
    return _text(open_project(a['project'], float(a.get('wait_s', 25.0))))


def tool_windows(a):
    return _text({'windows': shotcut_windows()})


def tool_status(a):
    w = pick_window(a.get('hwnd'))
    if not w:
        return _text({'running': False, 'windows': []})
    info = title_info(w['title'])
    proj = info.get('project')
    f = None
    if proj:
        try:
            st = Path(proj).stat()
            f = {'bytes': st.st_size, 'mtime': st.st_mtime,
                 'mtime_text': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(st.st_mtime))}
        except Exception:
            f = None
    return _text({'running': True, 'window': w, 'project': proj, 'profile': info.get('profile'),
                  'untitled': bool(info.get('untitled')), 'file': f, 'window_count': len(shotcut_windows())})


def tool_capture(a):
    import io
    from PIL import Image
    w = _need_window(a)
    size = a.get('size')
    old = None
    if size:
        wpx, hpx = int(size[0]), int(size[1])
        old = get_rect(w['hwnd'])
        user32.SetWindowPos(wt.HWND(w['hwnd']), None, old[0], old[1], wpx, hpx,
                            SWP_NOZORDER | SWP_NOACTIVATE | SWP_SHOWWINDOW | SWP_NOSENDCHANGING)
        time.sleep(0.7)
    try:
        out = a.get('path') or str(_shots_dir() / f'shotcut_{time.strftime("%Y%m%d-%H%M%S")}.png')
        path, dim, ok = capture_window(w['hwnd'], out)
    finally:
        if old:
            user32.SetWindowPos(wt.HWND(w['hwnd']), None, old[0], old[1], old[2] - old[0], old[3] - old[1],
                                SWP_NOZORDER | SWP_NOACTIVATE | SWP_SHOWWINDOW | SWP_NOSENDCHANGING)
            time.sleep(0.35)
    img = Image.open(path).convert('RGB')
    maxw = int(a.get('max_width', 1500))
    scale = 1.0
    if img.width > maxw:
        scale = maxw / float(img.width)
        img = img.resize((maxw, int(round(img.height * scale))), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    data = base64.b64encode(buf.getvalue()).decode('ascii')
    info = {'path': path, 'window_size': dim, 'inline_size': [img.width, img.height], 'inline_scale': round(scale, 4),
            'title': w['title'], 'coordinate_space': 'window pixels (same as the inline image divided by inline_scale)', 'ok': ok}
    return {'content': [{'type': 'text', 'text': json.dumps(info, ensure_ascii=False)},
                        {'type': 'image', 'data': data, 'mimeType': 'image/png'}]}


def tool_activate(a):
    w = _need_window(a)
    ok = activate_window(w['hwnd'])
    return _text({'foreground': ok, 'hwnd': w['hwnd'], 'title': w['title']})


def tool_click(a):
    w = _need_window(a)
    click_at(w, float(a['x']), float(a['y']), str(a.get('button', 'left')), bool(a.get('double')))
    time.sleep(0.25)
    w2 = pick_window(w['hwnd']) or w
    return _text({'clicked': [a['x'], a['y']], 'button': a.get('button', 'left'), 'double': bool(a.get('double')),
                  'window': w2['title'], 'foreground': w2['foreground']})


def tool_drag(a):
    w = _need_window(a)
    drag(w, float(a['x1']), float(a['y1']), float(a['x2']), float(a['y2']),
         int(a.get('steps', 20)), int(a.get('duration_ms', 400)))
    return _text({'dragged': [a['x1'], a['y1'], a['x2'], a['y2']], 'window': w['title']})


def tool_keys(a):
    w = _need_window(a)
    ok = activate_window(w['hwnd'])
    chords = send_keys(a['keys'])
    time.sleep(0.3)
    w2 = pick_window(w['hwnd']) or w
    return _text({'sent': chords, 'activated': ok, 'window': w2['title'], 'foreground': w2['foreground']})


def tool_save(a):
    w = _need_window(a)
    info = title_info(w['title'])
    proj = info.get('project')
    before = None
    if proj and Path(proj).exists():
        before = Path(proj).stat().st_mtime_ns
    ok = activate_window(w['hwnd'])
    send_keys('ctrl+s')
    deadline = time.time() + float(a.get('wait_s', 4.0))
    after, changed = None, False
    while time.time() < deadline:
        time.sleep(0.3)
        if proj and Path(proj).exists():
            after = Path(proj).stat()
            if before is None or after.st_mtime_ns != before:
                changed = True
                time.sleep(0.5)
                after = Path(proj).stat()
                break
    res = {'activated': ok, 'project': proj, 'saved_changed': changed,
           'note': None if changed else 'Ctrl+S sent; the file mtime did not change (project had no unsaved edits, or Shotcut asked something)',
           'file': ({'bytes': after.st_size, 'mtime': after.st_mtime,
                     'mtime_text': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(after.st_mtime))} if after else None)}
    return _text(res)


def tool_close(a):
    return _text(close_windows(a.get('hwnd'), bool(a.get('force')), float(a.get('wait_s', 6.0))))


TOOL_FUNCS = {'shotcut_open': tool_open, 'shotcut_windows': tool_windows, 'shotcut_status': tool_status,
              'shotcut_capture': tool_capture, 'shotcut_activate': tool_activate, 'shotcut_click': tool_click,
              'shotcut_drag': tool_drag, 'shotcut_keys': tool_keys, 'shotcut_save': tool_save, 'shotcut_close': tool_close}

HWND_PROP = {'hwnd': {'type': 'integer', 'description': 'Shotcut window handle; default: the active/first Shotcut window'}}


def _schema(props=None, required=None):
    return {'type': 'object', 'properties': props or {}, 'required': required or []}


SCHEMAS = [
    {'name': 'shotcut_open', 'description': 'Open a .mlt project in Shotcut (launches Shotcut, or focuses the window if '
     'that project is already open). Waits until the project title shows up.',
     'inputSchema': _schema({'project': {'type': 'string', 'description': 'path to the .mlt file'},
                             'wait_s': {'type': 'number', 'description': 'max seconds to wait for the window (default 25)'}},
                            ['project'])},
    {'name': 'shotcut_windows', 'description': 'List Shotcut windows: hwnd, pid, title, position, size, foreground.',
     'inputSchema': _schema()},
    {'name': 'shotcut_status', 'description': 'Active Shotcut window: title, project path parsed from the title, profile '
     'string, and the project file size/mtime (so a save can be verified).', 'inputSchema': _schema(HWND_PROP)},
    {'name': 'shotcut_capture', 'description': 'Capture the Shotcut window to a PNG file and return it as an image. '
     'Coordinates in the rest of the tools use the same pixel space as this image (window pixels). Optional size '
     '[w, h] temporarily resizes the window (can go beyond the screen) to capture more of the timeline.',
     'inputSchema': _schema({**HWND_PROP, 'path': {'type': 'string', 'description': 'PNG path (default: $STUDIO_OUT/mcp-shots/...)'},
                             'size': {'type': 'array', 'items': {'type': 'integer'}, 'minItems': 2, 'maxItems': 2,
                                      'description': 'temporary window size [width, height] in pixels'},
                             'max_width': {'type': 'integer', 'description': 'inline image max width (default 1500)'}})},
    {'name': 'shotcut_activate', 'description': 'Bring the Shotcut window to the foreground (ALT-key activation).',
     'inputSchema': _schema(HWND_PROP)},
    {'name': 'shotcut_click', 'description': 'Click at window coordinates (x, y) in the captured image space.',
     'inputSchema': _schema({**HWND_PROP, 'x': {'type': 'number'}, 'y': {'type': 'number'},
                             'button': {'type': 'string', 'enum': ['left', 'right', 'middle']},
                             'double': {'type': 'boolean'}}, ['x', 'y'])},
    {'name': 'shotcut_drag', 'description': 'Drag inside the Shotcut window from (x1, y1) to (x2, y2), e.g. to resize a '
     'panel or move a clip.', 'inputSchema': _schema({**HWND_PROP, 'x1': {'type': 'number'}, 'y1': {'type': 'number'},
                                                      'x2': {'type': 'number'}, 'y2': {'type': 'number'},
                                                      'steps': {'type': 'integer'}, 'duration_ms': {'type': 'integer'}},
                                                     ['x1', 'y1', 'x2', 'y2'])},
    {'name': 'shotcut_keys', 'description': 'Send key chords to Shotcut: "ctrl+s", "space", "s", "m", "ctrl+z"; comma '
     'separate several: "ctrl+z, ctrl+z".', 'inputSchema': _schema({**HWND_PROP, 'keys': {'type': 'string'}}, ['keys'])},
    {'name': 'shotcut_save', 'description': 'Save the open project (Ctrl+S) and report whether the project file changed.',
     'inputSchema': _schema({**HWND_PROP, 'wait_s': {'type': 'number'}})},
    {'name': 'shotcut_close', 'description': 'Close Shotcut (WM_CLOSE); wait for the processes to exit. force=true '
     'kills leftovers.', 'inputSchema': _schema({**HWND_PROP, 'force': {'type': 'boolean'},
                                                 'wait_s': {'type': 'number'}})},
]


def call_tool(name, args):
    fn = TOOL_FUNCS.get(name)
    if fn is None:
        return {'content': [{'type': 'text', 'text': f'unknown tool {name!r}'}], 'isError': True}
    try:
        return fn(args or {})
    except Exception as exc:
        log('tool', name, 'failed:', repr(exc))
        return {'content': [{'type': 'text', 'text': f'{type(exc).__name__}: {exc}'}], 'isError': True}


def _send(obj):
    sys.stdout.buffer.write((json.dumps(obj, ensure_ascii=False) + '\n').encode('utf-8'))
    sys.stdout.buffer.flush()


def main():
    log('ready', 'shotcut exe:', shotcut_exe())
    for raw in sys.stdin.buffer:
        raw = raw.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw.decode('utf-8'))
        except Exception as exc:
            log('bad json:', exc)
            continue
        mid = msg.get('id')
        method = msg.get('method')
        if method is None:
            continue
        params = msg.get('params') or {}
        try:
            if method == 'initialize':
                _send({'jsonrpc': '2.0', 'id': mid,
                       'result': {'protocolVersion': params.get('protocolVersion') or '2024-11-05',
                                  'capabilities': {'tools': {'listChanged': False}},
                                  'serverInfo': {'name': 'shotcut', 'version': VER}}})
            elif method in ('notifications/initialized', 'initialized', 'notifications/cancelled'):
                continue
            elif method == 'ping':
                _send({'jsonrpc': '2.0', 'id': mid, 'result': {}})
            elif method == 'tools/list':
                _send({'jsonrpc': '2.0', 'id': mid, 'result': {'tools': SCHEMAS}})
            elif method == 'tools/call':
                result = call_tool(params.get('name'), params.get('arguments') or {})
                _send({'jsonrpc': '2.0', 'id': mid, 'result': result})
            elif method in ('resources/list', 'prompts/list'):
                _send({'jsonrpc': '2.0', 'id': mid, 'result': {method.split('/')[0]: []}})
            else:
                if mid is not None:
                    _send({'jsonrpc': '2.0', 'id': mid, 'error': {'code': -32601, 'message': f'method not found: {method}'}})
        except Exception as exc:
            log('handler error:', repr(exc))
            if mid is not None:
                _send({'jsonrpc': '2.0', 'id': mid, 'error': {'code': -32603, 'message': str(exc)}})


if __name__ == '__main__':
    main()



