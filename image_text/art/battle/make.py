"""Battle HUD / result / study / JA art regeneration (group 'battle').
Runs from scratch: renders every assigned id from tr/ui.json at run time.
Usage: python make.py [id ...]   (no args = all ids of the group)
"""
from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys, os, json, math, re
sys.path.insert(0, EV+'lib')
import numpy as np, art, render
from PIL import Image

ROOT = EV
HERE = os.path.dirname(os.path.abspath(__file__))
UI = {e['id']: e for e in json.load(open(ROOT + 'tr/ui.json', encoding='utf-8'))}
REPORT = []
ONLY = set(sys.argv[1:])
YEL = (253, 241, 141)
YEL33 = (253, 250, 189)


def items(id):
    return UI[id]['items']


def en(id, sprite=None, idx=None):
    """current translation for id / sprite (or item index). Returns (en, short)."""
    its = items(id)
    if idx is not None:
        it = its[idx]
    else:
        cand = [q for q in its if q.get('sprite') == sprite]
        if not cand:
            raise KeyError('%s sprite %r not in ui.json' % (id, sprite))
        it = cand[0]
    return it.get('en', ''), it.get('short')


def split_emph(s):
    """'*3RD* ANGEL' -> ('3RD', 'ANGEL')"""
    parts = [p for p in s.split('*') if p]
    if len(parts) == 2 and s.startswith('*'):
        return parts[0], parts[1].strip()
    raise ValueError(s)


def rec(id, where, en_used, cap, sx, status='done', remark=''):
    REPORT.append(dict(id=id, where=where, en_used=en_used, cap=cap, sx=sx, status=status, remark=remark))


def ink_bbox(a, box=None, thr=20):
    """bbox (x0,x1,y0,y1 inclusive) of canvas alpha>thr inside box=[x0,y0,x1,y1)"""
    if box is None:
        x0, y0, x1, y1 = 0, 0, a.W, a.H
    else:
        x0, y0, x1, y1 = box
    m = a.c[y0:y1, x0:x1, 3] > thr
    ys, xs = np.where(m)
    if not len(xs):
        return None
    return (int(xs.min()) + x0, int(xs.max()) + x0, int(ys.min()) + y0, int(ys.max()) + y0)


def draw(a, txt, box, cap, color, **kw):
    """wrapper around a.text that records info; returns info"""
    info = a.text(txt, box, cap, color, **kw)
    return info


def save(a):
    e = a.save()
    return e


def verify(a, id):
    """rule 1 check: every changed pixel must lie inside some sprite's 1px-inset rect
    (or anywhere in the texture when the id has no sprite table)."""
    changed = np.abs(a.c - a.orig).max(2) > .5
    if not changed.any():
        return 0
    if a.sprites:
        allowed = np.zeros(changed.shape, bool)
        for x, y, w, h in a.sprites:
            allowed[y + 1:y + h - 1, x + 1:x + w - 1] = True
        ink = a.c[..., 3] > 1
        bad = changed & ~allowed & ink          # new ink touching a 1px margin ring
        anyrect = np.zeros(changed.shape, bool)
        for x, y, w, h in a.sprites:
            anyrect[y:y + h, x:x + w] = True
        bad |= changed & ~anyrect & ink         # new ink outside every sprite rect
        erased_outside = changed & ~anyrect & ~ink
    else:
        bad = np.zeros(changed.shape, bool)
    ys, xs = np.where(bad)
    if len(xs):
        print('  !! %s: %d changed px outside sprite insets, bbox x %d..%d y %d..%d' % (id, len(xs), xs.min(), xs.max(), ys.min(), ys.max()))
    return int(len(xs))


# =====================================================================
# BTL2D_29 / JA_36  (identical sheet layout, same function for both)
# =====================================================================
def gaps(a):
    "clear Japanese ink that spilled between the sprite rects of a transparent sheet"
    m=np.ones((a.H,a.W),bool)
    for x,y,w,h in a.sprites: m[y:y+h,x:x+w]=False
    a.c[m]=(0,0,0,0)


def corner(a,x,y,w,h,n,which):
    "put the original pixels of a cut or rounded corner back (triangle of n pixels)"
    yy,xx=np.mgrid[0:h,0:w];m=np.zeros((h,w),bool)
    if 'tl' in which: m|=xx+yy<=n
    if 'bl' in which: m|=xx+(h-1-yy)<=n
    if 'tr' in which: m|=(w-1-xx)+yy<=n
    if 'br' in which: m|=(w-1-xx)+(h-1-yy)<=n
    a.c[y:y+h,x:x+w][m]=a.orig[y:y+h,x:x+w][m]


def flat_panel(a,k,keep=4):
    "tutorial panels: one flat interior colour taken from the clean ring just inside the border, no ghost of the old glyphs"
    from scipy import ndimage as nd
    x,y,w,h=a.sprites[k];o=a.orig[y:y+h,x:x+w];yel=(o[...,0]>200)&(o[...,1]>120)&(o[...,2]<110)&(o[...,3]>200)
    lab,n=nd.label(~yel);c=lab[h//2,6:w-6];c=np.bincount(c[c>0]).argmax();ins=nd.binary_fill_holes(lab==c);d=nd.distance_transform_edt(np.pad(ins,1))[1:-1,1:-1]
    core=nd.binary_dilation(o[...,:3].sum(2)>600,np.ones((9,9)));ring=(d>keep-1)&(d<=keep+1)&~core
    a.c[y:y+h,x:x+w][d>keep]=np.median(o[ring],0)


def build_b29(id):
    a = art.Art(id)
    yel = YEL
    its = items(id)
    # --- sprites 11..15 : unit tags (big numeral + UNIT), pilot name untouched
    bigcap, bigsx = 30.0, 0.75
    unitcap, unitsx = 13.0, 0.72
    # erase boxes for 号機 top row per sprite (measured)
    kok_top = {11: 17, 12: 16, 13: 17, 14: 18, 15: 18}
    for k in range(11, 16):
        x, y, w, h = a.sprites[k]
        en_s, _ = en(id, sprite=k)
        num = en_s.split('-')[-1]
        a.fill((x + 0, y + 0, x + 35, y + h))                 # big kanji zone
        a.fill((x + 35, y + kok_top[k], x + 75, y + h))       # 号機 zone
        i1 = a.text(num, (x + 1, y + 1, x + 35, y + 38), bigcap, yel, fnt='serif', sx=bigsx, embolden=0.02 * bigcap)
        i2 = a.text('UNIT', (x + 36, y + 17, x + 74, y + 36), unitcap, yel, fnt='serif', sx=unitsx, embolden=0.02 * unitcap)
        rec(id, 'sprite %d' % k, num + ' / UNIT', bigcap, round(i1['sx'], 3),
            remark='big numeral cap %g sx %.3f in place of kanji; small UNIT cap %g sx %.3f in place of 号機; pilot name untouched' % (bigcap, bigsx, unitcap, i2['sx']))
    # --- sprite 16 BOTH
    x, y, w, h = a.sprites[16]
    en_s, _ = en(id, sprite=16)
    a.fill((x, y, x + w, y + h))
    i = a.text(en_s, (x + 1, y + 1, x + w - 1, y + h - 1), 12.0, yel, fnt='serif', sx=0.62, embolden=0.24)
    rec(id, 'sprite 16', en_s, 12.0, round(i['sx'], 3))
    # --- sprites 17..21 big numerals
    for k in range(17, 22):
        x, y, w, h = a.sprites[k]
        en_s, _ = en(id, sprite=k)
        a.fill((x, y, x + w, y + h))
        i = a.text(en_s, (x + 1, y + 1, x + w - 1, y + h - 1), bigcap, yel, fnt='serif', sx=bigsx, embolden=0.02 * bigcap)
        rec(id, 'sprite %d' % k, en_s, bigcap, round(i['sx'], 3))
    # --- sprites 22..36 angel tags: big ordinal, small ANGEL bottom right, upper right left free
    ocap, osx = 22.0, 0.65
    acap, asx = 9.5, 0.60
    for k in range(22, 37):
        x, y, w, h = a.sprites[k]
        en_s, _ = en(id, sprite=k)
        big, small = split_emph(en_s)
        a.fill((x, y, x + w, y + h))
        i1 = a.text(big, (x + 1, y + 2, x + 54, y + 38), ocap, yel, fnt='serif', sx=osx, embolden=0.02 * ocap)
        i2 = a.text(small, (x + 57, y + 18, x + 88, y + 36), acap, yel, fnt='serif', sx=asx, embolden=0.02 * acap)
        rec(id, 'sprite %d' % k, en_s, ocap, round(i1['sx'], 3),
            remark='big %s cap %g sx %.3f (x1..54); small %s cap %g sx %.3f (x57..88,y18..36 使徒 zone); x>=55,y<=17 top-right free for name sprite' % (big, ocap, i1['sx'], small, acap, i2['sx']))
    # --- sprites 38..50 angel names (62x20), plus 51/52 in their split bands
    ncap, nsx = 13.0, 0.554
    for k in range(38, 51):
        x, y, w, h = a.sprites[k]
        en_s, _ = en(id, sprite=k)
        a.fill((x, y, x + w, y + h))
        i = a.text(en_s, (x + 2, y + 1, x + 60, y + 18), ncap, yel, fnt='narrow', sx=nsx, embolden=0.26, minsx=0.55)
        rec(id, 'sprite %d' % k, en_s, ncap, round(i['sx'], 3))
    # 51 (y 260..279) and 52 (y 270..289) share rows 270..279 in the sheet:
    # keep the shared band empty so each sprite reads cleanly from its own rect.
    sc, ssx = 8.0, 0.66
    for k, band in ((51, (1, 9)), (52, (10, 18))):
        x, y, w, h = a.sprites[k]
        en_s, _ = en(id, sprite=k)
        a.fill((x, y, x + w, y + h))
        if k == 52:
            a.fill((x, y + h, x + w, y + h + 10))   # stray original ARAEL tail rows 290..297 lie below sprite 52's rect
        i = a.text(en_s, (x + 2, y + band[0], x + 60, y + band[1]), sc, yel, fnt='narrow', sx=ssx, embolden=0.16)
        rec(id, 'sprite %d' % k, en_s, sc, round(i['sx'], 3),
            remark='sprite %d rect y=%d..%d overlaps neighbour by 10 rows; text kept in non-overlapping band y=%d..%d (cap %g); shared rows 270..279 left empty' % (k, y, y + h - 1, y + band[0], y + band[1] - 1, sc))
    # --- sprite 53 HP
    x, y, w, h = a.sprites[53]
    en_s, _ = en(id, sprite=53)
    a.fill((x, y, x + w, y + h))
    i = a.text(en_s, (x + 1, y + 1, x + w - 1, y + h - 1), 11.5, yel, fnt='narrow', sx=0.80, embolden=0.23)
    rec(id, 'sprite 53', en_s, 11.5, round(i['sx'], 3))
    # --- sprite 54 Synch Rate
    x, y, w, h = a.sprites[54]
    en_s, short = en(id, sprite=54)
    a.fill((x, y, x + w, y + h))
    i = a.text(en_s, (x + 1, y + 1, x + w - 1, y + h - 4), 8.5, yel, fnt='narrow', sx=0.76, embolden=0.17)
    rec(id, 'sprite 54', en_s, 8.5, round(i['sx'], 3), remark='short %r not needed; box lifted so descender stays 1px inside sprite' % short)
    # --- sprite 55 To Zero Area
    x, y, w, h = a.sprites[55]
    en_s, short = en(id, sprite=55)
    a.fill((x, y, x + w, y + h))
    i = a.text(en_s, (x + 1, y + 1, x + w - 1, y + h - 1), 10.0, yel, fnt='narrow', sx=0.68, embolden=0.2)
    rec(id, 'sprite 55', en_s, 10.0, round(i['sx'], 3), remark='short %r not needed' % short)
    # --- sprites 37/58 MP EVA (overlapping rects; keep text inside the intersection 200..288 x 290..320)
    for (x0, y0, x1, y1) in ((198, 280, 288, 320), (200, 290, 290, 330)):
        a.fill((x0, y0, x1, y1))
    en_s, _ = en(id, sprite=58)
    i = a.text(en_s, (201, 291, 287, 319), 20.0, yel, fnt='serif', sx=0.75, embolden=0.4)
    rec(id, 'sprites 37+58', en_s, 20.0, round(i['sx'], 3),
        remark='37 (198,280,90,40) and 58 (200,290,90,40) overlap; text placed inside intersection x200..288 y290..320 so both rects show the complete label')
    gaps(a)
    verify(a, id)
    err = save(a)
    REPORT[-1]['palette_err'] = err
    print(id, 'palette err', err)
    return a, err


# =====================================================================
# helpers for panel / chunked translations
# =====================================================================
def split_cols(s):
    """'UNIT-00   Dur.' -> ['UNIT-00', 'Dur.']; single chunk -> [s]"""
    parts = re.split(r'\s{2,}', s.strip())
    return [p for p in parts if p]


def build_b32(id):
    a = art.Art(id)
    its = items(id)
    cap, sx = 10.0, 0.551
    for k in range(5):
        x, y, w, h = a.sprites[k]
        en_s, short = en(id, sprite=k)
        a.fill((x + 5, y + 5, x + 57, y + 18), (0, 0, 0, 255))
        # the pill interior curves at rows 4 and 18: erase text AA residue there too (inside dark interior only)
        for rr, c0, c1 in ((2, 9, 53), (3, 8, 54), (4, 6, 56), (18, 8, 54), (19, 13, 49)):
            reg = a.orig[y + rr, x + c0:x + c1]
            a.c[y + rr, x + c0:x + c1] = np.where((reg[:, 0:1] < 70) | ((rr in (2, 3, 4, 18, 19)) & (np.arange(x + c0, x + c1)[:, None] >= x + 9) & (np.arange(x + c0, x + c1)[:, None] < x + 54)), np.array([0, 0, 0, 255.]), a.c[y + rr, x + c0:x + c1])
        i = a.text(en_s, (x + 5, y + 4, x + 57, y + 18), cap, YEL, fnt='narrow', sx=sx, embolden=0.18, minsx=0.55)
        rec(id, 'sprite %d' % k, en_s, cap, round(i['sx'], 3), remark='short %r not needed' % short)
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_b33(id):
    a = art.Art(id)
    its = items(id)
    c_norm = (253, 250, 189)
    c_teal = (189, 252, 254)
    for k in range(7):
        x, y, w, h = a.sprites[k]
        en_s, _ = en(id, sprite=k)
        parts = split_cols(en_s)
        left = parts[0]
        right = parts[1] if len(parts) > 1 else ''
        col = c_teal if k == 6 else c_norm
        clean = [y + 38, y + 39]
        # ---- erase Japanese zones only (pilot names / dummy system stay)
        if k == 6:
            # component erase: keep "dummy system" untouched, erase EVA / 量産機 / 耐久度 glyph pixels
            bgcol = a.orig[y + 38:y + 39, x:x + 150]
            reg = a.orig[y:y + 40, x:x + 150]
            tm = (np.abs(reg - bgcol).max(2) > 3)
            tm[:3, :] = False; tm[38:, :] = False; tm[:, :3] = False; tm[:, 149:] = False
            tm[:16, :12] = False
            import cv2
            n, lab, stats, cen = cv2.connectedComponentsWithStats(tm.astype(np.uint8), connectivity=8)
            erase = np.zeros_like(tm)
            for ci in range(1, n):
                cx, cy, cw, ch, area = stats[ci]
                x1, y1 = cx + cw - 1, cy + ch - 1
                if area < 2:
                    continue
                keep = (cx >= 46 and x1 <= 106 and cy >= 5 and y1 <= 21)   # dummy system comps
                if not keep:
                    erase |= (lab == ci)
            # grow 1px to catch faint AA (only where pixel differs from bg)
            grow = cv2.dilate(erase.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
            erase |= grow & (np.abs(reg - bgcol).max(2) > 1) & ~((np.indices(tm.shape)[0] < 16) & (np.indices(tm.shape)[1] < 12))
            for c in range(3, 149):
                ec = erase[:, c]
                if ec.any():
                    a.c[y:y + 40, x + c][ec] = bgcol[0, c]
        elif k <= 4:
            a.rows((x + 3, y + 3, x + 37, y + 38), clean)      # big kanji zone
            a.rows((x + 37, y + 20, x + 106, y + 38), clean)   # 号機 zone (pilot name is rows 8..19)
        else:
            a.rows((x + 3, y + 3, x + 106, y + 38), clean)     # EVA + 両機
        # 耐久度 zone (panel 6 handled above)
        if k != 6:
            a.rows((x + 106, y + 3, x + 149, y + 21), clean)
        corner(a, x, y, w, h, 14, ['tl'])
        # ---- draw
        if k <= 4:
            num = left.split('-')[-1]
            i1 = a.text(num, (x + 6, y + 6, x + 38, y + 37), 26.0, col, fnt='serif', sx=0.72, embolden=0.54)
            i2 = a.text('UNIT', (x + 37, y + 21, x + 73, y + 36), 12.0, col, fnt='serif', sx=0.72, embolden=0.24)
            rec(id, 'sprite %d' % k, num + ' / UNIT / ' + right, 27.0, round(i1['sx'], 3),
                remark='big %s cap 27 sx %.3f + small UNIT cap 12 sx %.3f; pilot name kept; Dur. cap 11.5' % (num, i1['sx'], i2['sx']))
        elif k == 5:
            i1 = a.text(left, (x + 8, y + 8, x + 104, y + 36), 22.0, col, fnt='serif', sx=0.72, embolden=0.44, blockalign='left')
            rec(id, 'sprite %d' % k, left + ' / ' + right, 22.0, round(i1['sx'], 3), remark='single big BOTH in left block')
        else:
            p = left.split()
            i1 = a.text(p[0], (x + 6, y + 8, x + 49, y + 36), 21.5, col, fnt='serif', sx=0.72, embolden=0.43, blockalign='left', align='left')
            i2 = a.text(p[1], (x + 52, y + 23, x + 100, y + 37), 11.0, col, fnt='serif', sx=0.72, embolden=0.22)
            rec(id, 'sprite %d' % k, left + ' / ' + right, 21.5, round(i1['sx'], 3),
                remark='big %s cap 21.5 + small %s cap 11 in 量産機 zone; dummy system kept; Dur. cap 11.5' % (p[0], p[1]))
        i3 = a.text(right, (x + 106, y + 3, x + 147, y + 20), 11.5, col, fnt='narrow', sx=0.8, embolden=0.23)
        rec(id, 'sprite %d (Dur.)' % k, right, 11.5, round(i3['sx'], 3))
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_b34(id):
    a = art.Art(id)
    its = items(id)
    c_norm = (217, 226, 224)
    c_pink = (252, 218, 188)
    # ---- left panels 0..6
    for k in range(7):
        x, y, w, h = a.sprites[k]
        en_s, short = en(id, sprite=k)
        parts = split_cols(en_s)
        left = parts[0]
        right = parts[1] if len(parts) > 1 else ''
        col = c_pink if k in (4, 6) else c_norm
        if k == 6:
            clean = [y + 38, y + 39]
            a.rows((x + 84, y + 3, x + 130, y + 21), clean)
            i3 = a.text(parts[0], (x + 85, y + 3, x + 128, y + 20), 11.5, col, fnt='narrow', sx=0.8, embolden=0.23)
            rec(id, 'sprite 6', parts[0], 11.5, round(i3['sx'], 3), remark='J.A.2 kept untouched; 耐久度 replaced by Dur.')
            continue
        if k == 1:
            clean = [y + 35]
            a.rows((x + 15, y + 3, x + 130, y + 8), clean)
            a.rows((x + 10, y + 6, x + 130, y + 8), clean)
            a.rows((x + 9, y + 8, x + 130, y + 13), clean)
            a.rows((x + 3, y + 13, x + 130, y + 36), clean)
        else:
            clean = [y + 38, y + 39]
            a.rows((x + 15, y + 3, x + 130, y + 8), clean)
            a.rows((x + 10, y + 6, x + 130, y + 8), clean)
            a.rows((x + 9, y + 8, x + 130, y + 13), clean)
            a.rows((x + 3, y + 13, x + 130, y + 37), clean)
        i1 = a.text(left, (x + 2, y + 3, x + 84, y + 38), 12.0, col, fnt='narrow', sx=0.70, embolden=0.24, minsx=0.55)
        rec(id, 'sprite %d' % k, left, 12.0, round(i1['sx'], 3), remark='short %r not needed' % short)
        i3 = a.text(right, (x + 85, y + 3, x + 128, y + 20), 11.5, col, fnt='narrow', sx=0.8, embolden=0.23)
        rec(id, 'sprite %d (Dur.)' % k, right, 11.5, round(i3['sx'], 3))
    # ---- right column 7..15 : weapon / item names
    cap, sx = 12.0, 0.80
    for k in range(7, 16):
        x, y, w, h = a.sprites[k]
        en_s, short = en(id, sprite=k)
        a.fill((x, y, x + w, y + h))
        i = a.text(en_s, (x + 2, y + 2, x + 128, y + 18), cap, c_norm, fnt='narrow', sx=sx, embolden=0.24, minsx=0.55)
        rec(id, 'sprite %d' % k, en_s, cap, round(i['sx'], 3), remark='short %r not needed' % short)
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_b41(id):
    a = art.Art(id)
    en_s, short = en(id, idx=0)
    yel = (249, 210, 47)
    a.fill((3, 2, 147, 3), (0, 0, 0, 128))
    a.fill((2, 3, 148, 33), (0, 0, 0, 128))
    i = a.text(en_s, (4, 3, 146, 32), 14.0, yel, fnt='serif', sx=0.55, embolden=0.28, minsx=0.55)
    rec(id, 'full (frame 150x36)', en_s, 14.0, round(i['sx'], 3), remark='short %r not needed (en fits at sx %.3f)' % (short, i['sx']))
    if not a.sprites:
        verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_b57(id):
    a = art.Art(id)
    en_s, short = en(id, idx=0)
    yel = (249, 210, 47)
    a.fill((3, 3, 87, 17), (0, 0, 0, 255))
    a.fill((28, 20, 55, 32), (0, 0, 0, 255))
    i = a.text(en_s, (3, 4, 86, 16), 12.0, yel, fnt='serif', sx=0.88, embolden=0.24)
    rec(id, 'full 144x54 (top band; EVA-0x tab kept)', en_s, 12.0, round(i['sx'], 3),
        remark='short %r not needed; second line あと erased, timer recess left clear' % short)
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_ja23(id):
    a = art.Art(id)
    en_s, short = en(id, idx=0)
    yel = (249, 210, 47)
    a.fill((3, 3, 79, 21), (0, 0, 0, 255))
    a.fill((3, 21, 46, 39), (0, 0, 0, 255))
    i = a.text(en_s, (3, 3, 79, 19), 11.0, yel, fnt='serif', sx=0.76, embolden=0.22)
    rec(id, 'full 168x56 (top-left box)', en_s, 11.0, round(i['sx'], 3),
        remark='short %r not needed; second line あと erased; lower distance field and m kept' % short)
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_ja29(id):
    a = art.Art(id)
    its = items(id)
    black = (8, 8, 8)
    orange = (192, 40, 0)
    # interior of the two 危険 boxes (outline is 4px: x185..320, y20..92 / y293..365)
    for (bx0, by0, bx1, by1) in ((185, 20, 320, 92), (185, 293, 320, 365)):
        a.fill((bx0 + 4, by0 + 4, bx1 - 3, by1 - 3), orange + (255,))
    en_s, _ = en(id, idx=0)
    for idx, (bx0, by0, bx1, by1) in enumerate(((185, 20, 320, 92), (185, 293, 320, 365))):
        i = a.text(en_s, (194, by0 + 6, 311, by1 - 6), 39.0, black, fnt='narrow', sx=0.556, embolden=0.78, minsx=0.55)
        rec(id, 'DANGER box %s (x185..320,y%d..%d)' % ('top' if idx == 0 else 'bottom', by0, by1), en_s, 39.0, round(i['sx'], 3))
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_b42(id):
    a = art.Art(id)
    import cv2
    cols = {0: (206, 255, 108), 1: (252, 156, 173)}
    cfg = {0: (dict(interior=(2, 20, 14, 68), box0=(14, 3, 67, 19)), 'Guard Held'),
           1: (dict(interior=(2, 20, 2, 66), box0=(3, 3, 65, 19)), 'Guard Failed')}
    for k in (0, 1):
        x, y, w, h = a.sprites[k]
        en_s, _ = en(id, sprite=k)
        reg = a.orig[y:y + h, x:x + w]
        if k == 0:
            core = (reg[..., 1] > 150) & (reg[..., 0] > 100) & (reg[..., 3] > 200)
        else:
            core = (reg[..., 0] > 200) & (reg[..., 1] > 110) & (reg[..., 3] > 200)
        interior = np.zeros((h, w), bool)
        r0, r1, c0, c1 = cfg[k][0]['interior']
        interior[r0:r1, c0:c1] = True
        core &= interior
        bg = np.array([0, 0, 0, 154.])
        d3 = cv2.dilate(core.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        d5 = cv2.dilate(core.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        notbg = np.abs(reg - bg).max(2) > 2
        erase = interior & (d3 | (d5 & notbg))
        sub = a.c[y:y + h, x:x + w]
        sub[erase] = bg
        corner(a, x, y, w, h, 7, ['tl', 'bl'] if k else ['tr', 'br'])
        bx = cfg[k][0]['box0']
        i = a.text(en_s, (x + bx[0], y + bx[1], x + bx[2], y + bx[3]), 11.0, cols[k], fnt='serif', sx=0.60, embolden=0.22, minsx=0.55)
        rec(id, 'sprite %d' % k, en_s, 11.0, round(i['sx'], 3),
            remark='interior semi-transparent black (0,0,0,154) restored under old glyphs; chip border/decor untouched')
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_operat0(id):
    a = art.Art(id)
    col = (251, 243, 159)
    cap, sx = 18.0, 0.68
    for k in (2, 3, 4):
        x, y, w, h = a.sprites[k]
        en_s, short = en(id, sprite=k)
        a.fill((x, y, x + w, y + h))
        i = a.text(en_s, (x + 4, y + 2, x + 66, y + 25), cap, col, fnt='serif', sx=sx, embolden=0.36, minsx=0.55)
        rec(id, 'sprite %d' % k, en_s, cap, round(i['sx'], 3), remark='short %r not needed' % short)
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_operat1(id):
    a = art.Art(id)
    col = (252, 232, 146)
    cap, sx = 9.5, 0.78
    for it in items(id):
        k = it['sprite']
        x, y, w, h = a.sprites[k]
        en_s, short = en(id, sprite=k)
        a.fill((x, y, x + w, y + h))
        i = a.text(en_s, (x + 2, y + 1, x + w - 2, y + 14), cap, col, fnt='narrow', sx=sx, embolden=0.19, minsx=0.55, blockalign='left', align='left')
        rec(id, 'sprite %d' % k, en_s, cap, round(i['sx'], 3), remark='short %r not needed' % short)
    gaps(a)
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_operat5(id):
    a = art.Art(id)
    col = (251, 243, 159)
    cap, sx = 16.0, 0.59
    for k in range(5):
        x, y, w, h = a.sprites[k]
        en_s, short = en(id, sprite=k)
        a.fill((x, y, x + w, y + h))
        i = a.text(en_s, (x + 2, y + 1, x + w - 1, y + h - 2), cap, col, fnt='narrow', sx=sx, embolden=0.32, minsx=0.55,
                   blockalign='left', align='left', lead=1.45)
        rec(id, 'sprite %d' % k, en_s, cap, round(i['sx'], 3), remark='two lines left-aligned; short %r not needed' % short)
    x, y, w, h = a.sprites[5]
    en_s, short = en(id, sprite=5)
    a.fill((x, y, x + w, y + h))
    i = a.text(en_s, (x + 2, y + 2, x + w - 2, y + h - 2), 21.0, col, fnt='narrow', sx=0.78, embolden=0.42, minsx=0.55)
    rec(id, 'sprite 5', en_s, 21.0, round(i['sx'], 3))
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_missio1(id):
    a = art.Art(id)
    white = (255, 255, 255)
    cap, sx = 12.0, 0.60
    for k in range(5):
        x, y, w, h = a.sprites[k]
        en_s, short = en(id, sprite=k)
        a.fill((x + 58, y, x + w, y + 19), (0, 0, 0, 0))
        i = a.text(en_s, (x + 60, y + 1, x + 157, y + 19), cap, white, fnt='serifi', sx=sx, embolden=0.24, minsx=0.55, blockalign='left', align='left')
        rec(id, 'sprite %d' % k, en_s, cap, round(i['sx'], 3),
            remark='yellow label + underline kept; short %r not needed (en fits at sx %.3f)' % (short, i['sx']))
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_missio2(id):
    a = art.Art(id)
    white = (255, 255, 255)
    cap, sx = 18.0, 0.60
    for it in items(id):
        k = it['sprite']
        x, y, w, h = a.sprites[k]
        en_s, short = en(id, sprite=k)
        a.fill((x, y, x + w, y + h))
        i = a.text(en_s, (x + 1, y + 1, x + w - 2, y + h - 2), cap, white, fnt='serif', sx=sx, embolden=0.36, minsx=0.55,
                   blockalign='left', align='left', slant=0.18)
        rec(id, 'sprite %d' % k, en_s, cap, round(i['sx'], 3),
            remark='oblique (Times Bold sheared 0.18; serifi descender would not fit 24px rows); short %r not needed' % short)
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_missio4(id):
    a = art.Art(id)
    col = (251, 243, 159)
    cap, sx = 12.0, 0.72
    for it in items(id):
        k = it['sprite']
        x, y, w, h = a.sprites[k]
        en_s, _ = en(id, sprite=k)
        a.fill((x + 80, y, x + w, y + h))
        if w == 100:      # BOTH: right block cols 59..97
            a.fill((x + 44, y, x + w, y + h))
            box = (x + 49, y + 2, x + w - 1, y + 18)
        else:
            box = (x + 81, y + 2, x + w - 2, y + 18)
        i = a.text(en_s, box, cap, col, fnt='serif', sx=sx, embolden=0.24, minsx=0.55)
        rec(id, 'sprite %d' % k, en_s, cap, round(i['sx'], 3), remark='fixed EVA identifier at left kept')
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_missio0(id):
    a = art.Art(id)
    en_s, short = en(id, idx=0)
    col = (202, 247, 251)
    a.fill((309, 22, 512, 58), (0, 0, 0, 0))
    i = a.text(en_s, (313, 27, 505, 56), 20.0, col, fnt='serifi', sx=0.90, embolden=0.40, minsx=0.55)
    rec(id, 'sprite 1 (title bar)', en_s, 20.0, round(i['sx'], 3),
        remark='blue bar polygon kept; text on transparent right area; AA pixels snapped to existing palette text entries (no requant, palette untouched)')
    # snap every drawn text pixel to its nearest existing palette entry (displayed RGBA) so save() is exact and the bar palette is untouched
    sl = (slice(20, 59), slice(309, 512))
    regc = a.c[sl]
    m = regc[..., 3] > 0
    idx = render.nearest(regc, a.t.clut)
    clut = a.t.clut.astype(float)
    snapped = np.zeros_like(regc)
    snapped[..., :3] = clut[idx][..., :3]
    snapped[..., 3] = np.minimum(clut[idx][..., 3] * 2, 255)
    regc[m] = snapped[m]
    a.c[sl] = regc
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_operat4(id):
    a = art.Art(id)
    en_s, short = en(id, sprite=1)
    col = (215, 250, 254)
    # erase old glyphs: pixels in the translucent right region whose alpha differs from the 180 background
    for c in range(296, 512):
        bgcol = a.orig[10, c]
        regi = a.orig[20:52, c]
        diff = (np.abs(regi - bgcol).max(1) > 2)
        a.c[20:52, c][diff] = bgcol
    i = a.text(en_s, (300, 21, 500, 51), 24.0, col, fnt='serifi', sx=0.90, embolden=0.48, minsx=0.55)
    rec(id, 'sprite 1 (title bar, right translucent area)', en_s, 24.0, round(i['sx'], 3), remark='blue gradient alpha-180 background rebuilt per column from clean row 10')
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_missio5(id):
    a = art.Art(id)
    yel_hdr = (235, 198, 37)
    yel_name = (251, 243, 159)
    # header chips 2,3,4
    for k in (2, 3, 4):
        x, y, w, h = a.sprites[k]
        en_s, short = en(id, sprite=k)
        a.fill((x + 3, y + 3, x + w - 3, y + 23), (0, 0, 0, 0))
        i = a.text(en_s, (x + 3, y + 2, x + w - 3, y + 23), 12.0, yel_hdr, fnt='narrow', sx=0.88, embolden=0.24, minsx=0.55)
        rec(id, 'sprite %d' % k, en_s, 12.0, round(i['sx'], 3), remark='yellow outline kept; short %r not needed' % short)
    # names 7..11
    a.fill((0, 80, a.W, 120), (0, 0, 0, 0))
    for k in range(7, 12):
        x, y, w, h = a.sprites[k]
        en_s, short = en(id, sprite=k)
        i = a.text(en_s, (x + 2, y + 1, x + w - 2, y + h - 4), 12.0, yel_name, fnt='narrow', sx=0.72, embolden=0.24, minsx=0.55,
                   blockalign='left', align='left')
        rec(id, 'sprite %d' % k, en_s, 12.0, round(i['sx'], 3), remark='short %r not needed' % short)
    # status chips 12..16
    for k in range(12, 17):
        x, y, w, h = a.sprites[k]
        en_s, short = en(id, sprite=k)
        col = (153, 255, 222) if k == 12 else (253, 147, 151)
        a.fill((x + 7, y + 7, x + w - 7, y + h - 7), (0, 0, 0, 0))
        i = a.text(en_s, (x + 8, y + 7, x + w - 8, y + h - 7), 14.0, col, fnt='narrow', sx=0.78, embolden=0.28, minsx=0.55)
        rec(id, 'sprite %d' % k, en_s, 14.0, round(i['sx'], 3),
            remark='double frame/glow kept; inner box x+7..w-7,y+7..h-7 cleared to transparent; short %r not needed' % short)
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_operat3(id):
    a = art.Art(id)
    for k in (4, 5):
        x, y, w, h = a.sprites[k]
        en_s, short = en(id, sprite=k)
        col = (185, 250, 254) if k == 4 else (253, 197, 190)
        clean = [y + 27]
        a.rows((x + 13, y + 3, x + 58, y + 28), clean)
        a.rows((x + 58, y + 10, x + 67, y + 28), clean)
        i = a.text(en_s, (x + 11, y + 4, x + 65, y + 28), 14.0, col, fnt='narrow', sx=0.70, embolden=0.30, minsx=0.55)
        rec(id, 'sprite %d' % k, en_s, 15.0, round(i['sx'], 3), remark='dark gradient interior rebuilt by rows(); short %r not needed' % short)
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_result0(id):
    a = art.Art(id)
    white = (255, 255, 255)
    its = items(id)
    # sprite 0: 'EVA UNIT-' right-aligned before the reserved two-digit gap (cols 136..188), ':' after it
    x, y, w, h = a.sprites[0]
    en_s = its[0]['en']            # 'EVA UNIT-  :' (two spaces = the reserved numeral gap)
    a.fill((x, y, x + w, y + h))
    left = en_s.split('  ')[0]
    right = en_s.split('  ')[1] if '  ' in en_s else ':'
    i1 = a.text(left, (1, 21, 135, 49), 28.0, white, fnt='serif', sx=0.608, embolden=0.56, minsx=0.55, blockalign='right', align='right')
    i2 = a.text(right, (190, 11, 260, 49), 38.0, white, fnt='serif', sx=0.72, embolden=0.76, blockalign='left', align='left')
    rec(id, 'sprite 0 (line)', left + '  [gap 00-04]  ' + right, 28.0, round(i1['sx'], 3),
        remark='reserved numeral gap x=136..188 (centre 162, original blank between エヴァ and 号機); left words cap 28 baseline y=49 cols 1..134; colon cap 38 baseline y=49 from x=190; numerals are overlaid by sprites 1..5')
    # sprites 1..5 numerals 00..04 (cap 38, baseline y=49 local, centred -> ink overlaid at x~137 sits between words and colon)
    for k in range(1, 6):
        x, y, w, h = a.sprites[k]
        en_s = its[k]['en']
        a.fill((x, y, x + w, y + h))
        i = a.text(en_s, (x + 1, y + 11, x + w - 1, y + 49), 38.0, white, fnt='serif', sx=0.72, embolden=0.76, minsx=0.55)
        rec(id, 'sprite %d' % k, en_s, 38.0, round(i['sx'], 3), remark='drawn into the gap at original numeral position (sprite x=137,y=0 overlay)')
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_result1(id):
    a = art.Art(id)
    white = (255, 255, 255)
    cap, sx = 30.0, 0.72
    for it in items(id):
        k = it['sprite']
        x, y, w, h = a.sprites[k]
        en_s = it['en']
        a.fill((x, y, x + w, y + h))
        txt = en_s if (' ' not in en_s) else en_s.replace(' ', '\n')
        lead = 1.12
        tot = cap * (1 + lead) if '\n' in txt else cap
        i = a.text(txt, (x + 2, y + 2, x + w - 1, y + 2 + tot), cap, white, fnt='serif', sx=sx, embolden=0.60, minsx=0.55,
                   blockalign='left', align='left', lead=lead)
        rec(id, 'sprite %d' % k, en_s.replace(' ', ' / '), cap, round(i['sx'], 3),
            remark='left aligned; multi-word labels wrapped to 2 lines (cap 30) instead of small cap 22 single line')
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_result2(id):
    a = art.Art(id)
    white = (255, 255, 255)
    cap, sx = 28.0, 0.665
    for it in items(id):
        k = it['sprite']
        x, y, w, h = a.sprites[k]
        en_s = it['en']
        a.fill((x, y, x + w, y + h))
        i = a.text(en_s, (x + 1, y + 7, x + w - 1, y + 39), cap, white, fnt='serif', sx=sx, embolden=0.56, minsx=0.55,
                   blockalign='left', align='left')
        rec(id, 'sprite %d' % k, en_s, cap, round(i['sx'], 3), remark='left aligned; colon replaces 、')
    gaps(a)
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_result3(id):
    a = art.Art(id)
    white = (255, 255, 255)
    for it in items(id):
        k = it['sprite']
        x, y, w, h = a.sprites[k]
        en_s = it['en']
        two = w <= 90 and ' ' in en_s; cap = 17.0 if two else 27.0; sx = 0.72 if two else 0.665
        if two: en_s = en_s.replace(' ', '\n')
        a.fill((x, y, x + w, y + h))
        i = a.text(en_s, (x + 1, y + 1, x + w - 1, y + h - 5), cap, white, lead=1.25, fnt='serif', sx=sx, embolden=0.02 * cap, minsx=0.55,
                   blockalign='left', align='left')
        rec(id, 'sprite %d' % k, en_s, cap, round(i['sx'], 3),
            remark='two lines where the 90px sprite is too narrow; left aligned')
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_result4(id):
    a = art.Art(id)
    white = (255, 255, 255)
    x, y, w, h = a.sprites[0]
    en_s = items(id)[0]['en']       # 'Of these,   hospitalized'
    parts = split_cols(en_s)
    a.fill((x, y, x + w, y + h))
    i1 = a.text(parts[0], (1, 1, 83, 49), 25.0, white, fnt='serif', sx=0.57, embolden=0.50, minsx=0.55, blockalign='right', align='right')
    i2 = a.text(parts[1], (129, 1, 255, 49), 25.0, white, fnt='serif', sx=0.57, embolden=0.50, minsx=0.55, blockalign='left', align='left')
    rec(id, 'sprite 0 (line)', en_s, 25.0, round(i1['sx'], 3),
        remark='original digit slot x=85..127 reserved (blank); %r right-aligned in x=1..83; %r left-aligned from x=129; sprites 1..3 (1,2,3) untouched' % (parts[0], parts[1]))
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_result5(id):
    a = art.Art(id)
    white = (255, 255, 255)
    for it in items(id):
        k = it['sprite']
        x, y, w, h = a.sprites[k]
        en_s = it['en']
        a.fill((x, y, x + w, y + h))
        if k <= 1:
            cap, sx = 40.0, 0.72
            i = a.text(en_s, (x + 2, y + 3, x + w - 2, y + 55), cap, white, fnt='serif', sx=sx, embolden=0.80, minsx=0.55, blockalign='left', align='left')
            rec(id, 'sprite %d' % k, en_s, cap, round(i['sx'], 3), remark='header line; left aligned')
        else:
            cap, sx = 64.0, 0.60
            txt = en_s if '\n' in en_s else en_s.replace(' ', '\n')   # short statements wrapped to 2 lines like sprites 4/5
            i = a.text(txt, (x + 2, y + 2, x + w - 2, y + h - 16), cap, white, fnt='serif', sx=sx, embolden=1.28, minsx=0.55,
                       blockalign='left', align='left', lead=1.18)
            rec(id, 'sprite %d' % k, en_s.replace('\n', ' / '), cap, round(i['sx'], 3), remark='big statement, left aligned; wrapped on space where en had none')
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_result6(id):
    a = art.Art(id)
    white = (255, 255, 255)
    en_s = items(id)[0]['en']
    a.fill((0, 0, a.W, a.H))
    i = a.text(en_s, (1, 0, 321, 48), 36.0, white, fnt='serif', sx=0.58, embolden=0.76, minsx=0.55)
    rec(id, 'full 322x56', en_s, 38.0, round(i['sx'], 3))
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def panel_erase_text(a, k, core_thr=600, grow=3, inner=None):
    """erase white text (+dark halo) inside sprite k: dilate white core by `grow`, limited to inner rect"""
    import cv2
    x, y, w, h = a.sprites[k]
    reg = a.orig[y:y + h, x:x + w, :3].astype(int)
    core = (reg.sum(2) > core_thr) & (a.orig[y:y + h, x:x + w, 3] > 200)
    er = cv2.dilate(core.astype(np.uint8), np.ones((2 * grow + 1,) * 2, np.uint8)) > 0
    lim = np.zeros((h, w), bool)
    if inner is None:
        inner = (4, 4, w - 4, h - 4)
    lim[inner[1]:inner[3], inner[0]:inner[2]] = True
    return er & lim


def build_study0(id):
    a = art.Art(id)
    en_s = items(id)[0]['en']
    yel = (252, 236, 18)
    if id == 'STUDY_0':
        a.fill((12, 11, 389, 51), (0, 3, 0, 255))
        i = a.text(en_s, (14, 12, 388, 50), 30.0, yel, fnt='serif', sx=0.629, embolden=0.60, minsx=0.55)
    else:
        a.fill((10, 10, 440, 50), (0, 2, 0, 255))
        i = a.text(en_s, (12, 10, 439, 50), 30.0, yel, fnt='serif', sx=0.735, embolden=0.60, minsx=0.55)
    rec(id, 'sprite 0', en_s, 30.0, round(i['sx'], 3), remark='double yellow frame kept; inner black area cleared')
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_study2(id):
    a = art.Art(id)
    bg = (0, 90, 100)
    specs = {
        'STUDY_2': [(2, 2, 210, 45), (2, 3, 174, 71), (2, 3, 174, 71)],
        'STUDY_10': [(2, 2, 210, 45), (2, 2, 210, 45), (2, 2, 174, 70), (2, 2, 174, 70)],
        'STUDY_13': [(2, 2, 210, 45), (2, 2, 210, 45), (2, 2, 174, 70), (2, 2, 174, 70)],
    }[id]
    bgs = {  # per-sprite base colour
        'STUDY_2': [(0, 90, 100)] * 3,
        'STUDY_10': [(0, 89, 116), (0, 89, 116), (194, 1, 54), (194, 1, 54)],
        'STUDY_13': [(0, 89, 112), (0, 89, 112), (115, 184, 88), (115, 184, 88)],
    }[id]
    if id == 'STUDY_2':
        twoline = {0: False, 1: True, 2: True}
        cap, sx, lead, ytop, ybot = 19.0, 0.86, 1.45, 3, 5
    else:
        twoline = {0: False, 1: False, 2: True, 3: True}
        cap, sx, lead, ytop, ybot = 18.0, 0.76, 1.45, 3, 4
    for it in items(id):
        k = it['sprite']
        x, y, w, h = a.sprites[k]
        en_s = it['en']
        flat_panel(a, k)
        ix0, iy0, ix1, iy1 = specs[k]
        xm = 12
        box = (x + xm, y + ytop, x + w - xm, y + h - ybot)
        i = a.text(en_s, box, cap, (255, 255, 255), fnt='serif', sx=sx, embolden=0.05 * cap, minsx=0.55,
                   shadow=((0, 0, 0, 115), 0, 0, 1.5), lead=lead, align='center')
        rec(id, 'sprite %d' % k, en_s.replace('\n', ' / '), cap, round(i['sx'], 3),
            remark='panel/border kept; white serif + dark halo shadow; bg base %s' % (bgs[k],))
    # residual check: any bright pixels left in cleared interior?
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_study11(id):
    a = art.Art(id)
    bg = (0, 90, 119)
    en_s = items(id)[0]['en']
    x, y, w, h = a.sprites[0]
    flat_panel(a, 0)
    i = a.text(en_s, (x + 9, y + 4, x + w - 9, y + h - 5), 18.0, (255, 255, 255), fnt='serif', sx=0.60, embolden=1.0, minsx=0.55,
               shadow=((0, 0, 0, 115), 0, 0, 1.5))
    rec(id, 'sprite 0', en_s, 20.0, round(i['sx'], 3), remark='panel/border kept; white serif + dark halo; bg base %s' % (bg,))
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_study3(id):
    a = art.Art(id)
    en_s = items(id)[0]['en']
    a.fill((0, 0, a.W, a.H), (0, 0, 0, 255))
    i = a.text(en_s, (2, 1, 442, 23), 18.0, (253, 221, 25), fnt='serif', sx=1.0, embolden=0.36, minsx=0.55)
    rec(id, 'full 444x24', en_s, 18.0, round(i['sx'], 3))
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_study5(id):
    a = art.Art(id)
    cols = [(125, 255, 252), (251, 125, 179)]
    cap, sx = 24.0, 0.70
    for it in items(id):
        k = it['sprite']
        x, y, w, h = a.sprites[k]
        en_s = it['en']
        a.fill((x, y, x + w, y + h), (0, 0, 0, 255))
        i = a.text(en_s, (x + 3, y + 3, x + w - 3, y + h - 4), cap, cols[k], fnt='serif', sx=sx, embolden=0.48, minsx=0.55)
        rec(id, 'sprite %d' % k, en_s, cap, round(i['sx'], 3))
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_study8(id):
    a = art.Art(id)
    cols = [(132, 228, 245), (252, 172, 59)]
    cap, sx = 15.5, 0.70
    for k in (0, 1):
        x, y, w, h = a.sprites[k]
        en_s, _ = en(id, sprite=k)
        a.fill((x, y, x + w, y + h))
        i = a.text(en_s, (x + 4, y + 1, x + w - 4, y + 23), cap, cols[k], fnt='serif', sx=sx, embolden=0.31, minsx=0.55,
                   outline=((0, 0, 0, 255), 1.5), slant=0.10)
        rec(id, 'sprite %d' % k, en_s, cap, round(i['sx'], 3), remark='black outline 1.5px; sprite 2 (Pilot/EVA panel) untouched')
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


def build_study12(id):
    a = art.Art(id)
    en_s = items(id)[0]['en']
    a.fill((0, 0, a.W, a.H))
    i = a.text(en_s, (1, 1, 309, 49), 34.0, (253, 114, 88), fnt='serif', sx=0.75, embolden=0.68, minsx=0.55, slant=0.15)
    b = ink_bbox(a, thr=2)
    rec(id, 'full 310x50', en_s, 34.0, round(i['sx'], 3), remark='transparent bg kept (RGB %s); oblique bold serif; ink bbox %s' % (tuple(a.orig[0, 0, :3].astype(int).tolist()), b))
    verify(a, id)
    err = save(a)
    print(id, 'palette err', err)
    return a, err


if __name__ == '__main__':
    ALL = ['BTL2D_29', 'JA_36', 'BTL2D_32', 'BTL2D_33', 'BTL2D_34', 'BTL2D_42', 'BTL2D_41', 'BRIEF_1', 'BTL2D_57',
           'MISSIO_0', 'MISSIO_1', 'MISSIO_2', 'MISSIO_4', 'MISSIO_5', 'OPERAT_0', 'OPERAT_1', 'OPERAT_3', 'OPERAT_4',
           'OPERAT_5', 'OPERAT_6', 'RESULT_0', 'RESULT_1', 'RESULT_2', 'RESULT_3', 'RESULT_4', 'RESULT_5', 'RESULT_6',
           'STUDY_0', 'STUDY_1', 'STUDY_2', 'STUDY_3', 'STUDY_5', 'STUDY_8', 'STUDY_10', 'STUDY_11', 'STUDY_12', 'STUDY_13',
           'JA_23', 'JA_26', 'JA_29', 'JA_30', 'JA_31']
    BUILD = {'BTL2D_29': build_b29, 'JA_36': build_b29, 'BTL2D_32': build_b32, 'BTL2D_33': build_b33, 'BTL2D_34': build_b34,
             'BTL2D_41': build_b41, 'BRIEF_1': build_b41, 'BTL2D_57': build_b57, 'JA_26': build_b57, 'JA_23': build_ja23,
             'JA_29': build_ja29, 'JA_30': build_ja29, 'JA_31': build_ja29, 'BTL2D_42': build_b42,
             'OPERAT_0': build_operat0, 'OPERAT_1': build_operat1, 'OPERAT_5': build_operat5, 'MISSIO_1': build_missio1,
             'MISSIO_2': build_missio2, 'MISSIO_4': build_missio4, 'MISSIO_0': build_missio0, 'OPERAT_4': build_operat4,
             'MISSIO_5': build_missio5, 'OPERAT_6': build_missio5, 'OPERAT_3': build_operat3,
             'RESULT_0': build_result0, 'RESULT_1': build_result1, 'RESULT_2': build_result2, 'RESULT_3': build_result3,
             'RESULT_4': build_result4, 'RESULT_5': build_result5, 'RESULT_6': build_result6,
             'STUDY_0': build_study0, 'STUDY_1': build_study0, 'STUDY_2': build_study2, 'STUDY_10': build_study2, 'STUDY_13': build_study2,
             'STUDY_11': build_study11, 'STUDY_3': build_study3, 'STUDY_5': build_study5, 'STUDY_8': build_study8, 'STUDY_12': build_study12}
    ids = [i for i in ALL if i in ONLY] if ONLY else ALL
    for id in ids:
        if id in BUILD:
            n0 = len(REPORT)
            res = BUILD[id](id)
            perr = res[1] if isinstance(res, tuple) else None
            for e in REPORT[n0:]:
                e['palette_err'] = perr
        else:
            print('not implemented', id)
    if not ONLY:
        json.dump(REPORT, open(HERE + '/report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
