"""Surface materials (colour, normal, roughness, metal, height, ambient occlusion maps) on a model's pieces (decision 11).

    python -I tools/materials.py maps SOURCE.json --out DIR          make the maps a material setting asks for
    python -I tools/materials.py apply MODEL.glb --piece clothes --maps DIR --tile 0.3 --out MODEL2.glb
    python -I tools/materials.py status                               which sources are ready (MaterialCraft, ComfyUI)

A material setting comes from one of three places:

  {"from": "materialcraft", "file": "materials/leather.sbs", "set": {"wear": 0.7}, "size": 1024}
      MaterialCraft (MIT or Apache-2.0, a node-based material designer, runs on a CPU): its command line exports the
      maps of a .sbs or .mcmat you made in it. Edit the file in MaterialCraft and the next run uses the new maps.
  {"from": "comfyui", "workflow": "tatami_text", "prompt": "worn brown leather, stitched", "image": "pictures/x.png"}
      a ComfyUI workflow on your computer (tools/comfy.py): Comfy Tatami, CHORD or StableMaterials, see studio/MATERIALS.md.
  {"from": "maps", "folder": "materials/old_cloth"}
      maps you have: any folder of images named basecolor / normal / roughness / metallic / height / ao (or
      albedo, diffuse, color, metalness, displacement, occlusion), such as a CC0 material from ambientCG.

The maps go on a piece of the model: "body", "clothes", "hair" (tools/layers.py) or "model" for the whole of it. sheet3d
models have no texture coordinates, so the piece gets box-projected ones: each triangle takes the two axes it faces
least, at one tile every `tile` metres, which suits tiling cloth, leather, stone and wood. The piece's painted colours
stay on as a tint (glTF multiplies the vertex colours with the base colour map); `"tint": false` sets them to white.
"""
import argparse, hashlib, json, os, shutil, subprocess as sp, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import P  # noqa: E402
from layers import acc_read, acc_add, read_glb, write_glb, compact  # noqa: E402

KINDS = {  # map kind: words its file name may use
    'basecolor': ('basecolor', 'base_color', 'albedo', 'diffuse', 'color', 'colour', 'col'),
    'normal': ('normal', 'nrm', 'nor'),
    'roughness': ('roughness', 'rough', 'rgh'),
    'metallic': ('metallic', 'metalness', 'metal', 'met'),
    'height': ('height', 'displacement', 'disp', 'bump'),
    'ao': ('ambientocclusion', 'ambient_occlusion', 'occlusion', 'ao'),
}
IMG = ('.png', '.jpg', '.jpeg', '.tga', '.webp', '.bmp')


def kind_of(name):
    """the map kind a file name says, or None; the longest matching word wins (basecolor before color)"""
    import re
    stem = Path(name).stem.lower()
    words, joined = set(re.split(r'[^a-z0-9]+', stem)), re.sub(r'[^a-z0-9]', '', stem)
    best = None
    for k, ws in KINDS.items():
        for w in ws:
            if (w in words or (len(w) > 3 and w.replace('_', '') in joined)) and (best is None or len(w) > best[1]):
                best = (k, len(w))
    return best[0] if best else None


def find_maps(folder):
    out = {}
    for f in sorted(Path(folder).iterdir()):
        if f.suffix.lower() in IMG:
            k = kind_of(f.name)
            if k and k not in out:
                out[k] = f
    return out


def mc_cli():
    c = os.environ.get('MATERIALCRAFT_CLI') or P('MATERIALCRAFT_CLI', '')
    if c and Path(c).exists():
        return c
    return shutil.which('materialcraft-cli')


def from_materialcraft(src, out, base):
    cli = mc_cli()
    if not cli:
        raise SystemExit('MaterialCraft is not set up: set MATERIALCRAFT_CLI in studio.env to materialcraft-cli (studio/MATERIALS.md)')
    f = (base / src['file']) if not Path(src['file']).is_absolute() else Path(src['file'])
    if not f.exists():
        raise SystemExit(f'no MaterialCraft file {f}')
    cmd = [cli, 'export', str(f), str(out), '--format', 'png', '--size', str(int(src.get('size', 1024)))]
    for k, v in (src.get('set') or {}).items():
        cmd += ['--set', f'{k}={json.dumps(v) if not isinstance(v, str) else v}']
    if src.get('preset'):
        cmd += ['--preset', src['preset']]
    r = sp.run(cmd, capture_output=True, text=True, timeout=1800)
    if r.returncode:
        raise SystemExit(f'MaterialCraft export failed: {(r.stderr or r.stdout)[-400:]}')
    return find_maps(out)


def make_maps(src, out, base, log=print):
    """the maps for one material setting, in `out`; {kind: path}"""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    how = src.get('from')
    if how == 'maps':
        folder = (base / src['folder']) if not Path(src['folder']).is_absolute() else Path(src['folder'])
        if not folder.is_dir():
            raise SystemExit(f'no folder {folder}')
        maps = find_maps(folder)
    elif how == 'materialcraft':
        maps = from_materialcraft(src, out, base)
    elif how == 'comfyui':
        import comfy
        img = src.get('image')
        maps = comfy.run(src['workflow'], prompt=src.get('prompt', ''), negative=src.get('negative', ''),
                         image=str(base / img) if img and not Path(img).is_absolute() else img,
                         seed=src.get('seed'), out=out, log=log)
    else:
        raise SystemExit(f'a material comes from materialcraft, comfyui or maps, not {how!r}')
    if 'basecolor' not in maps and 'normal' not in maps:
        raise SystemExit(f'no colour or normal map came out ({", ".join(sorted(maps)) or "none"})')
    return maps


def box_uv(pos, tris, tile):
    """per-corner UVs from box projection: (corner positions, corner uvs, new triangles); corners are split so each
    triangle has its own UVs on the plane it faces most"""
    fn = np.cross(pos[tris[:, 1]] - pos[tris[:, 0]], pos[tris[:, 2]] - pos[tris[:, 0]])
    axis = np.abs(fn).argmax(1)                      # the axis the triangle faces
    uv_axes = np.array([[2, 1], [0, 2], [0, 1]])[axis]    # X-facing: (z, y); Y-facing: (x, z); Z-facing: (x, y)
    corners = tris.reshape(-1)
    p = pos[corners]
    ax = np.repeat(uv_axes, 3, axis=0)
    uv = np.stack([p[np.arange(len(p)), ax[:, 0]], p[np.arange(len(p)), ax[:, 1]]], 1) / tile
    uv[:, 1] = -uv[:, 1]
    return corners, uv.astype(np.float32), np.arange(len(corners), dtype=np.uint32).reshape(-1, 3)


def _image(doc, binc, path, cache):
    path = Path(path)
    if path in cache:
        return cache[path]
    data = path.read_bytes()
    mime = 'image/png' if path.suffix.lower() == '.png' else 'image/jpeg'
    if path.suffix.lower() not in ('.png', '.jpg', '.jpeg'):
        from PIL import Image
        import io
        b = io.BytesIO(); Image.open(path).save(b, 'PNG'); data, mime = b.getvalue(), 'image/png'
    while len(binc) % 4:
        binc.append(0)
    doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(binc), 'byteLength': len(data)})
    binc.extend(data)
    doc.setdefault('images', []).append({'bufferView': len(doc['bufferViews']) - 1, 'mimeType': mime, 'name': path.stem})
    doc.setdefault('samplers', [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}])
    doc.setdefault('textures', []).append({'source': len(doc['images']) - 1, 'sampler': 0})
    cache[path] = len(doc['textures']) - 1
    return cache[path]


def packed_mr(maps, out_dir):
    """glTF wants roughness in G and metal in B of one picture; occlusion in R"""
    from PIL import Image
    r, m, a = maps.get('roughness'), maps.get('metallic'), maps.get('ao')
    if not r and not m:
        return None
    with Image.open(r or m) as ref:
        size = ref.size

    def g(p, v):
        if not p:
            return Image.new('L', size, v)
        with Image.open(p) as im:
            return im.convert('L').resize(size)
    img = Image.merge('RGB', (g(a, 255), g(r, 200), g(m, 0)))
    dst = Path(out_dir) / 'orm_packed.png'
    img.save(dst)
    return dst


def apply(model, piece, maps, out, tile=0.3, tint=True, name=None, work=None):
    """put the maps on one piece (a mesh node named piece, or 'model' for every mesh) of a GLB"""
    doc, binc = read_glb(model)
    work = Path(work or Path(out).parent)
    nodes = [n for n in doc['nodes'] if 'mesh' in n and (piece == 'model' or n.get('name') == piece
                                                           or doc['meshes'][n['mesh']].get('name') == piece)]
    if not nodes:
        have = sorted({n.get('name') for n in doc['nodes'] if 'mesh' in n})
        raise SystemExit(f'no piece {piece!r} in {Path(model).name} (it has {", ".join(have)})')
    cache = {}
    mat = {'name': name or f'{piece}_material', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 1.0,
                                                                         'roughnessFactor': 1.0}}
    if 'basecolor' in maps:
        mat['pbrMetallicRoughness']['baseColorTexture'] = {'index': _image(doc, binc, maps['basecolor'], cache)}
    orm = packed_mr(maps, work)
    if orm:
        t = _image(doc, binc, orm, cache)
        mat['pbrMetallicRoughness']['metallicRoughnessTexture'] = {'index': t}
        if 'ao' in maps:
            mat['occlusionTexture'] = {'index': t}
    else:
        mat['pbrMetallicRoughness'].update(metallicFactor=0.0, roughnessFactor=0.8)
    if 'normal' in maps:
        mat['normalTexture'] = {'index': _image(doc, binc, maps['normal'], cache)}
    doc.setdefault('materials', []).append(mat)
    mi = len(doc['materials']) - 1
    done = set()
    for n in nodes:
        if n['mesh'] in done:
            continue
        done.add(n['mesh'])
        for pr in doc['meshes'][n['mesh']]['primitives']:
            a = pr['attributes']
            if piece != 'model' and pr is not doc['meshes'][n['mesh']]['primitives'][0]:
                continue        # the first primitive is the piece; others (the inside of the mouth) keep their own
            pos = acc_read(doc, binc, a['POSITION'])
            tris = acc_read(doc, binc, pr['indices'], as_float=False).reshape(-1, 3).astype(np.int64) if 'indices' in pr \
                else np.arange(len(pos)).reshape(-1, 3)
            corners, uv, ntri = box_uv(pos, tris, tile)
            new = {}
            for k, ai in a.items():
                acc = doc['accessors'][ai]
                arr = acc_read(doc, binc, ai, as_float=k not in ('JOINTS_0',))[corners]
                if k == 'COLOR_0' and not tint:
                    arr = np.ones_like(arr)
                new[k] = acc_add(doc, binc, arr, acc['type'], acc['componentType'] if k == 'JOINTS_0' or acc.get('normalized') else 5126,
                                 normalized=bool(acc.get('normalized')) and k != 'JOINTS_0', target=34962)
            new['TEXCOORD_0'] = acc_add(doc, binc, uv, 'VEC2', target=34962)
            pr['attributes'] = new
            pr['indices'] = acc_add(doc, binc, ntri.reshape(-1, 1), 'SCALAR', 5125, target=34963)
            pr['material'] = mi
            pr.pop('targets', None)
    binc = compact(doc, binc)
    doc.setdefault('extras', {}).setdefault('materials', {})[piece] = {k: Path(v).name for k, v in maps.items()}
    write_glb(out, doc, binc)
    return {'piece': piece, 'maps': sorted(maps), 'tile_m': tile}


def setting_key(src, base):
    """a hash of a material setting and the files it reads, so its maps are made again only when either changes"""
    h = hashlib.sha1(json.dumps(src, sort_keys=True).encode())
    for k in ('file', 'folder', 'image'):
        if src.get(k):
            f = Path(src[k]) if Path(src[k]).is_absolute() else base / src[k]
            for g in ([f] if f.is_file() else sorted(f.rglob('*')) if f.is_dir() else []):
                if g.is_file():
                    h.update(g.read_bytes())
    return h.hexdigest()[:12]


def dress(model, settings, base, out_root, log=print):
    """every material of an asset's `materials` setting, onto its model in place; [report per piece]"""
    reps = []
    for piece, src in settings.items():
        key = setting_key(src, base)
        mdir = Path(out_root) / f'{key}'
        maps = find_maps(mdir) if mdir.exists() and (mdir / '.done').exists() else None
        if not maps:
            maps = make_maps(src, mdir, base, log=log)
            maps = {k: Path(v) for k, v in maps.items()}
            if Path(next(iter(maps.values()))).parent != mdir:      # a maps folder: copy, so the run keeps its own
                for k, v in list(maps.items()):
                    shutil.copyfile(v, mdir / f'{k}{Path(v).suffix.lower()}')
                    maps[k] = mdir / f'{k}{Path(v).suffix.lower()}'
            (mdir / '.done').write_text(json.dumps(src))
        reps.append(dict(apply(model, piece, maps, model, tile=float(src.get('tile', 0.3)), tint=src.get('tint', True),
                               name=src.get('name'), work=mdir), source=src.get('from'), maps_dir=str(mdir)))
        log(f'MATERIAL {piece}: {src.get("from")} ({", ".join(reps[-1]["maps"])}), a tile every {reps[-1]["tile_m"]} m')
    return reps


def status():
    import comfy
    cli = mc_cli()
    return {'materialcraft': {'ready': bool(cli), 'cli': cli}, 'comfyui': comfy.status()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    m = sub.add_parser('maps'); m.add_argument('source'); m.add_argument('--out', required=True); m.add_argument('--base', default='.')
    a = sub.add_parser('apply'); a.add_argument('model'); a.add_argument('--piece', default='model'); a.add_argument('--maps', required=True)
    a.add_argument('--tile', type=float, default=0.3); a.add_argument('--no-tint', action='store_true'); a.add_argument('--out', required=True)
    sub.add_parser('status')
    x = ap.parse_args(argv)
    if x.cmd == 'status':
        print(json.dumps(status(), indent=1))
    elif x.cmd == 'maps':
        src = json.loads(Path(x.source).read_text(encoding='utf-8'))
        print(json.dumps({k: str(v) for k, v in make_maps(src, x.out, Path(x.base)).items()}, indent=1))
    else:
        print(json.dumps(apply(x.model, x.piece, find_maps(x.maps), x.out, tile=x.tile, tint=not x.no_tint), indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
