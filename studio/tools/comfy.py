"""Send a material job to ComfyUI on this computer and bring back its maps (decision 11).

    python -I tools/comfy.py status                 is ComfyUI running, on what device, and which workflows are ready
    python -I tools/comfy.py run tatami_text --prompt "worn brown leather" --out DIR

The studio does not install or run ComfyUI: you start it (it serves http://127.0.0.1:8188 by default; COMFYUI_URL in
studio.env for another address). The workflows are described in studio/comfy/workflows/<id>.json: what nodes and
models each needs, and where it comes from. The graph itself is yours: build or open the workflow in ComfyUI, type
{{prompt}} in its prompt box (and {{negative}}, {{image}} in a Load Image box, if it has them), and save it with
Workflow > Export (API) as studio/comfy/workflows/<id>.api.json. A workflow is ready when that file is there, ComfyUI is
running, and the nodes and models it needs are installed in ComfyUI. ComfyUI itself uses your GPU (NVIDIA, AMD, Intel,
Apple) or the CPU, and status shows which.

A run fills the placeholders, gives every seed a new value (or the one you set), queues the graph, waits for it, and
downloads every image its Save Image nodes wrote. Each image is named by the map kind its file name or its node's title
says (basecolor, normal, roughness, metallic, height, ao): name the Save Image nodes' prefixes that way.
"""
import argparse, json, os, random, sys, time, urllib.parse, urllib.request, uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))
from paths import P  # noqa: E402

WF = STUDIO / 'comfy' / 'workflows'


def url():
    return (os.environ.get('COMFYUI_URL') or P('COMFYUI_URL', '') or 'http://127.0.0.1:8188').rstrip('/')


def _get(path, timeout=5):
    with urllib.request.urlopen(url() + path, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def _post(path, body, ctype='application/json', timeout=30):
    req = urllib.request.Request(url() + path, data=body, headers={'Content-Type': ctype}, method='POST')
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8') or '{}')


def workflows():
    out = {}
    for f in sorted(WF.glob('*.json')):
        if f.name.endswith('.api.json'):
            continue
        d = json.loads(f.read_text(encoding='utf-8'))
        d['id'] = f.stem
        d['api_file'] = (WF / f'{f.stem}.api.json').as_posix()
        out[f.stem] = d
    return out


def status():
    """ComfyUI's state and each workflow's: ready, or what is missing"""
    wfs = workflows()
    res = {'url': url(), 'running': False, 'devices': [], 'workflows': []}
    nodes, models = set(), {}
    try:
        st = _get('/system_stats')
        res['running'] = True
        res['devices'] = [{'name': d.get('name'), 'type': d.get('type'), 'vram_gb': round((d.get('vram_total') or 0) / 2**30, 1)}
                          for d in st.get('devices', [])]
        res['version'] = (st.get('system') or {}).get('comfyui_version')
        nodes = set(_get('/object_info', timeout=30))
    except Exception as e:  # noqa: BLE001
        res['error'] = f'ComfyUI is not answering at {url()} ({type(e).__name__})'
    for wid, w in wfs.items():
        miss = []
        if not Path(w['api_file']).exists():
            miss.append(f'the workflow file comfy/workflows/{wid}.api.json (Export (API) from ComfyUI)')
        if res['running']:
            for n in w.get('needs', {}).get('nodes', []):
                if not any(n.lower() in k.lower() for k in nodes):
                    miss.append(f'nodes like {n}')
            for folder, names in w.get('needs', {}).get('models', {}).items():
                if folder not in models:
                    try:
                        models[folder] = _get(f'/models/{folder}')
                    except Exception:  # noqa: BLE001
                        models[folder] = []
                for n in names:
                    if not any(n.lower() in m.lower() for m in models[folder]):
                        miss.append(f'{folder}/{n}*')
        else:
            miss.append('ComfyUI running')
        res['workflows'].append({'id': wid, 'name': w.get('name', wid), 'ready': not miss, 'missing': miss,
                                 'licence': w.get('licence', ''), 'from': w.get('from', ''), 'takes': w.get('takes', ['prompt']),
                                 'notes': w.get('notes', '')})
    return res


def _upload(image):
    """send a picture to ComfyUI's input folder; its name there"""
    data = Path(image).read_bytes()
    bnd = uuid.uuid4().hex
    name = f'studio_{uuid.uuid4().hex[:8]}{Path(image).suffix.lower()}'
    body = (f'--{bnd}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n'
            ).encode() + data + f'\r\n--{bnd}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--{bnd}--\r\n'.encode()
    return _post('/upload/image', body, f'multipart/form-data; boundary={bnd}').get('name', name)


def fill(graph, values, seed):
    """the graph with {{name}} placeholders filled and its seeds set"""
    rng = random.Random(seed)
    g = json.loads(json.dumps(graph))
    used = set()
    for node in g.values():
        for k, v in list(node.get('inputs', {}).items()):
            if isinstance(v, str) and '{{' in v:
                for name, val in values.items():
                    if '{{' + name + '}}' in v:
                        v = v.replace('{{' + name + '}}', str(val))
                        used.add(name)
                node['inputs'][k] = v
            elif k in ('seed', 'noise_seed') and isinstance(v, (int, float)):
                node['inputs'][k] = seed if seed is not None else rng.randrange(2 ** 48)
    return g, used


def run(wid, prompt='', negative='', image=None, seed=None, out='.', timeout=3600, log=print):
    """run a workflow; {map kind: file} in out"""
    import materials
    wfs = workflows()
    if wid not in wfs:
        raise SystemExit(f'no ComfyUI workflow {wid} (comfy/workflows has {", ".join(wfs) or "none"})')
    api = Path(wfs[wid]['api_file'])
    if not api.exists():
        raise SystemExit(f'{wid}: export the workflow from ComfyUI as {api} (studio/MATERIALS.md)')
    graph = json.loads(api.read_text(encoding='utf-8'))
    if 'nodes' in graph and 'links' in graph:
        raise SystemExit(f'{api.name} is a normal workflow file: save it with Workflow > Export (API) instead')
    try:
        _get('/system_stats')
    except Exception:  # noqa: BLE001
        raise SystemExit(f'ComfyUI is not running at {url()}: start it, or set COMFYUI_URL in studio.env')
    values = {'prompt': prompt, 'negative': negative}
    if image:
        values['image'] = _upload(image)
    g, used = fill(graph, values, seed)
    if prompt and 'prompt' not in used:
        log(f'COMFY {wid} WARN: the workflow has no {{{{prompt}}}}: your words were not used')
    cid = uuid.uuid4().hex
    q = _post('/prompt', json.dumps({'prompt': g, 'client_id': cid}).encode())
    if q.get('node_errors'):
        raise SystemExit(f'ComfyUI refused the workflow: {json.dumps(q["node_errors"])[:400]}')
    pid = q['prompt_id']
    log(f'COMFY {wid}: queued ({pid[:8]}), waiting')
    t0 = time.time()
    while True:
        h = _get(f'/history/{pid}', timeout=30)
        if pid in h:
            h = h[pid]
            st = h.get('status', {})
            if st.get('status_str') == 'error':
                raise SystemExit(f'ComfyUI failed: {json.dumps(st.get("messages", []))[-400:]}')
            if st.get('completed', True):
                break
        if time.time() - t0 > timeout:
            raise SystemExit(f'ComfyUI took longer than {timeout} s')
        time.sleep(1.0)
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    maps = {}
    for nid, o in h.get('outputs', {}).items():
        title = ((g.get(nid) or {}).get('_meta') or {}).get('title', '')
        for im in o.get('images', []):
            if im.get('type') == 'temp':
                continue
            qs = urllib.parse.urlencode({'filename': im['filename'], 'subfolder': im.get('subfolder', ''), 'type': im.get('type', 'output')})
            with urllib.request.urlopen(f'{url()}/view?{qs}', timeout=120) as r:
                data = r.read()
            kind = materials.kind_of(im['filename']) or materials.kind_of(title.replace(' ', '_'))
            name = f'{kind}{Path(im["filename"]).suffix}' if kind and kind not in maps else im['filename']
            (out / name).write_bytes(data)
            if kind and kind not in maps:
                maps[kind] = out / name
    log(f'COMFY {wid}: {", ".join(sorted(maps)) or "no maps"} in {time.time() - t0:.0f} s')
    return maps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('status')
    r = sub.add_parser('run'); r.add_argument('workflow'); r.add_argument('--prompt', default=''); r.add_argument('--negative', default='')
    r.add_argument('--image'); r.add_argument('--seed', type=int); r.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    if a.cmd == 'status':
        print(json.dumps(status(), indent=1))
    else:
        print(json.dumps({k: str(v) for k, v in run(a.workflow, a.prompt, a.negative, a.image, a.seed, a.out).items()}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
