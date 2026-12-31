"""The font image of the HD ISO: the characters of patch_iso.CHARS in a fixed order, and the same image with letters drawn from real
fonts at SCALE times the size. Every letter is fitted to the box its 1-bit original fills, so spacing and line breaks stay the same."""
import struct
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import names
from patch_iso import CHARS

SCALE = 6
RANGES = [(32, 128, 0), (160, 224, 3), (33088, 33984, 5), (34624, 34720, 27), (34944, 39040, 30)]    # codes -> row of 32 glyphs
WINDOWS = 'C:/Windows/Fonts/'
# characters whose usual shape differs from the one in the game's font
SHAPE = {"'": '\u2019', '"': '\u201d', '-': '\u2212', '~': '\uff5e', '^': '\uff3e', '\\': '\uffe5', '*': '\uff0a', ';': '\uff1a'}


def cells(hft):
    "[(code, x, y, 1-bit glyph)] as the game draws them into its 256x512 image"
    n = struct.unpack_from('<H', hft, 8)[0]
    w, h = hft[6], hft[7]
    size = w * h + 7 >> 3
    data = 10 + 4 * n
    extra = dict(struct.iter_unpack('<HH', hft[10:data]))
    out = []
    for slot, code in enumerate(c for a, b in CHARS for c in range(a, b + 1)):
        g = extra.get(code)
        if g is None:
            k, row = next((code - a, r) for a, b, r in RANGES if a <= code < b)
            g = row * 32 + k - (k + 0x40 >> 8) * 0x40
        bits = np.unpackbits(np.frombuffer(hft, np.uint8, size, data + g * size))[:w * h].reshape(h, w)
        out.append((code, slot % (256 // w) * w, slot // (256 // w) * h, bits))
    return out


def smooth(g):
    "from the pixels alone: round the corners at 8x (EPX, three times), soften the edge, scale. Used when no font has the character"
    a = np.pad(g, 2)
    for _ in range(3):
        u = np.pad(a, 1)
        up, right, left, down = u[:-2, 1:-1], u[1:-1, 2:], u[1:-1, :-2], u[2:, 1:-1]
        o = np.repeat(np.repeat(a, 2, 0), 2, 1)
        o[0::2, 0::2] = np.where((left == up) & (left != down) & (up != right), up, a)
        o[0::2, 1::2] = np.where((up == right) & (up != left) & (right != down), right, a)
        o[1::2, 0::2] = np.where((down == left) & (down != right) & (left != up), left, a)
        o[1::2, 1::2] = np.where((right == down) & (right != up) & (down != left), down, a)
        a = o
    f = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 2.6)
    f = np.clip((f - .5) * 2.2 + .5, 0, 1)[16:-16, 16:-16]
    return cv2.resize(f, (g.shape[1] * SCALE, g.shape[0] * SCALE), interpolation=cv2.INTER_AREA)


def drawn(font, char, g):
    "the character from a real font, stretched to the box that the 1-bit glyph g fills"
    im = Image.new('L', (2400, 2400))
    ImageDraw.Draw(im).text((500, 1700), char, fill=255, font=font, anchor='ls')
    a = np.asarray(im)
    ys, xs = np.where(a > 127)
    if not len(ys):
        return None
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    ys, xs = np.where(g)
    y0, x0, y1, x1 = (int(v) * SCALE for v in (ys.min(), xs.min(), ys.max() + 1, xs.max() + 1))
    out = np.zeros((g.shape[0] * SCALE, g.shape[1] * SCALE), np.float32)
    out[y0:y1, x0:x1] = cv2.resize(a, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return out


def glyph(code, g, serif, letters):
    char = chr(code) if code < 128 else bytes([code >> 8, code & 255]).decode('cp932')
    alnum = 48 <= code <= 57 or 65 <= code <= 90 or 97 <= code <= 122 or 0x824f <= code <= 0x829a
    char = SHAPE.get(char, char)
    wide = chr(ord(char) + 0xfee0) if 33 <= ord(char) <= 126 else char
    font = letters
    if serif and 48 <= code <= 57:              # the dialogue font has sans-serif digits
        font = ImageFont.truetype(WINDOWS + 'arial.ttf', 1200)
    shapes = [char if serif else wide] if alnum else [char, wide]
    best = None
    for c in shapes:
        a = drawn(font, c, g)
        if a is None:
            continue
        off = np.abs(cv2.resize(a, g.shape[::-1], interpolation=cv2.INTER_AREA) - g).sum() / g.sum()
        if best is None or off < best[0]:
            best = off, a
    return best[1] if best and best[0] < .95 else smooth(g)


def replacement(hft, mincho=None):
    "-> name, BGRA image. mincho = path of the font for dialogue; without it (or without Windows' fonts) letters are only smoothed"
    chars = cells(hft)
    serif = hft[6] == 22                        # MINCHO.HFT has 22x22 cells, GOTHIC.HFT 16x16
    path = mincho if serif else WINDOWS + 'msgothic.ttc'
    letters = ImageFont.truetype(str(path), 1200) if path and Path(path).exists() and Path(WINDOWS + 'arial.ttf').exists() else None
    img, big = np.zeros((512, 256), np.uint8), np.zeros((512 * SCALE, 256 * SCALE), np.float32)
    for code, x, y, g in chars:
        h, w = g.shape
        img[y:y + h, x:x + w] = g * 15
        if g.any():
            big[y * SCALE:(y + h) * SCALE, x * SCALE:(x + w) * SCALE] = glyph(code, g, serif, letters) if letters else smooth(g)
    palette = np.zeros((16, 4), np.uint8)
    palette[15] = 128
    alpha = (big * 128 + .5).clip(0, 128).astype(np.uint8)
    return '%x-%x-00002614' % (names.xxh(names.blocks(img, 4)), names.palette_hash(palette)), np.dstack([np.full_like(alpha, 128)] * 3 + [alpha])
