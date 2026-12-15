"""Convert a WOFF 1.0 font into a plain TTF/OTF (sfnt) file, standard library only.

Usage: python -I tools/woff2sfnt.py in.woff out.ttf
Why: @fontsource ships OFL fonts as .woff/.woff2 only; Pango (Manim) and some tools need a .ttf.
WOFF 1.0 is the sfnt tables, each zlib-compressed, behind a 44-byte header (W3C WOFF spec).
"""
import struct, sys, zlib

def convert(src, dst):
    b = open(src, 'rb').read()
    sig, flavor, _len, n = struct.unpack('>4sIIH', b[:14])
    assert sig == b'wOFF', 'not a WOFF 1.0 file'
    tables = []
    for i in range(n):
        tag, off, clen, olen, csum = struct.unpack('>4sIIII', b[44 + 20 * i: 64 + 20 * i])
        data = b[off:off + clen]
        if clen < olen:
            data = zlib.decompress(data)
        assert len(data) == olen
        tables.append((tag, csum, data))
    es = max(k for k in range(16) if 2 ** k <= n)
    sr = 16 * 2 ** es
    out = bytearray(struct.pack('>IHHHH', flavor, n, sr, es, n * 16 - sr))
    off = 12 + 16 * n
    body = bytearray()
    for tag, csum, data in tables:
        out += struct.pack('>4sIII', tag, csum, off + len(body), len(data))
        body += data + b'\0' * (-len(data) % 4)
    open(dst, 'wb').write(bytes(out + body))

if __name__ == '__main__':
    convert(sys.argv[1], sys.argv[2])
