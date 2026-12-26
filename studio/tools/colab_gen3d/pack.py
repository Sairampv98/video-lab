"""Everything a Colab T4 needs in one zip for the upload: python pack.py PICTURES_DIR OUT.zip [trellis2_built_....zip]     (PICTURES_DIR: what cut_out.py wrote, WHO_front.png and so on;
the third: the compiled libraries that a run before sent back in out/built, they save half an hour)"""
import sys, zipfile
from pathlib import Path

T = Path(__file__).resolve().parent; IN, OUT = Path(sys.argv[1]), Path(sys.argv[2])
L = {f.name: f for f in (*T.glob('*.py'), *T.glob('*.sh'))}; B = [Path(x) for x in sys.argv[3:]]; L |= {f'prebuilt/{f.name}': f for f in B}
L |= {'trellis_cpu.py': T.parents[1] / 'gen3d/adapters/trellis_cpu.py', 'qwen_t4.py': T.parent / 'colab_qwen/qwen_t4.py', 'qwen_setup.sh': T.parent / 'colab_qwen/setup.sh'}
P = {f'in/{f.name}': f for f in IN.glob('*.png')}
if not any(n.endswith('_front.png') for n in P): sys.exit(f'no WHO_front.png in {IN}')
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as o:
    for n, f in sorted((L | P).items()): o.writestr(n, f.read_bytes().replace(b'\r\n', b'\n') if f.suffix in ('.py', '.sh') else f.read_bytes())
print(OUT, round(OUT.stat().st_size / 1e6, 1), 'MB,', len(P), 'pictures')
