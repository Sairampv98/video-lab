"""Folders and programs for every stage script, so no script hard-codes a machine path.

Order: an environment variable wins; otherwise the line in studio/studio.env; otherwise the default given here
(only for things that are the same everywhere). To move a stage to Colab or a cloud session, copy studio.env and
change its lines, or export the variables.

    from paths import P            # (tools/ on sys.path)
    P('STUDIO_OUT') -> 'D:/video-studio-out'
"""
import os
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
_DEFAULTS = {'STUDIO_OUT': str(STUDIO.parent / 'studio-out'), 'CHROME_PATH': 'google-chrome', 'BASH_PATH': 'bash',
             'VENV_BIN': '', 'BLENDER': 'blender'}
_file = {}
_env_file = Path(os.environ.get('STUDIO_ENV', STUDIO / 'studio.env'))
# studio.local.env (written by tools/setup_windows.ps1, not committed) wins over studio.env, unless STUDIO_ENV names a file
for _f in [_env_file] + ([] if 'STUDIO_ENV' in os.environ else [STUDIO / 'studio.local.env']):
    for line in _f.read_text(encoding='utf-8').splitlines() if _f.exists() else []:
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            k, v = line.split('=', 1); _file[k.strip()] = v.strip()


def P(name, default=None):
    v = os.environ.get(name) or _file.get(name) or _DEFAULTS.get(name) or default
    if v is None:
        raise SystemExit(f'{name} is not set: export it or add it to {_env_file}')
    return v


def out_dir(*parts):
    d = Path(P('STUDIO_OUT')).joinpath(*parts); d.mkdir(parents=True, exist_ok=True); return d
