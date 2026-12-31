"""IM group: nameplates and train destination sign."""
import numpy as np, cv2
from PIL import Image, ImageFilter
from common import *

def blur_mask(M, r):
    return np.asarray(Image.fromarray((np.clip(M, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))) / 255.

def im057601():
    a = Art('IM057601'); o = a.orig
    # glyph mask: dark pixels inside slot interior
    reg = o[57:123, 174:468, :3].mean(2)
    m = (reg < 62).astype(np.uint8)
    # keep only big components (the kanji), drop frame noise
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] >= 30: keep[lab == i] = 1
    M = np.zeros((a.H, a.W), np.uint8); M[57:123, 174:468] = keep
    M = cv2.dilate(M, np.ones((7, 7), np.uint8))
    rgb = cv2.inpaint(o[..., :3].clip(0, 255).astype(np.uint8), M * 255, 6, cv2.INPAINT_TELEA).astype(float)
    # soften inpainted region slightly to blend with brushed metal
    sm = cv2.GaussianBlur(rgb, (0, 0), 0.8)
    k = M > 0
    a.c[..., :3][k] = (0.5 * rgb + 0.5 * sm)[k]
    # glyph colour measured from original strokes
    core = o[57:123, 174:468, :3][(keep > 0) & (o[57:123, 174:468, :3].mean(2) < 25)]
    col = np.median(core, 0) if len(core) else (8, 12, 6)
    txt = T('IM057601', k=0)
    box = (180, 60, 462, 122)
    cap = 46; sx = 0.80
    while render.width(txt, cap, sx, 'serif', track=2) > box[2] - box[0] and cap > 20:
        cap -= 1
    info = a.text(txt, box, cap, tuple(col), fnt='serif', sx=sx, track=2, align='center', valign='middle', embolden=0.035, blockalign='center')
    return a, dict(cap=info['cap'], sx=info['sx'], en=txt)

def im060501():
    a = Art('IM060501'); o = a.orig
    # dark glyph mask inside the plaque recess (frame lines at x~88..94, 441..448 and bottom line ~158..162 preserved)
    x0, y0, x1, y1 = 98, 36, 440, 154
    reg = o[y0:y1, x0:x1, :3].mean(2)
    m = (reg < 120).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] >= 40: keep[lab == i] = 1
    M = np.zeros((a.H, a.W), np.uint8); M[y0:y1, x0:x1] = keep
    M = cv2.dilate(M, np.ones((15, 15), np.uint8))
    rgb = cv2.inpaint(o[..., :3].clip(0, 255).astype(np.uint8), M * 255, 8, cv2.INPAINT_TELEA).astype(float)
    sm = cv2.GaussianBlur(rgb, (0, 0), 1.2)
    k = M > 0
    a.c[..., :3][k] = (0.35 * rgb + 0.65 * sm)[k]
    txt = T('IM060501', k=0)
    col = (10, 14, 12)
    # fit across plaque recess
    cap = 62; sx = 0.72
    while render.width(txt, cap, sx, 'serif', track=3) > 352 and cap > 20:
        cap -= 1
    info = a.text(txt, (84, 52, 430, 150), cap, col, fnt='serif', sx=sx, track=3, align='center', valign='middle', embolden=0.02, blockalign='center')
    return a, dict(cap=info['cap'], sx=info['sx'], en=txt)

def im0598x(id):
    a = Art(id); o = a.orig
    # sign panel interior (avoid rounded border): x 197..320, y 29..45
    x0, y0, x1, y1 = 196, 29, 321, 44
    reg = o[y0:y1, x0:x1, :3]
    lum = reg.mean(2)
    # text is darker than the paper panel: threshold relative to panel median
    med = np.median(lum)
    m = (lum < med - 28).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] >= 2: keep[lab == i] = 1
    M = np.zeros((a.H, a.W), np.uint8); M[y0:y1, x0:x1] = keep
    M = cv2.dilate(M, np.ones((3, 3), np.uint8))
    # rebuild panel interior from clean surrounding panel pixels: rows above/below text within panel
    panel = o[27:46, 197:321, :3]
    # Use inpainting on the grey panel (flat bright) then smooth
    rgb = cv2.inpaint(o[..., :3].clip(0, 255).astype(np.uint8), M * 255, 4, cv2.INPAINT_TELEA).astype(float)
    # panel vertical gradient: blend from clean top/bottom rows of the panel
    clean_top = o[28, 197:321, :3]; clean_bot = o[45, 197:321, :3]
    for y in range(30, 45):
        t = (y - 28) / (45 - 28)
        a.c[y, 197:321, :3] = (clean_top * (1 - t) + clean_bot * t)
    # sample text colour = dark pixels median
    dpix = reg[keep > 0]
    col = np.percentile(dpix, 1, axis=0) if len(dpix) else (90, 105, 98)
    txt = T(id, k=0)
    short = item(id, k=0).get('short')
    boxw = 118
    use = txt; chosen = 'en'
    best = None
    for fnt, sx in (('narrow', 0.88), ('narrow', 0.8), ('sans', 0.72), ('sans', 0.62)):
        for cap in range(11, 7, -1):
            w = render.width(txt, cap, sx, fnt)
            if w <= boxw:
                best = (fnt, sx, cap, w); break
        if best: break
    if best is None:
        use = short; chosen = 'short'; best = ('narrow', 0.85, 11, render.width(use, 11, 0.85, 'narrow'))
    fnt, sx, cap, w = best
    info = a.text(use, (200, 29, 316, 45), cap, tuple(col), fnt=fnt, sx=sx, align='center', valign='middle', blockalign='center', embolden=0.0)
    return a, dict(cap=info['cap'], sx=info['sx'], en=use, chosen=chosen, w=round(w, 1), col=[int(c) for c in col])

ORDER = ['im057601', 'im060501', 'im059801', 'im059802', 'im059803']
def im059801(): return im0598x('IM059801')
def im059802(): return im0598x('IM059802')
def im059803(): return im0598x('IM059803')

if __name__ == '__main__':
    for f in ORDER:
        a, r = globals()[f](); print(f, r, 'err', a.save())
