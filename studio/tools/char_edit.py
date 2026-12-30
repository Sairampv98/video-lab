"""One small edit file per character (docs/CHARACTER_EDIT_FILE.md): changes made by hand in the rig editor, in a text
editor or by an LLM, kept with the project and applied again after every build of the character, so a rebuild from new
pictures keeps them.

    python -I tools/char_edit.py new   SCRIPT.json CHARACTER        write an empty edit file for the character
    python -I tools/char_edit.py check SCRIPT.json [CHARACTER]      the mistakes in the edit files, in the words of
                                                                    `script3d.py check`; nothing is changed
    python -I tools/char_edit.py show  SCRIPT.json [CHARACTER]      what each edit file changes, one line each
    python -I tools/char_edit.py list  SCRIPT.json CHARACTER        its edits, numbered, one line each
    python -I tools/char_edit.py add   SCRIPT.json CHARACTER SECTION JSON [--by WHO] [--what WORDS]
                                                                    add an edit; the whole file is checked first and
                                                                    nothing is written when it has a mistake
    python -I tools/char_edit.py drop  SCRIPT.json CHARACTER NUMBER [--by WHO]   take one edit out (its number in list)

This file is the only writer of the edit files: the review desk's Models page and a rig editor call add and drop (or the
functions of the same names), so every change is checked the same way, written in the same layout and logged.

File: projects/<id>/edits/<character>.json, format "character_edit.v1". This first, small version has these sections:

    "bones":  [ops of tools/bones.py's bones.v1, unchanged]   applied after the project's bones/<character>.json (the face
                                                             spec the models step writes), so both are kept
    "moves":  {the "moves" of a bone spec: clips for added bones, see rig_clips.py --moves}
    "face":   {"jaw": {"open_deg": 18}, "eyes": {"closed_scale": 0.1}}   over what the face spec found
    "grips":  {"ball": {"hands": 1, "side": "r"}}            how this character holds a prop, over the prop's own `grip`
    "clips":  {"walk_brisk": [{"pace": 0.9}, {"stride": 1.1}]}   changes in tools/motion_script.py's words, made on that motion
                                                             script whenever it is played for this character (an action
                                                             with "from": "script", or its own idle, talk and walks when its
                                                             animation comes from scripts); the preset clips can't take them
    "hands":  {"preset": "woman", "size": 1.1, "l": {"index_length": 1.05}}   real hands (tools/hand_mesh.py, astra-hand's
                                                             mesh), made again after every build from the untouched kit and
                                                             these numbers; "l" or "r" changes one side only. Taking the whole
                                                             section out gives sheet3d's own hands back. The sliders:
                                                             python tools/hand_mesh.py info
    "log":    [{"when": "2026-12-23T19:40", "by": "rig editor", "what": "moved the jaw down 1 cm"}]   read, never applied

Not in it yet (see the doc): strokes that change the shape (they need Sculpta, which belongs to the sheet3d session).
"""
import argparse
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

FORMAT = 'character_edit.v1'
SECTIONS = ('bones', 'moves', 'face', 'grips', 'clips', 'hands', 'log')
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
        e += [f'{w}: {t}' for t in clip_problems(x.get('clips', {}))]
        if 'hands' in x:
            import hand_mesh as HM
            e += [f'{w}: {t}' for t in HM.problems(x['hands'])]
            sc = x['hands'].get('sculpt') if isinstance(x['hands'], dict) else None
            if isinstance(sc, dict) and isinstance(sc.get('file'), str) and not (Path(project) / sc['file']).is_file():
                e.append(f'{w}: hands: sculpt: {sc["file"]} is not there')
        log = x.get('log', [])
        if not isinstance(log, list) or not all(isinstance(r, dict) and set(r) <= {'when', 'by', 'what'} for r in log):
            e.append(f'{w}: log is a list of {{"when", "by", "what"}}')
    return e


def clip_problems(clips):
    """mistakes in a "clips" section, each as words for a sentence"""
    import motion_script as M
    import clip_source as CS
    if not isinstance(clips, dict):
        return ['clips must be {motion script: [changes]}']
    out = []
    for name, ch in clips.items():
        why = CS.no_script(name)
        if why:
            out.append(f'clips: {why}'); continue
        if not isinstance(ch, list) or not ch or not all(isinstance(c, dict) for c in ch):
            out.append(f'clips: {name}: a list of changes, like [{{"pace": 0.9}}]'); continue
        for c in ch:
            kinds = [k for k in M.KINDS if k in c]
            if len(kinds) != 1:
                out.append(f'clips: {name}: a change is one of {", ".join(M.KINDS)}: {json.dumps(c)}')
                break
        else:
            try:                                   # the changes are made once here, so a value the script can not take is
                M.motion({'format': M.FORMAT, 'name': 'edit', 'from': name, 'changes': ch})       # named now, not at a build
            except (ValueError, KeyError, TypeError, IndexError) as e:
                out.append(f'clips: {name}: {json.dumps(ch)} can not be made ({type(e).__name__}: {e})')
    return out


def clips(project, cid):
    """{motion script: [changes]} of the character's edit file"""
    x = read(project, cid) or {}
    return dict(x.get('clips') or {})


# ---------------------------------------------------------------- the one writer

ORDER = ('format', 'character', 'bones', 'moves', 'face', 'grips', 'clips', 'hands', 'log')


def dump(x):
    """the file's text in its fixed layout: sections in one order, two spaces, one op or change on a line where it fits"""
    keys = [k for k in ORDER if k in x] + sorted(k for k in x if k not in ORDER)
    lines = ['{']
    for i, k in enumerate(keys):
        v = x[k]
        end = ',' if i < len(keys) - 1 else ''
        if isinstance(v, list) and v:
            lines.append(f'  {json.dumps(k)}: [')
            lines += [f'    {json.dumps(o, ensure_ascii=False)}' + (',' if j < len(v) - 1 else '') for j, o in enumerate(v)]
            lines.append('  ]' + end)
        elif isinstance(v, dict) and v:
            lines.append(f'  {json.dumps(k)}: {{')
            ks = sorted(v)
            lines += [f'    {json.dumps(n)}: {json.dumps(v[n], ensure_ascii=False)}' + (',' if j < len(ks) - 1 else '') for j, n in enumerate(ks)]
            lines.append('  }' + end)
        else:
            lines.append(f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}{end}')
    return '\n'.join(lines + ['}']) + '\n'


def items(x):
    """every single edit of a file, in a fixed order: [(section, key, words)]; bones and moves by their place in the list"""
    out = []
    for i, o in enumerate(x.get('bones') or []):
        out.append(('bones', i, f'bones: {o.get("op")} {o.get("name", "")}'.strip()))
    mv = x.get('moves')
    if isinstance(mv, dict):
        out += [('moves', k, f'moves: {k}') for k in sorted(mv)]
    elif isinstance(mv, list):
        out += [('moves', i, f'moves: {json.dumps(m)[:60]}') for i, m in enumerate(mv)]
    for k in sorted(x.get('face') or {}):
        out.append(('face', k, f'face: {k} {json.dumps(x["face"][k])}'))
    for k in sorted(x.get('grips') or {}):
        out.append(('grips', k, f'grips: {k} {json.dumps(x["grips"][k])}'))
    for k in sorted(x.get('clips') or {}):
        out.append(('clips', k, f'clips: {k} ' + ', '.join(json.dumps(c) for c in x['clips'][k])))
    for k in sorted(x.get('hands') or {}):
        v = x['hands'][k]
        out.append(('hands', k, f'hands: {k} ' + (v['file'] if k == 'sculpt' and isinstance(v, dict) else json.dumps(v))))
    return out


def _now():
    import datetime
    return datetime.datetime.now().strftime('%Y-%m-%dT%H:%M')


def _save(project, d, cid, x):
    """write x if the whole project's edit files are right with it; else raise ValueError with the mistakes"""
    p = path(project, cid)
    old = p.read_text(encoding='utf-8') if p.exists() else None
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(dump(x), encoding='utf-8')
    bad = [m for m in problems(d, project) if f'edits/{cid}.json' in m]
    if bad:
        if old is None:
            p.unlink()
        else:
            p.write_text(old, encoding='utf-8')
        raise ValueError('; '.join(bad))
    return p


def add(project, d, cid, section, value, by='hand', what=None, when=None):
    """add one edit to a character's file (made when missing). bones: one op or a list of ops, appended; moves: merged;
    face, grips, clips: {key: value} merged over what is there. Raises ValueError and writes nothing on a mistake."""
    if cid not in {c.get('id') for c in d.get('characters', [])}:
        raise ValueError(f'there is no character "{cid}" in the script')
    if section not in SECTIONS or section == 'log':
        raise ValueError(f'no section "{section}" to add to (there are {", ".join(s for s in SECTIONS if s != "log")})')
    x = read(project, cid) or {'format': FORMAT, 'character': cid}
    if section == 'bones':
        ops = value if isinstance(value, list) else [value]
        x['bones'] = list(x.get('bones') or []) + ops
        words = what or '; '.join(f'{o.get("op")} {o.get("name", "")}'.strip() for o in ops if isinstance(o, dict))
    elif section == 'moves' and isinstance(value, list):
        x['moves'] = list(x.get('moves') or []) + value
        words = what or 'moves'
    elif section == 'hands':                     # merged one level deeper for "l" and "r"; a value null takes the key out
        if not isinstance(value, dict) or not value:
            raise ValueError('hands takes {slider: value}, e.g. {"size": 1.1}')
        h = dict(x.get('hands') or {})
        for k, v in value.items():
            if v is None:
                h.pop(k, None)
            elif k in ('l', 'r') and isinstance(v, dict):
                side = {**(h.get(k) or {}), **v}
                side = {n: m for n, m in side.items() if m is not None}
                if side:
                    h[k] = side
                else:
                    h.pop(k, None)
            else:
                h[k] = v
        if h:
            x['hands'] = h
        else:
            x.pop('hands', None)
        words = what or 'hands: ' + ', '.join(f'{k} {json.dumps(v)}' for k, v in value.items())
    else:
        if not isinstance(value, dict) or not value:
            raise ValueError(f'{section} takes {{key: value}}')
        x[section] = {**(x.get(section) or {}), **value}
        words = what or f'{section}: ' + ', '.join(f'{k} {json.dumps(v)}' for k, v in value.items())
    x['log'] = list(x.get('log') or []) + [{'when': when or _now(), 'by': by, 'what': words}]
    return _save(project, d, cid, x)


def drop(project, d, cid, number, by='hand', when=None):
    """take out edit `number` (1 is the first of items()); returns its words. Raises ValueError when there is none."""
    x = read(project, cid)
    its = items(x or {})
    if not x or not 1 <= int(number) <= len(its):
        raise ValueError(f'{cid} has no edit {number} (it has {len(its)})')
    section, k, words = its[int(number) - 1]
    if section in ('bones',) or (section == 'moves' and isinstance(x['moves'], list)):
        x[section] = [o for i, o in enumerate(x[section]) if i != k]
    else:
        x[section] = {n: v for n, v in x[section].items() if n != k}
    if not x[section]:
        x.pop(section)
    x['log'] = list(x.get('log') or []) + [{'when': when or _now(), 'by': by, 'what': 'removed ' + words}]
    _save(project, d, cid, x)
    return words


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
    out = json.dumps({k: x[k] for k in SECTIONS if k in x and k != 'log'}, sort_keys=True)
    sc = (x.get('hands') or {}).get('sculpt') if isinstance(x.get('hands'), dict) else None
    if isinstance(sc, dict) and (Path(project) / str(sc.get('file'))).is_file():       # a new save of the sculpted hands builds again
        import hashlib
        out += hashlib.sha256((Path(project) / sc['file']).read_bytes()).hexdigest()
    return out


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
    if x.get('clips'):
        parts.append('clips: ' + ', '.join(sorted(x['clips'])))
    if x.get('hands'):
        parts.append('real hands: ' + ', '.join(f'{k} {v}' for k, v in x['hands'].items() if k != 'sculpt')
                     + (', sculpted' if 'sculpt' in x['hands'] else ''))
    return '; '.join(parts) or 'nothing yet'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('new', 'check', 'show', 'list', 'add', 'drop'))
    ap.add_argument('script')
    ap.add_argument('character', nargs='?')
    ap.add_argument('more', nargs='*', help='add: SECTION JSON; drop: NUMBER')
    ap.add_argument('--by', default='hand'); ap.add_argument('--what')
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
    if a.cmd in ('list', 'add', 'drop'):
        if not a.character:
            print('EDIT: name a character of the script'); return 2
        try:
            if a.cmd == 'add':
                if len(a.more) != 2:
                    print('EDIT: add takes SECTION and JSON'); return 2
                try:
                    value = json.loads(a.more[1])
                except json.JSONDecodeError as err:
                    print(f'EDIT: the JSON is not right ({err.msg}, at character {err.pos})'); return 2
                p = add(project, d, a.character, a.more[0], value, a.by, a.what)
                print(f'EDIT {a.character}: added to {a.more[0]} in {p}')
            elif a.cmd == 'drop':
                if len(a.more) != 1 or not a.more[0].isdigit():
                    print('EDIT: drop takes the number of the edit (see list)'); return 2
                print(f'EDIT {a.character}: removed {drop(project, d, a.character, int(a.more[0]), a.by)}')
            else:
                its = items(read(project, a.character) or {})
                for i, (_, _, words) in enumerate(its, 1):
                    print(f'{i:3d}  {words}')
                print(f'EDIT {a.character}: {len(its)} edit(s)')
        except ValueError as err:
            print(f'EDIT {a.character}: nothing written, because {err}'); return 2
        return 0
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
