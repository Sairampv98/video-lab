"""Does video-lab still work after a git clone on a new computer? Reads only the files git tracks; standard library only.
python studio/tools/newpc_check.py                     ends with NEW COMPUTER OK, or says what to do; GitHub runs it on every push
python studio/tools/newpc_check.py --accept "REASON"   takes today's state as known; the reason is kept in toolchain/newpc_known.json

It fails on something new that a new computer would not have:
 1 a path of one computer in code (use tools/paths.py or paths.mjs)      2 a Python package nobody packs
 3 a setting in studio.env that names a program or model                4 changed Node packages (the release holds a packed node_modules)
 5 network weights that studio/neural/networks.json does not list, or whose file differs from it
Accept only after the setup brings the new thing (toolchain_manifest.json and its release, tools/setup_windows.ps1,
tools/linux/setup_linux.sh), or when the program says clearly that it is optional and works without it."""
import ast, hashlib, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KNOWN, NETS = ROOT / 'studio/toolchain/newpc_known.json', ROOT / 'studio/neural/networks.json'
CODE = ('.py', '.mjs', '.js', '.ps1', '.sh', '.cmd', '.gd')
PC = re.compile(r'(?i)\b[a-z]:[/\\]+(?:users|video-studio-out|classroom|tins|nvm4w|mingw64|programdata)|/home/[a-z]|/Users/[a-z]')
WEIGHTS = ('.onnx', '.safetensors', '.pt', '.pth', '.ckpt', '.gguf', '.tflite')
NET_FIELDS = ('name', 'files', 'run', 'used_by', 'without_it', 'laptop', 'licence')
sha = lambda b: hashlib.sha256(b).hexdigest()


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


def check(files, known):
    s = state(files); bad, listed = networks(files)
    bad += [f'{f}: {n} path(s) of one computer, known are {known["paths"].get(f, 0)}. Use tools/paths.py or paths.mjs' for f, n in s['paths'].items() if n > known['paths'].get(f, 0)]
    bad += [f'{f}: imports {m}, which the setup does not bring' for m, f in s['packages'].items() if m not in known['packages']]
    bad += [f'studio.env: {k} is new; the setup has to bring what it names' for k in s['settings'] if k not in known['settings']]
    bad += [f'{f}: weights that studio/neural/networks.json does not list' for f in s['weights'] if f not in listed and f not in known['weights']]
    if s['node'] != known['node']: bad.append('studio/package-lock.json changed: pack a new vl-node-modules.zip for the release, for Linux nothing is needed')
    return bad


if __name__ == '__main__':
    files = tracked(); a = sys.argv[1:]
    if len(a) == 2 and a[0] == '--accept' and len(a[1]) > 10:
        old = json.loads(KNOWN.read_text(encoding='utf-8')) if KNOWN.exists() else {'reasons': []}
        KNOWN.write_text(json.dumps({**state(files), 'reasons': old['reasons'] + [a[1]]}, indent=1) + '\n', encoding='utf-8', newline='\n'); print('accepted'); sys.exit()
    if a: sys.exit(__doc__)
    bad = check(files, json.loads(KNOWN.read_text(encoding='utf-8')))
    print('\n'.join('FAIL ' + b for b in bad)); print('NEW COMPUTER NOT OK: see the top of studio/tools/newpc_check.py' if bad else 'NEW COMPUTER OK'); sys.exit(bool(bad))
