"""Rebuild English art for the menus group of Evangelion 2 (PS2).
Ids: GAME/TITLE (except TITLE_10), GAME/OPTION, GAME/SAVE, GAME/SCREEN (except SCREEN_14),
     GAME/SHOP, GAME/STATE, GAME/NERVMAP (26,28,30), GAME/WORLDMAP (18,21,22,25), GAME/DOGMA (14-18).
Run:  python make.py [id ...]     (no args = render every id of the group and write report.json)
All wording is read from tr/ui.json at run time.  Art text is drawn with lib/render.py + lib/art.py.
"""
from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys, os, json, math
ROOT = EV
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT + 'lib')
import art, render, numpy as np, cv2
from PIL import Image
render.FONTS['impact'] = 'C:/Windows/Fonts/impact.ttf'
CREAM = (252, 227, 125)
GOLD = (249, 210, 47)
WHITE = (255, 255, 255)

UI = {}
for _e in json.load(open(ROOT + 'tr/ui.json', encoding='utf-8')):
    UI[_e['id']] = {(it['sprite'] if it.get('sprite') is not None else it.get('where')): it for it in _e['items']}

REPORT = []
def rec(id, where, text, cap, sx, status='ok', remark='', fnt=None):
    d = dict(id=id, where=where, en_used=text, cap=round(float(cap), 2) if cap is not None else None,
             sx=round(float(sx), 3) if sx is not None else None, status=status, remark=remark)
    if fnt: d['font'] = fnt
    REPORT.append(d)

def load_report():
    p = HERE + '/report.json'
    if os.path.exists(p):
        try:
            for r in json.load(open(p, encoding='utf-8')): REPORT.append(r)
        except Exception: pass
def save_report():
    seen = {}
    for r in REPORT: seen[(r['id'], str(r['where']))] = r
    json.dump(list(seen.values()), open(HERE + '/report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

def E(id, key): return UI[id][key]['en']

def finish(a, requant=False):
    err = a.save(requant=requant) if requant else a.save()
    print(f'  {a.id}: palette err {err}')
    return err

def maxline(txt, cap, sx, fnt, track=0):
    return max(render.width(l.strip('*'), cap, sx, fnt, track) for l in txt.split('\n'))

def fit_set(ids_keys, cap, avails, fnt, want_sx=0.75, minsx=0.55, track=0):
    """Pick en (or approved short when en would need sx<minsx) and one shared sx for a set.
    ids_keys: [(id,key)], avails: available width per item (int or list). -> texts, used, sx"""
    if not isinstance(avails, (list, tuple)): avails = [avails] * len(ids_keys)
    texts, used, sxs = [], [], []
    for (id, key), av in zip(ids_keys, avails):
        it = UI[id][key]; txt = it['en']; u = 'en'
        w1 = maxline(txt, cap, 1.0, fnt, track)
        if w1 > 0 and av / w1 < minsx and it.get('short'):
            txt = it['short']; u = 'short'; w1 = maxline(txt, cap, 1.0, fnt, track)
        texts.append(txt); used.append(u); sxs.append(av / w1 if w1 > 0 else 9)
    sx = min([want_sx] + sxs)
    return texts, used, sx

# ------------------------------------------------------------------ 1. header bars
HEADERS = ['TITLE_1', 'TITLE_14', 'OPTION_1', 'SAVE_20', 'SHOP_1', 'STATE_0', 'NERVMAP_26', 'WORLDMAP_21']
HEAD_BOT = dict(TITLE_1=60, TITLE_14=70, OPTION_1=60, SAVE_20=60, SHOP_1=60, STATE_0=60, NERVMAP_26=65, WORLDMAP_21=65)

def header_cfg():
    cap = 22.0
    while True:
        w1 = max(render.width(E(i, 1), cap, 1.0, 'serifi') for i in HEADERS)
        sx = 156.0 / w1
        if sx >= 0.55 or cap <= 12: break
        cap -= 0.5
    return cap, min(sx, 0.75)

def do_header(id):
    a = art.Art(id)
    bot = HEAD_BOT[id]; x0 = 332
    reg = a.orig[20:bot, x0:512]
    R, G, B, A = reg[..., 0], reg[..., 1], reg[..., 2], reg[..., 3]
    sub = a.c[20:bot, x0:512]
    # interior starts at the first transparent row ytop[x] of each column (above it is the gold/blue band + AA border)
    ytop = np.full(512, 20)
    for x in range(353, 512):
        ytop[x] = 20
    for x in range(x0, 353):
        col = a.orig[:bot, x, 3]
        z = np.where(col == 0)[0]
        ytop[x] = z[0] if len(z) and z[0] >= 20 else bot
    yy, xx = np.mgrid[20:bot, x0:512]
    ink = (A > 0) & (yy >= ytop[xx])          # everything below the band border in the notch = old text ink + its AA residue
    sub[ink] = (0, 0, 0, 0)
    a.c[20:bot, 353:512][a.orig[20:bot, 353:512, 3] == 0] = (0, 0, 0, 0)
    txt = E(id, 1)
    cap, sx = header_cfg()
    color = (161, 224, 245) if id == 'NERVMAP_26' else CREAM
    cap = 21.0; sx = 0.74   # reviewer: same ink band (y 36-55) and right margin as the Japanese title
    info = a.text(txt, (338, 30, 496, 52 if (id != 'WORLDMAP_21' and any(ch in txt for ch in 'gjpqy')) else 56), cap, color, fnt='serifi', sx=sx, embolden=0.7, blockalign='right', valign='bottom')
    wmax = render.width(txt, info['cap'], info['sx'], 'serifi')
    rec(id, 1, txt, info['cap'], info['sx'], fnt='serifi',
        status='ok' if wmax <= 176 else 'check', remark=f'header notch title, right aligned in cleared transparent notch; w={wmax:.1f}/176')
    if id == 'WORLDMAP_21':
        rec(id, 'small TOKYO-3', 'TOKYO-3', None, None, status='kept', remark='existing English under title, untouched')
    if id == 'NERVMAP_26':
        rec(id, 'small NERV', 'NERV', None, None, status='kept', remark='existing English under title, untouched')
    finish(a)

# ------------------------------------------------------------------ 2. TITLE_11 main menu
def do_TITLE_11():
    a = art.Art('TITLE_11')
    keys = [2, 3, 4, 5]
    texts, used, sx = fit_set([('TITLE_11', k) for k in keys], 20.0, 146, 'serif', want_sx=0.74)
    for k in keys: a.fill(a.box(k, 0), (255, 255, 255, 0))
    for k, txt, u in zip(keys, texts, used):
        x0, y0, x1, y1 = a.box(k, 0)
        info = a.text(txt, (x0 + 2, y0 + 1, x1 - 2, y1 - 1), 20.0, WHITE, fnt='serif', sx=sx,
                      blockalign='left', valign='middle')
        wmax = render.width(txt, info['cap'], info['sx'], 'serif')
        rec('TITLE_11', k, txt, info['cap'], info['sx'], fnt='serif',
            status='ok' if wmax <= 146.6 else 'check', remark=f'menu label, left aligned, white; {u}; duplicate EN subtitle erased; w={wmax:.1f}/146')
    rec('TITLE_11', 1, 'PUSH ANY BUTTON', None, None, status='kept', remark='existing English, untouched')
    finish(a)

# ------------------------------------------------------------------ 3. OPTION_4
def do_OPTION_4():
    a = art.Art('OPTION_4'); o = a.orig
    # ---- screen title s1 (0,0,180,40)
    a.fill(a.box(1, 0), (252, 227, 125, 0))
    txt = E('OPTION_4', 1)
    info = a.text(txt, (12, 4, 177, 40), 23, CREAM, fnt='serifi', sx=0.9, embolden=0.8, blockalign='left', valign='top')
    rec('OPTION_4', 1, txt, info['cap'], info['sx'], fnt='serif', remark=f'screen title; w={info["w"]}')
    # ---- option values (s3..s7, s11, s12)
    vals = [3, 4, 5, 6, 7, 11, 12]
    vcap, vsx = 11.5, 0.59
    for k in vals: a.fill(a.box(k, 0), (252, 227, 125, 0))
    for k, txt in zip(vals, fit_set([('OPTION_4', k) for k in vals], vcap, [64, 64, 34, 34, 34, 64, 64], 'serif', want_sx=vsx)[0]):
        x0, y0, x1, y1 = a.box(k, 0)
        info = a.text(txt, (x0 + 1, y0 + 1, x1 - 1, y1 - 1), vcap, CREAM, fnt='serif', sx=0.66, minsx=0.5, embolden=0.3,
                      align='left', blockalign='left', valign='middle')
        wmax = render.width(txt, info['cap'], info['sx'], 'serif')
        rec('OPTION_4', k, txt, info['cap'], info['sx'], fnt='serif',
            status='ok' if wmax <= x1 - x0 - 2 else 'check', remark=f'option value; w={wmax:.1f}/{x1 - x0 - 2}')
    rec('OPTION_4', 's2 OPTION / s8-10 ON OFF AUTO', 'existing', None, None, status='kept', remark='existing English, untouched')
    # ---- buttons s13..s18: gold panel (rounded rect 150x25, rows 0-1 highlight, horizontal gradient, left band)
    x0, y0, w, h = a.sprites[13]
    G = o[y0 + 24, x0:x0 + w].copy()
    H = o[y0 + 0, x0:x0 + w].copy()
    G[w-6:] = G[w-7]; H[w-6:] = H[w-7]
    L = np.array([92, 76, 0, 255], float)
    bkeys = list(range(13, 19))
    btexts, bused, bsx = fit_set([('OPTION_4', k) for k in bkeys], 13.0, 140, 'serif', want_sx=0.62)
    for k, txt, u in zip(bkeys, btexts, bused):
        x0, y0, w, h = a.sprites[k]
        T = o[y0:y0 + h, x0:x0 + w]
        for ly in range(25):
            for lx in range(w):
                if T[ly, lx, 3] == 0: continue
                col = H[lx] if ly < 2 else (L if lx < 3 else G[lx])
                a.c[y0 + ly, x0 + lx] = np.array([col[0], col[1], col[2], 255.0])
        info = a.text(txt, (x0 + 6, y0 + 2, x0 + w - 7, y0 + 23), 13.0, CREAM, fnt='serif', sx=0.68, minsx=0.5, embolden=0.25,
                      align='left', blockalign='left', valign='middle', shadow=((69, 59, 0, 255), 2, 1, 0))
        wmax = render.width(txt, info['cap'], info['sx'], 'serif')
        rec('OPTION_4', k, txt, info['cap'], info['sx'], fnt='serif',
            status='ok' if wmax <= 140.6 else 'check', remark=f'gold button, centred, hard shadow (2,1); {u}; w={wmax:.1f}/140')
    finish(a)

# ------------------------------------------------------------------ 4. SAVE_0
def do_SAVE_0():
    a = art.Art('SAVE_0')
    a.fill((50, 2, 164, 39), (252, 227, 125, 0))
    txt = E('SAVE_0', 0)
    info = a.text(txt, (52, 2, 164, 39), 29, CREAM, fnt='serifi', sx=0.8, align='center', blockalign='center', valign='middle')
    rec('SAVE_0', 0, txt, info['cap'], info['sx'], fnt='serifi', remark=f'screen title; existing DATA SAVE / FILE labels kept; w={info["w"]}')
    rec('SAVE_0', 'DATA SAVE, FILE 01-12, icon', 'existing', None, None, status='kept', remark='existing English/graphic, untouched')
    finish(a)

# ------------------------------------------------------------------ 5. SAVE_2 episode list
def do_SAVE_2():
    a = art.Art('SAVE_2')
    keys = list(range(1, 13))
    texts, used, sx = fit_set([('SAVE_2', k) for k in keys], 24.0, 316, 'serif', want_sx=0.75)
    for k in keys: a.fill(a.box(k, 0), (255, 255, 255, 0))
    a.fill((322, 0, 330, 480), (255, 255, 255, 0))   # stray JP AA pixels spilling past sprite 3's right edge
    for k, txt, u in zip(keys, texts, used):
        x0, y0, w, h = a.sprites[k]
        info = a.text(txt, (x0 + 3, y0, x0 + w - 3, y0 + 40), 24.0, WHITE, fnt='serif', sx=sx, embolden=0.35,
                      blockalign='left', valign='middle')
        wmax = render.width(txt, info['cap'], info['sx'], 'serif')
        rec('SAVE_2', k, txt, info['cap'], info['sx'], fnt='serif',
            status='ok' if wmax <= 316.6 else 'check', remark=f'episode title row {k}, left aligned, white; {u}; w={wmax:.1f}/316')
    finish(a)

# ------------------------------------------------------------------ helpers for panels
def rebuild_body(a, x0, y0, G, cx0, cx1, ry0=3, ry1=23):
    for ly in range(ry0, ry1 + 1):
        a.c[y0 + ly, x0 + cx0:x0 + cx1 + 1] = G[cx0:cx1 + 1]
    # leftover Japanese shadow in the row(s) just below the body: only where the row is plain body colour otherwise
    for ly in (ry1 + 1, ry1 + 2):
        if y0 + ly >= a.c.shape[0]: break
        row = a.c[y0 + ly, x0 + cx0:x0 + cx1 + 1]; g = G[cx0:cx1 + 1]
        d = (g[:, :3] - row[:, :3]).mean(1); ok = row[:, 3] >= g[:, 3] - 1
        if ok.mean() > .8 and np.median(np.abs(d[ok])) < 6:
            m = ok & (d > 5); row[m] = g[m]
            if m.any(): print('  bottom row cleaned', a.id, (x0, y0), int(m.sum()))
    row = a.c[y0 + ry0 - 1, x0 + cx0 + 2:x0 + cx1 + 1]; g = G[cx0 + 2:cx1 + 1]      # row 2: tips of tall glyphs
    m = (row[:, 3] >= g[:, 3] - 1) & (np.abs(row[:, :3] - g[:, :3]).mean(1) > 5); row[m] = g[m]
    for cx in range(cx1 + 1, min(cx1 + 4, len(G))):                                # stray specks right of the body
        col = a.c[y0 + ry0 + 3:y0 + ry1 - 2, x0 + cx]
        if len(col) and (col[:, 3] > 200).all():
            md = np.median(col, axis=0); m = np.abs(col[:, :3] - md[:3]).mean(1) > 6
            if m.mean() < .4: col[m] = md

def row2_G(o, sprites, w):
    """clean horizontal-gradient panel colours. Row 2 of the 26px panel is the first pure body row
    (rows 0-1 are highlight; glyph ink starts at row >=3). For families of identical buttons the
    per-column median over all buttons removes the few columns where a tall glyph touches row 2.
    cols 3,4 are the rounded top-left corner in row 2 -> repeat the colour of col 5."""
    if isinstance(sprites, tuple): sprites = [sprites]
    rows = np.array([o[y0 + 2, x0 + 5:x0 + w - 2] for (x0, y0, ww, hh) in sprites])   # (n, w-7, 4)
    G = np.zeros((w, 4), float)
    G[5:w - 2] = np.median(rows, axis=0)
    G[3] = G[4] = G[5]
    G[w - 2:] = G[w - 3]
    return G

def restore(a, x0, y0, w, h, lx0, lx1):
    a.c[y0:y0 + h, x0 + lx0:x0 + lx1 + 1] = a.orig[y0:y0 + h, x0 + lx0:x0 + lx1 + 1]

# ------------------------------------------------------------------ 6. SCREEN_0 / SCREEN_1 tags
def do_tags(id, keys, want_cap, want_sx, lead, want_fnt='narrow'):
    a = art.Art(id); o = a.orig
    avail_w, avail_h = 38, 31
    # shared size: shrink sx then cap until all fit the 40x31 inner box with 2 lines
    cap, sx = want_cap, want_sx
    while True:
        wmax = max(maxline(E(id, k), cap, sx, want_fnt) for k in keys)
        htot = cap * (1 + lead)
        if (wmax <= avail_w and htot <= avail_h) or cap <= 8.0: break
        if sx > 0.56 and wmax > avail_w: sx -= 0.01
        else: cap -= 0.25
    for k in keys:
        x0, y0, w, h = a.sprites[k]
        msk = o[y0:y0 + h, x0:x0 + w, 3] > 0
        T = a.c[y0:y0 + h, x0:x0 + w]
        T[msk] = (249, 210, 47, 255); T[~msk] = (0, 0, 0, 0)
        txt = E(id, k)
        info = a.text(txt, (x0 + 1, y0 + 1, x0 + w - 1, y0 + h - 1), cap, (45, 26, 31), fnt=want_fnt, sx=sx,
                      lead=lead, align='center', blockalign='center', valign='middle')
        wm = maxline(txt, info['cap'], info['sx'], want_fnt); hm = info['cap'] * (1 + lead)
        rec(id, k, txt.replace('\n', ' / '), info['cap'], info['sx'], fnt=want_fnt,
            status='ok' if (wm <= avail_w + 0.6 and hm <= avail_h + 0.6) else 'check',
            remark=f'black-on-yellow tag 42x34, 2 lines centred; w={wm:.1f}/{avail_w} h={hm:.1f}/{avail_h}')
    finish(a)

def do_SCREEN_0():
    do_tags('SCREEN_0', list(range(18, 34)), 10.0, 0.72, 1.3)
    rec('SCREEN_0', 's1-17,s34', 'existing digits/graphics', None, None, status='kept', remark='untouched')
def do_SCREEN_1():
    do_tags('SCREEN_1', list(range(1, 16)), 13.0, 0.74, 1.25)

# ------------------------------------------------------------------ 7. SCREEN_11 / SCREEN_13
def do_SCREEN_11():
    a = art.Art('SCREEN_11')
    a.c[2:31, 2:142] = (0, 0, 0, 200)
    for (yy, xx) in ((2, 2), (2, 141), (30, 2), (30, 141)):
        a.c[yy, xx] = a.orig[yy, xx]
    txt = E('SCREEN_11', None)
    info = a.text(txt, (7, 2, 100, 31), 19, GOLD, fnt='narrow', sx=0.82, align='left', blockalign='left', valign='middle')
    rec('SCREEN_11', None, txt, info['cap'], info['sx'], fnt='narrow', remark=f'HUD time label, gold on black; w={info["w"]}')
    finish(a)

def do_SCREEN_13():
    a = art.Art('SCREEN_13')
    keys = [1, 2, 3, 5]
    # narrow: widest word in 36 px
    texts, used, sx = fit_set([('SCREEN_13', k) for k in keys], 14.0, 36, 'narrow', want_sx=0.72, minsx=0.50)
    sx = max(sx, 0.55)
    for k, txt in zip(keys, texts):
        x0, y0, w, h = a.sprites[k]
        a.c[y0 + 2:y0 + 30, x0 + 2:x0 + 40] = (0, 0, 0, 180)
        for (yy, xx) in ((2, 2), (2, 39), (29, 2), (29, 39)):
            a.c[y0 + yy, x0 + xx] = a.orig[y0 + yy, x0 + xx]
        info = a.text(txt, (x0 + 3, y0 + 3, x0 + 39, y0 + 29), 14.0, GOLD, fnt='narrow', sx=sx,
                      align='center', blockalign='center', valign='middle')
        wmax = render.width(txt, info['cap'], info['sx'], 'narrow')
        rec('SCREEN_13', k, txt, info['cap'], info['sx'], fnt='narrow',
            status='ok' if wmax <= 36.6 else 'check', remark=f'status icon 42x32, gold on black; w={wmax:.1f}/36')
    rec('SCREEN_13', 4, 'WC', None, None, status='kept', remark='existing English, untouched')
    finish(a)

# ------------------------------------------------------------------ 8. SHOP_3 / SHOP_5 / SHOP_8
def do_SHOP_3():
    a = art.Art('SHOP_3'); o = a.orig
    # --- big title (Japanese position) + duplicate subtitle erased (rule 5)
    a.fill((0, 0, 280, 50), (0, 0, 0, 0))
    txt = E('SHOP_3', 1)
    info = a.text(txt, (2, 1, 278, 49), 27, CREAM, fnt='serifi', sx=0.74, embolden=0.6, align='left', blockalign='left', valign='middle')
    rec('SHOP_3', 1, txt, info['cap'], info['sx'], fnt='serif', remark=f'big screen title in the JP position; duplicate "CONVENIENCE STORE" subtitle erased (rule 5); w={info["w"]}')
    rec('SHOP_3', 2, 'CONVENIENCE STORE', None, None, status='erased', remark='duplicate of new big title (rule 5)')
    # --- row labels s3..s6
    lkeys = [3, 4, 5, 6]
    texts, used, sx = fit_set([('SHOP_3', k) for k in lkeys], 13.0, [72, 44, 44, 58], 'serif', want_sx=0.72)
    for k, txt, u in zip(lkeys, texts, used):
        a.fill(a.box(k, 0), (252, 227, 125, 0))
        x0, y0, w, h = a.sprites[k]
        info = a.text(txt, (x0 + 1, y0 + 1, x0 + w - 1, y0 + h - 1), 13.0, CREAM, fnt='serif', sx=sx,
                      align='left', blockalign='left', valign='middle')
        wmax = render.width(txt, info['cap'], info['sx'], 'serif')
        rec('SHOP_3', k, txt, info['cap'], info['sx'], fnt='serif',
            status='ok' if wmax <= w - 2 + 0.6 else 'check', remark=f'label, left aligned; {u}; w={wmax:.1f}/{w - 2}')
    # --- two buttons s7 (0,70,100,26), s8 (110,70,80,26): each has its own gradient
    bcfg = dict(cap=14.0, fill=(252, 232, 152), shadow=(69, 59, 0))
    btexts, bused, bsx = fit_set([('SHOP_3', 7), ('SHOP_3', 8)], 14.0, [73, 49], 'serif', want_sx=0.74)
    for k, txt, u, rb, tx in ((7, btexts[0], bused[0], (3, 78), (5, 3, 80, 23)), (8, btexts[1], bused[1], (26, 76), (27, 3, 76, 23))):
        x0, y0, w, h = a.sprites[k]
        G = row2_G(o, [a.sprites[k]], w)
        rebuild_body(a, x0, y0, G, rb[0], rb[1])
        if k == 7: restore(a, x0, y0, w, h, 79, 99)     # arrow
        else: restore(a, x0, y0, w, h, 4, 25)           # arrow
        info = a.text(txt, (x0 + tx[0], y0 + tx[1], x0 + tx[2], y0 + tx[3]), 14.0, bcfg['fill'], fnt='serif', sx=bsx,
                      align='center', blockalign='center', valign='middle',
                      shadow=(bcfg['shadow'] + (255,), 2, 2, 0))
        wmax = render.width(txt, info['cap'], info['sx'], 'serif')
        rec('SHOP_3', k, txt, info['cap'], info['sx'], fnt='serif',
            status='ok' if (wmax <= tx[2] - tx[0] + 0.6 and tx[2] + 2 <= w - 1) else 'check',
            remark=f'gold button; arrow kept; {u}; text box cols {tx[0]}..{tx[2]}, shadow +2 ends col {tx[2] + 2} of {w - 1}; w={wmax:.1f}')
    rec('SHOP_3', '9,10', 'decorative lines', None, None, status='kept', remark='untouched')
    finish(a)

def do_SHOP_5():
    a = art.Art('SHOP_5'); o = a.orig
    sp = a.sprites
    Gbig = row2_G(o, [sp[1], sp[3]], 80)
    Gsml = row2_G(o, [sp[2], sp[4]], 56)
    bt, bu, bsx = fit_set([('SHOP_5', 1), ('SHOP_5', 3)], 20.0, 68, 'serif', want_sx=0.72)
    st, su, ssx = fit_set([('SHOP_5', 4), ('SHOP_5', 2)], 14.0, 48, 'serif', want_sx=0.72)
    specs = [(1, 20.0, bsx, (4, 3, 76, 32), Gbig, 33, bt[0], bu[0]), (3, 20.0, bsx, (4, 3, 76, 32), Gbig, 33, bt[1], bu[1]),
             (4, 14.0, ssx, (3, 3, 53, 23), Gsml, 23, st[0], su[0]), (2, 14.0, ssx, (3, 3, 53, 23), Gsml, 23, st[1], su[1])]
    for k, cap, sx, tb, G, ry1, txt, u in specs:
        x0, y0, w, h = a.sprites[k]
        rebuild_body(a, x0, y0, G, 3, w - 4, 3, ry1)
        info = a.text(txt, (x0 + tb[0], y0 + tb[1], x0 + tb[2], y0 + tb[3]), cap, CREAM, fnt='serif', sx=sx,
                      align='center', blockalign='center', valign='middle', shadow=((90, 72, 0, 255), 2, 2, 0))
        wmax = render.width(txt, info['cap'], info['sx'], 'serif')
        rec('SHOP_5', k, txt, info['cap'], info['sx'], fnt='serif',
            status='ok' if wmax + 2 <= tb[2] - tb[0] + 0.6 else 'check', remark=f'gold panel label, centred, hard shadow (2,2); {u}; w={wmax:.1f}')
    rec('SHOP_5', '5,6', 'arrows', None, None, status='kept', remark='untouched')
    finish(a)

def do_SHOP_8():
    a = art.Art('SHOP_8'); o = a.orig
    ikeys = [1, 2, 3, 5, 6, 7, 8]
    itexts, iused, isx = fit_set([('SHOP_8', k) for k in ikeys], 12.0, 32, 'narrow', want_sx=0.72, minsx=0.55)
    cols = {1: (227, 185, 8), 2: (227, 185, 8), 3: (227, 185, 8), 5: (227, 185, 8), 6: (89, 172, 207), 7: (89, 172, 207), 8: (89, 172, 207)}
    for k, txt, u in zip(ikeys, itexts, iused):
        col = cols[k]; x0, y0, w, h = a.sprites[k]
        a.c[y0 + 3:y0 + 23, x0 + 3:x0 + 35] = (col[0], col[1], col[2], 0)
        info = a.text(txt, (x0 + 3, y0 + 3, x0 + 35, y0 + 23), 12.0, col, fnt='narrow', sx=isx,
                      align='center', blockalign='center', valign='middle')
        wmax = render.width(txt, info['cap'], info['sx'], 'narrow')
        rec('SHOP_8', k, txt, info['cap'], info['sx'], fnt='narrow',
            status='ok' if wmax <= 32.6 else 'check', remark=f'status icon inside { "gold" if k != 6 and k != 7 and k != 8 else "light blue" } frame; {u}; w={wmax:.1f}/32')
    rec('SHOP_8', 4, 'WC', None, None, status='kept', remark='existing English, untouched')
    lkeys = [10, 11, 12, 13]
    ltexts, lused, lsx = fit_set([('SHOP_8', k) for k in lkeys], 11.0, [45, 67, 29, 11], 'serifi', want_sx=0.64)
    for k, txt, u in zip(lkeys, ltexts, lused):
        a.fill(a.box(k, 0), (252, 227, 125, 0))
        x0, y0, w, h = a.sprites[k]
        info = a.text(txt, (x0 + 2, y0 + 1, x0 + w - 1, y0 + h - 1), 11.0, CREAM, fnt='serifi', sx=lsx,
                      align='left', blockalign='left', valign='middle')
        wmax = render.width(txt, info['cap'], info['sx'], 'serifi')
        rec('SHOP_8', k, txt, info['cap'], info['sx'], fnt='serifi',
            status='ok' if wmax <= w - 3 + 0.6 else 'check', remark=f'italic label like ABSOLUTE TERROR; {u}; w={wmax:.1f}/{w - 3}')
    rec('SHOP_8', 's9,s14-24', 'ABSOLUTE TERROR, digits, line', None, None, status='kept', remark='untouched')
    finish(a)

# ------------------------------------------------------------------ 9. NERVMAP_28 / WORLDMAP_22 buttons
def do_NERVMAP_28():
    a = art.Art('NERVMAP_28'); o = a.orig
    keys = list(range(1, 14))
    avails = [131] * 13; avails[10] = 102
    texts, used, sx = fit_set([('NERVMAP_28', k) for k in keys], 13.0, avails, 'serif', want_sx=0.76)
    G = row2_G(o, a.sprites[1:14], 140)
    for k, txt, u, av in zip(keys, texts, used, avails):
        x0, y0, w, h = a.sprites[k]
        if k == 11:
            rebuild_body(a, x0, y0, G, 3, 108)
            restore(a, x0, y0, w, h, 109, 139)      # up-arrow icon
        else:
            rebuild_body(a, x0, y0, G, 3, 136)
        info = a.text(txt, (x0 + 5, y0 + 2, x0 + 5 + av, y0 + 23), 13.0, (171, 228, 247), fnt='serif', sx=sx,
                      align='left', blockalign='left', valign='middle', shadow=((41, 52, 83, 255), 2, 2, 0))
        wmax = render.width(txt, info['cap'], info['sx'], 'serif')
        rec('NERVMAP_28', k, txt, info['cap'], info['sx'], fnt='serif', status='ok' if wmax <= av + 0.6 else 'check',
            remark=('teal gradient button, left aligned, arrow kept; ' if k == 11 else 'teal gradient button, left aligned; ') + f'{u}; w={wmax:.1f}/{av}')
    finish(a)

def do_WORLDMAP_22():
    a = art.Art('WORLDMAP_22'); o = a.orig
    keys = list(range(1, 9))
    avails = [131] * 8; avails[1] = 96
    texts, used, sx = fit_set([('WORLDMAP_22', k) for k in keys], 13.0, avails, 'serif', want_sx=0.76)
    G = row2_G(o, a.sprites[1:9], 140)
    for k, txt, u, av in zip(keys, texts, used, avails):
        x0, y0, w, h = a.sprites[k]
        if k == 2:
            rebuild_body(a, x0, y0, G, 3, 99)
            restore(a, x0, y0, w, h, 100, 139)      # up-arrow icon
        else:
            rebuild_body(a, x0, y0, G, 3, 136)
        info = a.text(txt, (x0 + 5, y0 + 2, x0 + 5 + av, y0 + 23), 13.0, (252, 232, 146), fnt='serif', sx=sx,
                      align='left', blockalign='left', valign='middle', shadow=((104, 85, 8, 255), 2, 2, 0))
        wmax = render.width(txt, info['cap'], info['sx'], 'serif')
        rec('WORLDMAP_22', k, txt, info['cap'], info['sx'], fnt='serif', status='ok' if wmax <= av + 0.6 else 'check',
            remark=('gold gradient button, left aligned, arrow kept; ' if k == 2 else 'gold gradient button, left aligned; ') + f'{u}; w={wmax:.1f}/{av}')
    finish(a)

# ------------------------------------------------------------------ 10. KEEP OUT signs (NERVMAP_30, WORLDMAP_25)
def do_SIGN(id):
    a = art.Art(id); o = a.orig
    col = (251, 211, 0) if id == 'NERVMAP_30' else (217, 240, 254)
    reg = o[139:215]
    m = reg[..., 3] > 0
    sub = a.c[139:215]
    sub[m] = (0, 0, 0, 192)
    sub[~m] = (0, 0, 0, 0)
    txt = E(id, None)
    cap = 69.0
    w1 = render.width(txt, cap, 1.0, 'impact')
    sx = min(0.84, 260.0 / w1)
    info = a.text(txt, (10, 139, 278, 215), cap, col, fnt='impact', sx=sx, embolden=0.012 * cap,
                  align='center', blockalign='center', valign='middle')
    wmax = render.width(txt, info['cap'], info['sx'], 'impact')
    rec(id, None, txt, info['cap'], info['sx'], fnt='impact', status='ok' if wmax <= 266.6 else 'check',
        remark=f'2nd line of KEEP OUT sign, heavy Impact matching KEEP OUT; KEEP OUT + stripes kept; w={wmax:.1f}/266')
    rec(id, 'KEEP OUT + stripes', 'KEEP OUT', None, None, status='kept', remark='existing English/graphic, untouched')
    finish(a)

# ------------------------------------------------------------------ 11. red 仮 stamps (DOGMA_14..18, WORLDMAP_18)
def disk_cov(Hh, Ww, cx, cy, r_in, r_out, S=8):
    """antialiased annulus coverage (Hh x Ww) by supersampling, coordinates = pixel centres at integer x,y."""
    M = np.zeros((Hh, Ww), float)
    x0 = max(0, int(math.floor(cx - r_out - 1))); x1 = min(Ww, int(math.ceil(cx + r_out + 2)))
    y0 = max(0, int(math.floor(cy - r_out - 1))); y1 = min(Hh, int(math.ceil(cy + r_out + 2)))
    off = (np.arange(S) + 0.5) / S - 0.5
    xs = np.arange(x0, x1); ys = np.arange(y0, y1)
    X = xs[None, :, None, None] + off[None, None, None, :]
    Y = ys[:, None, None, None] + off[None, None, :, None]
    d = np.hypot(X - cx, Y - cy)
    inside = ((d >= r_in) & (d <= r_out)).mean((2, 3))
    M[y0:y1, x0:x1] = inside
    return M

def split_two_layer_inpaint(a, cx, cy, r_in, r_out, radius=5):
    """remove the whole baked stamp (ring + kanji) by inpainting the disk from the surrounding picture."""
    o = a.orig; Hh, Ww = o.shape[:2]
    rgb = o[..., :3].clip(0, 255).astype(np.uint8).copy()
    yy, xx = np.mgrid[0:Hh, 0:Ww]
    m = (np.hypot(xx - cx, yy - cy) <= r_out + 1.2)
    bg = cv2.inpaint(rgb, m.astype(np.uint8) * 255, radius, cv2.INPAINT_TELEA)
    a.c[..., :3][m] = bg[m].astype(float)

def do_DOGMA_STAMP(id):
    a = art.Art(id)
    cx, cy, r_in, r_out = 463.5, 205.5, 33.2, 42.4
    split_two_layer_inpaint(a, cx, cy, r_in, r_out)
    RED = (222, 0, 0, 255)
    ring = disk_cov(a.H, a.W, cx, cy, r_in, r_out)
    a.over(ring, RED)
    txt = E(id, 'lower right red stamp')
    cap = 21.0
    w1 = render.width(txt, cap, 1.0, 'narrow')
    sx = min(0.86, 58.0 / w1)
    info = a.text(txt, (cx - r_in + 2, cy - r_in + 2, cx + r_in - 2, cy + r_in - 2), cap, (222, 0, 0), fnt='narrow', sx=sx,
                  embolden=0.025 * cap, align='center', blockalign='center', valign='middle')
    wmax = render.width(txt, info['cap'], info['sx'], 'narrow')
    rec(id, 'lower right red stamp', txt, info['cap'], info['sx'], fnt='narrow', status='ok' if wmax <= 58.6 else 'check',
        remark=f'round red stamp: old kanji inpainted inside ring, ring redrawn, "TEMP" replaces 仮; w={wmax:.1f}/58')
    finish(a)

def do_WORLDMAP_18():
    a = art.Art('WORLDMAP_18')
    cx, cy, r_in, r_out = 253.0, 211.5, 16.3, 21.4
    split_two_layer_inpaint(a, cx, cy, r_in, r_out, radius=4)
    RED = (196, 10, 5, 255)
    ring = disk_cov(a.H, a.W, cx, cy, r_in, r_out)
    a.over(ring, RED)
    txt = E('WORLDMAP_18', 'lower right red stamp')
    cap = 11.0
    w1 = render.width(txt, cap, 1.0, 'narrow')
    sx = min(0.86, 27.5 / w1)
    info = a.text(txt, (cx - r_in + 1, cy - r_in + 1, cx + r_in - 1, cy + r_in - 1), cap, (196, 10, 5), fnt='narrow', sx=sx,
                  embolden=0.02 * cap, align='center', blockalign='center', valign='middle')
    wmax = render.width(txt, info['cap'], info['sx'], 'narrow')
    rec('WORLDMAP_18', 'lower right red stamp', txt, info['cap'], info['sx'], fnt='narrow', status='ok' if wmax <= 27.5 + 0.6 else 'check',
        remark=f'small round red stamp over cityscape: old stamp inpainted, ring redrawn, "TEMP"; w={wmax:.1f}/27.5')
    finish(a)

# ------------------------------------------------------------------ 12. scenario banners TITLE_16..42
BANNER_CAP, BANNER_SX, BANNER_X, BANNER_AVAIL = 20.0, 0.70, 20, 288
def banner_portrait_x(o):
    g = np.median(o[46:50], axis=0)
    d = np.abs(o[44:50] - g[None]).max(2)
    bad = np.where((d > 10).any(0))[0]
    bad = bad[bad >= 4]
    return int(bad.min()) if len(bad) else o.shape[1]

def do_banner(id):
    a = art.Art(id); o = a.orig
    px = banner_portrait_x(o)
    # verify the clean rows 44..49 are really clean across 4..px-1
    g = np.median(o[44:50], axis=0)
    dev = np.abs(o[44:50, 4:px] - g[None, 4:px]).max()
    if dev > 20: print('   WARN clean rows deviate', id, dev)
    # rebuild only the title band (rows 2..34) from clean rows 44..49; rows 35..49 ("PLAYER - NAME" line) stay untouched
    a.rows((4, 2, px, 35), (44, 45, 46, 47, 48, 49))
    txt, used = E(id, None), 'en'
    w1 = maxline(txt, BANNER_CAP, 1.0, 'serif')
    if BANNER_AVAIL / w1 < 0.55 and UI[id][None].get('short'):
        txt, used = UI[id][None]['short'], 'short'
    # box bottom 34 -> top=(2+34-20)/2=8, baseline 28: descenders end by row 34, above the PLAYER line (rows 35..43)
    info = a.text(txt, (BANNER_X, 2, BANNER_X + BANNER_AVAIL + 20, 34), BANNER_CAP, (255, 240, 141), fnt='serif', sx=BANNER_SX,
                  blockalign='left', valign='middle')
    wmax = render.width(txt, info['cap'], info['sx'], 'serif')
    rec(id, None, txt, info['cap'], info['sx'], fnt='serif',
        status='ok' if BANNER_X + wmax <= px - 2 + 0.6 else 'check',
        remark=f'banner title, cream on rebuilt gold gradient (clean rows), left aligned, baseline y28; {used}; rebuilt title band x4..{px - 1} y2..34; PLAYER line + portrait untouched; w={wmax:.1f}')
    finish(a)

# ------------------------------------------------------------------ 13. TITLE_64 copyright lines
def do_TITLE_64():
    a = art.Art('TITLE_64'); o = a.orig
    # reviewer: the original (c)/Latin pixels stay; only the Japanese tail of each line is redrawn
    for key, bx, cap in (('first line', (211, 1, 279, 21), 13.5), ('second line', (151, 20, 279, 40), 13.0)):
        a.fill((bx[0] - 1, bx[1] - 1, 280, bx[3]), (0, 0, 0, 0))
        if key == 'second line': a.fill((150, 39, 280, 42), (0, 0, 0, 0))
        info = a.text(E('TITLE_64', key), bx, cap, (255, 255, 255), fnt='serif', sx=0.8, minsx=0.5, embolden=0.4,
                      align='left', blockalign='left', valign='middle', outline=((0, 0, 0, 255), 1.7))
        rec('TITLE_64', key, E('TITLE_64', key), info['cap'], info['sx'], fnt='serif', remark='Japanese tail redrawn, Latin prefix kept')
    rec('TITLE_64', 'third line', '(C) BANDAI 2003', None, None, status='kept', remark='existing English line, untouched')
    finish(a)

# ------------------------------------------------------------------ registry / main
ALL = ['TITLE_1', 'TITLE_11', 'TITLE_14', 'TITLE_64'] + [f'TITLE_{i}' for i in range(16, 43)] + \
      ['OPTION_1', 'OPTION_4', 'SAVE_0', 'SAVE_2', 'SAVE_20', 'SCREEN_0', 'SCREEN_1', 'SCREEN_11', 'SCREEN_13',
       'SHOP_1', 'SHOP_3', 'SHOP_5', 'SHOP_8', 'STATE_0', 'NERVMAP_26', 'NERVMAP_28', 'NERVMAP_30',
       'WORLDMAP_18', 'WORLDMAP_21', 'WORLDMAP_22', 'WORLDMAP_25'] + [f'DOGMA_{i}' for i in range(14, 19)]
ALL.sort(key=lambda s: (s.split('_')[0], int(s.split('_')[1])))
SIGNS = {'NERVMAP_30', 'WORLDMAP_25'}

def run(id):
    if id in HEADERS: do_header(id)
    elif id in SIGNS: do_SIGN(id)
    elif id.startswith('DOGMA_') or id == 'WORLDMAP_18': do_WORLDMAP_18() if id == 'WORLDMAP_18' else do_DOGMA_STAMP(id)
    elif id.startswith('TITLE_') and 16 <= int(id.split('_')[1]) <= 42: do_banner(id)
    else:
        fn = globals()['do_' + id]
        fn()

if __name__ == '__main__':
    args = sys.argv[1:]
    load_report()
    for i in (args or ALL):
        print('==', i)
        run(i)
    save_report()
