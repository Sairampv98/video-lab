"""Drive a desktop window for guide screenshots (Windows, ctypes only): find, place, click, type, grab the screen.

Used for the Natron and Friction guides, where there is no headless way to show the interface. Everything is real pixels
(the process is made DPI aware first), so a 1920x1080 grab holds 1920x1080 real pixels. Mouse and keyboard are sent with SendInput
to whatever has the focus: do not touch the computer while a capture script runs, and run it only on a machine you are not using.

    from gui import App, grab
    app = App.start([exe, arg], title='Natron')         # starts the program (only processes we start are ever closed)
    app.place(0, 0, 1920, 1080); app.focus()
    click(960, 540); key('ctrl+s'); type_text('hello'); grab('out.png')
    app.close()                                          # WM_CLOSE, then kill our own process if it stays
"""
import ctypes, subprocess, time
from ctypes import wintypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()
u32 = ctypes.windll.user32

VK = {'ctrl': 0x11, 'shift': 0x10, 'alt': 0x12, 'enter': 0x0D, 'tab': 0x09, 'esc': 0x1B, 'space': 0x20, 'delete': 0x2E, 'backspace': 0x08,
      'left': 0x25, 'up': 0x26, 'right': 0x27, 'down': 0x28, 'home': 0x24, 'end': 0x23, 'pgup': 0x21, 'pgdn': 0x22, 'win': 0x5B,
      **{f'f{i}': 0x6F + i for i in range(1, 13)}}


class KB(ctypes.Structure):
    _fields_ = [('wVk', wintypes.WORD), ('wScan', wintypes.WORD), ('dwFlags', wintypes.DWORD), ('time', wintypes.DWORD), ('dwExtraInfo', ctypes.c_size_t)]


class MS(ctypes.Structure):
    _fields_ = [('dx', wintypes.LONG), ('dy', wintypes.LONG), ('mouseData', wintypes.DWORD), ('dwFlags', wintypes.DWORD), ('time', wintypes.DWORD), ('dwExtraInfo', ctypes.c_size_t)]


class _U(ctypes.Union):
    _fields_ = [('ki', KB), ('mi', MS)]


class INPUT(ctypes.Structure):
    _anonymous_ = ('u',)
    _fields_ = [('type', wintypes.DWORD), ('u', _U)]


def _send(*items):
    arr = (INPUT * len(items))(*items)
    u32.SendInput(len(items), arr, ctypes.sizeof(INPUT))


def _kb(vk=0, scan=0, up=False, uni=False):
    fl = (0x0002 if up else 0) | (0x0004 if uni else 0)
    return INPUT(type=1, ki=KB(vk, scan, fl, 0, 0))


def key(combo, pause=0.15):
    """key('ctrl+shift+s'), key('enter'), key('a')."""
    parts = [p.strip().lower() for p in combo.split('+')]
    vks = [VK.get(p, ord(p.upper()) if len(p) == 1 else 0) for p in parts]
    for v in vks: _send(_kb(v))
    for v in reversed(vks): _send(_kb(v, up=True))
    time.sleep(pause)


def type_text(s, pause=0.02):
    for ch in s:
        _send(_kb(0, ord(ch), uni=True), _kb(0, ord(ch), up=True, uni=True))
        time.sleep(pause)
    time.sleep(0.15)


def move(x, y):
    u32.SetCursorPos(int(x), int(y)); time.sleep(0.08)


def click(x, y, button='left', double=False, pause=0.35):
    move(x, y)
    d, up = {'left': (0x0002, 0x0004), 'right': (0x0008, 0x0010), 'middle': (0x0020, 0x0040)}[button]
    for _ in range(2 if double else 1):
        _send(INPUT(type=0, mi=MS(0, 0, 0, d, 0, 0))); time.sleep(0.04); _send(INPUT(type=0, mi=MS(0, 0, 0, up, 0, 0))); time.sleep(0.06)
    time.sleep(pause)


def drag(x0, y0, x1, y1, steps=14, button='left', pause=0.4):
    move(x0, y0)
    d, up = {'left': (0x0002, 0x0004), 'right': (0x0008, 0x0010), 'middle': (0x0020, 0x0040)}[button]
    _send(INPUT(type=0, mi=MS(0, 0, 0, d, 0, 0))); time.sleep(0.1)
    for i in range(1, steps + 1):
        move(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps); time.sleep(0.02)
    _send(INPUT(type=0, mi=MS(0, 0, 0, up, 0, 0))); time.sleep(pause)


def scroll(clicks, x=None, y=None):
    if x is not None: move(x, y)
    _send(INPUT(type=0, mi=MS(0, 0, ctypes.c_ulong(int(120 * clicks)).value, 0x0800, 0, 0))); time.sleep(0.3)


def grab(path, bbox=None):
    from PIL import ImageGrab
    im = ImageGrab.grab(bbox=bbox, all_screens=True).convert('RGB')
    im.save(path)
    return im.size


def windows(substr=''):
    out = []
    cb = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

    def f(h, _):
        if u32.IsWindowVisible(h):
            n = u32.GetWindowTextLengthW(h)
            if n:
                b = ctypes.create_unicode_buffer(n + 1); u32.GetWindowTextW(h, b, n + 1)
                if substr.lower() in b.value.lower():
                    pid = wintypes.DWORD(); u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
                    out.append((h, b.value, pid.value))
        return True
    u32.EnumWindows(cb(f), 0)
    return out


class App:
    def __init__(self, proc, title):
        self.proc, self.title, self.hwnd = proc, title, None

    @classmethod
    def start(cls, cmd, title, cwd=None, env=None, wait=60):
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        a = cls(p, title)
        t0 = time.time()
        while time.time() - t0 < wait:
            for h, name, pid in windows(title):
                if pid == p.pid:
                    a.hwnd = h
                    time.sleep(2.0)
                    return a
            time.sleep(0.5)
        p.kill()
        raise RuntimeError(f'no window titled {title!r} from pid {p.pid} within {wait}s')

    def refresh(self):
        for h, name, pid in windows(self.title):
            if pid == self.proc.pid:
                self.hwnd = h; return name
        return None

    def place(self, x, y, w, h):
        u32.ShowWindow(self.hwnd, 9)                       # restore
        u32.MoveWindow(self.hwnd, x, y, w, h, True); time.sleep(1.0)

    def maximize(self):
        u32.ShowWindow(self.hwnd, 3); time.sleep(1.0)

    def focus(self):
        u32.SetForegroundWindow(self.hwnd); time.sleep(0.4)

    def close(self):
        if self.hwnd:
            u32.PostMessageW(self.hwnd, 0x0010, 0, 0)
        for _ in range(20):
            if self.proc.poll() is not None: return
            time.sleep(0.5)
        self.proc.kill()                                   # our own process only
