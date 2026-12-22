"""Version lock for the video-lab toolchain.

Every tool, venv, npm package and model the pipeline depends on is pinned in studio/VERSIONS.lock.json by
exact version and sha256. An automatic update that silently changes a build breaks the measured numbers and
the golden tests, so this script is run before a round and fails on any drift.

Usage:
  <venv python> -I tools/check_pins.py              # verify the machine against the lock; exit 1 on drift
  <venv python> -I tools/check_pins.py --deep       # also sha256 the model files (slow)
  (Mesh2Motion's clips in MESH2MOTION_CLIPS are always hashed against pins/mesh2motion-clips.sha256.txt: 21 MB)
  <venv python> -I tools/check_pins.py --json       # machine-readable
  <venv python> -I tools/check_pins.py --update     # deliberately re-pin: rewrite the lock + pins/*.lock.txt

See studio/PINS.md for the policy.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P  # noqa: E402

LOCK = STUDIO / 'VERSIONS.lock.json'
PINS = STUDIO / 'pins'

# how to extract the clean version token from a probe's output
VERSION_RE = {
    'godot': r'(\d+\.\d+[^\s]*)',
    'blender': r'Blender\s+(\d+\.\d+\.\d+)',
    'melt': r'melt\.exe\s+([\d.]+)',
    'ffmpeg': r'ffmpeg version (\S+)',
    'ffprobe': r'ffprobe version (\S+)',
    'node': r'v?(\d+\.\d+\.\d+)',
    'npm': r'(\d+\.\d+\.\d+)',
    'gpp': r'(\d+\.\d+\.\d+)',
    'clang': r'clang version (\d+\.\d+\.\d+)',
    'cmake': r'cmake version (\d+\.\d+\.\d+)',
    'ninja': r'([\d.]+)',
}


def sha256(path, buf=1 << 20):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while True:
            b = f.read(buf)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def run(args, timeout=40):
    if args and str(args[0]).lower().endswith(('.cmd', '.bat')):
        args = ['cmd', '/c', *args]
    try:
        r = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
        return (r.stdout or '') + (r.stderr or '')
    except Exception as e:  # noqa: BLE001
        return 'ERROR: ' + str(e)


def first_match(pattern, text):
    m = re.search(pattern, text or '')
    return m.group(1) if m else None


def which_exe(name):
    w = shutil.which(name)
    return w.replace('\\', '/') if w else None


def tool_specs():
    """id -> what / path / version probe. Paths may be None when the tool is not installed."""
    so = Path(P('STUDIO_OUT'))
    choco = Path('C:/ProgramData/chocolatey/lib/ffmpeg/tools/ffmpeg/bin')

    def find(*globs):
        for g in globs:
            hits = sorted(so.glob(g))
            if hits:
                return hits[0].as_posix()
        return None

    ff = (choco / 'ffmpeg.exe').as_posix() if (choco / 'ffmpeg.exe').exists() else which_exe('ffmpeg')
    fp = (choco / 'ffprobe.exe').as_posix() if (choco / 'ffprobe.exe').exists() else which_exe('ffprobe')
    return [
        dict(id='godot', what='Godot 4.8 (Forward+ 3D renderer, Movie Maker)', path=P('GODOT').replace('\\', '/'), env='GODOT',
             probe=['--version'], licence='MIT', source='https://github.com/godotengine/godot/releases/tag/4.8-stable',
             notes='portable zip in tools/godot-4.8; console exe prints to the terminal'),
        dict(id='blender', what='Blender 5.3.1 (EEVEE / Cycles / Workbench, headless -b)', path=P('BLENDER').replace('\\', '/'), env='BLENDER',
             probe=['--version'], licence='GPL-3.0 (tool)', source='https://www.blender.org/download/',
             notes='installed in Program Files; an update rewrites the exe and the checker catches it'),
        dict(id='natron', what='Natron RB-2.6 weekly 20261212-75d0ad9 (NatronRenderer, optional comp)', path=P('NATRON_RENDERER').replace('\\', '/'),
             env='NATRON_RENDERER', probe=None, version='RB-2.6 weekly 20261212-75d0ad9', licence='GPL-2.0 (tool)',
             source='https://github.com/NatronGitHub/Natron', notes='2.5.0 crashes in -t here; use RB-2.6'),
        dict(id='shotcut', what='Shotcut 26.11.15 (assembly editor)', path='D:/video-studio-out/tools/shotcut-26.11.15/Shotcut/shotcut.exe',
             probe=None, version='26.11.15', licence='GPL-3.0 (tool)', source='https://shotcut.org/download/',
             notes='portable folder; editor bridge in EDITOR-TIMELINE-HANDOFF.md'),
        dict(id='melt', what='MLT melt 7.43 (Shotcut bundle; headless render / project parse)', path='D:/video-studio-out/tools/shotcut-26.11.15/Shotcut/melt.exe',
             probe=['--version'], licence='LGPL-2.1 (tool)', source='https://www.mltframework.org/', notes='inside the Shotcut folder'),
        dict(id='friction', what='Friction 1.0.0 (hand motion graphics; GUI only, no CLI render)', path='D:/video-studio-out/tools/friction-1.0.0/friction-1.0.0/friction.exe',
             probe=None, version='1.0.0', licence='GPL-3.0 (tool)', source='https://github.com/friction2d/friction',
             notes='portable; settings in its own config folder'),
        dict(id='ffmpeg', what='ffmpeg 9.0.2 essentials (gyan.dev) - encode, join, mix, captions, grade', path=ff,
             probe=['-version'], licence='GPL-3.0 (tool)', source='https://www.gyan.dev/ffmpeg/builds/',
             notes='chocolatey install: freeze auto-updates; PATH shim points here'),
        dict(id='ffprobe', what='ffprobe 9.0.2 (same build)', path=fp, probe=['-version'], licence='GPL-3.0 (tool)',
             source='https://www.gyan.dev/ffmpeg/builds/', notes='same chocolatey package as ffmpeg'),
        dict(id='node', what='Node.js 24.22.1 (capture.mjs, browser tools, MCP)', path=which_exe('node'), probe=['-v'], licence='MIT',
             source='https://nodejs.org/', notes='installed via nvm4w; do not run nvm install'),
        dict(id='npm', what='npm 11.19.1 (package-lock.json is the real pin)', path=which_exe('npm'), probe=['-v'], licence='Artistic-2.0',
             source='https://www.npmjs.com/', notes='npm.cmd wrapper beside node.exe'),
        dict(id='gpp', what='MinGW g++ 16.1.0 (cpp-motion-guide build)', path=which_exe('g++'), probe=['--version'], licence='GPL (tool)',
             source='https://winlibs.com/', notes='only needed to rebuild cpp-motion-guide'),
        dict(id='clang', what='clang 19.1.7 (cpp-motion-guide build)', path=which_exe('clang'), probe=['--version'], licence='Apache-2.0 (tool)',
             source='https://llvm.org/', notes=''),
        dict(id='cmake', what='cmake 4.3.3 (cpp-motion-guide build)', path=which_exe('cmake'), probe=['--version'], licence='BSD-3-Clause',
             source='https://cmake.org/', notes=''),
        dict(id='ninja', what='ninja 1.13.2 (cpp-motion-guide build)', path=which_exe('ninja'), probe=['--version'], licence='Apache-2.0',
             source='https://ninja-build.org/', notes=''),
        dict(id='filmcraft', what='FilmCraft 0.21.1 (unpacked, NOT wired: deferred)', path=find('tools/filmcraft-0.21.1/**/filmcraft.exe'),
             probe=None, version='0.21.1', licence='MIT OR Apache-2.0', source='https://github.com/storytold/filmcraft', notes='deferred per handoff'),
        dict(id='filmcraft-cli', what='FilmCraft 0.21.1 CLI (unpacked, not wired)', path=find('tools/filmcraft-0.21.1/**/filmcraft-cli.exe'),
             probe=None, version='0.21.1', licence='MIT OR Apache-2.0', source='https://github.com/storytold/filmcraft', notes='deferred'),
        dict(id='vectorcraft', what='VectorCraft 0.26.0 (vector art by hand; SVG / native JSON)', path=find('tools/vectorcraft-0.26.0/**/vectorcraft.exe'),
             probe=None, version='0.26.0', licence='MIT OR Apache-2.0', source='https://github.com/storytold/vectorcraft', notes='portable, SHA256SUMS checked'),
        dict(id='vectorcraft-cli', what='VectorCraft 0.26.0 CLI (SVG/native convert, commands, MCP)', path=find('tools/vectorcraft-0.26.0/**/vectorcraft-cli.exe'),
             probe=None, version='0.26.0', licence='MIT OR Apache-2.0', source='https://github.com/storytold/vectorcraft', notes=''),
        dict(id='anicraft', what='AniCraft 0.3.0 (2D vector animation by hand; Lottie/SVG out)', path=find('tools/anicraft-0.3.0/**/anicraft.exe'),
             probe=None, version='0.3.0', licence='MIT OR Apache-2.0', source='https://github.com/storytold/anicraft', notes='portable, SHA256SUMS checked'),
        dict(id='anicraft-cli', what='AniCraft 0.3.0 CLI (render/render-seq/run/serve/mcp)', path=find('tools/anicraft-0.3.0/**/anicraft-cli.exe'),
             probe=None, version='0.3.0', licence='MIT OR Apache-2.0', source='https://github.com/storytold/anicraft', notes=''),
        dict(id='effectcraft', what='Effectcraft 0.26.0 (motion graphics / VFX, AE-like polish)', path=find('tools/effectcraft-0.26.0/**/effectcraft.exe'),
             probe=None, version='0.26.0', licence='MIT OR Apache-2.0', source='https://github.com/storytold/effectcraft',
             notes='portable, SHA256SUMS checked; GUI + control channel, JSX scripts'),
        dict(id='effectcraft-cli', what='Effectcraft 0.26.0 CLI (exec/run/script/render-frame/render)', path=find('tools/effectcraft-0.26.0/**/effectcraft-cli.exe'),
             probe=None, version='0.26.0', licence='MIT OR Apache-2.0', source='https://github.com/storytold/effectcraft', notes='headless'),
    ]


def python_envs_spec():
    return [
        dict(id='venv-main', python='C:/Users/user/work/video-lab/.venv/Scripts/python.exe',
             what='Main studio venv: kokoro-onnx, onnxruntime, numpy, scipy, soundfile, pillow, psutil'),
        dict(id='venv-manim', python='D:/video-studio-out/venvs/manim/Scripts/python.exe',
             what='Manim CE venv (kept apart so its pins do not touch the main venv)'),
        dict(id='venv-moviepy', python='D:/video-studio-out/venvs/moviepy/Scripts/python.exe',
             what='MoviePy venv (kept apart)'),
    ]


def freeze(venv_python):
    out = run([venv_python, '-m', 'pip', 'freeze'], timeout=120)
    return sorted(l.strip() for l in out.splitlines() if l.strip() and '==' in l)


def node_section():
    node_exe = which_exe('node')
    npm_exe = which_exe('npm')
    pkg_path = STUDIO / 'package.json'
    lock_path = STUDIO / 'package-lock.json'
    pkg = json.loads(pkg_path.read_text(encoding='utf-8')) if pkg_path.exists() else {}
    deps = dict(sorted((pkg.get('dependencies') or {}).items()))
    installed = {}
    for name in deps:
        p = STUDIO / 'node_modules' / name / 'package.json'
        if p.exists():
            try:
                installed[name] = json.loads(p.read_text(encoding='utf-8')).get('version')
            except Exception:  # noqa: BLE001
                pass
    return dict(
        node_version=first_match(VERSION_RE['node'], run([node_exe, '-v'])) if node_exe else None,
        npm_version=first_match(VERSION_RE['npm'], run([npm_exe, '-v'])) if npm_exe else None,
        node_path=node_exe, npm_path=npm_exe,
        package_json_sha256=sha256(pkg_path) if pkg_path.exists() else None,
        package_lock_sha256=sha256(lock_path) if lock_path.exists() else None,
        dependencies=deps, installed=installed,
    )


def chrome_section():
    path = P('CHROME_PATH').replace('\\', '/')
    out = run(['powershell', '-NoProfile', '-Command',
               f"(Get-Item -LiteralPath '{path}').VersionInfo.ProductVersion"], timeout=25)
    return dict(path=path, version=out.strip() or None,
                note='Chrome updates itself silently; if this version changes, the capture path changed - re-test and re-pin')


def models_section():
    so = Path(P('STUDIO_OUT'))
    entries = []
    for p in sorted((so / 'models' / 'kokoro').glob('*')) if (so / 'models' / 'kokoro').exists() else []:
        if p.is_file():
            entries.append(dict(id='kokoro/' + p.name, path=p.as_posix(), size=p.stat().st_size, sha256=sha256(p)))
    # an extra the pipeline runs without: a machine that does not have it still matches the lock
    uni = Path(os.environ.get('UNIMATE_DIR') or so / 'models' / 'unimate')
    for p in sorted(uni.rglob('*')) if uni.exists() else []:
        if p.is_file() and p.suffix in ('.onnx', '.bin', '.json', '.pt', '.npy') and 'check' not in p.relative_to(uni).parts:
            entries.append(dict(id='unimate/' + p.relative_to(uni).as_posix(), path=p.as_posix(), size=p.stat().st_size, sha256=sha256(p), optional=True))
    return entries


# Mesh2Motion's CC0 clips: not in the repo (dl/ is ignored), so their names and hashes are; an optional extra
M2M = dict(id='mesh2motion', what="Mesh2Motion's ready-made clips, one folder per body (tools/clip_source.py)",
           source='https://github.com/Mesh2Motion/mesh2motion-app', commit='342da14956893dab0d2a4687588c2ce09f423e01',
           licence='CC0 1.0 (art); code MIT', env='MESH2MOTION_CLIPS', list_file='pins/mesh2motion-clips.sha256.txt')


def clips_dir():
    return Path(P('MESH2MOTION_CLIPS', str(STUDIO.parent / 'dl' / 'anim' / 'cc0_clips')))


def clip_hashes(folder):
    """{body/file: sha256} of every file under the folder"""
    return {f.relative_to(folder).as_posix(): sha256(f) for f in sorted(folder.rglob('*')) if f.is_file()}


def clips_section():
    folder = clips_dir()
    if not folder.is_dir():
        return []
    got = clip_hashes(folder)
    (STUDIO / M2M['list_file']).write_text(''.join(f'{h}  {n}\n' for n, h in got.items()), encoding='utf-8', newline='\r\n')     # as on Windows
    return [dict(M2M, path=folder.as_posix(), files=len(got), list_sha256=sha256(STUDIO / M2M['list_file']), optional=True)]


def read_list(path):
    rows = (line.split('  ', 1) for line in path.read_text(encoding='utf-8').splitlines() if line.strip())
    return {n: h for h, n in rows}


def verify_clips(lock):
    """problems and one row per pinned set of clips; a machine without them still matches"""
    problems, rows = [], []
    for c in lock.get('clips', []):
        folder, lst = clips_dir(), STUDIO / c['list_file']
        if not folder.is_dir() and c.get('optional'):
            rows.append(dict(id=c['id'], ok=True, skipped=True, version=f"{c['files']} files", detail=f'not here ({folder.as_posix()})'))
            continue
        bad = []
        if not lst.exists():
            bad.append(f"{c['list_file']} is missing")
        elif sha256(lst) != c.get('list_sha256'):
            bad.append(f"{c['list_file']} changed since the pin")
        if not folder.is_dir():
            bad.append(f'missing folder {folder.as_posix()}')
        elif lst.exists():
            want, have = read_list(lst), clip_hashes(folder)
            gone, extra = sorted(set(want) - set(have)), sorted(set(have) - set(want))
            changed = sorted(n for n in set(want) & set(have) if want[n] != have[n])
            for what, names in (('missing', gone), ('not pinned', extra), ('changed', changed)):
                if names:
                    bad.append(f"{len(names)} {what}: {', '.join(names[:4])}{' ...' if len(names) > 4 else ''}")
        problems += [f"{c['id']} clips: {b}" for b in bad]
        rows.append(dict(id=c['id'], ok=not bad, version=f"{c['files']} files", detail='; '.join(bad)))
    return problems, rows


def build_lock():
    PINS.mkdir(exist_ok=True)
    entries = []
    for s in tool_specs():
        e = dict(id=s['id'], what=s['what'], path=s.get('path'), version=s.get('version'), env=s.get('env'),
                 probe=' '.join(s['probe']) if s.get('probe') else None,
                 licence=s.get('licence'), source=s.get('source'), notes=s.get('notes', ''), exists=False, sha256=None)
        if s.get('path') and Path(s['path']).exists():
            e['exists'] = True
            e['sha256'] = sha256(s['path'])
            if s.get('probe'):
                out = run([s['path'], *s['probe']])
                e['version'] = first_match(VERSION_RE[s['id']], out) or (out.strip().splitlines()[0][:80] if out.strip() else None)
        entries.append(e)
    envs = []
    for s in python_envs_spec():
        py = s['python']
        ver = first_match(r'(\d+\.\d+\.\d+)', run([py, '--version'])) if Path(py).exists() else None
        fr = freeze(py) if Path(py).exists() else []
        fname = f'pins/requirements-{s["id"]}.lock.txt'
        (STUDIO / fname).write_text('\n'.join(fr) + '\n', encoding='utf-8')
        envs.append(dict(id=s['id'], what=s['what'], python=py, version=ver, freeze_file=fname,
                         freeze_sha256=sha256(STUDIO / fname), packages=len(fr)))
    lock = dict(
        format='video_lab_versions.v1', updated=date.today().isoformat(),
        about='Pinned toolchain for the video-lab pipeline. Nothing here is updated casually: run tools/check_pins.py before a round. Policy: PINS.md.',
        entries=entries, python_envs=envs, node=node_section(), chrome=chrome_section(), models=models_section(),
        clips=clips_section(),
        planned=[],
    )
    LOCK.write_text(json.dumps(lock, indent=1) + '\n', encoding='utf-8')
    return lock


def verify(lock, deep=False):
    problems, rows = [], []
    for e in lock.get('entries', []):
        ok, detail, skipped = True, '', False
        p = e.get('path')
        if not e.get('exists'):
            skipped = True
            if p and Path(p).exists():
                problems.append(f"{e['id']}: absent at pin time but now present ({p}) - re-pin with --update")
            rows.append(dict(id=e['id'], ok=True, skipped=True, version=e.get('version'), detail='not installed'))
            continue
        if not p or not Path(p).exists():
            problems.append(f"{e['id']}: missing file {p}")
            rows.append(dict(id=e['id'], ok=False, version=e.get('version'), detail='missing'))
            continue
        h = sha256(p)
        if h != e.get('sha256'):
            ok, detail = False, f"sha256 {h[:12]}... != locked {str(e.get('sha256'))[:12]}..."
        if ok and e.get('probe') and e.get('version'):
            out = run([p, *e['probe'].split()])
            m = first_match(VERSION_RE.get(e['id'], r'(\S+)'), out)
            if m != e['version']:
                ok, detail = False, f"version probe {m!r} != locked {e['version']!r}"
        if not ok:
            problems.append(f"{e['id']}: {detail}")
        rows.append(dict(id=e['id'], ok=ok, version=e.get('version'), detail=detail))

    for env in lock.get('python_envs', []):
        py, ok, detail = env['python'], True, ''
        if not Path(py).exists():
            ok, detail = False, 'python missing'
        else:
            ver = first_match(r'(\d+\.\d+\.\d+)', run([py, '--version']))
            if ver != env.get('version'):
                ok, detail = False, f"python {ver} != locked {env.get('version')}"
            fr_file = STUDIO / env['freeze_file']
            if ok and fr_file.exists():
                want = sorted(l.strip() for l in fr_file.read_text(encoding='utf-8').splitlines() if l.strip())
                have = freeze(py)
                if want != have:
                    added = sorted(set(have) - set(want))[:4]
                    removed = sorted(set(want) - set(have))[:4]
                    ok, detail = False, f"pip freeze changed (added {added}, removed {removed})"
            elif ok:
                ok, detail = False, f"missing {env['freeze_file']}"
        if not ok:
            problems.append(f"{env['id']}: {detail}")
        rows.append(dict(id=env['id'], ok=ok, version=env.get('version'), detail=detail))

    n = lock.get('node', {})
    n_ok, n_detail = True, ''
    nv = first_match(VERSION_RE['node'], run([which_exe('node'), '-v'])) if which_exe('node') else None
    nmpv = first_match(VERSION_RE['npm'], run([which_exe('npm'), '-v'])) if which_exe('npm') else None
    pkg = STUDIO / 'package.json'
    if nv != n.get('node_version'):
        n_ok, n_detail = False, f"node {nv} != locked {n.get('node_version')}"
    elif nmpv != n.get('npm_version'):
        n_ok, n_detail = False, f"npm {nmpv} != locked {n.get('npm_version')}"
    elif sha256(pkg) != n.get('package_json_sha256'):
        n_ok, n_detail = False, 'package.json changed'
    elif sha256(STUDIO / 'package-lock.json') != n.get('package_lock_sha256'):
        n_ok, n_detail = False, 'package-lock.json changed'
    else:
        deps = dict(sorted((json.loads(pkg.read_text(encoding='utf-8')).get('dependencies') or {}).items()))
        if deps != n.get('dependencies'):
            n_ok, n_detail = False, 'package.json dependencies changed'
        else:
            for name, ver in (n.get('installed') or {}).items():
                p2 = STUDIO / 'node_modules' / name / 'package.json'
                if p2.exists():
                    have = json.loads(p2.read_text(encoding='utf-8')).get('version')
                    if have != ver:
                        n_ok, n_detail = False, f"node_modules/{name} {have} != locked {ver}"
                        break
    if not n_ok:
        problems.append('node: ' + n_detail)
    rows.append(dict(id='node+npm', ok=n_ok, version=f"{n.get('node_version')} / npm {n.get('npm_version')}", detail=n_detail))

    c = lock.get('chrome', {})
    c_ok, c_detail = True, ''
    if c.get('path') and Path(c['path']).exists():
        hv = chrome_section().get('version')
        if hv != c.get('version'):
            c_ok, c_detail = False, f"chrome {hv} != locked {c.get('version')} (Chrome updates silently)"
    if not c_ok:
        problems.append('chrome: ' + c_detail)
    rows.append(dict(id='chrome', ok=c_ok, version=c.get('version'), detail=c_detail))

    m_ok = True
    for m in lock.get('models', []):
        p3 = Path(m['path'])
        if not p3.exists() and m.get('optional'):
            continue
        if not p3.exists():
            problems.append(f"{m['id']}: missing {p3}"); m_ok = False
        elif p3.stat().st_size != m.get('size'):
            problems.append(f"{m['id']}: size changed"); m_ok = False
        elif deep and sha256(p3) != m.get('sha256'):
            problems.append(f"{m['id']}: sha256 changed"); m_ok = False
    rows.append(dict(id='models', ok=m_ok, version=f"{len(lock.get('models', []))} files", detail='' if m_ok else 'drift'))
    more, crows = verify_clips(lock)
    return problems + more, rows + crows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--update', action='store_true', help='re-read this machine and rewrite the lock')
    ap.add_argument('--deep', action='store_true', help='also sha256 the model files')
    ap.add_argument('--json', action='store_true', help='machine-readable output')
    a = ap.parse_args()
    if a.update:
        lock = build_lock()
        print(f'PINS UPDATED {LOCK.name}: {len(lock["entries"])} tools, {len(lock["python_envs"])} venvs, '
              f'{len(lock["models"])} model files, {sum(c["files"] for c in lock["clips"])} clip files')
        return 0
    if not LOCK.exists():
        print('VERSIONS.lock.json is missing: run tools/check_pins.py --update')
        return 2
    lock = json.loads(LOCK.read_text(encoding='utf-8'))
    problems, rows = verify(lock, a.deep)
    if a.json:
        print(json.dumps(dict(ok=not problems, updated=lock.get('updated'), problems=problems, rows=rows), indent=1))
    else:
        for r in rows:
            flag = 'OK  ' if r['ok'] else 'FAIL'
            extra = f"  {r.get('detail')}" if r.get('detail') else ''
            print(f"{flag} {r['id']:16} {str(r.get('version'))[:44]:44}{extra}")
        if problems:
            print(f"\nPIN DRIFT: {len(problems)} problem(s). Read studio/PINS.md before changing anything.")
            for p in problems:
                print('  -', p)
        else:
            print(f"\nPIN OK: VERSIONS.lock.json ({lock.get('updated')}) matches this machine.")
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())

