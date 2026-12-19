"""Build and verify the offline toolchain bundle for video-lab.

VERSIONS.lock.json pins the toolchain (versions, sha256, paths) but the programs and models live outside git.
This script packs them into plain .zip archives (each under GitHub's 2 GiB release-asset limit) plus a manifest
(toolchain_manifest.json + SHA256SUMS.txt), so tools/install_toolchain.ps1 can restore a Windows machine to the
pinned state without the internet. The archives are uploaded as the assets of the GitHub release
`toolchain-2026-12-19`; a copy of the manifest is committed under studio/toolchain/. See TOOLCHAIN-BUNDLE.md.

Usage:
  <venv python> -I tools/build_toolchain_bundle.py list
  <venv python> -I tools/build_toolchain_bundle.py build  --out DIR [--only a,b] [--jobs 4] [--level 1] [--force]
  <venv python> -I tools/build_toolchain_bundle.py verify --out DIR

`build` runs one child process per asset (bounded by --jobs) and merges the result into the manifest in DIR, so a
re-run with --only rebuilds just those archives.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import zipfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
REPO = STUDIO.parent

# Root folders on the pinned machine (install_toolchain.ps1 has the same list as parameters; changing one means
# re-pinning paths with check_pins.py --update, see PINS.md).
ROOTS = {
    'studio_out': ('D:/video-studio-out', 'STUDIO_OUT in studio/studio.env (tools/, venvs/, models/)'),
    'repo': (REPO.as_posix(), 'the git checkout (holds .venv and studio/node_modules)'),
    'blender_parent': ('C:/Program Files/Blender Foundation', 'parent folder of "Blender 5.3"'),
    'ffmpeg_tools': ('C:/ProgramData/chocolatey/lib/ffmpeg/tools', 'chocolatey ffmpeg package: <this>/ffmpeg/bin/ffmpeg.exe'),
    'nvm_root': ('C:/nvm4w', 'holds nodejs/ (nvm4w makes it a symlink to AppData/Local/nvm/v24.22.1)'),
    'mingw': ('C:/mingw64', 'MinGW toolchain root (bin/g++.exe, clang.EXE, cmake.EXE, ninja.EXE)'),
    'python_base': ('D:/Classroom/ExcalidrawClassroom/tools/python', 'CPython 3.12.10 base install the venvs link to'),
    'tins_video_sample': ('D:/tins-lms/video-sample', 'owner inputs folder: the two stable-audio model folders (SA_MUSIC_DIR / SA_SFX_DIR in studio.env)'),
}

PORTABLE = ('godot-4.8', 'natron-rb2.6', 'shotcut-26.11.15', 'friction-1.0.0', 'filmcraft-0.21.1',
            'vectorcraft-0.26.0', 'anicraft-0.3.0', 'effectcraft-0.26.0')
ARCHIVES = ('dl-anicraft', 'dl-effectcraft', 'dl-friction', 'dl-natron', 'dl-natron-weekly', 'dl-vectorcraft',
            'src-friction')
ASSETS = [
    dict(id='portable-tools', file='vl-portable-tools.zip', root='studio_out', dest='tools',
         what='Portable tools as extracted from their official release archives: Godot 4.8, Natron RB-2.6 '
              '(20261212-75d0ad9), Shotcut 26.11.15 + melt 7.43, Friction 1.0.0, FilmCraft 0.21.1, '
              'VectorCraft 0.26.0, AniCraft 0.3.0, Effectcraft 0.26.0',
         sources=[{'path': '{studio_out}/tools/' + d, 'prefix': d} for d in PORTABLE]),
    dict(id='release-archives', file='vl-release-archives.zip', root='studio_out', dest='tools',
         what='The original downloaded release archives with their SHA256/512 sums (dl-* and src-friction)',
         sources=[{'path': '{studio_out}/tools/' + d, 'prefix': d} for d in ARCHIVES]),
    dict(id='ffmpeg', file='vl-ffmpeg-9.0.2.zip', root='ffmpeg_tools', dest='ffmpeg',
         what='ffmpeg + ffprobe 9.0.2 essentials (gyan.dev) with presets and docs',
         sources=[{'path': '{ffmpeg_tools}/ffmpeg', 'prefix': 'ffmpeg'}]),
    dict(id='node', file='vl-node-24.22.1.zip', root='nvm_root', dest='nodejs',
         what='Node.js 24.22.1 + npm 11.19.1 (the real folder behind the nvm4w link C:/nvm4w/nodejs)',
         sources=[{'path': '@node_real', 'prefix': 'nodejs'}]),
    dict(id='blender', file='vl-blender-5.3.1.zip', root='blender_parent', dest='Blender 5.3',
         what='Blender 5.3.1 (EEVEE / Cycles / Workbench; headless -b)',
         sources=[{'path': '{blender_parent}/Blender 5.3', 'prefix': 'Blender 5.3'}]),
    dict(id='mingw64', file='vl-mingw64.zip', root='mingw', dest='',
         what='MinGW64: g++ 16.1.0, clang 19.1.7, cmake 4.3.3, ninja 1.13.2 (only needed to rebuild cpp-motion-guide)',
         sources=[{'path': '{mingw}', 'prefix': ''}]),
    dict(id='python312-base', file='vl-python312-base.zip', root='python_base', dest='',
         what='CPython 3.12.10 base install the three venvs link to (stdlib, DLLs, tcl; Lib/site-packages excluded: '
              'the venvs are created with include-system-site-packages=false)',
         exclude=['Lib/site-packages/'],
         sources=[{'path': '{python_base}', 'prefix': ''}]),
    dict(id='venv-main', file='vl-venv-main.zip', root='repo', dest='.venv',
         what='main studio venv: kokoro-onnx, onnxruntime, numpy, scipy, soundfile, pillow, psutil '
              '(pins/requirements-venv-main.lock.txt)',
         sources=[{'path': '{repo}/.venv', 'prefix': ''}]),
    dict(id='venv-manim', file='vl-venv-manim.zip', root='studio_out', dest='venvs/manim',
         what='Manim CE venv (pins/requirements-venv-manim.lock.txt)',
         sources=[{'path': '{studio_out}/venvs/manim', 'prefix': ''}]),
    dict(id='venv-moviepy', file='vl-venv-moviepy.zip', root='studio_out', dest='venvs/moviepy',
         what='MoviePy venv (pins/requirements-venv-moviepy.lock.txt)',
         sources=[{'path': '{studio_out}/venvs/moviepy', 'prefix': ''}]),
    dict(id='models-kokoro', file='vl-models-kokoro.zip', root='studio_out', dest='models', level=0,
         what='Kokoro-82M voice model: kokoro-v1.0.onnx (325,532,387 B) + voices-v1.0.bin (28,214,398 B); '
              'sha256 in VERSIONS.lock.json (stored uncompressed: ONNX barely compresses)',
         sources=[{'path': '{studio_out}/models/kokoro', 'prefix': 'kokoro'}]),
    dict(id='models-stable-audio-music', file='vl-models-stable-audio-music.zip', root='tins_video_sample', dest='',
         what='Stable Audio 3 Small Music, ONNX fp16 (moonbox pack): fp16/{dit,decoder,text_encoder}.onnx, '
              'tokenizer.json, pipeline.py, config.json + LICENSE/NOTICE/README; studio.env SA_MUSIC_DIR points at its fp16/',
         exclude=['.git/'],
         probe='stable-audio-3-small-music-ONNX-moonbox/fp16/dit.onnx',
         sources=[{'path': '{tins_video_sample}/stable-audio-3-small-music-ONNX-moonbox',
                    'prefix': 'stable-audio-3-small-music-ONNX-moonbox'}]),
    dict(id='models-stable-audio-sfx', file='vl-models-stable-audio-sfx.zip', root='tins_video_sample', dest='',
         what='Stable Audio 3 Small SFX, ONNX fp16: fp16/{dit,decoder,text_encoder}.onnx, tokenizer.json, '
              'pipeline.py, config.json + LICENSE/NOTICE/README; studio.env SA_SFX_DIR points at its fp16/ '
              '(.git/ excluded: the Hugging Face clone history is not needed)',
         exclude=['.git/'],
         probe='stable-audio-3-small-sfx-ONNX/fp16/dit.onnx',
         sources=[{'path': '{tins_video_sample}/stable-audio-3-small-sfx-ONNX',
                    'prefix': 'stable-audio-3-small-sfx-ONNX'}]),
    dict(id='node-modules', file='vl-node-modules.zip', root='repo', dest='studio',
         what='studio/node_modules for package.json + package-lock.json (the npm ci result, offline)',
         sources=[{'path': '{repo}/studio/node_modules', 'prefix': 'node_modules'}]),
]
def expand(p):
    for k, (default, _) in ROOTS.items():
        p = p.replace('{' + k + '}', default)
    return p


def sha256_file(path, chunk=8 << 20):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def resolve_source(raw):
    if raw == '@node_real':
        return Path(os.path.realpath('C:/nvm4w/nodejs'))
    return Path(expand(raw))


def excluded(rel, patterns):
    return any(rel == p.rstrip('/') or rel.startswith(p) for p in patterns)


def asset_entries(a):
    """-> [(disk_path, arcname)] sorted; raises SystemExit when a source is missing."""
    out = []
    patterns = a.get('exclude', [])
    for s in a['sources']:
        src = resolve_source(s['path'])
        if not src.exists():
            raise SystemExit('source missing: %s' % src)
        prefix = s.get('prefix', '')
        if src.is_file():
            out.append((str(src), prefix or src.name))
            continue
        for r, dirs, files in os.walk(src):
            rel = os.path.relpath(r, src).replace('\\', '/')
            rel = '' if rel == '.' else rel
            dirs[:] = sorted(d for d in dirs if not excluded((rel + '/' if rel else '') + d + '/', patterns))
            for f in sorted(files):
                relfile = (rel + '/' + f) if rel else f
                if excluded(relfile, patterns):
                    continue
                arc = (prefix + '/' + relfile) if prefix else relfile
                out.append((os.path.join(r, f), arc))
    return out


def build_asset(a, out_dir, level):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    zpath = out / a['file']
    tmp = zpath.with_suffix('.zip.part')
    t0 = time.time()
    entries = asset_entries(a)
    lvl = a.get('level', level)
    kw = {'compresslevel': lvl} if lvl else {}
    comp = zipfile.ZIP_STORED if lvl == 0 else zipfile.ZIP_DEFLATED
    raw = 0
    with zipfile.ZipFile(tmp, 'w', comp, **kw) as z:
        for disk, arc in entries:
            raw += os.path.getsize(disk)
            z.write(disk, arc)
    os.replace(tmp, zpath)
    rec = dict(id=a['id'], file=a['file'], root=a['root'], dest=a['dest'], what=a['what'], probe=a.get('probe'),
               bytes=zpath.stat().st_size, sha256=sha256_file(zpath), entries=len(entries),
               uncompressed_bytes=raw, seconds=round(time.time() - t0, 1))
    meta = out / '.build'
    meta.mkdir(exist_ok=True)
    (meta / (a['id'] + '.json')).write_text(json.dumps(rec, indent=1), encoding='utf-8')
    print('%s: %d entries, %.1f MB -> %.1f MB in %.0fs' % (
        a['id'], rec['entries'], raw / 1e6, rec['bytes'] / 1e6, rec['seconds']), flush=True)
    return rec
def write_manifest(out_dir, recs):
    out = Path(out_dir)
    by_id = {r['id']: r for r in recs}
    assets = []
    for x in ASSETS:
        if x['id'] in by_id:
            r = dict(by_id[x['id']])
            r['probe'] = x.get('probe')
            assets.append(r)
    lock = json.loads((STUDIO / 'VERSIONS.lock.json').read_text(encoding='utf-8'))
    man = dict(format='video_lab_toolchain_bundle.v1', built=date.today().isoformat(),
               lock_updated=lock.get('updated'), release='toolchain-2026-12-19',
               note='Offline copy of the pinned toolchain (VERSIONS.lock.json). Restore with '
                    'studio/tools/install_toolchain.ps1; prove with studio/tools/check_pins.py. '
                    'Media renders, third-party clones and owner test inputs are not part of it.',
               roots={k: {'default': v[0], 'what': v[1]} for k, v in ROOTS.items()},
               assets=assets)
    (out / 'toolchain_manifest.json').write_text(json.dumps(man, indent=1) + '\n', encoding='utf-8')
    (out / 'SHA256SUMS.txt').write_text(''.join('%s  %s\n' % (x['sha256'], x['file']) for x in assets),
                                         encoding='utf-8')
    return man


def cmd_build(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    meta = out / '.build'
    meta.mkdir(exist_ok=True)
    only = [s for s in (a.only or '').split(',') if s]
    if only:
        unknown = set(only) - {x['id'] for x in ASSETS}
        if unknown:
            raise SystemExit('unknown asset id: ' + ', '.join(sorted(unknown)))
    todo = [x for x in ASSETS if not only or x['id'] in only]
    if not a.force:
        todo = [x for x in todo if not ((out / x['file']).exists() and (meta / (x['id'] + '.json')).exists())]
    print('building %d archive(s), %d parallel jobs, compresslevel %d -> %s' % (len(todo), a.jobs, a.level, out),
          flush=True)
    running, pending, failed = [], list(todo), []
    while pending or running:
        while pending and len(running) < a.jobs:
            x = pending.pop(0)
            cmd = [sys.executable, '-I', str(Path(__file__).resolve()), '_one', '--id', x['id'],
                   '--out', str(out), '--level', str(a.level)]
            running.append((x, subprocess.Popen(cmd)))
        time.sleep(0.5)
        for item in list(running):
            x, p = item
            rc = p.poll()
            if rc is not None:
                running.remove(item)
                if rc != 0:
                    failed.append(x['id'])
                    print('FAILED %s (exit %d)' % (x['id'], rc), flush=True)
    recs = []
    for x in ASSETS:
        m, z = meta / (x['id'] + '.json'), out / x['file']
        if m.exists() and z.exists():
            recs.append(json.loads(m.read_text(encoding='utf-8')))
    man = write_manifest(out, recs)
    print('\nmanifest: %s  (%d archives, %.1f MB)' % (
        out / 'toolchain_manifest.json', len(man['assets']), sum(x['bytes'] for x in man['assets']) / 1e6))
    missing = [x['id'] for x in ASSETS if x['id'] not in {r['id'] for r in recs}]
    if missing:
        print('not built yet: ' + ', '.join(missing))
    return 1 if failed else 0


def cmd_verify(a):
    out = Path(a.out)
    man = json.loads((out / 'toolchain_manifest.json').read_text(encoding='utf-8'))
    bad = 0
    for x in man['assets']:
        z = out / x['file']
        if not z.exists():
            print('MISSING %s' % x['file'])
            bad += 1
            continue
        size, sha = z.stat().st_size, sha256_file(z)
        ok = size == x['bytes'] and sha == x['sha256']
        print('%s %-26s %9.1f MB  %s' % ('OK ' if ok else 'BAD', x['file'], size / 1e6, sha[:16]))
        bad += 0 if ok else 1
    print('VERIFY %s: %d archives, %d bad' % ('OK' if not bad else 'FAILED', len(man['assets']), bad))
    return 1 if bad else 0


def cmd_manifest(a):
    """Rewrite toolchain_manifest.json from the .build records and zips already in --out (no rebuild)."""
    out = Path(a.out)
    meta = out / '.build'
    recs = []
    for x in ASSETS:
        m, z = meta / (x['id'] + '.json'), out / x['file']
        if m.exists() and z.exists():
            recs.append(json.loads(m.read_text(encoding='utf-8')))
    man = write_manifest(out, recs)
    print('manifest: %s  (%d archives)' % (out / 'toolchain_manifest.json', len(man['assets'])))
    return 0


def cmd_list(a):
    for x in ASSETS:
        try:
            note = '%d entries' % len(asset_entries(x))
        except SystemExit as e:
            note = str(e)
        print('%-16s %-26s -> %s/%s  %s' % (x['id'], x['file'], x['root'], x['dest'], note))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('list')
    p = sub.add_parser('build')
    p.add_argument('--out', required=True)
    p.add_argument('--only', default='')
    p.add_argument('--jobs', type=int, default=4)
    p.add_argument('--level', type=int, default=1, help='deflate level (1 fast, 6 default, 0 = stored)')
    p.add_argument('--force', action='store_true')
    p = sub.add_parser('verify')
    p.add_argument('--out', required=True)
    p = sub.add_parser('manifest')
    p.add_argument('--out', required=True)
    p = sub.add_parser('_one')
    p.add_argument('--id', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--level', type=int, default=1)
    a = ap.parse_args()
    if a.cmd == 'list':
        return cmd_list(a)
    if a.cmd == 'build':
        return cmd_build(a)
    if a.cmd == 'verify':
        return cmd_verify(a)
    if a.cmd == 'manifest':
        return cmd_manifest(a)
    asset = next(x for x in ASSETS if x['id'] == a.id)
    build_asset(asset, a.out, a.level)
    return 0


if __name__ == '__main__':
    sys.exit(main())



