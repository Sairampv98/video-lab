"""Quick facts about GLB files, read from the GLB's JSON chunk only (no dependencies).

    python -I tools/glb/glb_info.py FILE.glb [...] [--bones]

Prints per file: size, triangles (from index accessors of TRIANGLES primitives), meshes, nodes, materials, skins and
joint count, animations; with --bones, the joint names of each skin.
"""
import json, struct, sys
from pathlib import Path


def info(p, bones=False):
    b = Path(p).read_bytes()
    n = struct.unpack_from('<I', b, 12)[0]
    j = json.loads(b[20:20 + n])
    acc = j.get('accessors', [])
    tris = 0
    for m in j.get('meshes', []):
        for pr in m['primitives']:
            if pr.get('mode', 4) != 4:
                continue
            tris += (acc[pr['indices']]['count'] if 'indices' in pr else acc[pr['attributes']['POSITION']]['count']) // 3
    skins = j.get('skins', [])
    print(f"{Path(p).name}: {len(b) / 1024:.1f} KB, {tris} tris, {len(j.get('meshes', []))} meshes, {len(j.get('nodes', []))} nodes, "
          f"{len(j.get('materials', []))} materials, skins {[len(s['joints']) for s in skins]}, {len(j.get('animations', []))} animations")
    if bones:
        for s in skins:
            print('  joints:', ' '.join(j['nodes'][i].get('name', '?') for i in s['joints']))
    return tris


if __name__ == '__main__':
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    for p in args:
        info(p, '--bones' in sys.argv)
