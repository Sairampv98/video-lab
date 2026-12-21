"""Paint a built model's colours in TextureCraft, both ways (decision 16).

    python -I tools/texture_paint.py open SCRIPT CHARACTER --out OUT     a TextureCraft project of the model, then opens it
    python -I tools/texture_paint.py export SCRIPT CHARACTER             its painted colours back, without a window
    python -I tools/texture_paint.py status SCRIPT

`open` makes projects/<id>/models_paint/<character>/<character>.tcraft from the built model (OUT/models/<id>.glb): every
piece that has a picture texture (a model built with pictures taken at an angle), with that texture laid in as a fill
layer named "from the pictures", so painting starts from what the model looks like. It opens TextureCraft on it when
TEXTURECRAFT is set. Pieces coloured only at their vertices (and the built hands) have no UVs to paint on and are left
out. After a save, `export` (or the review desk's Run on / re-render) writes each piece's base colour to
models_paint/<character>/textures/, and the models step puts them on the model: the same UVs, so nothing moves.

TextureCraft and its CLI: github.com/storytold/texturecraft (MIT or Apache-2.0); TEXTURECRAFT and TEXTURECRAFT_CLI in
studio.env.
"""
import argparse, json, os, shutil, subprocess as sp, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def _env(name):
    try:
        from paths import P
        return P(name, '') or ''
    except (Exception, SystemExit):  # noqa: BLE001
        return ''


def cli():
    """texturecraft-cli (TEXTURECRAFT_CLI, or next to the TEXTURECRAFT app), or None"""
    c = _env('TEXTURECRAFT_CLI')
    if not c and _env('TEXTURECRAFT'):
        app = Path(_env('TEXTURECRAFT'))
        c = str(app.with_name('texturecraft-cli.exe' if app.suffix.lower() == '.exe' else 'texturecraft-cli'))
    for x in (c, shutil.which('texturecraft-cli')):
        if x and (Path(x).is_file() or shutil.which(x)):
            return x
    return None


def app():
    a = _env('TEXTURECRAFT')
    if not a and _env('TEXTURECRAFT_CLI'):
        c = Path(_env('TEXTURECRAFT_CLI'))
        g = c.with_name('texturecraft.exe' if c.suffix.lower() == '.exe' else 'texturecraft')
        a = str(g) if g.exists() else ''
    return a if a and Path(a).is_file() else shutil.which('texturecraft')


def paint_dir(script, cid):
    return Path(script).resolve().parent / 'models_paint' / cid


def textured_pieces(doc):
    """{material name: image index} of the mesh pieces that carry UVs and a base colour texture"""
    out = {}
    mats = doc.get('materials') or []
    for m in doc.get('meshes', []):
        for pr in m['primitives']:
            mi = pr.get('material')
            if mi is None or 'TEXCOORD_0' not in pr['attributes']:
                continue
            tex = ((mats[mi].get('pbrMetallicRoughness') or {}).get('baseColorTexture') or {}).get('index')
            if tex is not None:
                out[mats[mi].get('name') or f'material_{mi}'] = doc['textures'][tex]['source']
    return out


def paint_input(src, dst, img_dir):
    """the model's textured pieces only (TextureCraft unwraps the whole model again if any piece has no UVs, and its
    paint would no longer fit our UVs), and each piece's texture as a PNG. Returns {material name: png path}."""
    from rig_clips import read_glb, write_glb
    doc, binc = read_glb(src)
    pieces = textured_pieces(doc)
    if not pieces:
        raise SystemExit(f'{src} has no piece with a picture texture to paint (it is coloured at its vertices only: '
                         f'build it with pictures taken at an angle for a texture)')
    for m in doc['meshes']:                  # keep only the textured parts (the mouth's inside, the hands go)
        m['primitives'] = [pr for pr in m['primitives'] if 'TEXCOORD_0' in pr['attributes'] and 'material' in pr
                           and doc['materials'][pr['material']].get('name') in pieces]
    for n in doc['nodes']:
        if 'mesh' in n and not doc['meshes'][n['mesh']]['primitives']:
            del n['mesh']
            n.pop('skin', None)
    img_dir.mkdir(parents=True, exist_ok=True)
    pngs = {}
    for name, ii in pieces.items():
        im = doc['images'][ii]
        bv = doc['bufferViews'][im['bufferView']]
        o = bv.get('byteOffset', 0)
        f = img_dir / f'{name}_from_pictures.png'
        f.write_bytes(bytes(binc[o:o + bv['byteLength']]))
        pngs[name] = f
    write_glb(dst, doc, binc)
    return pngs


def make_project(model, project):
    """a TextureCraft project of the model's textured pieces, each starting from its picture texture"""
    c = cli()
    if not c:
        raise SystemExit('texturecraft-cli is not set up (TEXTURECRAFT_CLI in studio.env)')
    d = Path(project).parent
    d.mkdir(parents=True, exist_ok=True)
    pngs = paint_input(model, d / 'paint_input.glb', d / 'from_pictures')
    # TextureCraft's texture sets are square: as many pixels across as our picture atlas is wide, so the face keeps
    # its detail (up to 4096)
    from PIL import Image
    side = 0
    for f in pngs.values():
        with Image.open(f) as im:
            side = max(side, *im.size)
    res = 4096 if side > 2048 else 2048
    r = sp.run([c, 'new', str(d / 'paint_input.glb'), str(project), '--resolution', str(res)], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f'texturecraft-cli new failed: {(r.stdout + r.stderr)[-600:]}')
    info = json.loads(sp.run([c, 'info', str(project)], capture_output=True, text=True).stdout or '{}')
    if (info.get('uv') or {}).get('uvsGenerated'):
        raise SystemExit('TextureCraft made new UVs for this model, so its paint would not fit the model; left as it is')
    steps = []
    for k, ts in enumerate(info.get('textureSets') or []):
        png = pngs.get(ts.get('originalName') or ts.get('name'))
        if not png:
            continue
        steps += [{'id': 'textureSet.select', 'params': {'ts': k}},
                  {'id': 'resource.import', 'params': {'path': str(png)}},
                  {'id': 'layer.add.fill', 'params': {'name': 'from the pictures'}},
                  {'id': 'layer.fill.set', 'params': {'channel': 'baseColor', 'image': png.name}},
                  {'id': 'layer.fill.projection', 'params': {'projection': 'uv'}}]
    batch = d / 'start.json'
    batch.write_text(json.dumps({'open': str(project), 'steps': steps, 'save': str(project)}, indent=1), encoding='utf-8')
    r = sp.run([c, 'batch', '--in-place', str(batch)], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f'texturecraft-cli batch failed: {(r.stdout + r.stderr)[-600:]}')
    return {'project': str(project), 'pieces': sorted(pngs)}


def export(project, out_dir):
    """each texture set's base colour, written as <piece>.png in out_dir. Returns {piece: path}."""
    c = cli()
    if not c:
        raise SystemExit('texturecraft-cli is not set up (TEXTURECRAFT_CLI in studio.env)')
    tmp = Path(out_dir) / '_export'
    if tmp.exists():
        shutil.rmtree(tmp)
    r = sp.run([c, 'export', str(project), str(tmp)], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f'texturecraft-cli export failed: {(r.stdout + r.stderr)[-600:]}')
    got = {}
    for f in sorted(tmp.glob('*_baseColor.png')):
        piece = f.name[:-len('_baseColor.png')]
        piece = piece[len('mesh_'):] if piece.startswith('mesh_') else piece
        dst = Path(out_dir) / f'{piece}.png'
        os.replace(f, dst)
        got[piece] = dst
    shutil.rmtree(tmp, ignore_errors=True)
    return got


def apply(glb, tex_dir):
    """put the painted colours on the model: each piece whose material is named like a painted texture gets it as its
    base colour texture (the same UVs). Returns the pieces changed."""
    import io
    from rig_clips import read_glb, write_glb
    tex_dir = Path(tex_dir)
    if not tex_dir.exists():
        return []
    painted = {f.stem: f for f in tex_dir.glob('*.png')}
    if not painted:
        return []
    doc, binc = read_glb(glb)
    changed = []
    for mi, m in enumerate(doc.get('materials') or []):
        f = painted.get(m.get('name'))
        pbr = m.get('pbrMetallicRoughness') or {}
        if not f or 'baseColorTexture' not in pbr:
            continue
        raw = f.read_bytes()
        while len(binc) % 4:
            binc.append(0)
        doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(binc), 'byteLength': len(raw)})
        binc.extend(raw)
        doc['images'].append({'bufferView': len(doc['bufferViews']) - 1, 'mimeType': 'image/png', 'name': f'{m["name"]}_painted'})
        doc['textures'].append({'source': len(doc['images']) - 1})
        pbr['baseColorTexture'] = {'index': len(doc['textures']) - 1}
        changed.append(m['name'])
    if changed:
        from rig_clips import compact
        binc = compact(doc, binc)
        write_glb(glb, doc, binc)
    return changed


def cmd_open(a):
    d = paint_dir(a.script, a.character)
    project = d / f'{a.character}.tcraft'
    if not project.exists():
        model = Path(a.out) / 'models' / f'{a.character}.glb'
        if not model.exists():
            print(f'PAINT {a.character}: no built model at {model}; run the models step first')
            return 1
        rep = make_project(model, project)
        print(f'PAINT {a.character}: made {project.name} with {", ".join(rep["pieces"])} from the pictures')
    exe = app()
    if not exe:
        print(f'PAINT {a.character}: TextureCraft is not set up (TEXTURECRAFT in studio.env). Open {project} in it, paint, '
              f'save, then run: python -I tools/texture_paint.py export {a.script} {a.character}')
        return 2
    if os.environ.get('TEXTURE_PAINT_DRYRUN'):
        print(f'PAINT would run: {exe} {project}')
        return 0
    sp.Popen([exe, str(project)])
    print(f'PAINT {a.character}: TextureCraft opened on {project}. Save there, then run the pipeline from models.')
    return 0


def cmd_export(a):
    d = paint_dir(a.script, a.character)
    project = d / f'{a.character}.tcraft'
    if not project.exists():
        print(f'PAINT {a.character}: no {project}')
        return 1
    got = export(project, d / 'textures')
    print(f'PAINT {a.character}: ' + (', '.join(f'{k} -> {v.name}' for k, v in got.items()) or 'no base colours exported'))
    return 0 if got else 1


def cmd_status(a):
    root = Path(a.script).resolve().parent / 'models_paint'
    found = sorted(p.name for p in root.iterdir() if p.is_dir()) if root.exists() else []
    for c in found:
        t = sorted(f.name for f in (root / c / 'textures').glob('*.png')) if (root / c / 'textures').exists() else []
        print(f'{c}: project {"yes" if (root / c / f"{c}.tcraft").exists() else "no"}, painted: {", ".join(t) or "none yet"}')
    if not found:
        print('no TextureCraft paint')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    x = sub.add_parser('open'); x.add_argument('script'); x.add_argument('character'); x.add_argument('--out', required=True)
    x = sub.add_parser('export'); x.add_argument('script'); x.add_argument('character')
    x = sub.add_parser('status'); x.add_argument('script')
    a = ap.parse_args(argv)
    return {'open': cmd_open, 'export': cmd_export, 'status': cmd_status}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
