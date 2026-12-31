"""EVENT/* items."""
import numpy as np, cv2
from common import *

# register extra handwriting fonts (runtime only; lib files untouched)
render.FONTS.update(handb='C:/Windows/Fonts/segoeprb.ttf', ink='C:/Windows/Fonts/Inkfree.ttf',
                    brad='C:/Windows/Fonts/BRADHITC.TTF', script='C:/Windows/Fonts/segoesc.ttf',
                    scriptb='C:/Windows/Fonts/segoescb.ttf', comic='C:/Windows/Fonts/comicbd.ttf')

def txt_line(a, txt, cap, color, cx, cy, angle=0.0, sx=.8, fnt='serif', track=0, embolden=0.0, big=1.0,
             glow=None, shadow=None, outline=None, blur=0.0, alpha=1.0, W=560, H=200, align='center'):
    """draw a single line centred at (cx,cy) (image px), rotated clockwise by angle deg. returns info."""
    Mhi, info = hi_mask(txt, cap, sx=sx, fnt=fnt, track=track, embolden=embolden, big=big, pad=12, W=W, H=H, align=align, K=4)
    hh, ww = Mhi.shape
    w = ww / 4.0; h = hh / 4.0
    sc = 2.0 / 4.0  # hi mask is 4x, dst is 2x
    if abs(angle) < 0.01:
        x0 = int(round((cx - w / 2) * 2)); y0 = int(round((cy - h / 2) * 2))
        Mg = cv2.warpAffine(Mhi, np.array([[sc, 0, x0], [0, sc, y0]], np.float32), (a.W * 2, a.H * 2), flags=cv2.INTER_LINEAR)
        M = cv2.resize(Mg, (a.W, a.H), interpolation=cv2.INTER_AREA)
    else:
        c = np.array([cx, cy]); ang = np.deg2rad(angle); ca, sa = np.cos(ang), np.sin(ang)
        A = np.array([[ca, -sa], [sa, ca]]) * sc
        t = c * 2.0 - A @ np.array([ww / 2.0, hh / 2.0])
        M2 = np.hstack([A, t[:, None]]).astype(np.float32)
        Mg = cv2.warpAffine(Mhi, M2, (a.W * 2, a.H * 2), flags=cv2.INTER_LINEAR, borderValue=0)
        M = cv2.resize(Mg, (a.W, a.H), interpolation=cv2.INTER_AREA)
    M = np.clip(M, 0, 1)
    over_mask(a, M, color, glow=glow, shadow=shadow, outline=outline, blur=blur)
    info.update(cx=cx, cy=cy, angle=angle, w=round(w, 1), h=round(h, 1))
    return M, info

# ---------------- S009_7: NERV logo card (transparent bg, white text) ----------------
def s009_7():
    a = Art('S009_7'); H, W = a.H, a.W
    # erase white text to fully transparent
    reg = a.c[170:280, 55:460]
    m = reg[..., 3] > 2
    m = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    reg[m] = (0, 0, 0, 0)
    t1 = 'Special Agency'
    t2 = 'NERV'
    # find the item and split emphasis if proofreader changed it
    raw = T('S009_7', k=0)
    parts = parse_emph(raw)
    if len(parts) >= 2:
        t1 = ''.join(t for t, b in parts if not b).strip()
        t2 = ''.join(t for t, b in parts if b).strip()
    col = (255, 255, 255, 255)
    cx = 256
    M1, i1 = txt_line(a, t1, 30, col, cx, 174, sx=.82, fnt='serif', track=2.5, embolden=0.025, big=1.0)
    M2, i2 = txt_line(a, t2, 64, col, cx, 242, sx=.86, fnt='serif', track=8, embolden=0.035, big=1.0)
    return a, [dict(en=t1, cap=i1['cap'], sx=i1['sx'], where='line1'), dict(en=t2, cap=i2['cap'], sx=i2['sx'], where='line2')]

def parse_emph(s):
    out = []
    for i, t in enumerate(s.split('*')):
        if t: out.append((t, i % 2 == 1))
    return out or [(s, False)]

# ---------------- S002_9: SAFETY FIRST board (cropped top row) ----------------
def s002_9():
    a = Art('S002_9'); o = a.orig; H, W = a.H, a.W
    # sign white area rows 0..6, x 233..445 : erase dark fragments using white sampled from row 6 clean areas
    x0, x1 = 233, 445
    # estimate white panel colour per column from the brightest pixels in rows 0..7 (the sign paper)
    reg = a.c[0:7, x0:x1, :3]
    lum = reg.mean(2)
    # fill any dark pixel (lum<150) in rows 0..6 with local clean colour: column median of clean pixels rows 1..7
    full = a.orig[0:8, x0:x1, :3]
    for x in range(x0, x1):
        colclean = [y for y in range(0, 8) if o[y, x, :3].mean() > 185 and y != 0]
        if colclean:
            c = np.median(o[colclean, x, :3], 0)
        else:
            c = np.array([232, 224, 204.])
        for y in range(0, 6):
            if o[y, x, :3].mean() < 190:
                a.c[y, x, :3] = c
    # also row 6..7 might contain leftover fragments bottom: clean rows 0..6 only where needed
    txt = T('S002_9', k=0)
    # render big SAFETY FIRST whose descender-less caps sit mostly above the frame: baseline at y=5
    cap = 22; sx = 0.80; fnt = 'sans'
    while render.width(txt, cap, sx, fnt, track=1) > 204 and cap > 8: cap -= 0.5
    w = render.width(txt, cap, sx, fnt, track=1)
    bx = int(round((x0 + x1) / 2 - w / 2))
    Mhi, info = hi_mask(txt, cap, sx=sx, fnt=fnt, track=1, embolden=0.03, pad=10, W=260, H=70, K=4)
    yy, xx = np.mgrid[0:H, 0:W]
    M = np.zeros((H, W), np.float32)
    Mg = cv2.warpAffine(Mhi, np.array([[0.25, 0, bx], [0, 0.25, 4.8 - cap]], np.float32), (W, H), flags=cv2.INTER_AREA)
    M[:] = Mg
    M *= (yy < 6)
    comp(a, M, (52, 36, 16), 0.95)
    return a, [dict(en=txt, cap=cap, sx=sx)]

# ---------------- F015_7: Capacity 10 plaque ----------------
def f015_7():
    a = Art('F015_7'); o = a.orig
    x0, y0, x1, y1 = 432, 88, 477, 97
    reg = a.c[y0:y1, x0:x1, :3]
    lum = reg.mean(2)
    clean = reg[lum > 175]
    bg = np.median(clean, 0) if len(clean) else np.array([236, 236, 230.])
    dark = reg[lum < 150]
    col = np.percentile(dark, 25, axis=0) if len(dark) else np.array([95, 110, 100.])
    reg[:] = bg
    txt = T('F015_7', k=0)
    short = item('F015_7', k=0).get('short')
    use = txt
    # fit inside 41x8 px
    cap = 9.0; sx = 0.80; fnt = 'narrow'
    while render.width(use, cap, sx, fnt, track=0) > 41.5 and cap > 5.5: cap -= 0.25
    if cap < 7.0 and short:
        use = short; cap = 9.5; sx = 0.85
        while render.width(use, cap, sx, fnt, track=0) > 41.5 and cap > 5.5: cap -= 0.25
    info = a.text(use, (x0, y0, x1, y1 + 1), cap, tuple(col), fnt=fnt, sx=sx, align='center', valign='middle', blockalign='center', embolden=0.01)
    return a, [dict(en=use, cap=info['cap'], sx=info['sx'])]

# ---------------- F030_2: green board question ----------------
def f030_2():
    a = Art('F030_2'); o = a.orig; H, W = a.H, a.W
    x0, y0, x1, y1 = 60, 34, 330, 98
    reg = a.c[y0:y1, x0:x1, :3]
    lum = reg.mean(2)
    m = (lum < 165).astype(np.uint8)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    rgb = cv2.inpaint(o[..., :3].clip(0, 255).astype(np.uint8), np.pad(m, ((y0, H - y1), (x0, W - x1))), 5, cv2.INPAINT_TELEA).astype(float)
    k = m > 0
    sm = cv2.GaussianBlur(rgb, (0, 0), 1.2)
    a.c[y0:y1, x0:x1, :3][k] = (0.4 * rgb[y0:y1, x0:x1] + 0.6 * sm[y0:y1, x0:x1])[k]
    txt = T('F030_2', k=0)
    col = (54, 132, 24)
    fnt = 'serif'; sx = 0.80
    cap = fit_cap(txt, 246, fnt, sx, track=0, cap0=16)
    # glyph strip along baseline slope 0.155, starting (68,44)
    TL = (68.0, 43.5); BL = (68.0, 43.5 + cap * 1.02)
    TR = (68.0 + 252, 43.5 + 252 * 0.155); BR = (TR[0], TR[1] + cap * 1.02)
    M, info = text_quad(H, W, txt, cap, [TL, TR, BR, BL], sx=sx, fnt=fnt, track=0, embolden=0.015, pad=8, W=280, H=50)
    over_mask(a, M, col, blur=0.45, alpha=0.95)
    return a, [dict(en=txt, cap=round(cap, 1), sx=sx)]

# ---------------- F094_3: heart door plaque ----------------
def f094_3():
    a = Art('F094_3'); o = a.orig; H, W = a.H, a.W
    # erase dark handwriting inside heart face
    x0, y0, x1, y1 = 185, 70, 350, 180
    reg = a.c[y0:y1, x0:x1, :3]
    lum = reg.mean(2)
    m = (lum < 150).astype(np.uint8)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    rgb = cv2.inpaint(o[..., :3].clip(0, 255).astype(np.uint8), np.pad(m, ((y0, H - y1), (x0, W - x1))), 6, cv2.INPAINT_TELEA).astype(float)
    k = m > 0
    sm = cv2.GaussianBlur(rgb, (0, 0), 1.5)
    a.c[y0:y1, x0:x1, :3][k] = (0.35 * rgb[y0:y1, x0:x1] + 0.65 * sm[y0:y1, x0:x1])[k]
    txt = T('F094_3', k=0)
    lines = txt.split('\n')
    col = (42, 38, 48)
    if len(lines) == 1: lines = [lines[0], '']
    M1, i1 = txt_line(a, lines[0], 20, col, 262, 102, angle=-7.0, sx=.84, fnt='handb', track=0, embolden=0.0, blur=0.3)
    res = [dict(en=lines[0], cap=i1['cap'], sx=i1['sx'])]
    if lines[1]:
        M2, i2 = txt_line(a, lines[1], 26, col, 262, 146, angle=-4.0, sx=.90, fnt='handb', track=0, embolden=0.0, blur=0.3)
        res.append(dict(en=lines[1], cap=i2['cap'], sx=i2['sx']))
    return a, res

# ---------------- F094_4: elder's warning note ----------------
def f094_4():
    a = Art('F094_4'); o = a.orig; H, W = a.H, a.W
    note = Note((91, 20), (394.6, -48.9), (418.5, 239.0), (122.9, 265.0))
    poly = note.poly_mask(H, W) > 0.5
    # inverse v coordinate for every pixel
    Hinv = np.linalg.inv(note.H)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    wv = Hinv[2, 0] * xx + Hinv[2, 1] * yy + Hinv[2, 2]
    u = (Hinv[0, 0] * xx + Hinv[0, 1] * yy + Hinv[0, 2]) / wv
    v = (Hinv[1, 0] * xx + Hinv[1, 1] * yy + Hinv[1, 2]) / wv
    ink = (v > 0.012) & (v < 0.81) & (u > -0.01) & (u < 1.0) & (o[..., :3].mean(2) < 150)
    notred = ~((o[..., 0] > o[..., 1] + 45))
    m = (ink & notred).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    m = cv2.dilate(m, np.ones((7, 7), np.uint8))
    rgb = cv2.inpaint(o[..., :3].clip(0, 255).astype(np.uint8), m * 255, 7, cv2.INPAINT_TELEA).astype(float)
    k = m > 0
    sm = cv2.GaussianBlur(rgb, (0, 0), 1.2)
    a.c[..., :3][k] = (0.3 * rgb[k] + 0.7 * sm[k])
    raw = T('F094_4', where='upper')
    raw2 = T('F094_4', where='lower')
    l1 = raw.split('\n')
    l2 = raw2.split('\n')
    # lines arranged in note local coordinates (W~311, H~247); German line occupies v>~0.80
    col = (38, 36, 44)
    lines = l1 + l2
    caps = [16.6, 20.5, 23.5, 22]
    vcs = [42, 80, 118, 151]
    res = []
    for i, (ln, cap, vc) in enumerate(zip(lines, caps, vcs)):
        # auto shrink to fit width ~280 local px
        while render.width(ln, cap, 0.80, 'handb') > 280 and cap > 12: cap -= 0.5
        inf = note_text(a, note, ln, vc, cap, col, fnt='handb', sx=.80, u_center=0.485, embolden=0.012, blur=0.3)
        res.append(dict(en=ln, cap=cap, sx=.80))
    return a, res

# ---------------- F046_2: blue ballpoint letter on lined paper ----------------
def f046_2():
    a = Art('F046_2'); o = a.orig; H, W = a.H, a.W
    x0, y0, x1, y1 = 60, 0, 500, 256
    reg = a.c[y0:y1, x0:x1, :3]
    r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
    lum = reg.mean(2)
    # blue ink: B noticeably above R
    m = ((b - r > 14) & (lum < 185)).astype(np.uint8)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    rgb = cv2.inpaint(o[..., :3].clip(0, 255).astype(np.uint8), np.pad(m, ((y0, H - y1), (x0, W - x1))), 5, cv2.INPAINT_TELEA).astype(float)
    k = m > 0
    a.c[y0:y1, x0:x1, :3][k] = rgb[y0:y1, x0:x1][k]
    ink = np.median(reg[(b - r > 25) & (lum < 150)], 0) if ((b - r > 25) & (lum < 150)).any() else np.array([85, 90, 150.])
    ink = tuple(float(c) for c in ink)
    raw = [T('F046_2', where='line %d' % (i + 1)) for i in range(4)]
    # measured line baselines: start x, baseline y, angle, nominal cap
    lines = [(80, 47, -4.4, 19.0), (90, 115, -5.9, 15.8), (100, 190, -5.7, 15.8), (132, 258, -5.5, 19.0)]
    res = []
    for i, (x_s, y_b, ang, cap) in enumerate(lines):
        txt = raw[i]
        if not txt: continue
        width = render.width(txt, cap, 0.92, 'hand')
        ang_r = np.deg2rad(ang)
        cx = x_s + width / 2 * np.cos(ang_r); cy = y_b + width / 2 * np.sin(ang_r) - cap * 0.55
        M, inf = txt_line(a, txt, cap, ink, cx, cy, angle=ang, sx=.92, fnt='hand', track=0, embolden=0.0, blur=0.35)
        res.append(dict(en=txt, cap=round(float(cap), 1), sx=.92, where='line %d' % (i + 1)))
    return a, res

# ---------------- F001_3: handwritten celebration note ----------------
def f001_3():
    a = Art('F001_3'); o = a.orig; H, W = a.H, a.W
    note = Note((96, 26), (428, 32), (404, 238), (84, 228))
    poly = note.poly_mask(H, W) > 0.5
    lum = o[..., :3].mean(2)
    ink = poly & (lum < 120)
    m = cv2.dilate(ink.astype(np.uint8), np.ones((7, 7), np.uint8))
    rgb = cv2.inpaint(o[..., :3].clip(0, 255).astype(np.uint8), m * 255, 8, cv2.INPAINT_TELEA).astype(float)
    k = m > 0
    sm = cv2.GaussianBlur(rgb, (0, 0), 2.0)
    a.c[..., :3][k] = (0.25 * rgb[k] + 0.75 * sm[k])
    # catch any missed dark stroke pixels near paper edges/outside hull
    x0, y0, x1, y1 = 80, 16, 444, 245
    sub = a.c[y0:y1, x0:x1, :3]; l2 = sub.mean(2)
    mm = (l2 < 112)
    r_, g_, b_ = sub[..., 0], sub[..., 1], sub[..., 2]
    mm &= ~((r_ - b_ > 12) & (l2 > 95)) & ~((b_ - r_ > 12) & (l2 > 95))
    if mm.any():
        big = np.zeros((a.H, a.W), np.uint8); big[y0:y1, x0:x1] = cv2.dilate(mm.astype(np.uint8), np.ones((5, 5), np.uint8))
        rgb2 = cv2.inpaint(a.c[..., :3].clip(0, 255).astype(np.uint8), big * 255, 8, cv2.INPAINT_TELEA).astype(float)
        kk = big > 0; sm2 = cv2.GaussianBlur(rgb2, (0, 0), 2.0)
        a.c[..., :3][kk] = (0.25 * rgb2[kk] + 0.75 * sm2[kk])
    raw = [T('F001_3', where='top'), T('F001_3', where='middle'), T('F001_3', where='bottom')]
    col = (24, 28, 30)
    info = []
    specs = [(1, 40, 30), (0, 104, 40), (2, 168, 32)]  # (item idx fallback order handled below)
    # lines: top, middle, bottom as in ui
    rows = [(raw[0], 40, 30, 320), (raw[1], 103, 38, 250), (raw[2], 168, 30, 322)]
    for txt, vc, cap0, maxw in rows:
        cap = cap0
        while render.width(txt, cap, 0.78, 'handb') > maxw and cap > 12: cap -= 0.5
        inf = note_text(a, note, txt, vc, cap, col, fnt='handb', sx=.78, u_center=0.5, embolden=0.022, blur=0.35)
        info.append(dict(en=txt, cap=cap, sx=.78))
    return a, info

# ---------------- E001_53 / F053_1: blurred agreement document ----------------
def agreement(id):
    a = Art(id); o = a.orig; H, W = a.H, a.W
    sepia = (id == 'F053_1')
    rgb = o[..., :3]
    lum = rgb.mean(2)
    bg = cv2.medianBlur(rgb.clip(0, 255).astype(np.uint8), 41).astype(float)
    bgl = bg.mean(2)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    if sepia:
        seal = (r - b > 62) & (r - g > 18) & (lum > 92)
    else:
        seal = (r - g > 20) & (r - b > 20) & (r > 110)
    seal = cv2.dilate(seal.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    # text zones: heading (x 280..440, y 0..70), signature block (x 140..300, y 48..250)
    zone = np.zeros((H, W), bool); zone[0:70, 280:445] = True; zone[48:252, 140:300] = True
    m = ((bgl - lum > 30) & zone & (~seal)).astype(np.uint8)
    m = cv2.dilate(m, np.ones((7, 7), np.uint8))
    mm = m.astype(bool)
    clean = cv2.inpaint(rgb.clip(0, 255).astype(np.uint8), m * 255, 8, cv2.INPAINT_TELEA).astype(float)
    sm = cv2.GaussianBlur(clean, (0, 0), 3.0)
    # blend: near seals keep original more; inside mask replace with smooth inpaint
    a.c[..., :3][mm] = (0.25 * clean[mm] + 0.75 * sm[mm])
    ink = (72, 40, 7) if sepia else (86, 86, 86)
    bl = 1.5
    fnt = 'serif'; sx = 0.82
    # heading AGREEMENT cropped at top
    head = T(id, where='cropped heading')
    TL = (291.0, -14.0); TR = (423.0, 27.0); BL = (281.0, 16.0); BR = (413.0, 57.0)
    Mh, ih = text_quad(H, W, head, 30, [TL, TR, BR, BL], sx=0.78, fnt=fnt, track=1, embolden=0.03, pad=8, W=300, H=70)
    over_mask(a, Mh, ink, blur=bl, alpha=0.95)
    res = [dict(en=head, cap=round(ih['cap'], 1), sx=0.78, where='heading')]
    # names
    quads = [
        ((166, 58), (255, 71), (255, 95), (166, 82)),
        ((153, 88), (262, 100), (262, 124), (153, 112)),
        ((152, 123), (245, 136), (245, 160), (152, 147)),
        ((153, 155), (230, 170), (230, 195), (153, 180)),
        ((150, 192), (232, 206), (232, 230), (150, 216)),
    ]
    for i, q in enumerate(quads):
        txt = T(id, where='signature %d' % (i + 1))
        wpx = np.hypot(q[1][0] - q[0][0], q[1][1] - q[0][1])
        cap = fit_cap(txt, wpx * 0.95, fnt, sx, track=0.5, cap0=22)
        M, inf = text_quad(H, W, txt, cap, list(q), sx=sx, fnt=fnt, track=0.5, embolden=0.02, pad=8, W=260, H=60)
        over_mask(a, M, ink, blur=bl, alpha=0.95)
        res.append(dict(en=txt, cap=round(float(cap), 1), sx=sx, where='signature %d' % (i + 1)))
    return a, res

def e001_53(): return agreement('E001_53')
def f053_1(): return agreement('F053_1')

# ---------------- F002_2: Wangoro Movers ad ----------------
def f002_2():
    a = Art('F002_2'); H, W = a.H, a.W
    teal = (95, 194, 200)
    fill = lambda box: fill_rgb_box(a, box, teal)
    def fill_rgb_box(a, box, c):
        x0, y0, x1, y1 = map(int, box); a.c[y0:y1, x0:x1, :3] = np.array(c, float)
    # erase old texts
    fill_rgb_box(a, (176, 103, 336, 123), teal)   # slogan
    fill_rgb_box(a, (82, 121, 446, 202), teal)    # red brand + shadow
    fill_rgb_box(a, (318, 200, 416, 219), teal)   # wan-go-ro line
    fill_rgb_box(a, (86, 226, 182, 254), teal)    # Toll-Free
    # slogan
    t1 = T('F002_2', where='slogan')
    info1 = a.text(t1, (174, 100, 338, 124), 14, (28, 32, 40), fnt='sans', sx=.85, align='center', valign='middle', blockalign='center', embolden=0.025, outline=((248, 248, 248, 255), 2.0))
    # brand (emphasis)
    raw = T('F002_2', where='red brand')
    txt = raw.replace('*', '')
    cap = 31; sx = 0.90
    while render.width(txt, cap, sx, 'sans', track=0) > 344 and cap > 12: cap -= 0.5
    info2 = a.text(txt, (86, 124, 442, 196), cap, (206, 48, 46), fnt='sans', sx=sx, align='center', valign='middle', blockalign='center', embolden=0.035, shadow=((24, 28, 34, 255), 4, 5, 0.8))
    # wan-go-ro-go-ro
    t3 = T('F002_2', where='above number')
    cap3 = fit_cap(t3, 86, 'sans', 0.85, track=0, cap0=11)
    info3 = a.text(t3, (320, 200, 414, 218), cap3, (26, 30, 36), fnt='sans', sx=.85, align='center', valign='middle', blockalign='center', embolden=0.02)
    # Toll-Free
    t4 = T('F002_2', where='left of phone')
    cap4 = fit_cap(t4, 84, 'sans', 0.82, track=0, cap0=14)
    info4 = a.text(t4, (88, 226, 180, 252), cap4, (26, 30, 36), fnt='sans', sx=.82, align='center', valign='middle', blockalign='center', embolden=0.02)
    return a, [dict(en=t1, cap=info1['cap'], sx=info1['sx']), dict(en=txt, cap=info2['cap'], sx=info2['sx']),
               dict(en=t3, cap=round(cap3, 1), sx=.85), dict(en=t4, cap=round(cap4, 1), sx=.82)]

# ---------------- F013_3: J.A. unveiling party hall ----------------
def f013_3():
    a = Art('F013_3'); o = a.orig; H, W = a.H, a.W
    # --- banner ---
    bx0, by0, bx1, by1 = 104, 13, 408, 41
    reg = a.c[by0:by1, bx0:bx1, :3]
    # fill white; match horizontal brightness variation from clean rows (top/bottom rows of banner)
    top = o[12, bx0:bx1, :3]; bot = o[41, bx0:bx1, :3]
    for y in range(by0, by1):
        t = (y - by0) / max(1, by1 - by0 - 1)
        a.c[y, bx0:bx1, :3] = top * (1 - t) + bot * t
    bt = T('F013_3', where='banner')
    fnt = 'serif'; sx = 0.92
    cap = fit_cap(bt, 296, fnt, sx, track=0, cap0=18)
    Mb = a.text(bt, (bx0 + 2, by0 + 1, bx1 - 2, by1 - 1), cap, (26, 24, 28), fnt=fnt, sx=sx, align='center', valign='middle', blockalign='center', embolden=0.02)
    res = [dict(en=bt, cap=Mb['cap'], sx=sx, where='banner')]
    # --- barrel labels ---
    # item order in ui: banner, wreath1..4 (with illegible side columns between)
    items = ui_items('F013_3')
    w_items = [it for it in items if 'wreath' in (it.get('where') or '') and it.get('en')]
    labels = [(4, 37), (91, 125), (403, 441), (498, 512)]
    wrap3 = ['Congrat', 'ulations', 'on J.A.'] if False else None
    for k, (lx0, lx1) in enumerate(labels):
        if k >= len(w_items): break
        txt = w_items[k]['en']
        # erase white face including side columns: x lx0+2..lx1-2, y 184..247
        ex0, ex1 = lx0 + 2, lx1 - 2
        ey0, ey1 = 184, 247
        reg = a.c[ey0:ey1, ex0:ex1, :3]
        lum = reg.mean(2)
        m = (lum < 205).astype(np.uint8)   # dark text + red 祝
        # also red pixels may be bright in R: mark reddish
        r_, g_, b_ = reg[..., 0], reg[..., 1], reg[..., 2]
        m |= ((r_ > g_ + 35) & (r_ > 120)).astype(np.uint8)
        m = cv2.dilate(m, np.ones((3, 3), np.uint8)) > 0
        face, _ = fill_smooth(reg, m, k=5, iters=80, sigma=1.5)
        a.c[ey0:ey1, ex0:ex1, :3] = face
        # wrapped English lines
        if 'J.A.' in txt:
            lines = ['Congrat', 'ulations', 'on J.A.']
        else:
            lines = ['Congrat', 'ulations', 'on the', 'Unveiling']
        col = (36, 30, 26)
        ny = 187.0
        for ln in lines:
            # render each line with hi_mask and place centred on label column
            cap_l = 8.4; sx_l = 0.78
            wnat = render.width(ln, cap_l, sx_l, 'narrow')
            Mhi, inf = hi_mask(ln, cap_l, sx=sx_l, fnt='narrow', track=0.2, embolden=0.015, pad=8, W=int(wnat + 24), H=34, K=4)
            x0 = int(round((ex0 + ex1) / 2 - wnat / 2))
            Mg = cv2.warpAffine(Mhi, np.array([[0.25, 0, x0], [0, 0.25, ny]], np.float32), (W, H), flags=cv2.INTER_AREA)
            M = np.zeros((H, W), np.float32); M[:] = Mg
            # clip to label face
            clip = np.zeros((H, W), np.float32); clip[ey0:ey1, ex0:ex1] = 1
            comp(a, np.clip(M, 0, 1) * clip, col, 0.95)
            ny += 10.0
        res.append(dict(en=txt, cap=8.4, sx=0.78, where='wreath %d' % (k + 1)))
    return a, res

# ---------------- F042_6: monitor wall captions ----------------
def f042_6():
    a = Art('F042_6'); o = a.orig; H, W = a.H, a.W
    # 1) monitor 3 & 4 captions: erase via surrounding-screen inpaint
    regions = [(194, 82, 320, 123), (340, 82, 511, 124)]
    for (x0, y0, x1, y1) in regions:
        lum = o[y0:y1, x0:x1, :3].mean(2)
        light = (lum > 120).astype(np.uint8)
        # text = bright white; exclude bright backgrounds (monitor 4 line1 sits on white bg -> erase all bright too but rebuild bg by inpaint)
        m = cv2.dilate(light, np.ones((5, 5), np.uint8))
        rgb = cv2.inpaint(o[..., :3].clip(0, 255).astype(np.uint8), np.pad(m, ((y0, H - y1), (x0, W - x1))), 5, cv2.INPAINT_TELEA).astype(float)
        k = m > 0
        a.c[y0:y1, x0:x1, :3][k] = rgb[y0:y1, x0:x1][k]
    # 2) Kojiri Pass SS
    x0, y0, x1, y1 = 438, 155, 512, 187
    reg = o[y0:y1, x0:x1, :3]; lum = reg.mean(2)
    m = (lum > 180).astype(np.uint8)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    rgb = cv2.inpaint(o[..., :3].clip(0, 255).astype(np.uint8), np.pad(m, ((y0, H - y1), (x0, W - x1))), 6, cv2.INPAINT_TELEA).astype(float)
    sm = cv2.GaussianBlur(rgb, (0, 0), 1.5)
    k = m > 0
    a.c[y0:y1, x0:x1, :3][k] = (0.3 * rgb[y0:y1, x0:x1] + 0.7 * sm[y0:y1, x0:x1])[k]
    # draw captions
    res = []
    items = ui_items('F042_6')
    def draw_cap(txt, box, cap, sx, color=(250, 250, 250), outline=((16, 18, 24, 255), 1.5), align='left'):
        w = render.width(txt, cap, sx, 'narrow', 0.2)
        x0, y0, x1, y1 = box
        bx = (x0, y0, x0 + w + 4, y1) if align == 'left' else box
        inf = a.text(txt, (int(round(x0)), y0, int(round(x0 + w + 2)), y1), cap, color, fnt='narrow', sx=sx, track=0.2, align='left', valign='middle', blockalign='left', embolden=0.028, outline=outline)
        return dict(en=txt, cap=round(float(cap), 1), sx=sx, w=round(w, 1))
    # monitor 3
    t = T('F042_6', where='top monitor 3, line 1'); cap = fit_cap(t, 64, 'narrow', 0.85, track=0.2, cap0=13)
    res.append(draw_cap(t, (197, 83, 263, 101), cap, 0.85))
    t = T('F042_6', where='top monitor 3, line 2'); cap = fit_cap(t, 113, 'narrow', 0.80, track=0.2, cap0=13)
    res.append(draw_cap(t, (199, 102, 314, 122), cap, 0.80))
    # monitor 4
    t = T('F042_6', where='top monitor 4, line 1'); cap = fit_cap(t, 72, 'narrow', 0.85, track=0.2, cap0=14)
    res.append(draw_cap(t, (346, 83, 420, 101), cap, 0.85))
    t = T('F042_6', where='top monitor 4, line 2'); cap = fit_cap(t, 168, 'narrow', 0.80, track=0.2, cap0=15)
    res.append(draw_cap(t, (337, 100, 507, 124), cap, 0.80))
    # Kojiri Pass SS
    t = T('F042_6', where='bottom right')
    cap = 13.5; sx = 0.86
    w = render.width(t, cap, sx, 'narrow', 0.2)
    # place starting x=442 baseline y=178, clipped at right edge automatically
    a.text(t, (442, 158, 442 + int(w) + 6, 184), cap, (242, 250, 253), fnt='narrow', sx=sx, track=0.2, align='left', valign='middle', blockalign='left', embolden=0.03, shadow=((150, 190, 220, 255), 0, 1, 0.6))
    res.append(dict(en=t, cap=cap, sx=sx, where='bottom right'))
    return a, res

# ---------------- BS004_7: Operations Plan cover ----------------
def bs004_7():
    a = Art('BS004_7'); o = a.orig; H, W = a.H, a.W
    ang = np.deg2rad(-20.6)
    u = np.array([np.cos(ang), np.sin(ang)])     # along text
    v = np.array([-np.sin(ang), np.cos(ang)])    # down
    rgb = o[..., :3]
    redpix = (rgb[..., 0] > rgb[..., 1] + 30) & (rgb[..., 0] > 90)
    redx = cv2.dilate(redpix.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    lum = rgb.mean(2)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # coordinate frame of headline strip TL (91,55)
    pu0 = (xx - 91) * u[0] + (yy - 55) * u[1]
    pv0 = (xx - 91) * v[0] + (yy - 55) * v[1]
    # underline protection band: pv ~ 94.4, pu in [0, 325]
    under = (np.abs(pv0 - 94.4) < 5.5) & (pu0 > 2) & (pu0 < 326)
    # strips defined in own coords
    strips = [((88, 52), 312, 86), ((118, 157), 294, 31), ((183, 173), 182, 30)]
    die = np.zeros((H, W), bool)
    for (ox, oy), L, Hh in strips:
        pu = (xx - ox) * u[0] + (yy - oy) * u[1]
        pv = (xx - ox) * v[0] + (yy - oy) * v[1]
        die |= (pu > -14) & (pu < L + 6) & (pv > -14) & (pv < Hh + 8)
    # silhouette exclusion (bottom blob)
    sil = (yy > 180) & (xx > 262) & (xx < 410)
    ink = die & (lum < 175) & (~redpix) & (~under) & (~sil)
    m = cv2.dilate(ink.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    m &= ~under & ~redpix
    # smooth 2D polynomial background fit on clean paper pixels
    xs = np.linspace(-1, 1, W)[None, :].repeat(H, 0); ys = np.linspace(-1, 1, H)[:, None].repeat(W, 1)
    def basis(x, y):
        return np.stack([np.ones_like(x), x, y, x * x, x * y, y * y, x ** 3, x * x * y, x * y * y, y ** 3,
                         x ** 4, x ** 3 * y, x * x * y * y, x * y ** 3, y ** 4], -1)
    valid = (~m) & (~redx) & (~((lum < 120) & (yy > 175) & (xx > 250))) & (~((lum < 100) & (xx < 100) & (yy > 120)))
    # also exclude any strong dark pixel (underline, silhouette) from fit
    valid &= (lum > 110)
    sel = valid & (xx % 3 == 0) & (yy % 3 == 0)
    B = basis(xs[sel], ys[sel]); coef = []
    for c in range(3):
        cc, *_ = np.linalg.lstsq(B, rgb[..., c][sel], rcond=None); coef.append(cc)
    cls = np.stack([tolist()[0] for tolist in [cc]], 0) if False else None
    bgpred = np.stack([basis(xs, ys) @ coef[c] for c in range(3)], -1)
    # blend residual paper texture: add high-frequency residual from original in valid area near mask? keep simple smooth + slight noise
    rng = np.random.default_rng(3)
    fillv = bgpred + rng.normal(0, 1.2, bgpred.shape)
    mm = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    mm &= ~redx & ~under & ~sil
    a.c[..., :3][mm] = np.clip(fillv[mm], 0, 255)
    # soften seam
    sm = cv2.GaussianBlur(a.c[..., :3], (0, 0), 1.0)
    seam = m & (~ink)
    a.c[..., :3][seam] = sm[seam]
    res = []
    col = (10, 10, 12)
    redprotect = (~redx).astype(np.float32)
    def draw_line(txt, TL, L, Hh, cap, sx, track, emb):
        TLv = np.array(TL, float)
        pts = [tuple(TLv), tuple(TLv + L * u), tuple(TLv + L * u + Hh * v), tuple(TLv + Hh * v)]
        M, inf = text_quad(H, W, txt, cap, pts, sx=sx, fnt='serif', track=track, embolden=emb, pad=10, W=int(L * 0.6 + 80), H=int(cap * 2.2 + 30))
        M = M * redprotect
        over_mask(a, M, col, blur=0.5)
        return dict(en=txt, cap=cap, sx=sx)
    t = T('BS004_7', where='headline').replace('*', '')
    res.append(dict(draw_line(t, (93, 56), 302, 80, 42, 0.74, 1, 0.035), where='headline'))
    t = T('BS004_7', where='subtitle')
    res.append(dict(draw_line(t, (119, 159), 287, 27, 20, 0.72, 0.5, 0.025), where='subtitle'))
    t = T('BS004_7', where='parenthesis')
    res.append(dict(draw_line(t, (185, 175), 175, 26, 19, 0.72, 0.5, 0.025), where='parenthesis'))
    return a, res

# ---------------- F000_31: fire bucket label (bottom cropped) ----------------
def f000_31():
    a = Art('F000_31'); o = a.orig; H, W = a.H, a.W
    box = (143, 208, 308, 256)
    reg = o[box[1]:box[3], box[0]:box[2], :3]
    r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
    lum = reg.mean(2)
    # dark maroon text on greenish band
    ink = (r > g - 26) & (lum < 72)
    ink = cv2.dilate(ink.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    out, _ = fill_smooth(a.c[box[1]:box[3], box[0]:box[2], :3].copy(), ink, k=7, iters=200, sigma=1.6,
                         seed=np.array([56., 80., 64.]))
    a.c[box[1]:box[3], box[0]:box[2], :3] = out
    t = T('F000_31', k=0)
    from p_maps import fit_text
    cap = fit_text(a, t, 25.0, 162, (66, 17, 13), 225.0, 226.0, sx=.78, fnt='narrow', track=0.3, blur=0.4, embolden=0.03)
    # darken ink slightly / no extra
    return a, [dict(en=t, cap=cap, sx=.78)]

ORDER = ['s009_7', 's002_9', 'f015_7', 'f030_2', 'f094_3', 'f094_4', 'f046_2', 'f001_3', 'e001_53', 'f053_1',
         'f002_2', 'f013_3', 'f042_6', 'bs004_7', 'f000_31']
