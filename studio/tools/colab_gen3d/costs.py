"""What each tool costs before it draws anything: downloads with links, size and speed, installing, compiling; and its time for one person. python costs.py RESULTS_DIR

Times come from the machine's own logs in RESULTS_DIR (t4/log*/done.txt and w_*.txt: 'STEP 0 (SECONDS s)'), sizes from Hugging Face's public file lists at the revision that was fetched,
with the file patterns of setup.sh, setup2.sh and setup3.sh. Writes costs.json here and prints the tables for the guide. A step often ran beside others, so its speed is what one gets, not the line's limit."""
import fnmatch, json, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent; G = Path(sys.argv[1])
S = [(HERE / f).read_text(encoding='utf-8') for f in ('setup.sh', 'setup2.sh', 'setup3.sh')]
PAT = {}
for r, d, p in re.findall(r"\('([\w.-]+/[\w.-]+)', (?:W \+ )?'([\w./-]+)', (None|\[[^\]]*\])\)", '\n'.join(S)): PAT[r] = None if p == 'None' else re.findall(r"'([^']+)'", p)
PAT['lightx2v/Qwen-Image-2.1-Lightning'] = ['pytorch_lora_weights.safetensors']; PAT['akhaliq/Qwen-Image-2.1-Multiple-Angles-LoRA'] = ['checkpoints_v2/*000001500.safetensors']
SKIP = {'lite-infer/qwen-image-edit-2509-lightning-4steps-nunchaku-lite-int4_r32-bnb4-text-encoder': 'transformer/*', 'lite-infer/qwen-image-2.1-turbo-nunchaku-lite-int4-r32': 'transformer/diffusion*'}
CODE = {n: r for n, r in re.findall(r'get (\w+) ([\w.-]+/[\w.-]+) [0-9a-f]{40}', S[0] + S[1])}
# tool: code, repositories of weights, environment steps, compiled
Q25, Q21 = [r for r in PAT if '2511' in r or '2509' in r], [r for r in PAT if '2.1' in r and 'wen-' in r.lower() + '-' and 'Hunyuan' not in r and 'hunyuan' not in r.lower()]
TOOLS = {'triposr': (['triposr'], ['stabilityai/TripoSR'], ['old']), 'zero123': ([], ['sudo-ai/zero123plus-v1.2'], ['old']), 'era3d': (['era3d'], ['pengHTYX/MacLab-Era3D-512-6view'], ['old']),
         'hunyuan': (['hunyuan'], ['tencent/Hunyuan3D-2'], ['old']), 'hunyuan_mv': (['hunyuan'], ['tencent/Hunyuan3D-2mv'], ['old']), 'trellis': (['trellis', 'dinov2'], ['microsoft/TRELLIS-image-large'], ['new']),
         'triposg': (['triposg'], ['VAST-AI/TripoSG'], ['mid']), 'hunyuan21': (['hunyuan21'], ['tencent/Hunyuan3D-2.1', 'Rin247/Hunyuan3D-2.1', 'facebook/dinov2-large'], ['mid']),
         'hi3dgen': (['hi3dgen', 'stablenormal'], ['Stable-X/trellis-normal-v0-1', 'Stable-X/yoso-normal-v1-8-1'], ['mid']),
         'trellis2': (['trellis2', 'flexgemm', 'cumesh'], ['microsoft/TRELLIS.2-4B', 'Aero-Ex/Trellis2-GGUF', 'onnx-community/dinov3-vitl16-pretrain-lvd1689m-ONNX'], ['new', 'build']),
         'qwen': ([], Q25, ['nk']), 'ideogram': ([], ['OzzyGT/ideogram_4_6_dev_sdnq_dynamic_4bit'], ['ideo']), 'qwen21': ([], Q21, ['ideo'])}


def size(repo, sha='main'):
    with urllib.request.urlopen(f'https://huggingface.co/api/models/{repo}/revision/{sha}?blobs=true', timeout=40) as f: files = json.load(f)['siblings']
    p, s = PAT.get(repo), SKIP.get(repo); return sum(x.get('size') or 0 for x in files if (not p or any(fnmatch.fnmatch(x['rfilename'], q) for q in p)) and not (s and fnmatch.fnmatch(x['rfilename'], s)))


logs = sorted(d for d in (G / 't4').glob('log*') if (d / 'done.txt').exists()); steps, loads, sha = {}, [], {}
for d in logs:
    for _, n, c, t in re.findall(r'^(\S+) (\S+) (-?\d+) \((\d+) s\)', (d / 'done.txt').read_text(), re.M):
        if c != '0': continue
        k = 'build' if n.startswith('build') else n; f = d / f'{n}.txt'
        if n.startswith('w_') and f.exists():
            R = [(r, h) for r, h in re.findall(r'^([\w.-]+/[\w.-]+) ([0-9a-f]{40})$', f.read_text(encoding='utf-8', errors='replace').replace('\r', '\n'), re.M) if r in PAT]; sha.update(R); loads.append((d.name, n, int(t), [r for r, _ in R]))
        elif not n.startswith('w_') and not (n in ('old', 'mid', 'new', 'nk', 'ideo') and int(t) > 1000): steps.setdefault(k, []).append(int(t))
need = sorted({r for t in TOOLS.values() for r in t[1]})
with ThreadPoolExecutor(8) as ex: GB = dict(zip(need, ex.map(lambda r: size(r, sha.get(r, 'main')) / 1e9, need)))
speed = [{'run': a, 'step': n, 'repos': r, 'gb': round(sum(GB.get(x, 0) for x in r), 1), 's': t, 'mb_per_s': None if t > 450 or not r else round(1000 * sum(GB.get(x, 0) for x in r) / t)} for a, n, t, r in loads]
out = {'gpu': 'free Colab T4', 'tools': {}, 'downloads': speed, 'steps_s': steps}
for n, (c, w, e) in TOOLS.items():
    t = json.loads(f.read_text()) if (f := G / 't4/out' / n / 'times.json').exists() else {}; P = [x['s'] for w, x in t.get('people', {}).items() if x.get('s') and w in ('walker', 'doctor', 'police', 'woman')]; every = n if n in ('qwen', 'qwen21', 'ideogram', 'era3d') else None
    out['tools'][n] = {'code': [f'https://github.com/{CODE[x]}' for x in c], 'weights': [{'link': f'https://huggingface.co/{r}', 'gb': round(GB[r], 2), 'revision': sha.get(r)} for r in w], 'gb': round(sum(GB[r] for r in w), 1),
                       'install_s': {k: steps.get(k) for k in e}, 'load_s': t.get('load_s') or None, 'person_s': [min(P), max(P)] if P else None, 'whole_run_s': t.get('all_together_s'), 'gpu_mb_most': t.get('gpu_mb_most')}
(HERE / 'costs.json').write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8', newline='\n')
span = lambda x: '-' if not x else f'{min(x):.0f}' if round(min(x)) == round(max(x)) else f'{min(x):.0f} to {max(x):.0f}'
print('| Name | Weights (links) | Size | Install, s | One person, s |\n|---|---|---|---|---|')
for n, x in out['tools'].items(): print(f"| `{n}` | {', '.join('[%s](%s)' % (w['link'].split('co/')[1], w['link']) for w in x['weights'])} | {x['gb']} GB | {', '.join(f'`{k}` {span(v)}' for k, v in x['install_s'].items())} | {span(x['person_s']) if x['person_s'] else 'whole run ' + str(round(x['whole_run_s'])) if x['whole_run_s'] else '-'} |")
print('\n| Download step | Size | Time | Speed |\n|---|---|---|---|')
for d in [x for x in speed if x['repos']]: print(f"| {d['run']} `{d['step']}` | {d['gb']} GB | {d['s']} s | {str(d['mb_per_s']) + ' MB/s' if d['mb_per_s'] else 'waited for another step or for disk space'} |")
