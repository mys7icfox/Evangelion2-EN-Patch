"""File names PCSX2 (2.x) gives to the game's textures, computed from the textures themselves, so nothing has to be dumped by playing.

  <hash of the pixels>[-<hash of the palette>][-r<width>x<height>]-<format, log2 width, log2 height, TEXA>.png

The hash is XXH3-64 over the texture as it lies in video memory (256-byte blocks). A texture with a REGION_CLAMP limit, or one smaller
than a block, is hashed as plain rows of pixels instead. The -r part is the limit that patch_iso.py makes the game send."""
import struct

import numpy as np
import xxhash

import hgpt

BLOCK = {4: (32, 16, 512), 8: (16, 16, 256), 32: (8, 8, 64)}    # width, height, pixels


def log2(n): return max(0, int(n - 1).bit_length())
def xxh(b): return xxhash.xxh3_64_intdigest(b)
def palette_hash(clut): return xxh(np.ascontiguousarray(clut).astype(np.uint8).tobytes())


def blocks(img, bpp):
    "index image -> bytes in video memory order, block after block"
    bw, bh, _ = BLOCK[bpp]
    h, w = img.shape
    order = hgpt._page(bpp)[:bh, :bw].ravel()
    a = img.reshape(h // bh, bh, w // bw, bw).transpose(0, 2, 1, 3).reshape(-1, bh * bw)
    o = np.empty_like(a)
    o[:, order] = a
    return ((o[:, 0::2] | o[:, 1::2] << 4).astype(np.uint8) if bpp == 4 else o).tobytes()


def crop(idx, w, h):
    o = np.zeros((h, w), np.uint8)
    p = idx[:h, :w]
    o[:p.shape[0], :p.shape[1]] = p
    return o


def limits(t, smallest):
    "2^n size and the part of it that is really used (0 = all)"
    tw, th = (max(smallest, 1 << log2(n)) for n in (t.w, t.h))
    return tw, th, t.w if t.w < tw else 0, t.h if t.h < th else 0


def indexed(t):
    tw, th, rw, rh = limits(t, 16)
    bw = BLOCK[t.bpp][0]
    bits = t.fmt | log2(tw) << 6 | log2(th) << 10
    pal = palette_hash(t.clut)
    if not rw and tw >= bw:                     # whole blocks, also when only the height is limited
        img = blocks(crop(t.idx, tw, -(-(rh or th) // 16) * 16), t.bpp)
    else:
        img = crop(t.idx, rw or tw, rh or th).tobytes()
    size = '-r%dx%d' % (rw, rh) if rw or rh else ''
    return '%x-%x%s-%08x' % (xxh(img), pal, size, bits)


# ---- textures with smaller copies of themselves (mipmaps); all levels are hashed one after the other
def mip_count(t):
    return struct.unpack_from('<H', t.raw, t.pp + 8)[0] if t.idx is not None and t.raw[:4] == b'HGPT' else 0


def mip_levels(t):
    "[(index image, bytes that PCSX2 hashes)]: rebuild video memory after the game's 32-bit upload and read each level back from it"
    src = np.frombuffer(t.raw, np.uint32, t.sw * t.sh, t.data).reshape(t.sh, t.sw)
    page = hgpt._page(32)
    y, x = np.mgrid[0:t.sh, 0:t.sw]
    mem = np.zeros(-(-t.sh // 32) * (t.sw // 64) * 2048, np.uint32)
    mem[(y // 32 * (t.sw // 64) + x // 64) * 2048 + page[y % 32, x % 64]] = src
    mem = mem.view(np.uint8)

    page = hgpt._page(t.bpp)
    ph, pw = page.shape
    bw, bh, _ = BLOCK[t.bpp]
    per = 8 // t.bpp                            # pixels in a byte
    w, h, base, out = t.w, t.h, 0, []
    for _ in range(mip_count(t) + 1):
        y, x = np.mgrid[0:max(h, bh), 0:max(w, bw)]
        width = -(-w // 64) + 1 & ~1            # buffer width in units of 64 pixels, always even
        at = (y // ph * max(1, width * 64 // pw) + x // pw) * 8192 * per + page[y % ph, x % pw] + base * 256 * per
        v = mem[at // per]
        img = (v >> 4 * (at % per) & 15 if per == 2 else v)[:h, :w].copy()
        if w < bw or h < bh:
            data = img.tobytes()
        else:
            data = b''.join(mem[int(at[b, a]) // per & ~255:][:256].tobytes() for b in range(0, h, bh) for a in range(0, w, bw))
        out.append((img, data))
        base += -(-w // pw) * -(-h // (64 if t.bpp == 8 else 128)) * 32
        w, h = max(1, w + 1 >> 1), max(1, h + 1 >> 1)
    return out


def mipmapped(t):
    return '%x-%x-%08x' % (xxh(b''.join(d for _, d in mip_levels(t))), palette_hash(t.clut), t.fmt | log2(t.w) << 6 | log2(t.h) << 10)


# ---- 24 and 32-bit textures
def direct(t):
    """24-bit textures get their alpha from the TEXA register. The game sets it to 0x80 with black transparent; the second name is for
    a cleared register."""
    tw, th, rw, rh = limits(t, 8)
    size = '-r%dx%d' % (rw, rh) if rw or rh else ''
    out = []
    for alpha in (0x80, 0) if t.fmt == 1 else (None,):
        bits = t.fmt | log2(tw) << 6 | log2(th) << 10
        a = t.rgba[:t.h, :t.w].astype(np.uint8).copy()
        if alpha is not None:
            a[..., 3] = np.where(a[..., :3].any(-1), alpha, 0)
            bits |= 0x80 << 15 | 1 << 23 | 0x80 << 24 if alpha else 0
        elif not rw:                            # 32-bit: whole blocks
            h = -(-(rh or th) // 8) * 8
            f = np.zeros((h, tw, 4), np.uint8)
            s = t.rgba[:h, :tw]
            f[:s.shape[0], :s.shape[1]] = s
            f = f.reshape(h // 8, 8, tw // 8, 8, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 64, 4)
            a = np.empty_like(f)
            a[:, hgpt._page(32)[:8, :8].ravel()] = f
        out.append('%x%s-%08x' % (xxh(a.tobytes()), size, bits))
    return out


def names(t):
    if t.idx is None:
        return direct(t)
    return [mipmapped(t) if mip_count(t) else indexed(t)]
