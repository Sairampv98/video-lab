import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

EC = r'D:\video-studio-out\tools\effectcraft-0.26.0\effectcraft-0.26.0-windows-x64-portable\effectcraft-cli.exe'
d = Path(r'D:\video-studio-out\round6\effectcraft')
p = Path(r'D:\video-studio-out\round6\proofs')
for t, name in [('0.1', 'effectcraft_lottie_0_1.png'), ('0.85', 'effectcraft_lottie_0_85.png')]:
    r = subprocess.run([EC, '--project', str(d / 'lottie.ecproj'), 'render-frame', '--comp', 'art.lottie',
                        '--time', t, '--out', str(p / name)], capture_output=True, text=True, encoding='utf-8', errors='replace')
    tail = ((r.stderr or '') + (r.stdout or '')).strip().splitlines()
    print(name, 'rc', r.returncode, tail[-1][:110] if tail else '')
for name in ('effectcraft_lottie_0_1.png', 'effectcraft_lottie_0_85.png'):
    a = np.asarray(Image.open(p / name).convert('RGB')).astype(int)
    m = a.max(axis=2) > 40
    ys, xs = np.where(m)
    print(name, 'lit px', len(xs), 'centroid', (round(float(xs.mean()), 1), round(float(ys.mean()), 1)) if len(xs) else None)
