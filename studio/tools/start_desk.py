"""Start video-lab without a command line (R3): what `Start video-lab.cmd` (Windows) and `start-video-lab.sh` (Linux, macOS)
in the main folder run when they are double-clicked.

    python -I studio/tools/start_desk.py [PROJECT_FOLDER] [--no-window]

It opens the review desk in the browser on the last project you worked on, or, the first time, on a new project
"my_first_video" (made with `script3d.py new`, so it runs before any picture exists). When something the project's steps need
is missing from the computer (tools/setup_check.py), the desk opens on its Set up page, which says what to get. "New video" is
the first entry on every page of the desk.

The last project is kept in a small file: VIDEO_LAB_HOME/last_project (default ~/.video-lab). New projects go into
VIDEO_LAB_PROJECTS (default ~/video-lab-projects, outside the repo; before batch 93 it was studio/projects).

desk-projects P1: list_projects() is what the desk's first page shows: every folder with a job.json under studio/projects
and under VIDEO_LAB_PROJECTS, with title, a picture, date, length and state, a broken one with its reason. It only reads.
desk-projects P4 to P8, on the Projects page and by command:
    python -I studio/tools/start_desk.py --list
    python -I studio/tools/start_desk.py --copy FOLDER [--title "New title"]      a copy with its own id and out folder
    python -I studio/tools/start_desk.py --rename FOLDER "New title"               the name and the folder; the id stays
    python -I studio/tools/start_desk.py --put-away FOLDER                         into VIDEO_LAB_PROJECTS/put_away
    python -I studio/tools/start_desk.py --bring-back NAME
    python -I studio/tools/start_desk.py --free FOLDER                             only files a run can make again
An example (a project that git keeps in studio/projects) opens as a copy in VIDEO_LAB_PROJECTS; it is never renamed,
put away or freed in place. Nothing here deletes a project.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))


def home():
    return Path(os.environ.get('VIDEO_LAB_HOME') or Path.home() / '.video-lab')


def projects():
    """the user's project folder. Outside the repo (desk-projects P8), so that new films and copies of examples leave git
    status clean; the projects that are in studio/projects still show on the Projects page"""
    return Path(os.environ.get('VIDEO_LAB_PROJECTS') or Path.home() / 'video-lab-projects')


def remember(job):
    """keep the project whose job.json this is as the one to open next time"""
    home().mkdir(parents=True, exist_ok=True)
    (home() / 'last_project').write_text(str(Path(job).resolve().parent) + '\n', encoding='utf-8')


def last():
    f = home() / 'last_project'
    if f.exists():
        p = Path(f.read_text(encoding='utf-8').strip())
        if (p / 'job.json').exists():
            return p
    return None


def slug(title):
    s = re.sub(r'[^a-z0-9]+', '_', title.lower()).strip('_')
    return s or 'video'


def new_project(title, folder=None, seed=None):
    """a new project folder that runs (script.json, look.json, job.json), from a story outline when seed names one
    (templates/story_seeds.json); a name that is taken gets _2, _3 ..."""
    base = Path(folder) if folder else projects() / slug(title)
    p, n = base, 2
    while (p / 'job.json').exists() and folder is None:
        p, n = base.with_name(f'{base.name}_{n}'), n + 1
    p.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([sys.executable, '-I', str(HERE / 'script3d.py'), 'new', str(p), '--title', title] + (['--seed', seed] if seed else []),
                       cwd=STUDIO, capture_output=True, text=True, timeout=300)
    if r.returncode != 0 or not (p / 'job.json').exists():
        raise RuntimeError(f'could not make the project {p}: {(r.stdout + r.stderr)[-400:]}')
    return p


# ---------------------------------------------------------------- desk-projects P1: every project, on the first page
PICTURE = ('.png', '.jpg', '.jpeg', '.webp')


def project_folders():
    """every folder with a job.json directly under studio/projects and under the user's project folder, each once"""
    seen, found = set(), []
    for root in (STUDIO / 'projects', projects()):
        try:
            kids = sorted(Path(root).iterdir(), key=lambda p: p.name.lower())
        except OSError:
            continue
        for d in kids:
            try:
                key = d.resolve()
                ok = d.is_dir() and (d / 'job.json').is_file()
            except OSError:
                continue
            if ok and key not in seen:
                seen.add(key)
                found.append(key)
    return found


def _when(ts):
    import time
    return time.strftime('%Y-%m-%d %H:%M', time.localtime(ts)) if ts else ''


def _picture(out, here, name):
    """a picture of the film: its thumbnail, the finished film's contact sheet, the newest step's sheet, or the first
    picture of the project folder"""
    for p in (out / 'thumbnail.jpg', out / 'thumbnail.png', out / f'{name}_sheet.jpg'):
        if p.is_file():
            return p
    sheets = sorted((out / 'review').glob('*/sheet.jpg'), key=lambda p: p.stat().st_mtime, reverse=True) if (out / 'review').is_dir() else []
    if sheets:
        return sheets[0]
    if (here / 'pictures').is_dir():
        pics = sorted(p for p in (here / 'pictures').rglob('*') if p.suffix.lower() in PICTURE and p.is_file())
        if pics:
            return pics[0]
    return None


def _seconds(out, name, script):
    """the length: the finished film's, or the script's reckoned from its words (as the check does). -> (seconds, how)"""
    man = out / f'{name}.manifest.json'
    try:
        for o in json.loads(man.read_text(encoding='utf-8')).get('outputs', []):
            s = (o.get('probe') or {}).get('duration_s')
            if s:
                return round(float(s), 1), 'film'
    except (OSError, ValueError, AttributeError):
        pass
    if isinstance(script, dict) and isinstance(script.get('scenes'), list) and script['scenes']:
        import script_check as SC
        try:
            return round(sum(SC.scene_seconds(script, i) for i in range(len(script['scenes'])))), 'words'
        except Exception:  # noqa: BLE001  - a script the check cannot reckon has no length yet
            return None, ''
    return None, ''


def project_card(folder, running=()):
    """what the Projects page shows of one folder: title, picture, date, length, state; a broken one with its reason.
    Reads only: no out folder is made (pipeline.load_job would make one)."""
    import pipeline as PL
    here = Path(folder).resolve()
    job_path = here / 'job.json'
    card = {'folder': here.as_posix(), 'job': job_path.as_posix(), 'name': here.name, 'title': here.name, 'picture': None,
            'date': '', 'seconds': None, 'length_from': '', 'state': '', 'running': False, 'broken': ''}
    try:
        job = json.loads(job_path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        card['broken'] = f'job.json cannot be read: {e}'
        return card
    if not isinstance(job, dict) or not isinstance(job.get('stages'), list) or not job['stages']:
        card['broken'] = 'job.json has no steps ("stages")'
        return card
    if not isinstance(job.get('out'), str):
        card['broken'] = 'job.json does not say where the film goes ("out")'
        return card
    script, sp = None, here / 'script.json'
    if sp.exists():
        try:
            script = json.loads(sp.read_text(encoding='utf-8'))
        except (OSError, ValueError) as e:
            card['broken'] = f'script.json cannot be read: {e}'
    card['title'] = job.get('title') or (script or {}).get('title') or here.name
    name = job.get('name') or here.name
    ctx = {'py': sys.executable.replace('\\', '/'), 'studio': STUDIO.as_posix(), 'here': here.as_posix()}
    try:
        out = Path(PL.expand(job['out'], ctx))
        ctx['out'] = out.as_posix()
    except Exception as e:  # noqa: BLE001
        card['broken'] = card['broken'] or f'the out folder cannot be worked out: {e}'
        return card
    card['out'] = out.as_posix()
    times = [p.stat().st_mtime for p in (job_path, sp, out / PL.STATUS_JSON) if p.exists()]
    card['date'] = _when(max(times) if times else 0)
    pic = _picture(out, here, name)
    card['picture'] = pic.as_posix() if pic else None
    card['seconds'], card['length_from'] = _seconds(out, name, script)
    card['running'] = job_path.as_posix() in running or PL.alive((PL.read_run(out) or {}).get('pid'))
    card['example'] = here in examples()
    card['bytes'] = du(here) + (0 if here in out.parents or out == here else du(out))
    card['free_bytes'] = sum(f.stat().st_size for f in remakeable(job, here, out, ctx))
    if (out / PL.STATUS_JSON).exists():
        try:
            card['state'] = PL.build_status(job, out, ctx, PL.load_recs(out))['headline']
        except Exception as e:  # noqa: BLE001
            card['state'] = f'the state cannot be read: {e}'
    else:
        card['state'] = 'not run yet'
    return card


def list_projects(running=()):
    """desk-projects P1: every project, newest first, broken ones too"""
    cards = [project_card(f, running) for f in project_folders()]
    return sorted(cards, key=lambda c: c['date'], reverse=True)


# ---------------------------------------------------------------- desk-projects P4 to P8
PUT_AWAY = 'put_away'


_EXAMPLES = [0.0, set()]


def examples():
    """the examples that came with video-lab: the folders under studio/projects whose job.json git keeps (P8); asked of
    git at most once a minute"""
    import time
    if time.time() - _EXAMPLES[0] > 60:
        _EXAMPLES[:] = [time.time(), _examples()]
    return _EXAMPLES[1]


def _examples():
    r = None
    try:
        r = subprocess.run(['git', '-C', str(STUDIO), 'ls-files', '-z', '--', 'projects'], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        pass
    if r is None or r.returncode != 0:          # no git: every folder of studio/projects counts as an example (opens as a copy)
        return {p.resolve() for p in (STUDIO / 'projects').glob('*/job.json')}
    got = set()
    for f in r.stdout.split('\0'):
        parts = Path(f).parts
        if len(parts) == 3 and parts[0] == 'projects' and parts[2] == 'job.json':
            got.add((STUDIO / parts[0] / parts[1]).resolve())
    return got


def du(folder):
    """bytes in a folder (links not followed), 0 when it is not there"""
    total = 0
    for root, dirs, files in os.walk(folder):
        for f in files:
            try:
                total += os.lstat(os.path.join(root, f)).st_size
            except OSError:
                pass
    return total


EDIT_KINDS = ('.mlt', '.otio', '.fcproj', '.kdenlive', '.ecproj', '.blend', '.xcf', '.kra', '.ora', '.psd', '.aup3', '.svg')


def remakeable(job, here, out, ctx):
    """P7: the files a run makes again: what each step says it makes (its outputs), the steps' work folder and their logs,
    in the out folder only. Never the project folder, the review folder (notes, sheets, the desk's record), the thumbnail
    designs, an editor's project, or a file that the desk opened for an edit"""
    import pipeline as PL
    here, out = Path(here).resolve(), Path(out).resolve()
    if not out.is_dir() or out == here or out in here.parents:
        return []
    keep = set()
    try:
        keep = {Path(f).resolve() for f in json.loads((out / 'review' / 'desk.json').read_text(encoding='utf-8')).get('edits', {})}
    except (OSError, ValueError, AttributeError):
        pass
    found = set()
    for st in job.get('stages', []):
        for o in st.get('outputs', []):
            try:
                found.update(PL.match_files(PL.expand(o, ctx)))
            except Exception:  # noqa: BLE001
                pass
    for d in ('work', PL.RUN_LOGS):
        if (out / d).is_dir():
            found.update(p for p in (out / d).rglob('*'))
    files = []
    for p in found:
        try:
            p = Path(p).resolve()
        except OSError:
            continue
        if not p.is_file() or out not in p.parents or here in p.parents or p in keep:
            continue
        rel = p.relative_to(out).parts
        if rel[0] in ('review', 'thumbnails') or p.suffix.lower() in EDIT_KINDS or p.name in (PL.STATUS_JSON, PL.STATUS_HTML, PL.RUN_JSON):
            continue
        files.append(p)
    return sorted(files)


def _job(folder):
    import pipeline as PL
    here = Path(folder).resolve()
    job = json.loads((here / 'job.json').read_text(encoding='utf-8'))
    ctx = {'py': sys.executable.replace('\\', '/'), 'studio': STUDIO.as_posix(), 'here': here.as_posix()}
    out = Path(PL.expand(job['out'], ctx))
    ctx['out'] = out.as_posix()
    return here, job, out, ctx


def _busy(here, out):
    import pipeline as PL
    if PL.alive((PL.read_run(out) or {}).get('pid')):
        raise ValueError(f'a run is going in {here.name}: stop it first (Stop on the Projects page)')


def _mine(folder, what):
    here = Path(folder).resolve()
    if not (here / 'job.json').is_file():
        raise ValueError(f'{folder} is not a project (it has no job.json)')
    if here in examples():
        raise ValueError(f'{here.name} is an example that came with video-lab, so it is not {what} in place: open it, and its copy can be')
    return here


def free_id(base):
    """an id that no project in the user's folder and no out folder has yet: base, base_2, base_3 ..."""
    import pipeline as PL
    base = slug(base)
    taken = {p.name for p in project_folders()} | {p.name for p in projects().glob('*')}
    try:
        outs = Path(PL.expand('{env:STUDIO_OUT}/projects', {}))
    except (Exception, SystemExit):  # noqa: BLE001  - no STUDIO_OUT on this computer: only the folders count
        outs = projects() / PUT_AWAY / '.none'
    n, pid = 2, base
    while pid in taken or (outs / pid).exists():
        pid, n = f'{base}_{n}', n + 1
    return pid


def _new_out(old_out, old_here, new_here, old_id, new_id, job_out):
    """the copy's out folder, written as the job file writes it: inside the folder when the old one was inside, the
    same pattern with the new id when the old one ended with the old id, else STUDIO_OUT/projects/<new id>"""
    try:
        rel = Path(old_out).resolve().relative_to(Path(old_here).resolve())
        return '{here}/' + rel.as_posix()
    except ValueError:
        pass
    if job_out.rstrip('/').endswith('/' + old_id):
        return job_out.rstrip('/')[:-len(old_id)] + new_id
    return '{env:STUDIO_OUT}/projects/' + new_id


def _rename_id(v, old, new):
    """a step's string with the old id: the id itself, or {out}/<id>. / {out}/<id>_ (the file names the steps make)"""
    if v == old:
        return new
    return re.sub(r'(\{out\}/)' + re.escape(old) + r'(?=[._])', lambda m: m.group(1) + new, v)


def copy_project(folder, title=None, into=None):
    """P4 and P8: a new project with its own name and its own out folder: every file of the folder (pictures, models,
    sounds, edits, bones, effects), the id changed in script.json and in each step of job.json, no run records.
    -> the new folder"""
    import pipeline as PL
    here, job, out, ctx = _job(folder)
    old_id = job.get('name') or here.name
    sp = here / 'script.json'
    script = json.loads(sp.read_text(encoding='utf-8')) if sp.exists() else None
    was = job.get('title') or (script or {}).get('title') or here.name
    title = (title or '').strip() or (was if here in examples() else f'{was} (copy)')
    new_id = free_id(f'my_{old_id}' if here in examples() else f'{old_id}_copy')      # never the old id: its out folder is the old one's
    dst = Path(into or projects()) / new_id
    skip = set()
    try:
        skip.add(out.resolve().relative_to(here).parts[0])       # its own out folder stays behind
    except ValueError:
        pass
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(here, dst, ignore=lambda d, names: [n for n in names if (Path(d) == here and n in skip) or n.endswith('.lock')
                                                         or n.startswith('job.old') or n == '__pycache__'])
    if script is not None:
        script['id'] = new_id
        if title != was:
            script['title'] = title
        (dst / 'script.json').write_text(json.dumps(script, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    new = dict(job, name=new_id, title=title, out=_new_out(out, here, dst, old_id, new_id, job['out']))
    new['stages'] = [{k: ([_rename_id(x, old_id, new_id) if isinstance(x, str) else x for x in v] if isinstance(v, list)
                          else _rename_id(v, old_id, new_id) if isinstance(v, str) and k != 'id' else v) for k, v in st.items()}
                     for st in job['stages']]
    import new_project as NP
    NP.write_job(dst / 'job.json', new)
    new_out = Path(PL.expand(new['out'], {'studio': STUDIO.as_posix(), 'here': dst.as_posix()})).resolve()
    if new_out == out.resolve():
        raise RuntimeError(f'the copy would share the out folder {out}; {dst} was made, change "out" in its job.json')
    return dst


def rename_project(folder, title):
    """P5: a new name on the list and a folder named after it; the id (the names of the files the steps make) and the out
    folder stay, so a run after it skips every step that did not change. -> the new folder"""
    title = (title or '').strip()
    if not title or len(title) > 120:
        raise ValueError('give the project a name of up to 120 letters')
    here = _mine(folder, 'renamed')
    here, job, out, ctx = _job(here)
    _busy(here, out)
    name = slug(title)
    dst = here.with_name(name)
    n = 2
    while dst != here and dst.exists():
        dst, n = here.with_name(f'{name}_{n}'), n + 1
    job['title'] = title
    import new_project as NP
    NP.write_job(here / 'job.json', job)
    if dst != here:
        shutil.move(str(here), str(dst))
        _moved(here, dst, job, out)
    return dst


def _moved(old, new, job, old_out):
    """after a folder moved: the desk's record of edits and the last project point to the new place"""
    import pipeline as PL
    out = Path(PL.expand(job['out'], {'studio': STUDIO.as_posix(), 'here': new.as_posix()}))
    f = out / 'review' / 'desk.json'
    if f.exists():
        t = f.read_text(encoding='utf-8')
        f.write_text(t.replace(json.dumps(old.as_posix())[1:-1] + '/', json.dumps(new.as_posix())[1:-1] + '/'), encoding='utf-8')
    if last() is None and (home() / 'last_project').exists() and Path((home() / 'last_project').read_text(encoding='utf-8').strip()) == old:
        remember(new / 'job.json')


def put_away_folder():
    return projects() / PUT_AWAY


def put_away(folder):
    """P6: the project moves to VIDEO_LAB_PROJECTS/put_away, with where it came from in put_away/index.json; nothing is
    deleted. Its out folder stays where it is. -> the name it has there"""
    here = _mine(folder, 'put away')
    here, job, out, ctx = _job(here)
    _busy(here, out)
    box = put_away_folder(); box.mkdir(parents=True, exist_ok=True)
    name, n = here.name, 2
    while (box / name).exists():
        name, n = f'{here.name}_{n}', n + 1
    idx = _index()
    shutil.move(str(here), str(box / name))
    import time
    idx[name] = {'from': here.as_posix(), 'title': job.get('title') or here.name, 'when': time.strftime('%Y-%m-%d %H:%M')}
    (box / 'index.json').write_text(json.dumps(idx, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return name


def _index():
    try:
        return json.loads((put_away_folder() / 'index.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def put_away_list():
    """P6: the projects in put_away, for the page: name, title, when, where they came from"""
    idx, box = _index(), put_away_folder()
    return [dict(name=n, **idx.get(n, {'from': '', 'title': n, 'when': ''})) for n in sorted(idx) if (box / n / 'job.json').is_file()]


def bring_back(name):
    """P6: a project from put_away goes back where it came from (or beside it, when that name is taken). -> the folder"""
    idx, box = _index(), put_away_folder()
    if name not in idx or not (box / name / 'job.json').is_file():
        raise ValueError(f'there is no put-away project "{name}"')
    to = Path(idx[name]['from'] or projects() / name)
    dst, n = to, 2
    while dst.exists():
        dst, n = to.with_name(f'{to.name}_{n}'), n + 1
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(box / name), str(dst))
    del idx[name]
    (box / 'index.json').write_text(json.dumps(idx, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return dst


def free_space(folder):
    """P7: removes only the files a run makes again (remakeable()); their steps then run again on the next Run on.
    -> (files removed, bytes freed)"""
    import pipeline as PL
    here = _mine(folder, 'freed')
    here, job, out, ctx = _job(here)
    _busy(here, out)
    files = remakeable(job, here, out, ctx)
    freed = 0
    for f in files:
        try:
            freed += f.stat().st_size
            f.unlink()
        except OSError:
            pass
    recs = PL.load_recs(out)
    for st in job['stages']:
        rec = recs.get(st['id'])
        if rec and rec.get('state') == 'done' and not PL.outputs_state(st, ctx)[0]:
            rec.update(state='freed', reason='its files were removed by Free space; Run on makes them again')
    if recs:
        PL.write_status(job, out, ctx, recs)
    for d in sorted({f.parent for f in files}, key=lambda p: len(p.parts), reverse=True):     # folders left empty go too
        try:
            if out in d.parents:
                d.rmdir()
        except OSError:
            pass
    return len(files), freed


def needs_setup(job):
    """True when something the job's steps need is missing (then the desk opens on Set up)"""
    import setup_check
    ok, _ = setup_check.check_job(json.loads(Path(job).read_text(encoding='utf-8')))
    return not ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('project', nargs='?', help='a project folder (default: the last one, or a new one the first time)')
    ap.add_argument('--no-window', action='store_true', help='print the address and open no browser')
    ap.add_argument('--port', type=int, default=0)
    ap.add_argument('--list', action='store_true', help='list every project (P1)')
    ap.add_argument('--copy', metavar='FOLDER', help='copy a project, with its own id and out folder (P4)')
    ap.add_argument('--title', help='the title of the copy')
    ap.add_argument('--rename', nargs=2, metavar=('FOLDER', 'TITLE'), help='a new name and folder; the id stays (P5)')
    ap.add_argument('--put-away', metavar='FOLDER', help='move a project to VIDEO_LAB_PROJECTS/put_away (P6)')
    ap.add_argument('--bring-back', metavar='NAME', help='bring a put-away project back (P6)')
    ap.add_argument('--free', metavar='FOLDER', help='remove only the files a run makes again (P7)')
    a = ap.parse_args(argv)
    try:
        if a.list:
            for c in list_projects():
                mb = f"{c.get('bytes', 0) / 1e6:.0f} MB" if 'bytes' in c else ''
                print(f"{c['name']:<24} {c['title'][:40]:<40} {c['date']:<16} {mb:>8}  {c['broken'] and 'BROKEN ' + c['broken'] or c['state']}"
                      + ('  (example)' if c.get('example') else ''))
            for x in put_away_list():
                print(f"put away: {x['name']:<20} {x['title']}  from {x['from']}")
            return 0
        if a.copy:
            print(f'COPY {copy_project(a.copy, a.title)}'); return 0
        if a.rename:
            print(f'RENAMED {rename_project(*a.rename)}'); return 0
        if a.put_away:
            print(f'PUT AWAY as {put_away_folder() / put_away(a.put_away)}'); return 0
        if a.bring_back:
            print(f'BROUGHT BACK {bring_back(a.bring_back)}'); return 0
        if a.free:
            n, b = free_space(a.free)
            print(f'FREED {b / 1e6:.1f} MB in {n} files that a run makes again'); return 0
    except (ValueError, OSError, RuntimeError) as e:
        print(f'PROJECTS: {e}'); return 2
    p = Path(a.project).resolve() if a.project else last()
    if p is None:
        p = new_project('My first video', projects() / 'my_first_video')
        print(f'START a new project: {p}', flush=True)
    job = p / 'job.json'
    if not job.exists():
        raise SystemExit(f'{p} has no job.json: python -I studio/tools/script3d.py new {p}')
    remember(job)
    args = [str(job), '--port', str(a.port)] + (['--no-window'] if a.no_window else [])
    if needs_setup(job):
        print('START something the steps need is missing: the desk opens on its Set up page', flush=True)
        args += ['--page', 'setup']
    import review_desk
    return review_desk.main(args)


if __name__ == '__main__':
    sys.exit(main())
