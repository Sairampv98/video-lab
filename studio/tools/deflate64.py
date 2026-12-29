"""Deflate64 in plain Python, so that one file can be taken out of a zip that Windows Explorer made (gnm_body.py setup).

Deflate64 is Deflate (RFC 1951) with three changes: a 64 KB window, length code 285 meaning 3 plus 16 extra bits, and the
distance codes 30 and 31 (32,769 and 49,153 plus 14 extra bits). Python's zlib does not read it. About 9 seconds for 79 MB.
"""

LBASE = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 3]
LEXT = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 16]
DBASE = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145,
         8193, 12289, 16385, 24577, 32769, 49153]
DEXT = [0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13, 14, 14]
ORDER = [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15]


def table(lengths):
    """a list indexed by the next `bits` bits of the stream (first bit lowest): symbol * 16 + code length"""
    bits = max(lengths) or 1
    count = [0] * 16
    for n in lengths:
        count[n] += 1
    count[0], code, first = 0, 0, [0] * 16
    for n in range(1, 16):
        code = (code + count[n - 1]) << 1
        first[n] = code
    t = [0] * (1 << bits)
    for symbol, n in enumerate(lengths):
        if n:
            c = first[n]
            first[n] += 1
            r = int(format(c, f'0{n}b')[::-1], 2)
            for k in range(r, 1 << bits, 1 << n):
                t[k] = (symbol << 4) | n
    return t, bits


def inflate(data):
    """the bytes that the raw Deflate64 stream `data` holds"""
    out, pos, bb, bn = bytearray(), 0, 0, 0

    def take(n):
        nonlocal pos, bb, bn
        while bn < n:
            bb |= (data[pos] if pos < len(data) else 0) << bn
            pos += 1
            bn += 8
        v = bb & ((1 << n) - 1)
        bb >>= n
        bn -= n
        return v
    last = 0
    while not last:
        last, kind = take(1), take(2)
        if kind == 0:                                   # stored: whole bytes, after the rest of this byte
            bb >>= bn & 7
            bn -= bn & 7
            n = take(16)
            take(16)
            while bn >= 8 and n:
                out.append(bb & 255)
                bb >>= 8
                bn -= 8
                n -= 1
            out += data[pos:pos + n]
            pos += n
            continue
        if kind == 1:
            (lt, lb), (dt, db) = table([8] * 144 + [9] * 112 + [7] * 24 + [8] * 8), table([5] * 32)
        elif kind == 2:
            nl, nd, nc = take(5) + 257, take(5) + 1, take(4) + 4
            cl = [0] * 19
            for i in range(nc):
                cl[ORDER[i]] = take(3)
            ct, cb = table(cl)
            lens = []
            while len(lens) < nl + nd:
                while bn < cb:
                    bb |= (data[pos] if pos < len(data) else 0) << bn
                    pos += 1
                    bn += 8
                e = ct[bb & ((1 << cb) - 1)]
                bb >>= e & 15
                bn -= e & 15
                s = e >> 4
                if s < 16:
                    lens.append(s)
                elif s == 16:
                    lens += [lens[-1]] * (3 + take(2))
                elif s == 17:
                    lens += [0] * (3 + take(3))
                else:
                    lens += [0] * (11 + take(7))
            (lt, lb), (dt, db) = table(lens[:nl]), table(lens[nl:])
        else:
            raise ValueError('deflate64: a block of an unknown kind')
        lm, dm, add = (1 << lb) - 1, (1 << db) - 1, out.append
        while True:
            if bn < 48:
                k = (64 - bn) >> 3
                bb |= int.from_bytes(data[pos:pos + k], 'little') << bn
                pos += k
                bn += 8 * k
            e = lt[bb & lm]
            bb >>= e & 15
            bn -= e & 15
            s = e >> 4
            if s < 256:
                add(s)
                continue
            if s == 256:
                break
            s -= 257
            x = LEXT[s]
            n = LBASE[s] + (bb & ((1 << x) - 1))
            bb >>= x
            bn -= x
            if bn < 48:
                k = (64 - bn) >> 3
                bb |= int.from_bytes(data[pos:pos + k], 'little') << bn
                pos += k
                bn += 8 * k
            e = dt[bb & dm]
            bb >>= e & 15
            bn -= e & 15
            s = e >> 4
            x = DEXT[s]
            d = DBASE[s] + (bb & ((1 << x) - 1))
            bb >>= x
            bn -= x
            start = len(out) - d
            if start < 0:
                raise ValueError('deflate64: a distance before the start')
            if d >= n:
                out += out[start:start + n]
            else:
                for i in range(n):
                    add(out[start + i])
    return bytes(out)
