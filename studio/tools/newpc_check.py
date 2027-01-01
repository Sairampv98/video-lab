"""Does video-lab still work after a git clone on a new computer? Reads only the files git tracks; standard library only.
python studio/tools/newpc_check.py                     ends with NEW COMPUTER OK, or says what to do; GitHub runs it on every push
python studio/tools/newpc_check.py --accept "REASON"   takes today's state as known; the reason is kept in toolchain/newpc_known.json

It fails on something new that a new computer would not have:
 1 a path of one computer in code (use tools/paths.py or paths.mjs)      2 a Python package nobody packs
 3 a setting in studio.env that names a program or model                4 changed Node packages (the release holds a packed node_modules)
 5 network weights that studio/neural/networks.json does not list, or whose file differs from it
 6 the short files a new session reads (spec/memory, M4): a file that docs/CAPABILITIES.md, docs/NOW.md or spec/ names is
   missing, one of them is too long, a tool in studio/tools is not named once in CAPABILITIES.md, or a batch ends on an old NOW.md
Accept only after the setup brings the new thing (toolchain_manifest.json and its release, tools/setup_windows.ps1,
tools/linux/setup_linux.sh), or when the program says clearly that it is optional and works without it."""
import ast, datetime, hashlib, json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KNOWN, NETS = ROOT / 'studio/toolchain/newpc_known.json', ROOT / 'studio/neural/networks.json'
CODE = ('.py', '.mjs', '.js', '.ps1', '.sh', '.cmd', '.gd')
PC = re.compile(r'(?i)\b[a-z]:[/\\]+(?:users|video-studio-out|classroom|tins|nvm4w|mingw64|programdata)|/home/[a-z]|/Users/[a-z]')
WEIGHTS = ('.onnx', '.safetensors', '.pt', '.pth', '.ckpt', '.gguf', '.tflite')
NET_FIELDS = ('name', 'files', 'run', 'used_by', 'without_it', 'laptop', 'licence')
sha = lambda b: hashlib.sha256(b).hexdigest()
MEMORY = {'docs/CAPABILITIES.md': 150, 'docs/NOW.md': 40}          # spec/memory M1, M2; a part's SPEC.md: 80 (spec/INDEX.md rule 1)
TICKED = re.compile(r'`([^`\s]+)`')


def tracked():
    out = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8')
    return [f for f in out.split('\0') if f and (ROOT / f).is_file()]


def state(files):
    s = {'paths': {}, 'packages': {}, 'settings': [], 'weights': []}
    code = [f for f in files if f.endswith(CODE) and '/vendor/' not in f and not f.startswith('references/')]
    own = {Path(f).stem for f in files if f.endswith('.py')} | {p for f in files if f.endswith('.py') for p in Path(f).parts[:-1]}
    for f in code:
        t = (ROOT / f).read_text(encoding='utf-8', errors='replace')
        n = len(PC.findall(t))
        if n: s['paths'][f] = n
        if not f.endswith('.py'): continue
        try: tree = ast.parse(t)
        except SyntaxError: continue
        for x in ast.walk(tree):
            names = [y.name for y in x.names] if isinstance(x, ast.Import) else [x.module] if isinstance(x, ast.ImportFrom) and x.module and not x.level else []
            for m in {y.split('.')[0] for y in names} - set(sys.stdlib_module_names) - own: s['packages'].setdefault(m, f)
    for line in (ROOT / 'studio/studio.env').read_text(encoding='utf-8').splitlines():
        if re.match(r'[A-Z0-9_]+=.*[/\\]', line): s['settings'].append(line.split('=', 1)[0])
    s['weights'] = [f for f in files if f.lower().endswith(WEIGHTS)]
    s['node'] = sha((ROOT / 'studio/package-lock.json').read_bytes().replace(b'\r\n', b'\n'))
    return s


def networks(files):
    bad, listed = [], set()
    for n in json.loads(NETS.read_text(encoding='utf-8'))['networks']:
        bad += [f'networks.json: {n.get("name", "?")} says nothing about "{k}"' for k in NET_FIELDS if not n.get(k)]
        for f, h in (n.get('files') or {}).items():
            listed.add(f)
            if f not in files: bad.append(f'networks.json: {f} is not in git')
            elif sha((ROOT / f).read_bytes()) != h: bad.append(f'networks.json: {f} is not the file with this sha256')
    return bad, listed


def named(tok):
    """the repo file or folder that `tok` in a doc names, or None for words, examples, web paths and files of a project"""
    t = tok.split('#')[0].rstrip('/').rstrip(':')
    if not t or t.startswith(('/', 'http', '.')) or any(c in t for c in '*<>{}$=?|') or re.search(r'[A-Z]{3,}', t):
        return None
    if re.search(r'\.(py|mjs|js|gd|ps1|sh|md|html|css|cmd|yml)$', t) or t.split('/')[0] in ('studio', 'spec', 'docs', 'sheet3d'):
        return t
    return None


def memory(files, head_changes=None, head_day=None, read=None):
    """6 (spec/memory M4): the files a new session reads first are true and short; read(path) gives a doc's text (a test's own)"""
    bad, fs, read = [], set(files), read or (lambda d: (ROOT / d).read_text(encoding='utf-8'))
    dirs = {p.as_posix() for f in files for p in Path(f).parents}
    for d in list(MEMORY) + sorted(f for f in files if f.startswith('spec/') and f.endswith('.md')):
        if d not in fs:
            bad.append(f'{d} is missing: spec/memory/SPEC.md says what goes in it'); continue
        text = read(d)
        most, n = MEMORY.get(d, 80 if d.endswith('/SPEC.md') else 0), len(text.splitlines())
        if most and n > most: bad.append(f'{d}: {n} lines, at most {most}')
        for tok in TICKED.findall(text):
            t = named(tok)
            here = [t, f'studio/{t}', f'studio/tools/{t}', os.path.normpath(f'{Path(d).parent.as_posix()}/{t}').replace(os.sep, '/')] if t else []
            if t and not any(x in fs or x in dirs for x in here) and not any(f.endswith('/' + t) for f in files):
                bad.append(f'{d} names {tok}, which is not in git')
    cap = read('docs/CAPABILITIES.md') if 'docs/CAPABILITIES.md' in fs else ''
    tools = sorted({f.split('/')[2] + ('/' if f.count('/') > 2 else '') for f in files if f.startswith('studio/tools/') and '__pycache__' not in f})
    for t in tools:
        k = len(re.findall('`' + re.escape(t) + '`', cap))
        if cap and k != 1: bad.append(f'docs/CAPABILITIES.md names studio/tools/{t} {k} times: name it once, as an ability or under Internal')
    if head_changes and 'spec/CLOUD_START.md' in head_changes and 'docs/NOW.md' in fs:     # a batch ends: NOW.md is of that day or the one before
        m = re.search(r'Updated: (\d{4}-\d\d-\d\d)', read('docs/NOW.md'))
        if not m or (datetime.date.fromisoformat(head_day) - datetime.date.fromisoformat(m[1])).days > 1:
            bad.append('docs/NOW.md is older than a day while a batch ends: replace it in the same commit (spec/memory M2, M5)')
    return bad


def head():
    """the files the last commit changed and its day, or (None, None) without a commit before it"""
    r = subprocess.run(['git', 'diff', '--name-only', 'HEAD~1', 'HEAD'], cwd=ROOT, capture_output=True, text=True)
    d = subprocess.run(['git', 'log', '-1', '--format=%cs'], cwd=ROOT, capture_output=True, text=True)
    return (r.stdout.split(), d.stdout.strip()) if r.returncode == 0 and d.returncode == 0 else (None, None)


def check(files, known):
    s = state(files); bad, listed = networks(files)
    bad += [f'{f}: {n} path(s) of one computer, known are {known["paths"].get(f, 0)}. Use tools/paths.py or paths.mjs' for f, n in s['paths'].items() if n > known['paths'].get(f, 0)]
    bad += [f'{f}: imports {m}, which the setup does not bring' for m, f in s['packages'].items() if m not in known['packages']]
    bad += [f'studio.env: {k} is new; the setup has to bring what it names' for k in s['settings'] if k not in known['settings']]
    bad += [f'{f}: weights that studio/neural/networks.json does not list' for f in s['weights'] if f not in listed and f not in known['weights']]
    if s['node'] != known['node']: bad.append('studio/package-lock.json changed: pack a new vl-node-modules.zip for the release, for Linux nothing is needed')
    return bad + memory(files, *head())


if __name__ == '__main__':
    files = tracked(); a = sys.argv[1:]
    if len(a) == 2 and a[0] == '--accept' and len(a[1]) > 10:
        old = json.loads(KNOWN.read_text(encoding='utf-8')) if KNOWN.exists() else {'reasons': []}
        KNOWN.write_text(json.dumps({**state(files), 'reasons': old['reasons'] + [a[1]]}, indent=1) + '\n', encoding='utf-8', newline='\n'); print('accepted'); sys.exit()
    if a: sys.exit(__doc__)
    bad = check(files, json.loads(KNOWN.read_text(encoding='utf-8')))
    print('\n'.join('FAIL ' + b for b in bad)); print('NEW COMPUTER NOT OK: see the top of studio/tools/newpc_check.py' if bad else 'NEW COMPUTER OK'); sys.exit(bool(bad))
