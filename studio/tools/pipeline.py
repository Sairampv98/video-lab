"""Meta wrapper for the video-lab pipeline: one job, many separate tools, a live status board.

The pipeline is a chain of separate programs that hand files to each other (Godot -> join -> ffmpeg ->
Kokoro -> mix -> grade -> captions -> deliver). This wrapper records where the job is, checks every
handoff and writes a board: OUT/status.html (open in a browser) and OUT/pipeline_status.json.

Usage:
  python -I tools/pipeline.py run JOB.json [--from STAGE] [--only a,b] [--force] [--redo STAGE] [--keep-going] [--draft]
                                  --redo makes that step again even when it is up to date (the desk's "Run only this
                                  step" is --only S --redo S, "Run from here" is --from S --redo S); --only ends with 0
                                  when the chosen steps worked
  python -I tools/pipeline.py status JOB.json [--no-write]      # print the table; rewrite status files
  python -I tools/pipeline.py check JOB.json                    # verify outputs of finished stages
  python -I tools/pipeline.py stop JOB.json                     # end the run and every program it started (desk-run R1)
Before the first stage, run checks that the computer has what those stages need (tools/setup_check.py) and stops
with exit code 4 and a next step for each missing thing; nothing runs then.

Review stops (a person, or an LLM, looks at each stage before the job goes on):
  run JOB.json --review stop    run until a stage finishes, make its contact sheet, then pause (exit code 3)
  run JOB.json --review end     run every stage, then make every sheet and the review page for fix notes
  review JOB.json [--stage S]   (re)build sheets and OUT/review/index.html without running anything
  approve JOB.json [S|--all]    accept a stage (the one waiting if S is left out); run --review stop goes on
  unapprove JOB.json S          take an approval back: the stage waits for a look again (desk-run R8)
  note JOB.json S "what to fix" add a fix note to OUT/review/notes.md (the file can also be edited by hand)
  notes JOB.json [--json]       list the open notes (for the LLM that makes the fixes)
  resolve JOB.json S [N|--all]  tick note N (from 1) of stage S, or all of them
  fix JOB.json [--review stop]  re-run from the first stage with open notes not yet tried, forcing those stages
                                [--again] with the notes already tried too; [--stage S] only the notes of stage S
  desk JOB.json                 a desktop window for all of this, with Edit buttons that open Godot, EffectCraft,
                                Shotcut, Blender, Audacity on the exact file (tools/review_desk.py)
Each sheet is OUT/review/<stage>/sheet.jpg (frames, waveforms, clay model renders, numbers; see tools/review.py).
A stage may set "review": false to never stop, and "review_files": [...] to show more files than its outputs.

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
"watch" lists files that may not exist (mix.json, your sound edits): a newer one makes the stage run again, a missing one is fine.
"draft_args" are added to the stage's cmd when the job runs with --draft (the grade stage uses ["--draft"] to skip the slow
colour grade). A stage made in draft runs again on the next run without --draft.

Resume: a stage whose outputs exist and whose record is newer than its newest input is skipped
(--force re-runs). A missing input fails the stage as a handoff error before anything runs. After a
stage its promised outputs are checked; a missing output marks the stage failed.
"""
import argparse
import os
import re
import signal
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
RUN_JSON = 'pipeline_run.json'      # while a run goes: its pid, the step and the step's pid (desk-run R1)
RUN_LOGS = 'run_logs'                # each step's log, written while it runs (desk-run R9)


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


def read_by_cmd(stage, ctx):
    """the project's own files a stage's command names (script.json, look.json ...): it reads them, so they count as its
    inputs even when "inputs" leaves them out. Files under the out folder are not counted, nor its outputs"""
    here, out = Path(ctx['here']).resolve(), Path(ctx['out']).resolve()
    made = {p.resolve() for o in stage.get('outputs', []) for p in match_files(expand(o, ctx))}
    got = []
    for arg in stage.get('cmd', []):
        if not isinstance(arg, str) or '{here}' not in arg:
            continue
        p = Path(expand(arg, ctx))
        try:
            p = p.resolve()
            if p.is_file() and here in p.parents and out not in p.parents and p not in made:
                got.append(p)
        except OSError:
            pass
    return got


def newest_input(stage, ctx):
    t = 0.0
    files = [p for i in stage.get('inputs', []) + stage.get('watch', []) for p in match_files(expand(i, ctx))]   # watch: files that may not exist (your edits)
    for p in files + read_by_cmd(stage, ctx):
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


# ---------------------------------------------------------------- stopping a run (spec desk-run R1 to R3)
class Stopped(Exception):
    pass


def alive(pid):
    """True while the program with this pid runs (not a zombie)"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == 'nt':
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)          # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259         # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:
        return Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()[0] != 'Z'
    except OSError:
        return True


def tree(pid):
    """the pid and every program it started, and they started (Linux: from the parent of each process in /proc). This
    finds the browsers and servers that put themselves in a group of their own, which a process group would miss"""
    kids = {}
    for d in Path('/proc').glob('[0-9]*'):
        try:
            kids.setdefault(int(d.joinpath('stat').read_text().rsplit(')', 1)[1].split()[1]), []).append(int(d.name))
        except (OSError, ValueError, IndexError):
            continue
    got, todo = [], [int(pid)]
    while todo:
        p = todo.pop()
        if p not in got:
            got.append(p)
            todo += kids.get(p, [])
    return got


def end_tree(pid, grace=3.0, leader=False):
    """end a program and all that it started, and nothing else (R1): asked first, then made to. leader: the pid started
    a group of its own (a step, run_step), so what is left in that group goes too, even when the step itself has ended"""
    if not alive(pid):
        if leader and os.name != 'nt' and pid:
            for sig in (signal.SIGTERM, signal.SIGKILL):
                try:
                    os.killpg(int(pid), sig)
                except OSError:
                    break
                time.sleep(0.3)
        return
    if os.name == 'nt':
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(pid)], capture_output=True)
        return
    pids = tree(pid) if Path('/proc').is_dir() else [int(pid)]
    try:
        group = os.getpgid(int(pid))
    except OSError:
        group = None
    group = group if group not in (None, os.getpgrp()) and group == int(pid) else None      # only a group the step leads

    def send(sig):
        for p in pids:
            try:
                os.kill(p, sig)
            except OSError:
                pass
        if group:
            try:
                os.killpg(group, sig)
            except OSError:
                pass
    send(signal.SIGTERM)
    t = time.time() + grace
    while time.time() < t and any(alive(p) for p in pids):
        time.sleep(0.1)
    if Path('/proc').is_dir():
        pids = list(dict.fromkeys(pids + [q for p in pids if alive(p) for q in tree(p)]))
    send(signal.SIGKILL)


def run_step(cmd, out, sid):
    """run one step as a group of its own, so that Stop can end it and all it starts (R1); -> (exit code, log)"""
    kw = {'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == 'nt' else {'start_new_session': True}
    logp = out / RUN_LOGS / f'{sid}.log'                # R9: the newest line is seen while the step runs
    logp.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
                         env=dict(os.environ, PYTHONUNBUFFERED='1'), **kw)
    (out / RUN_JSON).write_text(json.dumps({'pid': os.getpid(), 'step': sid, 'step_pid': p.pid, 'started': now(), 'started_ts': time.time(),
                                            'log': logp.as_posix()}), encoding='utf-8')
    parts = []
    try:
        with open(logp, 'w', encoding='utf-8') as fh:
            for line in p.stdout:
                parts.append(line)
                fh.write(line); fh.flush()
        p.wait()
        (out / RUN_JSON).write_text(json.dumps({'pid': os.getpid(), 'step': None, 'step_pid': p.pid}), encoding='utf-8')   # between steps
        return p.returncode, ''.join(parts)
    except BaseException:                  # Stop (SIGTERM), Ctrl-C: the step and its programs end too
        end_tree(p.pid)
        try:
            p.wait(10)
        except Exception:  # noqa: BLE001
            pass
        raise


def drop_half_made(stage, ctx, rec):
    """the outputs a stopped step wrote in its run are half made: take them away, so no later step uses them (R3).
    Outputs from before the run stay"""
    t0 = float((rec or {}).get('started_ts') or 0)
    gone = []
    for f in outputs_state(stage, ctx)[1]:
        try:
            if t0 and Path(f).stat().st_mtime >= t0 - 0.5:
                Path(f).unlink() if Path(f).is_file() else None
                gone.append(Path(f).name)
        except OSError:
            pass
    return gone


STOPPED_WHY = 'it was stopped before it finished; Run on makes it again'


def reconcile(job, out, ctx, recs):
    """a step still marked running whose run has ended (stopped, closed, killed from outside) is stopped (R2), and its
    half-made files go (R3). True when something changed"""
    changed = False
    for st in job['stages']:
        rec = recs.get(st['id'])
        if rec and rec.get('state') == 'running' and not alive(rec.get('pid')):
            rec.update(state='stopped', ended=now(), reason=STOPPED_WHY, dropped=drop_half_made(st, ctx, rec))
            changed = True
    if changed and not alive((read_run(out) or {}).get('pid')):
        (out / RUN_JSON).unlink(missing_ok=True)
    return changed


def live(out):
    """R9: while a run goes: its step, the seconds so far and the newest line of the step's log; None when nothing runs"""
    run = read_run(out) or {}
    if not alive(run.get('pid')) or not run.get('step'):
        return None
    line = ''
    try:
        with open(run.get('log') or '', 'rb') as f:
            f.seek(max(0, os.path.getsize(f.name) - 4000))
            lines = [x.strip() for x in f.read().decode('utf-8', 'replace').replace('\r', '\n').splitlines() if x.strip()]
            line = lines[-1][:200] if lines else ''
    except OSError:
        pass
    return {'step': run['step'], 'seconds': round(time.time() - float(run.get('started_ts') or time.time())), 'line': line}


def read_run(out):
    try:
        return json.loads((Path(out) / RUN_JSON).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def stop_run(job, out, ctx, grace=8.0):
    """end the run of this job and every program it started (R1): the run is asked to stop, so that it marks the step
    stopped itself; if it does not end in time, it and its step are ended. -> what was stopped, in words"""
    run = read_run(out) or {}
    pid, step = run.get('pid'), run.get('step_pid')
    if not alive(pid) and not alive(step):
        said = 'nothing was running'
    else:
        if os.name != 'nt' and alive(pid):
            try:
                os.kill(int(pid), signal.SIGTERM)
            except OSError:
                pass
            t = time.time() + grace
            while time.time() < t and alive(pid):
                time.sleep(0.1)
        if os.name == 'nt':                        # the run first: left alive, it would see its step end and mark it failed
            end_tree(pid)
        end_tree(step, leader=True)
        end_tree(pid)
        said = f"stopped the run at '{run.get('step') or 'a step'}'"
    recs = load_recs(out)
    if reconcile(job, out, ctx, recs):
        write_status(job, out, ctx, recs)
    (out / RUN_JSON).unlink(missing_ok=True)
    return said


def reason_of(log, rc, missing=()):
    """one sentence: why a step failed (R4), from its own words where it gave some"""
    lines = [l.strip() for l in (log or '').splitlines() if l.strip()]
    if rc == 0 and missing:
        return 'it ended without making ' + ', '.join(Path(m).name for m in missing)
    pick = None
    if any(l.startswith('Traceback') for l in lines):
        pick = lines[-1]
    for i, l in enumerate(lines):
        if pick:
            break
        if l.endswith('has problems:') and i + 1 < len(lines):
            pick = lines[i + 1]
        elif re.match(r'^(ERROR|FAILED|error|fatal)\b', l) or re.search(r'\bFAILED\b', l):
            pick = re.sub(r'^(ERROR|error|fatal)[:\s]+', '', l)
    pick = pick or (lines[-1] if lines else f'it ended with exit code {rc} and said nothing')
    return pick[:300]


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
    if state == 'running' and not rec.get('ended') and alive(rec.get('pid')):
        view_state, detail = 'running', 'started ' + str(rec.get('started', ''))
    elif state in ('running', 'stopped'):                  # R2: a run that ended, or was stopped, before the step did
        view_state, detail = 'stopped', rec.get('reason') or STOPPED_WHY
    elif state == 'failed':
        view_state, detail = 'failed', rec.get('reason') or rec.get('error') or f"exit {rec.get('exit')}"
    elif state == 'done':
        view_state, detail = ('done', '') if ok else ('drift', 'outputs missing: ' + ', '.join(missing))
        if view_state == 'done' and rec.get('started_ts', 0) < newest_input(stage, ctx) - 1.0:
            detail = 'out of date: something it is made from changed; Run on makes it again'      # R6
    elif ok and files:
        view_state, detail = 'present', 'outputs present but not recorded by this wrapper'
    else:
        view_state, detail = 'pending', ''
    return dict(id=stage['id'], tool=stage.get('tool', 'tool'), title=stage.get('title', stage['id']),
                handoff=stage.get('handoff', ''), state=view_state, detail=detail,
                wall_s=(rec or {}).get('wall_s'), exit=(rec or {}).get('exit'),
                started=(rec or {}).get('started'), ended=(rec or {}).get('ended'),
                tail=(rec or {}).get('tail') or [], review=(rec or {}).get('review'), reason=(rec or {}).get('reason'),
                out_of_date=detail.startswith('out of date'),
                outputs=[p.as_posix() for p in files], missing_outputs=missing,
                input_missing=inputs_missing(stage, ctx))


def build_status(job, out, ctx, recs):
    views = [stage_view(s, ctx, recs.get(s['id'])) for s in job['stages']]
    done = sum(1 for v in views if v['state'] in ('done', 'present'))
    failed = next((v for v in views if v['state'] in ('failed', 'drift')), None)
    current = next((v['id'] for v in views if v['state'] not in ('done', 'present')), None)
    waiting = next((v for v in views if (v.get('review') or {}).get('state') in ('waiting', 'notes', 'stale')
                    and v['state'] in ('done', 'present')), None)
    headline = waits_for(views, out, failed, waiting, current)
    return dict(format='pipeline_status.v1', name=job.get('name', 'job'), title=job.get('title', ''),
                out=out.as_posix(), updated=now(), progress=dict(done=done, total=len(views)),
                headline=headline, current=current, stages=views)


def waits_for(views, out, failed, waiting, current):
    """the top line: what the film waits for: a failure, a stop, an open note, your look, or nothing (R5)"""
    def short(t, n=90):
        t = str(t or '').strip()
        return t if len(t) <= n else t[:n - 3] + '...'
    running = next((v for v in views if v['state'] == 'running'), None)
    stopped = next((v for v in views if v['state'] == 'stopped'), None)
    looks = [v for v in views if (v.get('review') or {}).get('state') in ('waiting', 'stale') and v['state'] in ('done', 'present')]
    try:
        import review as RV
        notes = RV.open_notes(out)
    except Exception:  # noqa: BLE001
        notes = {}
    order = [v['id'] for v in views]
    noted = sorted((s for s in notes if s in order), key=order.index)
    if failed:
        return f"failed at '{failed['id']}': {short(failed['detail'])}"
    if running:
        return f"running '{running['id']}'"
    if stopped:
        return f"stopped at '{stopped['id']}' before it finished; Run on makes it again"
    if waiting and (waiting.get('review') or {}).get('pause'):
        return f"waiting for your review of '{waiting['id']}'"
    if noted:
        more = sum(len(notes[s]) for s in noted) - 1
        return f"waits for the note on '{noted[0]}': \"{short(notes[noted[0]][0]['text'], 70)}\"" + (f' and {more} more' if more else '')
    if current:
        return f"next: '{current}'"
    if looks:
        return f"waits for your look at '{looks[0]['id']}'" + (f' and {len(looks) - 1} more' if len(looks) > 1 else '')
    return 'complete: nothing waits'


def size_of(path):
    try:
        n = Path(path).stat().st_size
    except OSError:
        return ''
    return f'{n / 1e6:.1f} MB' if n >= 1e6 else f'{n / 1e3:.0f} kB'


REVIEW_COLORS = {'approved': '#2ec46b', 'waiting': '#3fb8ff', 'notes': '#ffb020', 'stale': '#c792ea'}
COLORS = {'done': '#2ec46b', 'present': '#2ec46b', 'running': '#3fb8ff', 'failed': '#ff5d5d',
          'drift': '#ffb020', 'pending': '#6b7280', 'stopped': '#ffb020'}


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
        rv = s.get('review') or {}
        if rv:
            rc = REVIEW_COLORS.get(rv.get('state'), '#888')
            thumb = (f'<a href="review/{s["id"]}/sheet.jpg"><img class="thumb" src="review/{s["id"]}/sheet.jpg" loading="lazy"></a>'
                     if rv.get('sheet') else '')
            files_html += (f'<div class="review"><span class="chip" style="background:{rc}">review: {html.escape(rv.get("state", ""))}</span>'
                           f' <a href="review/index.html#{s["id"]}">open the review</a>'
                           + (f' <span class="dim">{rv["open_notes"]} open notes</span>' if rv.get('open_notes') else '')
                           + f'{thumb}</div>')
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
           '.review{margin-top:7px;font-size:13px}.review a{color:#7ec8ff}img.thumb{display:block;max-width:420px;margin-top:6px;border-radius:5px}'
           'footer{padding:16px 28px;color:#68788a;font-size:12px}')
    return (
        f'<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(st["name"])} - video-lab pipeline</title>'
        f'{refresh}<style>:root{{color-scheme:dark}}{css}</style></head><body>'
        f'<header><h1>{html.escape(st["title"] or st["name"])}</h1>'
        f'<div class="sub">job <b>{html.escape(st["name"])}</b> &middot; output <code>{html.escape(st["out"])}</code></div>'
        f'<div class="bar"><i></i></div><div class="meta"><span>{st["progress"]["done"]} / {st["progress"]["total"]} stages done</span>'
        f'<span>{html.escape(st["headline"])}</span><span>updated {html.escape(st["updated"])}</span>'
        + ('<span><a style="color:#7ec8ff" href="review/index.html">review page</a></span>' if any(x.get('review') for x in st['stages']) else '')
        + '</div></header>'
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
        rv = (s.get('review') or {}).get('state')
        rv = f"  review: {rv}" if rv else ''
        print(f"  {i:>2}. {s['state']:<8} {s['id']:<10} {s['tool']:<10} {s['title']:<48} {wall}{extra}{rv}")
    print()


PAUSED = 3   # exit code: stopped for a review
NO_SETUP = 4  # exit code: the computer lacks something a stage needs (nothing ran)


def reviewable(stage, ctx):
    """A stage gets a stop unless it says "review": false or leaves nothing to look at."""
    if stage.get('review') is False:
        return False
    return bool(review_files(stage, ctx))


def review_files(stage, ctx):
    files = outputs_state(stage, ctx)[1]
    for pat in stage.get('review_files', []):
        files += match_files(expand(pat, ctx))
    seen, res = set(), []
    for f in files:
        if f.as_posix() not in seen and f.is_file():
            seen.add(f.as_posix()); res.append(f)
    return res


def make_sheet(stage, ctx, out, recs, pause=False):
    """Build the contact sheet of one stage and mark it waiting for review."""
    import review as RV
    rec = recs.setdefault(stage['id'], {})
    summ = RV.build_sheet(stage['id'], stage.get('title', stage['id']), review_files(stage, ctx),
                          out / 'review' / stage['id'], tail=rec.get('tail'), wall_s=rec.get('wall_s'))
    old = rec.get('review') or {}
    n_open = len(RV.open_notes(out).get(stage['id'], []))
    rec['review'] = dict(state='notes' if n_open else 'waiting', sheet=f"review/{stage['id']}/sheet.jpg", built=now(),
                         changed=summ['changed'][:12], open_notes=n_open, tried=old.get('tried', []), pause=pause)
    return rec['review']


def refresh_review_meta(job, out, recs):
    """Keep open-note counts on the board in step with notes.md (which may have been edited by hand)."""
    try:
        import review as RV
    except ImportError:
        return {}
    notes = RV.read_notes(out)
    for s in job['stages']:
        rv = (recs.get(s['id']) or {}).get('review')
        if rv is not None:
            rv['open_notes'] = sum(1 for n in notes.get(s['id'], []) if not n['done'])
            if rv['open_notes'] and rv.get('state') == 'approved':
                rv['state'] = 'notes'
    return notes


def write_review_page(job, job_path, out, ctx, recs):
    import review as RV
    notes = refresh_review_meta(job, out, recs)
    st = write_status(job, out, ctx, recs)
    return RV.review_page(st, out, job_path, notes)


def pause_message(stage, out, job_path, rv):
    print(f"\nREVIEW STOP after '{stage['id']}': look at {out / 'review' / stage['id'] / 'sheet.jpg'}")
    for c in rv.get('changed', [])[:6]:
        print('   changed: ' + c)
    if rv.get('open_notes'):
        print(f"   {rv['open_notes']} open fix notes on this stage (review/notes.md)")
    jp = Path(job_path).as_posix()
    print(f'   accept it:  python -I tools/pipeline.py approve "{jp}" {stage["id"]}   then run --review stop again')
    print(f'   or note it: python -I tools/pipeline.py note "{jp}" {stage["id"]} "what to fix"   then fix')
    print(f"   review page: {out / 'review' / 'index.html'}")


def run_job(job, out, ctx, a, job_path=None):
    recs = load_recs(out)
    reconcile(job, out, ctx, recs)             # a run that was stopped or killed: its steps are stopped, not running (R2)
    if os.name != 'nt':                        # Stop (pipeline.py stop, the desk) asks with SIGTERM: the step is marked stopped
        def ask_stop(*_):
            raise Stopped()
        signal.signal(signal.SIGTERM, ask_stop)
    try:
        return _run_job(job, out, ctx, a, job_path, recs)
    except (Stopped, KeyboardInterrupt):
        for st in job['stages']:
            rec = recs.get(st['id'])
            if rec and rec.get('state') == 'running':
                rec.update(state='stopped', ended=now(), reason=STOPPED_WHY, dropped=drop_half_made(st, ctx, rec))
                print(f"{st['id']}: STOPPED" + (f" (half-made files taken away: {', '.join(rec['dropped'])})" if rec['dropped'] else ''), flush=True)
        write_status(job, out, ctx, recs)
        return 130
    finally:
        (out / RUN_JSON).unlink(missing_ok=True)


def _run_job(job, out, ctx, a, job_path, recs):
    stages = job['stages']
    only = set(a.only.split(',')) if a.only else None
    force_ids = set(getattr(a, 'force_ids', None) or []) | set(getattr(a, 'redo', None) or [])
    force_ids |= {sid for sid, r in recs.items() if ((r or {}).get('review') or {}).get('rerun')}   # left by fix
    mode = getattr(a, 'review', None)
    started_from = False
    selected_failed = False
    ran = []
    if mode:
        refresh_review_meta(job, out, recs)
    for i, st in enumerate(stages, 1):
        sid = st['id']
        if a.start_from:
            started_from = started_from or sid == a.start_from
            if not started_from:
                continue
        if only and sid not in only:
            continue
        rec = recs.get(sid, {})
        rv = rec.get('review') or {}
        # a stop that has not been answered holds the job here
        if mode == 'stop' and rv.get('state') in ('waiting', 'stale', 'notes') and rec.get('state') == 'done' \
                and sid not in force_ids:
            if rv.get('state') == 'notes':
                import review as RV
                untried = [n for n in RV.open_notes(out).get(sid, []) if n['text'] not in rv.get('tried', [])]
                if not untried:
                    rv['state'] = 'waiting'
                else:
                    print(f"[{i}/{len(stages)}] {sid}: has {len(untried)} open fix notes - make the fixes, then: pipeline.py fix")
                    write_review_page(job, job_path, out, ctx, recs)
                    return PAUSED
            if rv.get('state') == 'stale':
                rv = make_sheet(st, ctx, out, recs, pause=True)
            rv['pause'] = True
            write_review_page(job, job_path, out, ctx, recs)
            pause_message(st, out, job_path, rv)
            return PAUSED
        # handoff check: inputs must exist before anything runs
        miss = inputs_missing(st, ctx)
        if miss:
            recs[sid] = dict(state='failed', error='handoff missing: ' + ', '.join(miss), ended=now(), review=rec.get('review'))
            print(f'[{i}/{len(stages)}] {sid}: FAILED - handoff missing: {", ".join(miss)}')
            write_status(job, out, ctx, recs)
            selected_failed = True
            if not a.keep_going:
                break
            continue
        ok, files, missing = outputs_state(st, ctx)
        newest_in = newest_input(st, ctx)
        draft = bool(getattr(a, 'draft', False)) and bool(st.get('draft_args'))
        up_to_date = (ok and rec.get('state') == 'done' and rec.get('exit') == 0
                      and rec.get('started_ts', 0) >= newest_in - 1.0
                      and not (rec.get('draft') and not draft))      # a draft is redone for the real thing
        if up_to_date and not a.force and sid not in force_ids:
            print(f'[{i}/{len(stages)}] {sid}: skipped (outputs up to date)')
            if mode == 'stop' and rv.get('state') != 'approved':
                if not reviewable(st, ctx):
                    rec['review'] = dict(state='approved', auto=True, built=now())
                    continue
                if not (out / 'review' / sid / 'sheet.jpg').exists() or not rv:
                    rv = make_sheet(st, ctx, out, recs, pause=True)
                rv['pause'] = True
                write_review_page(job, job_path, out, ctx, recs)
                pause_message(st, out, job_path, rv)
                return PAUSED
            continue
        cmd = [expand(c, ctx) for c in st['cmd'] + (st.get('draft_args', []) if draft else [])]
        old_review = rec.get('review')
        recs[sid] = dict(state='running', started=now(), started_ts=time.time(), pid=os.getpid())
        if old_review:
            recs[sid]['review'] = old_review
        write_status(job, out, ctx, recs)
        print(f'[{i}/{len(stages)}] {sid}: running ({st.get("tool", "tool")}) ...', flush=True)
        t0 = time.time()
        try:
            rc, log = run_step(cmd, out, sid)
        except (Stopped, KeyboardInterrupt):
            raise
        except Exception as e:  # noqa: BLE001
            rc, log = 99, 'ERROR: ' + str(e)
        wall = round(time.time() - t0, 1)
        ok2, files, missing = outputs_state(st, ctx)
        tail = [l for l in log.strip().splitlines() if l.strip()][-8:]
        if rc == 0 and ok2:
            recs[sid] = dict(state='done', exit=0, wall_s=wall, started=recs[sid]['started'], started_ts=recs[sid]['started_ts'],
                             ended=now(), tail=tail[-4:], **({'draft': True} if draft else {}))
            if old_review:   # the stage changed after a review: it needs a new look
                recs[sid]['review'] = dict(old_review, state='stale', pause=False)
                recs[sid]['review'].pop('rerun', None)
            ran.append(sid)
            print(f'[{i}/{len(stages)}] {sid}: done in {wall}s  ({len(files)} outputs)' + ('  DRAFT' if draft else ''))
            learned(job, ctx, out, sid, draft, recs)
            if mode == 'stop':
                if reviewable(st, ctx):
                    rv = make_sheet(st, ctx, out, recs, pause=True)
                    write_review_page(job, job_path, out, ctx, recs)
                    pause_message(st, out, job_path, rv)
                    return PAUSED
                recs[sid]['review'] = dict(state='approved', auto=True, built=now())
        else:
            err = (f'exit {rc}' if rc != 0 else 'expected outputs missing: ' + ', '.join(missing))
            recs[sid] = dict(state='failed', exit=rc, wall_s=wall, error=err, started=recs[sid]['started'],
                             started_ts=recs[sid]['started_ts'], ended=now(), tail=tail, review=old_review,
                             reason=reason_of(log, rc, missing))
            print(f'[{i}/{len(stages)}] {sid}: FAILED ({err}) after {wall}s: {recs[sid]["reason"]}')
            for l in tail[-6:]:
                print('      ' + l[:200])
            write_status(job, out, ctx, recs)
            selected_failed = True
            if not a.keep_going:
                break
        write_status(job, out, ctx, recs)
    if mode == 'end':
        n = 0
        for st in stages:
            rec = recs.get(st['id'], {})
            if rec.get('state') != 'done' or (rec.get('review') or {}).get('state') == 'approved':
                continue
            if not reviewable(st, ctx):
                rec['review'] = dict(state='approved', auto=True, built=now())
                continue
            if st['id'] in ran or (rec.get('review') or {}).get('state') != 'waiting' \
                    or not (out / 'review' / st['id'] / 'sheet.jpg').exists():
                make_sheet(st, ctx, out, recs)
                n += 1
        page = write_review_page(job, job_path, out, ctx, recs)
        print(f'\nREVIEW: {n} contact sheets built. Look at {page}')
        print('  add fix notes with pipeline.py note (or edit review/notes.md), then: pipeline.py fix; '
              'accept stages with pipeline.py approve --all')
    stt = write_status(job, out, ctx, recs)
    print_table(stt)
    print(f"board: {out / STATUS_HTML}")
    drafted = [s['id'] for s in stages if (recs.get(s['id']) or {}).get('draft')]
    if drafted:
        print(f"DRAFT: {', '.join(drafted)} made in draft (the colour grade skipped). Run again without --draft for the final look.")
    all_done = stt['progress']['done'] == stt['progress']['total']
    if only:                                  # R11: --only asks about the chosen steps, not the whole film
        stale = [v['id'] for v in stt['stages'] if v.get('out_of_date') and v['id'] not in only]
        if stale:
            print('now out of date (Run on makes them again): ' + ', '.join(stale))
        chosen = [recs.get(s, {}).get('state') == 'done' for s in only if s in stage_ids(job)]
        return 0 if chosen and all(chosen) and not selected_failed else 1
    return 0 if (all_done and not selected_failed) else 1


def learned(job, ctx, out, sid, draft=False, recs=None):
    """spec/learning T1, T2: after each step, the film's choices that have no line yet go into decisions.jsonl; a delivered
    film (not a draft) keeps its open lines, and its verify step is a passed check (T4). Only when recording is switched on;
    it never stops the run"""
    try:
        import learn as LR
        if not LR.enabled():
            return
        LR.note_film(ctx['here'], out, job)
        if sid in ('deliver', 'verify') and not draft and ((recs or {}).get('deliver') or {}).get('state') == 'done':
            d = json.loads((Path(ctx['here']) / 'script.json').read_text(encoding='utf-8'))
            LR.keep_all(LR.film_id(d, job))
            if sid == 'verify':                  # T4: a film that passed its checks counts as quality data without a mark
                LR.checked(LR.film_id(d, job), 'verify')
    except Exception as e:  # noqa: BLE001
        print(f'LEARN could not record this step\'s choices: {e}')


def stage_ids(job):
    return [s['id'] for s in job['stages']]


def review_cmd(job, job_path, out, ctx, a):
    recs = load_recs(out)
    n = 0
    for st in job['stages']:
        if a.stage and st['id'] != a.stage:
            continue
        rec = recs.get(st['id'], {})
        if rec.get('state') == 'done' or (not rec and outputs_state(st, ctx)[0]):
            if reviewable(st, ctx):
                keep = (rec.get('review') or {}).get('state') == 'approved' and not a.stage
                if keep and (out / 'review' / st['id'] / 'sheet.jpg').exists():
                    continue
                state_before = (rec.get('review') or {}).get('state')
                rv = make_sheet(st, ctx, out, recs)
                if state_before == 'approved' and not rv.get('changed'):
                    rv['state'] = 'approved'
                n += 1
                print(f"  sheet: {st['id']}  ({rv['state']})")
    page = write_review_page(job, job_path, out, ctx, recs)
    print(f'{n} sheets built. Review page: {page}')
    return 0


def approve_cmd(job, job_path, out, ctx, a):
    import review as RV
    recs = load_recs(out)
    ids = stage_ids(job)
    if a.all:
        targets = [s for s in ids if (recs.get(s) or {}).get('state') == 'done']
    elif a.stage:
        if a.stage not in ids:
            print(f'no stage {a.stage!r} in this job'); return 2
        targets = [a.stage]
    else:
        targets = [s for s in ids if ((recs.get(s) or {}).get('review') or {}).get('state') in ('waiting', 'stale', 'notes')][:1]
        if not targets:
            print('nothing is waiting for review'); return 0
    notes = RV.read_notes(out)
    ticked = 0
    for sid in targets:
        rec = recs.setdefault(sid, {})
        rv = rec.get('review') or {}
        rec['review'] = dict(rv, state='approved', approved=now(), pause=False, open_notes=0)
        for n in notes.get(sid, []):
            if not n['done']:
                n['done'] = True; ticked += 1
        print(f'  approved: {sid}')
    if ticked:
        RV.write_notes(out, notes, job.get('name', 'job'), ids)
        print(f'  ticked {ticked} open notes on the approved stages')
    write_review_page(job, job_path, out, ctx, recs)
    return 0


def unapprove_cmd(job, job_path, out, ctx, a):
    """R8: take an approval back: the stage waits for a look again"""
    if a.stage not in stage_ids(job):
        print(f'no stage {a.stage!r} in this job'); return 2
    recs = load_recs(out)
    rv = (recs.get(a.stage) or {}).get('review') or {}
    if rv.get('state') != 'approved':
        print(f'{a.stage} is not approved'); return 0
    recs[a.stage]['review'] = dict({k: v for k, v in rv.items() if k not in ('approved', 'auto')}, state='waiting', pause=False, taken_back=now())
    write_review_page(job, job_path, out, ctx, recs)
    print(f'  taken back: {a.stage} waits for your look again')
    return 0


def note_cmd(job, job_path, out, ctx, a):
    import review as RV
    if a.stage not in stage_ids(job):
        print(f'no stage {a.stage!r} in this job (stages: {", ".join(stage_ids(job))})'); return 2
    text = ' '.join(a.text).strip().replace('\n', ' ')
    if not text:
        print('the note is empty'); return 2
    notes = RV.read_notes(out)
    notes.setdefault(a.stage, []).append({'done': False, 'text': text})
    p = RV.write_notes(out, notes, job.get('name', 'job'), stage_ids(job))
    recs = load_recs(out)
    rec = recs.setdefault(a.stage, {})
    rec['review'] = dict(rec.get('review') or {}, state='notes', pause=False)
    write_review_page(job, job_path, out, ctx, recs)
    print(f'  noted on {a.stage}: {text}\n  notes file: {p}')
    return 0


def notes_cmd(job, job_path, out, ctx, a):
    import review as RV
    recs = load_recs(out)
    notes = RV.open_notes(out)
    by_id = {s['id']: s for s in job['stages']}
    rows = []
    for sid in stage_ids(job):
        for n in notes.get(sid, []):
            st = by_id[sid]
            tried = n['text'] in (((recs.get(sid) or {}).get('review') or {}).get('tried') or [])
            rows.append(dict(stage=sid, title=st.get('title', sid), tool=st.get('tool'), note=n['text'], tried=tried,
                             sheet=(out / 'review' / sid / 'sheet.jpg').as_posix(),
                             inputs=[expand(x, ctx) for x in st.get('inputs', [])],
                             outputs=[expand(x, ctx) for x in st.get('outputs', [])]))
    if a.json:
        print(json.dumps({'format': 'review_notes.v1', 'job': job.get('name'), 'notes_file': RV.notes_path(out).as_posix(),
                          'open': rows}, indent=1))
    else:
        if not rows:
            print('no open fix notes')
        for i, r in enumerate(rows, 1):
            print(f"  {i}. [{r['stage']}] {r['note']}" + ('   (already re-run once)' if r['tried'] else ''))
    return 0


def resolve_cmd(job, job_path, out, ctx, a):
    import review as RV
    notes = RV.read_notes(out)
    ns = notes.get(a.stage, [])
    open_ix = [i for i, n in enumerate(ns) if not n['done']]
    if not open_ix:
        print(f'no open notes on {a.stage}'); return 0
    if a.all:
        pick = open_ix
    else:
        k = int(a.n or 1)
        if not 1 <= k <= len(open_ix):
            print(f'{a.stage} has {len(open_ix)} open notes'); return 2
        pick = [open_ix[k - 1]]
    for i in pick:
        ns[i]['done'] = True
        print(f'  ticked: {ns[i]["text"]}')
    RV.write_notes(out, notes, job.get('name', 'job'), stage_ids(job))
    recs = load_recs(out)
    rv = (recs.get(a.stage) or {}).get('review')
    if rv and not any(not n['done'] for n in ns) and rv.get('state') == 'notes':
        rv['state'] = 'waiting'
    write_review_page(job, job_path, out, ctx, recs)
    return 0


def fix_cmd(job, job_path, out, ctx, a):
    """Re-run from the first stage that has open notes not yet tried. Those stages are forced; later stages
    re-run when their inputs changed (the usual resume rule). Then the sheets are rebuilt for a new look."""
    import review as RV
    recs = load_recs(out)
    notes = RV.open_notes(out)
    todo = []
    for sid in stage_ids(job):
        if getattr(a, 'stage', None) and sid != a.stage:
            continue
        rv = (recs.get(sid) or {}).get('review') or {}
        untried = [n['text'] for n in notes.get(sid, []) if a.again or n['text'] not in rv.get('tried', [])]
        if untried:
            todo.append((sid, untried))
    if not todo:
        print('nothing to fix: no open notes that have not been tried (add --again to re-run them anyway)')
        return 0
    print('fixing: ' + ', '.join(f'{s} ({len(n)} notes)' for s, n in todo))
    for sid, texts in todo:
        rec = recs.setdefault(sid, {})
        rv = rec.setdefault('review', {})
        rv['tried'] = sorted(set(rv.get('tried', [])) | set(texts))
        rv['state'], rv['pause'], rv['rerun'] = 'waiting', False, True
    write_status(job, out, ctx, recs)
    a.start_from, a.force_ids, a.only, a.force = todo[0][0], [s for s, _ in todo], None, False
    a.review = a.review or 'end'
    return run_job(job, out, ctx, a, job_path)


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


def setup_ok(job, a):
    """R7: before the first stage, check that the computer has what the stages about to run need (tools/setup_check.py).
    Returns 0 to go on, or NO_SETUP after printing what is missing and the next step for each."""
    import setup_check
    stages = job['stages']
    if a.start_from and a.start_from in stage_ids(job):
        stages = stages[stage_ids(job).index(a.start_from):]
    if a.only:
        stages = [st for st in stages if st['id'] in a.only.split(',')]
    ok, text = setup_check.check_job(dict(job, stages=stages))
    if ok:
        return 0
    print(text)
    return NO_SETUP


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('run'); p.add_argument('job')
    p.add_argument('--from', dest='start_from', default=None); p.add_argument('--only', default=None)
    p.add_argument('--force', action='store_true'); p.add_argument('--keep-going', dest='keep_going', action='store_true')
    p.add_argument('--redo', action='append', default=[], help='make this step again even when it is up to date (may be given more than once)')
    p.add_argument('--draft', action='store_true', help='quick run: stages with draft_args (the grade) skip their slow part')
    p.add_argument('--review', choices=['stop', 'end'], default=None,
                   help='stop: pause after each stage with its contact sheet; end: run through, then build every sheet')
    p = sub.add_parser('status'); p.add_argument('job'); p.add_argument('--no-write', dest='no_write', action='store_true')
    p = sub.add_parser('check'); p.add_argument('job')
    p = sub.add_parser('stop', help='end the run of this job and every program it started'); p.add_argument('job')
    p = sub.add_parser('review'); p.add_argument('job'); p.add_argument('--stage', default=None)
    p = sub.add_parser('approve'); p.add_argument('job'); p.add_argument('stage', nargs='?'); p.add_argument('--all', action='store_true')
    p = sub.add_parser('note'); p.add_argument('job'); p.add_argument('stage'); p.add_argument('text', nargs='+')
    p = sub.add_parser('unapprove'); p.add_argument('job'); p.add_argument('stage')
    p = sub.add_parser('notes'); p.add_argument('job'); p.add_argument('--json', action='store_true')
    p = sub.add_parser('resolve'); p.add_argument('job'); p.add_argument('stage'); p.add_argument('n', nargs='?')
    p.add_argument('--all', action='store_true')
    p = sub.add_parser('desk', help='open the review desk window (tools/review_desk.py)'); p.add_argument('job')
    p.add_argument('--port', default='8770'); p.add_argument('--no-window', dest='no_window', action='store_true')
    p = sub.add_parser('fix'); p.add_argument('job'); p.add_argument('--review', choices=['stop', 'end'], default=None)
    p.add_argument('--keep-going', dest='keep_going', action='store_true'); p.add_argument('--again', action='store_true')
    p.add_argument('--stage', default=None, help='only the notes of this stage')
    a = ap.parse_args()
    if a.cmd == 'desk':
        import review_desk
        return review_desk.main([a.job, '--port', str(a.port)] + (['--no-window'] if a.no_window else []))
    job, job_path, out, ctx = load_job(a.job)
    if a.cmd == 'run':
        code = setup_ok(job, a)
        return code if code else run_job(job, out, ctx, a, job_path)
    if a.cmd == 'status':
        st = build_status(job, out, ctx, load_recs(out))
        if not a.no_write:
            write_status(job, out, ctx, load_recs(out))
        print_table(st)
        print(f"board: {out / STATUS_HTML}")
        return 0
    if a.cmd == 'check':
        return check_job(job, out, ctx)
    if a.cmd == 'stop':
        print(stop_run(job, out, ctx))
        return 0
    return {'review': review_cmd, 'approve': approve_cmd, 'unapprove': unapprove_cmd, 'note': note_cmd, 'notes': notes_cmd,
            'resolve': resolve_cmd, 'fix': fix_cmd}[a.cmd](job, job_path, out, ctx, a)


if __name__ == '__main__':
    sys.exit(main())


