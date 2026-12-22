"""Lighter copies of a model: fewer triangles, the same skeleton, clips, colours and parts.

  python -I tools/mesh_quality.py model.glb --quality medium --out lighter.glb

high    the model as built (nothing is changed)
medium  about a quarter of the triangles: normal shots
low     about a tenth: far away or in the background only (up close, a gap can show at the lips)

The work is done by gltfpack, from meshoptimizer (MIT), in sheet3d/bin. The output is a plain GLB with no extensions.
A level that would lose a part (the inside of a small mouth, say) is not used: the next finer one is. In the pipeline
the full model in OUT/models stays as it is, and only the copy Godot loads is lighter (script3d.py godot).
"""
import argparse, hashlib, json, shutil, struct, subprocess as sp, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import P  # noqa: E402

WIN = sys.platform == 'win32'
GLTFPACK = HERE.parent.parent / 'sheet3d' / 'bin' / ('windows' if WIN else 'linux') / ('gltfpack.exe' if WIN else 'gltfpack')
LEVELS = {'high': None, 'medium': (0.25, 0.01), 'low': (0.10, 0.02)}     # share of the triangles, largest error allowed
FINER = {'low': 'medium', 'medium': 'high'}
MIN_TRIS = 5000         # a model this small is left alone
FLAGS = ['-kn', '-km', '-ke', '-kv', '-noq', '-af', '0', '-ac']     # keep names, materials, extras, attributes, every key


def read(path):
    b = Path(path).read_bytes()
    n = struct.unpack_from('<I', b, 12)[0]
    return json.loads(b[20:20 + n])


def triangles(doc):
    return sum(doc['accessors'][p['indices']]['count'] // 3 if 'indices' in p else doc['accessors'][p['attributes']['POSITION']]['count'] // 3
               for m in doc.get('meshes', []) for p in m['primitives'] if p.get('mode', 4) == 4)


def parts(doc):
    """what a lighter copy must still have"""
    mats = [m.get('name') for m in doc.get('materials', [])]
    return {'nodes': {n['name'] for n in doc.get('nodes', []) if n.get('name')},
            'materials in use': {mats[p['material']] for m in doc.get('meshes', []) for p in m['primitives'] if 'material' in p},
            'joints': {doc['nodes'][j].get('name') for k in doc.get('skins', []) for j in k['joints']},
            'clips': {a.get('name') for a in doc.get('animations', [])}}


def lighter(src, out, quality):
    """write the copy of src at this quality; returns (the quality used, triangles before, triangles after, notes)"""
    src, out, notes = Path(src), Path(out), []
    doc = read(src)
    before, want = triangles(doc), parts(doc)
    out.parent.mkdir(parents=True, exist_ok=True)
    if quality != 'high' and before < MIN_TRIS:
        notes.append(f'only {before:,} triangles, left as it is')
        quality = 'high'
    while quality != 'high':
        share, err = LEVELS[quality]
        tmp = out.with_name(out.stem + '__tmp.glb')
        tmp.unlink(missing_ok=True)
        try:
            r = sp.run([P('GLTFPACK', str(GLTFPACK)), '-i', str(src), '-o', str(tmp), *FLAGS, '-si', str(share), '-se', str(err)],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)
            bad = '' if r.returncode == 0 and tmp.exists() else 'gltfpack failed: ' + (r.stdout + r.stderr).strip()[-200:]
        except (OSError, sp.TimeoutExpired) as e:
            bad = f'gltfpack did not run: {e}'
        if not bad:
            got = read(tmp)
            have = parts(got)
            bad = '; '.join(f'{k} lost: {", ".join(sorted(map(str, v - have[k])))}' for k, v in want.items() if v - have[k])
            if not bad:
                tmp.replace(out)
                return quality, before, triangles(got), notes
        tmp.unlink(missing_ok=True)
        notes.append(f'{quality} not used ({bad})')
        quality = FINER[quality]
    shutil.copyfile(src, out)
    return 'high', before, before, notes


def cached(src, out, quality):
    """lighter(), made again only when the model, the level or the settings changed"""
    out = Path(out)
    note = out.with_suffix('.json')
    key = hashlib.sha256(Path(src).read_bytes() + json.dumps([quality, LEVELS[quality], FLAGS, MIN_TRIS]).encode()).hexdigest()
    if out.exists() and note.exists():
        old = json.loads(note.read_text(encoding='utf-8'))
        if old.get('key') == key:
            return old['quality'], old['before'], old['after'], old['notes']
    got = lighter(src, out, quality)
    if not any('gltfpack' in n for n in got[3]):        # a failed run is tried again next time
        note.write_text(json.dumps(dict(zip(('quality', 'before', 'after', 'notes'), got), key=key)), encoding='utf-8')
    return got


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model'); ap.add_argument('--quality', choices=list(LEVELS), default='medium'); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    if Path(a.model).resolve() == Path(a.out).resolve():
        ap.error('--out must be another file: the full model is kept')
    q, before, after, notes = lighter(a.model, a.out, a.quality)
    for n in notes:
        print(f'NOTE {n}')
    print(f'QUALITY {q}: {before:,} -> {after:,} triangles, {Path(a.model).stat().st_size / 1e6:.2f} -> {Path(a.out).stat().st_size / 1e6:.2f} MB')
    return 0


if __name__ == '__main__':
    sys.exit(main())
