"""What this computer has and needs for video-lab, in plain sentences (R6 of docs/REQUIREMENTS.md).

One line for each program or model: found or not, what it is for, whether it is needed, and the next step if it is missing.
Then free disk space, memory and the graphics card. It installs nothing and changes nothing. It uses only Python's own
library, so it runs before anything else is set up, on Windows and Linux.

    python -I tools/setup_check.py                 # everything
    python -I tools/setup_check.py --job JOB.json  # only what that video's stages use
    python -I tools/setup_check.py --json          # the same, for the desk's Set up page

Exit code: 0 when everything needed is there, 1 when something needed is missing.
Settings come from tools/paths.py (the environment, then studio/studio.env). Versions are checked by tools/check_pins.py.
`pipeline.py run` calls check_job() before its first stage and stops only when something needed is missing.
"""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import P, STUDIO, _env_file  # noqa: E402

REPO = STUDIO.parent
WIN = os.name == 'nt'
EXE = '.exe' if WIN else ''
BIN = REPO / 'sheet3d' / 'bin' / ('windows' if WIN else 'linux')
LOCK_MAIN = STUDIO / 'pins' / 'requirements-venv-main.lock.txt'

NEEDED, SOME, OPTIONAL = 'needed', 'some steps', 'optional'


def get_it(linux, windows):
    """The next step for a missing item on this kind of computer."""
    return windows if WIN else linux


SETUP_LINUX = 'Run `bash studio/tools/linux/setup_linux.sh`; it gets it and writes studio/studio.linux.env.'
SETUP_WIN = 'Download it as docs/GET_EVERYTHING.md section 2 says, then put its path in studio/studio.env as {env}=...'


def setting(name, default=''):
    """A setting from paths.P, or '' when it is not set anywhere."""
    try:
        return P(name, default) or ''
    except SystemExit:
        return ''


def program(value):
    """The full path of a program named by a setting (a path or a name on PATH), or None."""
    if not value:
        return None
    if any(c in value for c in '/\\'):
        p = Path(value)
        return p.as_posix() if p.is_file() else None
    w = shutil.which(value)
    return w.replace('\\', '/') if w else None


# id, name, what it is for, need, how to look, the setting that names it, the next step
ITEMS = [
    dict(id='python', name='Python', what='runs every stage', need=NEEDED, look='python', env='',
         next=get_it('Install Python 3.12 with `sudo apt install python3`.', 'Install Python 3.12 from python.org.')),
    dict(id='python_packages', name='Python packages', what='the pinned packages the stages import (numpy, the voice and so on)',
         need=NEEDED, look='packages', env='VENV_BIN',
         next=get_it(SETUP_LINUX, 'Make the venv as docs/GET_EVERYTHING.md section 7 says and put its Scripts folder in '
                                  'studio/studio.env as VENV_BIN=...')),
    dict(id='node', name='Node', what='runs the browser tools (pages, captures, the desk pictures)', need=NEEDED, look='program',
         env='NODE', default='node', next=get_it(SETUP_LINUX, 'Install Node 24 from nodejs.org.')),
    dict(id='node_packages', name='Node packages', what='puppeteer and three.js for the browser tools', need=NEEDED,
         look='node_packages', env='', next='Run `npm ci` in the studio folder.'),
    dict(id='chrome', name='Chrome', what='draws the pages, captures and pictures', need=NEEDED, look='program', env='CHROME_PATH',
         default='google-chrome', next=get_it(SETUP_LINUX, 'Install Google Chrome and put chrome.exe in studio/studio.env as CHROME_PATH=...')),
    dict(id='ffmpeg', name='ffmpeg', what='joins, grades, mixes and encodes the video', need=NEEDED, look='program', env='FFMPEG',
         default='ffmpeg', next=get_it(SETUP_LINUX, 'Install ffmpeg 9 (gyan.dev essentials) so that `ffmpeg` runs in a new terminal.')),
    dict(id='ffprobe', name='ffprobe', what='reads clip lengths and checks the finished video', need=NEEDED, look='program',
         env='FFPROBE', default='ffprobe', next=get_it(SETUP_LINUX, 'It comes with ffmpeg: install ffmpeg 9 (gyan.dev essentials).')),
    dict(id='godot', name='Godot 4.8', what='renders the 3D shots', need=NEEDED, look='program', env='GODOT',
         next=get_it(SETUP_LINUX, SETUP_WIN.format(env='GODOT'))),
    dict(id='kokoro', name='Kokoro voice', what='speaks the narration', need=NEEDED, look='kokoro', env='KOKORO_DIR',
         next=get_it(SETUP_LINUX, 'Download kokoro-v1.0.onnx and voices-v1.0.bin as docs/GET_EVERYTHING.md section 4 says, '
                                  'and put their folder in studio/studio.env as KOKORO_DIR=...')),
    dict(id='sheet3d', name='sheet3d programs', what='make the models and set pieces (sheet3d, sculta, rootcause)', need=NEEDED,
         look='sheet3d', env='', next='They come with the repo in sheet3d/bin; get them back with `git checkout -- sheet3d/bin`.'),
    dict(id='effectcraft', name='EffectCraft', what='the effects step (vfx)', need=SOME, look='program', env='EFFECTCRAFT_CLI',
         default='effectcraft-cli', next=get_it(SETUP_LINUX, SETUP_WIN.format(env='EFFECTCRAFT_CLI'))),
    dict(id='blender', name='Blender', what='model edits and MakeHuman people', need=SOME, look='program', env='BLENDER',
         default='blender', next=get_it('Install Blender 5.3 from blender.org and put its path in studio/studio.linux.env as BLENDER=...',
                                        'Install Blender 5.3 from blender.org and put blender.exe in studio/studio.env as BLENDER=...')),
    dict(id='natron', name='Natron', what='optional compositing', need=SOME, look='program', env='NATRON_RENDERER',
         default='NatronRenderer',
         next=get_it('Download Natron RB-2.6 from github.com/NatronGitHub/Natron and put NatronRenderer in '
                     'studio/studio.linux.env as NATRON_RENDERER=...', SETUP_WIN.format(env='NATRON_RENDERER'))),
    dict(id='shotcut', name='Shotcut', what='editing the joined video by hand', need=SOME, look='program', env='SHOTCUT',
         next=get_it(SETUP_LINUX, SETUP_WIN.format(env='SHOTCUT'))),
    dict(id='stable_audio', name='Stable Audio', what='new music and sound effects (without it the sounds step skips them)',
         need=OPTIONAL, look='stable_audio', env='SA_MUSIC_DIR',
         next=get_it('Run `VL_STABLE_AUDIO=1 bash studio/tools/linux/setup_linux.sh` (2.8 GB).',
                     'Download the Stable Audio models as docs/GET_EVERYTHING.md section 4 says and set SA_MUSIC_DIR and SA_SFX_DIR '
                     'in studio/studio.env.')),
    dict(id='audacity', name='Audacity', what='editing sounds by hand', need=OPTIONAL, look='program', env='AUDACITY',
         default='audacity', next='Install Audacity from audacityteam.org if you want to edit sounds by hand.'),
    dict(id='gen3d', name='TRELLIS, TripoSR, Qwen', what='large models that turn pictures into 3D; not used by a normal video',
         need=OPTIONAL, look='folder', env='GEN3D_DIR',
         next='Only with an NVIDIA card or a free Colab T4: see studio/GEN3D.md.'),
]

# what each stage command runs: script name -> {subcommand or '*': item ids}
USES = {
    'script3d.py': {'pictures': ['sheet3d'], 'models': ['sheet3d'], 'env': ['sheet3d'], 'godot': ['godot'],
                    'render': ['godot', 'ffmpeg'], 'mix': ['ffmpeg'], 'verify': ['ffmpeg', 'ffprobe'],
                    'pages': ['node', 'node_packages', 'chrome'], 'vfx': ['effectcraft', 'ffmpeg']},
    'voice.py': {'*': ['kokoro', 'python_packages']},
    'sa_library.py': {'*': ['stable_audio']},
    'join.py': {'*': ['ffmpeg']}, 'grade.py': {'*': ['ffmpeg']}, 'captions.py': {'*': ['ffmpeg']},
    'deliver.py': {'*': ['ffmpeg', 'ffprobe']}, 'thumbnail.py': {'*': ['ffmpeg']}, 'sfx_cuts.py': {'*': ['ffmpeg']},
    'capture.mjs': {'*': ['node', 'node_packages', 'chrome']}, 'pages.py': {'*': ['node', 'node_packages', 'chrome']},
    'vfx.py': {'*': ['effectcraft', 'ffmpeg']},
}
# words in a stage's "tool" field
TOOL_WORDS = {'godot': 'godot', 'ffmpeg': 'ffmpeg', 'kokoro': 'kokoro', 'blender': 'blender', 'effectcraft': 'effectcraft',
              'natron': 'natron', 'chrome': 'chrome', 'shotcut': 'shotcut'}


def norm(name):
    return re.sub(r'[-_.]+', '-', name).lower()


def look(item):
    """(found, where) for one item."""
    kind, env = item['look'], item['env']
    if kind == 'python':
        return True, sys.executable.replace('\\', '/')
    if kind == 'program':
        where = program(setting(env, item.get('default', '')))
        return bool(where), where or ''
    if kind == 'node_packages':
        nm = STUDIO / 'node_modules'
        ok = (nm / 'puppeteer-core').is_dir() and (nm / 'three').is_dir()
        return ok, nm.as_posix() if ok else ''
    if kind == 'sheet3d':
        names = [('SHEET3D', 'sheet3d'), ('SCULTA', 'sculta'), ('ROOTCAUSE', 'rootcause')]
        missing = [n for env_, n in names if not program(setting(env_, str(BIN / f'{n}{EXE}')))]
        return not missing, ('missing: ' + ', '.join(missing)) if missing else BIN.as_posix()
    if kind == 'kokoro':
        d = setting(env)
        ok = bool(d) and Path(d, 'kokoro-v1.0.onnx').is_file() and Path(d, 'voices-v1.0.bin').is_file()
        return ok, d if ok else ''
    if kind == 'stable_audio':
        d = setting('SA_MUSIC_DIR')
        ok = bool(d) and Path(d, 'dit.onnx').is_file()
        return ok, d if ok else ''
    if kind == 'folder':
        d = setting(env)
        return bool(d) and Path(d).is_dir(), d if d and Path(d).is_dir() else ''
    if kind == 'packages':
        return packages()
    raise ValueError(kind)


def packages():
    """Are the pinned packages of the main venv installed? Asks that venv's Python, or this one."""
    if not LOCK_MAIN.is_file():
        return True, 'no pin list'
    want = {norm(m.group(1)) for m in re.finditer(r'^([A-Za-z0-9_.\-]+)==', LOCK_MAIN.read_text(encoding='utf-8'), re.M)}
    vb = setting('VENV_BIN')
    py = Path(vb) / ('python.exe' if WIN else 'python') if vb else None
    py = str(py) if py and py.is_file() else sys.executable
    code = 'import importlib.metadata as m,json;print(json.dumps([d.metadata["Name"] for d in m.distributions()]))'
    try:
        r = subprocess.run([py, '-I', '-c', code], capture_output=True, text=True, timeout=60)
        have = {norm(n) for n in json.loads(r.stdout or '[]') if n}
    except (OSError, ValueError, subprocess.SubprocessError):
        have = set()
    missing = sorted(want - have)
    if missing:
        return False, f'{len(missing)} of {len(want)} missing, such as {", ".join(missing[:3])}'
    return True, py.replace('\\', '/')


# ---- the computer itself

def disk(path):
    p = Path(path)
    while not p.exists() and p != p.parent:
        p = p.parent
    try:
        return shutil.disk_usage(p).free
    except OSError:
        return None


def memory():
    """(total, available) in bytes, or (None, None)."""
    try:
        if WIN:
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [('len', ctypes.c_ulong), ('load', ctypes.c_ulong), ('total', ctypes.c_ulonglong),
                            ('avail', ctypes.c_ulonglong), ('tp', ctypes.c_ulonglong), ('ap', ctypes.c_ulonglong),
                            ('tv', ctypes.c_ulonglong), ('av', ctypes.c_ulonglong), ('ae', ctypes.c_ulonglong)]
            m = MS(); m.len = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.total, m.avail
        info = dict(line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines() if ':' in line)
        kb = lambda k: int(info[k].split()[0]) * 1024  # noqa: E731
        return kb('MemTotal'), kb('MemAvailable')
    except (OSError, KeyError, ValueError, AttributeError):
        return None, None


def graphics():
    """Names of the graphics cards that can be found without extra programs, and whether one is NVIDIA."""
    names = []
    try:
        if shutil.which('nvidia-smi'):
            r = subprocess.run(['nvidia-smi', '--query-gpu=name', '--format=csv,noheader'], capture_output=True, text=True, timeout=20)
            names += [n.strip() for n in r.stdout.splitlines() if n.strip()]
        if WIN and not names:
            r = subprocess.run(['powershell', '-NoProfile', '-Command', '(Get-CimInstance Win32_VideoController).Name'],
                               capture_output=True, text=True, timeout=30)
            names += [n.strip() for n in r.stdout.splitlines() if n.strip()]
        elif not WIN and not names:
            vendors = {'0x10de': 'NVIDIA', '0x1002': 'AMD', '0x8086': 'Intel'}
            for v in sorted(Path('/sys/class/drm').glob('card*/device/vendor')):
                names.append(vendors.get(v.read_text().strip(), 'a graphics card') + ' (no name without its driver tools)')
    except (OSError, subprocess.SubprocessError):
        pass
    return names, any('nvidia' in n.lower() for n in names)


GB = 1024 ** 3


def machine():
    out = setting('STUDIO_OUT')
    free = disk(out) if out else None
    total, avail = memory()
    cards, nvidia = graphics()
    lines = []
    if free is None:
        lines.append(dict(id='disk', ok=True, text='Free disk space: could not be read.'))
    else:
        ok = free >= 10 * GB
        lines.append(dict(id='disk', ok=ok, text=f'Free disk space where videos go ({out}): {free / GB:.0f} GB.'
                          + ('' if ok else ' The Windows downloads alone are 7.4 GB and a video takes a few GB: free some space first.')))
    if total is None:
        lines.append(dict(id='memory', ok=True, text='Memory: could not be read.'))
    else:
        ok = total >= 8 * GB
        lines.append(dict(id='memory', ok=ok, text=f'Memory: {total / GB:.0f} GB, {avail / GB:.0f} GB free. Tested with 16 GB.'
                          + ('' if ok else ' Close other programs before a long render.')))
    lines.append(dict(id='graphics', ok=True, text='Graphics card: ' + (', '.join(cards) if cards else 'none found')
                      + '. A normal video needs no NVIDIA card' + ('; you have one for the large optional models.' if nvidia else '.')))
    return lines


# ---- a job's stages

def job_items(job):
    """The item ids a pipeline job's stages use."""
    used = {'python'}
    for st in job.get('stages', []):
        cmd = [str(c) for c in st.get('cmd', [])]
        for i, c in enumerate(cmd):
            name = re.split(r'[/\\]', c)[-1]
            if name in USES:
                table = USES[name]
                sub = cmd[i + 1] if i + 1 < len(cmd) else ''
                used.update(table.get(sub, []) + table.get('*', []))
            for env in re.findall(r'\{env:([A-Z0-9_]+)\}', c):
                used.update(it['id'] for it in ITEMS if it['env'] == env)
        tool = str(st.get('tool') or '').lower()
        used.update(v for k, v in TOOL_WORDS.items() if k in tool)
    return used


def check(only=None):
    """Every item (or the ids in `only`) with found/where, and in a job each used item counts as needed unless optional."""
    rows = []
    for it in ITEMS:
        if only is not None and it['id'] not in only:
            continue
        found, where = look(it)
        need = it['need'] if only is None or it['need'] == OPTIONAL else NEEDED
        rows.append(dict(id=it['id'], name=it['name'], what=it['what'], need=need, found=found, where=where,
                         next='' if found else it['next']))
    order = {NEEDED: 0, SOME: 1, OPTIONAL: 2}
    rows.sort(key=lambda r: order[r['need']])
    return rows


def sentence(r):
    if r['found']:
        return f"found    {r['name']}: {r['what']}. ({r['need']}) {r['where']}"
    head = {NEEDED: 'MISSING', SOME: 'missing', OPTIONAL: 'not here'}[r['need']]
    tail = {NEEDED: 'needed', SOME: 'needed only for that step', OPTIONAL: 'optional'}[r['need']]
    extra = f" ({r['where']})" if r['where'] else ''
    return f"{head:8} {r['name']}: {r['what']}, {tail}{extra}. Next: {r['next']}"


def report(rows, lines):
    out = [sentence(r) for r in rows]
    out += [('' if m['ok'] else 'NOTE ') + m['text'] for m in lines]
    bad = [r for r in rows if r['need'] == NEEDED and not r['found']]
    out.append(f'{len(bad)} needed thing(s) missing: ' + ', '.join(r['name'] for r in bad) if bad
               else 'Everything needed is here.')
    out.append(f'Settings file: {_env_file}')
    return '\n'.join(out), bool(bad)


def check_job(job):
    """For pipeline.py: (ok, text). ok is False only when something a stage needs is missing."""
    rows = check(job_items(job))
    bad = [r for r in rows if r['need'] == NEEDED and not r['found']]
    if not bad:
        return True, ''
    return False, '\n'.join(['This video cannot start: the computer is missing what its stages need.'] +
                            [sentence(r) for r in bad] + ['Run tools/setup_check.py to see everything.'])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--job', help="a pipeline job: list only what its stages use")
    ap.add_argument('--json', action='store_true', help='print JSON (items, computer, ok) instead of sentences')
    a = ap.parse_args(argv)
    only = job_items(json.loads(Path(a.job).read_text(encoding='utf-8'))) if a.job else None
    rows = check(only)
    lines = machine()
    text, bad = report(rows, lines)
    if a.json:
        print(json.dumps(dict(items=rows, computer=lines, ok=not bad, settings=str(_env_file), system=platform.platform()), indent=1))
    else:
        print(text)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
