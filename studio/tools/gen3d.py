"""3D model generators beside sheet3d: picture to 3D (TripoSR, Stable Fast 3D), text to 3D, and a model changed with
words (TRELLIS), and a dressed person with bones and a face from words (MakeHuman, tools/makehuman.py). Nothing is bundled: put a generator's folder (its code and weights) in GEN3D_DIR and the studio finds
it, offers it in the review desk's Models page, and runs it on the fastest accelerator there is. See studio/GEN3D.md.

    python -I tools/gen3d.py list                       which generators are ready, and the accelerators found
    python -I tools/gen3d.py run ID --image P --out model.glb [--device auto]
    python -I tools/gen3d.py run trellis_image --image front.png left.png back.png right.png --out model.glb
    python -I tools/gen3d.py run ID --prompt "a spotted deer" --out model.glb
    python -I tools/gen3d.py run ID --mesh in.glb --prompt "clean, smooth fur" --out model.glb

The generators are listed in studio/gen3d/backends.json (and GEN3D_EXTRA, a file with more, for your own). A
generator is ready when every path in its "needs" is in its folder. Its Python is <folder>/.venv (or venv, env), else
GEN3D_PY, else the Python running this. "auto" asks that Python's torch which accelerator it can use (tools/accel.py)
and takes the best one the generator accepts.
"""
import argparse, json, os, shutil, subprocess as sp, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))
from paths import P  # noqa: E402
import accel  # noqa: E402

REG = STUDIO / 'gen3d' / 'backends.json'
TASKS = ('image_to_3d', 'text_to_3d', 'edit_3d')


def registry():
    reg = json.loads(REG.read_text(encoding='utf-8'))['backends']
    extra = os.environ.get('GEN3D_EXTRA') or P('GEN3D_EXTRA', '')
    if extra and Path(extra).exists():
        reg.update(json.loads(Path(extra).read_text(encoding='utf-8'))['backends'])
    return reg


def root():
    return Path(os.environ.get('GEN3D_DIR') or P('GEN3D_DIR', '') or Path(P('STUDIO_OUT')) / 'models' / 'gen3d')


def folder(bid, b):
    return root() / b.get('same_folder_as', bid)


def python_for(d):
    for v in ('.venv', 'venv', 'env'):
        for exe in ('bin/python', 'Scripts/python.exe'):
            if (d / v / exe).exists():
                return str(d / v / exe)
    return os.environ.get('GEN3D_PY') or P('GEN3D_PY', '') or sys.executable


def status(bid, b):
    d = folder(bid, b)
    missing = [n for n in b.get('needs', []) if not (d / n).exists()]
    return {'id': bid, 'name': b['name'], 'tasks': b['tasks'], 'licence': b['licence'], 'repo': b['repo'],
            'weights_from': b.get('weights_from', ''), 'devices': b.get('devices', ['cpu']), 'notes': b.get('notes', ''),
            'folder': str(d), 'ready': d.is_dir() and not missing, 'missing': missing if d.is_dir() else ['the folder itself'],
            'python': python_for(d) if d.is_dir() else None}


def list_all(probe=True):
    """{'generators': [...], 'system': [...], 'pythons': {python: probe}}"""
    gens = [status(i, b) for i, b in registry().items()]
    pys = {}
    if probe:
        for g in gens:
            if g['ready'] and g['python'] not in pys:
                pys[g['python']] = accel.probe(g['python'])
        for g in gens:
            if g['ready']:
                g['device'] = accel.best(pys.get(g['python']), g['devices'])
    return {'generators': gens, 'system': accel.system(), 'pythons': pys, 'folder': str(root())}


def run(bid, image=None, prompt=None, mesh=None, out=None, device='auto', seed=1, timeout=None, log=print):
    """image: a picture, or a list of pictures of one subject; a generator without {images} in its command gets the first"""
    images = [str(Path(p).resolve()) for p in ([image] if isinstance(image, (str, Path)) else image or [])]
    reg = registry()
    if bid not in reg:
        raise SystemExit(f'GEN3D: no generator {bid} (have {", ".join(sorted(reg))})')
    b = reg[bid]
    st = status(bid, b)
    if not st['ready']:
        raise SystemExit(f'GEN3D {bid}: not ready, missing in {st["folder"]}: {", ".join(st["missing"])}')
    need = {'image_to_3d': image, 'text_to_3d': prompt, 'edit_3d': mesh and prompt}
    task = next((t for t in b['tasks'] if need.get(t)), None)
    if not task:
        raise SystemExit(f'GEN3D {bid}: does {", ".join(b["tasks"])}; give ' +
                         {'image_to_3d': '--image', 'text_to_3d': '--prompt', 'edit_3d': '--mesh and --prompt'}[b['tasks'][0]])
    d = folder(bid, b)
    py = st['python']
    if device == 'auto':
        device = accel.best(accel.probe(py), b.get('devices'))
    if device not in b.get('devices', ['cpu']) and device != 'cpu':
        raise SystemExit(f'GEN3D {bid}: cannot run on {device} (takes {", ".join(b["devices"])})')
    if device == 'cpu' and 'cpu' not in b.get('devices', ['cpu']):
        raise SystemExit(f'GEN3D {bid}: needs {" or ".join(b["devices"])}, and none was found on this computer')
    out = Path(out).resolve()                      # the generator runs in its own folder
    work = out.parent / f'_{out.stem}_{bid}_work'
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    tok = {'py': py, 'dir': str(d), 'weights': str(d / 'weights'), 'image': images[0] if images else '',
           'prompt': prompt or '', 'mesh': str(Path(mesh).resolve()) if mesh else '', 'work': str(work), 'device': device,
           'seed': str(seed), 'adapters': str(STUDIO / 'gen3d' / 'adapters'), 'tools': str(HERE)}
    cmd = [y for x in b['cmd'] for y in (images if x == '{images}' else [_fill(x, tok)])]
    if len(images) > 1 and '{images}' not in b['cmd']:
        log(f'GEN3D {bid}: takes one picture, so it gets {Path(images[0]).name} only')
        images = images[:1]
    log(f'GEN3D {bid} ({task}) on {device}: {" ".join(cmd[:3])} ...')
    t0 = time.time()
    if b.get('about_minutes'):
        log(f'GEN3D {bid}: takes about {b["about_minutes"]} minutes; its progress is in {work / "log.txt"}')
    with open(work / 'log.txt', 'w', encoding='utf-8') as f:                  # written as it runs
        r = sp.run(cmd, stdout=f, stderr=sp.STDOUT, timeout=timeout or b.get('timeout', 3600), cwd=str(d), env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    res = Path(_fill(b['output'], tok))
    if r.returncode != 0 or not res.exists():
        raise SystemExit(f'GEN3D {bid}: failed (exit {r.returncode}); the log is {work / "log.txt"}\n{(work / "log.txt").read_text(encoding="utf-8", errors="replace")[-800:]}')
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(res, out)
    info = {'generator': bid, 'task': task, 'device': device, 'seconds': round(time.time() - t0, 1), 'licence': b['licence'],
            'image': images[0] if len(images) == 1 else images or None, 'prompt': prompt, 'mesh': mesh, 'seed': seed}
    out.with_suffix('.gen3d.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf-8')
    shutil.rmtree(work, ignore_errors=True)
    log(f'GEN3D {bid}: {out} in {info["seconds"]} s')
    return info


def fit_height(src, dst, height_m, front_axis=None):
    """a generated model at the script's height: a new root node scales it, stands it on the floor (y = 0) and centres
    it; positions are read from the accessors' min and max (glTF requires them for POSITION)"""
    import struct
    b = Path(src).read_bytes()
    n = struct.unpack('<I', b[12:16])[0]
    doc = json.loads(b[20:20 + n])
    rest = b[20 + n:]
    lo, hi = [1e9] * 3, [-1e9] * 3
    for m in doc.get('meshes', []):
        for p in m['primitives']:
            a = doc['accessors'][p['attributes']['POSITION']]
            if 'min' in a:
                lo = [min(x, y) for x, y in zip(lo, a['min'])]
                hi = [max(x, y) for x, y in zip(hi, a['max'])]
    if hi[1] <= lo[1]:
        raise SystemExit(f'GEN3D: {src} has no positions to measure')
    k = float(height_m) / (hi[1] - lo[1])
    scene = doc['scenes'][doc.get('scene', 0)]
    doc['nodes'].append({'name': 'fit_height', 'children': list(scene['nodes']), 'scale': [k, k, k],
                         'translation': [-k * (lo[0] + hi[0]) / 2, -k * lo[1], -k * (lo[2] + hi[2]) / 2]})
    scene['nodes'] = [len(doc['nodes']) - 1]
    j = json.dumps(doc, separators=(',', ':')).encode()
    j += b' ' * (-len(j) % 4)
    body = struct.pack('<I4s', len(j), b'JSON') + j + rest
    Path(dst).write_bytes(struct.pack('<4sII', b'glTF', 2, 12 + len(body)) + body)
    return k


def _fill(x, tok):
    for k, v in tok.items():
        x = x.replace('{' + k + '}', v)
    return x


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('list')
    r = sub.add_parser('run')
    r.add_argument('id'); r.add_argument('--image', nargs='+'); r.add_argument('--prompt'); r.add_argument('--mesh')
    r.add_argument('--out', required=True); r.add_argument('--device', default='auto'); r.add_argument('--seed', type=int, default=1)
    a = ap.parse_args(argv)
    if a.cmd == 'list':
        res = list_all()
        for g in res['generators']:
            print(f'{g["id"]:13s} {"ready on " + g.get("device", "?") if g["ready"] else "not here"}  {g["name"]} '
                  f'({", ".join(g["tasks"])}){"" if g["ready"] else "; missing: " + ", ".join(g["missing"])}')
        for s in res['system']:
            print(f'  {s["kind"]}: {s["name"]} ({s["vendor"]})')
        print(f'generators folder: {res["folder"]}')
        return 0
    run(a.id, a.image, a.prompt, a.mesh, a.out, a.device, a.seed)
    return 0


if __name__ == '__main__':
    sys.exit(main())
