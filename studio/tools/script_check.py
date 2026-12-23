"""Checks a video script against schemas/video_script.v1.json and says what is wrong in plain sentences: where, what, and
what is allowed. Used by tools/script3d.py (every command) and tools/pages.py. No Python errors reach the person.

    python -I tools/script3d.py check SCRIPT.json

- read(path): the script, or one sentence for a file that is not there or not JSON (a missing comma, an open quote).
- schema_problems(data, schema): every field against the schema. Also gives a copy of the script without the values of the
  wrong type, so the checks of names between parts (script3d.py) can still run and all mistakes show up in one go.
- job_problems(data, folder): what the project's job.json names that the script doesn't have.
"""
import copy, difflib, json, re
from pathlib import Path

SCHEMA = Path(__file__).resolve().parent.parent / 'schemas' / 'video_script.v1.json'
PLURAL = {'characters': 'character', 'props': 'prop', 'environments': 'environment', 'set_pieces': 'set piece', 'scenes': 'scene',
          'cast': 'cast', 'cards': 'card', 'vfx': 'effect', 'panels': 'panel', 'vo': 'vo line'}
EXAMPLE = {'number': 'a number, like 1.5', 'integer': 'a whole number, like 24', 'string': 'words in quotes', 'boolean': 'true or false',
           'array': 'a list in [ ]', 'object': 'a group in { }'}


def show(v):
    t = json.dumps(v, ensure_ascii=False)
    return t if len(t) <= 60 else t[:57] + '...'


def close_to(word, options, cutoff=0.7):
    hit = difflib.get_close_matches(str(word).lower(), [str(o).lower() for o in options], 1, cutoff)
    return next((o for o in options if hit and str(o).lower() == hit[0]), None)


# ---------------------------------------------------------------- the file

class Twice(ValueError):
    pass


def _pairs(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise Twice(k)
        d[k] = v
    return d


def json_sentence(text, x):
    """a JSONDecodeError as a sentence that names the line to change"""
    lines = text.split('\n')
    before = text[:x.pos].rstrip()
    prev = before.count('\n') + 1                   # the line that holds the last thing before the mistake
    here = lines[x.lineno - 1].strip()[:70] if x.lineno <= len(lines) else ''
    if x.msg.startswith("Expecting ',' delimiter"):
        if not text[x.pos:].strip():
            return f'line {prev}: the file ends too early; a closing ] or }} is missing'
        return f'line {prev}: a comma is missing after  {lines[prev - 1].strip()[-70:]}'
    if before.endswith(',') and text[x.pos:x.pos + 1] in ('}', ']'):
        return f'line {prev}: take away the comma before the closing {text[x.pos]}'
    if x.msg.startswith('Illegal trailing comma'):
        return f'line {x.lineno}: take away the comma before the closing bracket'
    if x.msg.startswith('Expecting property name'):
        return f'line {x.lineno}: a field\'s name must stand in double quotes, like "title":  {here}'
    if x.msg.startswith("Expecting ':'"):
        return f'line {x.lineno}: a : is missing between a field\'s name and its value:  {here}'
    if x.msg.startswith(('Invalid control character', 'Unterminated string')):
        return f'line {x.lineno}: a closing " is missing:  {here}'
    if x.msg.startswith('Invalid \\escape'):
        return f'line {x.lineno}: write \\\\ for a backslash, or / in a path:  {here}'
    if x.msg.startswith('Extra data'):
        return f'line {x.lineno}: there is something after the script\'s last }}:  {here}'
    if x.msg.startswith('Expecting value'):
        if not text.strip():
            return 'the file is empty'
        return f'line {x.lineno}: a value is missing or not in quotes (words stand in double quotes; true, false and numbers do not):  {here}'
    return f'line {x.lineno}: {x.msg}:  {here}'


def read(path):
    """(the script, None), or (None, one sentence)"""
    p = Path(path)
    if p.is_dir():
        return None, f'{p} is a folder; name the script.json in it'
    if not p.exists():
        return None, f'there is no file {p}'
    try:
        text = p.read_bytes().decode('utf-8-sig').replace('\r\n', '\n')
    except UnicodeDecodeError as x:
        return None, f'the file is not saved as UTF-8 (byte {x.start}); save it again with the encoding UTF-8'
    try:
        d = json.loads(text, object_pairs_hook=_pairs)
    except Twice as x:
        return None, f'"{x}" is written twice in the same {{ }}; keep one'
    except json.JSONDecodeError as x:
        return None, json_sentence(text, x)
    if not isinstance(d, dict):
        return None, 'the script must be one group in { }'
    return d, None


# ---------------------------------------------------------------- the schema

def is_type(v, t):
    if isinstance(t, list):
        return any(is_type(v, x) for x in t)
    if t in ('number', 'integer') and isinstance(v, bool):
        return False
    if t == 'integer':
        return isinstance(v, int) or (isinstance(v, float) and v.is_integer())
    return isinstance(v, {'number': (int, float), 'string': str, 'boolean': bool, 'array': list, 'object': dict}[t])


def wanted(n, defs):
    """what a field may hold, in words"""
    if '$ref' in n:
        n = {**defs[n['$ref'].rsplit('/', 1)[1]], **{k: v for k, v in n.items() if k != '$ref'}}
    if 'const' in n:
        return show(n['const'])
    if 'enum' in n:
        return 'one of ' + ', '.join(str(x) for x in n['enum'])
    if 'oneOf' in n:
        return ', or '.join(wanted(x, defs) for x in n['oneOf'])
    t = n.get('type')
    if t == 'array' and n.get('items', {}).get('type') == 'number' and n.get('minItems') == n.get('maxItems') and n.get('minItems'):
        return f'a list of {n["minItems"]} numbers, like {show([0, 2, 1][:n["minItems"]])}'
    if isinstance(t, list):
        return ' or '.join(EXAMPLE[x] for x in t)
    return EXAMPLE.get(t, 'something else')


def number_hint(v, field):
    """"60 cm" for a number: say the number"""
    m = re.fullmatch(r'\s*(-?\d+(?:[.,]\d+)?)\s*(cm|mm|m|metres?|meters?|s|sec|seconds?|)\s*', v) if isinstance(v, str) else None
    if not m:
        return ''
    x = float(m[1].replace(',', '.')) * {'cm': 0.01, 'mm': 0.001}.get(m[2], 1)
    return f'; write {x:g}' + (' (metres, no quotes)' if field.endswith('_m') else ' (no quotes)')


class Walk:
    def __init__(self, schema, cast_only=False):
        self.cast_only = cast_only                  # no scenes: only models are made, no words are needed for pictures
        self.defs, self.found, self.notes = schema.get('$defs', {}), [], []
        self.gone = set()                           # (id of a group in the clean copy, field): already reported

    def say(self, where, text):
        self.found.append(f'{where}: {text}' if where else text)

    def node(self, v, n, where, field):
        """Checks v; returns False when its type is so wrong that nothing else can look at it."""
        if '$ref' in n:
            n = {**self.defs[n['$ref'].rsplit('/', 1)[1]], **{k: x for k, x in n.items() if k != '$ref'}}
        if 'oneOf' in n:
            n = {**n, 'oneOf': [self.defs[x['$ref'].rsplit('/', 1)[1]] if '$ref' in x else x for x in n['oneOf']]}
            fits = [x for x in n['oneOf'] if ('type' in x and is_type(v, x['type'])) or v == x.get('const', object()) or v in x.get('enum', [])]
            if not fits:
                self.say(where, f'{field} must be {wanted(n, self.defs)}; it says {show(v)}')
                return False
            return self.node(v, fits[0], where, field)
        if 'const' in n and v != n['const']:
            self.say(where, f'{field} must be {show(n["const"])}; it says {show(v)}')
            return True
        if 'enum' in n and (v not in n['enum'] or isinstance(v, bool)):
            near = close_to(v, n['enum'], 0.6) if isinstance(v, str) else None
            self.say(where, f'{field} must be {wanted(n, self.defs)}; it says {show(v)}' + (f' (did you mean {near}?)' if near else ''))
            return isinstance(v, str)
        t = n.get('type')
        if t and not is_type(v, t):
            self.say(where, f'{field} must be {wanted(n, self.defs)}; it says {show(v)}' + (number_hint(v, field) if t in ('number', 'integer') else ''))
            return False
        if isinstance(v, str) and 'pattern' in n and not re.search(n['pattern'], v):
            ids = {'^[a-z0-9_]+$': 'may only have small letters, digits and _', '^[a-z0-9_-]+$': 'may only have small letters, digits, _ and -',
                   '^#[0-9A-Fa-f]{6}$': 'must be a colour like #FFCC00'}
            self.say(where, f'{field} {ids.get(n["pattern"], "must look like " + n["pattern"])}; it says {show(v)}')
        if is_type(v, 'number'):
            if 'exclusiveMinimum' in n and v <= n['exclusiveMinimum']:
                self.say(where, f'{field} must be above {n["exclusiveMinimum"]}; it says {show(v)}')
            lo, hi = n.get('minimum'), n.get('maximum')
            if (lo is not None and v < lo) or (hi is not None and v > hi):
                self.say(where, f'{field} must be ' + (f'from {lo} to {hi}' if None not in (lo, hi) else f'{lo} or more' if hi is None else f'{hi} or less') + f'; it says {show(v)}')
        if isinstance(v, list):
            self.items(v, n, where, field)
        if isinstance(v, dict):
            self.group(v, n, where, field)
        return True

    def items(self, v, n, where, field):
        lo, hi, it = n.get('minItems', 0), n.get('maxItems', 10 ** 9), n.get('items')
        if not lo <= len(v) <= hi and not (field == 'scenes' and self.cast_only):
            self.say(where, f'{field} must be {wanted(n, self.defs)}; it says {show(v)}' if lo == hi else f'{field} needs at least {lo} entry')
        if not isinstance(it, dict):
            return
        for i, x in enumerate(v):
            name = PLURAL.get(field.split('.')[-1])
            if isinstance(x, dict):
                label = f'{name} {x["id"]}' if name and isinstance(x.get('id'), str) and x['id'] else f'{name or field + " entry"} {i + 1}'
                sub = f'{where}, {label}' if where else label
                ok = self.node(x, it, sub, label)
            else:
                ok = self.node(x, it, where, f'{field}, entry {i + 1},')
            if not ok:
                group = self.defs[it['$ref'].rsplit('/', 1)[1]] if '$ref' in it else it
                v[i] = {} if group.get('type') == 'object' else None
                if isinstance(v[i], dict):
                    self.gone.add((id(v[i]), '*'))

    def group(self, v, n, where, field):
        props, extra = n.get('properties'), n.get('additionalProperties')
        entry = not field or where.endswith(field)          # one of a list, named by its id: "scene s01"
        inside, dot = where, '' if entry else field + '.'
        if props is not None:
            for k in [k for k in v if k not in props and not isinstance(extra, dict)]:
                near = close_to(k, [p for p in props if p not in v], 0.75)
                if near:
                    self.say(inside, f'there is no field "{dot}{k}"; did you mean "{dot}{near}"?')
                    self.gone.add((id(v), near))
                elif extra is False:
                    self.say(inside, f'there is no field "{dot}{k}"; there are: {", ".join(props)}')
                else:
                    self.notes.append((f'{inside}: ' if inside else '') + f'"{dot}{k}" is not a field of the script, so nothing may read it')
        for k in n.get('required', []):
            if self.cast_only and k in ('name', 'look', 'title'):
                continue
            if k not in v and (id(v), k) not in self.gone:
                self.say(inside, f'"{dot}{k}" is missing; it must be {wanted((props or {}).get(k, {}), self.defs)}')
                self.gone.add((id(v), k))
        for k in list(v):
            sub = (props or {}).get(k, extra if isinstance(extra, dict) else None)
            if sub is not None and not self.node(v[k], sub, inside, dot + k):
                del v[k]
                self.gone.add((id(v), k))


def schema_problems(data, schema=None):
    """(sentences, notes, the script without wrongly typed values, the fields already reported there)"""
    root = schema or json.loads(SCHEMA.read_text(encoding='utf-8'))
    w, clean = Walk(root, data.get('scenes') == []), copy.deepcopy(data)
    w.group(clean, root, '', '')
    return w.found, w.notes, clean, w.gone


# ---------------------------------------------------------------- the project's job.json

def fx_scenes(data, folder):
    """the scenes the vfx stage makes a clip for (the same rule as tools/vfx.py)"""
    return [s['id'] for s in data.get('scenes', []) if s.get('id') and (
        s.get('vfx') or s.get('cards') or s.get('kind') == 'layout' or str(s.get('on_screen_text') or '').strip()
        or (Path(folder) / 'vfx' / f'{s["id"]}.ecproj').exists())]


def job_problems(data, script_path):
    """What job.json beside the script names that this script doesn't have. Nothing when there is no job.json, or it runs another file."""
    here = Path(script_path).resolve().parent
    jp = here / 'job.json'
    if not jp.exists():
        return []
    job, bad = read(jp)
    if bad:
        return [f'job.json: {bad}']
    stages = [s for s in job.get('stages', []) if isinstance(s, dict)]
    if not any('{here}/' + Path(script_path).name in s.get('cmd', []) for s in stages):
        return []
    found, seen, again = [], set(), '; "script3d.py new FOLDER --job" writes job.json again from the script'

    def say(key, text):
        if key not in seen:
            seen.add(key); found.append(f'job.json: {text}')
    envs = [e.get('id') for e in data.get('environments', [])]
    scenes = [s.get('id') for s in data.get('scenes', [])]
    fx = fx_scenes(data, here)
    for st in stages:
        for f in [x for k in ('cmd', 'inputs', 'outputs') for x in st.get(k, []) if isinstance(x, str)]:
            m = re.fullmatch(r'\{out\}/env/([^/*]+)/.*', f)
            if m and m[1] not in envs:
                say(f, f'stage {st.get("id")} waits for the place "{m[1]}", which is not in this script{again}')
            m = re.fullmatch(r'\{out\}/clips/([^/*]+?)(_fx)?\.mp4', f)
            if m and m[1] not in scenes:
                say(f, f'stage {st.get("id")} waits for the scene "{m[1]}", which is not in this script{again}')
            elif m and m[2] and m[1] not in fx:
                say(f, f'stage {st.get("id")} waits for effects on scene "{m[1]}", which has none{again}')
            m = re.fullmatch(r'\{out\}/([^/*]+)\.(vo\.json|scenes\.v1\.json)', f)
            if m and m[1] != data.get('id'):
                say('name', f'it names the files of "{m[1]}", but this script\'s id is "{data.get("id")}"{again}')
        for f in st.get('inputs', []):
            m = re.fullmatch(r'\{here\}/([^*?\[]+)', f)
            if m and not (here / m[1]).exists():
                say(f, f'stage {st.get("id")} needs the file {m[1]}, which is not in {here.name}/; "script3d.py new FOLDER" writes the files that are missing')
    ids = {s.get('id') for s in stages}
    if fx and 'vfx' not in ids and 'plan' in ids:
        say('vfx', f'scene {fx[0]} has effects, text or a layout, but there is no vfx stage{again}')
    pages = [s.get('id') for s in data.get('scenes', []) if s.get('kind') == 'page' or s.get('cards')]
    if pages and 'pages' not in ids and 'plan' in ids:
        say('pages', f'scene {pages[0]} is a page or has cards, but there is no pages stage{again}')
    return found
