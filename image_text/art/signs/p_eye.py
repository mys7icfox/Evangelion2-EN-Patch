"""EYECAT_3..6: sepia/blue/green/purple screenshot collages with small captions."""
import numpy as np, cv2
from common import *
from p_maps import tline, fill_flat, fit_text, erase_ink
from p_magi import grid_mask

def split_emph(raw):
    t = raw.replace('*', '').strip()
    return t

# ---------------- EYECAT_3 (sepia) ----------------
def eyecat_3():
    a = Art('EYECAT_3'); o = a.orig; H, W = a.H, a.W
    res = []
    # 1) HOPE tile (x 0..32, y 185..206) : erase 希望, draw HOPE, overlay grid
    fill_flat(a, (1, 185, 33, 206), bg=(10, 6, 4), noise=0.8)
    t = split_emph(T('EYECAT_3', where='left edge'))
    tline(a, t, 12.5, (152, 96, 52), 15.5, 195.5, sx=.78, fnt='narrow', track=0.2, embolden=0.03, glow=((96, 52, 16, 255), 1.6, 0.5), blur=0.45, W=40, H=20)
    G = grid_mask(H, W)
    sub = np.zeros((H, W), np.float32); sub[185:206, 1:33] = G[185:206, 1:33]
    comp(a, sub, (96, 88, 78), 0.55)
    res.append(dict(en=t, cap=12.5, sx=.78, where='left edge'))
    # 2) Mission accomplished (black tile around x 126..205, y 206..238)
    fill_flat(a, (128, 207, 204, 236), bg=(4, 3, 3), noise=0.6)
    t = split_emph(T('EYECAT_3', where='middle left'))
    parts = t.split(' ')
    if len(parts) >= 2:
        l1 = ' '.join(parts[:1]); l2 = ' '.join(parts[1:])
    else:
        l1, l2 = t, ''
    tline(a, l1, 10.0, (238, 216, 170), 166.5, 216.0, sx=.84, fnt='serif', track=0.2, embolden=0.03, blur=0.4, W=80, H=24)
    if l2:
        tline(a, l2, 8.4, (238, 216, 170), 166.5, 227.5, sx=.74, fnt='serif', track=0.2, embolden=0.03, blur=0.4, W=80, H=24)
    res.append(dict(en=t, used=l1 + ' / ' + l2, cap=10.0, sx=.84, where='middle left'))
    # 3) Operations Plan thumbnail doc (x 214..293, y 82..128)
    box = (214, 82, 293, 128)
    reg = a.c[box[1]:box[3], box[0]:box[2], :3]
    r = reg[..., 0]
    ink = (r < 92)
    ink = cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    paper = np.median(reg[(r > 105)], 0) if (r > 105).any() else np.array([170., 110., 50.])
    out, _ = fill_smooth(reg, ink, k=5, iters=140, sigma=1.2, seed=paper)
    a.c[box[1]:box[3], box[0]:box[2], :3] = out
    t = split_emph(T('EYECAT_3', where='top center document'))
    ang = np.deg2rad(-15.0)
    u = np.array([np.cos(ang), np.sin(ang)]); v = np.array([-np.sin(ang), np.cos(ang)])
    TL = np.array([217.0, 91.5]); L = 72.0; Hh = 16.0
    pts = [tuple(TL), tuple(TL + L * u), tuple(TL + L * u + Hh * v), tuple(TL + Hh * v)]
    M, inf = text_quad(H, W, t, 12.0, pts, sx=0.78, fnt='serif', track=0.2, embolden=0.035, pad=8, W=240, H=50)
    over_mask(a, M, (58, 26, 10), blur=0.35)
    # redraw underline (dark brown, 2px)
    for k in range(2):
        for xx in range(215, 293):
            yy = int(round(108 - (108 - 85) * (xx - 214) / (292 - 214))) + k
            if 0 <= yy < H:
                a.c[yy, xx, :3] = (56, 24, 10)
    res.append(dict(en=t, cap=12.0, sx=.78, where='top center document'))
    # 4) Angel destroyed (dim red, upper right)
    fill_flat(a, (314, 97, 384, 117), bg=(5, 3, 3), noise=0.6)
    t = split_emph(T('EYECAT_3', where='upper right'))
    cap = fit_text(a, t, 8.6, 68, (126, 36, 22), 349.0, 107.0, sx=.72, track=0.1, blur=0.5)
    res.append(dict(en=t, cap=cap, sx=.72, where='upper right'))
    # 5) Pilot confirmed dead (gold, right center)
    fill_flat(a, (382, 252, 448, 276), bg=(4, 4, 4), noise=0.6)
    t = split_emph(T('EYECAT_3', where='right center'))
    fit_text(a, 'Pilot confirmed', 8.8, 63, (228, 162, 66), 415.0, 260.4, sx=.70, track=0.1, blur=0.35)
    fit_text(a, 'dead', 8.8, 40, (228, 162, 66), 415.0, 270.4, sx=.74, track=0.1, blur=0.35)
    res.append(dict(en=t, used='Pilot confirmed / dead', cap=8.8, sx=.70, where='right center'))
    # 6) Private Party Today (cream card lower left)
    box = (1, 247, 52, 288)
    reg = a.c[box[1]:box[3], box[0]:box[2], :3]
    lum = reg.mean(2)
    ink = cv2.dilate((lum < 105).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    cardc = np.median(reg[lum > 130], 0) if (lum > 130).any() else np.array([206., 164., 82.])
    out, _ = fill_smooth(reg, ink, k=5, iters=120, sigma=1.0, seed=cardc)
    a.c[box[1]:box[3], box[0]:box[2], :3] = out
    t = split_emph(T('EYECAT_3', where='lower left sign'))
    words = t.split(' ')
    if len(words) >= 3:
        rows = [(words[0], 255.6, 8.8), (words[1], 267.0, 9.4), (' '.join(words[2:]), 278.4, 9.4)]
    else:
        rows = [(t, 267.0, 10.0)]
    for txt, cy, cap in rows:
        cap = fit_text(a, txt, cap, 44, (46, 26, 12), 25.5, cy, sx=.80, fnt='handb', track=0, embolden=0.0, blur=0.3)
    res.append(dict(en=t, used=' / '.join(r[0] for r in rows), cap=9.4, sx=.80, where='lower left sign'))
    # 7) Stalemate (dim red bottom left)
    fill_flat(a, (0, 378, 48, 402), bg=(9, 5, 5), noise=0.6)
    t = split_emph(T('EYECAT_3', where='bottom left'))
    cap = fit_text(a, t, 9.4, 38, (120, 34, 20), 20.0, 391.0, sx=.76, track=0.1, blur=0.5)
    res.append(dict(en=t, cap=cap, sx=.76, where='bottom left'))
    return a, res

# ---------------- EYECAT_4 (blue) ----------------
def eyecat_4():
    a = Art('EYECAT_4'); o = a.orig; H, W = a.H, a.W
    res = []
    # 1) upper middle: No enemy data. / Close combat avoided.
    fill_flat(a, (213, 60, 259, 85), bg=(2, 7, 20), noise=0.8)
    t = split_emph(T('EYECAT_4', where='upper middle'))
    fit_text(a, 'No enemy data.', 6.6, 46, (64, 120, 204), 236.0, 66.0, sx=.68, fnt='narrow', track=0.1, blur=0.35)
    fit_text(a, 'Close combat', 6.6, 44, (64, 120, 204), 236.0, 73.3, sx=.68, fnt='narrow', track=0.1, blur=0.35)
    fit_text(a, 'avoided.', 6.6, 44, (64, 120, 204), 236.0, 80.6, sx=.68, fnt='narrow', track=0.1, blur=0.35)
    res.append(dict(en=t, used='No enemy data. / Close combat / avoided.', cap=6.6, sx=.68, where='upper middle'))
    # 2) upper right: Intercept systems engaged / at the defense line
    fill_flat(a, (379, 91, 455, 118), bg=(2, 7, 19), noise=0.8)
    t = split_emph(T('EYECAT_4', where='upper right'))
    fit_text(a, 'Intercept systems engaged', 6.8, 74, (74, 142, 216), 416.0, 99.4, sx=.64, fnt='narrow', track=0.1, blur=0.35, glow=((30, 80, 160, 255), 1.4, 0.4))
    fit_text(a, 'at the defense line', 7.6, 70, (74, 142, 216), 415.0, 110.6, sx=.70, fnt='narrow', track=0.1, blur=0.35, glow=((30, 80, 160, 255), 1.4, 0.4))
    res.append(dict(en=t, used='Intercept systems engaged / at the defense line', cap=6.8, sx=.64, where='upper right'))
    # 3) MAGI: No answer possible (center left)
    fill_flat(a, (124, 212, 234, 236), bg=(4, 12, 30), noise=1.0)
    t = split_emph(T('EYECAT_4', where='center left'))
    cap = fit_text(a, t, 9.4, 104, (132, 206, 250), 179.0, 222.0, sx=.69, fnt='narrow', track=0.2, blur=0.35, glow=((26, 96, 210, 255), 2.2, 0.55))
    res.append(dict(en=t, cap=cap, sx=.69, where='center left'))
    return a, res

# ---------------- EYECAT_5 (green) ----------------
def eyecat_5():
    a = Art('EYECAT_5'); o = a.orig; H, W = a.H, a.W
    res = []
    # 1) Mission accomplished (upper left, green on black)
    fill_flat(a, (66, 93, 124, 115), bg=(3, 6, 3), noise=0.6)
    t = split_emph(T('EYECAT_5', where='upper left'))
    parts = t.split(' ')
    l1 = parts[0]; l2 = ' '.join(parts[1:]) if len(parts) > 1 else ''
    fit_text(a, l1, 9.0, 52, (72, 166, 84), 96.0, 100.6, sx=.78, fnt='narrow', track=0.1, blur=0.4)
    if l2: fit_text(a, l2, 8.2, 54, (72, 166, 84), 96.0, 110.6, sx=.72, fnt='narrow', track=0.1, blur=0.4)
    res.append(dict(en=t, used=l1 + ' / ' + l2, cap=9.0, sx=.78, where='upper left'))
    # 2) Angel destroyed (upper right, dim green)
    fill_flat(a, (390, 58, 440, 76), bg=(2, 4, 2), noise=0.5)
    t = split_emph(T('EYECAT_5', where='upper right'))
    cap = fit_text(a, t, 8.4, 50, (40, 104, 46), 415.0, 67.0, sx=.66, fnt='narrow', track=0.1, blur=0.45)
    res.append(dict(en=t, cap=cap, sx=.66, where='upper right'))
    # 3) Emergency Call-Up (center, white-green on black)
    fill_flat(a, (247, 175, 297, 197), bg=(3, 5, 3), noise=0.6)
    t = split_emph(T('EYECAT_5', where='center'))
    if ' ' in t and len(t) > 14:
        words = t.split(' ')
        l1 = words[0]; l2 = ' '.join(words[1:])
    else:
        l1, l2 = t, ''
    fit_text(a, l1, 9.0, 46, (112, 212, 124), 270.0, 182.0, sx=.72, fnt='narrow', track=0.1, blur=0.4)
    if l2: fit_text(a, l2, 9.0, 46, (112, 212, 124), 270.0, 191.8, sx=.72, fnt='narrow', track=0.1, blur=0.4)
    res.append(dict(en=t, used=l1 + (' / ' + l2 if l2 else ''), cap=9.0, sx=.72, where='center'))
    # 4) DENIED (right edge, rotated, cut at edge)
    fill_flat(a, (472, 162, 512, 192), bg=(3, 6, 3), noise=0.6)
    t = split_emph(T('EYECAT_5', where='right edge'))
    tline(a, t, 12.0, (66, 164, 80), 496.0, 178.0, angle=28.0, sx=.74, fnt='narrow', track=0.2, embolden=0.03, blur=0.45, glow=((16, 80, 26, 255), 1.5, 0.5), W=70, H=26)
    res.append(dict(en=t, cap=12.0, sx=.74, where='right edge'))
    # 5) Operation launched (lower right, green on black)
    fill_flat(a, (317, 299, 384, 322), bg=(3, 6, 3), noise=0.6)
    t = split_emph(T('EYECAT_5', where='lower right'))
    cap = fit_text(a, t, 8.0, 62, (64, 154, 76), 352.0, 310.5, sx=.62, fnt='narrow', track=0.1, blur=0.4)
    res.append(dict(en=t, cap=cap, sx=.62, where='lower right'))
    return a, res

# ---------------- EYECAT_6 (purple) ----------------
def eyecat_6():
    a = Art('EYECAT_6'); o = a.orig; H, W = a.H, a.W
    res = []
    # 1) dalphon (upper left edge)
    fill_flat(a, (0, 86, 52, 121), bg=(9, 5, 15), noise=0.8)
    t = split_emph(T('EYECAT_6', where='upper left edge'))
    cap = fit_text(a, t, 12.0, 47, (128, 80, 170), 24.5, 103.5, sx=.76, fnt='narrow', track=0.1, blur=0.5)
    res.append(dict(en=t, cap=cap, sx=.76, where='upper left edge'))
    # 2) Attack (center, big lavender-white)
    fill_flat(a, (232, 207, 280, 240), bg=(4, 3, 6), noise=0.7)
    t = split_emph(T('EYECAT_6', where='center'))
    cap = fit_text(a, t, 15.5, 53, (224, 200, 242), 256.0, 222.5, sx=.80, fnt='serif', track=0.5, embolden=0.035, blur=0.45, glow=((120, 80, 170, 255), 2.0, 0.45))
    res.append(dict(en=t, cap=cap, sx=.80, where='center'))
    # 3) Stalemate (right center, dim purple)
    fill_flat(a, (392, 88, 448, 119), bg=(6, 3, 12), noise=0.6)
    t = split_emph(T('EYECAT_6', where='right center'))
    cap = fit_text(a, t, 9.0, 45, (66, 42, 118), 421.5, 105.0, sx=.74, fnt='narrow', track=0.1, blur=0.45)
    res.append(dict(en=t, cap=cap, sx=.74, where='right center'))
    # 4) Shamshel (lower left)
    fill_flat(a, (60, 328, 132, 360), bg=(7, 4, 12), noise=0.7)
    t = split_emph(T('EYECAT_6', where='lower left'))
    cap = fit_text(a, t, 14.0, 64, (118, 68, 158), 97.0, 345.0, sx=.76, fnt='narrow', track=0.1, blur=0.5)
    res.append(dict(en=t, cap=cap, sx=.76, where='lower left'))
    return a, res

ORDER = ['eyecat_3', 'eyecat_4', 'eyecat_5', 'eyecat_6']
