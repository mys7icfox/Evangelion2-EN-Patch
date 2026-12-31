"""MAPSIGN items."""
import numpy as np, cv2
from common import *

def fill_rgb(a, box, rgb):
    x0, y0, x1, y1 = map(int, box)
    a.c[y0:y1, x0:x1, :3] = np.array(rgb, float)

def fill_clear(a, box):
    x0, y0, x1, y1 = map(int, box)
    a.c[y0:y1, x0:x1] = 0

def smooth_patch(a, box, mask, k=5, iters=80, sigma=1.5):
    x0, y0, x1, y1 = map(int, box)
    reg = a.c[y0:y1, x0:x1, :3].copy()
    out, _ = fill_smooth(reg, mask, k=k, iters=iters, sigma=sigma)
    a.c[y0:y1, x0:x1, :3] = out

def tline(a, txt, cap, color, cx, cy, angle=0.0, sx=.8, fnt='narrow', track=0, embolden=0.0, outline=None, shadow=None,
          blur=0.0, alpha=1.0, W=300, H=100, glow=None, hard=False, thresh=0.42):
    """centred single line, optionally rotated clockwise; returns (mask, info). hard=True binarizes mask (for sparse palettes)."""
    K = 4
    wnat = render.width(txt, cap, sx, fnt, track) + 4
    W = int(max(W, wnat + 24)); H = int(max(H, cap * 2.0 + 26))
    Mhi, info = hi_mask(txt, cap, sx=sx, fnt=fnt, track=track, embolden=embolden, pad=10, W=int(W), H=int(H), K=K)
    if hard:
        Mhi = (Mhi >= thresh).astype(np.float32)
    hh, ww = Mhi.shape
    sc = 2.0 / K
    if abs(angle) < 0.01:
        x0 = (cx - ww / K / 2) * 2; y0 = (cy - hh / K / 2) * 2
        Mg = cv2.warpAffine(Mhi, np.array([[sc, 0, x0], [0, sc, y0]], np.float32), (a.W * 2, a.H * 2), flags=cv2.INTER_LINEAR)
    else:
        c = np.array([cx, cy], float); ang = np.deg2rad(angle); ca, sa = np.cos(ang), np.sin(ang)
        A = np.array([[ca, -sa], [sa, ca]]) * sc
        t = c * 2.0 - A @ np.array([ww / 2.0, hh / 2.0])
        M2 = np.hstack([A,t[:, None]]).astype(np.float32)
        Mg = cv2.warpAffine(Mhi, M2, (a.W * 2, a.H * 2), flags=cv2.INTER_LINEAR, borderValue=0)
    M = cv2.resize(Mg, (a.W, a.H), interpolation=cv2.INTER_AREA)
    if hard:
        M = (M >= 0.40).astype(np.float32)
        if outline:
            p = outline[1]; O = M.copy(); n = int(np.ceil(p))
            for dy in range(-n, n + 1):
                for dx in range(-n, n + 1):
                    wgt = np.clip(p + 0.5 - np.hypot(dx, dy), 0, 1)
                    if wgt > 0: O = np.maximum(O, np.roll(M, (dy, dx), (0, 1)) * wgt)
            M = (O >= 0.30).astype(np.float32); outline = None
    M = np.clip(M, 0, 1)
    over_mask(a, M, color, glow=glow, shadow=shadow, outline=outline, blur=blur, alpha=alpha)
    return M, info

# ---------------- MAPOBJ10_265: vertical EXIT sign ----------------
def mapobj10_265():
    a = Art('MAPOBJ10_265'); o = a.orig; H, W = a.H, a.W
    # find green panel
    r, g, b = o[..., 0], o[..., 1], o[..., 2]
    green = (g > r + 30) & (g > b + 30)
    ys, xs = np.where(green)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    # fill bright text inside green panel with smooth green
    box = (x0 + 1, y0 + 1, x1 - 1, y1 - 1)
    bx0, by0, bx1, by1 = box
    reg = a.c[by0:by1, bx0:bx1, :3]
    lum = reg.mean(2)
    mask = lum > 135
    smooth_patch(a, box, mask, k=7, iters=60, sigma=1.2)
    txt = T('MAPOBJ10_265', k=0)
    # vertical (reads top to bottom)
    tline(a, txt, 19, (236, 244, 234), (bx0 + bx1) / 2, (by0 + by1) / 2 + 0.5, angle=90, sx=.88, fnt='narrow', track=1, embolden=0.035, W=90, H=30, hard=True)
    return a, [dict(en=txt, cap=19, sx=0.88)]

# ---------------- X_11_19: NO ENTRY sign ----------------
def x_11_19():
    a = Art('X_11_19'); o = a.orig; H, W = a.H, a.W
    # white paper area: x 0..63, y 67..108 (keep below white untouched)
    white = np.array([248, 248, 248.])
    # measure paper white from clean pixels
    reg = o[67:108, 0:64, :3]; lum = reg.mean(2)
    white = np.median(reg[lum > 225], 0)
    # red icon region x 0..15, y 69..86 ; erase texts
    fill_rgb(a, (15, 70, 64, 87), white)
    fill_rgb(a, (0, 86, 64, 106), white)
    # red header right of icon
    t = T('X_11_19', where='red header')
    cap = fit_cap(t, 44, 'narrow', 0.62, track=0.2, cap0=15)
    tline(a, t, cap, (200, 56, 48), 40.0, 77.6, sx=0.62, fnt='narrow', track=0.2, embolden=0.035, W=80, H=24, hard=True)
    res = [dict(en=t, cap=round(float(cap), 1), sx=0.62, where='red header')]
    # black lines
    t1 = T('X_11_19', where='black 1'); t2 = T('X_11_19', where='black 2')
    words = t1.split(' ')
    capb = 8.6; sxb = 0.80
    y = 91.8
    for wd in words:
        tline(a, wd, capb, (46, 48, 54), 32.0, y, sx=sxb, fnt='narrow', track=0.2, embolden=0.03, W=80, H=24, hard=True)
        res.append(dict(en=wd, cap=round(capb, 1), sx=sxb, where='black 1'))
        y += 10.2
    tline(a, t2, capb, (46, 48, 54), 32.0, y, sx=sxb, fnt='narrow', track=0.2, embolden=0.03, W=80, H=24, hard=True)
    res.append(dict(en=t2, cap=round(capb, 1), sx=sxb, where='black 2'))
    return a, res

# ---------------- X_40_28: SAFETY FIRST tiles ----------------
def x_40_28():
    a = Art('X_40_28'); o = a.orig; H, W = a.H, a.W
    # tiles: TL (28..76,44..85), TR (80..127,44..85), BL (28..76,88..127), BR (80..127,88..127)
    tiles = [(29, 44, 76, 85), (80, 44, 127, 85), (29, 88, 76, 127), (80, 88, 127, 127)]
    for (x0, y0, x1, y1) in tiles:
        reg = a.c[y0:y1, x0:x1, :3]
        # white bg with slight gradient: fill via smooth fill of ink mask
        lum = reg.mean(2)
        m = lum < 200
        out, _ = fill_smooth(reg, cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, k=7, iters=80, sigma=1.0)
        a.c[y0:y1, x0:x1, :3] = out
    ink = (41, 59, 45)
    rows = [(T('X_40_28', where='upper left') + T('X_40_28', where='upper right'), 45, 86),
            (T('X_40_28', where='lower left') + T('X_40_28', where='lower right'), 89, 126)]
    res = []
    for txt, y0, y1 in rows:
        cap = 26.5; sx = 0.80
        while render.width(txt, cap, sx, 'narrow', track=0) > 96 and cap > 12: cap -= 0.5
        inf = a.text(txt, (29, y0, 127, y1), cap, ink, fnt='narrow', sx=sx, track=0, align='center', valign='middle', blockalign='center', embolden=0.03)
        res.append(dict(en=txt, cap=round(float(cap), 1), sx=sx))
    return a, res

# ---------------- X_21_24: Restrooms plaque ----------------
def x_21_24():
    a = Art('X_21_24'); o = a.orig; H, W = a.H, a.W
    # dark plate x 0..25, y 4..56; text bright pixels inside x 2..23, y 7..53
    box = (2, 7, 24, 54)
    reg = a.c[box[1]:box[3], box[0]:box[2], :3]
    lum = reg.mean(2)
    m = cv2.dilate((lum > 110).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    smooth_patch(a, box, m, k=7, iters=60, sigma=1.5)
    txt = T('X_21_24', k=0)
    cap = 9.6; sx = 0.80
    while render.width(txt, cap, sx, 'narrow', track=0.2) > 45 and cap > 6: cap -= 0.2
    tline(a, txt, cap, (194, 202, 196), 12.5, 30.5, angle=90, sx=sx, fnt='narrow', track=0.2, embolden=0.03, W=64, H=24, hard=True)
    return a, [dict(en=txt, cap=round(float(cap), 1), sx=sx)]

# ---------------- X_21_22: fire hydrant cabinet ----------------
def x_21_22():
    a = Art('X_21_22'); o = a.orig; H, W = a.H, a.W
    # erase vertical text strip x 46..58, y 88..117 and notice paper x 57..82, y 94..116 -> fill with smooth red panel colour
    box = (45, 87, 84, 119)
    reg = a.c[box[1]:box[3], box[0]:box[2], :3].copy()
    r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
    isred = (r > g + 55) & (r > b + 55) & (r > 110) & (r - g < 160)
    # keep only largest red region (the panel); fill non-red pixels from red neighbours by diffusion
    mask = ~isred
    out, _ = fill_smooth(reg, mask, k=7, iters=300, sigma=2.0, seed=np.array([186., 42., 28.]))
    a.c[box[1]:box[3], box[0]:box[2], :3] = out
    # draw 2-line Fire / Hydrant
    txt = T('X_21_22', k=0).split()
    lines = [txt[0], ' '.join(txt[1:])]
    cx = 63.5
    y0 = 91.5
    res = []
    for i, ln in enumerate(lines):
        cap = 9.8; sx = 0.72
        while render.width(ln, cap, sx, 'narrow', track=0.2) > 36 and cap > 6: cap -= 0.2
        cy = y0 + i * 11.5 + cap / 2
        tline(a, ln, cap, (236, 214, 208), cx, cy, angle=0, sx=sx, fnt='narrow', track=0.2, embolden=0.03, hard=True, W=60, H=24)
        res.append(dict(en=ln, cap=round(float(cap), 1), sx=sx))
    return a, res

# ---------------- X_23_21: Reserve Now!! banner ----------------
def x_23_21():
    a = Art('X_23_21'); o = a.orig; H, W = a.H, a.W
    # find orange banner: x 2..25, y 50..180 (opaque)
    reg = o[50:182, 1:27, :3]
    r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
    banner = (r > 180) & (g > 90) & (g < 215) & (b < 150)
    ys, xs = np.where(banner)
    x0, x1 = xs.min() + 1, xs.max() + 2; y0, y1 = ys.min() + 50, ys.max() + 51
    box = (x0 + 1, y0 + 1, x1 - 1, y1 - 1)
    reg = a.c[box[1]:box[3], box[0]:box[2], :3]
    lum = reg.mean(2)
    # white text pixels are bright & low saturation
    m = (lum > 185)
    m = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    smooth_patch(a, box, m, k=7, iters=80, sigma=1.5)
    txt = T('X_23_21', where='orange banner')
    cap = 15.0; sx = 0.86
    while render.width(txt, cap, sx, 'sans', track=0.5) > (box[3] - box[1] - 10) and cap > 8: cap -= 0.5
    tline(a, txt, cap, (252, 244, 230), ((box[0] + box[2]) / 2) + 0.5, (box[1] + box[3]) / 2 + 2, angle=90, sx=sx, fnt='sans', track=0.5, embolden=0.035, W=160, H=30, hard=True)
    return a, [dict(en=txt, cap=round(float(cap), 1), sx=sx)]

# ---------------- MAPOBJ01_315 / MAPOBJ01_340: Shin-chan's Room note ----------------
def shin_note(id):
    a = Art(id); o = a.orig; H, W = a.H, a.W
    box = (65, 78, 128, 119)
    reg = a.c[box[1]:box[3], box[0]:box[2], :3]
    lum = reg.mean(2)
    m = cv2.dilate((lum < 178).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    smooth_patch(a, box, m, k=5, iters=100, sigma=1.2)
    lines = T(id, k=0).split('\n')
    col = (66, 58, 68)
    infos = []
    if len(lines) >= 1:
        M, i1 = tline(a, lines[0], 8.8, col, 95.5, 87.5, angle=-4.0, sx=.86, fnt='handb', track=0, embolden=0.0, W=90, H=30, hard=True)
        infos.append(dict(en=lines[0], cap=8.8, sx=.86))
    if len(lines) >= 2:
        M, i2 = tline(a, lines[1], 12.5, col, 93.5, 106.5, angle=-3.0, sx=.88, fnt='handb', track=0, embolden=0.0, W=90, H=30, hard=True)
        infos.append(dict(en=lines[1], cap=12.5, sx=.88))
    return a, infos

def mapobj01_315(): return shin_note('MAPOBJ01_315')
def mapobj01_340(): return shin_note('MAPOBJ01_340')

# ---------------- X_14_14 / X_15_17: breaker panel labels ----------------
def breaker(id):
    a = Art(id); o = a.orig; H, W = a.H, a.W
    specs = [('upper label', (3, 24, 43, 35), 23.0), ('upper code', (3, 71, 43, 82), 24.0),
             ('lower label', (3, 107, 43, 119), 22.5), ('lower code', (3, 153, 43, 164), 24.5)]
    res = []
    for where, (x0, y0, x1, y1), cx in specs:
        px0, py0, px1, py1 = x0 - 1, y0 - 1, x1 + 1, y1 + 1
        reg = o[py0:py1, px0:px1, :3]
        lum = reg.mean(2)
        # ink = pixels noticeably darker than local bright panel
        p40 = np.percentile(lum, 45)
        ink = lum < p40 - 3
        coltext = np.median(reg[lum <= np.percentile(lum, 12)], 0) if ink.any() else np.array([165, 178, 170.])
        coltext = np.array(coltext) - 6
        mask = cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        smooth_patch(a, (px0, py0, px1, py1), mask, k=5, iters=80, sigma=0.8)
        txt = T(id, where=where)
        cap = fit_cap(txt, 34, 'narrow', 0.72, track=0.2, cap0=8)
        cap = min(cap, 8.0)
        tline(a, txt, cap, tuple(coltext), cx, (y0 + y1) / 2, angle=0, sx=0.72, fnt='narrow', track=0.2, embolden=0.02, W=80, H=24, hard=False)
        res.append(dict(en=txt, cap=round(float(cap), 1), sx=0.72, where=where))
    return a, res

def x_14_14(): return breaker('X_14_14')
def x_15_17(): return breaker('X_15_17')

# ---------------- shelf/product textures (MANSION_91 / 93 / 99 / 107) ----------------
def erase_ink(a, box, cond, k=5, sigma=1.0, iters=120, seed=None, dilate=1):
    x0, y0, x1, y1 = map(int, box)
    reg = a.c[y0:y1, x0:x1, :3].copy()
    mask = cond(reg)
    if dilate: mask = cv2.dilate(mask.astype(np.uint8), np.ones((2 * dilate + 1,) * 2, np.uint8)) > 0
    out, _ = fill_smooth(reg, mask, k=k, iters=iters, sigma=sigma, seed=seed)
    a.c[y0:y1, x0:x1, :3] = out
    return out

_RNG = np.random.default_rng(11)
def fill_flat(a, box, bg=None, noise=1.6, o=None):
    """fill a rectangle with flat background colour (sampled bright-half median of orig) + slight noise."""
    x0, y0, x1, y1 = map(int, box)
    o = a.orig if o is None else o
    if bg is None:
        reg = o[y0:y1, x0:x1, :3]
        lum = reg.mean(2)
        bg = np.median(reg[lum >= np.median(lum)], 0)
    bg = np.asarray(bg, float)
    patch = bg[None, None, :] + _RNG.normal(0, noise, (y1 - y0, x1 - x0, 3))
    a.c[y0:y1, x0:x1, :3] = np.clip(patch, 0, 255)
    return bg

def ink_color(o, box, pct=8):
    reg = o[box[1]:box[3], box[0]:box[2], :3]
    lum = reg.mean(2)
    return tuple(np.median(reg[lum <= np.percentile(lum, pct)], 0))

def fit_text(a, txt, cap0, maxw, color, cx, cy, sx=.72, fnt='narrow', track=0, angle=0, blur=0.0, embolden=0.03, hard=False, shadow=None, outline=None, glow=None):
    cap = cap0
    while render.width(txt, cap, sx, fnt, track) > maxw and cap > 3.5: cap -= 0.15
    tline(a, txt, cap, color, cx, cy, angle=angle, sx=sx, fnt=fnt, track=track, embolden=embolden, blur=blur, hard=hard, shadow=shadow, outline=outline, glow=glow)
    return round(float(cap), 1)

def mansion_91():
    a = Art('MANSION_91'); o = a.orig; H, W = a.H, a.W
    res = []
    # 1) 生 -> Draft on beer can label (frame seal at 208..232, 63..75)
    fill_flat(a, (207, 62, 233, 76), bg=(231, 227, 202))
    t = T('MANSION_91', where='upper right beer')
    cap = fit_text(a, t, 8.4, 23, (34, 74, 54), 220.0, 69.0, sx=.75, track=0.1, blur=0.35)
    res.append(dict(en=t, cap=cap, sx=.75, where='upper right beer'))
    # 2) プチパック -> Petit Pack on white carton
    fill_flat(a, (16, 151, 39, 163), bg=(237, 237, 219))
    t = T('MANSION_91', where='bottom white cartons')
    cap = fit_text(a, t, 8.2, 44, (64, 64, 58), 29.0, 165.5, sx=.78, track=0.1, blur=0.35)
    res.append(dict(en=t, cap=cap, sx=.78, where='bottom white cartons'))
    # 3) 特一級 -> Premium Grade on brown carton label (both vertical columns)
    fill_flat(a, (79, 146, 113, 199), bg=(77, 60, 19))
    t = T('MANSION_91', where='bottom left')
    cap = fit_text(a, 'Premium', 9.4, 30, (232, 212, 168), 96.0, 163.0, sx=.76, track=0.1, blur=0.4)
    fit_text(a, 'Grade', 10.0, 30, (232, 212, 168), 96.0, 177.0, sx=.78, track=0.1, blur=0.4)
    res.append(dict(en='Premium / Grade', cap=cap, sx=.76, where='bottom left'))
    # 4) 千葉なし -> Chiba Pears on dark green carton
    fill_flat(a, (111, 172, 156, 190), bg=(60, 70, 36))
    t = T('MANSION_91', where='bottom right')
    cap = fit_text(a, t, 8.8, 48, (26, 32, 16), 134.0, 181.5, sx=.74, track=0.1, blur=0.4)
    res.append(dict(en=t, cap=cap, sx=.74, where='bottom right'))
    return a, res

def mansion_93():
    a = Art('MANSION_93'); o = a.orig; H, W = a.H, a.W
    res = []
    # 1) 千葉出荷組合 -> Chiba Shipping Co-op (top right 1)
    fill_flat(a, (180, 28, 249, 42), bg=(141, 150, 128))
    t = T('MANSION_93', where='top right 1')
    cap = fit_text(a, t, 8.2, 66, (112, 58, 38), 214.5, 35.0, sx=.64, track=0.1, blur=0.4)
    res.append(dict(en=t, cap=cap, sx=.64, where='top right 1'))
    # 2) 果実センター -> Fruit Center (top right 2)
    fill_flat(a, (180, 42, 249, 50), bg=(134, 144, 114))
    t = T('MANSION_93', where='top right 2')
    cap = fit_text(a, t, 7.4, 58, (52, 70, 40), 214.5, 46.0, sx=.68, track=0.1, blur=0.4)
    res.append(dict(en=t, cap=cap, sx=.68, where='top right 2'))
    # 3) 小田原かまぼこ -> Odawara Fish Cakes (right row 2)
    fill_flat(a, (180, 49, 249, 67), bg=(122, 104, 58))
    t = T('MANSION_93', where='right row 2')
    cap = fit_text(a, t, 9.4, 66, (28, 26, 18), 214.5, 57.5, sx=.60, track=0.1, blur=0.4)
    res.append(dict(en=t, cap=cap, sx=.60, where='right row 2'))
    # 4) 山梨ぶどう -> Yamanashi Grapes (right row 3) keep mountain logo at left x<186
    fill_flat(a, (186, 70, 250, 90), bg=(136, 122, 74))
    t = T('MANSION_93', where='right row 3')
    cap = fit_text(a, t, 9.6, 61, (54, 44, 124), 217.5, 80.0, sx=.60, track=0.1, blur=0.4)
    res.append(dict(en=t, cap=cap, sx=.60, where='right row 3'))
    # 5) ミシマ食品 -> Mishima Foods (right row 4)
    fill_flat(a, (192, 94, 226, 110), bg=(68, 64, 32))
    t = T('MANSION_93', where='right row 4')
    cap = fit_text(a, t, 7.6, 34, (26, 26, 14), 209.0, 101.0, sx=.58, track=0.1, blur=0.35)
    res.append(dict(en=t, cap=cap, sx=.58, where='right row 4'))
    # 6) 山梨ぶどう (2nd) right row 5
    fill_flat(a, (188, 113, 252, 128), bg=(70, 60, 24))
    t = T('MANSION_93', where='right row 5')
    cap = fit_text(a, t, 9.6, 62, (58, 52, 118), 215.0, 122.0, sx=.60, track=0.1, blur=0.4)
    res.append(dict(en=t, cap=cap, sx=.60, where='right row 5'))
    # 7) 千葉なし -> Chiba Pears on dark green box bottom
    fill_flat(a, (180, 180, 214, 228), bg=(60, 72, 40))
    t = T('MANSION_93', where='bottom green')
    fit_text(a, 'Chiba', 9.8, 32, (22, 30, 16), 197.0, 192.0, sx=.76, track=0.1, blur=0.4)
    fit_text(a, 'Pears', 9.8, 32, (22, 30, 16), 197.0, 204.5, sx=.76, track=0.1, blur=0.4)
    res.append(dict(en='Chiba / Pears', cap=9.8, sx=.76, where='bottom green'))
    # 8) コーヒー -> Coffee (rotated vertical on right green box)
    fill_flat(a, (216, 164, 235, 202), bg=(72, 86, 58))
    t = T('MANSION_93', where='lower right')
    cap = fit_text(a, t, 9.6, 33, (22, 24, 18), 225.5, 183.0, sx=.80, angle=90, track=0.1, blur=0.4)
    res.append(dict(en=t, cap=cap, sx=.80, where='lower right'))
    # 9) ミカンワイン -> original already reads MANDARIN WINE (kept)
    res.append(dict(en='Mandarin Wine', cap=None, sx=None, where='bottom center', status='kept: texture already reads MANDARIN WINE'))
    return a, res

def mansion_99():
    a = Art('MANSION_99'); o = a.orig; H, W = a.H, a.W
    res = []
    # 1) 特一級 -> Premium Grade (upper right)
    fill_flat(a, (209, 0, 252, 17), bg=(126, 72, 24))
    t = T('MANSION_99', where='upper right')
    cap = fit_text(a, t, 8.8, 45, (34, 24, 10), 230.5, 8.0, sx=.64, track=0.1, blur=0.4)
    res.append(dict(en=t, cap=cap, sx=.64, where='upper right'))
    # 2) 愛媛 -> Ehime (orange 1)
    fill_flat(a, (146, 21, 169, 34), bg=(178, 118, 38))
    t = T('MANSION_99', where='orange 1')
    cap = fit_text(a, t, 9.2, 22, (118, 48, 26), 157.0, 28.0, sx=.76, track=0.1, blur=0.4)
    res.append(dict(en=t, cap=cap, sx=.76, where='orange 1'))
    # 3) 温州みかん -> Satsumas (orange 2)
    fill_flat(a, (170, 31, 208, 45), bg=(178, 118, 38))
    t = T('MANSION_99', where='orange 2')
    cap = fit_text(a, t, 9.8, 38, (118, 48, 26), 188.5, 38.0, sx=.72, track=0.1, blur=0.4)
    res.append(dict(en=t, cap=cap, sx=.72, where='orange 2'))
    # 4) 果実センター -> Fruit Center (orange 3)
    fill_flat(a, (170, 45, 208, 58), bg=(178, 118, 38))
    t = T('MANSION_99', where='orange 3')
    cap = fit_text(a, t, 8.4, 39, (48, 72, 36), 188.5, 51.5, sx=.64, track=0.1, blur=0.4)
    res.append(dict(en=t, cap=cap, sx=.64, where='orange 3'))
    # 5) 長野りんご -> Nagano Apples (apple box; keep red apple)
    erase_ink(a, (146, 74, 204, 101), lambda r: (r.mean(2) < 86) & ~(r[..., 0] > r[..., 1] + 45), sigma=1.2, seed=np.array([152., 118., 56.]))
    t = T('MANSION_99', where='apple box')
    cap = fit_text(a, t, 10.0, 56, (40, 26, 14), 175.0, 88.5, sx=.66, track=0.1, blur=0.45)
    res.append(dict(en=t, cap=cap, sx=.66, where='apple box'))
    # 6) ティッシュー -> Tissues (green box)
    fill_flat(a, (212, 72, 252, 114), bg=(48, 58, 32))
    t = T('MANSION_99', where='green box')
    cap = fit_text(a, t, 9.8, 34, (138, 166, 118), 232.0, 92.0, sx=.78, track=0.1, blur=0.45)
    res.append(dict(en=t, cap=cap, sx=.78, where='green box'))
    # 7) 和歌山 -> Wakayama, 8) いよかん -> Iyokan (dark lower)
    fill_flat(a, (188, 174, 232, 200), bg=(30, 27, 16))
    t1 = T('MANSION_99', where='dark lower 1')
    cap1 = fit_text(a, t1, 9.2, 34, (112, 102, 58), 208.0, 181.0, sx=.70, track=0.1, blur=0.45)
    res.append(dict(en=t1, cap=cap1, sx=.70, where='dark lower 1'))
    t2 = T('MANSION_99', where='dark lower 2')
    cap2 = fit_text(a, t2, 9.8, 30, (112, 102, 58), 208.0, 192.5, sx=.76, track=0.1, blur=0.45)
    res.append(dict(en=t2, cap=cap2, sx=.76, where='dark lower 2'))
    return a, res

def mansion_107():
    a = Art('MANSION_107'); o = a.orig; H, W = a.H, a.W
    res = []
    # top block (apple + 長/野 text) -> Nagano Apples
    x0, y0, x1, y1 = 166, 2, 248, 36
    reg = a.c[y0:y1, x0:x1, :3]
    border = np.concatenate([a.c[y0:y1, x0 - 2:x0, :3].reshape(-1, 3), a.c[y0 - 2:y0, x0:x1, :3].reshape(-1, 3)], 0)
    out, _ = fill_smooth(reg, np.ones((y1 - y0, x1 - x0), bool), k=7, iters=200, sigma=2.0, seed=np.median(border, 0))
    a.c[y0:y1, x0:x1, :3] = out
    t = T('MANSION_107', where='top')
    cap = fit_text(a, t, 12.0, 74, (128, 32, 24), 207.0, 18.0, sx=.80, track=0.2, blur=0.45)
    res.append(dict(en=t, cap=cap, sx=.80, where='top'))
    # ヤマネコ運輸 -> Wildcat Transport
    erase_ink(a, (166, 37, 236, 53), lambda r: r.mean(2) < 78, sigma=1.2, seed=np.array([118., 80., 30.]))
    t = T('MANSION_107', where='below apples')
    cap = fit_text(a, t, 9.0, 78, (30, 32, 46), 201.5, 45.0, sx=.68, track=0.1, blur=0.4)
    res.append(dict(en=t, cap=cap, sx=.68, where='below apples'))
    return a, res

# ---------------- MAPOBJ01_198: 64x64 handwritten warning sign ----------------
def mapobj01_198():
    # Left unchanged: the 64x64 texture only has ~56x40 px of note above the existing German line for two full
    # sentences (No entry without permission. / Come in without asking and I'll kill you!).  Honest attempts gave
    # overlapping, unreadable 4-5 px text that looked worse than the original; see report.json.
    a = Art('MAPOBJ01_198')
    return None, [dict(status='left unchanged', en='', cap=None, sx=None, lines=[])]

def mansion_91_fn(): return mansion_91()
def mansion_93_fn(): return mansion_93()
def mansion_99_fn(): return mansion_99()
def mansion_107_fn(): return mansion_107()

# ---------------- MAPOBJ23_302: shop poster ----------------
def poster(id):
    a = Art(id); o = a.orig; H, W = a.H, a.W
    a.requant = True
    res = []
    fill_clear(a, (0, 0, 82, 38))
    r1 = T(id, where='upper left 1'); r2 = T(id, where='upper left 2')
    c_hdr = (232, 232, 234)
    for txt, cy0, cap0 in ((r1, 8.4, 11.2), (r2, 26.4, 11.2)):
        cap = cap0; sx = 0.82
        while render.width(txt, cap, sx, 'narrow', track=0.1) > 74 and cap > 5: cap -= 0.2
        tline(a, txt, cap, c_hdr, 40.5, cy0, angle=0, sx=sx, fnt='narrow', track=0.1, embolden=0.18, W=90, H=24, hard=False)
        res.append(dict(en=txt, cap=round(float(cap), 1), sx=sx, where='header'))
    blue = (90, 166, 217)
    fill_rgb(a, (7, 39, 55, 59), blue)
    t = T(id, where='blue 1').replace('*', '')
    cap = 11.0; sx = 0.84
    while render.width(t, cap, sx, 'narrow', track=0.1) > 50.5 and cap > 6: cap -= 0.2
    tline(a, t, cap, (230, 242, 252), 31.0, 49.0, angle=0, sx=sx, fnt='narrow', track=0.1, embolden=0.14, W=70, H=24, hard=False)
    res.append(dict(en=t, cap=round(float(cap), 1), sx=sx, where='blue 1'))
    fill_rgb(a, (4, 60, 59, 76), blue)
    t = T(id, where='blue 2')
    cap = 9.4; sx = 0.64
    while render.width(t, cap, sx, 'narrow', track=0.1) > 53 and cap > 5: cap -= 0.2
    tline(a, t, cap, (216, 234, 248), 31.5, 68.2, angle=0, sx=sx, fnt='narrow', track=0.1, embolden=0.14, W=70, H=24, hard=False)
    res.append(dict(en=t, cap=round(float(cap), 1), sx=sx, where='blue 2'))
    fill_rgb(a, (6, 83, 59, 93), blue)
    t = T(id, where='blue 5')
    cap = 11.0; sx = 0.78
    while render.width(t, cap, sx, 'narrow', track=0.1) > 53 and cap > 5: cap -= 0.2
    tline(a, t, cap, (240, 245, 250), 32.5, 88.3, angle=0, sx=sx, fnt='narrow', track=0.1, embolden=0.14, W=70, H=24, hard=False)
    res.append(dict(en=t, cap=round(float(cap), 1), sx=sx, where='blue 5'))
    return a, res

def mapobj23_302(): return poster('MAPOBJ23_302')
def x_23_39(): return poster('X_23_39')

# ---------------- MANSION_106 / MAPOBJ01_296: Math textbook ----------------
def math_book(id):
    a = Art(id); o = a.orig; H, W = a.H, a.W
    box = (73, 131, 109, 151)
    reg = a.c[box[1]:box[3], box[0]:box[2], :3]
    lum = reg.mean(2)
    ink = lum < 150
    col = np.median(reg[lum < np.percentile(lum, 20)], 0) if ink.any() else np.array([70, 76, 66.])
    col = np.array(col) * 0.9
    m = cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    out, _ = fill_smooth(reg, m, k=5, iters=100, sigma=1.0)
    a.c[box[1]:box[3], box[0]:box[2], :3] = out
    txt = T(id, where='center textbook')
    cap = 14.0; sx = 0.80
    while render.width(txt, cap, sx, 'serif', track=0.5) > 40 and cap > 6: cap -= 0.3
    tline(a, txt, cap, tuple(col), 91.5, 141.2, sx=sx, fnt='serif', track=0.5, embolden=0.03, blur=0.45, W=70, H=30)
    return a, [dict(en=txt, cap=round(float(cap), 1), sx=sx)]

def mansion_106(): return math_book('MANSION_106')
def mapobj01_296(): return math_book('MAPOBJ01_296')

# ---------------- MANSION_96: Geography textbook (sideways) ----------------
def mansion_96():
    a = Art('MANSION_96'); o = a.orig; H, W = a.H, a.W
    box = (106, 76, 123, 118)
    reg = a.c[box[1]:box[3], box[0]:box[2], :3]
    lum = reg.mean(2)
    ink = lum < 150
    col = np.median(reg[lum < np.percentile(lum, 25)], 0) if ink.any() else np.array([70, 76, 66.])
    col = np.array(col) * 0.92
    m = cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    out, _ = fill_smooth(reg, m, k=5, iters=100, sigma=1.0)
    a.c[box[1]:box[3], box[0]:box[2], :3] = out
    txt = T('MANSION_96', where='sideways textbook')
    cap = 7.8; sx = 0.70
    while render.width(txt, cap, sx, 'serif', track=0.2) > 37 and cap > 5: cap -= 0.2
    tline(a, txt, cap, tuple(col), 114.0, 97.0, angle=90, sx=sx, fnt='serif', track=0.2, embolden=0.03, blur=0.4, W=70, H=24)
    return a, [dict(en=txt, cap=round(float(cap), 1), sx=sx)]

# ---------------- MANSION_82: chore chart + calendar ----------------
def mansion_82():
    a = Art('MANSION_82'); o = a.orig; H, W = a.H, a.W
    lum = o[..., :3].mean(2)
    col_lines = [27, 52, 77, 102, 127, 151, 176, 201]
    row_lines = [17, 35, 52, 70, 90, 110, 132]
    # ---- erase ink inside chart area (x 0..200, y 0..138), protecting grid lines & heart/circle outlines ----
    items = ui_items('MANSION_82')
    # cell text class from ui (row/day grid): days Mon..Sun -> col index 0..6 ; rows 1..5
    days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    cls = {}
    for it in items:
        w = it.get('where') or ''
        for ri in range(1, 6):
            for di, dn in enumerate(days):
                if w == 'row %d %s' % (ri, dn):
                    cls[(ri - 1, di)] = it
    # chart erase: iterate over label/header/cell regions
    erase = np.zeros((H, W), bool)
    # title region
    erase[0:17, 0:201] = True
    # day header row y 18..34
    erase[18:34, 27:201] = True
    # row label column
    erase[36:131, 0:26] = True
    mask_ink = (lum < 190)
    # cells
    for ri in range(5):
        y0, y1 = row_lines[ri + 1] + 2, row_lines[ri + 2] - 1
        for di in range(7):
            x0, x1 = col_lines[di] + 2, col_lines[di + 1] - 1
            it = cls.get((ri, di))
            if it is None: continue
            jp = it.get('jp', '')
            if jp == 'シンジ':
                erase[y0:y1, x0:x1] = True
            elif jp == 'ミ':
                cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
                yy, xx = np.mgrid[y0:y1, x0:x1]
                erase[y0:y1, x0:x1] = ((xx - cx) / 4.0) ** 2 + ((yy - (cy + 0.8)) / 3.6) ** 2 < 1.0
            elif jp == 'ア':
                cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
                yy, xx = np.mgrid[y0:y1, x0:x1]
                erase[y0:y1, x0:x1] = ((xx - cx) / 3.7) ** 2 + ((yy - cy) / 3.7) ** 2 < 1.0
    ink = erase & mask_ink
    m = cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    # protect grid lines: keep pixels at line coords
    m[:, [c for c in col_lines[:-1]]] = False
    # fill with smooth paper
    reg = a.c[0:138, 0:204, :3].copy()
    out, _ = fill_smooth(reg, m[0:138, 0:204], k=5, iters=160, sigma=1.0)
    a.c[0:138, 0:204, :3] = out
    # ---- draw chart text ----
    res = []
    col = (62, 56, 48)
    # title
    t = next(it['en'] for it in items if it.get('where') == 'chart heading')
    tline(a, t, 13.5, col, 106.0, 8.3, sx=.86, fnt='handb', track=0.5, W=130, H=30)
    res.append(dict(en=t, cap=13.5, sx=.86, where='chart heading'))
    # chart day headers
    for di in range(7):
        it = next(it for it in items if it.get('where') == 'chart column %d' % (di + 1))
        cx = (col_lines[di] + col_lines[di + 1]) / 2 + 0.5
        cap = 11.0; sx = 0.82
        while render.width(it['en'], cap, sx, 'handb') > 23 and cap > 7: cap -= 0.5
        tline(a, it['en'], cap, col, cx, 26.3, sx=sx, fnt='handb', track=0, W=40, H=24)
        res.append(dict(en=it['en'], cap=round(float(cap), 1), sx=sx, where='chart column %d' % (di + 1)))
    # row labels (wrap if needed)
    for ri in range(5):
        it = next(it for it in items if it.get('where') == 'row %d label' % (ri + 1))
        txt = it['en']
        cy = (row_lines[ri + 1] + row_lines[ri + 2]) / 2 + 0.5
        cap = 9.8; sx = 0.74
        ctry = cap
        while ctry >= 8.0 and render.width(txt, ctry, sx, 'narrow') > 25: ctry -= 0.2
        if ctry >= 8.0:
            tline(a, txt, ctry, col, 13.0, cy, sx=sx, fnt='narrow', track=0, W=40, H=24)
            used = txt; usedcap = ctry
        else:
            # split into two lines with a natural break
            splits = {'Breakfast': ('Break-', 'fast'), 'Dinner': ('Din-', 'ner'), 'Clean Bath': ('Clean', 'Bath'), 'Laundry': ('Laun-', 'dry')}
            l1, l2 = splits.get(txt, (txt[:4], txt[4:]))
            cap = 8.6
            while max(render.width(l1, cap, sx, 'narrow'), render.width(l2, cap, sx, 'narrow')) > 25 and cap > 5: cap -= 0.2
            tline(a, l1, cap, col, 13.0, cy - cap * 0.58, sx=sx, fnt='narrow', track=0, W=40, H=24)
            tline(a, l2, cap, col, 13.0, cy + cap * 0.58, sx=sx, fnt='narrow', track=0, W=40, H=24)
            used = l1 + l2; usedcap = cap
        res.append(dict(en=used, cap=round(float(usedcap), 1), sx=sx, where='row %d label' % (ri + 1)))
    # cells
    for ri in range(5):
        cy = (row_lines[ri + 1] + row_lines[ri + 2]) / 2 + 0.5
        for di in range(7):
            it = cls.get((ri, di))
            if it is None: continue
            jp = it.get('jp', '')
            cx = (col_lines[di] + col_lines[di + 1]) / 2 + 0.5
            en = it['en']; short = it.get('short', '')
            if jp == 'シンジ':
                txt = short or en
                cap = 10.5 if len(txt) == 1 else 7.0
                tline(a, txt, cap, col, cx, cy, sx=.82, fnt='handb', track=0, W=30, H=24)
                res.append(dict(en=it['en'], used=txt, cap=cap, sx=.82, where=it.get('where')))
            elif jp == 'ミ':
                tline(a, 'M', 9.5, col, cx, cy + 1.0, sx=.9, fnt='handb', track=0, W=24, H=24)
                res.append(dict(en=it['en'], used='M', cap=9.5, sx=.9, where=it.get('where')))
            elif jp == 'ア':
                tline(a, 'A', 9.5, col, cx, cy, sx=.9, fnt='handb', track=0, W=24, H=24)
                res.append(dict(en=it['en'], used='A', cap=9.5, sx=.9, where=it.get('where')))
    # ---- calendar weekday header (y ~155..162, cells 19.7 wide) ----
    # erase tiny kanji on header strip
    hx0, hy0, hx1, hy1 = 6, 161, 140, 169
    reg = a.c[hy0:hy1, hx0:hx1, :3]
    rl = reg.mean(2)
    hm = (rl < 195)
    hm = cv2.dilate(hm.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    hout, _ = fill_smooth(reg, hm, k=5, iters=80, sigma=1.0)
    a.c[hy0:hy1, hx0:hx1, :3] = hout
    for ci in range(7):
        it = next(it for it in items if it.get('where') == 'calendar column %d' % (ci + 1))
        cx = 16.0 + 19.7 * ci
        # Sun..Sat
        txt = it['en']
        cap = 6.4; sx = 0.78
        while render.width(txt, cap, sx, 'narrow', track=0.1) > 17 and cap > 4.5: cap -= 0.2
        tline(a, txt, cap, (132, 130, 122), cx, 164.6, sx=sx, fnt='narrow', track=0.1, W=30, H=16, hard=False)
        res.append(dict(en=txt, cap=round(float(cap), 1), sx=sx, where='calendar column %d' % (ci + 1)))
    return a, res

# ---------------- X_21_17: rotated timetable ----------------
def x_21_17():
    a = Art('X_21_17'); o = a.orig; H, W = a.H, a.W
    lum = o[..., :3].mean(2)
    col_lines = [18, 28, 38, 48, 58, 68, 78]
    row_lines = [151, 160.5, 170.5, 179.5, 188.5, 197.5]
    cell_x = [(20, 27), (30, 37), (40, 47), (50, 57), (60, 67), (70, 77)]
    cell_y = [(153, 159), (162, 169), (172, 178), (181, 187), (190, 196)]
    # erase ink inside card: fill from paper pixels only (exclude grid lines from valid), then keep grid lines
    box = (0, 149, 82, 206)
    reg = a.c[box[1]:box[3], box[0]:box[2], :3]
    rl = reg.mean(2)
    ink = (rl < 180)
    prot = np.zeros_like(ink)
    for cx in col_lines:
        if box[0] <= cx < box[2]: prot[:, cx - box[0]] = True
    for cy in row_lines:
        yy = int(round(cy))
        for d in (-1, 0, 1):
            if box[1] <= yy + d < box[3]: prot[yy + d - box[1], :] = True
    prot[204 - box[1]:, :] = True
    prot[:, 79 - box[0]:] = True
    bad = prot | cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    paper_med = np.median(reg[(rl > 195) & (~prot)], 0) if ((rl > 195) & (~prot)).any() else np.array([225., 232., 225.])
    out, _ = fill_smooth(reg, bad, k=7, iters=300, sigma=1.2, seed=paper_med)
    m = cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    m &= ~prot
    a.c[box[1]:box[3], box[0]:box[2], :3][m] = out[m]
    res = []
    col = (68, 76, 72)
    # heading Timetable rotated 90 (reads top->bottom) in left column x 0..16, y 150..198
    t = T('X_21_17', where='rotated chart heading')
    cap = 8.6; sx = 0.80
    while render.width(t, cap, sx, 'narrow', track=0.1) > 45 and cap > 5: cap -= 0.2
    tline(a, t, cap, col, 8.6, 174.0, angle=90, sx=sx, fnt='narrow', track=0.1, W=60, H=20)
    res.append(dict(en=t, cap=round(float(cap), 1), sx=sx, where='rotated chart heading'))
    # bottom day labels under columns (ui chart column 1..5 = 月..金 -> M T W Th F)
    for ci in range(5):
        it = next(it for it in ui_items('X_21_17') if it.get('where') == 'column %d' % (ci + 1))
        cx = (cell_x[ci][0] + cell_x[ci][1]) / 2 + 0.5
        txt = it['en']
        tline(a, txt, 7.2, col, cx, 201.2, sx=.80, fnt='narrow', track=0, W=20, H=16)
        res.append(dict(en=txt, cap=7.2, sx=.80, where='column %d' % (ci + 1)))
    # cells: period c+1, day r -> Mon..Fri for rows 4,3,2,1,0
    daynames = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']
    items = ui_items('X_21_17')
    for c in range(6):
        for r in range(5):
            where = 'period %d %s' % (c + 1, daynames[4 - r])
            it = next((x for x in items if x.get('where') == where), None)
            if it is None: continue
            txt = it.get('short') or it.get('en')
            cx = (cell_x[c][0] + cell_x[c][1]) / 2 + 0.5
            cy = (cell_y[r][0] + cell_y[r][1]) / 2 + 0.3
            cap = 7.4 if len(txt) <= 1 else 6.6
            tline(a, txt, cap, col, cx, cy, sx=.78, fnt='narrow', track=0, W=20, H=16)
            res.append(dict(en=it['en'], used=txt, cap=cap, sx=.78, where=where))
    return a, res

ORDER = ['mapobj10_265', 'x_11_19', 'x_40_28', 'x_21_24', 'x_21_22', 'x_23_21', 'mapobj01_315', 'mapobj01_340',
         'x_14_14', 'x_15_17', 'mapobj23_302', 'x_23_39', 'mansion_82', 'x_21_17',
         'mansion_91', 'mansion_93', 'mansion_99', 'mansion_107', 'mansion_106', 'mapobj01_296', 'mansion_96',
         'mapobj01_198']
