"""Offline tests for tools/vector_bridge.py: SVG anchor diff and page reference scan. No editor needed.

Run: <venv python> -I tests/test_vector_bridge.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
BR = STUDIO / 'tools' / 'vector_bridge.py'
sys.path.insert(0, str(STUDIO / 'tools'))
import vector_bridge as vb  # noqa: E402

A = ('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><g id="scene">'
     '<rect id="bg" x="0" y="0" width="100" height="100" fill="#111"/>'
     '<circle id="coin" cx="50" cy="50" r="10" fill="#f97316"/>'
     '<path id="arrow" d="M 0 0 L 10 10" stroke="#2ec4b6"/></g></svg>')
B = ('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><g id="scene">'
     '<rect id="bg" x="0" y="0" width="100" height="100" fill="#111"/>'
     '<circle id="coin" cx="50" cy="50" r="20" fill="#ff2222"/>'
     '<rect id="flash" x="10" y="10" width="20" height="20" fill="#ffe066"/></g></svg>')


def run(*args):
    r = subprocess.run([sys.executable, '-I', str(BR), *args], capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


def main():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        a, b = td / 'a.svg', td / 'b.svg'
        a.write_text(A, encoding='utf-8')
        b.write_text(B, encoding='utf-8')
        rc, out = run('diff', str(a), str(b))
        assert rc == 0, out
        d = json.loads(out)
        assert d['added'] == ['flash'], d
        assert d['removed'] == ['arrow'], d
        assert d['changed'] == ['coin'], d
        assert 'scene' not in d['added'] + d['removed'] + d['changed'], d
        rc, out = run('diff', str(a), str(a))
        assert json.loads(out) == {'added': [], 'removed': [], 'changed': []}, out
        page = td / 'page.js'
        page.write_text("const x = document.getElementById('book'); const y = document.querySelector('#coin');\n",
                        encoding='utf-8')
        assert vb.page_refs(page) == {'book', 'coin'}, vb.page_refs(page)
        assert vb.page_refs(None) == set()
    print('OK test_vector_bridge: diff added/removed/changed, identical pair, page refs')


if __name__ == '__main__':
    main()
