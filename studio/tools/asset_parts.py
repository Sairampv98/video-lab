"""Asset editor, step 1 (batch 71): what every model of a project holds, for the review desk's Parts page.

    python -I tools/asset_parts.py list FOLDER [FOLDER ...] [--json]    every .glb under the folders: kind, parts, face shapes, clips
    python -I tools/asset_parts.py show MODEL.glb [--json]              the same for one model

The desk's Parts page (tools/review_desk.py, desk.html) lists the models of a job this way and opens one in its 3D view,
with a tick for each part to show or hide it, a slider for each face shape and a choice of clip ("See the parts" in
docs/ASSET_EDITOR_PLAN.md). This file only reads: it opens the JSON part of each GLB, not its meshes, so a long list is fast.

What counts:
- a part: a node that carries a mesh (body, clothes_NAME, hair, eye_l ... for a character; part_NAME for a prop);
- a face shape: a morph target by its name (the mesh's extras targetNames), one entry however many meshes carry it;
- a clip: an animation by its name;
- the kind: a character has bones (a skin); a place has ground (a node named ground, land or terrain) or is wider than
  PLACE_M metres; anything else is a prop.
Folders whose names start with a dot (Godot's .godot import copies), node_modules, _old and review are left out, and so
are copies of the same file found twice.
"""
import argparse, json, struct, sys
from pathlib import Path

PLACE_M = 12.0
SKIP = {'node_modules', '_old', 'review', '__pycache__'}
MAX_FILES = 2000


def glb_json(path):
    """the JSON chunk of a .glb, without reading its binary chunk"""
    with open(path, 'rb') as f:
        head = f.read(12)
        if len(head) < 12 or head[:4] != b'glTF':
            raise ValueError(f'{path} is not a GLB file')
        n, kind = struct.unpack('<II', f.read(8))
        if kind != 0x4E4F534A:
            raise ValueError(f'{path}: the first chunk is not JSON')
        return json.loads(f.read(n).decode('utf-8'))


def info(path):
    """{path, name, kind, parts, shapes, clips, bones, size_m} of one model"""
    d = glb_json(path)
    nodes = d.get('nodes', [])
    parts = [n.get('name') or f'part {i + 1}' for i, n in enumerate(nodes) if 'mesh' in n]
    shapes = []
    for m in d.get('meshes', []):
        names = (m.get('extras') or {}).get('targetNames') or []
        for nm in names:
            if nm not in shapes:
                shapes.append(nm)
    clips = [a.get('name') or f'clip {i + 1}' for i, a in enumerate(d.get('animations', []))]
    bones = sum(len(s.get('joints', [])) for s in d.get('skins', []))
    lo, hi = [float('inf')] * 3, [float('-inf')] * 3
    for i, n in enumerate(nodes):
        if 'mesh' not in n:
            continue
        sc = n.get('scale', [1, 1, 1]) if 'skin' not in n else [1, 1, 1]
        for p in d['meshes'][n['mesh']].get('primitives', []):
            a = d['accessors'][p['attributes']['POSITION']] if 'POSITION' in p.get('attributes', {}) else {}
            if 'min' in a and 'max' in a:
                for k in range(3):
                    lo[k] = min(lo[k], a['min'][k] * sc[k]); hi[k] = max(hi[k], a['max'][k] * sc[k])
    size = [round(hi[k] - lo[k], 3) if hi[k] >= lo[k] else 0.0 for k in range(3)]
    names = {(n.get('name') or '').lower() for n in nodes}
    if bones:
        kind = 'character'
    elif names & {'ground', 'land', 'terrain'} or max(size[0], size[2]) > PLACE_M:
        kind = 'place'
    else:
        kind = 'prop'
    return {'path': Path(path).as_posix(), 'name': Path(path).stem, 'kind': kind, 'parts': parts, 'shapes': shapes, 'clips': clips,
            'bones': bones, 'size_m': size}


def models(folders, log=None):
    """info() of every .glb under the folders, characters first, then props, then places, each by name"""
    seen, out = set(), []
    for root in folders:
        root = Path(root)
        if not root.is_dir():
            continue
        for p in sorted(root.rglob('*.glb')):
            rel = p.relative_to(root).parts[:-1]
            if any(x.startswith('.') or x in SKIP for x in rel):
                continue
            r = p.resolve()
            if r in seen:
                continue
            seen.add(r)
            try:
                one = info(p)
            except Exception as e:  # noqa: BLE001
                one = {'path': p.as_posix(), 'name': p.stem, 'kind': 'unreadable', 'error': str(e)[:200], 'parts': [], 'shapes': [],
                       'clips': [], 'bones': 0, 'size_m': [0, 0, 0]}
            one['folder'] = Path(root).as_posix()
            one['where'] = p.relative_to(root).as_posix()
            out.append(one)
            if len(out) >= MAX_FILES:
                if log:
                    log(f'PARTS: stopped at {MAX_FILES} models')
                break
    order = {'character': 0, 'prop': 1, 'place': 2, 'unreadable': 3}
    return sorted(out, key=lambda x: (order.get(x['kind'], 9), x['name'].lower(), x['where']))


def line(m):
    if m['kind'] == 'unreadable':
        return f"{m['where']}: can't be read ({m['error']})"
    return (f"{m['where']}: {m['kind']}, {len(m['parts'])} parts ({', '.join(m['parts'][:6])}{' ...' if len(m['parts']) > 6 else ''}), "
            f"{len(m['shapes'])} face shapes, clips: {', '.join(m['clips']) or 'none'}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('list'); a.add_argument('folders', nargs='+'); a.add_argument('--json', action='store_true')
    b = sub.add_parser('show'); b.add_argument('model'); b.add_argument('--json', action='store_true')
    x = ap.parse_args(argv)
    got = models(x.folders, print) if x.cmd == 'list' else [info(x.model)]
    if x.json:
        print(json.dumps(got, indent=1))
    else:
        for m in got:
            print(line(m) if x.cmd == 'list' else line({**m, 'where': m['path']}))
        if x.cmd == 'list':
            print(f'PARTS: {len(got)} models')
    return 0


if __name__ == '__main__':
    sys.exit(main())
