"""The results of the picture-to-3D test as a page on this computer only: python page/server.py RESULTS_DIR [--truth more.json] [--port 8765]

Then open http://127.0.0.1:8765. RESULTS_DIR holds in/ (the pictures) and t4/out/ (what collect.py unpacked). The folders are read on every request, so new results
appear by themselves. A person whose true model is known (the four CC0 people, or those in --truth, see score.py) is measured by score.py first, which also turns the
models the right way; for others the models are shown as they came. Needs numpy and scipy, and VIDEO_LAB set to the main clone (three.js from studio/node_modules, the
true people from dl/). Nothing is sent anywhere."""
import argparse, json, mimetypes, os, shutil, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ap = argparse.ArgumentParser(); ap.add_argument('dir'); ap.add_argument('--truth'); ap.add_argument('--port', type=int, default=8765); a = ap.parse_args()
HERE = Path(__file__).resolve().parent; G = Path(a.dir).resolve(); LAB = Path(os.environ.get('VIDEO_LAB', HERE.parents[3])); PORT = a.port
sys.path.insert(0, str(LAB / 'sheet3d/devtools'))
import true_distance as T  # noqa: E402

AB, OUT, THREE = G / 'dl/sheet3d_tests/tools/ab', G / 't4/out', LAB / 'studio/node_modules/three'; SIDES = ('front', 'left', 'back', 'right')
MORE = json.loads(Path(a.truth).read_text(encoding='utf-8')) if a.truth else {}
TRUE = {w: (Path(T.SRC) / f'{n}.glb', h) for w, (n, h) in T.WHO.items()} | {w: (Path(f), h) for w, (f, h, arms) in MORE.items()}; TRUE = {w: x for w, x in TRUE.items() if x[0].exists()}
DRAWN = {'qwen': SIDES[1:], 'qwen21': SIDES[1:], 'ideogram': SIDES[1:], 'qwen21_b': SIDES[1:], 'ideogram_b': SIDES[1:], 'zero123': tuple('012345'), 'era3d': ('front_right', 'right', 'back', 'left', 'front_left')}
busy = {'scoring': ''}


def load(f):
    try: return json.loads(Path(f).read_text(encoding='utf-8'), parse_constant=lambda x: None)          # NaN would stop the whole page
    except (OSError, ValueError): return {}


def link(kind, f):
    return f'/{kind}?v={int(f.stat().st_mtime)}' if f.exists() else None


def people(): return [f.name.removesuffix('_front.png') for f in sorted((G / 'in').glob('*_front.png'))]


def state():
    S = load(G / 'scores.json'); V = load(G / 'views_scores.json'); K = load(G / 'looks.json'); out = {'costs': load(HERE.parent / 'costs.json'), 'people': people(), 'scoring': busy['scoring'], 'who': {}}
    models = sorted({d.name for r in (AB, OUT) if r.is_dir() for d in r.iterdir() if d.is_dir()}); times = {m: load(OUT / m / 'times.json') for m in models}
    for w in out['people']:
        L = []
        for m in models:
            u = link(f'model/{m}/{w}', AB / m / w / 'model.glb') if w in TRUE else link(f'raw/{m}/{w}', OUT / m / f'{w}.glb')
            if not u: continue
            r, t = S.get(m, {}).get(w, {}), times[m].get('people', {}).get(w, {})
            L.append({'model': m, 'url': u, 'all': r.get('all'), 'triangles': r.get('triangles') or t.get('triangles'), 's': t.get('s'), 'gpu_mb': times[m].get('gpu_mb_most')})
        pics = {'true': {v: link(f'in/{w}_{v}.png', G / 'in' / f'{w}_{v}.png') for v in SIDES}}
        for m, VS in DRAWN.items():
            p = {v: link(f'drawn/{m}/{w}_{v}.png', OUT / m / f'{w}_{v}.png') for v in VS}
            if any(p.values()): pics[m] = p
        out['who'][w] = {'true': link(f'true/{w}', TRUE[w][0]) if w in TRUE else None, 'height': TRUE[w][1] if w in TRUE else 1.75, 'models': L, 'pics': pics, 'views': {m: x[w] for m, x in V.items() if w in x}, 'sheet': link(f'looks/{w}.png', G / 'looks' / f'{w}.png'), 'looks': K.get(w, {})}
    try: D = max((G / 't4').glob('log*/done.txt'), key=lambda f: f.stat().st_mtime); out['done'] = D.read_text().splitlines()[-12:]; out['fetched'] = time.strftime('%d %b %H:%M', time.localtime(D.stat().st_mtime))
    except OSError: out['done'] = []
    return out


def file(path):
    """only these places, and never a path that leaves them"""
    p = [x for x in path.split('/') if x]
    if any(x in ('.', '..') or ':' in x or '\\' in x for x in p): return None
    if not p: return HERE / 'index.html'
    if p[0] == 'three': return THREE.joinpath(*p[1:])
    if p[0] == 'in' and len(p) == 2: return G / 'in' / p[1]
    if p[0] == 'drawn' and len(p) == 3 and p[1] in DRAWN and p[2].endswith('.png'): return OUT / p[1] / p[2]
    if p[0] == 'looks' and len(p) == 2 and p[1].endswith('.png'): return G / 'looks' / p[1]
    if p[0] == 'true' and len(p) == 2: return TRUE.get(p[1], (None,))[0]
    if p[0] == 'model' and len(p) == 3: return AB / p[1] / p[2] / 'model.glb'
    if p[0] == 'raw' and len(p) == 3: return OUT / p[1] / f'{p[2]}.glb'


class Page(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def do_GET(self):
        if self.headers.get('Host') not in (f'127.0.0.1:{PORT}', f'localhost:{PORT}'): return self.answer(403, b'', 'text/plain')
        path = unquote(urlsplit(self.path).path)
        if path == '/state': return self.answer(200, json.dumps(state()).encode(), 'application/json')
        f = file(path)
        if not f or not f.is_file(): return self.answer(404, b'not found', 'text/plain')
        kind = 'text/javascript' if f.suffix == '.js' else 'model/gltf-binary' if f.suffix == '.glb' else mimetypes.guess_type(f.name)[0] or 'application/octet-stream'
        self.answer(200, f.read_bytes(), kind, 'max-age=86400' if '?v=' in self.path or path.startswith('/three') else 'no-store')

    def answer(self, code, body, kind, keep='no-store'):
        try:
            self.send_response(code); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control', keep); self.end_headers(); self.wfile.write(body)
        except (ConnectionError, TimeoutError): pass

    def log_message(self, *a): pass


def drawn(cmd, root, log):
    """measures the drawn sides again when a picture is newer than the last result"""
    o = root / 'views_scores.json'; new = max((f.stat().st_mtime for m in DRAWN for f in (root / 't4/out' / m).glob('*.png')), default=0)
    if new and (not o.exists() or o.stat().st_mtime < new) and time.time() - new > 20:
        r = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, 'VIDEO_LAB': str(LAB)})
        if r.returncode: log.write_text(r.stderr[-2000:], encoding='utf-8'); o.touch()


def looks(cmd, root, log):
    """draws the finished models beside the true person when one of them is newer than the last result"""
    o = root / 'looks.json'; new = max((f.stat().st_mtime for f in AB.glob('*/*/model.glb')), default=0)
    if new and (not o.exists() or o.stat().st_mtime < new):
        r = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, 'VIDEO_LAB': str(LAB)}, creationflags=0x4000 if os.name == 'nt' else 0)
        if r.returncode: log.write_text(r.stderr[-2000:], encoding='utf-8'); o.touch()


def score():
    """models that came in and are newer than their turned copy; one that failed is tried again only when its file changes"""
    tried = {}
    while True:
        try:
            drawn([sys.executable, str(HERE.parent / 'views_score.py'), str(G), *(['--truth', a.truth] if a.truth else [])], G, G / 'views.log'); new = {}
            for f in OUT.glob('*/*.glb'):
                t = f.stat().st_mtime; o = AB / f.parent.name / f.stem / 'model.glb'
                if f.stem in TRUE and time.time() - t > 20 and tried.get(f) != t and (not o.exists() or o.stat().st_mtime < t): new.setdefault(f.parent.name, []).append((f, t))
            if new:
                busy['scoring'] = ', '.join(new)
                for m, L in new.items():
                    (G / 'raw' / m).mkdir(parents=True, exist_ok=True)
                    for f, _ in L: shutil.copyfile(f, G / 'raw' / m / f.name)
                r = subprocess.run([sys.executable, str(HERE.parent / 'score.py'), str(G), '--models', ','.join(new), *(['--truth', a.truth] if a.truth else [])], capture_output=True, text=True, env={**os.environ, 'VIDEO_LAB': str(LAB)})
                with open(G / 'score.log', 'a', encoding='utf-8') as o: o.write(time.strftime('%d %H:%M ') + ','.join(new) + '\n' + r.stdout[-3000:] + r.stderr[-1500:] + '\n')
                tried.update(x for L in new.values() for x in L)
        except Exception as e: print('scoring:', e, flush=True)
        busy['scoring'] = ''; looks([sys.executable, str(HERE.parent / 'looks.py'), str(G), *(['--truth', a.truth] if a.truth else [])], G, G / 'looks.log'); time.sleep(30)


if __name__ == '__main__':
    s = ThreadingHTTPServer(('127.0.0.1', PORT), Page); threading.Thread(target=score, daemon=True).start(); print(f'http://127.0.0.1:{PORT}', flush=True); s.serve_forever()
