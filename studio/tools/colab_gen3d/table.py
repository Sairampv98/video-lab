"""Prints results.json as the table of the guide: python table.py"""
import json
from pathlib import Path

R = json.loads((Path(__file__).resolve().parent / 'results.json').read_text()); W = ('walker', 'doctor', 'police', 'woman')
cell = lambda x: '%.1f / %.1f' % tuple(x['all'][:2]) if x.get('all') else ''
rows = sorted(R.items(), key=lambda r: sum(x['all'][0] + x['all'][1] for x in r[1]['people'].values()) / len(r[1]['people']))
print('| Route | ' + ' | '.join(W) + ' | seconds each | GPU memory |\n|' + '---|' * 7)
for m, r in rows:
    s = [x['s'] for x in r['people'].values() if x.get('s')]; g = r.get('gpu_mb_most')
    print(f"| `{m}` | " + ' | '.join(cell(r['people'].get(w, {})) for w in W) + f" | {f'{min(s):.0f} to {max(s):.0f}' if s else ''} | {f'{g / 1000:.1f} GB' if g else ''} |")
