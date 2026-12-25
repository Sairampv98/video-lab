"""Stays connected to the Colab runtime while runner.py works there, and copies every finished file.

    python watch.py CONNECTION OUT_DIR [--until "name of a step"] [--minutes 50]

CONNECTION is a file with COLAB_URL='...' and COLAB_TOKEN='...' (from get_runtime; the token lives one hour and never belongs into a repository).
It opens one cell, as a notebook would, which shows the queue's progress until the queue is empty. Two runtimes with nothing but detached
processes were taken away about ten minutes after the last cell. Needs aiohttp. Ends when the step is done, a step fails, or the time is up.
"""
import argparse
import asyncio
import re
import time
import urllib.parse
import uuid
from pathlib import Path

import aiohttp

CELL = '''
import time
from pathlib import Path
end = time.time() + %d
while time.time() < end:
    left = [x for x in Path('/content/queue.txt').read_text().splitlines() if x.strip()]; now = Path('/content/now.txt').read_text()
    print(time.strftime('%%H:%%M'), now or 'nothing to do', '|', len(left), 'waiting', flush=True)
    if not left and not now: break
    time.sleep(30)
'''


async def cell(s, url, seconds, state):
    """one cell in a kernel of its own; its output is kept in state"""
    async with s.post(f'{url}/api/kernels', json={'name': 'python3'}) as r: r.raise_for_status(); k = (await r.json())['id']
    try:
        async with s.ws_connect(f'{url}/api/kernels/{k}/channels?session_id={uuid.uuid4().hex}', heartbeat=30, max_msg_size=0) as ws:
            head = {'msg_id': uuid.uuid4().hex, 'username': '', 'session': uuid.uuid4().hex, 'msg_type': 'execute_request', 'version': '5.3'}
            await ws.send_json({'header': head, 'parent_header': {}, 'metadata': {}, 'channel': 'shell', 'buffers': [],
                                'content': {'code': CELL % seconds, 'silent': False, 'store_history': False, 'user_expressions': {}, 'allow_stdin': False, 'stop_on_error': True}})
            async for m in ws:
                if m.type != aiohttp.WSMsgType.TEXT: continue
                d = m.json()
                if d.get('msg_type') == 'stream': state['said'] = d['content']['text'].strip().splitlines()[-1]; state['at'] = time.time()
                if d.get('msg_type') == 'error': state['said'] = 'cell failed: ' + d['content']['evalue']
                if d.get('msg_type') == 'execute_reply': return
    finally:
        try: await s.delete(f'{url}/api/kernels/{k}')
        except aiohttp.ClientError: pass


async def main():
    p = argparse.ArgumentParser(); p.add_argument('connection'); p.add_argument('out'); p.add_argument('--until', default='\0'); p.add_argument('--minutes', type=float, default=50); a = p.parse_args()
    t = Path(a.connection).read_text(); url, token = (re.search(rf"{n}='([^']+)'", t)[1] for n in ('COLAB_URL', 'COLAB_TOKEN')); out = Path(a.out)
    end, state, bad, seen, why = time.time() + 60 * a.minutes, {'said': '', 'at': time.time()}, 0, None, 'time is up'
    async with aiohttp.ClientSession(headers={'X-Colab-Runtime-Proxy-Token': token}, timeout=aiohttp.ClientTimeout(total=None, sock_connect=30, sock_read=120)) as s:
        async def get(f):
            async with s.get(f'{url}/files/content/{urllib.parse.quote(f)}') as r: r.raise_for_status(); return await r.read()
        run = asyncio.create_task(cell(s, url, int(60 * a.minutes), state))
        while time.time() < end:
            try:
                rows, done = (await get('list.txt')).decode().splitlines(), (await get('log/done.txt')).decode().splitlines(); bad = 0
                for r in rows:
                    n, f = r.split(' ', 1); q = out / f
                    if q.exists() and q.stat().st_size == int(n): continue
                    b = await get(f); q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(b)
                new = done if seen is None else done[len(seen):]
                failed = [] if seen is None else [x for x in new if re.search(r' (?!0 \()\d+ \(', x)]
                for x in new: print(x, flush=True)
                seen = done
                if failed: why = 'a step failed'; break
                if any(x.startswith(a.until + ' ') for x in done): why = 'reached'; break
                if run.done():
                    e = run.exception(); why = f'the cell ended: {e!r}' if e else 'the queue is empty'; break
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                bad += 1
                if bad > 8: why = f'the runtime does not answer: {e!r}'[:200]; break
            await asyncio.sleep(15)
        run.cancel(); await asyncio.gather(run, return_exceptions=True)
    print(why, '| cell said', f"{time.time() - state['at']:.0f} s ago:", state['said'])


asyncio.run(main())
