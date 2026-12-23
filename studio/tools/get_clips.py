"""Mesh2Motion's ready-made clips (CC0), from its own repo on GitHub into dl/anim/cc0_clips, where git doesn't look.

    python tools/get_clips.py [FOLDER]        FOLDER: MESH2MOTION_CLIPS, or dl/anim/cc0_clips of this repo

Every file is found by its sha256 in pins/mesh2motion-clips.sha256.txt, so only the files we tried are taken. Needs git and GitHub (42 MB).
"""
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(STUDIO / 'tools'))
import clip_source as CS  # noqa: E402

REPO, AT = 'https://github.com/Mesh2Motion/mesh2motion-app.git', '342da14956893dab0d2a4687588c2ce09f423e01'


def main():
    to = Path(sys.argv[1]) if len(sys.argv) > 1 else CS.clips_dir()
    want = dict(reversed(x.split(None, 1)) for x in (STUDIO / 'pins' / 'mesh2motion-clips.sha256.txt').read_text(encoding='utf-8').splitlines() if x.strip())
    want = {k.strip(): v for k, v in want.items()}
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    left = {k: v for k, v in want.items() if not (to / k).is_file() or sha(to / k) != v}
    if left:
        with tempfile.TemporaryDirectory() as tmp:
            git = lambda *a: subprocess.run(['git', '-C', tmp, '-c', 'core.autocrlf=false', *a], check=True)
            git('init', '-q'); git('remote', 'add', 'origin', REPO); git('fetch', '-q', '--depth', '1', 'origin', AT)
            git('checkout', '-q', AT, '--', 'LICENSE-CC0.MD', 'static/assets')
            by = {sha(p): p for p in Path(tmp).rglob('*') if p.is_file() and '.git' not in p.parts}
            text = Path(tmp) / 'LICENSE-CC0.MD'          # its list was made on Windows, with Windows line ends
            text.write_bytes(text.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')); by[sha(text)] = text
            for k, v in list(left.items()):
                if v in by:
                    (to / k).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(by[v], to / k); del left[k]
    print(f'CLIPS {len(want) - len(left)} of {len(want)} in {to}' + (f'; not found: {", ".join(sorted(left)[:8])}' if left else ''))
    return 1 if left else 0


if __name__ == '__main__':
    sys.exit(main())
