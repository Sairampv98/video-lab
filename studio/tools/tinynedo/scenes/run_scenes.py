"""The bigger tests of the plugin: scenes with an answer known beforehand, and the dancer. They take minutes and a GPU, so they are
not part of the test suite. The README's section "Tests" has the figures they gave.

    python run_scenes.py                       # all that need no model
    python run_scenes.py physics hard net      # some
    python run_scenes.py dancer --models DIR   # needs person.glb (and fox, needs fox.glb): not in the repository
    python run_scenes.py side cost             # speed: these run one after the other

The program is GODOT of studio.env, or --godot. Projects are made in --work, with the add-on as it is in ../godot_addon.
"""
import argparse, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ADDON = HERE.parent / 'godot_addon'
JOLT, OWN = 'Jolt Physics', 'GodotPhysics3D'
CLIPS = ('kick_spin', 'charleston', 'idle_subtle')
VERSUS = ('cloth', 'hair', 'skin', 'fire', 'water', 'break')
QUALITY = ('cloth', 'hair', 'skin', 'fire', 'water')
STYLES = ('long', 'wavy', 'curly', 'afro', 'short', 'tail', 'pigtails', 'beard')
# name: runs of (engine, frames a second, script, what comes after --)
RUNS = {
    'physics': [(JOLT, n, 'physics', [n]) for n in (30, 60, 120, 240)],
    'hard': [(e, 60, 'hard', []) for e in (JOLT, OWN)],
    'coarse': [(JOLT, 60, 'coarse', [])],
    'net': [(JOLT, 60, 'net', [5]), (JOLT, 120, 'net', [3, 120]), (JOLT, 240, 'net', [2, 240])],
    'ring': [(JOLT, 60, 'ring', [60]), (JOLT, 60, 'ring2', [60, 3]), (JOLT, 60, 'ring3', [60, 3]), (JOLT, 60, 'ring3', [60, 10])],
    'pull': [(JOLT, 60, 'pull', [])],
    'stack': [(JOLT, 60, 'stack', [])],
    'seen': [(e, 60, 'seen', [w]) for e in (JOLT, OWN) for w in ('gpu', 'godot')],
    'born': [(e, 60, 'born', [w]) for e in (JOLT, OWN) for w in ('gpu', 'godot')],
    'swap': [(e, 60, 'swap', [w]) for e in (JOLT, OWN) for w in ('gpu', 'godot')],
    'wind': [(e, 60, 'wind2', [w, 4, 1]) for e in (JOLT, OWN) for w in ('on', 'off')],
    'switch': [(JOLT, 60, 'switch', [w]) for w in ('on', 'off')],
    'side': [(e, 60, 'side', [w, 'time', n, k]) for e in (JOLT, OWN) for n, k in ((24, 1), (48, 1), (96, 1), (48, 4)) for w in ('off', 'on')],
    'cost': [(JOLT, 60, 'cost', a) for a in ([48, 1], [96, 1], [48, 2])],
    'fire': [(JOLT, 60, 'fire', a) for a in ([64, 40, 'plain'], [96, 40, 'plain'], [64, 40, 'burst'])],
    'water': [(JOLT, 60, 'water', a) for a in ([32, 'basin'], [48, 'basin'], [48, 'dam'], [48, 'float'], [48, 'tap'])],
    'break': [(e, 60, 'break', [n]) for e in (JOLT, OWN) for n in (30, 60)],
    'all': [(JOLT, 60, 'all', [])],
    'tip': [(JOLT, 60, 'tip', [])],
    'replay': [(JOLT, 60, 'replay', ['record', 5])],                                       # then: replay_check, in the same --work
    'replay_check': [(JOLT, 60, 'replay', ['check'])],
    'replay_time': [(JOLT, 60, 'replay', ['time', w]) for w in ('live', 'play')],
    'wet': [(JOLT, 60, 'wet', ['film'])],
    'hair': [(JOLT, 60, 'hair', [s, f, 'film']) for s in STYLES for f in ('air', 'wind', 'water', 'honey', 'wet')],
    'hair_time': [(JOLT, 60, 'hair', [s, 'air', w]) for s in STYLES for w in ('godot', 'ours')] + [(JOLT, 60, 'hair', ['long', 'air', 'none'])],
    'quality': [(JOLT, 60, 'quality', [w, q, 'film']) for w in QUALITY for q in (0.25, 0.5, 1, 2)],
    'quality_time': [(JOLT, 60, 'quality', [w, q, 'time']) for w in QUALITY for q in (0.1, 0.25, 0.5, 1, 2)],
    'versus': [(JOLT, 60, 'versus', [w, 'film']) for w in VERSUS],                         # Godot's own way against the plugin: pictures
    'versus_time': [(JOLT, 60, 'versus', [w, s]) for w in VERSUS for s in ('none', 'godot', 'ours')],
    'dancer': [(JOLT, 60, 'dancer', [c, 4]) for c in CLIPS] + [(JOLT, 60, 'dancer', ['dive', 14])],
    'fox': [(JOLT, 60, 'fox', ['run', 10000, 0.03])],
}
MODEL = {'dancer': 'person.glb', 'fox': 'fox.glb'}
ALONE = ('side', 'cost', 'fire', 'water', 'all', 'versus_time', 'replay_time', 'hair_time', 'quality_time')                       # measured by the clock: nothing else may run
SAY = re.compile(r'WRONG|\d+ wrong|SCRIPT ERROR|Parse Error|of 45|^(NET|RING|PULL|STACK|SLIDE|SEEN|BORN|SWAP|W2|SWITCHES|SIDE|COST|COSTS|HEM|FUR|FOX|FIRE|WATER|BREAK|ALL|VERSUS|REPLAY|HAIR|HAIRTIME|QUALITY|WET|P2)\b')


def project(work, engine, models, addon, quality):
    p = work / engine.split()[0].lower()
    p.mkdir(parents=True, exist_ok=True)
    for f in HERE.glob('*.gd'):
        shutil.copy(f, p / f.name)
    shutil.copytree(addon, p / 'addons' / 'godot_tinynedo', dirs_exist_ok=True)
    for m in MODEL.values():
        if models and (Path(models) / m).is_file():
            shutil.copy(Path(models) / m, p / m)
    (p / 'project.godot').write_text(f'''config_version=5
[application]
config/name="Plugin scenes"
[display]
window/size/viewport_width=640
window/size/viewport_height=360
window/vsync/vsync_mode=0
[physics]
3d/physics_engine="{engine}"
[tinynedo]
quality={quality}
''', encoding='utf-8')
    return p


def run(exe, p, fps, script, args, limit):
    cmd = [exe, '--path', str(p), '--fixed-fps', str(fps), '--disable-vsync', '--script', f'res://{script}.gd', '--', *map(str, args)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=limit)
        return r.stdout + r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        out = e.stdout or ''                   # bytes or text, by the system
        return (out if isinstance(out, str) else out.decode('utf-8', 'replace')) + f'\nWRONG no end after {limit} s', 1


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('names', nargs='*')
    a.add_argument('--godot')
    a.add_argument('--models')
    a.add_argument('--work', default=str(Path(tempfile.gettempdir()) / 'godot_plugin_scenes'))
    a.add_argument('--addon', default=str(ADDON), help='another copy of the plugin, to compare; give it a --work of its own')
    a.add_argument('--quality', type=float, default=1.0, help='of all nodes, 0.1 to 2, see quality.gd')
    a.add_argument('--jobs', type=int, default=3)
    a.add_argument('--limit', type=int, default=120, help='seconds for one run')
    o = a.parse_args()
    if not o.godot:
        sys.path.insert(0, str(HERE.parents[1]))
        from paths import P
        o.godot = P('GODOT')
    names = o.names or [n for n in RUNS if n not in MODEL]
    for n in names:
        if n not in RUNS:
            raise SystemExit(f'{n}: not one of {", ".join(RUNS)}')
        if n in MODEL and not (o.models and (Path(o.models) / MODEL[n]).is_file()):
            raise SystemExit(f'{n} needs {MODEL[n]} in the folder given with --models')
    where = {e: project(Path(o.work), e, o.models, o.addon, o.quality) for e in (JOLT, OWN)}

    def one(job):
        n, (engine, fps, script, args) = job
        out, code = run(o.godot, where[engine], fps, script, args, o.limit)
        head = f'== {script} {" ".join(map(str, args))} | {engine}, {fps} fps, exit {code}'
        said = [l.rstrip()[:260] for l in out.splitlines() if SAY.search(l)]
        if n == 'dancer' and args[0] in CLIPS:
            m = subprocess.run([sys.executable, str(HERE / 'measure.py'), str(where[engine] / f'dump_{args[0]}')], capture_output=True, text=True)
            log = where[engine] / f'{args[0]}.txt'
            log.write_text(m.stdout + m.stderr, encoding='utf-8')
            said += subprocess.run([sys.executable, str(HERE / 'score.py'), str(log)], capture_output=True, text=True).stdout.splitlines()
        return '\n'.join([head, *said])

    jobs = [(n, r) for n in names for r in RUNS[n]]
    with ThreadPoolExecutor(o.jobs) as pool:
        for t in pool.map(one, [j for j in jobs if j[0] not in ALONE]):
            print(t, flush=True)
    for j in jobs:
        if j[0] in ALONE:
            print(one(j), flush=True)


if __name__ == '__main__':
    main()
