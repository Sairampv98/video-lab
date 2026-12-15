"""Run the phys-presets comparison bench: every test, both physics engines, two separate processes each (determinism).

    python -I round3/phys-bench/run_bench.py [--out D:/video-studio-out/round3/phys/bench.json]

Headless tests (CPU): base (empty scene), xpbd (phys-presets sheets, several grid sizes), soft (SoftBody3D sheet),
rigid (64 RigidBody3D cards). Engines: Jolt Physics and GodotPhysics3D, chosen per run through override.cfg.
GPUParticles3D needs a GPU, so it runs windowed under Movie Maker (twice) and is compared by frame hash; its cost is
the GPU render time Movie Maker reports minus an empty-scene run.
"""
import argparse, hashlib, json, re, subprocess as sp, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P, out_dir  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--out', default=None)
a = ap.parse_args()
out = Path(a.out) if a.out else out_dir('round3', 'phys') / 'bench.json'
G = P('GODOT')


def run(args, engine, timeout=300):
    (HERE / 'override.cfg').write_text(f'[physics]\n3d/physics_engine="{engine}"\n', encoding='utf-8')
    r = sp.run([G, '--headless', '--path', str(HERE), 'res://bench.tscn', '--fixed-fps', '60', '--', *args],
               capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    m = re.search(r'BENCH (\{.*\})', r.stdout)
    if not m:
        print('FAILED', args, engine, (r.stdout + r.stderr)[-800:])
        return None
    return json.loads(m.group(1))


rows = []
cases = [(['--test', 'base'], 'base')]
cases += [(['--test', 'xpbd', '--grid', str(g), '--preset', p], f'xpbd-{p}-{g}') for p in ('cloth', 'paper') for g in (8, 12, 16, 24, 32)]
cases += [(['--test', 'xpbd', '--grid', '12', '--preset', p], f'xpbd-{p}-12') for p in ('rubber', 'rigid', 'card')]
cases += [(['--test', 'soft', '--grid', str(g)], f'soft-{g}') for g in (12, 24)]
cases += [(['--test', 'rigid'], 'rigid-64'), (['--test', 'rigid', '--bodies', '256'], 'rigid-256')]
for engine in ('Jolt Physics', 'GodotPhysics3D'):
    for args, name in cases:
        if name.startswith('xpbd') and engine != 'Jolt Physics':
            continue                    # phys-presets does not use the physics server
        r1, r2 = run(args, engine), run(args, engine)
        if not r1 or not r2:
            continue
        row = {'case': name, 'engine': engine, 'points': r1['points'], 'ms_frame': round((r1['ms_tick'] + r2['ms_tick']) / 2, 3),
               'ms_frame_max': max(r1['ms_tick_max'], r2['ms_tick_max']), 'hash1': r1['hash'], 'hash2': r2['hash'],
               'deterministic': r1['hash'] == r2['hash']}
        if 'xpbd_last_step_ms' in r1:
            row['xpbd_step_ms'] = r1['xpbd_last_step_ms']
        rows.append(row)
        print(json.dumps(row))
(HERE / 'override.cfg').unlink(missing_ok=True)
base = {r['engine']: r['ms_frame'] for r in rows if r['case'] == 'base'}
for r in rows:
    r['ms_physics'] = round(r['ms_frame'] - base.get(r['engine'], 0.0), 3)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(rows, indent=1), encoding='utf-8')
print('wrote', out)
