"""GPU times of two copies of the plugin, by turns, so that a warm laptop slows both down alike. Medians over the rounds.

    python compare_cost.py OLD_ADDON [NEW_ADDON] [--rounds 3] [--models DIR] [--what "cost 48 2" --what "dancer idle_subtle 1"]
"""
import argparse, re, statistics, tempfile
from pathlib import Path
import sys
import run_scenes as r

a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument('old')
a.add_argument('new', nargs='?', default=str(r.ADDON))
a.add_argument('--rounds', type=int, default=3)
a.add_argument('--models')
a.add_argument('--what', action='append')
a.add_argument('--work', default=str(Path(tempfile.gettempdir()) / 'godot_plugin_compare'))
o = a.parse_args()
sys.path.insert(0, str(r.HERE.parents[1]))
from paths import P
where = {k: r.project(Path(o.work) / k, r.JOLT, o.models, v) for k, v in (('old', o.old), ('new', o.new))}
for what in o.what or ['cost 48 1', 'cost 48 2']:
    script, *args = what.split()
    got = {'old': {}, 'new': {}}
    for n in range(o.rounds):
        for k in ('old', 'new') if n % 2 == 0 else ('new', 'old'):
            out, code = r.run(P('GODOT'), where[k], 60, script, args, 120)
            line = [l for l in out.splitlines() if l.startswith(('COST ', 'COSTS '))]
            if not line:
                raise SystemExit(f'{k} {what}: no times, exit {code}\n' + '\n'.join(l for l in out.splitlines() if 'rror' in l)[:2000])
            for name, ms in re.findall(r'(cpu shapes|cpu tick|move and hash|find|hair|steps) ([\d.]+)', line[-1]):
                got[k].setdefault(name, []).append(float(ms))
    print(what, '| ' + ' | '.join(f"{m} {statistics.median(got['old'][m]):.2f} -> {statistics.median(got['new'].get(m, [0])):.2f}" for m in got['old']),
          '| find, every run: old', got['old'].get('find'), 'new', got['new'].get('find'), flush=True)
