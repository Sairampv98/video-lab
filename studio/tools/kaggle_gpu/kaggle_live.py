"""Works in a Kaggle notebook session that a person has opened, through its Jupyter address. Guide: studio/guides/kaggle-gpu.md

    python kaggle_live.py kernels                    the kernels of the session, and whether they are busy
    python kaggle_live.py run FILE.py [SECONDS]      runs the file's text in a kernel of our own and prints what it says (default 45 s)
    python kaggle_live.py hold [HOURS]               keeps the notebook's own kernel busy until /content/ready/all_done exists
    python kaggle_live.py put LOCAL [REMOTE]         sends a file to /kaggle/working
    python kaggle_live.py get REMOTE LOCAL           fetches a file from /kaggle/working

The address holds an access token. It is read from the file that KAGGLE_SERVER names, else from ~/.kaggle/jupyter_server.txt, and never printed.
Needs `requests` and `websocket-client`."""
import base64
import json
import os
import sys
import time
import uuid
from pathlib import Path

HOLD = '''import time
from pathlib import Path
end = time.time() + {s}
while time.time() < end and not Path('/content/ready/all_done').exists(): time.sleep(5)
'''


def server_file(): return Path(os.environ.get('KAGGLE_SERVER') or Path.home() / '.kaggle/jupyter_server.txt')
def address(): return server_file().read_text(encoding='utf-8').strip().rstrip('/')


def hide(text, url):
    """error texts of requests and websocket hold the whole address"""
    for x in sorted({url, *(p for p in url.split('/')[3:] if len(p) > 40)}, key=len, reverse=True): text = str(text).replace(x, 'SERVER')
    return text


def api(url, method, path, **k):
    import requests
    r = requests.request(method, f'{url}/api/{path}', timeout=60, **k)
    if not r.ok: raise SystemExit(hide(f'{method} {path}: {r.status_code} {r.text[:300]}', url))
    return r.json()


def own_kernel(url):
    """the notebook's kernel may be held for hours, so the short commands get a second one, which is used again the next time"""
    note = server_file().with_suffix('.kernel'); ids = [k['id'] for k in api(url, 'GET', 'kernels')]
    if note.exists() and note.read_text() in ids: return note.read_text()
    k = api(url, 'POST', 'kernels', json={'name': 'python3'})['id']; note.write_text(k); return k


def run(url, kernel, code, seconds):
    import websocket
    me, mid, end = uuid.uuid4().hex, uuid.uuid4().hex, time.time() + seconds
    ws = websocket.create_connection(url.replace('https', 'wss', 1) + f'/api/kernels/{kernel}/channels?session_id={me}', timeout=30)
    ws.send(json.dumps({'header': {'msg_id': mid, 'username': 'me', 'session': me, 'msg_type': 'execute_request', 'version': '5.3'}, 'parent_header': {}, 'metadata': {},
                        'channel': 'shell', 'content': {'code': code, 'silent': False, 'store_history': False, 'user_expressions': {}, 'allow_stdin': False}}))
    while time.time() < end:
        ws.settimeout(max(0.1, end - time.time()))
        try: m = json.loads(ws.recv())
        except websocket.WebSocketTimeoutException: break
        if m['parent_header'].get('msg_id') != mid: continue
        t, c = m['msg_type'], m['content']
        if t == 'stream': print(c['text'], end='', flush=True)
        elif t == 'execute_result': print(c['data'].get('text/plain', ''))
        elif t == 'error': print(c['ename'], c['evalue']); return 1
        elif t == 'status' and c['execution_state'] == 'idle': return 0
    print('time is up; the code goes on in the session'); return 2


def main(a):
    if not a or a[0] not in ('kernels', 'run', 'hold', 'put', 'get'): raise SystemExit(__doc__)
    url = address()
    try:
        if a[0] == 'kernels': print([(k['name'], k['execution_state'], k['last_activity']) for k in api(url, 'GET', 'kernels')])
        elif a[0] == 'run': return run(url, own_kernel(url), Path(a[1]).read_text(encoding='utf-8'), float(a[2]) if len(a) > 2 else 45)
        elif a[0] == 'hold':
            mine = own_kernel(url); s = float(a[1] if len(a) > 1 else 6) * 3600
            return run(url, next(k['id'] for k in api(url, 'GET', 'kernels') if k['id'] != mine), HOLD.format(s=s), s + 60)
        elif a[0] == 'put':
            n = a[2] if len(a) > 2 else Path(a[1]).name
            print(api(url, 'PUT', f'contents/{n}', json={'type': 'file', 'format': 'base64', 'content': base64.b64encode(Path(a[1]).read_bytes()).decode()})['size'], 'bytes')
        elif a[0] == 'get':
            d = base64.b64decode(api(url, 'GET', f'contents/{a[1]}', params={'format': 'base64', 'type': 'file'})['content']); Path(a[2]).write_bytes(d); print(len(d), 'bytes')
    except SystemExit: raise
    except Exception as e: raise SystemExit(hide(f'{type(e).__name__}: {e}', url))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
