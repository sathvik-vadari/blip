# Minimal baseline JPEG decoder for 64x64 album covers -> 32x32 RGB.
# Each 8x8 block goes through a reduced 4x4 inverse DCT (only the 16 low
# frequency coefficients are kept), so the full-size image is never built.
# Supports baseline Huffman, greyscale or YCbCr with 4:4:4, 4:2:2 or 4:2:0.
# Progressive, restart intervals, 12-bit and other sizes raise ValueError.

# zigzag index -> position in the 4x4 low-frequency block, 255 if dropped
_ZZ4 = bytearray(64)
for _k, _n in enumerate(
        (0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26,
         33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21, 28, 35, 42, 49, 56, 57,
         50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31,
         39, 46, 53, 60, 61, 54, 47, 55, 62, 63)):
    _ZZ4[_k] = (_n >> 3) * 4 + (_n & 7) if _n & 7 < 4 and _n < 32 else 255

# cos(u*pi/16) << 4. Folded into the quant tables (net gain 16, undone in the
# IDCT shifts), it turns each 4x4 IDCT output from a point sample into the
# mean of the 2x2 full-size pixels it replaces.
_W = (16, 16, 15, 13)


def _bad():
    return ValueError("unsupported jpeg")


def _huff(seg):
    # canonical Huffman table: maxcode and value offset per code length
    maxc = [-1] * 17
    delt = [0] * 17
    code = 0
    k = 0
    for l in range(1, 17):
        n = seg[l - 1]
        if n:
            delt[l] = k - code
            code += n
            k += n
            maxc[l] = code - 1
        code <<= 1
    return maxc, delt, bytes(seg[16:16 + k])


def decode(data):
    d = data
    if d[0] != 0xFF or d[1] != 0xD8:
        raise _bad()
    pos = 2
    qt = [None] * 4
    ht = {}
    comps = None
    while True:
        if d[pos] != 0xFF:
            raise ValueError("bad marker")
        m = d[pos + 1]
        if m == 0xFF:  # fill byte
            pos += 1
            continue
        ln = d[pos + 2] << 8 | d[pos + 3]
        seg = d[pos + 4:pos + 2 + ln]
        if len(seg) != ln - 2:
            raise ValueError("truncated")
        pos += 2 + ln
        if m == 0xDB:
            i = 0
            while i < len(seg):
                if seg[i] >> 4:  # 16-bit tables
                    raise _bad()
                qt[seg[i] & 3] = [(seg[i + 1 + k] * _W[_ZZ4[k] & 3]
                                   * _W[_ZZ4[k] >> 2 & 3] + 8) >> 4
                                  for k in range(64)]
                i += 65
        elif m == 0xC4:
            i = 0
            while i < len(seg):
                t = _huff(seg[i + 1:])
                ht[seg[i] & 0x13] = t
                i += 17 + len(t[2])
        elif m == 0xC0 or m == 0xC1:
            h = seg[1] << 8 | seg[2]
            w = seg[3] << 8 | seg[4]
            n = seg[5]
            if seg[0] != 8 or not 56 < w <= 64 or not 56 < h <= 64 \
                    or n not in (1, 3):
                raise _bad()
            comps = []
            for c in range(n):
                hv = seg[7 + 3 * c]
                comps.append([seg[6 + 3 * c], hv >> 4, hv & 15,
                              seg[8 + 3 * c]])
            if n == 1:
                comps[0][1] = comps[0][2] = 1
            elif comps[1][1:3] != [1, 1] or comps[2][1:3] != [1, 1] \
                    or comps[0][1] not in (1, 2) or comps[0][2] not in (1, 2):
                raise _bad()
        elif m == 0xDD:
            if seg[0] or seg[1]:
                raise _bad()
        elif m == 0xDA:
            break
        elif 0xC2 <= m <= 0xCF or m == 0xD9:  # progressive, arithmetic...
            raise _bad()
    if comps is None or seg[0] != len(comps):
        raise _bad()
    hmax = comps[0][1]
    vmax = comps[0][2]
    units = []  # one entry per block of an MCU, in scan order
    planes = []
    for c in range(len(comps)):
        cid, hs, vs, tq = comps[c]
        if seg[1 + 2 * c] != cid or qt[tq] is None:
            raise _bad()
        t = seg[2 + 2 * c]
        dc = ht.get(t >> 4)
        ac = ht.get(0x10 | (t & 15))
        if dc is None or ac is None:
            raise _bad()
        pw = 32 * hs // hmax
        p = bytearray(pw * 32 * vs // vmax)
        planes.append(p)
        for y in range(vs):
            for x in range(hs):
                units.append((p, pw, qt[tq], dc, ac, c, x * 4, y * 4,
                              hs * 4, vs * 4))
    _scan(d, pos, units, 8 // hmax, 8 // vmax)
    return _rgb(planes, hmax - 1, vmax - 1)


def _scan(d, pos, units, mx, my):
    zz = _ZZ4
    blk = [0] * 16
    pred = [0, 0, 0]
    acc = 0
    nb = 0
    for mcu in range(mx * my):
        for u in units:
            plane, pw, q, dc, ac, ci, ux, uy, mw, mh = u
            for i in range(16):
                blk[i] = 0
            maxc, delt, vals = dc
            k = 0
            while k < 64:
                while nb < 16:  # refill, removing 0xFF00 stuffing
                    b = d[pos]
                    if b == 0xFF:
                        if d[pos + 1] == 0:
                            pos += 2
                        else:
                            b = 0  # marker: pad with zeros, stay put
                    else:
                        pos += 1
                    acc = ((acc & 0xFFFF) << 8) | b
                    nb += 8
                peek = (acc >> (nb - 16)) & 0xFFFF
                l = 1
                code = peek >> 15
                while code > maxc[l]:
                    l += 1
                    if l > 16:
                        raise ValueError("bad huffman code")
                    code = peek >> (16 - l)
                sym = vals[code + delt[l]]
                nb -= l
                if k == 0:
                    r = 0
                    s = sym
                    if s > 15:
                        raise ValueError("bad dc")
                else:
                    r = sym >> 4
                    s = sym & 15
                    if s == 0:
                        if r != 15:
                            break  # end of block
                        k += 16
                        continue
                v = 0
                if s:
                    while nb < 16:
                        b = d[pos]
                        if b == 0xFF:
                            if d[pos + 1] == 0:
                                pos += 2
                            else:
                                b = 0
                        else:
                            pos += 1
                        acc = ((acc & 0xFFFF) << 8) | b
                        nb += 8
                    nb -= s
                    v = (acc >> nb) & ((1 << s) - 1)
                    if v < 1 << (s - 1):
                        v -= (1 << s) - 1
                if k == 0:
                    v += pred[ci]
                    pred[ci] = v
                    maxc, delt, vals = ac
                k += r
                if k > 63:
                    raise ValueError("bad run")
                p = zz[k]
                if p < 16:
                    blk[p] = v * q[k]
                k += 1
            # 4-point IDCT on rows then columns; constants are cos(n*pi/8)<<12
            for i in range(0, 16, 4):
                f0 = blk[i]
                f1 = blk[i + 1]
                f2 = blk[i + 2]
                f3 = blk[i + 3]
                e0 = (f0 + f2) * 2896
                e1 = (f0 - f2) * 2896
                o0 = f1 * 3784 + f3 * 1567
                o1 = f1 * 1567 - f3 * 3784
                blk[i] = (e0 + o0) >> 13
                blk[i + 1] = (e1 + o1) >> 13
                blk[i + 2] = (e1 - o1) >> 13
                blk[i + 3] = (e0 - o0) >> 13
            ox = (mcu % mx) * mw + ux
            oy = (mcu // mx) * mh + uy
            for i in range(4):
                f0 = blk[i]
                f1 = blk[i + 4]
                f2 = blk[i + 8]
                f3 = blk[i + 12]
                e0 = (f0 + f2) * 2896 + (128 << 17) + (1 << 16)
                e1 = (f0 - f2) * 2896 + (128 << 17) + (1 << 16)
                o0 = f1 * 3784 + f3 * 1567
                o1 = f1 * 1567 - f3 * 3784
                blk[i] = (e0 + o0) >> 17
                blk[i + 4] = (e1 + o1) >> 17
                blk[i + 8] = (e1 - o1) >> 17
                blk[i + 12] = (e0 - o0) >> 17
            for i in range(16):
                plane[(oy + (i >> 2)) * pw + ox + (i & 3)] = \
                    max(0, min(255, blk[i]))


def _rgb(planes, sx, sy):
    out = bytearray(32 * 32 * 3)
    yp = planes[0]
    if len(planes) == 1:
        j = 0
        for i in range(1024):
            v = yp[i]
            out[j] = v
            out[j + 1] = v
            out[j + 2] = v
            j += 3
        return out
    cb = planes[1]
    cr = planes[2]
    cw = 32 >> sx
    j = 0
    for y in range(32):
        row = (y >> sy) * cw
        for x in range(32):
            c = row + (x >> sx)
            yy = yp[y * 32 + x] << 16  # BT.601 YCbCr -> RGB, 16.16 fixed
            u = cb[c] - 128
            v = cr[c] - 128
            g = (yy - 22554 * u - 46802 * v + 32768) >> 16
            out[j] = max(0, min(255, (yy + 91881 * v + 32768) >> 16))
            out[j + 1] = max(0, min(255, g))
            out[j + 2] = max(0, min(255, (yy + 116130 * u + 32768) >> 16))
            j += 3
    return out
