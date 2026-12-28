"""unzip64.py ZIP DEST: unpacks a zip whose entries may be Deflate64 (what Windows Explorer writes for big files), which Python's
zipfile cannot read. Stored and Deflate entries go through zipfile; Deflate64 entries through the inflate64 package (LGPL-2.1+)."""
import shutil, struct, sys, zipfile
from pathlib import Path

src, dest = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
with zipfile.ZipFile(src) as z, open(src, 'rb') as raw:
    for i in z.infolist():
        out = (dest / i.filename).resolve()
        if dest not in out.parents and out != dest:
            raise SystemExit(f'unzip64: {i.filename} would land outside {dest}')
        if i.is_dir():
            out.mkdir(parents=True, exist_ok=True); continue
        out.parent.mkdir(parents=True, exist_ok=True)
        if i.compress_type != 9:
            with z.open(i) as f, open(out, 'wb') as g:
                shutil.copyfileobj(f, g, 1 << 22)
            continue
        import inflate64
        raw.seek(i.header_offset)
        h = raw.read(30)
        n, m = struct.unpack('<HH', h[26:30])
        raw.seek(i.header_offset + 30 + n + m)                  # the compressed data starts after the local header
        left, inf = i.compress_size, inflate64.Inflater()
        with open(out, 'wb') as g:
            while left:
                b = raw.read(min(left, 1 << 22)); left -= len(b)
                g.write(inf.inflate(b))
        if out.stat().st_size != i.file_size:
            raise SystemExit(f'unzip64: {i.filename} came out {out.stat().st_size} bytes, the zip says {i.file_size}')
        print(f'unzip64: {i.filename}', flush=True)
