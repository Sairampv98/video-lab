"""The whole comparison in a few lists for runner.py that work side by side, for a notebook that is open in the browser: `import boot; boot.start()`, then `boot.watch('NAME')` and `boot.send()`.

`prep` installs, `code` and `dl1`, `dl2` download, `queue` computes and waits for what it needs. `free` deletes weights that are used up, since Colab's disk
does not hold all of them: the later downloads wait until there is room.
watch() shows the progress and ends with the step it is told, or when one fails. send() then gives what is new to the browser as gen3d_TIME.zip: in a cell of
its own, with nothing after it until the file has arrived, because the browser fetches it through Python, which a running cell keeps busy."""
import subprocess
import time
import zipfile
from pathlib import Path

C = Path('/content'); F = 'walker,doctor,police,woman'; S = 'p178,p68,eric'; T = 'p178s,p68s'; A = f'{F},{S},{T}'; R = A.removeprefix('walker,')
OLD, MID, NEW = 'old/bin/python gen3d_t4.py', 'mid/bin/python gen3d_t4.py', 'python3 gen3d_t4.py'
ok = lambda n: f'bash setup3.sh {n} && grep -q "{n}: ready" log/weights_{n}.txt'
room = lambda n: f'export HF_HUB_DISABLE_XET=1; until [ $(df --output=avail -BG /content | tail -1 | tr -dc 0-9) -ge {n} ]; do sleep 5; done; '      # GB free; without XET it needs less memory
PREP = [('uv', 'pip install -q uv'), ('mid', 'bash setup2.sh mid | tee /dev/stderr | grep -q ready'), ('nk', 'bash setup3.sh env1 | tee /dev/stderr | grep -q ready'),
        ('old', 'bash setup.sh old | tee /dev/stderr | grep -q ready'), ('ideo', 'bash setup3.sh env2 | tee /dev/stderr | grep -q ready'), ('new', 'bash setup.sh new')]
CODE = [('code', 'bash setup.sh code'), ('code2', 'bash setup2.sh code')]          # took 11 minutes
DL1 = [('w_triposg', room(0) + 'bash setup2.sh weights triposg'), ('w_hi3dgen', room(0) + 'bash setup2.sh weights hi3dgen'), ('w_hunyuan21', room(0) + 'bash setup2.sh weights hunyuan21 hunyuan21_int8 dinov2_large'),
       ('w_old', room(0) + 'bash setup.sh weights hunyuan hunyuan_mv triposr'), ('w_trellis', room(35) + 'bash setup.sh weights trellis'), ('w_ideogram', room(40) + ok('ideogram')),
       ('w_pictures', room(35) + 'bash setup.sh weights zero123plus era3d')]
DL2 = [('w_qwen2511', room(0) + ok('qwen2511')), ('w_qwen21', room(35) + ok('qwen21')), ('w_trellis2', room(35) + 'bash setup2.sh weights trellis2 trellis2_q8 dinov3')]
FREE = [('free1', 'need triposg hi3dgen && rm -rf weights/triposg weights/hi3dgen'), ('free2', 'need qwen hunyuan21 && rm -rf weights/qwen2511 qwen2509 weights/hunyuan21_int8'),
        ('free3', 'need qwen21 && rm -rf weights/qwen21'), ('free4', 'need ideogram && rm -rf weights/ideogram')]
QUEUE = [('triposg', f'need code2 mid w_triposg && {MID} triposg --people {R}'), ('hi3dgen_1', f'need w_hi3dgen && {MID} hi3dgen --people walker'),
         ('hi3dgen', f'{MID} hi3dgen --people {R}'), ('qwen_1', f'need nk w_qwen2511 && {NEW} qwen --people walker'), ('hunyuan21_1', f'need w_hunyuan21 && {MID} hunyuan21 --people walker'),
         ('qwen', f'{NEW} qwen --people {R}'), ('hunyuan21', f'{MID} hunyuan21 --people {R}'), ('hunyuan_mv', f'need code old w_old && {OLD} hunyuan_mv --people {F},{S}'),
         ('qwen_mv', f'{OLD} qwen_mv --people {A}'), ('qwen21_1', f'need ideo w_qwen21 && {NEW} qwen21 --people walker'), ('qwen21', f'{NEW} qwen21 --people {R}'), ('qwen21_mv', f'{OLD} qwen21_mv --people {A}'),
         ('ideogram_1', f'need w_ideogram && {NEW} ideogram --people walker'), ('ideogram', f'{NEW} ideogram --people {R}'), ('ideogram_mv', f'{OLD} ideogram_mv --people {A}'),
         ('hunyuan_scans', f'{OLD} hunyuan --people {S},{T}'), ('triposr_scans', f'{OLD} triposr --people {S},{T}'),
         ('build', 'need w_pictures && bash -c \'eval "$(sed -n "/^build() {/,/^}/p" setup2.sh)"; build\' | tee log/built.txt; [ $(grep -c "built: 0" log/built.txt) = 3 ]'),
         ('trellis2_1', f'need w_trellis2 w_trellis && {NEW} trellis2 --people walker'), ('trellis2', f'{NEW} trellis2 --people {R}'),
         ('trellis_scans', f'need new && {NEW} trellis --people {S},{T}'), ('trellis8_scans', f'{NEW} trellis8 --people {S}'), 
         ('spell_code', 'bash spellcast.sh code'), ('spell_install', 'rm -rf weights/trellis2 weights/trellis2_q8 weights/hunyuan21 weights/triposr; ' + room(50) + 'bash spellcast.sh install'),      # measures the card, so nothing else may run
         ('pixal3d_1', 'python3 spellcast_t4.py pixal3d --people walker'), ('pixal3d', f'python3 spellcast_t4.py pixal3d --people {R}'), ('spell_views', 'bash spellcast.sh views'),
         ('pixal3d_mv', f'python3 spellcast_t4.py pixal3d_mv --people {F},{S}'),
         ('qwen_3d', f'{NEW} qwen_3d --people {A}'),
         ('qwen21_3d', f'{NEW} qwen21_3d --people {A}'), ('ideogram_3d', f'{NEW} ideogram_3d --people {A}'), ('zero123_scans', f'{OLD} zero123 --people {S}'),
         ('zero123_3d_scans', f'{NEW} zero123_3d --people {S}'), ('era3d_scans', f'{OLD} era3d --people {S}'), ('era3d_3d_scans', f'{NEW} era3d_3d --people {S}')]
LISTS = {'prep': PREP, 'code': CODE, 'dl1': DL1, 'dl2': DL2, 'free': FREE, 'queue': QUEUE}
SENT, N = {}, [0]


def start():
    for n, L in LISTS.items():
        (C / f'{n}.txt').write_text('\n'.join(f'{a} | {b}' for a, b in L) + '\n')
        subprocess.Popen(['python3', 'runner.py', f'{n}.txt'], cwd=C, stdout=open(C / f'runner_{n}.log', 'w'), stderr=subprocess.STDOUT, start_new_session=True)


def send():
    """what is new since the last time, as one zip in the browser's downloads"""
    from google.colab import files
    new = []
    for f in sorted([*(C / 'out').rglob('*'), *(C / 'log').glob('*.txt')]):
        if not f.is_file() or f.suffix == '.pt' or 'era3d_raw' in str(f) or 'era3d_in' in str(f): continue
        k = (f.stat().st_size, f.stat().st_mtime)
        if SENT.get(f) != k and time.time() - k[1] > 2: SENT[f] = k; new.append(f)
    if not new: return
    N[0] += 1; z = C / f'gen3d_{time.strftime("%H%M%S")}.zip'
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as o:
        for f in new: o.write(f, f.relative_to(C))
    files.download(str(z)); print('sent', len(new), 'files', round(z.stat().st_size / 1e6, 1), 'MB', flush=True)


def watch(until='', minutes=60):
    D = C / 'log/done.txt'; seen = len(D.read_text().splitlines()) if D.exists() else 0; end = time.time() + 60 * minutes; tick = 0
    while time.time() < end:
        L = D.read_text().splitlines() if D.exists() else []; new, seen = L[seen:], len(L)
        for x in new: print(time.strftime('%H:%M'), x, flush=True)
        if any(x.split()[2] != '0' for x in new) or any(x.split()[1] == until for x in new): return
        tick += 1
        if tick % 60 == 0: print(time.strftime('%H:%M'), *(f'{n}: {(C / f"now_{n}.txt").read_text() or "-"}' for n in LISTS), flush=True)
        time.sleep(5)
