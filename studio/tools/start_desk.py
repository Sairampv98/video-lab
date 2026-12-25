"""Start video-lab without a command line (R3): what `Start video-lab.cmd` (Windows) and `start-video-lab.sh` (Linux, macOS)
in the main folder run when they are double-clicked.

    python -I studio/tools/start_desk.py [PROJECT_FOLDER] [--no-window]

It opens the review desk in the browser on the last project you worked on, or, the first time, on a new project
"my_first_video" (made with `script3d.py new`, so it runs before any picture exists). When something the project's steps need
is missing from the computer (tools/setup_check.py), the desk opens on its Set up page, which says what to get. "New video" is
the first entry on every page of the desk.

The last project is kept in a small file: VIDEO_LAB_HOME/last_project (default ~/.video-lab). New projects go into
VIDEO_LAB_PROJECTS (default studio/projects).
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
