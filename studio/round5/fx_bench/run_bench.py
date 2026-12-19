"""Round 5 FX bench driver: Godot 4.8 (Forward+, Movie Maker) against Blender 5.3 (EEVEE), 1920x1080, 12 frames.

Each run goes through tools/measure.py, so wall time, seconds per frame, peak tree RAM and the lowest free
RAM land in catalogue/timings.jsonl under the label fxbench-<engine>-<fx>. Outputs go to
$STUDIO_OUT/round5/fx_bench/ (godot_<fx>.avi and blender_<fx>/frame_####.png).

Usage:
  python -I round5/fx_bench/run_bench.py [--only godot|blender|both] [--fx clouds,fog] [--frames 12]
                                         [--engine eevee|cycles]
Effects: none, clouds, fog, water, grade, bloom, ssr, dof  (+ motionblur: Blender only; Godot has none)
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P, out_dir  # noqa: E402

ALL = ['none', 'clouds', 'fog', 'water', 'grade', 'bloom', 'ssr', 'dof']
BLENDER_EXTRA = ['motionblur']


def run_measure(label, frames, cmd):
    r = subprocess.run([sys.executable, '-I', str(STUDIO / 'tools/measure.py'), '--label', label,
                        '--frames', str(frames), '--res', '1920x1080', '--', *cmd],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    lines = [l for l in (r.stdout + r.stderr).splitlines()
             if any(k in l for k in ('MEASURE', 'ERROR', 'Error', 'Traceback', 'BENCH'))]
    return r.returncode, '\n'.join(lines[-8:])


def godot_cmd(fx, frames, out):
    movie = out / f'godot_{fx}.avi'
    cmd = [P('GODOT'), '--path', str(HERE / 'godot'), '--rendering-method', 'forward_plus',
           '--write-movie', str(movie), '--fixed-fps', '24', '--resolution', '1920x1080',
           '--quit-after', str(frames + 40), '--', '--fx', fx, '--frames', str(frames)]
    return cmd, movie


def blender_cmd(fx, frames, out, engine):
    return [P('BLENDER'), '-b', '--factory-startup', '-P', str(HERE / 'blender_fx.py'), '--',
            '--fx', fx, '--frames', str(frames), '--out', str(out), '--engine', engine]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--only', default='both', choices=['godot', 'blender', 'both'])
    ap.add_argument('--fx', default=None, help='comma list (default: all effects)')
    ap.add_argument('--frames', type=int, default=12)
    ap.add_argument('--engine', default='eevee', choices=['eevee', 'cycles'])
    a = ap.parse_args()
    out = out_dir('round5', 'fx_bench')
    fxlist = a.fx.split(',') if a.fx else ALL + BLENDER_EXTRA
    results = []
    for fx in fxlist:
        if a.only in ('godot', 'both') and fx not in BLENDER_EXTRA:
            cmd, movie = godot_cmd(fx, a.frames, out)
            label = f'fxbench-godot-{fx}'
            rc, log = run_measure(label, a.frames, cmd)
            size = movie.stat().st_size if movie.exists() else 0
            print(f'BENCH godot {fx}: exit {rc} avi_bytes={size}', flush=True)
            if rc != 0 or size == 0:
                print(log, flush=True)
            results.append({'engine': 'godot', 'fx': fx, 'exit': rc, 'label': label, 'bytes': size})
        if a.only in ('blender', 'both'):
            label = f'fxbench-blender-{fx}'
            rc, log = run_measure(label, a.frames, blender_cmd(fx, a.frames, out, a.engine))
            pngs = sorted((out / f'blender_{fx}').glob('frame_*.png')) if (out / f'blender_{fx}').exists() else []
            print(f'BENCH blender {fx}: exit {rc} pngs={len(pngs)}', flush=True)
            if rc != 0 or not pngs:
                print(log, flush=True)
            results.append({'engine': 'blender', 'fx': fx, 'exit': rc, 'label': label, 'pngs': len(pngs)})
    # merge the measure records into results.json
    recs = {}
    tl = STUDIO / 'catalogue' / 'timings.jsonl'
    if tl.exists():
        for line in tl.read_text(encoding='utf-8').splitlines():
            try:
                r = json.loads(line)
            except Exception:
                continue
            if str(r.get('label', '')).startswith('fxbench-'):
                recs[r['label']] = r
    for r in results:
        m = recs.get(r['label'])
        if m:
            r.update({k: m.get(k) for k in ('wall_s', 's_per_frame', 'peak_tree_ram_mb', 'min_free_sys_gb', 'note')})
    (HERE / 'results.json').write_text(json.dumps({'frames': a.frames, 'res': '1920x1080',
                                                    'engine': a.engine, 'results': results}, indent=1),
                                       encoding='utf-8')
    print('BENCH DONE', flush=True)


if __name__ == '__main__':
    main()
