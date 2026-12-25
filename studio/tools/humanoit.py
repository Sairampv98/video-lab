"""Humanoit, a free character editor that runs in the browser on this computer: sliders for body and face, hair, layered clothes
with real sewing patterns, a cloth bake, and a game model with a skeleton and 51 face shapes.

    python -I tools/humanoit.py terms                 whose files it uses, and what that means for a film
    python -I tools/humanoit.py setup --accept-terms  get the editor and its character files (needs git and Node.js 22+)
    python -I tools/humanoit.py cloth                 its cloth solver too (needs uv; runs on the processor, or on an NVIDIA card)
    python -I tools/humanoit.py open                  start the editor and say its address; Ctrl+C stops it
    python -I tools/humanoit.py status

The editor's code is MIT. The character files are not: body, rig and skins are Epic Games' (the Unreal Engine agreement), so
nothing of them is in this repo, and each person who wants the editor accepts the agreement themselves. `setup` does nothing without
--accept-terms, and exporting asks once more inside the editor. An agent must not accept for you.

In the editor: New Project, dress it (Clothing, Library), then Export, Game bone names "UE5 Mannequin", Game-ready GLB.
Its folder: HUMANOIT_DIR, else <STUDIO_OUT>/tools/humanoit-src. Works on Windows, macOS and Linux.
"""
import argparse, os, shutil, subprocess as sp, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import P  # noqa: E402

REPO = 'https://github.com/azakhary/humanoit'
COMMIT = '31ebd49'
TERMS = """Humanoit's character files are Epic Games' technology, under the Unreal Engine End User License Agreement. In short, and not
as legal advice (read it for your own case):
 - a film (a "linear product": rendered video that holds none of the files) owes no royalty (section 17a);
 - something you sell that holds the files or a model made from them, such as a game, owes 5% of what it earns above US$1 million;
   a company with US$10 million a year or more also needs paid seats for work other than films;
 - whoever exports a model accepts the agreement for that model too; the editor asks for it at the first export;
 - keep the character files, and models made from them, out of a public repository.
Portrait hair (SAFE-Hair) is for noncommercial research only; `setup` does not fetch it.
The agreement: https://www.unrealengine.com/eula/unreal
With --accept-terms you accept it for yourself."""


def folder():
    return Path(os.environ.get('HUMANOIT_DIR') or P('HUMANOIT_DIR', '') or Path(P('STUDIO_OUT')) / 'tools' / 'humanoit-src')


def state():
    d = folder()
    return {'folder': str(d), 'editor': (d / 'humanoit' / 'node_modules').is_dir(),
            'character files': (d / 'home' / 'PrivateAssets' / 'CharacterRuntime').is_dir(), 'cloth solver': (d / 'home' / 'Runtimes' / 'cloth-bake' / 'venv').is_dir()}


def call(cmd, cwd, **env):
    exe = shutil.which(cmd[0])
    if not exe:
        raise SystemExit(f'HUMANOIT: {cmd[0]} is not installed')
    d = folder()
    (d / 'tmp').mkdir(parents=True, exist_ok=True)
    return sp.run([exe, *cmd[1:]], cwd=str(cwd), env={**os.environ, 'TEMP': str(d / 'tmp'), 'TMP': str(d / 'tmp'), 'HUMANOIT_HOME': str(d / 'home'), **env}).returncode


def setup(accept, log=print):
    if not accept:
        log(TERMS)
        raise SystemExit('HUMANOIT: nothing fetched. Read the agreement, then run setup --accept-terms yourself')
    d = folder()
    d.mkdir(parents=True, exist_ok=True)
    app = d / 'humanoit'
    if not app.is_dir():
        if call(['git', 'clone', REPO, str(app)], d) or call(['git', 'checkout', '-q', COMMIT], app):
            raise SystemExit('HUMANOIT: git could not fetch the editor')
    if not (app / 'node_modules').is_dir() and call(['npm', 'ci'], app, npm_config_cache=str(d / 'npm-cache')):
        raise SystemExit('HUMANOIT: npm ci failed')
    if not state()['character files'] and call(['node', 'scripts/local-setup.mjs', '--home', str(d / 'home'), '--accept-terms'], app):
        raise SystemExit('HUMANOIT: the character files did not arrive')
    log(f'HUMANOIT ready in {d}; start it with: python -I tools/humanoit.py open')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('do', choices=['terms', 'setup', 'cloth', 'open', 'status'])
    ap.add_argument('--accept-terms', action='store_true', help="you accept Epic Games' agreement for the character files")
    a = ap.parse_args(argv)
    s = state()
    if a.do == 'terms':
        print(TERMS)
    elif a.do == 'status':
        for k, v in s.items():
            print(f'{k}: {v if isinstance(v, str) else "here" if v else "not here"}')
    elif a.do == 'setup':
        setup(a.accept_terms)
    else:
        if not (s['editor'] and s['character files']):
            raise SystemExit('HUMANOIT: not set up; run: python -I tools/humanoit.py setup')
        app = folder() / 'humanoit'
        if a.do == 'cloth':
            return call(['node', 'companion/windows/setup.mjs'] if os.name == 'nt' else ['npm', 'run', 'setup:cloth'], app)
        print('HUMANOIT: open http://localhost:5848/ in Chrome or Edge', flush=True)
        return call(['npm', 'run', 'dev'], app)
    return 0


if __name__ == '__main__':
    sys.exit(main())
