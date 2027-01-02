"""An LLM at the review stops (decision 12): the same few actions whether the LLM is set up in the app or is any coding
CLI working in a git clone of this repo.

    python -I tools/driver.py brief JOB.json [--json]           what is waiting, what to look at, what you may do
    python -I tools/driver.py act JOB.json run                  run on to the next review stop
    python -I tools/driver.py act JOB.json approve STAGE        accept a stage
    python -I tools/driver.py act JOB.json note STAGE "text"    a fix note on a stage
    python -I tools/driver.py act JOB.json fix                  run again from the stages with open notes
    python -I tools/driver.py act JOB.json set PATH KEY VALUE   change one value in the video's script.json
    python -I tools/driver.py act JOB.json ask "question"       stop and leave a question for the person
    python -I tools/driver.py act JOB.json done "summary"       stop: the video is finished, or as far as it can go
    python -I tools/driver.py auto JOB.json [--steps 30]        let the LLM set in studio.env drive (LLM_PROVIDER ...)
    python -I tools/driver.py status                            which LLM the app would use

The rules both ways follow are in studio/DRIVING.md, which the app gives its LLM word for word and a CLI reads itself.
Every action goes to OUT/driver/log.jsonl with who took it, so a run can be checked and compared afterwards.

The LLM in the app (`auto`), set in studio.env:
    LLM_PROVIDER=anthropic           Claude, through the official anthropic package (pip install anthropic). Signs in with
                                     `ant auth login`, or ANTHROPIC_API_KEY. LLM_MODEL defaults to claude-opus-5-6.
    LLM_PROVIDER=openai_compatible   any server with the chat completions API: a local Ollama, LM Studio or llama.cpp
                                     server (LLM_BASE_URL=http://127.0.0.1:11434/v1), or another provider (LLM_API_KEY).
Nothing here sends anything anywhere unless LLM_PROVIDER is set and `auto` is run.
"""
import argparse, base64, json, os, subprocess as sp, sys, time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))
from paths import P  # noqa: E402

RULES = STUDIO / 'DRIVING.md'
ACTIONS = {
    'run': ('Run the job on to its next review stop (or to the end). Use it when nothing is waiting.', {}),
    'approve': ('Accept a stage that is waiting for review, after looking at its sheet.', {'stage': 'the stage id'}),
    'note': ('Add a fix note to a stage: what is wrong and what to change, in one or two sentences.',
             {'stage': 'the stage id', 'text': 'the note'}),
    'fix': ('Run again from the stages that have open fix notes, then stop at the next review.', {}),
    'set': ('Change one value in the video\'s script.json. path picks the object, as a list: [] for the top, '
            '["scenes", "id=s03"] for a scene, ["characters", "id=hare"] for a character. value is JSON; null removes the key.',
            {'path': 'list of keys and id= picks', 'key': 'the key to set', 'value': 'the new value (any JSON)'}),
    'ask': ('Stop and leave a question for the person, when the choice is theirs or you are unsure.', {'question': 'the question'}),
    'done': ('Stop: the video is finished, or is as far as it can go without the person.', {'summary': 'what was done'}),
}


def now():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def load(job):
    import pipeline as PL
    j, jp, out, ctx = PL.load_job(job)
    return PL, j, jp, out, ctx


def pipe(job, *args, timeout=7200):
    r = sp.run([sys.executable, '-I', str(HERE / 'pipeline.py'), *map(str, args[:1]), str(job), *map(str, args[1:])],
               capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout + r.stderr)


def brief(job):
    """what the driver needs to decide its next action, as data"""
    PL, j, jp, out, ctx = load(job)
    import review as RV
    recs = PL.load_recs(out)
    notes = RV.read_notes(out)
    stages = []
    waiting = None
    for s in j['stages']:
        rec = recs.get(s['id']) or {}
        rv = rec.get('review') or {}
        st = {'id': s['id'], 'title': s.get('title', s['id']), 'state': rec.get('state') or 'pending',
              'review': rv.get('state'), 'open_notes': [n['text'] for n in notes.get(s['id'], []) if not n['done']]}
        stages.append(st)
        if waiting is None and rv.get('state') in ('waiting', 'stale', 'notes'):
            waiting = st
    failed = next((s for s in stages if s['state'] == 'failed'), None)
    finished = all(s['state'] == 'done' and s['review'] in (None, 'approved') for s in stages)
    b = {'job': Path(jp).as_posix(), 'video': j.get('title') or j.get('name'), 'stages': stages, 'finished': finished,
         'script': (Path(jp).parent / 'script.json').as_posix() if (Path(jp).parent / 'script.json').exists() else None}
    if failed:
        b['failed'] = {'stage': failed['id'], 'tail': (recs.get(failed['id']) or {}).get('tail', [])[-12:]}
    if waiting:
        rdir = out / 'review' / waiting['id']
        summ = {}
        if (rdir / 'summary.json').exists():
            try:
                summ = json.loads((rdir / 'summary.json').read_text(encoding='utf-8'))
            except ValueError:
                summ = {}
        b['waiting'] = dict(waiting, sheet=(rdir / 'sheet.jpg').as_posix() if (rdir / 'sheet.jpg').exists() else None,
                            changed=summ.get('changed', [])[:12], numbers=_numbers(summ))
    if (out / 'verify.json').exists():
        try:
            v = json.loads((out / 'verify.json').read_text(encoding='utf-8'))
            b['verify'] = {'ok': v.get('ok'), 'checks': v.get('checks'), 'warnings': (v.get('warnings') or [])[:10]}
        except ValueError:
            pass
    log = out / 'driver' / 'log.jsonl'
    if log.exists():
        b['recent'] = [json.loads(x) for x in log.read_text(encoding='utf-8').splitlines()[-6:] if x.strip()]
    b['next'] = ('finished: call done' if finished else f'look at {waiting["id"]} and approve or note it' if waiting
                 else f'{failed["id"]} failed: read its tail, then set or note, or ask' if failed else 'nothing is waiting: run')
    return b


def _numbers(summ):
    """a few numbers from a review summary, kept short"""
    files = summ.get('files') or []
    items = list(files.items())[:8] if isinstance(files, dict) else [(f.get('name', '?'), f) for f in files[:8] if isinstance(f, dict)]
    out = {}
    for name, f in items:
        if isinstance(f, dict):
            out[Path(str(name)).name] = {k: v for k, v in f.items() if isinstance(v, (int, float, str)) and k not in ('name', 'path')}
    return out


def brief_text(b):
    lines = [f"Video: {b['video']}   job: {b['job']}", 'Stages: ' + ', '.join(
        f"{s['id']} {s['state']}{'/' + s['review'] if s['review'] else ''}{' (' + str(len(s['open_notes'])) + ' notes)' if s['open_notes'] else ''}"
        for s in b['stages'])]
    if b.get('waiting'):
        w = b['waiting']
        lines += [f"Waiting for review: {w['id']} ({w['title']})", f"  sheet: {w['sheet']}"]
        lines += [f'  changed: {c}' for c in w['changed']]
        lines += [f'  open note: {n}' for n in w['open_notes']]
        if w['numbers']:
            lines.append('  numbers: ' + json.dumps(w['numbers'])[:1200])
    if b.get('failed'):
        lines += [f"FAILED: {b['failed']['stage']}"] + ['  ' + t for t in b['failed']['tail']]
    if b.get('verify'):
        lines.append('verify: ' + json.dumps(b['verify'])[:800])
    if b.get('script'):
        lines.append(f"script: {b['script']}")
    for r in b.get('recent', []):
        lines.append(f"earlier: {r['at']} {r['who']} {r['action']} {json.dumps(r.get('args', {}))[:160]}")
    lines.append(f"Next: {b['next']}")
    return '\n'.join(lines)


def log_act(out, who, action, args, result):
    d = Path(out) / 'driver'
    d.mkdir(parents=True, exist_ok=True)
    with open(d / 'log.jsonl', 'a', encoding='utf-8') as f:
        f.write(json.dumps({'at': now(), 'who': who, 'action': action, 'args': args,
                            'result': (result or '')[-600:]}, ensure_ascii=False) + '\n')


def act(job, action, args, who=None):
    """take one action; (keep going, text result)"""
    who = who or os.environ.get('DRIVER_WHO') or 'cli'
    PL, j, jp, out, ctx = load(job)
    if action not in ACTIONS:
        return True, f'no action {action}; the actions are {", ".join(ACTIONS)}'
    go, res = True, ''
    if action == 'run':
        rc, res = pipe(jp, 'run', '--review', 'stop')
        res = f'exit {rc}' + ('' if rc != 3 else ' (stopped for review)') + '\n' + res[-1500:]
    elif action == 'approve':
        rc, res = pipe(jp, 'approve', args['stage'])
    elif action == 'note':
        rc, res = pipe(jp, 'note', args['stage'], args['text'])
    elif action == 'fix':
        rc, res = pipe(jp, 'fix', '--review', 'stop')
        res = f'exit {rc}\n' + res[-1500:]
    elif action == 'set':
        import json_patch
        sp_ = Path(jp).parent / 'script.json'
        if not sp_.exists():
            return True, 'this video has no script.json'
        path = args.get('path') or []
        if isinstance(path, str):
            path = json.loads(path) if path.strip().startswith('[') else [x for x in path.split('/') if x]
        val = args.get('value')
        if isinstance(val, str):
            try:
                val = json.loads(val)
            except ValueError:
                pass
        raw = sp_.read_text(encoding='utf-8')
        try:
            new = json_patch.update(raw, path, {args['key']: val})
        except (StopIteration, KeyError, IndexError, TypeError) as e:
            return True, f'no such place in script.json: {path} ({type(e).__name__})'
        sp_.with_suffix('.json.bak').write_text(raw, encoding='utf-8')
        sp_.write_text(new, encoding='utf-8')
        r = sp.run([sys.executable, '-I', str(HERE / 'script3d.py'), 'check', str(sp_)], capture_output=True, text=True, timeout=600)
        res = f'set {"/".join(map(str, path))}.{args["key"]} = {json.dumps(val)[:200]}'
        if r.returncode:
            sp_.write_text(raw, encoding='utf-8')
            res += f'\nput back: the script did not pass its check\n{(r.stdout + r.stderr)[-600:]}'
        else:
            learned(jp, out, j, raw, new, who)
    elif action == 'ask':
        d = Path(out) / 'driver'; d.mkdir(parents=True, exist_ok=True)
        with open(d / 'questions.md', 'a', encoding='utf-8') as f:
            f.write(f'- [ ] {now()} ({who}): {args["question"]}\n')
        go, res = False, 'question left in driver/questions.md; stopping'
    elif action == 'done':
        go, res = False, f'done: {args.get("summary", "")}'
    log_act(out, who, action, args, res)
    return go, res


def learned(jp, out, j, raw, new, who):
    """spec/learning T1, T2: a value the driver set is a choice made by its model; never stops the driver"""
    try:
        import learn as LR
        if LR.enabled():
            LR.changed(Path(jp).parent, out, json.loads(raw), json.loads(new), who=f'model: {who}', job=j)
    except Exception as e:  # noqa: BLE001
        print(f'LEARN could not record the change: {e}')


# ---------------------------------------------------------------- the LLM set in the app

def setting(k, d=''):
    return os.environ.get(k) or P(k, '') or d


def status():
    prov = setting('LLM_PROVIDER')
    st = {'provider': prov or None, 'model': None, 'ready': False}
    if prov == 'anthropic':
        st['model'] = setting('LLM_MODEL', 'claude-opus-5-6')
        try:
            import anthropic  # noqa: F401
            st['ready'] = True
        except ImportError:
            st['missing'] = 'the anthropic package: pip install anthropic (in the studio\'s Python)'
    elif prov == 'openai_compatible':
        st['model'] = setting('LLM_MODEL')
        st['base_url'] = setting('LLM_BASE_URL', 'http://127.0.0.1:11434/v1')
        st['ready'] = bool(st['model'])
        if not st['model']:
            st['missing'] = 'LLM_MODEL (the model name the server knows)'
    else:
        st['missing'] = 'LLM_PROVIDER in studio.env (anthropic or openai_compatible); or drive it from a CLI (studio/DRIVING.md)'
    return st


def tool_defs():
    """the actions as tools: one JSON schema each"""
    out = []
    for name, (desc, params) in ACTIONS.items():
        props = {}
        for k, d in params.items():
            props[k] = {'type': 'array', 'items': {'type': 'string'}, 'description': d} if k == 'path' else \
                {'type': 'string', 'description': d + (' (written as JSON text: 1.5, "a word", null)' if k == 'value' else '')}
        out.append({'name': name, 'description': desc,
                    'input_schema': {'type': 'object', 'properties': props, 'required': list(params), 'additionalProperties': False}})
    return out


def image_b64(path, max_side=1600):
    from PIL import Image
    import io
    with Image.open(path) as im:
        im = im.convert('RGB')
        im.thumbnail((max_side, max_side))
        b = io.BytesIO(); im.save(b, 'JPEG', quality=85)
    return base64.standard_b64encode(b.getvalue()).decode('ascii')


class AnthropicDriver:
    """Claude through the official SDK, with the actions as tools (a manual loop: each call is checked and logged)"""

    def __init__(self, model, client=None):
        import anthropic
        self.anthropic = anthropic
        self.client = client or anthropic.Anthropic()
        self.model = model
        self.messages = []

    def user(self, text, image=None):
        content = []
        if image:
            content.append({'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg', 'data': image_b64(image)}})
        content.append({'type': 'text', 'text': text})
        self._add_user(content)

    def _add_user(self, content):
        if self.messages and self.messages[-1]['role'] == 'user':
            self.messages[-1]['content'] += content
        else:
            self.messages.append({'role': 'user', 'content': content})

    def next(self, system):
        """[(tool_use id, name, input)], text; or raises SystemExit to stop"""
        r = self.client.beta.messages.create(
            model=self.model, max_tokens=16000, system=system, messages=self.messages,
            tools=[dict(t, strict=True) for t in tool_defs()], tool_choice={'type': 'auto'},
            output_config={'effort': setting('LLM_EFFORT', 'medium')},
            betas=['server-side-fallback-2026-07-01'], fallbacks='default')
        if r.stop_reason == 'refusal':
            raise SystemExit('the model declined this step; leaving it for the person')
        if r.stop_reason == 'schema_enforcement_failed':
            return [], 'the reply did not fit the tools; asking again'
        self.messages.append({'role': 'assistant', 'content': r.content})      # thinking blocks go back unchanged
        calls = [(b.id, b.name, b.input) for b in r.content if b.type == 'tool_use'] if r.stop_reason == 'tool_use' else []
        text = ' '.join(b.text for b in r.content if b.type == 'text')
        return calls, text

    def results(self, done):
        self._add_user([{'type': 'tool_result', 'tool_use_id': i, 'content': res} for i, res in done])


class OpenAICompatibleDriver:
    """any chat completions server (Ollama, LM Studio, llama.cpp, others), with the actions as functions"""

    def __init__(self, model, base_url, key=''):
        self.model, self.base, self.key = model, base_url.rstrip('/'), key
        self.messages = []

    def user(self, text, image=None):
        content = [{'type': 'text', 'text': text}]
        if image:
            content.append({'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,' + image_b64(image)}})
        self.messages.append({'role': 'user', 'content': content})

    def next(self, system):
        import urllib.request
        tools = [{'type': 'function', 'function': {'name': t['name'], 'description': t['description'], 'parameters': t['input_schema']}}
                 for t in tool_defs()]
        body = {'model': self.model, 'messages': [{'role': 'system', 'content': system}] + self.messages, 'tools': tools}
        req = urllib.request.Request(self.base + '/chat/completions', data=json.dumps(body).encode(), method='POST',
                                     headers={'Content-Type': 'application/json', **({'Authorization': f'Bearer {self.key}'} if self.key else {})})
        with urllib.request.urlopen(req, timeout=900) as r:
            msg = json.loads(r.read())['choices'][0]['message']
        self.messages.append({k: msg[k] for k in ('role', 'content', 'tool_calls') if k in msg})
        calls = []
        for c in msg.get('tool_calls') or []:
            a = c['function'].get('arguments') or '{}'
            calls.append((c['id'], c['function']['name'], json.loads(a) if isinstance(a, str) else a))
        return calls, msg.get('content') or ''

    def results(self, done):
        for i, res in done:
            self.messages.append({'role': 'tool', 'tool_call_id': i, 'content': res})


def make_driver():
    st = status()
    if not st['ready']:
        raise SystemExit(f'no LLM set up: {st.get("missing")}')
    if st['provider'] == 'anthropic':
        return AnthropicDriver(st['model']), f'app:anthropic:{st["model"]}'
    return OpenAICompatibleDriver(st['model'], st['base_url'], setting('LLM_API_KEY')), f'app:openai_compatible:{st["model"]}'


def auto(job, steps=30, driver=None, who=None, log=print):
    """the app's loop: brief -> the LLM picks actions -> they run -> the next brief; until done, ask or the step limit"""
    if driver is None:
        driver, who = make_driver()
    who = who or 'app'
    system = RULES.read_text(encoding='utf-8')
    b = brief(job)
    driver.user(brief_text(b), (b.get('waiting') or {}).get('sheet'))
    for n in range(steps):
        calls, text = driver.next(system)
        if text.strip():
            log(f'DRIVER says: {text.strip()[:400]}')
        if not calls:
            driver.user('Use one of the tools: run, approve, note, fix, set, ask or done.')
            continue
        done, go = [], True
        for cid, name, inp in calls:
            g, res = act(job, name, inp, who=who)
            log(f'DRIVER {name} {json.dumps(inp)[:200]} -> {res.strip().splitlines()[0] if res.strip() else ""}')
            done.append((cid, res[-2000:]))
            go = go and g
        driver.results(done)
        if not go:
            return n + 1
        b = brief(job)
        driver.user('Now:\n' + brief_text(b), (b.get('waiting') or {}).get('sheet'))
    act(job, 'ask', {'question': f'The driver used its {steps} steps; look at where it stopped.'}, who=who)
    return steps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('brief'); b.add_argument('job'); b.add_argument('--json', action='store_true')
    a = sub.add_parser('act'); a.add_argument('job'); a.add_argument('action', choices=list(ACTIONS)); a.add_argument('rest', nargs='*')
    u = sub.add_parser('auto'); u.add_argument('job'); u.add_argument('--steps', type=int, default=30)
    sub.add_parser('status')
    x = ap.parse_args(argv)
    if x.cmd == 'status':
        print(json.dumps(status(), indent=1)); return 0
    if x.cmd == 'brief':
        bb = brief(x.job)
        print(json.dumps(bb, indent=1) if x.json else brief_text(bb)); return 0
    if x.cmd == 'auto':
        n = auto(x.job, x.steps)
        print(f'DRIVER stopped after {n} steps; the log is OUT/driver/log.jsonl'); return 0
    params = list(ACTIONS[x.action][1])
    if x.action == 'set':
        if len(x.rest) != 3:
            print('set takes PATH KEY VALUE, like: set \'["scenes","id=s03"]\' hold_s 1.5'); return 2
        args = {'path': x.rest[0], 'key': x.rest[1], 'value': x.rest[2]}
    else:
        if len(x.rest) < len(params):
            print(f'{x.action} takes {" ".join(p.upper() for p in params)}'); return 2
        args = dict(zip(params, x.rest[:len(params) - 1] + [' '.join(x.rest[len(params) - 1:])])) if params else {}
    go, res = act(x.job, x.action, args)
    print(res)
    return 0 if go or x.action in ('ask', 'done') else 1


if __name__ == '__main__':
    sys.exit(main())
