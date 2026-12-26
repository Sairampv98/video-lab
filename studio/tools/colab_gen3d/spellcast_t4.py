"""Pixal3D the way Spellcast3D runs it, on a T4, without its web page: python3 spellcast_t4.py pixal3d|pixal3d_mv --people a,b [--resolution 1024] [--seed 0]

pixal3d     the front picture alone                    out/pixal3d/WHO.glb
pixal3d_mv  front, left, back and right                out/pixal3d_mv/WHO.glb      (the person's own left; it faces left in the picture, as with ours)

Starts launchers/pixal3d_server.py on 127.0.0.1, sends every person in one batch, as the hub does, and stops the server at the end. Each network is loaded once
for the whole batch, so the time of a batch counts, not that of one person: log/MODEL.json has both, and the most GPU and main memory. Needs spellcast.sh.
"""
import argparse, json, os, signal, subprocess, sys, threading, time, urllib.request
from pathlib import Path

C = Path(os.environ.get('GEN3D_ROOT', '/content')); S = C / 'src/spellcast3d'; PORT = 7802; AZIMUTH = {'front': 0, 'left': 90, 'back': 180, 'right': 270}


def request(model, people, resolution, seed):
    P = S / 'projects/gen3d'; views = tuple(AZIMUTH) if model.endswith('_mv') else ('front',)
    items = [{'id': w, 'image_path': str(P / 'in' / f'{w}_front.png'), 'out_path': str(P / model / f'{w}.glb'), 'seed': seed, 'resolution': resolution, 'decimation_target': 200000, 'texture_size': 2048,
              'views': [{'image_path': str(P / 'in' / f'{w}_{v}.png'), 'azimuth': AZIMUTH[v]} for v in views] if len(views) > 1 else None} for w in people]
    return {'batch_id': f'{model}-{int(time.time())}', 'work_dir': str(P / 'temp' / f'mesh-{model}'), 'items': items}


def call(path, body=None):
    q = urllib.request.Request(f'http://127.0.0.1:{PORT}{path}', None if body is None else json.dumps(body).encode(), {'Content-Type': 'application/json'})
    with urllib.request.urlopen(q, timeout=60) as r: return json.load(r)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('model', choices=('pixal3d', 'pixal3d_mv')); ap.add_argument('--people', required=True); ap.add_argument('--resolution', type=int, default=1024)
    ap.add_argument('--seed', type=int, default=0); ap.add_argument('--show', action='store_true', help='print the request and stop'); a = ap.parse_args()
    b = request(a.model, a.people.split(','), a.resolution, a.seed)
    if a.show: return print(json.dumps(b, indent=1))
    P = S / 'projects/gen3d'; (P / 'in').mkdir(parents=True, exist_ok=True); (P / a.model).mkdir(exist_ok=True); (C / 'out' / a.model).mkdir(parents=True, exist_ok=True)
    for i in b['items']:
        for f in {i['image_path'], *(v['image_path'] for v in i['views'] or [])}: (P / 'in' / Path(f).name).write_bytes((C / 'in' / Path(f).name).read_bytes())
    sys.path.insert(0, str(S / 'code'))
    from spellcast import paths
    env = paths.clean_env('pixal3d', extra={}); peak = [0, 0]; stop = threading.Event()

    def look():
        while not stop.wait(1):
            try: peak[0] = max(peak[0], int(subprocess.run(['nvidia-smi', '-i', os.environ.get('CUDA_VISIBLE_DEVICES', '0'), '--query-gpu=memory.used', '--format=csv,noheader,nounits'], capture_output=True, text=True).stdout or 0))
            except ValueError: pass
            m = {x.split(':')[0]: int(x.split()[1]) for x in open('/proc/meminfo')}; peak[1] = max(peak[1], (m['MemTotal'] - m['MemAvailable']) // 1024)
    threading.Thread(target=look, daemon=True).start(); t = time.time()
    srv = subprocess.Popen([str(paths.venv_python('pixal3d')), str(paths.LAUNCHERS / 'pixal3d_server.py'), '--repo', str(paths.PIXAL3D_DIR), '--port', str(PORT), '--projects-root', str(paths.PROJECTS)],
                           cwd=paths.PIXAL3D_DIR, env=env, start_new_session=True)
    try:
        while True:
            assert srv.poll() is None, f'the server ended with {srv.returncode}'
            assert time.time() - t < 900, 'the server did not answer within 15 minutes'
            try:
                if call('/spellcast/health')['ready']: break
            except OSError: time.sleep(3)
        ready = time.time() - t; print('server ready', round(ready), 's', call('/spellcast/health'), flush=True); print(call('/spellcast/batch', b), flush=True); said = ''
        while True:
            assert srv.poll() is None, f'the server ended with {srv.returncode}'
            s = call(f"/spellcast/batch/{b['batch_id']}"); now = f"{s['part']} {s['current']}"
            if now != said: said = now; print(round(s['seconds']), 's', now, flush=True)
            if s['state'] != 'running': break
            time.sleep(3)
    finally:
        stop.set()
        if srv.poll() is None:
            os.killpg(srv.pid, signal.SIGTERM)
            try: srv.wait(30)
            except subprocess.TimeoutExpired: os.killpg(srv.pid, signal.SIGKILL)
    done = [i['id'] for i in b['items'] if Path(i['out_path']).exists()]
    for w in done: (C / 'out' / a.model / f'{w}.glb').write_bytes((P / a.model / f'{w}.glb').read_bytes())
    log = {'people': a.people.split(','), 'made': done, 'resolution': a.resolution, 'start_s': round(ready), 'batch_s': s['seconds'], 'gpu_mb': peak[0], 'ram_mb': peak[1], 'items': s['items'], 'error': s['error']}
    (C / 'log' / f'{a.model}_{b["batch_id"].split("-")[-1]}.json').write_text(json.dumps(log, indent=1)); print(json.dumps({k: v for k, v in log.items() if k != 'items'}))
    sys.exit(len(done) != len(b['items']))


if __name__ == '__main__': main()
