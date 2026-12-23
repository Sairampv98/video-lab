"""One small edit file per character (docs/CHARACTER_EDIT_FILE.md): changes made by hand in the rig editor, in a text
editor or by an LLM, kept with the project and applied again after every build of the character, so a rebuild from new
pictures keeps them.

    python -I tools/char_edit.py new   SCRIPT.json CHARACTER        write an empty edit file for the character
    python -I tools/char_edit.py check SCRIPT.json [CHARACTER]      the mistakes in the edit files, in the words of
                                                                    `script3d.py check`; nothing is changed
    python -I tools/char_edit.py show  SCRIPT.json [CHARACTER]      what each edit file changes, one line each

File: projects/<id>/edits/<character>.json, format "character_edit.v1". This first, small version has these sections:

    "bones":  [ops of tools/bones.py's bones.v1, unchanged]   applied after the project's bones/<character>.json (the face
                                                             spec the models step writes), so both are kept
    "moves":  {the "moves" of a bone spec: clips for added bones, see rig_clips.py --moves}
    "face":   {"jaw": {"open_deg": 18}, "eyes": {"closed_scale": 0.1}}   over what the face spec found
    "grips":  {"ball": {"hands": 1, "side": "r"}}            how this character holds a prop, over the prop's own `grip`
    "log":    [{"when": "2026-12-23T19:40", "by": "rig editor", "what": "moved the jaw down 1 cm"}]   read, never applied

Not in it yet (see the doc): strokes that change the shape, and changes to clips in the motion script's words.
"""
import argparse
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

FORMAT = 'character_edit.v1'
SECTIONS = ('bones', 'moves', 'face', 'grips', 'log')
OPS = ('add', 'move', 'reweight', 'remove', 'rename', 'mouth')


def path(project, cid):
    return Path(project) / 'edits' / f'{cid}.json'


def read(project, cid):
    """the character's edit file as a dict, or None when it has none. A file that is not JSON raises ValueError"""
    p = path(project, cid)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        raise ValueError(f'{p.name}: not JSON ({e.msg}, line {e.lineno})')


def number(v, lo, hi):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and lo < v <= hi


def problems(d, project):
    """mistakes in the project's edit files, in the words `script3d.py check` prints. d: the script"""
    import hold as HO
    e, people = [], {c.get('id') for c in d.get('characters', [])}
    props = {p.get('id'): p for p in d.get('props', [])}
    folder = Path(project) / 'edits'
    for f in sorted(folder.glob('*.json')) if folder.is_dir() else []:
        w = f'edits/{f.name}'
        if f.stem not in people:
            e.append(f'{w}: there is no character "{f.stem}" in the script'); continue
        try:
            x = read(project, f.stem)
        except ValueError as err:
            e.append(f'edits/{err}'); continue
        if not isinstance(x, dict) or x.get('format') != FORMAT:
            e.append(f'{w}: "format" must be "{FORMAT}"'); continue
        if x.get('character', f.stem) != f.stem:
            e.append(f'{w}: "character" must be "{f.stem}", the file\'s own name')
        for k in sorted(set(x) - {'format', 'character', *SECTIONS}):
            e.append(f'{w}: no section "{k}" (there are {", ".join(SECTIONS)})')
        bones = x.get('bones', [])
        if not isinstance(bones, list) or not all(isinstance(o, dict) for o in bones):
            e.append(f'{w}: bones must be a list of ops, as in a bone spec')
        else:
            for i, o in enumerate(bones):
                if o.get('op') not in OPS or not o.get('name') and o.get('op') != 'mouth':
                    e.append(f'{w}: bones[{i}] needs "op" ({", ".join(OPS)}) and "name"')
        if 'moves' in x and not isinstance(x['moves'], (dict, list)):
            e.append(f'{w}: moves must be written as in a bone spec')
        face = x.get('face', {})
        if not isinstance(face, dict) or set(face) - {'jaw', 'eyes'}:
            e.append(f'{w}: face takes "jaw" and "eyes"')
        else:
            if 'jaw' in face and not (isinstance(face['jaw'], dict) and set(face['jaw']) <= {'open_deg'} and number(face['jaw'].get('open_deg', 10), 0, 60)):
                e.append(f'{w}: face: jaw is {{"open_deg": a number above 0, at most 60}}')
            if 'eyes' in face and not (isinstance(face['eyes'], dict) and set(face['eyes']) <= {'closed_scale'}
                                       and number(face['eyes'].get('closed_scale', 0.12), 0, 1)):
                e.append(f'{w}: face: eyes is {{"closed_scale": a number above 0, at most 1}}')
        grips = x.get('grips', {})
        if not isinstance(grips, dict):
            e.append(f'{w}: grips must be {{prop: {{...}}}}')
        else:
            for pid, g in grips.items():
                if pid not in props or 'grip' not in props[pid]:
                    e.append(f'{w}: grips: "{pid}" is no prop with a grip in the script'); continue
                why = HO.problem({**props[pid]['grip'], **g}) if isinstance(g, dict) else 'must be a group of settings'
                if why:
                    e.append(f'{w}: grips: {pid}: {why}')
        log = x.get('log', [])
        if not isinstance(log, list) or not all(isinstance(r, dict) and set(r) <= {'when', 'by', 'what'} for r in log):
            e.append(f'{w}: log is a list of {{"when", "by", "what"}}')
    return e


def bone_spec(project, cid, spec, work):
    """the bone spec to apply: the project's own (spec, a path, may not exist) with the edit file's bones and moves after it,
    written to work/<cid>/bones_with_edits.json; or `spec` itself when the edit file adds none"""
    x = read(project, cid) or {}
    if not x.get('bones') and not x.get('moves'):
        return spec
    base = json.loads(spec.read_text(encoding='utf-8')) if spec and spec.exists() else {'format': 'bones.v1', 'ops': []}
    out = copy.deepcopy(base)
    out['ops'] = list(base.get('ops', [])) + list(x.get('bones', []))
    if x.get('moves'):
        m = base.get('moves')
        if isinstance(m, dict) and isinstance(x['moves'], dict):
            out['moves'] = {**m, **x['moves']}
        elif isinstance(m, list) and isinstance(x['moves'], list):
            out['moves'] = m + x['moves']
        else:
            out['moves'] = x['moves']
    p = Path(work) / cid / 'bones_with_edits.json'
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1), encoding='utf-8')
    return p


def key(project, cid):
    """what the build's cache key adds for the edit file: a change in it builds the character again"""
    p = path(project, cid)
    if not p.exists():
        return ''
    x = json.loads(p.read_text(encoding='utf-8'))
    return json.dumps({k: x[k] for k in SECTIONS if k in x and k != 'log'}, sort_keys=True)


def face(found, project, cid):
    """the face joints the models step found (`found`, or None), with the edit file's jaw and eyes over them"""
    x = (read(project, cid) or {}).get('face') or {}
    if not found or not x:
        return found
    out = copy.deepcopy(found)
    if out.get('jaw') and 'open_deg' in (x.get('jaw') or {}):
        out['jaw']['open_deg'] = float(x['jaw']['open_deg'])
    for e in out.get('eyes', []):
        if 'closed_scale' in (x.get('eyes') or {}):
            e['closed_scale'] = float(x['eyes']['closed_scale'])
    return out


def script_for(d, project, cid):
    """the script as this character's clips see it: each prop's `grip` with the edit file's grips over it"""
    g = (read(project, cid) or {}).get('grips') or {}
    if not g:
        return d
    out = dict(d)
    out['props'] = [{**p, 'grip': {**p.get('grip', {}), **g[p.get('id')]}} if p.get('id') in g and 'grip' in p else p for p in d.get('props', [])]
    return out


def summary(x):
    parts = []
    if x.get('bones'):
        parts.append(f'{len(x["bones"])} bone change(s)')
    if x.get('moves'):
        parts.append('moves for added bones')
    if x.get('face'):
        parts.append('face: ' + ', '.join(f'{k} {v}' for k, v in x['face'].items()))
    if x.get('grips'):
        parts.append('grips: ' + ', '.join(f'{k} {v}' for k, v in x['grips'].items()))
    return '; '.join(parts) or 'nothing yet'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('new', 'check', 'show'))
    ap.add_argument('script')
    ap.add_argument('character', nargs='?')
    a = ap.parse_args(argv)
    sp = Path(a.script).resolve()
    d = json.loads(sp.read_text(encoding='utf-8'))
    project = sp.parent
    if a.cmd == 'new':
        if not a.character or a.character not in {c.get('id') for c in d.get('characters', [])}:
            print(f'EDIT: name a character of the script'); return 2
        p = path(project, a.character)
        if p.exists():
            print(f'EDIT {a.character}: {p} is there already'); return 1
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({'format': FORMAT, 'character': a.character, 'bones': [], 'face': {}, 'grips': {}, 'log': []}, indent=1) + '\n', encoding='utf-8')
        print(f'EDIT {a.character}: wrote {p}'); return 0
    if a.cmd == 'check':
        e = [x for x in problems(d, project) if not a.character or f'edits/{a.character}.json' in x]
        for x in e:
            print(f'EDIT {x}')
        print(f'EDIT {len(e)} mistake(s)' if e else 'EDIT ok'); return 2 if e else 0
    for c in d.get('characters', []):
        if a.character and c.get('id') != a.character:
            continue
        x = read(project, c['id'])
        print(f'EDIT {c["id"]}: ' + ('no edit file' if x is None else summary(x)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
