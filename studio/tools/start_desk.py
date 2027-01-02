"""Start video-lab without a command line (R3): what `Start video-lab.cmd` (Windows) and `start-video-lab.sh` (Linux, macOS)
in the main folder run when they are double-clicked.

    python -I studio/tools/start_desk.py [PROJECT_FOLDER] [--no-window]

It opens the review desk in the browser on the last project you worked on, or, the first time, on a new project
"my_first_video" (made with `script3d.py new`, so it runs before any picture exists). When something the project's steps need
is missing from the computer (tools/setup_check.py), the desk opens on its Set up page, which says what to get. "New video" is
the first entry on every page of the desk.

The last project is kept in a small file: VIDEO_LAB_HOME/last_project (default ~/.video-lab). New projects go into
VIDEO_LAB_PROJECTS (default studio/projects).

desk-projects P1: list_projects() is what the desk's first page shows: every folder with a job.json under studio/projects
and under VIDEO_LAB_PROJECTS, with title, a picture, date, length and state, a broken one with its reason. It only reads.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))


def home():
    return Path(os.environ.get('VIDEO_LAB_HOME') or Path.home() / '.video-lab')


def projects():
    return Path(os.environ.get('VIDEO_LAB_PROJECTS') or STUDIO / 'projects')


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
    a = ap.parse_args(argv)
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
