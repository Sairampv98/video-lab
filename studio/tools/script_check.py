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
        cmd = [x for x in st.get('cmd', []) if isinstance(x, str)]
        for flag, want, what in (('--title', data.get('title'), 'title'), ('--fps', data.get('fps', 24), 'fps'), ('--voice', data.get('voice', 'am_michael'), 'voice')):
            if flag in cmd[:-1] and want is not None and cmd[cmd.index(flag) + 1] != str(want):
                say(flag, f'stage {st.get("id")} still has the {what} "{cmd[cmd.index(flag) + 1]}", but the script\'s is "{want}"{again}')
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


# ---------------------------------------------------------------- what the script names: files, sounds, words

SOUND_KINDS = ('whoosh', 'riser', 'boom', 'impact', 'pin', 'stamp', 'pen', 'pop', 'splash', 'chime')   # tools/sfx_cuts.py KINDS
WORD_KEYS = ('on_word', 'until_word', 'glow_word', 'reveal_on_word')
FILE_LIKE = re.compile(r'\.(wav|mp3|ogg|flac|m4a|aac|png|jpe?g|webp|svg|gif|html?)$', re.I)


def norm_word(w):
    """a word as tools/pages.py matches it against the narration's timing: small letters and digits, apostrophes kept"""
    return re.sub(r"[^a-z0-9']", '', str(w).lower())


def narration(sc):
    vo = sc.get('vo')
    if isinstance(vo, str):
        return vo
    if isinstance(vo, list):
        return ' '.join(x.get('text', '') for x in vo if isinstance(x, dict) and isinstance(x.get('text'), str))
    return ''


def _missing_file(f, what, base_label):
    """one sentence for a file that is not there, with the near names in its folder"""
    folder = f.parent
    if not folder.is_dir():
        return f'{what} "{f.name}" is not there: the folder {base_label} does not exist'
    have = sorted(x.name for x in folder.iterdir() if not x.name.startswith('.'))
    near = close_to(f.name, have, 0.6)
    if near:
        return f'{what} "{f.name}" is not in {base_label}; did you mean "{near}"?'
    if not have:
        return f'{what} "{f.name}" is not in {base_label}, which is empty'
    return f'{what} "{f.name}" is not in {base_label}; it has ' + ', '.join(have[:8]) + (f' and {len(have) - 8} more' if len(have) > 8 else '')


def _where(base, path):
    return base + (', ' + ' '.join(path) if path else '')


def _cues(node, path):
    """(path, key, value) for every word cue and every sound under a scene"""
    if isinstance(node, dict):
        for k, v in node.items():
            if k == 'vo':
                continue
            if k in WORD_KEYS or k == 'sound':
                yield path, k, v
            elif isinstance(v, (dict, list)):
                yield from _cues(v, path + [k])
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _cues(v, path[:-1] + [f'{path[-1]} entry {i + 1}'] if path else [f'entry {i + 1}'])


def reference_problems(data, script_path, pictures=None):
    """What the script names that is not there: a picture, a MaterialCraft file or an html page that does not exist; a sound kind
    that tools/sfx_cuts.py does not have (it would silently become a pop); a word in on_word (until_word, glow_word,
    reveal_on_word) that the scene's narration does not say, or not as often as nth asks. One sentence each."""
    found = []
    here = Path(script_path).resolve().parent
    pdir = Path(pictures).absolute() if pictures else here / 'pictures'

    def rel(p):
        try:
            return p.relative_to(here).as_posix() + '/' if p != here else 'the script\'s folder'
        except ValueError:
            return p.as_posix() + '/'

    def file_at(base, name):
        f = Path(name)
        return f if f.is_absolute() else base / f
    # files
    for kind, label in (('characters', 'character'), ('props', 'prop')):
        for x in data.get(kind, []) if isinstance(data.get(kind), list) else []:
            if not isinstance(x, dict) or not isinstance(x.get('materials'), dict):
                continue
            for piece, src in x['materials'].items():
                if not isinstance(src, dict):
                    continue
                where = f'{label} {x.get("id")}, materials.{piece}'
                for k, what in (('file', 'the MaterialCraft file'), ('image', 'the picture'), ('folder', 'the folder of maps')):
                    v = src.get(k)
                    if not isinstance(v, str) or not v.strip():
                        continue
                    f = file_at(here, v)
                    if k == 'folder' and not f.is_dir():
                        found.append(f'{where}: {what} "{v}" does not exist (a folder is named from the script\'s folder)')
                    elif k != 'folder' and not f.is_file():
                        found.append(f'{where}: ' + _missing_file(f, what, rel(f.parent)) + ' (named from the script\'s folder)')
    for env in data.get('environments', []) if isinstance(data.get('environments'), list) else []:
        for sp_ in env.get('set_pieces', []) if isinstance(env, dict) and isinstance(env.get('set_pieces'), list) else []:
            fp = sp_.get('floor_plan') if isinstance(sp_, dict) else None
            if isinstance(fp, dict) and isinstance(fp.get('picture'), str) and fp['picture'].strip():
                f = file_at(pdir, fp['picture'])
                if not f.is_file():
                    found.append(f'environment {env.get("id")}, set piece {sp_.get("id")}: '
                                 + _missing_file(f, 'the floor plan picture', rel(f.parent)) + ' (it is named from the pictures folder)')
    # sounds
    if isinstance(data.get('sounds'), dict):
        for k in data['sounds']:
            if k not in SOUND_KINDS + ('bed',):
                near = close_to(k, SOUND_KINDS + ('bed',), 0.6)
                found.append(f'sounds: "{k}" is not a sound kind' + (f'; did you mean "{near}"?' if near else '')
                             + f'; the kinds are {", ".join(SOUND_KINDS)} and bed')
    for sc in data.get('scenes', []) if isinstance(data.get('scenes'), list) else []:
        if not isinstance(sc, dict):
            continue
        base = f'scene {sc.get("id")}'
        pg = sc.get('page')
        if isinstance(pg, dict) and isinstance(pg.get('src'), str) and pg['src'].strip():
            f = file_at(here, pg['src'])
            if not f.is_file():
                found.append(f'{base}: page.src: ' + _missing_file(f, 'the page', rel(f.parent)) + ' (it is named from the script\'s folder)')
        said = [norm_word(w) for w in narration(sc).split()]
        said = [w for w in said if w]
        for path, key, v in _cues(sc, []):
            where = _where(base, path)
            if key == 'sound':
                if isinstance(v, str) and v not in SOUND_KINDS + ('none',):
                    near = close_to(v, SOUND_KINDS, 0.6)
                    found.append(f'{where}: sound "{v}" is not a sound kind' + (f'; did you mean "{near}"?' if near else '')
                                 + f'; it is none or one of {", ".join(SOUND_KINDS)}'
                                 + ('. A sound file of your own goes in projects/<id>/sound_edits/ (templates/VIDEO_SCRIPT.md)'
                                    if FILE_LIKE.search(v) else ''))
                continue
            for i, cue in enumerate(v if isinstance(v, list) else [v]):
                if cue is None:
                    continue
                w, nth = (cue.get('word'), cue.get('nth', 1)) if isinstance(cue, dict) else (cue, 1)
                if not isinstance(w, str) or not isinstance(nth, int) or isinstance(nth, bool):
                    continue
                label = f'{key} entry {i + 1}' if isinstance(v, list) else key
                if not said:
                    continue                    # a missing or empty narration is said once, by the schema check or script3d.py
                times = said.count(norm_word(w))
                if times == 0:
                    near = close_to(norm_word(w), sorted(set(said)), 0.6)
                    found.append(f'{where}: {label} "{w}" is not a word of this scene\'s narration'
                                 + (f'; did you mean "{near}"?' if near else '; it says: ' + ' '.join(said[:14]) + (' ...' if len(said) > 14 else '')))
                elif nth > times:
                    found.append(f'{where}: {label} asks for "{w}" the {ordinal(nth)} time, but the narration says it '
                                 + ('once' if times == 1 else f'{times} times') + f'; nth is from 1 to {times}')
    return found


def ordinal(n):
    return f'{n}{"th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")}'
