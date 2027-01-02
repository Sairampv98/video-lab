"""The learning record (spec/learning T1, T2, T5, T6): one line per decision in decisions.jsonl, so that a small model can
later learn to choose a template, a voice, an asset or a tool from what was chosen, what else was offered and whether it was kept.

    python -I tools/learn.py status                  on or off, the folder, how many lines
    python -I tools/learn.py on | off                switch it on or off for this computer (the desk's Set up page does the same)
    python -I tools/learn.py film JOB.json           write the choices of one film that have no line yet (the run does this after each step)
    python -I tools/learn.py mark JOB.json good|usable|bad [--why ...]   the person's mark for the film (the desk asks after a render)
    python -I tools/learn.py export FOLDER [--with-closed-ai]   the quality lines, train.jsonl and test.jsonl split by film, and
                                                                counts.json; unmarked lines and text from a closed AI model stay out

The file lies outside the repo (spec/learning T1 to T7), in STUDIO_LEARN_DIR (default: a folder video-lab-learning in the home folder), a setting of this
computer like the output folder. Recording is off until STUDIO_LEARN=on (studio.local.env, or the Set up page). It never uploads.
Before a line is written, keys, home paths and recordings or pictures are taken out of it (T5).
"""
import json, os, re, sys, time, uuid
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
REPO = STUDIO.parent
sys.path.insert(0, str(HERE))
import paths  # noqa: E402

FILE = 'decisions.jsonl'
OUTCOMES = ('kept', 'changed', 'thrown_away')
# names of AI models whose terms we have not checked for training (T6); a line with one of them as its writer is left out
CLOSED = re.compile(r'claude|anthropic|gpt|openai|chatgpt|gemini|copilot|grok|mistral-large|perplexity', re.I)


# ---------------------------------------------------------------- the setting (T5)
def enabled():
    return str(paths.P('STUDIO_LEARN', 'off')).strip().lower() in ('on', '1', 'yes', 'true')


def folder():
    return Path(os.path.expanduser(paths.P('STUDIO_LEARN_DIR', '') or str(Path.home() / 'video-lab-learning')))


def log_path():
    return folder() / FILE


def switch(on):
    """on or off for this computer: the line STUDIO_LEARN in this computer's settings file (never committed)"""
    paths.set_local('STUDIO_LEARN', 'on' if on else 'off')
    return status()


def status():
    p = log_path()
    n = sum(1 for x in p.read_text(encoding='utf-8').splitlines() if x.strip()) if p.exists() else 0
    return {'on': enabled(), 'folder': scrub(str(folder())), 'file': scrub(str(p)), 'lines': n}


# ---------------------------------------------------------------- what may never be in a line (T5)
_HOMES = [re.compile(r'(?i)([A-Z]:[\\/]+(?:Users|Documents and Settings)[\\/]+)[^\\/\s"\']+'),
          re.compile(r'(/(?:home|Users)/)[^/\s"\']+'), re.compile(r'(/root)(?=[/\s"\']|$)')]
_KEYS = [re.compile(p) for p in (
    r'\bsk-(?:ant-)?[A-Za-z0-9_\-]{16,}', r'\bAIza[0-9A-Za-z_\-]{30,}', r'\bgh[pousr]_[A-Za-z0-9]{30,}', r'\bgithub_pat_[A-Za-z0-9_]{30,}',
    r'\bhf_[A-Za-z0-9]{30,}', r'\bxox[abprs]-[A-Za-z0-9\-]{10,}', r'\bAKIA[0-9A-Z]{16}\b', r'\beyJ[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{10,}',
    r'(?i)\b(?:api[_-]?key|token|secret|password|passwd|bearer)\b\s*[:=]\s*\S+', r'\b[A-Fa-f0-9]{40,}\b', r'\b(?=[A-Za-z0-9+_\-]*\d)(?=[A-Za-z0-9+_\-]*[A-Za-z])[A-Za-z0-9+_\-]{40,}={0,2}')]
_MEDIA = re.compile(r'(?i)data:(?:image|audio|video)/[^\s"\']+|[^\s"\'\\/]*\.(?:wav|mp3|flac|ogg|m4a|aac|png|jpe?g|webp|gif|bmp|tiff?|exr|mp4|mov|webm|mkv)\b')


def _secret_values():
    """the values of this computer's settings whose names say key, token or secret: never written, wherever they turn up"""
    if not hasattr(_secret_values, 'v'):
        vals = set()
        for k, v in list(os.environ.items()) + list(paths.settings().items()):
            if re.search(r'KEY|TOKEN|SECRET|PASSWORD', k, re.I) and v and len(v) >= 8:
                vals.add(v)
        _secret_values.v = sorted(vals, key=len, reverse=True)
    return _secret_values.v


def scrub(v):
    """a value with no key, no home path with a user name and no recording or picture in it; anything else is kept"""
    if isinstance(v, str):
        for s in _secret_values():
            v = v.replace(s, '[key]')
        home = str(Path.home())
        if len(home) > 3:
            v = v.replace(home, '~').replace(home.replace('\\', '/'), '~')
        for r in _HOMES:
            v = r.sub(lambda m: '~' if m.group(1) == '/root' else m.group(1) + '[user]', v)
        for r in _KEYS:
            v = r.sub('[key]', v)
        return _MEDIA.sub('[media]', v)[:2000]
    if isinstance(v, dict):
        return {scrub(k): scrub(x) for k, x in v.items()
                if not re.search(r'(?i)^(?:api_?key|token|secret|password|audio|picture|image|face|recording|wav)$', str(k))}
    if isinstance(v, (list, tuple)):
        return [scrub(x) for x in v][:80]
    return v


# ---------------------------------------------------------------- the file
def version():
    """the video-lab version: the commit it runs from (read from .git, no program needed), '+changed' never guessed"""
    if not hasattr(version, 'v'):
        v = 'unknown'
        try:
            g = REPO / '.git'
            head = (g / 'HEAD').read_text(encoding='utf-8').strip()
            if head.startswith('ref: '):
                ref = head[5:]
                f = g / ref
                if f.exists():
                    v = f.read_text(encoding='utf-8').strip()[:10]
                elif (g / 'packed-refs').exists():
                    v = next((ln.split()[0][:10] for ln in (g / 'packed-refs').read_text(encoding='utf-8').splitlines()
                              if ln.endswith(' ' + ref)), 'unknown')
            else:
                v = head[:10]
        except OSError:
            pass
        version.v = v
    return version.v


class _Lock:
    """one writer at a time (the desk and the run may both write): a lock file made with O_EXCL"""
    def __init__(self, p):
        self.p = Path(str(p) + '.lock')

    def __enter__(self):
        for _ in range(200):
            try:
                os.close(os.open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)); return self
            except FileExistsError:
                try:
                    if time.time() - self.p.stat().st_mtime > 30:      # left by a program that ended
                        self.p.unlink(missing_ok=True); continue
                except OSError:
                    pass
                time.sleep(0.05)
        raise TimeoutError(f'{self.p} is held by another program')

    def __exit__(self, *_):
        self.p.unlink(missing_ok=True)


def read():
    p = log_path()
    out = []
    for ln in p.read_text(encoding='utf-8').splitlines() if p.exists() else []:
        try:
            out.append(json.loads(ln))
        except ValueError:
            pass
    return out


def _write(lines):
    p = log_path()
    tmp = p.with_suffix('.jsonl.tmp')
    tmp.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in lines), encoding='utf-8')
    os.replace(tmp, p)


def closed(who, source=''):
    return bool(CLOSED.search(f'{who} {source}'))


def _line(film, kind, key, request, choices, choice, who, source, licence, why=''):
    shut = closed(who, source)
    return scrub({**({'why': ' '.join(str(why).split())[:300]} if why else {}), 'id': uuid.uuid4().hex[:12], 'time': datetime.now().isoformat(timespec='seconds'), 'film': film, 'kind': kind,
                  'key': key, 'request': request, 'choices': list(choices or []), 'choice': choice, 'who': who,
                  'source': source, 'licence': licence, 'closed_ai': shut, 'train': not shut, 'video_lab': version(),
                  'outcome': None})


def record(film, kind, key, request, choices, choice, who, source='', licence='', force=False, why=''):
    """T1: one line for a decision. A choice that is already the open line for this film and key adds nothing; a different one
    closes the open line as changed (T2) and starts a new one. Returns the line, or None when recording is off or nothing changed."""
    if not enabled():
        return None
    folder().mkdir(parents=True, exist_ok=True)
    with _Lock(log_path()):
        lines = read()
        last = next((x for x in reversed(lines) if x.get('film') == film and x.get('key') == key
                     and (x.get('outcome') or {}).get('state') != 'thrown_away'), None)
        if last and last.get('choice') == scrub(choice) and not force:
            return None
        if last and not last.get('outcome'):
            last['outcome'] = scrub({'state': 'changed', 'to': choice, 'who': who, 'why': why if kind == 'mark' else '', 'time': datetime.now().isoformat(timespec='seconds')})
        new = _line(film, kind, key, request, choices, choice, who, source, licence, why)
        lines.append(new)
        _write(lines)
        return new


def outcome(film, key, state, to=None, who='person', why=''):
    """T2: the outcome of a film's open line for this key: kept, changed (to what) or thrown away, with the reason in one line"""
    if not enabled() or state not in OUTCOMES:
        return None
    with _Lock(log_path()):
        lines = read()
        last = next((x for x in reversed(lines) if x.get('film') == film and x.get('key') == key and not x.get('outcome')), None)
        if not last:
            return None
        last['outcome'] = scrub({'state': state, **({'to': to} if state == 'changed' else {}), 'who': who,
                                 'why': ' '.join(str(why or '').split())[:300], 'time': datetime.now().isoformat(timespec='seconds')})
        _write(lines)
        return last


def keep_all(film, who='program: deliver'):
    """a delivered film: every open line of it is kept"""
    if not enabled():
        return 0
    with _Lock(log_path()):
        lines, n = read(), 0
        for x in lines:
            if x.get('film') == film and not x.get('outcome') and x.get('kind') != 'mark':
                x['outcome'] = {'state': 'kept', 'who': who, 'why': '', 'time': datetime.now().isoformat(timespec='seconds')}
                n += 1
        if n:
            _write(lines)
        return n


# ---------------------------------------------------------------- the choices of a film (T1)
def _schema():
    if not hasattr(_schema, 'v'):
        _schema.v = json.loads((STUDIO / 'schemas' / 'video_script.v1.json').read_text(encoding='utf-8'))['$defs']
    return _schema.v


def _enum(defn, *keys):
    x = _schema()[defn]
    for k in keys:
        x = (x.get('properties') or {}).get(k) or {}
    return list(x.get('enum') or [])


def voices():
    try:
        import numpy as np
        return sorted(np.load(Path(paths.P('KOKORO_DIR', '')) / 'voices-v1.0.bin').files)
    except Exception:  # noqa: BLE001
        return []


SHOTS = ('establishing', 'wide', 'two_shot', 'medium', 'close', 'over_shoulder', 'orbit', 'keys')     # script3d.SHOTS
MODEL_SOURCES = ('pictures', 'generated', 'uploaded', 'shelf', 'stand-in')


def writer(d):
    """who wrote the script's words (T6): its written_by, or the person"""
    w = str((d or {}).get('written_by') or '').strip()
    return w or 'person'


def film_choices(here, out, d, job=None):
    """[(kind, key, request, choices, choice, source, licence)] for the choices one film has now: voices, models, camera,
    transitions, landscapes, clips, the thumbnail and the program of each step"""
    w = writer(d)
    src, lic = (f'script.json, written by {w}', 'own work' if w == 'person' else f'written by {w}: terms not checked')
    res = []
    narr = (d.get('voices') or {}).get('Narrator') or d.get('voice') or 'am_michael'
    known = voices()
    said = {}
    for sc in d.get('scenes', []):
        v = sc.get('vo')
        if isinstance(v, str):
            said.setdefault('Narrator', v.strip().split('. ')[0])
        for ln in v if isinstance(v, list) else []:
            said.setdefault(ln.get('who') or 'Narrator', (ln.get('text') or '').strip())
    for who, line in said.items():
        voice = (d.get('voices') or {}).get(who) or narr
        res.append(('voice', f'voice {who}', f'a voice for {who}, who says: {line[:200]}', known or sorted({narr, voice}), voice, src, lic))
    models = {}
    if out and (Path(out) / 'models.json').exists():
        try:
            models = json.loads((Path(out) / 'models.json').read_text(encoding='utf-8'))
        except ValueError:
            models = {}
    for group in ('characters', 'props'):
        for c in d.get(group, []):
            m = models.get(c.get('id')) or {}
            wish = f"shelf {c['shelf']}" if c.get('shelf') else (c.get('model_from') or 'pictures')
            ask = f'a model for {c.get("name") or c.get("id")}: {str(c.get("look") or "")[:200]}'
            res.append(('asset', f'model {c.get("id")}', ask, list(MODEL_SOURCES) + ([wish] if wish not in MODEL_SOURCES else []),
                        wish, src, lic))
            if m.get('source'):          # what the models step made of that wish: the program's choice (a stand-in when pictures are missing)
                made = f"shelf {m.get('shelf')}" if m['source'] == 'shelf' else m['source']
                credit = m.get('credit') or ''
                res.append(('tool', f'made {c.get("id")}', ask + f' (asked for: {wish})', list(MODEL_SOURCES) + ([made] if made not in MODEL_SOURCES else []),
                            made, 'models.json' + (f'; model: {credit}' if credit else ''), f'model licence: {credit}' if credit else 'own work'))
            if group == 'characters':
                an = (c.get('animation') or {}).get('from') or 'preset'
                res.append(('tool', f'clips {c.get("id")}', f'where the movements of {c.get("name") or c.get("id")} come from',
                            _enum('character', 'animation', 'from') or ['preset', 'mesh2motion', 'script', 'unimate'], an, src, lic))
    for e in d.get('environments', []):
        if e.get('biome'):
            res.append(('asset', f'landscape {e.get("id")}', f'a landscape for {e.get("name") or e.get("id")}: {str(e.get("look") or "")[:200]}',
                        _enum('environment', 'biome'), e['biome'], src, lic))
    tkinds = _enum('scene', 'transition', 'type')
    for sc in d.get('scenes', []):
        beat = str(sc.get('beat') or (sc.get('vo') if isinstance(sc.get('vo'), str) else '') or '')[:200]
        cam = sc.get('camera') or {}
        if cam.get('shot'):
            res.append(('camera', f'camera {sc.get("id")}', f'the shot for scene {sc.get("id")}: {beat}', list(SHOTS), cam['shot'], src, lic))
        t = sc.get('transition')
        res.append(('transition', f'transition {sc.get("id")}', f'how scene {sc.get("id")} begins: {beat}', tkinds,
                    (t or {}).get('type', 'cut') if isinstance(t, dict) else (t or 'cut'), src, lic))
    tj = Path(out) / 'thumbnail.json' if out else None
    if tj and tj.exists():
        try:
            t = json.loads(tj.read_text(encoding='utf-8'))
            if t.get('pick'):
                res.append(('asset', 'thumbnail', f'the thumbnail of {d.get("title") or d.get("id")}', [x['id'] for x in t.get('designs', [])],
                            t['pick'], 'thumbnail.json', 'own work'))
        except (ValueError, KeyError):
            pass
    for st in (job or {}).get('stages', []):
        prog = next((Path(c).name for c in st.get('cmd', []) if re.search(r'\.(py|mjs|js|sh|ps1|gd)$', str(c))), None)
        if prog:
            res.append(('tool', f'tool {st["id"]}', f'the program for the step {st["id"]}', [prog], prog, 'job.json', 'own work'))
    return res


def film_id(d, job=None):
    return str((d or {}).get('id') or (job or {}).get('name') or 'film')


def note_film(here, out, job=None, who=None):
    """write the choices of the film in this folder that have no line yet; a choice that differs from its open line closes it
    as changed (made by hand outside the desk, unless who says otherwise); a scene that is gone throws its lines away"""
    if not enabled():
        return 0
    sp = Path(here) / 'script.json'
    if not sp.exists():
        return 0
    d = json.loads(sp.read_text(encoding='utf-8'))
    film, n = film_id(d, job), 0
    found = film_choices(here, out, d, job)
    seen = {x.get('key') for x in read() if x.get('film') == film}
    for kind, key, request, choices, choice, source, lic in found:
        old = key in seen
        program = key.startswith(('tool ', 'made ')) or key == 'thumbnail'      # the thumbnail step picks one; the desk's pick is the person's
        by = who or ('program' if program else 'person, by hand outside the desk' if old else writer(d))
        if record(film, kind, key, request, choices, choice, by, source, lic):
            n += 1
    gone(film, {k for _, k, *_ in found}, who or 'person')
    return n


def gone(film, keys_now, who='person', why=''):
    """the lines of a film whose key is no longer in it (a scene or character removed) are thrown away"""
    if not enabled():
        return 0
    with _Lock(log_path()):
        lines, n = read(), 0
        for x in lines:
            if x.get('film') == film and not x.get('outcome') and x.get('key') not in keys_now and x.get('kind') not in ('template', 'mark'):
                x['outcome'] = scrub({'state': 'thrown_away', 'who': who, 'why': why, 'time': datetime.now().isoformat(timespec='seconds')})
                n += 1
        if n:
            _write(lines)
        return n


def changed(here, out, old_doc, new_doc, who='person', why='', job=None):
    """T2, for a save in the desk: each choice that differs between the script before and after gets its outcome (changed, to
    the new choice, with the reason) and a new line made by who; removed ones are thrown away"""
    if not enabled() or not old_doc or not new_doc:
        return 0
    film = film_id(new_doc, job)
    before = {k: c for _, k, _, _, c, _, _ in film_choices(here, out, old_doc, job)}
    after = film_choices(here, out, new_doc, job)
    n = 0
    for kind, key, request, choices, choice, source, lic in after:
        if key in before and before[key] != choice:
            if not any(x.get('film') == film and x.get('key') == key for x in read()):       # no line yet: the old one first
                old = next(f for f in film_choices(here, out, old_doc, job) if f[1] == key)
                record(film, old[0], key, old[2], old[3], old[4], writer(old_doc), old[5], old[6])
            outcome(film, key, 'changed', to=choice, who=who, why=why)
            record(film, kind, key, request, choices, choice, who, source, lic)
            n += 1
        elif key not in before:
            n += bool(record(film, kind, key, request, choices, choice, who, source, lic))
    gone(film, {k for _, k, *_ in after}, who, why)
    return n


MARKS = ('good', 'usable', 'bad')


def mark(film, m, why='', who='person'):
    """T3: the person's mark for a whole film, good, usable or bad, with an optional reason; a new mark replaces the old one"""
    if m not in MARKS:
        raise ValueError(f'the mark is one of {", ".join(MARKS)}')
    return record(film, 'mark', 'mark', f'how good is the film {film}', list(MARKS), m, who, 'the person', 'own work', force=True, why=why)


def checked(film, name):
    """T4: a check the film passed (the verify step): its lines count as quality data without a mark"""
    return record(film, 'mark', f'check {name}', f'does the film {film} pass the {name} step', ['passed', 'failed'], 'passed',
                  f'program: {name}', f'the {name} step', 'own work')


def last_mark(film, lines=None):
    """the newest mark a person gave this film, as its line, or None"""
    return next((x for x in reversed(lines if lines is not None else read()) if x.get('film') == film and x.get('key') == 'mark'), None)


def side(film):
    """T7: one film in five is set aside for the test, by the film and never by the line; the same film always falls on the same side"""
    import hashlib
    return 'test' if int(hashlib.sha256(str(film).encode('utf-8')).hexdigest()[:8], 16) % 5 == 0 else 'train'


def quality(x, marks, checks):
    """T4: what a line is worth for training, with whether it is a failure; None when nobody marked it and no check passed"""
    o = x.get('outcome') or {}
    if o.get('state') in ('changed', 'thrown_away') and str(o.get('who', '')).startswith('person'):      # not a program's or a model's
        return ('changed by a person' if o['state'] == 'changed' else 'thrown away by a person'), True
    m = marks.get(x.get('film'))
    if m:
        return m, m == 'bad'
    if x.get('film') in checks:
        return 'passed check', False
    return None, False


def export(dest, with_closed=False):
    """T4, T6, T7: the lines that count as quality data, into dest/train.jsonl and dest/test.jsonl, split by film, with the counts
    in dest/counts.json; unmarked lines and text from a closed AI model stay out (the latter unless asked)"""
    lines = read()
    marks = {}
    for x in lines:
        if x.get('key') == 'mark':
            marks[x.get('film')] = x.get('choice')
    checks = {x.get('film') for x in lines if str(x.get('key', '')).startswith('check ') and x.get('choice') == 'passed'}
    sides = {'train': [], 'test': []}
    counts = {k: 0 for k in MARKS + ('passed check', 'changed by a person', 'thrown away by a person')}
    counts.update(failures=0, left_out_unmarked=0, left_out_closed_ai=0)
    for x in lines:
        if x.get('kind') == 'mark':
            continue
        if not with_closed and not x.get('train', True):
            counts['left_out_closed_ai'] += 1
            continue
        q, failed = quality(x, marks, checks)
        if q is None:
            counts['left_out_unmarked'] += 1
            continue
        counts[q] += 1
        counts['failures'] += failed
        sides[side(x.get('film'))].append(dict(x, quality=q, failure=failed, mark=marks.get(x.get('film'))))
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for k, v in sides.items():
        (dest / f'{k}.jsonl').write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in v), encoding='utf-8')
    counts.update({k: len(v) for k, v in sides.items()})
    counts.update({f'films_{k}': len({x['film'] for x in v}) for k, v in sides.items()})
    (dest / 'counts.json').write_text(json.dumps(counts, indent=1) + '\n', encoding='utf-8')
    return counts


def said(c):
    """the counts of an export in words"""
    films = lambda n: f"{n} film{'' if n == 1 else 's'}"          # noqa: E731
    return (f"{c['train']} lines to train on ({films(c['films_train'])}) and {c['test']} set aside to test ({films(c['films_test'])}): "
            f"{c['good']} good, {c['usable']} usable, {c['bad']} bad, {c['passed check']} passed the check, "
            f"{c['changed by a person']} changed and {c['thrown away by a person']} thrown away by a person; {c['failures']} of them failures. "
            f"Left out: {c['left_out_unmarked']} with no mark, {c['left_out_closed_ai']} written by a closed AI model")


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(prog='learn.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('status'); sub.add_parser('on'); sub.add_parser('off')
    f = sub.add_parser('film'); f.add_argument('job')
    e = sub.add_parser('export'); e.add_argument('folder'); e.add_argument('--with-closed-ai', action='store_true')
    m = sub.add_parser('mark'); m.add_argument('job'); m.add_argument('mark', choices=MARKS); m.add_argument('--why', default='')
    a = ap.parse_args(argv)
    if a.cmd in ('on', 'off'):
        s = switch(a.cmd == 'on')
        print(f"LEARN recording is {'on' if s['on'] else 'off'}; the file: {s['file']}")
        return 0
    if a.cmd == 'status':
        s = status()
        print(f"LEARN recording is {'on' if s['on'] else 'off'}; {s['lines']} lines in {s['file']}")
        return 0
    if a.cmd == 'film':
        if not enabled():
            print('LEARN recording is off: nothing written (python -I tools/learn.py on)'); return 0
        import pipeline as PL
        job, _, out, _ = PL.load_job(Path(a.job))
        n = note_film(Path(a.job).resolve().parent, out, job)
        print(f'LEARN {n} new lines in {scrub(str(log_path()))}')
        return 0
    if a.cmd == 'export':
        r = export(a.folder, a.with_closed_ai)
        print(f'LEARN {said(r)}. In {scrub(str(Path(a.folder).resolve()))}: train.jsonl, test.jsonl, counts.json')
        return 0
    if a.cmd == 'mark':
        if not enabled():
            print('LEARN recording is off: no mark kept (python -I tools/learn.py on)'); return 1
        import pipeline as PL
        job, _, out, _ = PL.load_job(Path(a.job))
        sp = Path(a.job).resolve().parent / 'script.json'
        film = film_id(json.loads(sp.read_text(encoding='utf-8')) if sp.exists() else None, job)
        mark(film, a.mark, a.why)
        print(f'LEARN {film} is marked {a.mark}' + (f' ({a.why})' if a.why else ''))
        return 0


if __name__ == '__main__':
    sys.exit(main())
