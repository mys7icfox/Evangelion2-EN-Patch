"""Redraw the translated labels (menus, title cards, battle HUD, status screens, credits) at five times the size.

  python labels.py <2x model.pth> <PCSX2 textures folder>/SLPS-25299/replacements [--image-text FOLDER]

Run it after build_pack.py. It needs the image_text folder with its jp folder, so run image_text/build.py once before. The art scripts
there draw all labels from fonts. This script runs them again and records two pictures for every texture: the background without any text,
and the text alone at five times the size. The background is then enlarged with the model like the rest of the pack, and the sharp text
goes on top. Textures whose text is painted into a photo in perspective keep the version from build_pack.py."""
import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

SCALE = 5
STEPS = [['telops'], ['cards/make'], ['menus/make'], ['battle/make'], ['status/make'], ['signs/make', 'signs/fix', 'signs/fix2', 'signs/fix3']]
HERE = Path(__file__).resolve().parent


# ---- part 1: run the art scripts of image_text and record the layers
class Mask(np.ndarray):
    "coverage mask that can also give itself at SCALE times the size. The big one is only made when it is asked for"
    def __array_finalize__(self, _): self.make = None

    def __array_ufunc__(self, ufunc, method, *args, out=None, **kw):
        low = [np.asarray(x) if isinstance(x, Mask) else x for x in args]
        if out is not None:
            kw['out'] = tuple(np.asarray(o) if isinstance(o, Mask) else o for o in out)
        r = getattr(ufunc, method)(*low, **kw)
        masks = [x for x in args if isinstance(x, Mask)]
        if method != '__call__' or out is not None or not isinstance(r, np.ndarray) or any(x.make is None or x.shape != r.shape for x in masks):
            return r
        return mask(r, lambda: ufunc(*(x.big() if isinstance(x, Mask) else blocks(x) if np.ndim(x) >= 2 else x for x in args), **kw))

    def big(self): return np.asarray(self.make(), np.float32)

    def __getitem__(self, key):
        r = np.asarray(self)[key]
        keys = key if isinstance(key, tuple) else (key,)
        if self.make is None or self.ndim != 2 or not isinstance(r, np.ndarray) or not all(isinstance(k, slice) for k in keys):
            return r

        def scaled(k, n):
            a, b, step = k.indices(n)
            if step == 1:
                return slice(a * SCALE, b * SCALE)
            assert step == -1 and a == n - 1
            return slice(None, None, -1)
        ks = tuple(scaled(k, n) for k, n in zip(keys + (slice(None),) * (2 - len(keys)), self.shape))
        return mask(r, lambda make=self.make: make()[ks])

    def transpose(self, *axes):
        r = np.asarray(self).transpose(*axes)
        return mask(r, (lambda make=self.make: make().T) if self.make and self.ndim == 2 else None)

    def astype(self, *a, **kw):
        r = np.asarray(self).astype(*a, **kw)
        return mask(r, self.make) if self.make and r.dtype.kind == 'f' else r

    def copy(self, *_): return mask(np.asarray(self).copy(), self.make)


def mask(a, make):
    m = a.view(Mask)
    m.make = make
    return m


def blocks(a): return np.repeat(np.repeat(a, SCALE, 0), SCALE, 1)
def blur(a, r): return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), r * SCALE)


def record(root, layers, steps):
    root = Path(root)
    sys.path.insert(0, str(root / 'lib'))
    import art
    import render
    Art, draw_block = art.Art, render.block
    make, write, store = Art.__init__, Art.text, Art.save

    def dump(sha, bg, text):
        np.savez(Path(layers) / sha, bg=np.asarray(bg).clip(0, 255).round().astype(np.uint8),
                 text=(np.asarray(text).clip(0, 1) * 255 + .5).astype(np.uint8))

    def block(W, H, lines, cap, box, big=1.0, **kw):
        low, info = draw_block(W, H, lines, cap, box, big=big, **kw)

        def large():
            k = {n: v * SCALE if n in ('track', 'embolden') else v for n, v in kw.items()}
            old, render.SS = render.SS, 2
            try:
                return draw_block(W * SCALE, H * SCALE, lines, cap * SCALE, tuple(b * SCALE for b in box), big=big, **k)[0]
            finally:
                render.SS = old
        return mask(low, large), info

    def start(a, id):
        make(a, id)
        a.bg, a.seen, a.layer = a.c.copy(), a.c.copy(), None
        Art.last = a

    def follow(a):
        "whatever changed since the last label was not text: it belongs to the background, and covers text below it"
        changed = (a.c != a.seen).any(2)
        a.bg[changed] = a.c[changed]
        if a.layer is not None:
            a.layer[blocks(changed)] = 0
        a.seen = a.c.copy()

    def lay(a, m, colour):
        if a.layer is None:
            a.layer = np.zeros((a.H * SCALE, a.W * SCALE, 4), np.float32)
        colour = np.asarray(colour, np.float32)
        if colour.ndim == 3:
            colour = cv2.resize(colour, (a.W * SCALE, a.H * SCALE), interpolation=cv2.INTER_LINEAR)
        cover = np.asarray(m, np.float32) * ((colour[..., 3] if colour.shape[-1] == 4 else 255.) / 255.)
        a.layer *= (1 - cover)[..., None]
        a.layer[..., :3] += colour[..., :3] / 255 * cover[..., None]
        a.layer[..., 3] += cover

    def text(a, txt, box, cap, colour, **kw):
        follow(a)
        info = write(a, txt, box, cap, colour, **kw)
        outline, shadow, glow = (kw.pop(k, None) for k in ('outline', 'shadow', 'glow'))
        rot, gamma = kw.pop('rot', 0), kw.pop('gamma', .9)
        x0, y0, x1, y1 = map(int, box)
        at, big = (slice(y0, y1), slice(x0, x1)), (slice(y0 * SCALE, y1 * SCALE), slice(x0 * SCALE, x1 * SCALE))
        if rot in (90, -90):
            w, h = x1 - x0, y1 - y0
            m = block(h, w, txt.split('\n'), cap, (0, 0, h, w), **kw)[0]
            low, M = np.zeros((a.H, a.W)), np.zeros((a.H * SCALE, a.W * SCALE), np.float32)
            low[at], M[big] = np.rot90(np.asarray(m), rot // 90), np.rot90(m.big(), rot // 90)
        else:
            m = block(a.W, a.H, txt.split('\n'), cap, box, **kw)[0]
            low, M = np.array(np.asarray(m)), np.array(m.big())
            if rot == 180:
                low[at], M[big] = low[at][::-1, ::-1].copy(), M[big][::-1, ::-1].copy()
        M = M ** gamma
        if glow:
            lay(a, np.clip(blur(M, glow[1]) * glow[2], 0, 1), glow[0])
        if shadow:
            s = np.roll(M, (int(shadow[2]) * SCALE, int(shadow[1]) * SCALE), (0, 1))
            lay(a, blur(s, shadow[3]) if shadow[3] else s, shadow[0])
        if outline:
            n = max(1, round(outline[1] * SCALE))
            lay(a, cv2.dilate(M, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1,) * 2)), outline[0])
        lay(a, M, colour(low ** gamma) if callable(colour) else colour)
        a.seen = a.c.copy()
        return info

    def save(a, *args, **kw):
        follow(a)
        err = store(a, *args, **kw)
        old = Path(layers) / (a.x['sha'] + '.npz')
        if a.layer is not None and a.layer[..., 3].max() > .05:
            dump(a.x['sha'], a.bg, a.layer)
        else:
            old.unlink(missing_ok=True)
        return err

    render.block, Art.__init__, Art.text, Art.save = block, start, text, save

    # the two kinds of cards write their textures themselves
    def flat(rgb, alpha): return np.dstack([np.asarray(rgb, np.float32) * alpha[..., None], alpha])

    def telop(x, t, M, bg, fg):
        back = np.zeros((t.h, t.w, 4))
        back[:] = bg * [1, 1, 1, 255 / 128]
        m = M.big()
        dump(x['sha'], back, flat(np.broadcast_to(np.asarray(fg, float)[:3] / 255, m.shape + (3,)), m))

    def cards(g):
        import renderlib
        place0, gray0, alpha0, over0 = renderlib.place, renderlib.gray_export, renderlib.alpha_export, g['composite_over']

        def place(M, bb, x, y, W, H, mode='min'):
            low, where = place0(np.asarray(M), bb, x, y, W, H, mode)

            def large():
                out = np.zeros((H * SCALE, W * SCALE), np.float32)
                x0, y0, x1, y1 = (v * SCALE for v in bb)
                c, X, Y = M.big()[y0:y1, x0:x1], round(x) * SCALE, round(y) * SCALE
                l, t = max(0, -X), max(0, -Y)
                r, b = min(c.shape[1], W * SCALE - X), min(c.shape[0], H * SCALE - Y)
                out[Y + t:Y + b, X + l:X + r] = c[t:b, l:r]
                return out
            return mask(low, large), where

        def gray(a, M, extra=''):
            gray0(a, np.asarray(M))
            m = M.big()
            dump(a.x['sha'], np.zeros((a.H, a.W, 4)), flat(np.repeat(m[..., None], 3, 2), (m > .01).astype(np.float32)))

        def alpha(a, M):
            alpha0(a, np.asarray(M))
            m, back = M.big(), np.full((a.H, a.W, 4), 255.)
            back[..., 3] = 0
            dump(a.x['sha'], back, flat(np.ones(m.shape + (3,)), m))

        def over(c, rect, L, glow, color=(255, 255, 255)):
            a = Art.last
            follow(a)
            over0(c, rect, np.asarray(L), glow, color)
            x, y, w, h = (v * SCALE for v in rect)
            line = L.big()
            for m, col in (np.clip(blur(line, glow[1]) * glow[2], 0, 1), glow[0]), (line, color):
                full = np.zeros((a.H * SCALE, a.W * SCALE), np.float32)
                full[y:y + h, x:x + w] = m
                lay(a, full, col)
            a.seen = a.c.copy()
        g.update(place=place, gray_export=gray, alpha_export=alpha, composite_over=over)

    hooks = {'telops': ('t.idx=idx;return t,info', 't.idx=idx;TELOP(x,t,M,bg,fg);return t,info'),
             'cards/make': ("if __name__=='__main__':", "CARDS(globals())\nif __name__=='__main__':")}
    for step in steps:
        p = root / 'art' / (step + '.py')
        os.chdir(p.parent)
        sys.path.insert(0, str(p.parent))
        sys.argv = [str(p)]
        code = p.read_text(encoding='utf-8')
        if step in hooks:
            old, new = hooks[step]
            if code.count(old) != 1:
                raise SystemExit('%s has changed, labels.py needs an update' % p)
            code = code.replace(old, new)
        exec(compile(code, str(p), 'exec'), {'__name__': '__main__', '__file__': str(p), 'TELOP': telop, 'CARDS': cards})


# ---- part 2: enlarge the backgrounds and put the text on top
def compose(root, layers, model, out):
    import build_pack
    import hgpt
    import names
    net, count = build_pack.Model(model), 0
    for f in sorted(Path(layers).glob('*.npz')):
        z = np.load(f)
        t = hgpt.parse((Path(root) / 'out/tex' / (f.stem + '.hgpt')).read_bytes())
        back = z['bg'].astype(np.float32)
        back[..., 3] = np.round(back[..., 3] * 128 / 255)
        back = build_pack.enlarge(net, back.astype(np.uint8), False).astype(np.float32)[..., [2, 1, 0, 3]]
        back[..., 3] = np.minimum(back[..., 3] * 255 / 128, 255)
        back[..., :3] *= back[..., 3:] / 255
        size = t.w * SCALE, t.h * SCALE
        text = z['text'].astype(np.float32)
        o = text + cv2.resize(back, size, interpolation=cv2.INTER_CUBIC).clip(0, 255) * (1 - text[..., 3:] / 255)
        alpha = o[..., 3:]
        rgb = np.where(alpha > .5, o[..., :3] * 255 / np.maximum(alpha, 1), 0)
        o = np.dstack([rgb, alpha * 128 / 255]).clip(0, 255).round().astype(np.uint8)
        img = np.dstack([build_pack.bleed(o)[..., ::-1], o[..., 3]])
        for k, name in enumerate(names.names(t)):
            if t.fmt == 1:                      # 24-bit: black is transparent, see names.direct
                lit = cv2.resize(t.rgba[:t.h, :t.w, :3].any(-1).astype(np.float32), size, interpolation=cv2.INTER_LINEAR)
                img[..., 3] = np.where(lit >= .5, 128, 0) if k == 0 else 0
            build_pack.save(out / (name + '.png'), img)
        count += 1
    print('done,', count, 'textures')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('model')
    p.add_argument('out', type=Path)
    p.add_argument('--image-text', type=Path, default=HERE.parent / 'image_text')
    o = p.parse_args()
    root = o.image_text.resolve()
    if not (root / 'jp').is_dir():
        raise SystemExit('%s is missing: run image_text/build.py first' % (root / 'jp'))
    (root / 'out/tex').mkdir(parents=True, exist_ok=True)
    (root / 'out/png').mkdir(parents=True, exist_ok=True)
    o.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as layers:
        print('drawing the labels, about 3 minutes ...', flush=True)
        env = dict(os.environ, PYTHONUTF8='1')
        jobs = [subprocess.Popen([sys.executable, __file__, '--record', str(root), layers, *s], env=env, stdout=subprocess.DEVNULL) for s in STEPS]
        if any([j.wait() for j in jobs]):
            raise SystemExit('an art script failed')
        compose(root, layers, o.model, o.out)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--record']:
        record(sys.argv[2], sys.argv[3], sys.argv[4:])
    else:
        main()
