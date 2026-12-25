"""Moves the zips that boot.py sends to the browser out of the downloads folder and unpacks them: python collect.py DOWNLOADS OUT_DIR [HOURS]"""
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path

FROM, TO = Path(sys.argv[1]), Path(sys.argv[2]); end = time.time() + 3600 * float(sys.argv[3] if len(sys.argv) > 3 else 5)
(TO / 'zips').mkdir(parents=True, exist_ok=True)
while time.time() < end:
    for f in sorted(FROM.glob('gen3d_*.zip')):
        if not re.fullmatch(r'gen3d_\d{6}( \(\d+\))?\.zip', f.name) or time.time() - f.stat().st_mtime < 2: continue
        try:
            with zipfile.ZipFile(f) as z: names = z.namelist(); z.extractall(TO)
        except (zipfile.BadZipFile, PermissionError): continue                  # still being written
        shutil.move(str(f), str(TO / 'zips' / f.name)); print(time.strftime('%H:%M'), f.name, len(names), 'files', flush=True)
    time.sleep(3)
