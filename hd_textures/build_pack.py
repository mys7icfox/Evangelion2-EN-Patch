"""Build the 2x texture pack for the HD ISO from your own game.

  python build_pack.py <hd.iso> <2x model.pth> <PCSX2 textures folder>/SLPS-25299/replacements [--font ZenOldMincho-Bold.ttf] [--only TEXT]

Reads every texture from the ISO, enlarges it once with the model and saves it under the name PCSX2 looks for. Run it again after an
interruption: finished textures are skipped. --font is the font for dialogue. --only limits it to files whose path contains
TEXT, for example --only TITLE."""
import argparse
import hashlib
import os
import struct
import sys
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

import font
import hgpt
import names

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'py_scripts'))
import iso_patch  # noqa: E402

PAD = 16                                        # extra border, so the model sees something beyond the edge
TILE, OVERLAP, STEP = 448, 32, 64
TILED = ('/MAP', '/BTL/GEO', '/BTL/NEW')        # ground and wall textures that repeat


# ---- reading
def unpack(b):
    "texture, archive or size-prefixed raw deflate stream -> raw data or None"
    if b[:4] in (b'HGAR', b'HGPT', b'HGMT'):
        return b
    try:
        z = zlib.decompressobj(-15)
        r = z.decompress(b[4:])
        return r if z.eof and len(r) == struct.unpack_from('<I', b)[0] else None
    except (zlib.error, struct.error):
        return None


def walk(b, path, found):
    r = unpack(b)
    if r is None:
        return
    if r[:4] == b'HGAR':
        for o in struct.unpack_from('<%dI' % struct.unpack_from('<H', r, 6)[0], r, 8):
            size = struct.unpack_from('<I', r, o + 16)[0]
            walk(r[o + 20:o + 20 + size], path, found)
    elif r[:4] in (b'HGPT', b'HGMT'):
        found.setdefault(hashlib.sha1(r).digest(), (r, []))[1].append(path)


def read_iso(path, only):
    found, fonts = {}, []
    with open(path, 'rb') as f:
        for p, (lba, size, _) in iso_patch.scan(f).items():
            if size > 50_000_000 or only.upper() not in p:
                continue
            f.seek(lba * 2048)
            b = f.read(size)
            if p.endswith('.HFT'):
                fonts.append(b)
            else:
                walk(b, p, found)
    return list(found.values()), fonts


def pixels(t):
    "RGBA of the visible part; alpha stays on the PS2 scale (128 = opaque)"
    if names.mip_count(t):
        return t.clut[names.mip_levels(t)[0][0]].astype(np.uint8)
    return (t.clut[t.idx] if t.idx is not None else t.rgba)[:t.h, :t.w].astype(np.uint8)


# ---- enlarging
class Model:
    def __init__(self, path):
        import torch
        from spandrel import ModelLoader
        self.torch, self.cuda = torch, torch.cuda.is_available()
        self.net = ModelLoader(device='cuda' if self.cuda else 'cpu').load_from_file(path).eval()
        if self.net.scale != 2:
            raise SystemExit('this needs a 2x model')
        self.type = torch.float16 if self.cuda and self.net.supports_half else torch.float32
        self.net.to(self.type)

    def tile(self, x):
        "few different sizes, because every new size costs the GPU time"
        h, w = x.shape[2:]
        H, W = -(-h // STEP) * STEP, -(-w // STEP) * STEP
        if H * W > TILE * TILE * .6:
            H = W = TILE
        x = self.torch.nn.functional.pad(x, (0, W - w, 0, H - h), mode='replicate')
        return self.net(x)[..., :h * 2, :w * 2]

    def __call__(self, img):
        torch = self.torch
        h, w = img.shape[:2]
        with torch.inference_mode():
            x = torch.from_numpy(np.ascontiguousarray(img)).to(self.net.device).permute(2, 0, 1)[None].to(self.type) / 255
            if h <= TILE and w <= TILE:
                y = self.tile(x)
            else:
                y = x.new_zeros((1, 3, h * 2, w * 2))
                s = TILE - 2 * OVERLAP
                for t in range(0, h, s):
                    for l in range(0, w, s):
                        a, b = max(0, t - OVERLAP), max(0, l - OVERLAP)
                        c, d = min(h, t + s), min(w, l + s)
                        r = self.tile(x[..., a:c + OVERLAP, b:d + OVERLAP])
                        y[..., t * 2:c * 2, l * 2:d * 2] = r[..., (t - a) * 2:(c - a) * 2, (l - b) * 2:(d - b) * 2]
            y = y.float()
            if not torch.isfinite(y).all():
                raise SystemExit('the model returned invalid numbers')
            return (y.clamp(0, 1) * 255 + .5).byte()[0].permute(1, 2, 0).cpu().numpy()


def bleed(a):
    "give fully transparent pixels the colour of the nearest visible one, or edges get a dark fringe"
    hidden = (a[..., 3] < 4).astype(np.uint8)
    rgb = a[..., :3].copy()
    if hidden.any() and not hidden.all():
        label = cv2.distanceTransformWithLabels(hidden, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)[1]
        ys, xs = np.where(hidden == 0)
        colour = np.zeros((label.max() + 1, 3), np.uint8)
        colour[label[ys, xs]] = rgb[ys, xs]
        rgb[hidden > 0] = colour[label[hidden > 0]]
    return rgb


def enlarge(model, a, tiled):
    border = cv2.BORDER_WRAP if tiled else cv2.BORDER_REPLICATE

    def pad(x): return cv2.copyMakeBorder(x, PAD, PAD, PAD, PAD, border)
    inner = slice(2 * PAD, -2 * PAD)
    src = pad(bleed(a))
    big = model(src).astype(np.float32)
    # keep the original's colours: add back whatever the model changed in the large
    small = cv2.resize(big, (src.shape[1], src.shape[0]), interpolation=cv2.INTER_AREA)
    drift = cv2.GaussianBlur(src.astype(np.float32) - small, (0, 0), 2.5)
    big += cv2.resize(drift, (big.shape[1], big.shape[0]), interpolation=cv2.INTER_LINEAR)
    rgb = np.clip(big[inner, inner] + .5, 0, 255).astype(np.uint8)
    alpha = a[..., 3]
    if alpha.min() == alpha.max():
        al = np.full(rgb.shape[:2], alpha.min(), np.uint8)
    else:
        al = model(cv2.merge([pad(np.minimum(alpha.astype(int) * 2, 255).astype(np.uint8))] * 3))[inner, inner, 0].astype(np.float32)
        al = np.where(al < 5, 0, np.where(al > 250, 255, al))
        al = np.clip(al * (128 / 255) + .5, 0, max(128, int(alpha.max()))).astype(np.uint8)
    return np.dstack([rgb[..., ::-1], al])      # BGRA for OpenCV


def save(path, img):
    tmp = path.with_suffix('.tmp.png')
    if not cv2.imwrite(str(tmp), img, [cv2.IMWRITE_PNG_COMPRESSION, 2]):
        raise OSError('cannot write %s' % path)
    os.replace(tmp, path)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('iso')
    p.add_argument('model')
    p.add_argument('out', type=Path)
    p.add_argument('--font', help='serif font for dialogue text')
    p.add_argument('--only', default='')
    o = p.parse_args()
    if o.font and not Path(o.font).exists():
        raise SystemExit('font not found: %s' % o.font)
    o.out.mkdir(parents=True, exist_ok=True)
    print('reading the ISO ...')
    textures, fonts = read_iso(o.iso, o.only)
    for f in fonts:
        name, img = font.replacement(f, o.font)
        save(o.out / (name + '.png'), img)
    print(len(textures), 'textures and', len(fonts), 'fonts')
    model = Model(o.model)
    skipped, start, jobs = 0, time.time(), []
    with ThreadPoolExecutor(4) as pool:
        for i, (raw, where) in enumerate(textures, 1):
            try:
                t = hgpt.parse(raw)
            except (ValueError, struct.error, KeyError) as e:
                skipped += 1
                print('skipped a texture in', where[0], e)
                continue
            files = [o.out / (n + '.png') for n in names.names(t)]
            if all(f.exists() for f in files):
                continue
            a = pixels(t)
            tiled = any(w.startswith(TILED) for w in where) and not t.w & t.w - 1 and not t.h & t.h - 1
            big = enlarge(model, a, tiled)
            for k, f in enumerate(files):
                img = big
                if t.fmt == 1:                  # 24-bit: see names.direct
                    img = big.copy()
                    lit = cv2.resize(a[..., :3].any(-1).astype(np.float32), (2 * t.w, 2 * t.h), interpolation=cv2.INTER_LINEAR)
                    img[..., 3] = np.where(lit >= .5, 128, 0) if k == 0 else 0
                jobs.append(pool.submit(save, f, img))
            while len(jobs) > 40:
                jobs.pop(0).result()
            if i % 100 == 0:
                print('%d of %d, %.0f s' % (i, len(textures), time.time() - start), flush=True)
        for j in jobs:
            j.result()
    print('done, %.0f s, %d skipped' % (time.time() - start, skipped))


if __name__ == '__main__':
    main()
