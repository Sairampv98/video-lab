"""video-lab <-> VectorCraft / AniCraft bridge: vector assets edited by hand, synced to the browser.

Design: studio/VECTOR-SYNC.md. Manifest schema: schemas/vector_asset.v1.json. Nothing here needs a window:
both editors have headless CLIs (vectorcraft-cli, anicraft-cli; versions pinned in VERSIONS.lock.json).

A vector asset is a folder:
  asset.json          manifest (vector_asset.v1)
  art.svg             static: the derived SVG the page inlines (vectorcraft)
  art.lottie.json     animated: the derived Lottie the page plays with lottie-web (anicraft)
  master.vectorcraft  / master.anicraft   the editable master a person opens in the editor
  anchors.snapshot.json  the anchor names + signatures at the last sync (the diff base)
  sync.report.json    what the last sync found

Commands (run with the venv python):
  python -I tools/vector_bridge.py new DIR --kind static|animated --editor vectorcraft|anicraft [--svg SRC]
       [--w 1920 --h 1080 --fps 30] [--id NAME]
  python -I tools/vector_bridge.py sync DIR [--page PAGE]      # editor master -> browser files + anchors
  python -I tools/vector_bridge.py anchors DIR
  python -I tools/vector_bridge.py check DIR [--page PAGE]
  python -I tools/vector_bridge.py diff A.svg B.svg            # ids added / removed / changed
  python -I tools/vector_bridge.py open DIR [--print]          # launch the editor on the master
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P, out_dir  # noqa: E402

PAGE_REF_RE = re.compile(r"""getElementById\(\s*['"]([\w-]+)['"]\s*\)|querySelector(?:All)?\(\s*['"]#([\w-]+)['"]\s*\)""")


def tool_glob(pattern):
    so = Path(P('STUDIO_OUT'))
    hits = sorted(so.glob(pattern))
    if not hits:
        raise SystemExit(f'tool not found: {pattern} under {so}')
    return hits[0].as_posix()


def vc_cli():
    # VECTORCRAFT_CLI (studio env) wins: on Linux the tool is built from source (studio/THUMBNAILS.md)
    v = os.environ.get('VECTORCRAFT_CLI') or P('VECTORCRAFT_CLI', '')
    if v and Path(v).exists():
        return v
    return tool_glob('tools/vectorcraft-0.26.0/**/vectorcraft-cli.exe')


def vc_gui():
    return tool_glob('tools/vectorcraft-0.26.0/**/vectorcraft.exe')


def ac_cli():
    return tool_glob('tools/anicraft-0.3.0/**/anicraft-cli.exe')


def ac_gui():
    return tool_glob('tools/anicraft-0.3.0/**/anicraft.exe')


def run(args, timeout=180):
    r = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def _local(tag):
    return tag.rsplit('}', 1)[-1] if '}' in tag else tag


def svg_anchors(path):
    """id -> signature for every element with an id (tag + attributes + text). Used for the diff."""
    out = {}
    try:
        root = ET.parse(str(path)).getroot()
    except Exception as e:  # noqa: BLE001
        raise SystemExit(f'cannot parse SVG {path}: {e}')
    for el in root.iter():
        i = el.attrib.get('id')
        if not i:
            continue
        attrs = {k: v for k, v in el.attrib.items() if k != 'id'}
        sig = json.dumps({'tag': _local(el.tag), 'attrs': attrs, 'text': (el.text or '').strip()}, sort_keys=True)
        out[i] = hashlib.sha1(sig.encode('utf-8')).hexdigest()[:12]
    return out


def ac_info(master):
    rc, out = run([ac_cli(), 'info', str(master)])
    if rc != 0:
        raise SystemExit(f'anicraft-cli info failed ({rc}): {out[-400:]}')
    i = out.find('{')
    return json.loads(out[i:])


def ac_anchors(master):
    """layer name -> signature (name + keyframes + elements) for every non-empty layer."""
    info = ac_info(master)
    out = {}
    for l in info.get('layers', []):
        kfs = l.get('keyframes') or []
        elems = sum(int(k.get('elements', 0) or 0) for k in kfs)
        if elems <= 0:
            continue
        sig = hashlib.sha1(json.dumps({'name': l.get('name'), 'kf': len(kfs), 'elems': elems}).encode('utf-8')).hexdigest()[:12]
        out[str(l.get('name'))] = sig
    return out


def load_manifest(folder):
    p = Path(folder) / 'asset.json'
    if not p.exists():
        raise SystemExit(f'no asset.json in {folder}: run vector_bridge.py new first')
    return json.loads(p.read_text(encoding='utf-8'))


def save_manifest(folder, man):
    (Path(folder) / 'asset.json').write_text(json.dumps(man, indent=1) + '\n', encoding='utf-8')


def diff_anchors(old, new):
    return {
        'added': sorted(set(new) - set(old)),
        'removed': sorted(set(old) - set(new)),
        'changed': sorted(k for k in set(old) & set(new) if old[k] != new[k]),
    }


def derive_browser(folder, man):
    """editor master -> browser files; returns the anchors dict (id -> signature)."""
    folder = Path(folder)
    master = folder / man['master']
    if not master.exists():
        raise SystemExit(f'master missing: {master}')
    if man['editor'] == 'vectorcraft':
        svg = folder / man.get('browser', {}).get('svg', 'art.svg')
        rc, out = run([vc_cli(), 'run', '--in', str(master), '--export', str(svg)])
        if rc != 0 or not svg.exists():
            raise SystemExit(f'vectorcraft-cli run failed ({rc}): {out[-500:]}')
        return svg_anchors(svg)
    lottie = folder / man.get('browser', {}).get('lottie', 'art.lottie.json')
    # anicraft refuses to replace an existing export without confirm: true (it is a "cannot be undone" guard)
    rc, out = run([ac_cli(), 'export', str(master), '--format', 'lottie', '--out', str(lottie),
                   '--options', '{"confirm": true}'])
    if rc != 0 or not lottie.exists():
        raise SystemExit(f'anicraft-cli export lottie failed ({rc}): {out[-500:]}')
    return ac_anchors(master)


def page_refs(page_path):
    ids = set()
    if not page_path:
        return ids
    p = Path(page_path)
    if not p.exists():
        raise SystemExit(f'page not found: {p}')
    for m in PAGE_REF_RE.finditer(p.read_text(encoding='utf-8', errors='ignore')):
        ids.add(m.group(1) or m.group(2))
    return ids


def sync(folder, page=None, quiet=False):
    """Reverse pass: read the saved editor master, regenerate the browser files, diff the anchors."""
    folder = Path(folder)
    man = load_manifest(folder)
    anchors = derive_browser(folder, man)
    snap_path = folder / 'anchors.snapshot.json'
    old = json.loads(snap_path.read_text(encoding='utf-8'))['anchors'] if snap_path.exists() else {}
    d = diff_anchors(old, anchors)
    snap_path.write_text(json.dumps({'synced': time.strftime('%Y-%m-%dT%H:%M:%S'), 'anchors': anchors}, indent=1) + '\n',
                         encoding='utf-8')
    man['anchors'] = sorted(anchors)
    save_manifest(folder, man)
    refs = page_refs(page) if man['editor'] == 'vectorcraft' else set()
    dangling = sorted(r for r in refs if r not in anchors)
    report = dict(synced=time.strftime('%Y-%m-%dT%H:%M:%S'), editor=man['editor'], master=man['master'],
                  anchors=len(anchors), added=d['added'], removed=d['removed'], changed=d['changed'],
                  page=str(page) if page else None, page_refs=sorted(refs), dangling_refs=dangling,
                  first_sync=not old)
    (folder / 'sync.report.json').write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8')
    write_launchers(folder, man)
    if not quiet:
        print(f'SYNC {man["id"]}: {len(anchors)} anchors ({man["editor"]})')
        if old:
            print(f'  added {d["added"]} removed {d["removed"]} changed {d["changed"]}')
        if dangling:
            print(f'  WARNING: the page refers to ids not in the asset: {dangling}')
    return report


def write_launchers(folder, man):
    """Two double-click helpers in the asset folder: open the editor on the master, sync back to the browser."""
    folder = Path(folder)
    gui = vc_gui() if man['editor'] == 'vectorcraft' else ac_gui()
    master = (folder / man['master']).resolve()
    (folder / f'open_in_{man["editor"]}.cmd').write_text(f'@echo off\r\nstart "" "{gui}" "{master}"\r\n', encoding='utf-8')
    (folder / 'sync_to_browser.cmd').write_text(
        '@echo off\r\nset PAGE=\r\nif not "%~1"=="" set PAGE=--page "%~1"\r\n'
        f'"{sys.executable}" -I "{STUDIO / "tools" / "vector_bridge.py"}" sync "{folder}" %PAGE%\r\npause\r\n',
        encoding='utf-8')


def cmd_new(a):
    folder = Path(a.dir)
    folder.mkdir(parents=True, exist_ok=True)
    asset_id = a.id or (re.sub(r'[^a-z0-9_]+', '_', folder.name.lower()).strip('_') or 'asset')
    master_name = 'master.vectorcraft' if a.editor == 'vectorcraft' else 'master.anicraft'
    if (folder / master_name).exists():
        raise SystemExit(f'{folder} already has {master_name}: edit and sync it, or delete it to start over')
    man = dict(format='vector_asset.v1', id=asset_id, kind=a.kind, editor=a.editor,
               master=master_name,
               browser={'svg': 'art.svg'} if a.editor == 'vectorcraft' else {'lottie': 'art.lottie.json'},
               anchors=[], source=a.svg or '', notes='')
    (folder / 'asset.json').write_text(json.dumps(man, indent=1) + '\n', encoding='utf-8')
    if a.editor == 'vectorcraft':
        if not a.svg:
            raise SystemExit('a static vectorcraft asset needs --svg SRC (the drawing to edit)')
        src = Path(a.svg)
        art = folder / 'art.svg'
        if src.resolve() != art.resolve():
            art.write_bytes(src.read_bytes())
        rc, out = run([vc_cli(), 'convert', str(art), str(folder / 'master.vectorcraft')])
        if rc != 0 or not (folder / 'master.vectorcraft').exists():
            raise SystemExit(f'vectorcraft-cli convert failed ({rc}): {out[-500:]}')
    else:
        rc, out = run([ac_cli(), 'new', '--out', str(folder / 'master.anicraft'),
                       '--width', str(a.w), '--height', str(a.h), '--fps', str(a.fps)])
        if rc != 0:
            raise SystemExit(f'anicraft-cli new failed ({rc}): {out[-400:]}')
        if a.svg:
            src = Path(a.svg)
            art = folder / 'art.svg'
            if src.resolve() != art.resolve():
                art.write_bytes(src.read_bytes())
            script = [{'cmd': 'file.import', 'params': {'path': art.resolve().as_posix(), 'match_stage': True}},
                      {'cmd': 'layer.rename', 'params': {'name': asset_id}}]
            sp = folder / '_import_script.json'
            sp.write_text(json.dumps(script), encoding='utf-8')
            rc, out = run([ac_cli(), 'run', str(folder / 'master.anicraft'), str(sp),
                           '--save', str(folder / 'master.anicraft'), '--in-place'])
            sp.unlink(missing_ok=True)
            if rc != 0:
                raise SystemExit(f'anicraft-cli run import failed ({rc}): {out[-500:]}')
    sync(folder, page=a.page)
    write_launchers(folder, man)
    print(f'NEW {asset_id}: {a.editor} master at {folder / man["master"]}')
    print(f'  edit by hand: vector_bridge.py open "{folder}"   then: vector_bridge.py sync "{folder}"')
    return 0


def cmd_sync(a):
    r = sync(a.dir, page=a.page)
    return 1 if r['dangling_refs'] else 0


def cmd_anchors(a):
    folder = Path(a.dir)
    man = load_manifest(folder)
    if man['editor'] == 'vectorcraft':
        cur = svg_anchors(folder / man['browser']['svg'])
    else:
        cur = ac_anchors(folder / man['master'])
    for k in sorted(cur):
        print(f'{k}\t{cur[k]}')
    return 0


def cmd_check(a):
    folder = Path(a.dir)
    man = load_manifest(folder)
    problems = []
    master = folder / man['master']
    if not master.exists():
        problems.append(f'missing master {master.name}')
    br = man.get('browser') or {}
    for k in ('svg', 'lottie'):
        if k in br and not (folder / br[k]).exists():
            problems.append(f'missing derived file {br[k]} (run sync)')
    derived = folder / (br.get('svg') or br.get('lottie') or '')
    if master.exists() and derived.is_file() and master.stat().st_mtime > derived.stat().st_mtime + 1:
        problems.append(f'{man["master"]} is newer than {derived.name}: run sync')
    cur = {}
    if master.exists():
        if man['editor'] == 'vectorcraft' and br.get('svg') and (folder / br['svg']).exists():
            cur = svg_anchors(folder / br['svg'])
        elif man['editor'] == 'anicraft':
            cur = ac_anchors(master)
    listed = set(man.get('anchors', []))
    miss = sorted(listed - set(cur))
    extra = sorted(set(cur) - listed)
    if miss:
        problems.append(f'anchors in manifest missing from the asset: {miss} (run sync)')
    if extra:
        problems.append(f'new anchors not in the manifest: {extra} (run sync)')
    dangling = sorted(r for r in (page_refs(a.page) if man['editor'] == 'vectorcraft' else set()) if r not in cur)
    if dangling:
        problems.append(f'the page refers to ids not in the asset: {dangling}')
    if problems:
        for p in problems:
            print('  -', p)
        return 1
    print(f'CHECK OK {man["id"]}: {len(cur)} anchors, master {man["master"]}, browser {sorted(br)}')
    return 0


def cmd_diff(a):
    d = diff_anchors(svg_anchors(a.a), svg_anchors(a.b))
    print(json.dumps(d, indent=1))
    return 0


def cmd_open(a):
    folder = Path(a.dir)
    man = load_manifest(folder)
    master = (folder / man['master']).resolve()
    exe = vc_gui() if man['editor'] == 'vectorcraft' else ac_gui()
    print(f'OPEN {exe} "{master}"')
    if not a.print_only:
        subprocess.Popen([exe, str(master)])
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('new', help='create an asset folder + editor master'); p.add_argument('dir')
    p.add_argument('--kind', default='static', choices=['static', 'animated'])
    p.add_argument('--editor', default='vectorcraft', choices=['vectorcraft', 'anicraft'])
    p.add_argument('--svg', help='source SVG to start from'); p.add_argument('--id', default=None)
    p.add_argument('--w', type=int, default=1920); p.add_argument('--h', type=int, default=1080)
    p.add_argument('--fps', type=int, default=30); p.add_argument('--page', default=None)
    p = sub.add_parser('sync', help='editor master -> browser files + anchor diff'); p.add_argument('dir')
    p.add_argument('--page', default=None, help='page source to check anchor references against')
    p = sub.add_parser('anchors', help='list anchor ids and signatures'); p.add_argument('dir')
    p = sub.add_parser('check', help='verify manifest, derived files, anchors and page refs'); p.add_argument('dir')
    p.add_argument('--page', default=None)
    p = sub.add_parser('diff', help='diff the anchor ids of two SVG files'); p.add_argument('a'); p.add_argument('b')
    p = sub.add_parser('open', help='launch the editor on the master'); p.add_argument('dir')
    p.add_argument('--print', dest='print_only', action='store_true', help='only print the command')
    a = ap.parse_args()
    return {'new': cmd_new, 'sync': cmd_sync, 'anchors': cmd_anchors, 'check': cmd_check,
            'diff': cmd_diff, 'open': cmd_open}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())

