"""MAGI terminal screens, DANGER panels, PASSWORD/HOPE screens."""
import numpy as np, cv2
from common import *

def fill_rgb(a, box, rgb):
    x0, y0, x1, y1 = map(int, box)
    a.c[y0:y1, x0:x1, :3] = np.array(rgb, float)

# ---------------- MAGI green stripe bands ----------------
def stripe_bands(W, H, lines, x0, x1, y0=0, y1=9999, w=0.95):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    c = yy - xx / 3.0
    M = np.zeros((H, W), np.float32)
    for c0, amp in lines:
        d = np.abs(c - c0)
        v = np.clip(1.0 - d / w, 0, 1) * amp
        M = np.maximum(M, v)
    M[:, :x0] = 0; M[:, x1:] = 0
    if y1 < H: M[y1:] = 0
    M[:y0] = 0
    return M

BASE_LINES = [(-156.1, .55), (-153.9, .85), (-152.2, .95), (-150.4, .85), (-148.6, .6),
              (-96.2, .55), (-93.9, .8), (-91.6, .95), (-89.2, .95), (-86.9, .9), (-84.8, .75), (-83.0, .55)]
ZOOM_LINES = [(-94.3, .85), (-92.6, .95), (-87.3, .85), (-85.7, .95), (-81.9, .85), (-80.3, .95), (-76.4, .8), (-74.9, .9)]

def gold_color_fn(M):
    """vertical gradient for a mask: top bright yellow -> orange gold."""
    ys, xs = np.where(M > 0.05)
    y0, y1 = ys.min(), ys.max() + 1
    t = np.clip((np.arange(M.shape[0]) - y0) / max(1, (y1 - y0)), 0, 1)[:, None]
    top = np.array([252, 226, 48.]); bot = np.array([222, 140, 10.])
    return np.broadcast_to(top * (1 - t[..., None]) + bot * t[..., None], M.shape + (3,)).copy()

def fit_cap(txt, target_w, fnt, sx, track=0, cap0=20):
    best = (1e9, cap0)
    for cap in np.arange(8, 80, 0.25):
        w = render.width(txt, cap, sx, fnt, track)
        if abs(w - target_w) < best[0]: best = (abs(w - target_w), cap)
    return best[1]

def par_quad(O, eu, ev, u0, v0, u1, v1):
    O = np.array(O, float); eu = np.array(eu, float); ev = np.array(ev, float)
    p = lambda u, v: tuple(O + u * eu + v * ev)
    return [p(u0, v0), p(u1, v0), p(u1, v1), p(u0, v1)]

# ---------------- shared MAGI wide screen (F042_26 / F077_4 / F081_8) ----------------
def magi_title(a, zoom=False, tx=474, ty=-15, s=1.98):
    """erase top-right 決議 block and draw VOTE (gold) in base coords or zoomed coords."""
    H, W = a.H, a.W
    # 1. erase gold glyph region to black (keep yellow vertical polygon line at x<=395)
    if not zoom:
        fill_rgb(a, (400, 0, W, 76), (3, 3, 3))
        # redraw green stripe bands only where they existed (x>=396)
        M = stripe_bands(W, H, BASE_LINES, 396, W, y1=90)
        comp(a, M, (10, 196, 5))
        # render VOTE on base canvas coords
        txt = T(a.id, where='upper right') if a.id in ('F042_26', 'F081_8') else T(a.id, k=0)
        cap = 54; sx = 0.82
        # left edge x=404, top y=3
        Mhi, info = hi_mask(txt, cap, sx=sx, fnt='serif', track=1, embolden=0.025, big=1.0, pad=12, W=420, H=120, K=4)
        # place on canvas with slight rotation +5 deg about (404, 30)
        hh, ww = Mhi.shape
        sc = 1.0 / 4.0  # hi mask is 4x
        # map hi coords -> canvas: x = 404 + (i/4) ; y = 3 + (j/4), rotated by ang around (404, 30)
        ang = np.deg2rad(5.0)
        ca, sa = np.cos(ang), np.sin(ang)
        # p = c + R*(q - c) where q=(404+u, 3+v)
        c = np.array([404.0, 30.0])
        A = np.array([[ca, -sa], [sa, ca]]) * sc
        t = c + A @ (np.array([0.0, 0.0]) - np.array([0.0, 0.0]) * 0)  # placeholder
        q0 = np.array([404.0, 3.0])
        t = c + np.array([[ca, -sa], [sa, ca]]) @ (q0 - c)
        M2 = np.array([[A[0, 0], A[0, 1], t[0]], [A[1, 0], A[1, 1], t[1]]], np.float32)
        Mc = cv2.warpAffine(Mhi, M2, (W, H), flags=cv2.INTER_AREA, borderValue=0)
    else:
        fill_rgb(a, (445, 0, W, 72), (3, 3, 3))
        M = stripe_bands(W, H, ZOOM_LINES, 445, W, y1=140)
        # restrict to right of polygon edge x>=443
        comp(a, M, (10, 196, 5))
        txt = T(a.id, where='upper right') if a.id in ('F042_26', 'F081_8') else T(a.id, k=0)
        cap = 54; sx = 0.82
        Mhi, info = hi_mask(txt, cap, sx=sx, fnt='serif', track=1, embolden=0.025, big=1.0, pad=12, W=420, H=120, K=4)
        sc = s / 4.0
        A = np.eye(2) * sc
        # base canvas point (404,3) maps to (tx,ty)
        t = np.array([tx - 404 * sc, ty - 3 * sc])
        M2 = np.array([[A[0, 0], 0, t[0]], [0, A[1, 1], t[1]]], np.float32)
        Mc = cv2.warpAffine(Mhi, M2, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    Mc = np.clip(Mc, 0, 1)
    # gold gradient colouring
    col = gold_color_fn(Mc)
    # clip VOTE to right of polygon edge in zoom frames
    if zoom:
        yy, xx = np.mgrid[0:H, 0:W]
        Mc = Mc * (xx >= 446)
    over_mask(a, Mc, col, glow=((255, 150, 0, 255), 2.6, 0.45), outline=((120, 62, 4, 255), 2.2))
    return dict(cap=cap, sx=sx, en=txt)

def stamp_green(a):
    """F042_26 green APPROVED stamp at right (replace 承認)."""
    H, W = a.H, a.W
    # erase interior of the box (keep single-line border)
    y0, y1 = 105, 166
    reg = a.c[y0:y1, 438:512]
    # mask = green pixels strictly inside box
    yy, xx = np.mgrid[y0:y1, 438:512]
    top = 102 + 0.255 * (xx - 436) + 3.5
    bot = 145 + 0.25 * (xx - 437) - 3.0
    inside = (yy > top) & (yy < bot) & (xx > 440) & (xx < 510)
    a.c[y0:y1, 438:512, :3][inside] = (3, 3, 3)
    txt = T(a.id, where='right stamp')
    fnt, sx = 'narrow', 0.58
    cap = fit_cap(txt, 68, fnt, sx, track=0.3, cap0=19)
    O = (442.0, 113.5); eu = (1.0, 0.255); ev = (0.0, 1.0)
    q = par_quad(O, eu, ev, 0, 0, 68, cap * 1.02)
    M, info = text_quad(H, W, txt, cap, q, sx=sx, fnt=fnt, track=0.3, embolden=0.015, pad=6, W=160, H=50)
    over_mask(a, M, (172, 222, 172), glow=((60, 190, 80, 255), 1.8, 0.45), outline=((28, 110, 45, 255), 0.8))
    return dict(cap=round(cap, 1), sx=sx, en=txt)

def stamp_red_wide(a):
    """F077_4 red REJECTED double-bordered stamp at right (replace 否決)."""
    H, W = a.H, a.W
    y0, y1 = 105, 170
    yy, xx = np.mgrid[y0:y1, 438:512]
    top = 102 + 0.258 * (xx - 433) + 5.0
    bot = 147 + 0.245 * (xx - 433) - 3.0
    inside = (yy > top) & (yy < bot) & (xx > 438) & (xx < 511)
    a.c[y0:y1, 438:512, :3][inside] = (3, 3, 3)
    txt = T(a.id, where='right stamp')
    fnt, sx = 'narrow', 0.62
    cap = fit_cap(txt, 66, fnt, sx, track=0.3, cap0=19)
    O = (440.0, 113.0); eu = (1.0, 0.258); ev = (0.0, 1.0)
    q = par_quad(O, eu, ev, 0, 0, 66, cap * 1.02)
    M, info = text_quad(H, W, txt, cap, q, sx=sx, fnt=fnt, track=0.3, embolden=0.02, pad=6, W=160, H=50)
    over_mask(a, M, (244, 78, 58), glow=((200, 28, 10, 255), 1.7, 0.5), outline=((130, 20, 6, 255), 0.8))
    return dict(cap=round(cap, 1), sx=sx, en=txt)

def f042_26():
    a = Art('F042_26')
    r1 = magi_title(a)
    r2 = stamp_green(a)
    return a, [r1, r2]

def f077_4():
    a = Art('F077_4')
    r1 = magi_title(a)
    r2 = stamp_red_wide(a)
    return a, [r1, r2]

def f081_8():
    a = Art('F081_8')
    r1 = magi_title(a)   # same screen, polygons red
    r2 = stamp_green(a)
    return a, [r1, r2]

def f0_zoom(id):
    a = Art(id)
    r = magi_title(a, zoom=True, tx=474, ty=-15, s=1.98)
    return a, [r]

# ---------------- F011_9: REJECTED stamp ----------------
def f011_9():
    a = Art('F011_9'); H, W = a.H, a.W
    # stamp parallelogram: outer left x=416, y 7..55; slope 0.258; inner offset ~4.5
    yy, xx = np.mgrid[0:90, 416:512]
    top = 7 + 0.258 * (xx - 416) + 5.0
    bot = 55 + 0.258 * (xx - 416) - 4.0
    inside = (yy > top) & (yy < bot) & (xx > 425) & (xx < 503)
    sub = a.c[0:90, 416:512, :3]
    sub[inside] = (2, 2, 2)
    txt = T(a.id, where='')
    fnt, sx = 'narrow', 0.63
    cap = fit_cap(txt, 78, fnt, sx, track=0.3, cap0=21)
    O = (426.0, 18.5); eu = (1.0, 0.258); ev = (0.0, 1.0)
    q = par_quad(O, eu, ev, 0, 0, 78, cap * 1.02)
    M, info = text_quad(H, W, txt, cap, q, sx=sx, fnt=fnt, track=0.3, embolden=0.025, pad=6, W=180, H=50)
    over_mask(a, M, (250, 58, 55), glow=((255, 40, 20, 255), 1.3, 0.5), outline=((170, 20, 8, 255), 0.7))
    return a, [dict(cap=round(cap, 1), sx=sx, en=txt)]

# ---------------- F042_25: DENIED (否定) ----------------
def f042_25():
    a = Art('F042_25'); H, W = a.H, a.W
    # corners of the red rectangle (outer): TL, TR, BL
    TL = np.array([187.0, 2.5]); TR = np.array([383.0, 81.5]); BL = np.array([161.0, 118.0])
    eu = (TR - TL); ev = (BL - TL)  # full side vectors
    def P(u, v): return TL + u * eu + v * ev
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    A = np.array([eu, ev]).T
    Ai = np.linalg.inv(A)
    u = Ai[0, 0] * (xx - TL[0]) + Ai[0, 1] * (yy - TL[1])
    v = Ai[1, 0] * (xx - TL[0]) + Ai[1, 1] * (yy - TL[1])
    # clear everything strictly inside the border lines
    inside = (u > 0.035) & (u < 0.965) & (v > 0.085) & (v < 0.925)
    reg = a.c[..., :3]
    reg[inside] = (0, 0, 0)
    # soften remaining glow halo just outside the rect
    halo = (u > -0.22) & (u < 1.22) & (v > -0.45) & (v < 1.45) & (~inside) & (reg[..., 0] > 8) & (reg[..., 1] < 14) & (xx < 420) & (yy < 250)
    reg[halo] *= 0.35
    txt = T(a.id, where='')
    fnt, sx = 'serif', 0.76
    cap = fit_cap(txt, np.linalg.norm(eu) * 0.70, fnt, sx, track=2, cap0=42)
    wu = 0.70; vc = 0.50
    vh = cap / np.linalg.norm(ev)
    pts = [tuple(P(0.50 - wu / 2, vc - vh / 2)), tuple(P(0.50 + wu / 2, vc - vh / 2)), tuple(P(0.50 + wu / 2, vc + vh / 2)), tuple(P(0.50 - wu / 2, vc + vh / 2))]
    M, info = text_quad(H, W, txt, cap, pts, sx=sx, fnt=fnt, track=2, embolden=0.03, pad=8, W=260, H=110)
    over_mask(a, M, (253, 12, 14), glow=((255, 8, 6, 255), 3.6, 0.5), outline=((253, 5, 8, 255), 0.8))
    return a, [dict(cap=round(cap, 1), sx=sx, en=txt)]

# ---------------- F000_27/28/29: DANGER boxes ----------------
def danger_box(a, y0):
    """replace 危険 inside box (x 185..320, border 4px, y0=20 or 293)."""
    # interior x 189..317, y y0+4..y0+68
    x0, x1 = 190, 317
    yy0, yy1 = y0 + 5, y0 + 68
    reg = a.c[yy0:yy1, x0:x1, :3]
    reg[:] = (192, 40, 0)
    txt = T(a.id, where='top')
    box_cx = (185 + 320) / 2.0
    cap = 32; sx = 0.595; fnt = 'serif'
    while render.width(txt, cap, sx, fnt, track=0.5) > 119 and cap > 10:
        cap -= 0.5
    w = render.width(txt, cap, sx, fnt, track=0.5)
    bx = (int(round(box_cx - w / 2)), yy0, int(round(box_cx + w / 2)) + 2, yy1)
    info = a.text(txt, bx, cap, (8, 8, 8), fnt=fnt, sx=sx, track=0.5, align='center', valign='middle', blockalign='center', embolden=0.032)
    return dict(cap=info['cap'], sx=info['sx'], en=txt)

def f000_27():
    a = Art('F000_27'); r = [danger_box(a, 20), danger_box(a, 293)]
    return a, [dict(r[0], where='top'), dict(r[1], where='bottom')]

def f000_28():
    a = Art('F000_28'); r = [danger_box(a, 20), danger_box(a, 293)]
    return a, [dict(r[0], where='top'), dict(r[1], where='bottom')]

def f000_29():
    a = Art('F000_29'); r = [danger_box(a, 20), danger_box(a, 293)]
    return a, [dict(r[0], where='top'), dict(r[1], where='bottom')]

# ---------------- N013_11: brown DANGER panel with grid overlay ----------------
def grid_mask(H, W):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    def line(d, w=1.0):
        return np.clip(1.0 - np.abs(d) / w, 0, 1)
    M = np.zeros((H, W), np.float32)
    for k in range(-1, 8):
        M = np.maximum(M, line(xx - (62.3 + 75.5 * k), 1.35))
    for k in range(-1, 5):
        M = np.maximum(M, line(yy - (55.3 + 77.4 * k), 1.35))
    for k in range(-8, 10):
        M = np.maximum(M, line((yy - xx) - (-6.0 + 76.4 * k), 1.3))
    for k in range(-8, 10):
        M = np.maximum(M, line((yy + xx) - (40.6 + 76.3 * k), 1.3))
    return M

def n013_11():
    a = Art('N013_11'); o = a.orig; H, W = a.H, a.W
    rng = np.random.default_rng(7)
    # brown texture stats from a clean piece of the band (x 10..170, y 0..20)
    clean = o[0:20, 10:170, :3].reshape(-1, 3)
    mu = clean.mean(0); sd = clean.std(0)
    boxes = [(190, 0, 317, 21), (190, 229, 317, 255)]
    for (x0, y0, x1, y1) in boxes:
        reg = a.c[y0:y1, x0:x1, :3]
        lum = reg.mean(2)
        m = (lum < 66).astype(np.uint8)
        m = cv2.dilate(m, np.ones((3, 3), np.uint8))
        # fill masked pixels with brown noise matching band statistics
        k = m > 0
        noise = rng.normal(0, 1, (k.sum(), 3)) * sd + mu
        a.c[y0:y1, x0:x1, :3][k] = np.clip(noise, 0, 255)
        # soft blend edge: blur only filled pixels slightly
    txt = T(a.id, where='top')
    cap = 31; sx = 0.60; fnt = 'serif'
    while render.width(txt, cap, sx, fnt, track=0.5) > 120 and cap > 10: cap -= 0.5
    w = render.width(txt, cap, sx, fnt, track=0.5)
    yy, xx = np.mgrid[0:H, 0:W]
    for box_top, ty, clipm in ((-47, 13 - cap, (yy < 21) & (xx >= 191) & (xx < 317)),
                               (226, 238, (yy > 230) & (xx >= 191) & (xx < 317))):
        # horizontally centred, vertically: top box -> bottom of caps at y=13 ; bottom box -> top of caps at y=238
        bx0 = int(round((185 + 320) / 2.0 - w / 2))
        Mhi, info = hi_mask(txt, cap, sx=sx, fnt=fnt, track=0.5, embolden=0.032, pad=10, W=200, H=70, K=4)
        M2 = np.array([[0.25, 0, bx0], [0, 0.25, ty]], np.float32)
        Mc = np.clip(cv2.warpAffine(Mhi, M2, (W, H), flags=cv2.INTER_AREA), 0, 1)
        Mc = Mc * clipm
        comp(a, Mc, (14, 9, 6))
    # redraw grid only inside the two touched boxes
    G = grid_mask(H, W)
    for (x0, y0, x1, y1) in boxes:
        sub = np.zeros((H, W), np.float32); sub[y0:y1, x0:x1] = G[y0:y1, x0:x1]
        comp(a, sub, (120, 116, 112), 0.85)
    return a, [dict(cap=cap, sx=sx, en=txt, where='top+bottom')]

# ---------------- BS094_1 / N013_4: PASSWORD + HOPE ----------------
def bs094_1():
    a = Art('BS094_1'); H, W = a.H, a.W
    fill_rgb(a, (160, 140, 350, 248), (0, 0, 0))
    txt = T(a.id, where='')
    cap = 52; sx = 0.74; fnt = 'sans'
    info = a.text(txt, (170, 150, 342, 240), cap, (255, 190, 60), fnt=fnt, sx=sx, track=2, align='center', valign='middle', blockalign='center', embolden=0.03, glow=((230, 80, 0, 255), 4.0, 0.5))
    return a, [dict(cap=info['cap'], sx=info['sx'], en=txt)]

def n013_4():
    a = Art('N013_4'); H, W = a.H, a.W
    fx0, fy0, fx1, fy1 = 165, 140, 350, 248
    fill_rgb(a, (fx0, fy0, fx1, fy1), (5, 5, 5))
    txt = T(a.id, where='')
    cap = 52; sx = 0.74; fnt = 'sans'
    info = a.text(txt, (170, 150, 342, 240), cap, (168, 108, 60), fnt=fnt, sx=sx, track=2, align='center', valign='middle', blockalign='center', embolden=0.03, glow=((120, 60, 20, 255), 3.0, 0.5))
    G = grid_mask(H, W)
    sub = np.zeros((H, W), np.float32); sub[fy0:fy1, fx0:fx1] = G[fy0:fy1, fx0:fx1]
    comp(a, sub, (92, 92, 92), 0.82)
    return a, [dict(cap=info['cap'], sx=info['sx'], en=txt)]

ORDER=['bs094_1','n013_4','f000_27','f000_28','f000_29','n013_11','f011_9','f042_25','f042_26','f077_4','f081_8','f0_zoom5','f0_zoom6','f0_zoom78','f0_zoom79','f0_zoom80']
def f0_zoom5(): return f0_zoom('F077_5')
def f0_zoom6(): return f0_zoom('F077_6')
def f0_zoom78(): return f0_zoom('F078_7')
def f0_zoom79(): return f0_zoom('F079_7')
def f0_zoom80(): return f0_zoom('F080_5')

