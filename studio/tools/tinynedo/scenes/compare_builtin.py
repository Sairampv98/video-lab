"""What does the plugin cost against Godot's own way, on the same task? Times versus.gd: the empty scene, Godot's side and ours take
turns, so that a computer that gets warm or has other work slows all three alike. Nothing else should run meanwhile.

    python compare_builtin.py [cloth hair fire water break] [--rounds 3] [--work DIR]

One line for each task: whole frames in ms, the median over the rounds, and the lowest and highest round. For "break" the worst frame counts,
because that is the one in which it breaks. The pictures come from  run_scenes.py versus.
"""
import argparse, re, statistics, sys, tempfile
from pathlib import Path

import run_scenes as R

SAID = re.compile(r'median ([\d.]+) ms, 19 of 20 under ([\d.]+), worst ([\d.]+) \| start ([\d.]+) ms(.*)')


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('names', nargs='*')
    a.add_argument('--rounds', type=int, default=3)
    a.add_argument('--godot')
    a.add_argument('--work', default=str(Path(tempfile.gettempdir()) / 'godot_plugin_versus'))
    o = a.parse_args()
    if not o.godot:
        sys.path.insert(0, str(R.HERE.parents[1]))
        from paths import P
        o.godot = P('GODOT')
    p = R.project(Path(o.work), R.JOLT, None, R.ADDON)
    bad = 0
    for what in o.names or R.VERSUS:
        got = {s: [] for s in ('none', 'godot', 'ours')}
        for k in range(o.rounds):
            order = list(got) if k % 2 == 0 else list(got)[::-1]
            for side in order:
                out, code = R.run(o.godot, p, 60, 'versus', [what, side], 60)
                m = SAID.search(out)
                if not m or code or 'WRONG' in out or 'SCRIPT ERROR' in out:
                    bad += 1
                    print(f'{what} {side}: WRONG, exit {code}: {out.strip()[-400:]}', flush=True)
                    continue
                got[side].append([float(x) for x in m.groups()[:4]])
        line = f'BUILTIN {what:6}'
        for side, r in got.items():
            if not r:
                continue
            c = list(zip(*r))
            line += f' | {side} median {statistics.median(c[0]):.2f} ({min(c[0]):.2f} to {max(c[0]):.2f}), 95 % {statistics.median(c[1]):.2f}, worst {statistics.median(c[2]):.1f}, start {statistics.median(c[3]):.0f}'
        print(line, flush=True)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
