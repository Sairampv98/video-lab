"""Print what is inside a GLB: size, triangles, nodes, meshes, materials, skins, animations and bounds.

    python -I tools/glbinfo.py model.glb [more.glb ...] [--json] [--nodes]

Reads only the JSON chunk and the accessor min/max (no third-party library), so it is safe on untrusted files
and fast. Triangle counts follow glTF: indexed triangles count indices/3, otherwise POSITION count/3; meshes used by
several nodes are counted once per node (what the GPU draws). Used for the D-96 GLB budget table.
"""
import json, struct, sys
from pathlib import Path


def read_glb(path):
    b = Path(path).read_bytes()
    magic, ver, length = struct.unpack_from('<4sII', b, 0)
    if magic != b'glTF':
        raise ValueError(f'{path}: not a GLB')
    off, doc = 12, None
    while off < len(b):
        clen, ctype = struct.unpack_from('<I4s', b, off)
        if ctype == b'JSON':
            doc = json.loads(b[off + 8:off + 8 + clen].decode('utf-8'))
        off += 8 + clen
    return len(b), doc


def info(path):
    size, g = read_glb(path)
    acc, meshes, nodes = g.get('accessors', []), g.get('meshes', []), g.get('nodes', [])
    mesh_tris = []
    for m in meshes:
        t = 0
        for p in m.get('primitives', []):
            if p.get('mode', 4) != 4:
                continue
            if 'indices' in p:
                t += acc[p['indices']]['count'] // 3
            else:
                t += acc[p['attributes']['POSITION']]['count'] // 3
        mesh_tris.append(t)
    lo, hi = [1e30] * 3, [-1e30] * 3
    draw_tris = 0
    for n in nodes:
        if 'mesh' in n:
            draw_tris += mesh_tris[n['mesh']]
            for p in meshes[n['mesh']].get('primitives', []):
                a = acc[p['attributes']['POSITION']]
                if 'min' in a:   # local bounds only (node transforms not applied): a rough size check
                    lo = [min(x, y) for x, y in zip(lo, a['min'])]; hi = [max(x, y) for x, y in zip(hi, a['max'])]
    return {
        'file': str(path), 'bytes': size, 'triangles': draw_tris, 'meshes': len(meshes), 'nodes': len(nodes),
        'materials': len(g.get('materials', [])), 'textures': len(g.get('textures', [])), 'skins': len(g.get('skins', [])),
        'joints': sum(len(s.get('joints', [])) for s in g.get('skins', [])),
        'animations': [a.get('name', '') for a in g.get('animations', [])],
        'local_bounds_min': [round(v, 4) for v in lo] if lo[0] < 1e29 else None,
        'local_bounds_max': [round(v, 4) for v in hi] if hi[0] > -1e29 else None,
        'node_names': [n.get('name', '') for n in nodes],
        'generator': g.get('asset', {}).get('generator', ''),
    }


if __name__ == '__main__':
    files = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = [info(f) for f in files]
    if '--json' in sys.argv:
        print(json.dumps(out, indent=1))
    else:
        for r in out:
            print(f"{Path(r['file']).name}: {r['bytes'] / 1024:.1f} KB, {r['triangles']} tris, {r['meshes']} meshes, "
                  f"{r['nodes']} nodes, {r['materials']} materials, {r['textures']} textures, skins {r['skins']} "
                  f"({r['joints']} joints), {len(r['animations'])} animations, bounds {r['local_bounds_min']} .. "
                  f"{r['local_bounds_max']}, generator '{r['generator']}'")
            if '--nodes' in sys.argv:
                print('  nodes:', ', '.join(r['node_names']))
            if r['animations'] and '--nodes' in sys.argv:
                print('  animations:', ', '.join(r['animations']))
