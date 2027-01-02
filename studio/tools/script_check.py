"""Checks a video script against schemas/video_script.v1.json and says what is wrong in plain sentences: where, what, and
what is allowed. Used by tools/script3d.py (every command) and tools/pages.py. No Python errors reach the person.

    python -I tools/script3d.py check SCRIPT.json

- read(path): the script, or one sentence for a file that is not there or not JSON (a missing comma, an open quote).
- schema_problems(data, schema): every field against the schema. Also gives a copy of the script without the values of the
  wrong type, so the checks of names between parts (script3d.py) can still run and all mistakes show up in one go.
- job_problems(data, folder): what the project's job.json names that the script doesn't have.
"""
import copy, difflib, json, math, re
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


# ---------------------------------------------------------------- what a later step would refuse (spec desk-script S11)
# One function for the Script form and the step "check" (both go through script3d.Script): whatever join, validate, shots or
# the clips would stop on, or leave out without a word, is said here first, in a sentence. Faults 1, 10, 19 and 22 of the audit.

HARD = ('cut', 'match')                                     # joined as they are: no length
TRANSITION_USES = {'whip': ['direction'], 'flash': ['color', 'push'], 'dip': ['color'], 'zoomblur': ['amount'], 'glitch': ['seed']}
TRANSITION_USUAL = {'length_s': 0.5, 'anchor': 'before', 'direction': 'right', 'color': '#FFFFFF', 'amount': 0.22, 'push': 0.12, 'seed': 1000}
ANCHORS = ('before', 'center', 'after')
TRANSITION_FIELDS_ALL = ('length_s', 'anchor', 'direction', 'color', 'amount', 'push', 'seed')
TRANSITION_KINDS = ('cut', 'match', 'fade', 'dissolve', 'slide-left', 'slide-right', 'slide-up', 'slide-down', 'wipe-left', 'wipe-right',
                    'wipe-up', 'wipe-down', 'fadeblack', 'fadewhite', 'hblur', 'whip', 'zoomblur', 'glitch', 'luma', 'flash', 'dip')
MAX_JOIN_S = 3.0                                            # scenes.v1: a transition is at most 3 s
JOIN_SHARE = 0.8                                            # and at most 80% of the shorter scene (validate_scenes.py, plan_timeline.py)
LENS_MM = (8, 300)
FPS = (12, 60)
HEIGHT_M = 100
PRESET_CLIPS = ('idle', 'walk_slow', 'walk', 'walk_fast', 'turn', 'talk', 'point', 'blink', 'swim', 'slither')
PROP_ACTS = ('pick_up', 'put_down', 'give', 'throw')
VOICE = re.compile(r'[a-z][fm]_[a-z]+')                     # how Kokoro names its voices: am_michael, bf_emma


def transition_fields(kind):
    """the fields of a transition that its kind uses, in the order the form shows them (S7)"""
    if kind in HARD:
        return []
    return ['length_s', 'anchor'] + TRANSITION_USES.get(kind, [])


def transition_usual(kind):
    """what each field of this kind is when the script leaves it out (tools/transitions.py), written beside the field (S9)"""
    u = {k: TRANSITION_USUAL[k] for k in transition_fields(kind)}
    if kind == 'dip':
        u['color'] = '#000000'
    return u


LENS_USUAL = {'establishing': 22, 'wide': 28, 'two_shot': 35, 'medium': 45, 'close': 60, 'over_shoulder': 40, 'orbit': 32, 'keys': 35}


def transition_for(kind, old=None):
    """the transition the form saves when a kind is chosen (S6, S7): the old values it can still use, a length that works"""
    old = old if isinstance(old, dict) else {}
    t = {'type': kind}
    for k in transition_fields(kind):
        if k in old:
            t[k] = old[k]
    t['length_s'] = 0 if kind in HARD else (t.get('length_s') or TRANSITION_USUAL['length_s'])
    return t


def scene_seconds(d, i):
    """about how long scene i runs, before its voice exists: as script3d.py shots reckons it from the words"""
    sc = d['scenes'][i]
    words = len(narration(sc).split())
    wpm = d.get('wpm', 150) if isinstance(d.get('wpm'), (int, float)) and d.get('wpm', 0) > 0 else 150
    hold = sc.get('hold_s', d.get('hold_s', 1.0))
    hold = hold if isinstance(hold, (int, float)) else 1.0
    return round(words / (wpm / 60) - (0.35 if i else 0.0) + 0.45 + hold, 2)


def _voice_problem(v, where):
    if isinstance(v, str) and v and not VOICE.fullmatch(v):
        return (f'{where}: "{v}" is not a voice; a voice is named like am_michael or bf_emma '
                '(a = American, b = British, then f or m, then the name; the Choices page lists the voices here)')
    return None


CANNOT_BLUR = ('compatibility', 'gl_compatibility')     # Godot's OpenGL renderer draws no depth of field (spec direction D1)


def _cameras(sc):
    cam = sc.get('camera') if isinstance(sc.get('camera'), dict) else {}
    keys = [k for k in cam.get('keys', []) if isinstance(k, dict)] if isinstance(cam.get('keys'), list) else []
    return [cam] + keys


def blur_scenes(d):
    """D1: the ids of the scenes that ask for background blur: a focus (focus_on, focus_m) or an aperture (f_stop)"""
    return [sc.get('id') for sc in d.get('scenes', []) if isinstance(sc, dict)
            and any(x.get(k) not in (None, '') for x in _cameras(sc) for k in ('focus_on', 'focus_m', 'f_stop'))]


def blur_note(d, renderer=None):
    """D1: a sentence when the script (or the command) forces a renderer that cannot blur, though scenes ask for blur"""
    r, want = renderer or d.get('renderer'), blur_scenes(d)
    if r in CANNOT_BLUR and want:
        return (f'scene{"s" if len(want) > 1 else ""} {", ".join(map(str, want))} ask{"" if len(want) > 1 else "s"} for background blur '
                f'(a focus or an aperture), but the renderer "{r}" cannot blur, so the blur will be lost; leave "renderer" out '
                '(the blur then gets forward_plus) or set it to forward_plus')
    return None


SOLID = ('prop', 'sculta', 'rock', 'loverocks')           # set pieces a person cannot stand in; rooms, ponds and soft beds can be entered


def piece_radius(p):
    """about half the width of a set piece on the ground, from its size_m (the 3D shape is not known before the env step)"""
    n = p.get('size_m')
    if isinstance(n, (int, float)) and not isinstance(n, bool) and n > 0:
        return float(n) / 2
    return 1.0 if ('rock' in p or 'loverocks' in p) else 0.3      # a rock is 2 m unless it says (script3d.py env)


def inside_notes(d):
    """D3: a sentence for each character that starts or walks to a spot inside a solid set piece of its place. A warning only"""
    out, people = [], {c.get('id') for c in d.get('characters', []) if isinstance(c, dict)}
    envs = {e.get('id'): e for e in d.get('environments', []) if isinstance(e, dict)}
    xy = lambda v: isinstance(v, list) and len(v) >= 2 and all(isinstance(a, (int, float)) and not isinstance(a, bool) for a in v[:2])
    for sc in d.get('scenes', []):
        if not isinstance(sc, dict):
            continue
        env = envs.get(sc.get('environment')) or {}
        on = {c.get('on') for c in sc.get('contacts', []) if isinstance(c, dict)} if isinstance(sc.get('contacts'), list) else set()
        pieces = [p for p in env.get('set_pieces', []) if isinstance(p, dict) and xy(p.get('at')) and any(k in p for k in SOLID)
                  and not p.get('soft') and not any(k in p for k in ('room', 'floor_plan', 'water')) and p.get('id') not in on]
        for c in sc.get('cast', []) if isinstance(sc.get('cast'), list) else []:
            if not isinstance(c, dict) or c.get('id') not in people:
                continue
            for how, pt in (('stands', c.get('at')), ('walks to a spot', c.get('move_to'))):
                if not xy(pt):
                    continue
                for p in pieces:
                    r, dist = piece_radius(p), math.hypot(pt[0] - p['at'][0], pt[1] - p['at'][1])
                    if dist < r:
                        out.append(f'scene {sc.get("id")}: {c["id"]} {how} inside the set piece "{p["id"]}" ({dist:.1f} m from its middle; '
                                   f'it is about {2 * r:.1f} m across); move one of them, unless it is meant')
    return out


def later_notes(d):
    """warnings that never stop a run (spec direction D1, D3)"""
    return [x for x in [blur_note(d)] if x] + inside_notes(d)


def later_problems(d, stand_in=None):
    """sentences for what a later step would refuse. `stand_in(cid)`: True when the run would make a stand-in for that
    character (no pictures, model or ready character); script3d.py passes it, since it knows where the pictures are"""
    e = []
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    # fault 10: values the steps cannot use
    fps = d.get('fps')
    if num(fps) and not (FPS[0] <= fps <= FPS[1]):
        e.append(f'fps {show(fps)} cannot be used; it is a whole number from {FPS[0]} to {FPS[1]} (24 is usual)')
    for w, v in [('voice', d.get('voice'))] + [(f'voices: {k}', v) for k, v in (d.get('voices') or {}).items() if isinstance(d.get('voices'), dict)]:
        p = _voice_problem(v, w)
        if p:
            e.append(p)
    for kind in ('characters', 'props'):
        for x in d.get(kind, []) if isinstance(d.get(kind), list) else []:
            h = x.get('height_m') if isinstance(x, dict) else None
            if num(h) and h > HEIGHT_M:
                e.append(f'{PLURAL[kind]} {x.get("id")}: height {show(h)} m is too tall to film; at most {HEIGHT_M} m (a person is about 1.7)')
    people = {c.get('id'): c for c in d.get('characters', []) if isinstance(c, dict)} if isinstance(d.get('characters'), list) else {}
    # fault 19: a cape or hair on a character that will be a stand-in, which has no skeleton for them
    for cid, c in people.items():
        if isinstance(c.get('bends'), dict) and c['bends'] and stand_in and stand_in(cid):
            what = ' and '.join(k for k in ('cape', 'hair') if k in c['bends']) or 'bends'
            e.append(f'character {cid}: its {what} needs a body with bones, but {cid} has no pictures, model or ready character, '
                     f'so the run would make a plain stand-in and stop at "shots"; add its pictures, choose a ready character, or take the {what} away')
    envs = {x.get('id'): x for x in d.get('environments', []) if isinstance(x, dict)} if isinstance(d.get('environments'), list) else {}
    scenes = d.get('scenes', []) if isinstance(d.get('scenes'), list) else []
    for i, s in enumerate(scenes):
        if not isinstance(s, dict):
            continue
        sid = s.get('id', f'#{i + 1}')
        for n, ln in enumerate(s.get('vo') if isinstance(s.get('vo'), list) else [], 1):
            p = _voice_problem(ln.get('voice'), f'scene {sid}, vo line {n}') if isinstance(ln, dict) else None
            if p:
                e.append(p)
        # fault 10: an action no source can play (a preset that does not exist is left out without a word today)
        for c in s.get('cast', []) if isinstance(s.get('cast'), list) else []:
            if not isinstance(c, dict) or c.get('id') not in people or not isinstance(c.get('actions'), list):
                continue
            usual = (people[c['id']].get('animation') or {}).get('from', 'preset') if isinstance(people[c['id']].get('animation'), dict) else 'preset'
            for x in c['actions']:
                if not isinstance(x, dict) or not isinstance(x.get('do'), str) or x.get('prop') or x['do'] in PROP_ACTS:
                    continue
                name = re.sub(r'[^a-z0-9]+', '_', x['do'].lower()).strip('_')
                if (x.get('from') or usual) == 'preset' and name not in PRESET_CLIPS:
                    e.append(f'scene {sid}: {c["id"]}: there is no preset clip "{x["do"]}" (the presets are {", ".join(PRESET_CLIPS)}); '
                             'for another clip set "from" to mesh2motion, script or unimate')
        # fault 22 and S10: camera shots that cannot work; fault 10: lens and focus
        cam = s.get('camera') if isinstance(s.get('camera'), dict) else {}
        here = [c.get('id') for c in s.get('cast', []) if isinstance(c, dict)] if isinstance(s.get('cast'), list) else []
        here += [p.get('id') for p in (envs.get(s.get('environment')) or {}).get('set_pieces', []) if isinstance(p, dict)]
        people_here = [x for x in here if x in people]
        if cam.get('shot') == 'over_shoulder' and not cam.get('from'):
            e.append(f'scene {sid}: an over-the-shoulder shot needs whose shoulder (camera.from)'
                     + (f', one of {", ".join(people_here)}' if people_here else '; put a person in the scene first'))
        if cam.get('shot') == 'keys' and not (isinstance(cam.get('keys'), list) and cam['keys']):
            e.append(f'scene {sid}: a "keys" shot needs a list of keys, each with a time, a camera position and what it looks at (camera.keys)')
        keys = [k for k in cam.get('keys', []) if isinstance(k, dict)] if cam.get('shot') == 'keys' and isinstance(cam.get('keys'), list) else []
        times = [k['t'] for k in keys if num(k.get('t'))]
        if times != sorted(times):
            e.append(f'scene {sid}: the camera keys must come in the order of their times (t)')
        for w, x in [('camera', cam)] + [(f'camera key {n}', k) for n, k in enumerate(keys, 1)]:
            if num(x.get('lens')) and not (LENS_MM[0] <= x['lens'] <= LENS_MM[1]):
                e.append(f'scene {sid}: {w}: a {show(x["lens"])} mm lens cannot be used; it is from {LENS_MM[0]} to {LENS_MM[1]} mm (45 is a usual medium shot)')
            f = x.get('focus_on')
            if isinstance(f, str) and f and f not in here and s.get('environment') in envs:
                near = close_to(f, here)
                e.append(f'scene {sid}: {w}: focus on "{f}" is not in this scene' + (f'; did you mean "{near}"?' if near else
                         f' ({", ".join(x for x in here if x)})' if any(here) else ''))
        # fault 1, S6 and S8: a transition the join cannot make
        t = s.get('transition')
        if not isinstance(t, dict) or t.get('type') not in TRANSITION_KINDS:
            continue                                             # no transition (the usual 0.5 s dissolve), or the schema said it
        kind, ln, last = t['type'], t.get('length_s'), i == len(scenes) - 1
        what = f'scene {sid}: the {kind} into the next scene' if not last else f'scene {sid}: the {kind} at the end'
        if kind in HARD:
            if num(ln) and ln != 0:
                e.append(f'{what} joins the scenes as they are, so its length must be 0 (it is {show(ln)} s)')
            continue
        if ln is None:
            e.append(f'{what} needs a length; 0.5 s is usual (transition.length_s)')
            continue
        if not num(ln):
            continue
        if ln <= 0:
            e.append(f'{what} needs a length above 0; 0.5 s is usual')
        elif ln > MAX_JOIN_S:
            e.append(f'{what} is {show(ln)} s; a transition is at most {MAX_JOIN_S:g} s')
        elif not last:
            a, b = scene_seconds(d, i), scene_seconds(d, i + 1)
            most = round(JOIN_SHARE * min(a, b), 2)
            if ln > most:
                e.append(f'{what} is {show(ln)} s, but the two scenes can hold at most {most:g} s: scene {sid} is about {a:g} s and '
                         f'{scenes[i + 1].get("id")} about {b:g} s, and a transition takes at most {int(JOIN_SHARE * 100)}% of the shorter one; '
                         'make it shorter, or give the scenes more words or hold_s')
        if t.get('anchor') is not None and t['anchor'] not in ANCHORS:
            e.append(f'{what}: anchor "{t["anchor"]}" is not one of {", ".join(ANCHORS)} (before is usual)')
    return e
