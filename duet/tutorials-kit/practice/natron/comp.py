"""Composite stage of the flagship method (Godot plate + overlay layers + Natron), headless, no clicks.

Usage:
  python -I catalogue/flagship/comp.py --plate DIR/frame########.png [--overlay DIR/frame#####.png ...]
         --first 0 --last 47 --out OUTDIR [--look catalogue/flagship/looks/warm.json] [--fps 24] [--mp4 out.mp4] [--label name]

Steps: 1) write comp.json; 2) NatronRenderer -t natron_graph.py builds the node graph and saves OUTDIR/comp.ntp;
3) NatronRenderer -w Write1 first-last comp.ntp renders the project headless to OUTDIR/comp####.png (lossless);
4) optional ffmpeg encode of the PNGs (the only lossy step). Paths: NATRON_RENDERER from env or studio.env.
Inputs: plate PNG sequence, overlay PNG sequences with alpha, a look JSON. Outputs: comp.ntp, PNG sequence, optional MP4.
"""
import argparse, json, os, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P  # noqa: E402


def run_measured(label, frames, note, cmd):
    m = [sys.executable, str(STUDIO / 'tools' / 'measure.py'), '--label', label, '--frames', str(frames), '--note', note, '--'] + cmd
    r = subprocess.run(m, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    sys.stdout.write(''.join(l + '\n' for l in (r.stdout + r.stderr).splitlines() if l.startswith(('MEASURE', 'SAVED', 'RENDERED')) or 'rror' in l))
    return r.returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--plate', required=True)
    ap.add_argument('--overlay', action='append', default=[])
    ap.add_argument('--first', type=int, required=True)
    ap.add_argument('--last', type=int, required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--look', default=str(HERE / 'looks' / 'warm.json'))
    ap.add_argument('--fps', type=int, default=24)
    ap.add_argument('--mp4')
    ap.add_argument('--label', default='flagship-natron')
    ap.add_argument('--extra', help='JSON file merged into the graph config (leak, fade, ...)')
    ap.add_argument('--build-only', action='store_true', help='write comp.ntp only (render chunks later with --render-only)')
    ap.add_argument('--render-only', action='store_true', help='render first..last from the comp.ntp already in --out')
    ap.add_argument('--natron-setting', action='append', default=None,
                    help='Natron setting name=value; default limits RAM: one parallel render, 4 threads, 8 percent RAM cache')
    a = ap.parse_args()
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    nat = P('NATRON_RENDERER')
    sets = []
    for kv in (a.natron_setting or ['nParallelRenders=1', 'noRenderThreads=4', 'maxRAMPercent=8']):
        sets += ['--setting', kv]
    cfg = {'plate': a.plate, 'overlays': a.overlay, 'first': a.first, 'last': a.last,
           'out': (out / 'comp####.png').as_posix(), 'ntp': (out / 'comp.ntp').as_posix(),
           'look': json.loads(Path(a.look).read_text(encoding='utf-8')), 'render': False}
    if a.extra:
        cfg.update(json.loads(Path(a.extra).read_text(encoding='utf-8')))
    os.environ['COMP_JSON'] = str(out / 'comp.json')
    n = a.last - a.first + 1
    if not a.render_only:
        (out / 'comp.json').write_text(json.dumps(cfg, indent=1), encoding='utf-8')
        if run_measured(a.label + '-build', 0, 'NatronRenderer -t natron_graph.py: build graph, save .ntp', [nat, '--no-settings', '-t', str(HERE / 'natron_graph.py')]):
            sys.exit('graph build failed')
    if a.build_only:
        return
    done = [f for f in range(a.first, a.last + 1) if (out / f'comp{f:04d}.png').exists()]
    if len(done) == n:
        print('MEASURE {"label": "%s", "exit": 0, "wall_s": 0, "note": "chunk already rendered"}' % a.label); return
    if done and a.render_only:                       # resume: start after the last finished frame of this chunk
        a.first = max(done) + 1 if max(done) + 1 <= a.last else a.first
        n = a.last - a.first + 1
    if run_measured(a.label, n, 'NatronRenderer -w Write1 on the saved .ntp, CPU', [nat, '--no-settings', *sets, '-w', 'Write1', f'{a.first}-{a.last}', str(out / 'comp.ntp')]):
        sys.exit('render failed')
    if a.mp4:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(a.fps), '-start_number', str(a.first), '-i', str(out / 'comp%04d.png'),
                        '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', a.mp4], check=True)
        print('MP4', a.mp4)


if __name__ == '__main__':
    main()
