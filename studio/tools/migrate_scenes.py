"""Migrate the free-text `transition` of old scene files to scene format v1 (closed list). Originals are never touched.

  python -I migrate_scenes.py scripts/ep01.scenes.json [scripts/ep02.scenes.json ...]
      -> scripts/ep01.scenes.v1.json ...  and a table of every spelling found (--table PATH writes it as markdown)

Each scene keeps its old text in `x_orig_transition`; a changed flag is kept in `x_orig_continues_into_next`.
A spelling that is not in MAP stops the run (add it here, do not guess). `ambiguous` rows are listed for the owner.

`colour` in a mapping row says where a dip colour comes from: 'in_bg' = the incoming scene's palette.bg,
'out_bg' = the outgoing scene's, or a fixed #RRGGBB.
"""
import argparse, json, sys
from pathlib import Path

# exact old spelling -> (new type, extra fields, why, ambiguous?)
MAP = {
    'cut': ('cut', {}, 'same word', False),
    'cut on the word "correctly"': ('cut', {}, 'a cut; the word is a timing cue kept in x_orig_transition', False),
    'continuous': ('match', {}, 'camera keeps moving: a hard join (continues_into_next)', False),
    'continuous: camera keeps moving into the next scene': ('match', {}, 'same as continuous', False),
    'match cut to the 2D table': ('match', {}, 'match cut = hard join; the old 0.4 s blend is dropped (STYLE.md section 9 allowed 0 to 0.4 s)', True),
    "match cut to the code's hook list": ('match', {}, 'as above', True),
    'match cut to the same row in 2D': ('match', {}, 'as above', True),
    'match cut: 3D row becomes the flat 2D row': ('match', {}, 'as above (old length 0.6 s)', True),
    'whip pan': ('whip', {'direction': 'right'}, 'direction not stated: right', True),
    'whip pan right': ('whip', {'direction': 'right'}, 'direction stated', False),
    'dip through paper colour': ('dip', {'colour': 'in_bg'}, 'colour = the incoming scene palette bg (the paper); outgoing bg is the same in ep01 and ep02, differs in ep03', True),
    'dissolve': ('dissolve', {}, 'same word (ffmpeg xfade dissolve = grainy pixel mix; use `fade` for a smooth cross-fade)', True),
    'dissolve through a map': ('dissolve', {}, 'the map is a picture on the incoming scene; the join is a plain dissolve', True),
    'dissolve to dark': ('dip', {'colour': 'in_bg'}, 'a dissolve into the dark background of the incoming scene (not pure black: STYLE.md keeps fade to black for end cards)', True),
    'dissolve to sepia paper': ('dissolve', {}, 'history time jump (STYLE.md section 9); the sepia is the incoming scene own paper', True),
    'push in to white': ('flash', {'colour': '#FFFFFF'}, 'push-in smear then a white flash, before a reveal', False),
    'push in to white light': ('flash', {'colour': '#FFFFFF'}, 'same as push in to white', False),
    'slide left': ('slide-left', {}, 'same', False),
    'fade to black': ('fadeblack', {}, 'same; on the last scene it is the outro fade', False),
}


def migrate(doc):
    sc = doc['scenes']
    rows = []
    out = json.loads(json.dumps(doc))
    out['format'] = 'scenes.v1'
    for i, s in enumerate(out['scenes']):
        t = s['transition']
        old = t['type']
        if old not in MAP:
            sys.exit(f'{s["id"]}: unknown transition spelling {old!r}: add it to MAP in migrate_scenes.py')
        ty, extra, why, amb = MAP[old]
        nt = {'type': ty, 'length_s': 0.0 if ty in ('cut', 'match') else float(t.get('length_s', 0.5))}
        nxt = sc[i + 1] if i + 1 < len(sc) else None
        if extra.get('colour'):
            c = extra['colour']
            if c == 'in_bg':
                c = (nxt or s).get('palette', {}).get('bg', '#000000')
            elif c == 'out_bg':
                c = s.get('palette', {}).get('bg', '#000000')
            nt['color'] = c
        if 'direction' in extra:
            nt['direction'] = extra['direction']
        if ty == 'flash':
            nt['color'] = extra['colour']
        s['x_orig_transition'] = {'type': old, 'length_s': t.get('length_s')}
        cont = s.get('continues_into_next', False)
        if cont and ty not in ('cut', 'match'):
            s['x_orig_continues_into_next'] = True
            s['continues_into_next'] = False
            why += ' | CONFLICT: continues_into_next was true with a blended transition; the blend is kept and the flag cleared (owner to confirm)'
            amb = True
        elif ty == 'match':
            s['continues_into_next'] = True
        s['transition'] = nt
        rows.append({'id': s['id'], 'old': old, 'old_length_s': t.get('length_s'), 'new': ty, 'new_length_s': nt['length_s'],
                     'extra': {k: v for k, v in nt.items() if k not in ('type', 'length_s')}, 'why': why, 'ambiguous': amb,
                     'continues_into_next': cont})
    return out, rows


def table(allrows):
    by = {}
    for r in allrows:
        by.setdefault(r['old'], []).append(r)
    lines = ['| old spelling | count | new type | notes | ambiguous |', '|---|---|---|---|---|']
    for old, rs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        ex = rs[0]
        news = sorted({r['new'] for r in rs})
        lines.append(f'| {old} | {len(rs)} | {", ".join(news)} | {ex["why"]} | {"YES" if any(r["ambiguous"] for r in rs) else ""} |')
    return '\n'.join(lines)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('files', nargs='+'); ap.add_argument('--table')
    a = ap.parse_args()
    allrows = []
    for f in a.files:
        p = Path(f)
        doc = json.loads(p.read_text(encoding='utf-8'))
        new, rows = migrate(doc)
        dest = p.with_name(p.name.replace('.scenes.json', '.scenes.v1.json'))
        dest.write_text(json.dumps(new, indent=1, ensure_ascii=False), encoding='utf-8')
        allrows += rows
        print(f'{p.name} -> {dest.name}: {len(rows)} scenes')
    md = table(allrows)
    print(md)
    n_amb = sum(1 for r in allrows if r['ambiguous'])
    print(f'\n{len({r["old"] for r in allrows})} distinct spellings, {len(allrows)} scenes, {n_amb} ambiguous scenes')
    if a.table:
        Path(a.table).write_text(md + '\n', encoding='utf-8')
