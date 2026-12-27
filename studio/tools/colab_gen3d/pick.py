"""Runs the generators you name, for every person whose pictures are in /content/in, on a Colab T4:

    import pick; pick.start('trellis2', 'triposg')      # no name: all of them
    pick.watch(); pick.send()

It installs what they need first, one after the other (two installs at the same time broke a run: both change the same Python), then for each generator it downloads the
weights, runs it, and deletes weights that no later one needs. A person needs WHO_front.png; left, back and right as well for hunyuan_mv and pixal3d_mv, and the four
at 45 degrees for trellis8. A generator that builds from drawn pictures brings the network that draws them along."""
import boot
from boot import C, MID, NEW, OLD, room

O, M, N = (lambda m: f'{OLD} {m} --people '), (lambda m: f'{MID} {m} --people '), (lambda m: f'{NEW} {m} --people ')
W1, W2, W3 = (lambda *n: ('bash setup.sh weights', n)), (lambda *n: ('bash setup2.sh weights', n)), (lambda *n: ('bash setup3.sh', n))
# name: (command, installs, weights, pictures needed, networks that must have drawn before)
JOBS = {'triposr': (O, 'code old', [W1('triposr')], 1, ()), 'triposg': (M, 'code2 mid', [W2('triposg')], 1, ()), 'hi3dgen': (M, 'code2 mid', [W2('hi3dgen')], 1, ()),
        'hunyuan': (O, 'code old', [W1('hunyuan')], 1, ()), 'hunyuan21': (M, 'code2 mid', [W2('hunyuan21', 'hunyuan21_int8', 'dinov2_large')], 1, ()),
        'hunyuan_mv': (O, 'code old', [W1('hunyuan_mv')], 4, ()), 'trellis': (N, 'code new', [W1('trellis')], 1, ()), 'trellis8': (N, 'code new', [W1('trellis')], 8, ()),
        'trellis2': (N, 'code code2 new build', [W2('trellis2', 'trellis2_q8', 'dinov3'), W1('trellis')], 1, ()),
        'zero123': (O, 'code old', [W1('zero123plus')], 1, ()), 'era3d': (O, 'code old', [W1('era3d')], 1, ()), 'qwen': (N, 'env1', [W3('qwen2511')], 1, ()),
        'qwen21': (N, 'env2', [W3('qwen21')], 1, ()), 'ideogram': (N, 'env2', [W3('ideogram')], 1, ()),
        **{f'{a}_3d': (N, 'code new', [W1('trellis')], 1, (a,)) for a in ('zero123', 'era3d', 'qwen', 'qwen21', 'ideogram')},
        **{f'{a}_mv': (O, 'code old', [W1('hunyuan_mv')], 1, (a,)) for a in ('qwen', 'qwen21', 'ideogram')},
        'pixal3d': (lambda m: f'python3 spellcast_t4.py {m} --people ', 'spell', [], 1, ()), 'pixal3d_mv': (lambda m: f'python3 spellcast_t4.py {m} --people ', 'spell spell_views', [], 4, ())}
SETUP = {'code': 'bash setup.sh code', 'code2': 'bash setup2.sh code', 'new': 'bash setup.sh new', 'env1': 'bash setup3.sh env1 | tee /dev/stderr | grep -q ready', 'env2': 'bash setup3.sh env2 | tee /dev/stderr | grep -q ready',
         'old': 'bash setup.sh old | tee /dev/stderr | grep -q ready', 'mid': 'bash setup2.sh mid | tee /dev/stderr | grep -q ready',
         'build': 'bash setup2.sh build | tee log/built.txt; [ $(grep -c "built: 0" log/built.txt) = 3 ]'}
SIDES = {1: ('front',), 4: ('front', 'left', 'back', 'right'), 8: ('front', 'left', 'back', 'right', 'a45', 'a-45', 'a135', 'a-135')}


def people(n):
    I = C / 'in'; return [f.name.removesuffix('_front.png') for f in sorted(I.glob('*_front.png')) if all((I / f.name.replace('_front', f'_{v}')).exists() for v in SIDES[n])]


def plan(names):
    want = list(names) or list(JOBS)
    if bad := [x for x in want if x not in JOBS]: raise SystemExit(f'not known: {bad}; there are: {", ".join(JOBS)}')
    want = list(dict.fromkeys(y for x in want for y in (*(d for d in JOBS[x][4] if d in JOBS), x)))
    want.sort(key=lambda x: x.startswith('pixal3d') + (x == 'pixal3d_mv'))           # last, they need 50 GB and the views delete the weights for one picture
    need = {s for x in want for s in JOBS[x][1].split()}; L = [('uv', 'pip install -q uv'), ('kit', 'pip install -q "bitsandbytes>=0.45"')] + [(k, v) for k, v in SETUP.items() if k in need]
    last = {w: i for i, x in enumerate(want) for _, W in JOBS[x][2] for w in W}; have = set()
    for i, x in enumerate(want):
        run, setup, weights, n, first = JOBS[x]; who = people(n)
        if not who: print(f'{x}: left out, nobody has the {n} pictures it needs'); continue
        steps = []
        if x.startswith('pixal3d') and 'spell' not in have: have.add('spell'); L += [('spell_code', 'bash spellcast.sh code'), ('spell', room(50) + 'bash spellcast.sh install')]
        if x == 'pixal3d_mv': L.append(('spell_views', 'need spell && bash spellcast.sh views'))
        for tool, W in weights:
            new = [w for w in W if w not in have]; have |= set(W)
            if new: L.append((f'w_{new[0]}', room(20) + (f'{tool} {" ".join(new)}' if 'setup3' not in tool else f'{tool} {new[0]} && grep -q "{new[0]}: ready" log/weights_{new[0]}.txt')))
        ready = [s for s in setup.split()] + [f'w_{W[0]}' for _, W in weights if any(a == f'w_{W[0]}' for a, _ in L)] + [d for d in first]
        L.append((x, f'need {" ".join(ready)} && {run(x)}{",".join(who)}'))
        old = [w for w, k in last.items() if k == i]
        if old: L.append((f'free_{x}', 'rm -rf ' + ' '.join(f'weights/{w}' for w in old) + (' qwen2509 weights/qwen_lora' if 'qwen2511' in old else '')))
    return L


def start(*names):
    L = plan(names); boot.LISTS = {'queue': L}; print(' '.join(a for a, _ in L)); boot.start()


def watch(until='', minutes=600):
    """shows the progress to the end, also past a failed step"""
    import time
    end = time.time() + 60 * minutes
    while time.time() < end:
        boot.watch(until, minutes=min(5, (end - time.time()) / 60))
        if not (C / 'queue.txt').read_text().strip() and not (C / 'now_queue.txt').read_text().strip(): return print('all done')


send = boot.send
