"""Shared helpers for art/signs (EVENT/*, MAPSIGN, IM, BTL/EYECAT). Reads tr/ui.json at run time."""
from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = EV
sys.path.insert(0, ROOT + 'lib')
import numpy as np, cv2
from PIL import Image, ImageFilter
import art, render
from art import Art

INV = {x['id']: x for x in json.load(open(ROOT + 'inv.json', encoding='utf-8'))}
IDS = [x['id'] for x in json.load(open(ROOT + 'inv.json', encoding='utf-8'))
       if x.get('telop') == False and (x['group'].startswith('EVENT/') or x['group'] in ('MAPSIGN', 'IM', 'BTL/EYECAT'))]

def ui_items(id):
    ui = json.load(open(ROOT + 'tr/ui.json', encoding='utf-8'))
    for x in ui:
        if x['id'] == id:
            return x['items']
    return []

def item(id, where=None, jp=None, k=None):
    """find ui item by 'where' substring (or jp text, or index)."""
    its = ui_items(id)
    if k is not None:
        return its[k]
    if where is not None:
        w = where.lower()
        for it in its:
            if w in (it.get('where') or '').lower():
                return it
        raise KeyError(f'{id}: no item where~{where!r}')
    if jp is not None:
        for it in its:
            if it.get('jp') == jp:
                return it
        raise KeyError(f'{id}: no item jp={jp!r}')
    raise KeyError('specify where/jp/k')

def T(id, where=None, jp=None, k=None, short=False):
    """English text for an item. short=True returns item['short'] if present else en."""
    it = item(id, where, jp, k)
    if short:
        return it.get('short') or it.get('en') or ''
    return it.get('en') or ''

def need_short(txt, cap, boxw, sx=.75, fnt='serif', track=0, minsx=.55, mincap=8, short=None):
    """Would txt fit boxw at given cap/sx? If not and short is given, return short."""
    if short:
        if render.width(txt, cap, sx, fnt, track) > boxw or cap < mincap:
            return short
    return txt

# ---------- image utilities ----------
def mask_like(a, box, pred):
    x0, y0, x1, y1 = map(int, box)
    reg = a.c[y0:y1, x0:x1]
    m = pred(reg)
    return m

def bbox_of(m, x0=0, y0=0):
    ys, xs = np.where(m)
    if len(xs) == 0: return None
    return (int(xs.min()) + x0, int(ys.min()) + y0, int(xs.max()) + 1 + x0, int(ys.max()) + 1 + y0)

def text_mask(a, box, pred=lambda r: r[..., :3].max(2) < 100, grow=0):
    m = mask_like(a, box, pred)
    x0, y0, x1, y1 = box
    return m, (x0, y0, x1, y1)

def show(a, out, box=None, scale=2, orig=True):
    """save a current canvas (or before|after if orig) zoomed for inspection into signs folder."""
    def mk(arr):
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
        b = Image.new('RGBA', im.size, (70, 70, 110, 255)); b.alpha_composite(im); b = b.convert('RGB')
        if box: b = b.crop(box)
        return b.resize((b.width * scale, b.height * scale), Image.NEAREST)
    A = mk(a.orig if orig else a.c); B = mk(a.c)
    o = Image.new('RGB', (A.width + B.width + 8, A.height), (255, 0, 255)); o.paste(A, (0, 0)); o.paste(B, (A.width + 8, 0))
    if not os.path.isabs(out): out = os.path.join(HERE, out)
    o.save(out)

def rowfill(a, box, clean_rows):
    a.rows(box, clean_rows)

def save_all(a, requant=False):
    e = a.save(requant=requant)
    return e

def zoom_out(id, out, box=None, scale=2, after=True):
    """zoom the saved out/png/<id>.png: if after: right half else left half"""
    p = ROOT + 'out/png/' + id + '.png'
    im = Image.open(p).convert('RGB')
    if after and im.width > 20:
        # out png = before + 8 + after; find halves
        hw = (im.width - 8) // 2
        im = im.crop((hw + 8, 0, im.width, im.height))
    elif not after:
        hw = (im.width - 8) // 2
        im = im.crop((0, 0, hw, im.height))
    if box: im = im.crop(box)
    im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    if not os.path.isabs(out): out = os.path.join(HERE, out)
    im.save(out)

def palette_colors(a):
    t = a.t
    c = t.clut.astype(int)
    return c

# ---------- generic editing helpers ----------
def blur_mask(M, r):
    return np.asarray(Image.fromarray((np.clip(M, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))) / 255.

def comp(a, M, col, alpha=1.0):
    """composite flat colour (RGB tuple or HxWx3 array) over canvas with coverage M (0..1)."""
    M = np.clip(M * alpha, 0, 1)
    col = np.asarray(col, float)
    if col.ndim == 1:
        if len(col) == 4: M = M * (col[3] / 255.0)
        rgb = col[:3]
        ba = a.c[..., 3] / 255.
        oa = M + ba * (1 - M); safe = np.where(oa > 0, oa, 1)
        new = (rgb[None, None, :] * M[..., None] + a.c[..., :3] * (ba * (1 - M))[..., None]) / safe[..., None]
        a.c[..., :3] = np.where((oa > 0)[..., None], new, a.c[..., :3])
        a.c[..., 3] = oa * 255.
    else:
        ba = a.c[..., 3] / 255.
        M3 = M[..., None]; ba3 = ba[..., None]; oa = M3 + ba3 * (1 - M3); safe = np.where(oa > 0, oa, 1)
        new = (col * M3 + a.c[..., :3] * (ba3 * (1 - M3))) / safe
        a.c[..., :3] = np.where(oa > 0, new, a.c[..., :3])
        a.c[..., 3] = oa[..., 0] * 255.

def fill_dir(a, box, mask, vec, iters=400):
    # fill True pixels of mask (box-sized bool) by interpolating nearest clean pixels along +/- vec (dx,dy).
    x0, y0, x1, y1 = map(int, box)
    reg = a.c[y0:y1, x0:x1, :3].copy()
    h, w = mask.shape; dx, dy = vec
    gx, gy = np.meshgrid(np.arange(w), np.arange(h))
    def trace(sx, sy):
        cx = gx.copy(); cy = gy.copy(); out = np.zeros_like(reg); found = np.zeros((h, w), bool)
        for _ in range(iters):
            cx = np.clip(cx + sx, 0, w - 1); cy = np.clip(cy + sy, 0, h - 1)
            ok = ~mask[cy, cx]
            hit = mask & (~found) & ok
            out[hit] = reg[cy[hit], cx[hit]]; found |= hit
            if found[mask].all(): break
        return out, found
    op, fp = trace(dx, dy); on, fn = trace(-dx, -dy)
    out = reg.copy(); both = fp & fn
    m = mask
    out[m & both] = 0.5 * (op[m & both] + on[m & both])
    out[m & fp & ~fn] = op[m & fp & ~fn]
    out[m & ~fp & fn] = on[m & ~fp & fn]
    a.c[y0:y1, x0:x1, :3] = out

def inpaint_box(a, box, mask, radius=4, grow=2, blur=0.0):
    x0, y0, x1, y1 = map(int, box)
    m = np.zeros((a.H, a.W), np.uint8); m[y0:y1, x0:x1] = mask.astype(np.uint8)
    if grow: m = cv2.dilate(m, np.ones((2 * grow + 1,) * 2, np.uint8))
    rgb = cv2.inpaint(a.c[..., :3].clip(0, 255).astype(np.uint8), m.astype(np.uint8) if m.dtype == np.uint8 else m * 255, radius, cv2.INPAINT_TELEA).astype(float)
    k = m > 0
    if blur:
        sm = cv2.GaussianBlur(rgb, (0, 0), blur); rgb = 0.4 * rgb + 0.6 * sm
    a.c[..., :3][k] = rgb[k]
    return k

def over_mask(a, M, col, glow=None, shadow=None, outline=None, blur=0.0, alpha=1.0):
    """composite mask M (HxW float 0..1 on full canvas) with optional glow=(rgba,radius,gain), shadow, outline=(rgba,px)."""
    def gb(m, r):
        return np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))) / 255.
    if glow:
        comp(a, gb(M, glow[1]) * glow[2], glow[0][:3], (glow[0][3] / 255. if len(glow[0]) > 3 else 1.0))
    if shadow:
        S = np.roll(M, (int(shadow[2]), int(shadow[1])), (0, 1)); S = gb(S, shadow[3]) if shadow[3] else S
        comp(a, S, shadow[0][:3], (shadow[0][3] / 255. if len(shadow[0]) > 3 else 1.0))
    if outline:
        p = outline[1]; O = M.copy(); n = int(np.ceil(p))
        for dy in range(-n, n + 1):
            for dx in range(-n, n + 1):
                wgt = np.clip(p + .5 - np.hypot(dy, dx), 0, 1)
                if wgt > 0: O = np.maximum(O, np.roll(M, (dy, dx), (0, 1)) * wgt)
        comp(a, O, outline[0][:3], (outline[0][3] / 255. if len(outline[0]) > 3 else 1.0))
    if blur: M = gb(M, blur)
    comp(a, M, col, alpha)

def hi_mask(txt, cap, sx=.75, fnt='serif', track=0, embolden=0, slant=0, big=1.0, pad=16, W=600, H=140, align='left', lead=1.55, K=4):
    """render text at K-times resolution; cap/sx/... are final-px values. Returns (mask at Kx, info with w,h,tw,th final px)."""
    M, info = render.block(W * K, H * K, txt.split('\n'), cap * K, (pad * K, pad * K, (W - pad) * K, (H - pad) * K), big=big, sx=sx, align=align, valign='top', lead=lead, fnt=fnt, minsx=.3, track=track, slant=slant, embolden=embolden, blockalign='left')
    ys, xs = np.where(M > 0.004)
    if len(xs) == 0: raise ValueError('empty text ' + txt)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    out = M[y0:y1, x0:x1].astype(np.float32)
    inf2 = dict(info)
    for kk in ('cap', 'w', 'h', 'top'):
        if kk in inf2: inf2[kk] = inf2[kk] / K
    return out, dict(w=(x1 - x0) / K, h=(y1 - y0) / K, tw=info['w'] / K, th=info['h'] / K, cap=info['cap'] / K, sx=info['sx'], info=inf2)

def fit_cap(txt, target_w, fnt, sx, track=0, cap0=20, lo=4.0, hi=120.0):
    best = (1e9, cap0)
    for cap in np.arange(lo, hi, 0.25):
        w = render.width(txt, cap, sx, fnt, track)
        if abs(w - target_w) < best[0]: best = (abs(w - target_w), cap)
    return best[1]

def text_quad(dstH, dstW, txt, cap, pts, sx=.75, fnt='serif', track=0, embolden=0, big=1.0, lead=1.55, slant=0, pad=10, K=4, W=600, H=140, align='left'):
    """place text so it fills quad pts=[TL,TR,BR,BL] (image coords). Returns (mask dstH x dstW, info)."""
    Mhi, info = hi_mask(txt, cap, sx=sx, fnt=fnt, track=track, embolden=embolden, big=big, slant=slant, lead=lead, align=align, pad=pad, K=K, W=W, H=H)
    hh, ww = Mhi.shape
    # source rect: add padding of 1 K-px on each side so edges aren't clipped by bilinear
    Mhi = cv2.copyMakeBorder(Mhi, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=0)
    hh, ww = Mhi.shape
    src = np.float32([[0, 0], [ww, 0], [ww, hh], [0, hh]])
    dst = np.float32(pts) * 2.0
    Hm = cv2.getPerspectiveTransform(src, dst)
    Mg = cv2.warpPerspective(Mhi, Hm, (dstW * 2, dstH * 2), flags=cv2.INTER_LINEAR, borderValue=0)
    M = cv2.resize(Mg, (dstW, dstH), interpolation=cv2.INTER_AREA)
    return np.clip(M, 0, 1), info

def quad_of(x0, y0, x1, y1, shear=0.0, angle=0.0):
    """rectangle (x0,y0)-(x1,y1) with optional shear x+=shear*(y...) / rotation (deg cw about centre) -> [TL,TR,BR,BL]"""
    pts = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float)
    if shear:
        for p in pts: p[0] += shear * (p[1] - (y0 + y1) / 2)
    if angle:
        c = np.array([(x0 + x1) / 2, (y0 + y1) / 2]); a = np.deg2rad(angle); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        pts = (pts - c) @ R.T + c
    return [tuple(p) for p in pts]

def fill_smooth(reg, mask, k=5, iters=80, sigma=2.0, seed=None):
    """smoothly fill True pixels of mask (h,w bool) in RGB patch reg (h,w,3) by diffusion from valid pixels; returns (img, valid)."""
    img = reg.copy(); valid = (~mask)
    if seed is None:
        seed = np.median(reg[valid], 0) if valid.any() else np.array([230., 230., 230.])
    img[mask] = seed
    for _ in range(iters):
        bl = cv2.blur(np.dstack([img * valid[..., None], valid.astype(np.float32)]), (k, k))
        ok = (~valid) & (bl[..., 3] > 1e-4)
        if not ok.any(): break
        img[ok] = (bl[..., :3] / np.maximum(bl[..., 3:4], 1e-4))[ok]
        valid = valid | ok
    out = img
    if sigma:
        sm = cv2.GaussianBlur(img, (0, 0), sigma)
        out = img.copy(); out[mask] = sm[mask]
    return out, valid

def grad_col(t=0.0, top=(255,230,60), bot=(215,140,10), gamma=1.0):
    return tuple(np.array(top) * (1 - t ** gamma) + np.array(bot) * (t ** gamma))

class Note:
    """perspective mapping of unit square (u,v) to quad TL,TR,BR,BL (image px)."""
    def __init__(self, TL, TR, BR, BL):
        self.q = [TL, TR, BR, BL]
        self.H = cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), np.float32([TL, TR, BR, BL]))
    def pt(self, u, v):
        p = self.H @ np.array([u, v, 1.0]); p = p / p[2]
        return (float(p[0]), float(p[1]))
    def quad(self, u0, v0, u1, v1):
        return [self.pt(u0, v0), self.pt(u1, v0), self.pt(u1, v1), self.pt(u0, v1)]
    def poly_mask(self, H, W, grow=0, res=4):
        """boolean mask of the note interior (at res x) -> resized to HxW float mask"""
        M = np.zeros((H * res, W * res), np.float32)
        pts = np.array(self.q) * res
        cv2.fillConvexPoly(M, pts.astype(np.int32), 1.0)
        M = cv2.resize(M, (W, H), interpolation=cv2.INTER_AREA)
        return M

def note_text(a, note, txt, vc, cap_px_local, color, u_left=0.5, align='center', fnt='handb', sx=.9, track=0, embolden=0.0,
              u_center=0.5, v_span=1.0, **kw):
    """place a single line of text on a Note. cap_px_local = cap height in image px near note centre.
    Returns info. The line is scaled to natural width (times v_span aspect tweak)."""
    # local pixel scale of note: horizontal and vertical extents
    p00, p10, p11, p01 = [np.array(p) for p in note.q]
    Wloc = (np.linalg.norm(p10 - p00) + np.linalg.norm(p11 - p01)) / 2
    Hloc = (np.linalg.norm(p01 - p00) + np.linalg.norm(p11 - p10)) / 2
    wnat = render.width(txt, cap_px_local, sx, fnt, track)
    hh = hi_mask(txt, cap_px_local, sx=sx, fnt=fnt, track=track, embolden=embolden, pad=10, W=int(wnat + 40), H=int(cap_px_local * 3.0 + 40), K=2)
    Mhi, info = hh
    wmask = info['w']; hmask = info['h']  # in local px
    du = (wmask / Wloc) * 1.0
    dv = (hmask / Hloc) * v_span
    if align == 'center': u0 = u_center - du / 2
    elif align == 'left': u0 = u_left
    else: u0 = u_left - du
    v0 = vc / Hloc - dv / 2
    q = note.quad(u0, v0, u0 + du, v0 + dv)
    M, inf = text_quad(a.H, a.W, txt, cap_px_local, q, sx=sx, fnt=fnt, track=track, embolden=embolden, pad=10, K=4, W=int(wnat + 60), H=int(cap_px_local * 4.0 + 40))
    over_mask(a, M, [c for c in color] + ([255] if len(color) == 3 else []), **kw)
    return inf
