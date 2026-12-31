"""hgpt_ref.py - reference decoder for Evangelion 2 (PS2) HGPT texture files.

Follows the game's loader as reverse engineered in FORMATS.md:
  * container (standalone .zpt/.hpt, or archive record body): u32 uncompressed size
    followed by a raw deflate stream (dynamic Huffman blocks only); the game's
    inflate (FUN_00135d28/FUN_00135e80) ignores trailing padding and the
    compressed length.  A raw already-decompressed HGPT/HGMT buffer is accepted too.
  * HGPT header: 12 bytes + optional record table (records of 4-u16 (x,y,w,h)
    sprite rectangles).
  * PP block: linear pixel data in the format described by PPD block 1, uploaded
    to a simulated GS VRAM (GS swizzle for psm1, w1, h1, DBW=(w1+63)>>6) and
    sampled as the outer texture (outer psm, w, h, TBW=(w+63)>>6) with the CLUT
    from PPD block 2 (CSM1, linear in the file).

Usage:
    img, indexed, palette, meta = decode(open('X.ZPT','rb').read())
"""
import struct
import zlib
import numpy as np
from PIL import Image

# ---- GS swizzle tables (PCSX2 GSTables.cpp; hardware layout) ----
_BLOCK32 = np.array([
    [0, 1, 4, 5, 16, 17, 20, 21],
    [2, 3, 6, 7, 18, 19, 22, 23],
    [8, 9, 12, 13, 24, 25, 28, 29],
    [10, 11, 14, 15, 26, 27, 30, 31]])
_BLOCK16 = np.array([
    [0, 2, 8, 10], [1, 3, 9, 11], [4, 6, 12, 14], [5, 7, 13, 15],
    [16, 18, 24, 26], [17, 19, 25, 27], [20, 22, 28, 30], [21, 23, 29, 31]])
_BLOCK4 = _BLOCK16
_BLOCK8 = _BLOCK32
_COL32 = np.array([
    [0, 1, 4, 5, 8, 9, 12, 13], [2, 3, 6, 7, 10, 11, 14, 15],
    [16, 17, 20, 21, 24, 25, 28, 29], [18, 19, 22, 23, 26, 27, 30, 31],
    [32, 33, 36, 37, 40, 41, 44, 45], [34, 35, 38, 39, 42, 43, 46, 47],
    [48, 49, 52, 53, 56, 57, 60, 61], [50, 51, 54, 55, 58, 59, 62, 63]])
_COL16 = np.array([
    [0, 2, 8, 10, 16, 18, 24, 26, 1, 3, 9, 11, 17, 19, 25, 27],
    [4, 6, 12, 14, 20, 22, 28, 30, 5, 7, 13, 15, 21, 23, 29, 31],
    [32, 34, 40, 42, 48, 50, 56, 58, 33, 35, 41, 43, 49, 51, 57, 59],
    [36, 38, 44, 46, 52, 54, 60, 62, 37, 39, 45, 47, 53, 55, 61, 63],
    [64, 66, 72, 74, 80, 82, 88, 90, 65, 67, 73, 75, 81, 83, 89, 91],
    [68, 70, 76, 78, 84, 86, 92, 94, 69, 71, 77, 79, 85, 87, 93, 95],
    [96, 98, 104, 106, 112, 114, 120, 122, 97, 99, 105, 107, 113, 115, 121, 123],
    [100, 102, 108, 110, 116, 118, 124, 126, 101, 103, 109, 111, 117, 119, 125, 127]])
_COL8 = np.array([
    [0, 4, 16, 20, 32, 36, 48, 52, 2, 6, 18, 22, 34, 38, 50, 54],
    [8, 12, 24, 28, 40, 44, 56, 60, 10, 14, 26, 30, 42, 46, 58, 62],
    [33, 37, 49, 53, 1, 5, 17, 21, 35, 39, 51, 55, 3, 7, 19, 23],
    [41, 45, 57, 61, 9, 13, 25, 29, 43, 47, 59, 63, 11, 15, 27, 31],
    [96, 100, 112, 116, 64, 68, 80, 84, 98, 102, 114, 118, 66, 70, 82, 86],
    [104, 108, 120, 124, 72, 76, 88, 92, 106, 110, 122, 126, 74, 78, 90, 94],
    [65, 69, 81, 85, 97, 101, 113, 117, 67, 71, 83, 87, 99, 103, 115, 119],
    [73, 77, 89, 93, 105, 109, 121, 125, 75, 79, 91, 95, 107, 111, 123, 127],
    [128, 132, 144, 148, 160, 164, 176, 180, 130, 134, 146, 150, 162, 166, 178, 182],
    [136, 140, 152, 156, 168, 172, 184, 188, 138, 142, 154, 158, 170, 174, 186, 190],
    [161, 165, 177, 181, 129, 133, 145, 149, 163, 167, 179, 183, 131, 135, 147, 151],
    [169, 173, 185, 189, 137, 141, 153, 157, 171, 175, 187, 191, 139, 143, 155, 159],
    [224, 228, 240, 244, 192, 196, 208, 212, 226, 230, 242, 246, 194, 198, 210, 214],
    [232, 236, 248, 252, 200, 204, 216, 220, 234, 238, 250, 254, 202, 206, 218, 222],
    [193, 197, 209, 213, 225, 229, 241, 245, 195, 199, 211, 215, 227, 231, 243, 247],
    [201, 205, 217, 221, 233, 237, 249, 253, 203, 207, 219, 223, 235, 239, 251, 255]])
_COL4 = np.array([
    [0, 8, 32, 40, 64, 72, 96, 104, 2, 10, 34, 42, 66, 74, 98, 106, 4, 12, 36, 44, 68, 76, 100, 108, 6, 14, 38, 46, 70, 78, 102, 110],
    [16, 24, 48, 56, 80, 88, 112, 120, 18, 26, 50, 58, 82, 90, 114, 122, 20, 28, 52, 60, 84, 92, 116, 124, 22, 30, 54, 62, 86, 94, 118, 126],
    [65, 73, 97, 105, 1, 9, 33, 41, 67, 75, 99, 107, 3, 11, 35, 43, 69, 77, 101, 109, 5, 13, 37, 45, 71, 79, 103, 111, 7, 15, 39, 47],
    [81, 89, 113, 121, 17, 25, 49, 57, 83, 91, 115, 123, 19, 27, 51, 59, 85, 93, 117, 125, 21, 29, 53, 61, 87, 95, 119, 127, 23, 31, 55, 63],
    [192, 200, 224, 232, 128, 136, 160, 168, 194, 202, 226, 234, 130, 138, 162, 170, 196, 204, 228, 236, 132, 140, 164, 172, 198, 206, 230, 238, 134, 142, 166, 174],
    [208, 216, 240, 248, 144, 152, 176, 184, 210, 218, 242, 250, 146, 154, 178, 186, 212, 220, 244, 252, 148, 156, 180, 188, 214, 222, 246, 254, 150, 158, 182, 190],
    [129, 137, 161, 169, 193, 201, 225, 233, 131, 139, 163, 171, 195, 203, 227, 235, 133, 141, 165, 173, 197, 205, 229, 237, 135, 143, 167, 175, 199, 207, 231, 239],
    [145, 153, 177, 185, 209, 217, 241, 249, 147, 155, 179, 187, 211, 219, 243, 251, 149, 157, 181, 189, 213, 221, 245, 253, 151, 159, 183, 191, 215, 223, 247, 255],
    [256, 264, 288, 296, 320, 328, 352, 360, 258, 266, 290, 298, 322, 330, 354, 362, 260, 268, 292, 300, 324, 332, 356, 364, 262, 270, 294, 302, 326, 334, 358, 366],
    [272, 280, 304, 312, 336, 344, 368, 376, 274, 282, 306, 314, 338, 346, 370, 378, 276, 284, 308, 316, 340, 348, 372, 380, 278, 286, 310, 318, 342, 350, 374, 382],
    [321, 329, 353, 361, 257, 265, 289, 297, 323, 331, 355, 363, 259, 267, 291, 299, 325, 333, 357, 365, 261, 269, 293, 301, 327, 335, 359, 367, 263, 271, 295, 303],
    [337, 345, 369, 377, 273, 281, 305, 313, 339, 347, 371, 379, 275, 283, 307, 315, 341, 349, 373, 381, 277, 285, 309, 317, 343, 351, 375, 383, 279, 287, 311, 319],
    [448, 456, 480, 488, 384, 392, 416, 424, 450, 458, 482, 490, 386, 394, 418, 426, 452, 460, 484, 492, 388, 396, 420, 428, 454, 462, 486, 494, 390, 398, 422, 430],
    [464, 472, 496, 504, 400, 408, 432, 440, 466, 474, 498, 506, 402, 410, 434, 442, 468, 476, 500, 508, 404, 412, 436, 444, 470, 478, 502, 510, 406, 414, 438, 446],
    [385, 393, 417, 425, 449, 457, 481, 489, 387, 395, 419, 427, 451, 459, 483, 491, 389, 397, 421, 429, 453, 461, 485, 493, 391, 399, 423, 431, 455, 463, 487, 495],
    [401, 409, 433, 441, 465, 473, 497, 505, 403, 411, 435, 443, 467, 475, 499, 507, 405, 413, 437, 445, 469, 477, 501, 509, 407, 415, 439, 447, 471, 479, 503, 511]])

# layout parameters: block table, col table, blocksW, blocksH, colW, colH, pageW, pageH, page bytes
_LAYOUT = {
    0: (_BLOCK32, _COL32, 8, 4, 8, 8, 64, 32, 8192),      # PSMCT32
    1: (_BLOCK32, _COL32, 8, 4, 8, 8, 64, 32, 8192),      # PSMCT24 (32-bit slots)
    2: (_BLOCK16, _COL16, 4, 8, 16, 8, 64, 64, 8192),     # PSMCT16
    10: (_BLOCK16, _COL16, 4, 8, 16, 8, 64, 64, 8192),    # PSMCT16S
    0x13: (_BLOCK8, _COL8, 8, 4, 16, 16, 128, 64, 8192),  # PSMT8
    0x14: (_BLOCK4, _COL4, 4, 8, 32, 16, 128, 128, 8192), # PSMT4
}


def pixsize(w, h, psm):
    """FUN_0010b150"""
    if psm in (0, 0x30):
        return w * h * 4
    if psm in (1, 0x31):
        return w * h * 3
    if psm in (2, 10, 0x32, 0x3a):
        return w * h * 2
    if psm in (0x13, 0x1b):
        return w * h
    if psm in (0x14, 0x24, 0x2c):
        return (w * h) >> 1
    raise ValueError('unsupported psm %#x' % psm)


def bisect_psm(psm):
    return {0: 32, 0x30: 32, 1: 24, 0x31: 24, 2: 16, 10: 16, 0x32: 16, 0x3a: 16,
            0x13: 8, 0x1b: 8, 0x14: 4, 0x24: 4, 0x2c: 4}.get(psm, 32)


def _bw_units(w, psm):
    """DBW/TBW value used by FUN_0010b6a0 / FUN_0010b1f8 (64-texel units)."""
    bw = (w + 0x3f) >> 6
    if psm in (0x13, 0x14):
        bw = (bw + 1) & ~1
    return max(bw, 1)


def _gs_offset(x, y, psm, bw_units, layout_psm=None):
    """Byte offset in a linear-packed GS VRAM for texel (x,y). Returns (offset, nibble)."""
    lp = layout_psm if layout_psm is not None else psm
    block, col, bw, bh, cw, ch, pw, ph, pagebytes = _LAYOUT[lp]
    pages_per_row = bw_units if _LAYOUT[lp][6] == 64 else max(bw_units // 2, 1)
    page = (y // ph) * pages_per_row + (x // pw)
    bid = int(block[(y // ch) % bh, (x // cw) % bw])
    sub = int(col[y % ch, x % cw])
    # PSMCT24 is stored in 32-bit slots (24 bits used) for layout purposes
    bits = 32 if psm in (0, 1, 0x30, 0x31) else bisect_psm(psm)
    if bits == 4:
        blockbytes = (cw * ch) // 2
        return page * pagebytes + bid * blockbytes + (sub >> 1), (sub & 1)
    blockbytes = (cw * ch * bits) // 8
    return page * pagebytes + bid * blockbytes + (sub * bits) // 8, 0


def _offsets(w, h, psm, bw_units):
    """Vectorised byte offsets for every texel. Returns (offsets, nibble_index)."""
    lp = 0 if psm in (1, 0x31) else psm
    block, col, bwn, bhn, cw, ch, pw, ph, pagebytes = _LAYOUT[lp]
    pages_per_row = bw_units if pw == 64 else max(bw_units // 2, 1)
    xs = np.arange(w, dtype=np.int64)
    ys = np.arange(h, dtype=np.int64)
    X, Y = np.meshgrid(xs, ys)
    page = (Y // ph) * pages_per_row + (X // pw)
    bid = block[(Y // ch) % bhn, (X // cw) % bwn].astype(np.int64)
    sub = col[Y % ch, X % cw].astype(np.int64)
    bits = 32 if psm in (0, 1, 0x30, 0x31) else bisect_psm(psm)
    if bits == 4:
        blockbytes = (cw * ch) // 2
        return page * pagebytes + bid * blockbytes + (sub >> 1), (sub & 1)
    blockbytes = (cw * ch * bits) // 8
    return page * pagebytes + bid * blockbytes + (sub * bits) // 8, None


def _simulate(pix, psm1, w1, h1, psm, w, h):
    """Simulate the game's GS upload of linear source pixels (psm1,w1,h1) with
    DBW=(w1+63)>>6 followed by TEX0 sampling (psm,w,h) with TBW=(w+63)>>6."""
    vram = np.zeros(0x400000, np.uint8)
    vram32 = vram.view('<u4')
    vram16 = vram.view('<u2')
    bw1 = _bw_units(w1, psm1)
    # ---- upload ----
    offs, nib = _offsets(w1, h1, psm1, bw1)
    o1 = offs.ravel()
    if psm1 in (0, 0x30):
        src = np.frombuffer(pix, '<u4')[:w1 * h1]
        vram32[o1 >> 2] = src
    elif psm1 in (1, 0x31):
        a = np.frombuffer(pix, np.uint8).reshape(-1, 3)[:w1 * h1].astype(np.uint32)
        word = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
        vram32[o1 >> 2] = word
    elif psm1 in (2, 10, 0x32, 0x3a):
        vram16[o1 >> 1] = np.frombuffer(pix, '<u2')[:w1 * h1]
    elif psm1 in (0x13, 0x1b):
        vram[o1] = np.frombuffer(pix, np.uint8)[:w1 * h1]
    elif psm1 in (0x14, 0x24, 0x2c):
        raw = np.frombuffer(pix, np.uint8)
        # nibble order for image transfers: low nibble first
        flat = raw[:w1 * h1 // 2]
        npix = w1 * h1
        idx = np.arange(npix)
        byte = flat[idx >> 1]
        val = np.where((idx & 1) == 0, byte & 15, byte >> 4)
        nibbuf = np.zeros(0x800000, np.uint8)
        nibbuf[(offs * 2 + nib).ravel()] = val
        vram[:] = nibbuf[0::2] | (nibbuf[1::2] << 4)
    else:
        raise ValueError('unsupported upload psm %#x' % psm1)

    # ---- sample ----
    bw0 = _bw_units(w, psm)
    offs, nib = _offsets(w, h, psm, bw0)
    if psm in (0x13, 0x1b):
        return 'idx', vram[offs]
    if psm in (0x14, 0x24, 0x2c):
        b = vram[offs]
        return 'idx', np.where(nib == 0, b & 15, b >> 4).astype(np.uint8)
    rgba = np.zeros((h, w, 4), np.uint8)
    if psm in (0, 0x30):
        wd = vram32[offs >> 2]
        rgba[:, :, 0] = wd & 255
        rgba[:, :, 1] = (wd >> 8) & 255
        rgba[:, :, 2] = (wd >> 16) & 255
        rgba[:, :, 3] = (wd >> 24) & 255
    elif psm in (1, 0x31):
        wd = vram32[offs >> 2]
        rgba[:, :, 0] = wd & 255
        rgba[:, :, 1] = (wd >> 8) & 255
        rgba[:, :, 2] = (wd >> 16) & 255
        rgba[:, :, 3] = 255
    elif psm in (2, 10, 0x32, 0x3a):
        wd = vram16[offs >> 1].astype(np.uint32)
        rgba[:, :, 0] = ((wd & 31) * 255 // 31).astype(np.uint8)
        rgba[:, :, 1] = (((wd >> 5) & 31) * 255 // 31).astype(np.uint8)
        rgba[:, :, 2] = (((wd >> 10) & 31) * 255 // 31).astype(np.uint8)
        rgba[:, :, 3] = 255
    return 'rgba', rgba


def _round_zip(raw):
    """Accept raw HGPT/HGMT or u32-size + deflate container."""
    if raw[:4] in (b'HGPT', b'HGMT'):
        return raw, False
    if len(raw) < 8:
        raise ValueError('too short')
    usz = struct.unpack_from('<I', raw, 0)[0]
    d = zlib.decompressobj(-15)
    out = d.decompress(raw[4:]) + d.flush()
    if len(out) != usz:
        raise ValueError('inflated size %d != header %d' % (len(out), usz))
    return out, True


def decode(raw_bytes):
    """Decode an HGPT/HGMT texture (container or raw).

    Returns (PIL RGBA image, indexed ndarray or None, palette ndarray or None, meta dict).
    palette is (N,4) uint8 [R,G,B,A] exactly as stored (alpha 0..0x80); the PIL image
    has alpha scaled x2 (0x80 -> 255).
    """
    raw, compressed = _round_zip(bytes(raw_bytes))
    meta = {'compressed_input': compressed, 'raw_size': len(raw)}
    if raw[:4] not in (b'HGPT', b'HGMT'):
        raise ValueError('not HGPT/HGMT: %r' % raw[:4])
    hast = len(raw) >= 4 and raw[:4] == b'HGPT'
    hs, nrec, nbnd, ver = struct.unpack_from('<HHHH', raw, 4)
    meta.update(magic=raw[:4].decode('latin1'), header_size=hs, record_count=nrec,
                bounds_count=nbnd, version_word=ver)
    # ---- record table (FUN_0012ff90) ----
    extra = raw[12:hs]
    off = 0
    recs = []
    flag = ver & 0xff
    for r in range(nrec):
        rid, cnt, aux = struct.unpack_from('<IHH', extra, off)
        if flag == 1:
            nm = extra[off + 8:off + 16]
            off += 16
        else:
            nm = b''
            off += 8
        ents = [struct.unpack_from('<HHHH', extra, off + 8 * k) for k in range(cnt)]
        off += 8 * cnt
        recs.append({'id': rid, 'count': cnt, 'aux': aux,
                     'name': nm.split(b'\0')[0].decode('latin1', 'replace'),
                     'entries': [tuple(e) for e in ents]})
    meta['records'] = recs
    data = raw[hs:]
    # ---- PP header (FUN_0010a628 / 0x10a930) ----
    pp = data[:2]
    psm, cpsm, w, h = struct.unpack_from('<BBHH', data, 2)
    meta.update(pp_magic=pp.decode('latin1'), psm=psm, cpsm=cpsm, width=w, height=h)
    if pp == b'PP':
        mip = 0
        meta['pp_header_size'] = 8
        meta['mip'] = 0
        off1 = 8
        psm1, w1, h1 = psm, w, h
        meta['psm1'], meta['w1'], meta['h1'] = psm1, w1, h1
        meta['pixel_offset'] = off1
        meta['ppd1'] = None
        if psm in (0x13, 0x14):
            exp = (16, 16) if psm == 0x13 else (8, 2)
            meta['clut'] = {'psm': cpsm, 'w': exp[0], 'h': exp[1], 'offset': off1 + pixsize(w, h, psm),
                            'data_size': pixsize(exp[0], exp[1], cpsm)}
        else:
            meta['clut'] = None
    else:
        if pp == b'pP':
            mip = data[8]
            off1 = 16
            meta['pp_header_size'] = 16
        elif pp == b'Pp':
            mip = 0
            off1 = 8
            meta['pp_header_size'] = 8
        else:
            raise ValueError('bad PP magic %r' % pp)
        meta['mip'] = mip
        if data[off1:off1 + 3] != b'PPD':
            raise ValueError('missing PPD1')
        psm1, w1, h1 = struct.unpack_from('<BHH', data, off1 + 3)
        ps1 = pixsize(w1, h1, psm1)
        meta['ppd1'] = {'offset': off1, 'psm': psm1, 'w': w1, 'h': h1, 'data_offset': off1 + 8, 'data_size': ps1}
        meta['psm1'], meta['w1'], meta['h1'] = psm1, w1, h1
        meta['pixel_offset'] = off1 + 8
        offc = off1 + 8 + ps1
        if psm in (0x13, 0x14):
            if data[offc:offc + 3] != b'PPD':
                raise ValueError('missing PPD2')
            psm2, w2, h2 = struct.unpack_from('<BHH', data, offc + 3)
            exp = (16, 16) if psm == 0x13 else (8, 2)
            if (psm2, w2, h2) != (cpsm, exp[0], exp[1]):
                raise ValueError('PPD2 mismatch: %#x %dx%d vs cpsm %#x %dx%d' % (psm2, w2, h2, cpsm, exp[0], exp[1]))
            meta['clut'] = {'psm': psm2, 'w': w2, 'h': h2, 'offset': offc + 8,
                            'data_size': pixsize(w2, h2, psm2)}
        else:
            meta['clut'] = None
    # ---- pixel data / palette ----
    pixsize1 = pixsize(w1, h1, psm1)
    pix = data[meta['pixel_offset']:meta['pixel_offset'] + pixsize1]
    if len(pix) != pixsize1:
        raise ValueError('truncated pixel data')
    palette = None
    indexed = None
    if meta['clut'] is not None:
        c = meta['clut']
        cl_raw = data[c['offset']:c['offset'] + c['data_size']]
        n = c['w'] * c['h']
        if c['psm'] in (0, 0x30):
            pal = np.frombuffer(cl_raw, np.uint8).reshape(n, 4).copy()
        elif c['psm'] in (2, 10, 0x32, 0x3a):
            words = np.frombuffer(cl_raw, '<u2').astype(np.uint32)
            r = (words & 31) * 255 // 31
            g = ((words >> 5) & 31) * 255 // 31
            b = ((words >> 10) & 31) * 255 // 31
            a = np.where((words >> 15) & 1, 128, 0).astype(np.uint32)
            pal = np.stack([r, g, b, a], axis=1).astype(np.uint8)
        else:
            raise ValueError('unsupported CLUT psm %#x' % c['psm'])
        palette = pal
        # effective CLUT count for PSMT4 is 16 (8x2), PSMT8 256 (16x16)
        kind, arr = _simulate(pix, psm1, w1, h1, psm, w, h)
        indexed = arr
        rgb = pal[np.minimum(indexed, len(pal) - 1)].astype(np.uint16)
        rgb[:, :, 3] = np.minimum(rgb[:, :, 3] * 2, 255)
        img = Image.fromarray(rgb.astype(np.uint8), 'RGBA')
    else:
        kind, arr = _simulate(pix, psm1, w1, h1, psm, w, h)
        if kind == 'idx':
            # indexed format without CLUT (not observed)
            indexed = arr
            img = Image.fromarray(arr, 'L')
        else:
            rgb = arr.copy()
            if psm in (0, 0x30):
                # TCC=0: alpha is not used; keep RGB opaque
                rgb[:, :, 3] = 255
            img = Image.fromarray(rgb, 'RGBA')
    meta['kind'] = 'indexed' if indexed is not None else 'direct'
    return img, indexed, palette, meta


if __name__ == '__main__':
    import sys, pathlib
    for p in sys.argv[1:]:
        img, idx, pal, meta = decode(pathlib.Path(p).read_bytes())
        print(p, meta['width'], meta['height'], meta['psm'], meta['magic'], 'records', len(meta['records']))
        img.save(str(pathlib.Path(p).with_suffix('.png')))
