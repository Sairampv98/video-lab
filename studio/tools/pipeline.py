"""Meta wrapper for the video-lab pipeline: one job, many separate tools, a live status board.

The pipeline is a chain of separate programs that hand files to each other (Godot -> join -> ffmpeg ->
Kokoro -> mix -> grade -> captions -> deliver). This wrapper records where the job is, checks every
handoff and writes a board: OUT/status.html (open in a browser) and OUT/pipeline_status.json.

Usage:
  python -I tools/pipeline.py run JOB.json [--from STAGE] [--only a,b] [--force] [--keep-going]
  python -I tools/pipeline.py status JOB.json [--no-write]      # print the table; rewrite status files
  python -I tools/pipeline.py check JOB.json                    # verify outputs of finished stages

Job format (pipeline_job.v1):
{
 "format": "pipeline_job.v1", "name": "character_reel", "title": "...",
 "out": "D:/video-studio-out/round5/char_reel",
 "stages": [
   {"id": "clips", "tool": "Godot", "title": "Render the 6 Godot shots",
    "handoff": "Godot Movie Maker -> clips/*.mp4 (pretty look, 30 fps)",
    "cmd": ["{py}", "-I", "{studio}/samples/character_reel/build.py", "clips", "{out}"],
    "inputs": ["{out}/models/girl.glb", "{out}/models/monkey.glb"],
    "outputs": ["{out}/clips/*.mp4"]}, ...]
}
Tokens in cmd/inputs/outputs: {py} this interpreter, {studio} the studio folder, {out} the job's out
folder, {here} the folder holding JOB.json, {env:NAME} a path from studio.env (or the environment). Inputs and outputs may be globs (*).

Resume: a stage whose outputs exist and whose record is newer than its newest input is skipped
(--force re-runs). A missing input fails the stage as a handoff error before anything runs. After a
stage its promised outputs are checked; a missing output marks the stage failed.
"""
import argparse
import re
import html
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))   # tools/: paths.P for {env:NAME}
STATUS_JSON = 'pipeline_status.json'
STATUS_HTML = 'status.html'


def now():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


ENV_TOKEN = re.compile(r'\{env:([A-Z0-9_]+)\}')


def expand(v, ctx):
    """Fill {py} {studio} {out} {here} and {env:NAME}. {env:NAME} comes from tools/paths.P: the environment first,
    then studio.env (or $STUDIO_ENV), so one job file runs on Windows, Linux and Colab without editing."""
    if isinstance(v, list):
        return [expand(x, ctx) for x in v]
    if isinstance(v, str):
        for k, val in ctx.items():
            v = v.replace('{' + k + '}', val)
        if '{env:' in v:
            from paths import P
            v = ENV_TOKEN.sub(lambda m: P(m.group(1)).replace('\\', '/'), v)
    return v


def match_files(pattern):
    p = Path(pattern)
    if any(ch in str(p) for ch in '*?['):
        parent = p.parent
        return sorted(parent.glob(p.name)) if parent.exists() else []
    return [p] if p.exists() else []


def outputs_state(stage, ctx):
    """-> (ok, files, missing_patterns)"""
    files, missing = [], []
    for o in stage.get('outputs', []):
        pat = expand(o, ctx)
        hits = match_files(pat)
        if not hits:
            missing.append(pat)
        files += hits
    return (not missing), files, missing


def inputs_missing(stage, ctx):
    out = []
    for i in stage.get('inputs', []):
        pat = expand(i, ctx)
        if not match_files(pat):
            out.append(pat)
    return out


def newest_input(stage, ctx):
    t = 0.0
    for i in stage.get('inputs', []):
        for p in match_files(expand(i, ctx)):
            try:
                t = max(t, p.stat().st_mtime)
            except OSError:
                pass
    return t


def load_job(path):
    job_path = Path(path).resolve()
    job = json.loads(job_path.read_text(encoding='utf-8'))
    here = job_path.parent.as_posix()
    out = Path(expand(job['out'], {'studio': STUDIO.as_posix(), 'here': here}))
    out.mkdir(parents=True, exist_ok=True)
    ctx = {'py': sys.executable.replace('\\', '/'), 'studio': STUDIO.as_posix(),
           'out': out.as_posix(), 'here': here}
    return job, job_path, out, ctx


def load_recs(out):
    p = out / STATUS_JSON
    if p.exists():
        try:
            return json.loads(p.read_text(encoding='utf-8')).get('stages', {})
        except Exception:  # noqa: BLE001
            pass
    return {}


def stage_view(stage, ctx, rec):
    """Derive the live state of a stage from its record and the files on disk."""
    ok, files, missing = outputs_state(stage, ctx)
    state = rec.get('state') if rec else None
    if state == 'running' and not rec.get('ended'):
        view_state, detail = 'running', 'started ' + str(rec.get('started', ''))
    elif state == 'failed':
        view_state, detail = 'failed', rec.get('error') or f"exit {rec.get('exit')}"
    elif state == 'done':
        view_state, detail = ('done', '') if ok else ('drift', 'outputs missing: ' + ', '.join(missing))
    elif ok and files:
        view_state, detail = 'present', 'outputs present but not recorded by this wrapper'
    else:
        view_state, detail = 'pending', ''
    return dict(id=stage['id'], tool=stage.get('tool', 'tool'), title=stage.get('title', stage['id']),
                handoff=stage.get('handoff', ''), state=view_state, detail=detail,
                wall_s=(rec or {}).get('wall_s'), exit=(rec or {}).get('exit'),
                started=(rec or {}).get('started'), ended=(rec or {}).get('ended'),
                tail=(rec or {}).get('tail') or [],
                outputs=[p.as_posix() for p in files], missing_outputs=missing,
                input_missing=inputs_missing(stage, ctx))


def build_status(job, out, ctx, recs):
    views = [stage_view(s, ctx, recs.get(s['id'])) for s in job['stages']]
    done = sum(1 for v in views if v['state'] in ('done', 'present'))
    failed = next((v for v in views if v['state'] in ('failed', 'drift')), None)
    current = next((v['id'] for v in views if v['state'] not in ('done', 'present')), None)
    if failed:
        headline = f"stopped at '{failed['id']}'"
    elif current:
        headline = f"running / next: '{current}'"
    else:
        headline = 'complete'
    return dict(format='pipeline_status.v1', name=job.get('name', 'job'), title=job.get('title', ''),
                out=out.as_posix(), updated=now(), progress=dict(done=done, total=len(views)),
                headline=headline, current=current, stages=views)


def size_of(path):
    try:
        n = Path(path).stat().st_size
    except OSError:
        return ''
    return f'{n / 1e6:.1f} MB' if n >= 1e6 else f'{n / 1e3:.0f} kB'


COLORS = {'done': '#2ec46b', 'present': '#2ec46b', 'running': '#3fb8ff', 'failed': '#ff5d5d',
          'drift': '#ffb020', 'pending': '#6b7280'}


def render_html(st):
    pct = round(100 * st['progress']['done'] / max(1, st['progress']['total']))
    rows = []
    for i, s in enumerate(st['stages'], 1):
        color = COLORS.get(s['state'], '#888')
        outs = ''.join(f'<li>{html.escape(Path(o).name)} <span class="dim">{size_of(o)}</span></li>'
                       for o in s['outputs'][:9])
        err = f'<div class="err">{html.escape(s["detail"])}</div>' if s['detail'] and s['state'] not in ('done', 'present') else ''
        tail = f'<pre>{html.escape(chr(10).join(s["tail"][-6:]))}</pre>' if s['tail'] else ''
        wall = '' if s['wall_s'] is None else f'{s["wall_s"]} s'
        files_html = ('<ul class="files">' + outs + '</ul>') if outs else ''
        rows.append(
            f'<section class="stage {s["state"]}"><div class="num">{i}</div><div class="main">'
            f'<div class="head"><span class="chip" style="background:{color}">{html.escape(s["state"])}</span>'
            f'<span class="tool">{html.escape(s["tool"])}</span><b>{html.escape(s["title"])}</b>'
            f'<span class="wall">{html.escape(wall)}</span></div>'
            f'<div class="handoff">{html.escape(s["handoff"])}</div>{err}'
            f'{files_html}{tail}</div></section>')
    refresh = '<meta http-equiv="refresh" content="20">' if st['current'] else ''
    css = ('body{margin:0;background:#0d1117;color:#e6edf3;font:15px/1.45 Segoe UI,Inter,system-ui,sans-serif}'
           'header{padding:20px 28px 12px;border-bottom:1px solid #222b36;background:#11161d}'
           'h1{margin:0 0 4px;font-size:21px}.sub{color:#8b98a5;font-size:13px}'
           '.bar{height:9px;background:#1f2733;border-radius:5px;margin:14px 0 6px;overflow:hidden}'
           f'.bar>i{{display:block;height:100%;width:{pct}%;background:linear-gradient(90deg,#2ec46b,#3fb8ff)}}'
           '.meta{display:flex;gap:18px;font-size:13px;color:#aab7c4;flex-wrap:wrap}'
           '.stage{display:flex;gap:14px;margin:14px 28px;padding:12px 15px;background:#11161d;border:1px solid #202a35;border-radius:9px}'
           '.stage.pending{opacity:.62}.stage.failed{border-color:#7a2a2a;background:#1c1315}'
           '.num{width:26px;height:26px;border-radius:50%;background:#1f2a37;display:flex;align-items:center;justify-content:center;font-size:12px;color:#9fb0c1;flex:none}'
           '.main{flex:1;min-width:0}.head{display:flex;gap:9px;align-items:center;flex-wrap:wrap}'
           '.chip{padding:1px 8px;border-radius:10px;font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:#0d1117;font-weight:700}'
           '.tool{font-family:ui-monospace,Consolas,monospace;font-size:12px;color:#7ee0c3;background:#132420;padding:1px 7px;border-radius:5px}'
           '.wall{margin-left:auto;color:#8b98a5;font-size:12px}.handoff{color:#93a3b3;font-size:13px;margin-top:4px}'
           '.err{color:#ff8b8b;margin-top:5px;font-size:13px}'
           'ul.files{margin:7px 0 0;padding:0 0 0 2px;list-style:none;display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12px;color:#cdd9e5}'
           '.dim{color:#68788a}pre{margin:8px 0 0;padding:8px;background:#0a0e13;border-radius:6px;font-size:11.5px;color:#9fb0c1;overflow:auto;max-height:170px}'
           'footer{padding:16px 28px;color:#68788a;font-size:12px}')
    return (
        f'<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(st["name"])} - video-lab pipeline</title>'
        f'{refresh}<style>:root{{color-scheme:dark}}{css}</style></head><body>'
        f'<header><h1>{html.escape(st["title"] or st["name"])}</h1>'
        f'<div class="sub">job <b>{html.escape(st["name"])}</b> &middot; output <code>{html.escape(st["out"])}</code></div>'
        f'<div class="bar"><i></i></div><div class="meta"><span>{st["progress"]["done"]} / {st["progress"]["total"]} stages done</span>'
        f'<span>{html.escape(st["headline"])}</span><span>updated {html.escape(st["updated"])}</span></div></header>'
        + chr(10).join(rows) +
        '<footer>written by studio/tools/pipeline.py &middot; machine-readable copy: pipeline_status.json</footer></body></html>\n')


def write_status(job, out, ctx, recs):
    st = build_status(job, out, ctx, recs)
    (out / STATUS_JSON).write_text(json.dumps({'job': job, 'stages': recs, 'status': st}, indent=1) + '\n', encoding='utf-8')
    (out / STATUS_HTML).write_text(render_html(st), encoding='utf-8')
    return st


def print_table(st):
    print(f"\nPIPELINE {st['name']}: {st['progress']['done']}/{st['progress']['total']} done - {st['headline']}")
    for i, s in enumerate(st['stages'], 1):
        wall = '' if s['wall_s'] is None else f"{s['wall_s']:>6.1f}s"
        extra = f"  [{s['detail']}]" if s['detail'] and s['state'] not in ('done', 'present') else ''
        print(f"  {i:>2}. {s['state']:<8} {s['id']:<10} {s['tool']:<10} {s['title']:<48} {wall}{extra}")
    print()


def run_job(job, out, ctx, a):
    recs = load_recs(out)
    stages = job['stages']
    ids = [s['id'] for s in stages]
    only = set(a.only.split(',')) if a.only else None
    started_from = False
    selected_failed = False
    for i, st in enumerate(stages, 1):
        sid = st['id']
        if a.start_from:
            started_from = started_from or sid == a.start_from
            if not started_from:
                continue
        if only and sid not in only:
            continue
        # handoff check: inputs must exist before anything runs
        miss = inputs_missing(st, ctx)
        if miss:
            recs[sid] = dict(state='failed', error='handoff missing: ' + ', '.join(miss), ended=now())
            print(f'[{i}/{len(stages)}] {sid}: FAILED - handoff missing: {", ".join(miss)}')
            write_status(job, out, ctx, recs)
            selected_failed = True
            if not a.keep_going:
                break
            continue
        ok, files, missing = outputs_state(st, ctx)
        rec = recs.get(sid, {})
        newest_in = newest_input(st, ctx)
        up_to_date = (ok and rec.get('state') == 'done' and rec.get('exit') == 0
                      and rec.get('started_ts', 0) >= newest_in - 1.0)
        if up_to_date and not a.force:
            print(f'[{i}/{len(stages)}] {sid}: skipped (outputs up to date)')
            continue
        cmd = [expand(c, ctx) for c in st['cmd']]
        recs[sid] = dict(state='running', started=now(), started_ts=time.time())
        write_status(job, out, ctx, recs)
        print(f'[{i}/{len(stages)}] {sid}: running ({st.get("tool", "tool")}) ...', flush=True)
        t0 = time.time()
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
            rc, log = r.returncode, (r.stdout or '') + (r.stderr or '')
        except Exception as e:  # noqa: BLE001
            rc, log = 99, 'ERROR: ' + str(e)
        wall = round(time.time() - t0, 1)
        ok2, files, missing = outputs_state(st, ctx)
        tail = [l for l in log.strip().splitlines() if l.strip()][-8:]
        if rc == 0 and ok2:
            recs[sid] = dict(state='done', exit=0, wall_s=wall, started=recs[sid]['started'], started_ts=recs[sid]['started_ts'],
                             ended=now(), tail=tail[-4:])
            print(f'[{i}/{len(stages)}] {sid}: done in {wall}s  ({len(files)} outputs)')
        else:
            err = (f'exit {rc}' if rc != 0 else 'expected outputs missing: ' + ', '.join(missing))
            recs[sid] = dict(state='failed', exit=rc, wall_s=wall, error=err, started=recs[sid]['started'],
                             started_ts=recs[sid]['started_ts'], ended=now(), tail=tail)
            print(f'[{i}/{len(stages)}] {sid}: FAILED ({err}) after {wall}s')
            for l in tail[-6:]:
                print('      ' + l[:200])
            write_status(job, out, ctx, recs)
            selected_failed = True
            if not a.keep_going:
                break
        write_status(job, out, ctx, recs)
    stt = write_status(job, out, ctx, recs)
    print_table(stt)
    print(f"board: {out / STATUS_HTML}")
    all_done = stt['progress']['done'] == stt['progress']['total']
    return 0 if (all_done and not selected_failed) else 1


def check_job(job, out, ctx):
    recs = load_recs(out)
    problems = []
    for s in job['stages']:
        rec = recs.get(s['id'], {})
        if rec.get('state') != 'done':
            problems.append(f"{s['id']}: not done ({rec.get('state', 'no record')})")
            continue
        ok, _, missing = outputs_state(s, ctx)
        if not ok:
            problems.append(f"{s['id']}: outputs missing: {', '.join(missing)}")
    stt = build_status(job, out, ctx, recs)
    for p in problems:
        print('  -', p)
    if not problems:
        print(f"CHECK OK {stt['name']}: {stt['progress']['done']}/{stt['progress']['total']} stages done, outputs present")
    return 1 if problems else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('run'); p.add_argument('job')
    p.add_argument('--from', dest='start_from', default=None); p.add_argument('--only', default=None)
    p.add_argument('--force', action='store_true'); p.add_argument('--keep-going', dest='keep_going', action='store_true')
    p = sub.add_parser('status'); p.add_argument('job'); p.add_argument('--no-write', dest='no_write', action='store_true')
    p = sub.add_parser('check'); p.add_argument('job')
    a = ap.parse_args()
    job, _, out, ctx = load_job(a.job)
    if a.cmd == 'run':
        return run_job(job, out, ctx, a)
    if a.cmd == 'status':
        st = build_status(job, out, ctx, load_recs(out))
        if not a.no_write:
            write_status(job, out, ctx, load_recs(out))
        print_table(st)
        print(f"board: {out / STATUS_HTML}")
        return 0
    return check_job(job, out, ctx)


if __name__ == '__main__':
    sys.exit(main())


